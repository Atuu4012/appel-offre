from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql

from app.matching.compiler import (
    compile_count,
    compile_hard_filters,
    compile_query,
)
from app.matching.filters import PRESETS, get_preset
from app.matching.regions import REGIONS, UnknownRegion, get_region, normalize_region
from app.matching.schemas import (
    AmountRange,
    BuyerType,
    HardFilters,
    MarketType,
    ProcedureType,
    QuerySpec,
)
from app.models.notice import Notice


def as_sql(expression: object) -> str:
    return str(
        expression.compile(  # type: ignore[attr-defined]
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )


def make_spec(**hard_kwargs: object) -> QuerySpec:
    return QuerySpec(
        hard=HardFilters(**hard_kwargs),
        interpretation="Filtre de test compilé en SQL",
    )


def test_empty_filters_compile_to_true() -> None:
    assert as_sql(compile_hard_filters(HardFilters())) == "true"


def test_cpv_and_departments_use_overlap() -> None:
    sql = as_sql(
        compile_hard_filters(
            HardFilters(
                cpv_codes=["72000000"],
                cpv_divisions=["45"],
                departments=["75", "2A"],
            )
        )
    )

    assert "notices.cpv_codes && ARRAY['72000000']" in sql
    assert "notices.cpv_divisions && ARRAY['45']" in sql
    assert "notices.departments && ARRAY['75', '2A']" in sql


def test_amount_range_and_unknown() -> None:
    sql = as_sql(
        compile_hard_filters(
            HardFilters(amount=AmountRange(min=10_000, max=200_000, include_unknown=True))
        )
    )

    assert "notices.amount_eur >= 10000" in sql
    assert "notices.amount_eur <= 200000" in sql
    assert "notices.amount_eur IS NULL" in sql


def test_amount_without_bounds_is_ignored_even_with_unknown() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(amount=AmountRange(include_unknown=True))))
    assert sql == "true"


def test_region_matches_nuts_or_departments() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(regions=["Île-de-France"])))

    assert "notices.departments && ARRAY['75', '77', '78', '91', '92', '93', '94', '95']" in sql
    assert "array_to_string(notices.nuts_codes, ',')" in sql
    assert "FR1" in sql
    assert " OR " in sql


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ("11", "11"),
        ("ile-de-france", "11"),
        ("Île de France", "11"),
        ("IDF", "11"),
        ("paca", "93"),
        ("Provence-Alpes-Côte d'Azur", "93"),
        ("la réunion", "04"),
        ("1", "01"),
    ],
)
def test_region_normalization(raw: str, code: str) -> None:
    assert normalize_region(raw) == code


def test_region_is_stored_as_insee_code() -> None:
    assert HardFilters(regions=["Occitanie"]).regions == ["76"]


def test_unknown_region_is_rejected() -> None:
    with pytest.raises(ValidationError):
        HardFilters(regions=["Atlantide"])
    with pytest.raises(UnknownRegion):
        normalize_region("Atlantide")


def test_regions_reference_is_internally_consistent() -> None:
    assert len(REGIONS) == len({region.code for region in REGIONS.values()})
    for code, region in REGIONS.items():
        assert code == region.code
        assert region.departments
        assert region.nuts_prefixes
        assert get_region(code) is region


def test_procedure_adapte_matches_legacy_map_code() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(procedure_types=[ProcedureType.ADAPTE])))

    assert "upper(notices.procedure_type) IN ('ADAPTE', 'PROCEDURE_ADAPTE')" in sql


def test_market_type_handles_comma_separated_values() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(market_types=[MarketType.SERVICES])))

    assert "upper(notices.market_type) IN ('SERVICES')" in sql
    assert "upper(notices.market_type) LIKE 'SERVICES," in sql
    assert ",SERVICES" in sql


def test_buyer_name_wildcards_are_escaped() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(buyer_names=["100%_public"])))

    assert "notices.buyer_name_raw ILIKE" in sql
    assert "100\\%%\\_public" in sql
    assert "ESCAPE '\\'" in sql


