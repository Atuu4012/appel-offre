"""Client HTTP BOAMP (Opendatasoft Explore v2.1).

Le dataset publie ~300 avis par jour. On pagine donc **par fenêtres de dates**
(une journée à la fois) plutôt que par offset global : Opendatasoft plafonne
l'offset autour de 10 000, ce qu'une pagination naïve finirait par dépasser.

Les erreurs transitoires (timeouts, 429, 5xx) sont réessayées avec un backoff
exponentiel. Les erreurs définitives (400, 404…) remontent en `BoampError`.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterator
from datetime import date, timedelta
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Statuts transitoires : on réessaie avec backoff (429 = quota Opendatasoft).
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 529}
MAX_BACKOFF_SECONDS = 30.0


class BoampError(RuntimeError):
    """Erreur non récupérable de l'API BOAMP."""


class BoampPage(BaseModel):
    """Une page de résultats Opendatasoft."""

    model_config = ConfigDict(extra="ignore")

    total_count: int = Field(default=0, ge=0)
    results: list[dict[str, Any]] = Field(default_factory=list)


def iter_days(start: date, end: date) -> Iterator[date]:
    """Itère les jours de `[start, end)` (fin exclue)."""
    day = start
    while day < end:
        yield day
        day += timedelta(days=1)


def build_where(day: date) -> str:
    """Filtre Opendatasoft sur une journée de publication (UTC)."""
    next_day = day + timedelta(days=1)
    return (
        f"dateparution >= date'{day.isoformat()}' and dateparution < date'{next_day.isoformat()}'"
    )


class BoampClient:
    """Client asynchrone minimal, avec pagination et retries."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        dataset: str | None = None,
        page_size: int | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        max_offset: int | None = None,
        backoff_base: float = 1.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.boamp_base_url).rstrip("/")
        self.dataset = dataset or settings.boamp_dataset
        self.page_size = page_size if page_size is not None else settings.boamp_page_size
        self.timeout = timeout if timeout is not None else settings.boamp_timeout_seconds
        self.max_retries = max_retries if max_retries is not None else settings.boamp_max_retries
        self.max_offset = max_offset if max_offset is not None else settings.boamp_max_offset
        self.backoff_base = backoff_base

        if not 1 <= self.page_size <= 100:
            raise ValueError("page_size doit être compris entre 1 et 100")
        if self.max_retries < 0:
            raise ValueError("max_retries doit être >= 0")

        self._client = client
        self._owns_client = client is None

    async def __aenter__(self) -> BoampClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    @property
    def records_url(self) -> str:
        return f"{self.base_url}/catalog/datasets/{self.dataset}/records"

    def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={"User-Agent": "veille-marches/0.1 (+https://github.com/)"},
            )
        return self._client

    async def fetch_page(self, day: date, offset: int = 0) -> BoampPage:
        """Récupère une page pour `day`, avec retries transitoires."""
        params: dict[str, str | int] = {
            "where": build_where(day),
            "limit": self.page_size,
            "offset": offset,
            "order_by": "dateparution asc, idweb asc",
        }
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                response = await self._http().get(self.records_url, params=params)
            except httpx.HTTPError as exc:
                last_error = exc
            else:
                if response.status_code == 200:
                    try:
                        body = response.json()
                    except ValueError as exc:
                        raise BoampError(
                            f"Réponse BOAMP non JSON (HTTP 200) : {response.text[:300]}"
                        ) from exc
                    return BoampPage.model_validate(body)

                last_error = BoampError(
                    f"BOAMP HTTP {response.status_code} : {response.text[:300]}"
                )
                if response.status_code not in RETRY_STATUS:
                    raise last_error

                retry_after = _retry_after_seconds(response)
                if retry_after is not None:
                    await asyncio.sleep(min(retry_after, MAX_BACKOFF_SECONDS))
                    continue

            if attempt < self.max_retries:
                delay = min(self.backoff_base * (2**attempt), MAX_BACKOFF_SECONDS)
                logger.warning(
                    "boamp_retry",
                    attempt=attempt + 1,
                    day=day.isoformat(),
                    offset=offset,
                    error=str(last_error)[:200],
                )
                await asyncio.sleep(delay)

        raise BoampError(
            f"BOAMP : échec après {self.max_retries + 1} tentatives pour {day.isoformat()} "
            f"(offset {offset}) : {last_error}"
        ) from last_error

    async def iter_pages(self, day: date) -> AsyncIterator[list[dict[str, Any]]]:
        """Itère les pages d'une journée, en s'arrêtant au plafond d'offset."""
        offset = 0
        total: int | None = None

        while True:
            page = await self.fetch_page(day, offset)
            total = page.total_count if total is None else total

            if page.results:
                yield page.results

            offset += len(page.results)
            if not page.results or offset >= total:
                return

            if offset >= self.max_offset:
                logger.warning(
                    "boamp_offset_cap",
                    day=day.isoformat(),
                    offset=offset,
                    total=total,
                    message="Plafond d'offset atteint ; journée incomplète.",
                )
                return

            if len(page.results) < self.page_size:
                logger.warning(
                    "boamp_short_page",
                    day=day.isoformat(),
                    offset=offset,
                    total=total,
                    message="Page incomplète alors que total_count annonce davantage.",
                )
                return

    async def iter_day(self, day: date) -> AsyncIterator[dict[str, Any]]:
        """Itère tous les enregistrements bruts d'une journée."""
        async for page in self.iter_pages(day):
            for record in page:
                yield record

    async def iter_range(self, start: date, end: date) -> AsyncIterator[dict[str, Any]]:
        """Itère les enregistrements bruts de `[start, end)`."""
        for day in iter_days(start, end):
            async for record in self.iter_day(day):
                yield record


def _retry_after_seconds(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return None
