from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core.db import check_database

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def client() -> TestClient:
    if not asyncio.run(check_database()):
        pytest.skip("Postgres indisponible")
    with TestClient(app) as test_client:
        yield test_client


def test_filters_expose_presets_regions_and_sorts(client: TestClient) -> None:
    response = client.get("/api/v1/filters")

    assert response.status_code == 200
    body = response.json()
    assert len(body["presets"]) == 7
    assert len(body["regions"]) == 18
    assert {sort["value"] for sort in body["sorts"]} == {"recent", "deadline", "amount"}
    assert body["presets"][0]["spec"]["hard"]["cpv_divisions"]


def test_notice_list_has_pagination_and_facets(client: TestClient) -> None:
    response = client.get(
        "/api/v1/notices",
        params={"page_size": 2, "open_only": "false"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert len(body["items"]) <= 2
    assert body["total"] >= len(body["items"])
    assert set(body["facets"]) == {
        "families",
        "market_types",
        "procedure_types",
        "departments",
        "cpv_divisions",
        "amount_ranges",
    }
    if body["total"] > 0:
        assert body["facets"]["families"]
        assert all(facet["count"] > 0 for facet in body["facets"]["families"])


def test_open_only_reduces_or_keeps_total(client: TestClient) -> None:
    all_notices = client.get("/api/v1/notices", params={"page_size": 1, "open_only": "false"})
    open_notices = client.get("/api/v1/notices", params={"page_size": 1, "open_only": "true"})

    assert all_notices.status_code == 200
    assert open_notices.status_code == 200
    assert open_notices.json()["total"] <= all_notices.json()["total"]


def test_preset_filters_are_applied(client: TestClient) -> None:
    response = client.get(
        "/api/v1/notices",
        params={"preset": "travaux-batiment", "page_size": 5, "open_only": "false"},
    )

    assert response.status_code == 200
    body = response.json()
    if body["total"] == 0:
        pytest.skip("base sans données")
    assert body["items"]
    for item in body["items"]:
        assert "45" in item["cpv_divisions"]
        assert item["market_type"] is None or "TRAVAUX" in item["market_type"]


def test_region_filter_accepts_french_names(client: TestClient) -> None:
    response = client.get(
        "/api/v1/notices",
        params={"regions": "Île-de-France", "page_size": 5, "open_only": "false"},
    )

    assert response.status_code == 200
    body = response.json()
    if body["total"] == 0:
        pytest.skip("base sans données")
    idf = {"75", "77", "78", "91", "92", "93", "94", "95"}
    for item in body["items"]:
        assert idf.intersection(item["departments"])


def test_keyword_and_amount_filters(client: TestClient) -> None:
    response = client.get(
        "/api/v1/notices",
        params={
            "q": "rénovation énergétique",
            "min_amount": 100_000,
            "include_unknown": "true",
            "page_size": 5,
            "open_only": "false",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 0
    for item in body["items"]:
        assert item["amount_eur"] is None or item["amount_eur"] >= 100_000


def test_detail_by_uuid_and_source_id(client: TestClient) -> None:
    listing = client.get(
        "/api/v1/notices",
        params={"page_size": 1, "open_only": "false"},
    ).json()
    if not listing["items"]:
        pytest.skip("base sans données")

    item = listing["items"][0]
    by_uuid = client.get(f"/api/v1/notices/{item['id']}")
    by_source = client.get(f"/api/v1/notices/{item['source_id']}")

    assert by_uuid.status_code == 200
    assert by_source.status_code == 200
    assert by_uuid.json()["id"] == by_source.json()["id"]
    assert "description" in by_uuid.json()
    assert "lots" in by_uuid.json()


def test_invalid_filters_and_missing_notice_are_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/notices", params={"cpv_codes": "123"}).status_code == 422
    assert client.get("/api/v1/notices", params={"regions": "Atlantide"}).status_code == 422
    assert client.get("/api/v1/notices", params={"preset": "inconnu"}).status_code == 404
    assert client.get("/api/v1/notices/00000000-0000-0000-0000-000000000000").status_code == 404