def test_buyer_types_are_or_ed() -> None:
    sql = as_sql(
        compile_hard_filters(HardFilters(buyer_types=[BuyerType.HOPITAL, BuyerType.COLLECTIVITE]))
    )

    assert "centre hospitalier" in sql
    assert "ville" in sql


def test_buyer_type_autre_excludes_known_patterns() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(buyer_types=[BuyerType.AUTRE])))

    assert "notices.buyer_name_raw IS NULL OR NOT (" in sql
    assert "centre hospitalier" in sql


def test_deadline_bounds_cover_the_whole_end_day() -> None:
    sql = as_sql(
        compile_hard_filters(
            HardFilters(
                deadline_after=date(2026, 12, 1),
                deadline_before=date(2026, 12, 15),
            )
        )
    )

    assert "notices.deadline_at >= '2026-12-01 00:00:00+00:00'" in sql
    assert "notices.deadline_at < '2026-12-16 00:00:00+00:00'" in sql


def test_published_after_and_defense_exclusion() -> None:
    sql = as_sql(
        compile_hard_filters(HardFilters(published_after=date(2026, 11, 1), exclude_defense=True))
    )

    assert "notices.publication_date >= '2026-11-01'" in sql
    assert "notices.is_defense IS false" in sql


def test_keywords_any_searches_title_and_description_with_or() -> None:
    sql = as_sql(compile_hard_filters(HardFilters(keywords_any=["serveurs", "réseau"])))

    assert "notices.title ILIKE" in sql
    assert "coalesce(notices.description, '') ILIKE" in sql
    assert " OR " in sql


def test_compile_query_is_paginated_and_ordered() -> None:
    spec = make_spec(cpv_divisions=["72"])
    sql = as_sql(compile_query(spec, limit=10, offset=5, sort="deadline"))

    assert "ORDER BY notices.deadline_at ASC NULLS LAST" in sql
    assert "LIMIT 10 OFFSET 5" in sql
    assert "FROM notices" in sql


@pytest.mark.parametrize("sort", ["recent", "deadline", "amount"])
def test_all_sort_orders_compile(sort: str) -> None:
    assert "ORDER BY" in as_sql(compile_query(make_spec(), sort=sort))  # type: ignore[arg-type]


def test_invalid_query_arguments_are_rejected() -> None:
    spec = make_spec()
    with pytest.raises(ValueError):
        compile_query(spec, limit=0)
    with pytest.raises(ValueError):
        compile_query(spec, offset=-1)
    with pytest.raises(ValueError):
        compile_query(spec, sort="inconnu")  # type: ignore[arg-type]


def test_compile_count_has_no_limit() -> None:
    sql = as_sql(compile_count(make_spec(cpv_divisions=["45"])))

    assert "SELECT count(*) AS count_1" in sql
    assert "LIMIT" not in sql


def test_extra_where_is_combined_for_query_and_count() -> None:
    extra = Notice.family == "FNS"
    spec = make_spec(cpv_divisions=["45"])

    query_sql = as_sql(compile_query(spec, extra_where=extra))
    count_sql = as_sql(compile_count(spec, extra_where=extra))

    assert "notices.cpv_divisions && ARRAY['45']" in query_sql
    assert "notices.family = 'FNS'" in query_sql
    assert "notices.family = 'FNS'" in count_sql


def test_preset_slugs_are_unique_and_retrievable() -> None:
    slugs = [preset.slug for preset in PRESETS]
    assert len(slugs) == len(set(slugs))
    for slug in slugs:
        assert get_preset(slug) is not None
    assert get_preset("inconnu") is None


def test_every_preset_compiles_and_has_a_french_description() -> None:
    for preset in PRESETS:
        assert preset.label
        assert preset.description
        assert as_sql(compile_hard_filters(preset.hard)) != "true"


def test_preset_semantic_text_respects_the_schema_minimum() -> None:
    for preset in PRESETS:
        if preset.spec.semantic is not None:
            assert len(preset.spec.semantic.text) >= 10
