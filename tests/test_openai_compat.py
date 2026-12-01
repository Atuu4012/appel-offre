from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.main import app
from app.core.config import get_settings
from app.llm.names import normalize_model_name


def test_v1_models_lists_configured_models() -> None:
    with TestClient(app) as client:
        response = client.get("/v1/models")

    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "list"

    ids = [item["id"] for item in body["data"]]
    assert ids
    assert all(item["object"] == "model" for item in body["data"])
    assert all(not model_id.startswith("openrouter:") for model_id in ids)

    settings = get_settings()
    assert normalize_model_name(settings.llm_model_cheap) in ids
    assert normalize_model_name(settings.llm_model_strong) in ids
