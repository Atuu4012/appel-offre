"""Validation hors écriture d'une fenêtre BOAMP.

Le module récupère les avis sur une fenêtre (90 jours par défaut), applique la
normalisation et produit un rapport de couverture par famille. Il n'écrit rien
en base : c'est le garde-fou avant un backfill.

Usage :
    python -m app.ingestion.validation --days 90
    python -m app.ingestion.validation --start 2026-08-31 --end 2026-11-29
    python -m app.ingestion.validation --days 90 --sample-per-day 20
    python -m app.ingestion.validation --days 90 --json-out /tmp/validation.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from app.core.logging import configure_logging, get_logger
from app.ingestion.boamp_client import BoampClient, iter_days
from app.ingestion.normalize import (
    NormalizedNotice,
    detect_schema,
    normalize_notice,
    parse_donnees,
)

logger = get_logger(__name__)

FAMILIES = ("JOUE", "FNS", "MAPA", "DSP", "DIVERS", "INCONNU")


@dataclass
class FamilyStats:
    """Compteurs de couverture pour une famille d'avis."""

    total: int = 0
    errors: int = 0
    description: int = 0
    cpv: int = 0
    amount: int = 0
    lots: int = 0
    nuts: int = 0
    defense: int = 0
    lots_without_number: int = 0
    duplicate_lot_numbers: int = 0
    schemas: Counter[str] = field(default_factory=Counter)

    def observe(self, normalized: NormalizedNotice, schema: str) -> None:
        self.total += 1
        self.schemas[schema] += 1
        self.description += int(normalized.description is not None)
        self.cpv += int(bool(normalized.cpv_codes))
        self.amount += int(normalized.amount_eur is not None)
        self.nuts += int(bool(normalized.nuts_codes))
        self.defense += int(normalized.is_defense)

        lots = normalized.lots or []
        self.lots += int(bool(lots))
        numbers = [lot.get("number") for lot in lots]
        self.lots_without_number += sum(1 for number in numbers if number is None)
        non_null = [str(number) for number in numbers if number is not None]
        self.duplicate_lot_numbers += len(non_null) - len(set(non_null))

    def as_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "errors": self.errors,
            "description_pct": _pct(self.description, self.total),
            "cpv_pct": _pct(self.cpv, self.total),
            "amount_pct": _pct(self.amount, self.total),
            "lots_pct": _pct(self.lots, self.total),
            "nuts_pct": _pct(self.nuts, self.total),
            "defense": self.defense,
            "lots_without_number": self.lots_without_number,
            "duplicate_lot_numbers": self.duplicate_lot_numbers,
            "schemas": dict(self.schemas),
        }


