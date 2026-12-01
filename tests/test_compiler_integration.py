from __future__ import annotations

import pytest

from app.core.db import check_database, get_session_factory
from app.matching.compiler import compile_count, compile_query
from app.matching.filters import PRESETS
from app.matching.schemas import AmountRange, HardFilters, QuerySpec

pytestmark = pytest.mark.integration


async def test_every_preset_executes_against_postgres() -> None:
    if not await check_database():
        pytest.skip("Postgres indisponible")

    async with get_session_factory()() as session:
        for preset in PRESETS:
            total = (await session.execute(compile_count(preset.spec))).scalar_one()
            assert total >= 0


async def test_complex_spec_executes_and_paginates() -> None:
    if not await check_database():
        pytest.skip("Postgres indisponible")

    spec = QuerySpec(
        hard=HardFilters(
            cpv_divisions=["45"],
            regions=["Occitanie"],
            amount=AmountRange(min=100_000, include_unknown=True),
            procedure_types=["OUVERT", "ADAPTE"],
            exclude_defense=True,
            keywords_any=["travaux"],
        ),
        interpretation="Travaux en Occitanie, montant supérieur à 100 k€",
    )

    async with get_session_factory()() as session:
        total = (await session.execute(compile_count(spec))).scalar_one()
        rows = (await session.execute(compile_query(spec, limit=5, sort="amount"))).scalars().all()

    assert total >= 0
    assert len(rows) <= 5
