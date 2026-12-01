"""Healthchecks : liveness et readiness."""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.db import check_database

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    database: str
    env: str
    version: str


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    db_ok = await check_database()
    return HealthResponse(
        status="ok",
        database="ok" if db_ok else "unavailable",
        env=settings.app_env,
        version="0.1.0",
    )


@router.get(
    "/health/ready",
    response_model=HealthResponse,
    responses={503: {"description": "Base de données indisponible"}},
)
async def ready(response: Response) -> HealthResponse:
    settings = get_settings()
    db_ok = await check_database()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        status="ready" if db_ok else "not_ready",
        database="ok" if db_ok else "unavailable",
        env=settings.app_env,
        version="0.1.0",
    )
