from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.main import app


def test_root() -> None:
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "Veille Marchés"


def test_health_without_database(monkeypatch) -> None:
    async def fake_check() -> bool:
        return False

    monkeypatch.setattr("app.api.routers.health.check_database", fake_check)
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "unavailable"


def test_ready_returns_503_without_database(monkeypatch) -> None:
    async def fake_check() -> bool:
        return False

    monkeypatch.setattr("app.api.routers.health.check_database", fake_check)
    with TestClient(app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_meta(monkeypatch) -> None:
    async def fake_check() -> bool:
        return True

    monkeypatch.setattr("app.api.routers.health.check_database", fake_check)
    with TestClient(app) as client:
        response = client.get("/api/v1/meta")
    assert response.status_code == 200
    body = response.json()
    assert body["sources"] == ["BOAMP"]
    assert body["embedding_dim"] == 4096
