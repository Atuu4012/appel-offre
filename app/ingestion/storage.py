"""Projection des avis BOAMP vers `notices`.

Les champs plats (identité, titre, acheteur, dates, départements) viennent de
l'enregistrement BOAMP ; les champs complexes — CPV, montant, lots, NUTS,
défense — sont extraits de `donnees` par `app.ingestion.normalize`.

L'upsert est idempotent :
- clé métier `(source, source_id)` ;
- `content_hash` identique ⇒ ligne ignorée ;
- une réingestion met à jour les champs bruts **sans écraser** les champs
  normalisés/enrichis (CPV, montant, lots, NUTS, défense, embedding).
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.ingestion.normalize import clean_text, normalize_notice
from app.models.notice import Notice

logger = get_logger(__name__)

SOURCE = "boamp"
UNKNOWN_TITLE = "(sans objet)"


class InvalidBoampRecord(ValueError):
    """Enregistrement sans identifiant exploitable."""


@dataclass
class StoreStats:
    inserted: int = 0
    updated: int = 0
    skipped: int = 0

    def add(self, other: StoreStats) -> None:
        self.inserted += other.inserted
        self.updated += other.updated
        self.skipped += other.skipped


def canonical_hash(record: Mapping[str, Any]) -> str:
    """SHA-256 stable du JSON brut (clés triées)."""
    payload = json.dumps(
        record,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def as_str_list(value: Any) -> list[str]:
    """Normalise un champ BOAMP qui peut être liste, JSON de liste ou chaîne.

    `code_departement` a déjà été observé sous deux formes :
    `['47']` (chaîne Python) et `["47"]` (vrai tableau JSON).
    """
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return _clean_list(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        if raw.startswith("[") and raw.endswith("]"):
            try:
                parsed = ast.literal_eval(raw)
            except (ValueError, SyntaxError):
                parsed = None
            if isinstance(parsed, (list, tuple, set)):
                return _clean_list(parsed)
        return _clean_list(re.split(r"[,;]", raw))
    text = _text(value)
    return [text] if text else []


def parse_date(value: Any) -> date | None:
    """Parse `YYYY-MM-DD` (ou un datetime ISO) en date."""
    text = _text(value)
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def parse_datetime(value: Any) -> datetime | None:
    """Parse un datetime ISO BOAMP en UTC.

    Une date seule est interprétée comme la fin de journée (23:59:59 UTC),
    car `datelimitereponse` sans heure signifie « avant la fin du jour ».
    """
    text = _text(value)
    if not text:
        return None

    normalized = text.replace("Z", "+00:00")
    if len(normalized) == 10:
        try:
            parsed = datetime.combine(date.fromisoformat(normalized), time(23, 59, 59))
        except ValueError:
            return None
    else:
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError:
            return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def notice_values(record: Mapping[str, Any]) -> dict[str, Any]:
    """Projette un enregistrement BOAMP vers les colonnes de `notices`."""
    idweb = _text(record.get("idweb"))
    source_id = idweb or _text(record.get("id"))
    if not source_id:
        raise InvalidBoampRecord("Enregistrement BOAMP sans idweb ni id")

    raw = dict(record)
    normalized = normalize_notice(record)
    return {
        "source": SOURCE,
        "source_id": _clip(source_id, 64),
        "idweb": _clip(idweb, 64),
        "family": _clip(_text(record.get("famille")), 16),
        "notice_type": _clip(_text(record.get("nature")), 64),
        "procedure_type": _clip(_text(record.get("type_procedure")), 64),
        "market_type": _clip(_join(record.get("type_marche")), 32),
        "title": clean_text(record.get("objet")) or UNKNOWN_TITLE,
        "description": normalized.description,
        "buyer_name_raw": _clip(clean_text(record.get("nomacheteur")), 512),
        "publication_date": parse_date(record.get("dateparution")),
        "deadline_at": parse_datetime(record.get("datelimitereponse")),
        "amount_eur": normalized.amount_eur,
        "departments": as_str_list(record.get("code_departement")),
        "url": _text(record.get("url_avis")),
        "raw": raw,
        "content_hash": canonical_hash(raw),
        # Champs normalisés : présents à l'insertion, jamais écrasés ensuite.
        "cpv_codes": normalized.cpv_codes,
        "cpv_divisions": normalized.cpv_divisions,
        "cpv_classes": normalized.cpv_classes,
        "nuts_codes": normalized.nuts_codes,
        "lots": normalized.lots,
        "is_defense": normalized.is_defense,
        "defense_reason": normalized.defense_reason,
    }


async def store_records(
    session: AsyncSession,
    records: Iterable[Mapping[str, Any]],
) -> StoreStats:
    """Upsert un lot d'enregistrements bruts ; ne commit pas."""
    stats = StoreStats()
    by_source_id: dict[str, dict[str, Any]] = {}
    total = 0
    failed = 0

    for record in records:
        total += 1
        try:
            values = notice_values(record)
        except Exception:
            # Un avis exotique ne doit jamais interrompre un backfill de 90 j.
            failed += 1
            logger.exception(
                "boamp_record_skipped",
                source_id=_text(record.get("idweb")) or _text(record.get("id")),
            )
            continue
        by_source_id[str(values["source_id"])] = values

    stats.skipped += failed + max(0, total - failed - len(by_source_id))
    if not by_source_id:
        return stats

    values_list = list(by_source_id.values())
    ids = [str(values["source_id"]) for values in values_list]

    existing_result = await session.execute(
        select(Notice.source_id, Notice.content_hash).where(
            Notice.source == SOURCE,
            Notice.source_id.in_(ids),
        )
    )
    existing: dict[str, str | None] = {
        source_id: content_hash for source_id, content_hash in existing_result
    }

    for values in values_list:
        source_id = str(values["source_id"])
        if source_id not in existing:
            stats.inserted += 1
        elif existing[source_id] == values["content_hash"]:
            stats.skipped += 1
        else:
            stats.updated += 1

    upsert = pg_insert(Notice).values(values_list)
    excluded = upsert.excluded

    await session.execute(
        upsert.on_conflict_do_update(
            constraint="uq_notices_source_source_id",
            set_={
                "idweb": excluded.idweb,
                "family": excluded.family,
                "notice_type": excluded.notice_type,
                "procedure_type": excluded.procedure_type,
                "market_type": excluded.market_type,
                "title": excluded.title,
                "description": excluded.description,
                "buyer_name_raw": excluded.buyer_name_raw,
                "publication_date": excluded.publication_date,
                "deadline_at": excluded.deadline_at,
                "departments": excluded.departments,
                "url": excluded.url,
                "raw": excluded.raw,
                "content_hash": excluded.content_hash,
                "updated_at": func.now(),
            },
            where=Notice.content_hash.is_distinct_from(excluded.content_hash),
        )
    )

    logger.info(
        "boamp_batch_stored",
        inserted=stats.inserted,
        updated=stats.updated,
        skipped=stats.skipped,
    )
    return stats


