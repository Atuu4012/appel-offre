from __future__ import annotations

import httpx
import pytest
import respx

from app.core.config import get_settings
from app.llm.embeddings import OpenRouterEmbeddings, build_embeddings

URL = "https://openrouter.ai/api/v1/embeddings"


def make_embeddings(batch_size: int = 128, dim: int = 4) -> OpenRouterEmbeddings:
    return OpenRouterEmbeddings(
        model="openrouter:nvidia/nemotron-3.5-embed-8b:free",
        api_key="test-key",
        dim=dim,
        batch_size=batch_size,
    )


def test_embedding_dim_matches_database() -> None:
    from app.models.notice import EMBEDDING_DIM

    assert EMBEDDING_DIM == get_settings().embedding_dim == 4096


def test_factory_selects_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeSettings:
        embedding_model = "openrouter:nvidia/nemotron-3.5-embed-8b:free"
        openrouter_api_key = "test-key"
        embedding_dim = 4096
        openrouter_base_url = "https://openrouter.ai/api/v1"
        embedding_batch_size = 64

    monkeypatch.setattr("app.llm.embeddings.get_settings", lambda: FakeSettings())
    embeddings = build_embeddings()
    assert isinstance(embeddings, OpenRouterEmbeddings)
    assert embeddings.model == "nvidia/nemotron-3.5-embed-8b:free"
    assert embeddings.dim == 4096
    assert embeddings.batch_size == 64


@respx.mock
def test_embed_documents_batches_and_preserves_order() -> None:
    route = respx.post(URL)
    route.side_effect = [
        httpx.Response(
            200,
            json={
                "data": [
                    {"index": 1, "embedding": [0.2, 0.2, 0.2, 0.2]},
                    {"index": 0, "embedding": [0.1, 0.1, 0.1, 0.1]},
                ]
            },
        ),
        httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": [0.3, 0.3, 0.3, 0.3]}]},
        ),
    ]

    vectors = make_embeddings(batch_size=2).embed_documents(["a", "b", "c"])

    assert vectors == [[0.1] * 4, [0.2] * 4, [0.3] * 4]
    assert route.call_count == 2
    assert route.calls[0].request.headers["Authorization"] == "Bearer test-key"


@respx.mock
def test_dimension_mismatch_raises() -> None:
    respx.post(URL).mock(
        return_value=httpx.Response(
            200, json={"data": [{"index": 0, "embedding": [0.1, 0.2, 0.3]}]}
        )
    )

    with pytest.raises(ValueError, match="Dimension inattendue"):
        make_embeddings(dim=4).embed_query("test")


@respx.mock
def test_retries_on_rate_limit() -> None:
    route = respx.post(URL)
    route.side_effect = [
        httpx.Response(429, headers={"retry-after": "0"}, text="rate limited"),
        httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.5, 0.5, 0.5, 0.5]}]}),
    ]

    assert make_embeddings().embed_query("test") == [0.5] * 4
    assert route.call_count == 2


@respx.mock
def test_non_retryable_error_raises_immediately() -> None:
    route = respx.post(URL).mock(return_value=httpx.Response(401, text="unauthorized"))

    with pytest.raises(RuntimeError, match="HTTP 401"):
        make_embeddings().embed_query("test")
    assert route.call_count == 1
