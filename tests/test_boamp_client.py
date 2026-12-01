from __future__ import annotations

from datetime import date

import httpx
import pytest
import respx

from app.ingestion.boamp_client import BoampClient, BoampError, build_where, iter_days

BASE_URL = "https://boamp.test/api/explore/v2.1"
RECORDS_URL = f"{BASE_URL}/catalog/datasets/boamp/records"
DAY = date(2026, 11, 24)


def make_client(
    *,
    page_size: int = 2,
    max_offset: int = 9_900,
    max_retries: int = 2,
) -> BoampClient:
    return BoampClient(
        base_url=BASE_URL,
        dataset="boamp",
        page_size=page_size,
        max_retries=max_retries,
        max_offset=max_offset,
        backoff_base=0.0,
    )


def test_iter_days_is_end_exclusive() -> None:
    days = list(iter_days(date(2026, 11, 24), date(2026, 11, 27)))
    assert days == [date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 26)]
    assert list(iter_days(date(2026, 11, 27), date(2026, 11, 27))) == []


def test_build_where_uses_date_window() -> None:
    assert build_where(DAY) == (
        "dateparution >= date'2026-11-24' and dateparution < date'2026-11-25'"
    )


@respx.mock
async def test_iter_pages_paginates_until_total_count() -> None:
    route = respx.get(RECORDS_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={"total_count": 3, "results": [{"idweb": "1"}, {"idweb": "2"}]},
            ),
            httpx.Response(200, json={"total_count": 3, "results": [{"idweb": "3"}]}),
        ]
    )

    async with make_client() as client:
        pages = [page async for page in client.iter_pages(DAY)]

    assert pages == [[{"idweb": "1"}, {"idweb": "2"}], [{"idweb": "3"}]]
    assert route.call_count == 2

    first = route.calls[0].request
    second = route.calls[1].request
    assert first.url.params["offset"] == "0"
    assert second.url.params["offset"] == "2"
    assert first.url.params["limit"] == "2"
    assert first.url.params["where"] == build_where(DAY)
    assert first.url.params["order_by"] == "dateparution asc, idweb asc"


@respx.mock
async def test_retries_on_429_then_succeeds() -> None:
    route = respx.get(RECORDS_URL).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "0"}),
            httpx.Response(200, json={"total_count": 1, "results": [{"idweb": "x"}]}),
        ]
    )

    async with make_client() as client:
        page = await client.fetch_page(DAY)

    assert page.total_count == 1
    assert page.results == [{"idweb": "x"}]
    assert route.call_count == 2


@respx.mock
async def test_does_not_retry_on_400() -> None:
    route = respx.get(RECORDS_URL).mock(return_value=httpx.Response(400, text="bad query"))

    async with make_client() as client:
        with pytest.raises(BoampError, match="HTTP 400"):
            await client.fetch_page(DAY)

    assert route.call_count == 1


@respx.mock
async def test_stops_at_offset_cap() -> None:
    route = respx.get(RECORDS_URL).mock(
        return_value=httpx.Response(200, json={"total_count": 10, "results": [{"idweb": "1"}]})
    )

    async with make_client(page_size=1, max_offset=1) as client:
        pages = [page async for page in client.iter_pages(DAY)]

    assert pages == [[{"idweb": "1"}]]
    assert route.call_count == 1


@respx.mock
async def test_iter_range_covers_each_day() -> None:
    route = respx.get(RECORDS_URL).mock(
        return_value=httpx.Response(200, json={"total_count": 1, "results": [{"idweb": "1"}]})
    )

    async with make_client() as client:
        records = [record async for record in client.iter_range(DAY, date(2026, 11, 26))]

    assert records == [{"idweb": "1"}, {"idweb": "1"}]
    assert route.call_count == 2
    wheres = [call.request.url.params["where"] for call in route.calls]
    assert wheres == [build_where(DAY), build_where(date(2026, 11, 25))]