@dataclass
class RenormalizeStats:
    scanned: int = 0
    updated: int = 0


async def renormalize_notices(
    session: AsyncSession,
    *,
    limit: int | None = None,
) -> RenormalizeStats:
    """Recalcule les champs normalisés depuis `raw` pour les avis existants.

    Utile après une amélioration des extracteurs ou pour les lignes ingérées
    avant le J3. Ne touche ni à `raw`, ni à `content_hash`, ni à l'embedding.
    """
    stmt = select(Notice).order_by(Notice.created_at.desc())
    if limit is not None:
        stmt = stmt.limit(limit)
    rows = (await session.execute(stmt)).scalars().all()

    stats = RenormalizeStats()
    for row in rows:
        stats.scanned += 1
        if not row.raw:
            continue
        normalized = normalize_notice(row.raw)
        changed = (
            row.description != normalized.description
            or row.amount_eur != normalized.amount_eur
            or row.cpv_codes != normalized.cpv_codes
            or row.cpv_divisions != normalized.cpv_divisions
            or row.cpv_classes != normalized.cpv_classes
            or row.nuts_codes != normalized.nuts_codes
            or row.lots != normalized.lots
            or row.is_defense != normalized.is_defense
            or row.defense_reason != normalized.defense_reason
        )
        if not changed:
            continue

        row.description = normalized.description
        row.amount_eur = normalized.amount_eur
        row.cpv_codes = normalized.cpv_codes
        row.cpv_divisions = normalized.cpv_divisions
        row.cpv_classes = normalized.cpv_classes
        row.nuts_codes = normalized.nuts_codes
        row.lots = normalized.lots
        row.is_defense = normalized.is_defense
        row.defense_reason = normalized.defense_reason
        stats.updated += 1

    await session.commit()
    logger.info("boamp_renormalized", scanned=stats.scanned, updated=stats.updated)
    return stats


def _clean_list(values: Iterable[Any]) -> list[str]:
    cleaned: list[str] = []
    for value in values:
        text = _text(value)
        if text and text not in cleaned:
            cleaned.append(text)
    return cleaned


def _join(value: Any) -> str | None:
    items = as_str_list(value)
    return ",".join(items) if items else None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _clip(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None
    return value[:max_length]
