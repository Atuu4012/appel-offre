from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.matching.schemas import (
    AmountRange,
    HardFilters,
    MarketType,
    QuerySpec,
    SemanticQuery,
    compute_query_hash,
)


def make_spec(**hard_kwargs: object) -> QuerySpec:
    return QuerySpec(
        hard=HardFilters(**hard_kwargs),
        semantic=SemanticQuery(text="maintenance de serveurs pour collectivités"),
        confidence=0.8,
        interpretation="Maintenance de serveurs, acheteurs publics, hors défense",
    )


def test_valid_spec() -> None:
    spec = make_spec(
        cpv_divisions=["72"],
        departments=["75", "2A"],
        amount=AmountRange(min=10_000, max=200_000),
        market_types=[MarketType.SERVICES],
        exclude_defense=True,
    )
    assert spec.version == "1.0"
    assert spec.hard.departments == ["75", "2A"]
    assert spec.hard.amount is not None
    assert spec.hard.amount.max == 200_000


@pytest.mark.parametrize("code", ["72", "1234567", "123456789", "ABCDEFGH"])
def test_invalid_cpv_code_rejected(code: str) -> None:
    with pytest.raises(ValidationError):
        HardFilters(cpv_codes=[code])


@pytest.mark.parametrize("dept", ["7", "75000", "ZZ", "2C"])
def test_invalid_department_rejected(dept: str) -> None:
    with pytest.raises(ValidationError):
        HardFilters(departments=[dept])


def test_amount_bounds_rejected() -> None:
    with pytest.raises(ValidationError):
        AmountRange(min=100, max=50)


def test_deadline_order_rejected() -> None:
    from datetime import date

    with pytest.raises(ValidationError):
        HardFilters(deadline_after=date(2027, 1, 2), deadline_before=date(2027, 1, 1))


def test_empty_spec() -> None:
    spec = QuerySpec(interpretation="Tous les avis publiés")
    assert spec.is_empty() is True


def test_hash_is_stable_and_sensitive() -> None:
    spec = make_spec(cpv_divisions=["72"])
    first = compute_query_hash(spec, prompt_version="v1", model="model-a")
    second = compute_query_hash(spec, prompt_version="v1", model="model-a")
    third = compute_query_hash(spec, prompt_version="v1", model="model-b")
    assert first == second
    assert first != third


def test_duplicates_are_removed() -> None:
    hard = HardFilters(cpv_codes=["72000000", "72000000"], departments=["75", "75"])
    assert hard.cpv_codes == ["72000000"]
    assert hard.departments == ["75"]
