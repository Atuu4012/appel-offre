"""Ingestion BOAMP : fetch par jour et stockage brut idempotent.

Usage :
    python -m app.ingestion.pipeline --days 2
    python -m app.ingestion.pipeline --start 2026-11-01 --end 2026-12-01
    python -m app.ingestion.pipeline --days 1 --limit 10 --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta

from app.core.db import get_session_factory
from app.core.logging import configure_logging, get_logger
from app.ingestion.boamp_client import BoampClient, iter_days
from app.ingestion.storage import StoreStats, renormalize_notices, store_records
from app.models.llm import IngestionRun

logger = get_logger(__name__)


async def ingest_range(
    start: date,
    end: date,
    *,
    dry_run: bool = False,
    max_records: int | None = None,
) -> IngestionRun:
    """Ingère `[start, end)` et journalise le run dans `ingestion_runs`."""
    if end <= start:
        raise ValueError("end doit être postérieur à start")
    if max_records is not None and max_records < 1:
        raise ValueError("max_records doit être >= 1")

    session_factory = get_session_factory()
    async with session_factory() as session:
        run = IngestionRun(status="running")
        session.add(run)
        await session.commit()
        await session.refresh(run)

        fetched = 0
        stats = StoreStats()
        logger.info(
            "boamp_ingestion_started",
            run_id=str(run.id),
            start=start.isoformat(),
            end=end.isoformat(),
            dry_run=dry_run,
        )

        try:
            async with BoampClient() as client:
                for day in iter_days(start, end):
                    async for page in client.iter_pages(day):
                        if max_records is not None:
                            remaining = max_records - fetched
                            if remaining <= 0:
                                break
                            page = page[:remaining]

                        fetched += len(page)
                        if not dry_run:
                            stats.add(await store_records(session, page))

                        run.fetched = fetched
                        run.inserted = stats.inserted
                        run.updated = stats.updated
                        run.skipped = stats.skipped
                        await session.commit()

                        if max_records is not None and fetched >= max_records:
                            break

                    if max_records is not None and fetched >= max_records:
                        break

            run.status = "success"
            run.finished_at = datetime.now(UTC)
            await session.commit()

        except Exception as exc:
            await session.rollback()
            await session.refresh(run)
            run.status = "failed"
            run.error = str(exc)[:2000]
            run.finished_at = datetime.now(UTC)
            run.fetched = fetched
            run.inserted = stats.inserted
            run.updated = stats.updated
            run.skipped = stats.skipped
            await session.commit()
            logger.exception(
                "boamp_ingestion_failed",
                run_id=str(run.id),
                fetched=fetched,
                error=str(exc)[:300],
            )
            raise

        logger.info(
            "boamp_ingestion_done",
            run_id=str(run.id),
            fetched=fetched,
            inserted=stats.inserted,
            updated=stats.updated,
            skipped=stats.skipped,
            dry_run=dry_run,
        )
        return run


def resolve_range(args: argparse.Namespace) -> tuple[date, date]:
    """Calcule `[start, end)` depuis les options CLI (UTC)."""
    today = datetime.now(UTC).date()

    if args.start is not None or args.end is not None:
        start = args.start or today
        end = args.end or (today + timedelta(days=1))
    else:
        days = max(1, int(args.days))
        end = today + timedelta(days=1)
        start = end - timedelta(days=days)

    if end <= start:
        raise SystemExit(
            f"Intervalle invalide : start={start} end={end} (end doit être après start)"
        )
    return start, end


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingestion des avis BOAMP")
    parser.add_argument(
        "--days",
        type=int,
        default=2,
        help="Nombre de jours à ingérer, aujourd'hui inclus (défaut : 2).",
    )
    parser.add_argument("--start", type=date.fromisoformat, help="Début inclus (YYYY-MM-DD).")
    parser.add_argument("--end", type=date.fromisoformat, help="Fin exclue (YYYY-MM-DD).")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Nombre maximum d'avis à récupérer (debug).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Récupère sans écrire en base.",
    )
    parser.add_argument(
        "--renormalize",
        action="store_true",
        help="Recalcule CPV/montant/lots/défense depuis les avis déjà stockés.",
    )
    return parser.parse_args(argv)


async def _main(args: argparse.Namespace) -> int:
    if args.renormalize:
        async with get_session_factory()() as session:
            stats = await renormalize_notices(session, limit=args.limit)
        logger.info("boamp_renormalize_done", scanned=stats.scanned, updated=stats.updated)
        return 0

    start, end = resolve_range(args)
    run = await ingest_range(
        start,
        end,
        dry_run=bool(args.dry_run),
        max_records=args.limit,
    )
    return 0 if run.status == "success" else 1


def main(argv: Sequence[str] | None = None) -> int:
    configure_logging()
    args = parse_args(argv)
    try:
        return asyncio.run(_main(args))
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