@dataclass
class ValidationReport:
    """Agrégat d'une validation, sans accès base de données."""

    start: date
    end: date
    records: int = 0
    errors: list[dict[str, str]] = field(default_factory=list)
    day_errors: list[dict[str, str]] = field(default_factory=list)
    families: dict[str, FamilyStats] = field(default_factory=dict)

    def family(self, name: str) -> FamilyStats:
        return self.families.setdefault(name, FamilyStats())

    def observe(self, record: Mapping[str, Any]) -> None:
        family = _family(record)
        stats = self.family(family)
        donnees = parse_donnees(record.get("donnees"))
        schema = detect_schema(donnees) if donnees is not None else "none"
        self.records += 1

        try:
            normalized = normalize_notice(record)
        except Exception as exc:
            stats.total += 1
            stats.errors += 1
            stats.schemas[schema] += 1
            self.errors.append(
                {
                    "source_id": _source_id(record),
                    "family": family,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            return

        stats.observe(normalized, schema)


async def validate_range(
    start: date,
    end: date,
    *,
    max_records: int | None = None,
    sample_per_day: int | None = None,
    continue_on_error: bool = True,
) -> ValidationReport:
    """Récupère et normalise `[start, end)` sans écrire en base."""
    if end <= start:
        raise ValueError("end doit être postérieur à start")
    if max_records is not None and max_records < 1:
        raise ValueError("max_records doit être >= 1")
    if sample_per_day is not None and sample_per_day < 1:
        raise ValueError("sample_per_day doit être >= 1")

    report = ValidationReport(start=start, end=end)
    remaining = max_records

    async with BoampClient() as client:
        for day in iter_days(start, end):
            if remaining is not None and remaining <= 0:
                break

            day_count = 0
            try:
                async for page in client.iter_pages(day):
                    stop = False
                    for record in page:
                        if remaining is not None and remaining <= 0:
                            stop = True
                            break
                        if sample_per_day is not None and day_count >= sample_per_day:
                            stop = True
                            break
                        report.observe(record)
                        day_count += 1
                        if remaining is not None:
                            remaining -= 1
                    if stop:
                        break
            except Exception as exc:
                logger.exception("validation_day_failed", day=day.isoformat())
                report.day_errors.append(
                    {"day": day.isoformat(), "error": f"{type(exc).__name__}: {exc}"}
                )
                if not continue_on_error:
                    raise

            logger.info("validation_day_done", day=day.isoformat(), records=day_count)

    return report


def render_report(report: ValidationReport) -> str:
    """Rend le rapport en texte lisible (français)."""
    days = (report.end - report.start).days
    lines = [
        f"Fenêtre : {report.start.isoformat()} → {report.end.isoformat()} ({days} jours)",
        f"Avis analysés : {report.records}",
        f"Erreurs de normalisation : {len(report.errors)}",
        f"Jours en échec : {len(report.day_errors)}",
        "",
        f"{'Famille':<9} {'Avis':>7} {'CPV':>7} {'Montant':>8} {'Lots':>7} {'NUTS':>7} {'Déf.':>5}",
    ]
    for name in sorted(report.families):
        stats = report.families[name]
        lines.append(
            f"{name:<9} {stats.total:>7} "
            f"{_pct(stats.cpv, stats.total):>6.1f}% "
            f"{_pct(stats.amount, stats.total):>7.1f}% "
            f"{_pct(stats.lots, stats.total):>6.1f}% "
            f"{_pct(stats.nuts, stats.total):>6.1f}% "
            f"{stats.defense:>5}"
        )

    lots_without_number = sum(s.lots_without_number for s in report.families.values())
    duplicate_numbers = sum(s.duplicate_lot_numbers for s in report.families.values())
    lines.extend(
        [
            "",
            f"Lots sans numéro : {lots_without_number}",
            f"Numéros de lot dupliqués : {duplicate_numbers}",
        ]
    )

    if report.errors:
        lines.append("")
        lines.append("Premières erreurs :")
        for error in report.errors[:5]:
            lines.append(f"  - {error['source_id']} ({error['family']}) : {error['error']}")

    return "\n".join(lines)


def report_to_dict(report: ValidationReport) -> dict[str, Any]:
    return {
        "start": report.start.isoformat(),
        "end": report.end.isoformat(),
        "days": (report.end - report.start).days,
        "records": report.records,
        "errors": report.errors,
        "day_errors": report.day_errors,
        "families": {name: stats.as_dict() for name, stats in sorted(report.families.items())},
    }


def resolve_range(args: argparse.Namespace) -> tuple[date, date]:
    today = datetime.now(UTC).date()
    if args.start is not None or args.end is not None:
        start = args.start or today
        end = args.end or (today + timedelta(days=1))
    else:
        end = today + timedelta(days=1)
        start = end - timedelta(days=max(1, int(args.days)))

    if end <= start:
        raise SystemExit(
            f"Intervalle invalide : start={start} end={end} (end doit être après start)"
        )
    return start, end


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Valide la normalisation BOAMP sur une fenêtre, sans écrire en base."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help="Nombre de jours à valider, aujourd'hui inclus (défaut : 90).",
    )
    parser.add_argument("--start", type=date.fromisoformat, help="Début inclus (YYYY-MM-DD).")
    parser.add_argument("--end", type=date.fromisoformat, help="Fin exclue (YYYY-MM-DD).")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Nombre maximum d'avis analysés au total.",
    )
    parser.add_argument(
        "--sample-per-day",
        type=int,
        default=None,
        help="Nombre maximum d'avis analysés par jour (échantillon rapide).",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Écrit le rapport complet en JSON à ce chemin.",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Arrête au premier jour en échec (défaut : continuer).",
    )
    return parser.parse_args(argv)


async def _main(args: argparse.Namespace) -> int:
    start, end = resolve_range(args)
    report = await validate_range(
        start,
        end,
        max_records=args.limit,
        sample_per_day=args.sample_per_day,
        continue_on_error=not bool(args.stop_on_error),
    )
    print(render_report(report))

    if args.json_out is not None:
        args.json_out.write_text(
            json.dumps(report_to_dict(report), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\nRapport JSON : {args.json_out}")

    return 1 if report.errors else 0


def main(argv: Sequence[str] | None = None) -> int:
    configure_logging()
    args = parse_args(argv)
    try:
        return asyncio.run(_main(args))
    except Exception:
        logger.exception("validation_failed")
        return 1


def _pct(value: int, total: int) -> float:
    return round(100 * value / total, 1) if total else 0.0


def _family(record: Mapping[str, Any]) -> str:
    value = record.get("famille")
    if isinstance(value, (list, tuple)) and value:
        value = value[0]
    text = str(value).strip().upper() if value is not None else ""
    return text if text in FAMILIES else "INCONNU"


def _source_id(record: Mapping[str, Any]) -> str:
    for key in ("idweb", "id"):
        value = record.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return "?"


if __name__ == "__main__":
    raise SystemExit(main())
