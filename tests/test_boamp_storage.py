from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.ingestion.storage import (
    InvalidBoampRecord,
    as_str_list,
    canonical_hash,
    notice_values,
    parse_date,
    parse_datetime,
)
from app.models.notice import Notice


def make_record(**overrides: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "idweb": "26-113929",
        "id": "26_113929",
        "objet": "  Aménagement intérieur de l'accueil  ",
        "code_departement": ["89"],
        "datelimitereponse": "2027-01-05T12:00:00+00:00",
        "nomacheteur": "CPAM DE L'YONNE",
        "type_procedure": "OUVERT",
        "procedure_libelle": "Procédure Ouverte",
        "type_marche": ["SERVICES", "FOURNITURES"],
        "nature": "APPEL_OFFRE",
        "famille": "JOUE",
        "dateparution": "2026-11-26",
        "datefindiffusion": "2027-02-20",
        "url_avis": "https://www.boamp.fr/pages/avis/?q=idweb:26-113929",
        "donnees": '{"EFORMS": {"ContractNotice": {}}}',
    }
    record.update(overrides)
    return record


def test_notice_values_maps_flat_fields() -> None:
    values = notice_values(make_record())

    assert values["source"] == "boamp"
    assert values["source_id"] == "26-113929"
    assert values["idweb"] == "26-113929"
    assert values["family"] == "JOUE"
    assert values["notice_type"] == "APPEL_OFFRE"
    assert values["procedure_type"] == "OUVERT"
    assert values["market_type"] == "SERVICES,FOURNITURES"
    assert values["title"] == "Aménagement intérieur de l'accueil"
    assert values["description"] is None
    assert values["buyer_name_raw"] == "CPAM DE L'YONNE"
    assert values["publication_date"] == date(2026, 11, 26)
    assert values["deadline_at"] == datetime(2027, 1, 5, 12, 0, tzinfo=UTC)
    assert values["amount_eur"] is None
    assert values["departments"] == ["89"]
    assert values["cpv_codes"] == []
    assert values["cpv_divisions"] == []
    assert values["cpv_classes"] == []
    assert values["nuts_codes"] == []
    assert values["lots"] is None
    assert values["is_defense"] is False
    assert values["defense_reason"] is None
    assert values["raw"]["idweb"] == "26-113929"


def test_content_hash_is_stable_across_key_order() -> None:
    first = make_record()
    second = dict(reversed(list(make_record().items())))

    assert canonical_hash(first) == canonical_hash(second)
    assert len(canonical_hash(first)) == 64


def test_missing_title_uses_placeholder() -> None:
    values = notice_values(make_record(objet="   "))
    assert values["title"] == "(sans objet)"


def test_flat_fields_are_cleaned_from_html_entities() -> None:
    values = notice_values(
        make_record(
            objet="Travaux <br /> &amp; entretien",
            nomacheteur="Ville d&#039;Agen",
        )
    )

    assert values["title"] == "Travaux & entretien"
    assert values["buyer_name_raw"] == "Ville d'Agen"


def test_source_id_falls_back_to_id() -> None:
    values = notice_values(make_record(idweb=None))
    assert values["source_id"] == "26_113929"
    assert values["idweb"] is None


def test_record_without_identifier_is_rejected() -> None:
    with pytest.raises(InvalidBoampRecord):
        notice_values(make_record(idweb=None, id=None))


def test_as_str_list_accepts_array_json_string_and_scalar() -> None:
    assert as_str_list(["47", " 75 "]) == ["47", "75"]
    assert as_str_list("['47', '75']") == ["47", "75"]
    assert as_str_list('["47"]') == ["47"]
    assert as_str_list("47,75") == ["47", "75"]
    assert as_str_list("47") == ["47"]
    assert as_str_list(None) == []
    assert as_str_list(["47", "47"]) == ["47"]


def test_parse_datetime_date_only_is_end_of_day_utc() -> None:
    assert parse_datetime("2027-01-05") == datetime(2027, 1, 5, 23, 59, 59, tzinfo=UTC)


def test_parse_datetime_naive_is_considered_utc() -> None:
    assert parse_datetime("2027-01-05T12:00:00") == datetime(2027, 1, 5, 12, 0, tzinfo=UTC)


def test_parse_invalid_values_return_none() -> None:
    assert parse_date("not-a-date") is None
    assert parse_datetime("not-a-date") is None
    assert parse_date(None) is None
    assert parse_datetime("") is None


def test_optional_jsonb_columns_store_none_as_sql_null() -> None:
    # Sinon SQLAlchemy insère le JSON `null`, et `count(lots)` compte la ligne
    # comme si elle avait des lots.
    for column in (Notice.lots, Notice.raw, Notice.enrichment):
        assert getattr(column.type, "none_as_null", False) is True
