from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import delete, select

from app.core.db import check_database, get_session_factory
from app.ingestion.storage import canonical_hash, store_records
from app.models.notice import Notice

pytestmark = pytest.mark.integration


def make_record(source_id: str) -> dict[str, Any]:
    return {
        "idweb": source_id,
        "id": source_id.replace("-", "_"),
        "objet": "Test J2 — stockage brut",
        "code_departement": ["75"],
        "datelimitereponse": "2027-01-05T12:00:00+00:00",
        "nomacheteur": "ACHETEUR DE TEST",
        "type_procedure": "OUVERT",
        "type_marche": ["SERVICES"],
        "nature": "APPEL_OFFRE",
        "famille": "JOUE",
        "dateparution": "2026-11-26",
        "url_avis": "https://www.boamp.fr/pages/avis/?q=test",
        "donnees": '{"EFORMS": {}}',
    }


async def test_store_records_is_idempotent_and_preserves_enrichment() -> None:
    if not await check_database():
        pytest.skip("Postgres indisponible")

    source_id = f"test-j2-{uuid.uuid4()}"
    record = make_record(source_id)
    session_factory = get_session_factory()

    try:
        # Deux doublons dans le même lot : une insertion, un skip.
        async with session_factory() as session:
            first = await store_records(session, [record, record])
            await session.commit()
        assert (first.inserted, first.updated, first.skipped) == (1, 0, 1)

        # Réingestion à l'identique : aucun changement.
        async with session_factory() as session:
            second = await store_records(session, [record])
            await session.commit()
        assert (second.inserted, second.updated, second.skipped) == (0, 0, 1)

        # Simule un enrichissement J3 avant une réingestion modifiée.
        async with session_factory() as session:
            row = (
                await session.execute(select(Notice).where(Notice.source_id == source_id))
            ).scalar_one()
            row.cpv_codes = ["12345678"]
            row.cpv_divisions = ["12"]
            row.cpv_classes = ["1234"]
            row.nuts_codes = ["FR101"]
            row.amount_eur = Decimal("999.99")
            row.lots = [{"number": "1", "title": "Lot de test"}]
            row.is_defense = True
            row.defense_reason = "test"
            await session.commit()

        changed = {**record, "objet": "Titre mis à jour"}
        async with session_factory() as session:
            third = await store_records(session, [changed])
            await session.commit()
        assert (third.inserted, third.updated, third.skipped) == (0, 1, 0)

        async with session_factory() as session:
            row = (
                await session.execute(select(Notice).where(Notice.source_id == source_id))
            ).scalar_one()
            assert row.title == "Titre mis à jour"
            assert row.cpv_codes == ["12345678"]
            assert row.cpv_divisions == ["12"]
            assert row.cpv_classes == ["1234"]
            assert row.nuts_codes == ["FR101"]
            assert row.amount_eur == Decimal("999.99")
            assert row.lots == [{"number": "1", "title": "Lot de test"}]
            assert row.is_defense is True
            assert row.defense_reason == "test"
            assert row.content_hash == canonical_hash(changed)
    finally:
        async with session_factory() as session:
            await session.execute(delete(Notice).where(Notice.source_id == source_id))
            await session.commit()
