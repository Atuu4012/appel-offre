"""Découverte compatible OpenAI (`GET /v1/models`).

Certains clients locaux (Open WebUI, Continue, scripts de test) sondent
`/v1/models` avant d'utiliser une API. On répond au format OpenAI avec les
modèles configurés, sans proxy ni secret : cette route sert uniquement à la
découverte. Les appels `/v1/chat/completions` ne sont volontairement pas
implémentés, l'application n'étant pas un serveur LLM.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.llm.names import normalize_model_name

router = APIRouter(tags=["openai-compat"])


class ModelCard(BaseModel):
    id: str
    object: str = "model"
    created: int = 0
    owned_by: str = "openrouter"


class ModelList(BaseModel):
    object: str = "list"
    data: list[ModelCard]


@router.get("/v1/models", response_model=ModelList)
async def list_models() -> ModelList:
    settings = get_settings()
    model_ids = {
        normalize_model_name(settings.llm_model_cheap),
        normalize_model_name(settings.llm_model_strong),
        normalize_model_name(settings.embedding_model),
    }
    return ModelList(data=[ModelCard(id=model_id) for model_id in sorted(model_ids)])
