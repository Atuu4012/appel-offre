"""Embeddings via OpenRouter (LangChain) avec repli local HuggingFace.

OpenRouter expose une API d'embeddings compatible OpenAI :
`POST /api/v1/embeddings`. Le modèle par défaut est gratuit, ce qui évite
de télécharger un modèle local, au prix des quotas `:free`.

Le choix se fait par le préfixe du modèle :
- `openrouter:...` → API OpenRouter (aucun modèle local) ;
- sinon → `HuggingFaceEmbeddings` (extra `ml`, modèle téléchargé au 1er usage).
"""

from __future__ import annotations

import contextlib
import time
from typing import Any, cast

import httpx
from langchain_core.embeddings import Embeddings

from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.names import normalize_model_name

logger = get_logger(__name__)

# Statuts transitoires : on réessaie avec backoff (429 = quota OpenRouter).
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 529}


class OpenRouterEmbeddings(Embeddings):
    """Client d'embeddings minimal, typé, avec lots et retries."""

    def __init__(
        self,
        model: str,
        api_key: str,
        dim: int,
        base_url: str = "https://openrouter.ai/api/v1",
        batch_size: int = 128,
        timeout: float = 120.0,
        max_retries: int = 5,
    ) -> None:
        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY manquante. Renseigne-la dans .env (voir .env.example)."
            )
        if batch_size < 1:
            raise ValueError("batch_size doit être >= 1")
        self.model = normalize_model_name(model)
        self.dim = dim
        self.base_url = base_url.rstrip("/")
        self.batch_size = batch_size
        self.timeout = timeout
        self.max_retries = max_retries
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            vectors.extend(self._embed_batch(batch))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed_batch([text])[0]

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        payload: dict[str, Any] = {
            "model": self.model,
            "input": texts,
            "encoding_format": "float",
        }
        data = self._post(payload)
        if len(data) != len(texts):
            raise ValueError(f"OpenRouter a renvoyé {len(data)} vecteurs pour {len(texts)} textes")

        ordered = sorted(data, key=lambda item: item.get("index", 0))
        vectors = [list(map(float, item["embedding"])) for item in ordered]
        for vector in vectors:
            if len(vector) != self.dim:
                raise ValueError(
                    f"Dimension inattendue : {len(vector)} (attendu {self.dim}). "
                    "Vérifie EMBEDDING_MODEL / EMBEDDING_DIM et la migration pgvector."
                )
        return vectors

    def _post(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        url = f"{self.base_url}/embeddings"
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            delay = min(2**attempt, 30)
            try:
                response = httpx.post(
                    url,
                    headers=self._headers,
                    json=payload,
                    timeout=self.timeout,
                )
            except httpx.HTTPError as exc:
                last_error = exc
            else:
                if response.status_code == 200:
                    body = response.json()
                    data = body.get("data")
                    if not isinstance(data, list) or not data:
                        raise ValueError(f"Réponse d'embeddings invalide : {str(body)[:300]}")
                    return cast(list[dict[str, Any]], data)

                last_error = RuntimeError(
                    f"OpenRouter embeddings HTTP {response.status_code} : {response.text[:300]}"
                )
                if response.status_code not in RETRY_STATUS:
                    raise last_error
                retry_after = response.headers.get("retry-after")
                if retry_after:
                    with contextlib.suppress(ValueError):
                        delay = max(float(retry_after), 0.0)

            if attempt < self.max_retries:
                logger.warning(
                    "embeddings_retry",
                    attempt=attempt + 1,
                    delay_s=round(delay, 1),
                    error=str(last_error)[:200],
                )
                time.sleep(delay)

        raise RuntimeError(
            f"Échec des embeddings après {self.max_retries + 1} tentatives"
        ) from last_error


def build_embeddings() -> Embeddings:
    """Retourne le client d'embeddings configuré (OpenRouter ou local)."""
    settings = get_settings()
    raw_model = settings.embedding_model

    if raw_model.startswith("openrouter:"):
        return OpenRouterEmbeddings(
            model=raw_model,
            api_key=settings.openrouter_api_key,
            dim=settings.embedding_dim,
            base_url=settings.openrouter_base_url,
            batch_size=settings.embedding_batch_size,
        )

    # Import paresseux : l'extra `ml` n'est pas requis pour le mode OpenRouter.
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=normalize_model_name(raw_model),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
