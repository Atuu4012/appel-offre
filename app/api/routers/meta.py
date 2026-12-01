"""Métadonnées publiques de l'application (aucun secret)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["meta"])


class MetaResponse(BaseModel):
    name: str
    version: str
    sources: list[str]
    llm_model_cheap: str
    llm_model_strong: str
    embedding_model: str
    embedding_dim: int


@router.get("/meta", response_model=MetaResponse)
async def meta() -> MetaResponse:
    settings = get_settings()
    return MetaResponse(
        name=settings.app_name,
        version="0.1.0",
        sources=["BOAMP"],
        llm_model_cheap=settings.llm_model_cheap,
        llm_model_strong=settings.llm_model_strong,
        embedding_model=settings.embedding_model,
        embedding_dim=settings.embedding_dim,
    )
