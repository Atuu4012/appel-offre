from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.ingestion import validation
from app.ingestion.normalize import NormalizedNotice
from app.ingestion.validation import (
    FamilyStats,
    ValidationReport,
    render_report,
    report_to_dict,
)


def test_family_stats_count_coverage_and_lot_anomalies() -> None:
    stats = FamilyStats()
    stats.observe(
        NormalizedNotice(
            description="Prestations",
            amount_eur=Decimal("1000.00"),
            cpv_codes=["45232130"],
            nuts_codes=["FR101"],
            lots=[{"number": "1"}, {"number": "1"}, {"number": None}],
            is_defense=True,
        ),
        "eforms",
    )

    assert stats.total == 1
    assert stats.description == 1
    assert stats.cpv == 1
    assert stats.amount == 1
    assert stats.nuts == 1
    assert stats.lots == 1
    assert stats.defense == 1
    assert stats.lots_without_number == 1
    assert stats.duplicate_lot_numbers == 1
    assert stats.schemas["eforms"] == 1
    assert stats.as_dict()["cpv_pct"] == 100.0


def test_report_observes_records_by_family() -> None:
    today = datetime.now(UTC).date()
    report = ValidationReport(start=today, end=today)
    record = {
        "idweb": "26-000001",
        "famille": "FNS",
        "perimetre": "FNSimple",
        "donnees": json.dumps(
            {
                "FNSimple": {
                    "initial": {
                        "natureMarche": {
                            "description": "Voirie",
                            "codeCPV": {"objetPrincipal": {"classPrincipale": "45232130"}},
                            "valeurEstimee": {"@devise": "EUR", "valeur": "500000"},
                        }
                    }
                }
            }
        ),
    }

    report.observe(record)

    assert report.records == 1
    assert report.errors == []
    stats = report.families["FNS"]
    assert stats.total == 1
    assert stats.cpv == 1
    assert stats.amount == 1
    assert stats.schemas["legacy"] == 1


def test_report_captures_normalization_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(record: object) -> NormalizedNotice:
        raise RuntimeError("boom")

    monkeypatch.setattr(validation, "normalize_notice", boom)
    today = datetime.now(UTC).date()
    report = ValidationReport(start=today, end=today)

    report.observe({"idweb": "26-000002", "famille": "JOUE"})

    assert report.records == 1
    assert len(report.errors) == 1
    assert report.errors[0]["source_id"] == "26-000002"
    assert "boom" in report.errors[0]["error"]
    assert report.families["JOUE"].errors == 1


def test_render_and_serialize_report() -> None:
    today = date.today()
    report = ValidationReport(start=today, end=today)
    report.records = 2
    report.family("JOUE").total = 2
    report.family("JOUE").cpv = 2
    report.family("JOUE").amount = 1
    report.family("JOUE").defense = 1

    rendered = render_report(report)
    payload = report_to_dict(report)

    assert "JOUE" in rendered
    assert "Erreurs de normalisation : 0" in rendered
    assert payload["records"] == 2
    assert payload["families"]["JOUE"]["cpv_pct"] == 100.0
    assert payload["families"]["JOUE"]["amount_pct"] == 50.0
    assert payload["families"]["JOUE"]["defense"] == 1
