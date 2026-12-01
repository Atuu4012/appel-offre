"""Fabriques de modèles : Pydantic AI (raisonnement) et LangChain (retrieval).

Un seul fournisseur (OpenRouter), deux clients spécialisés. Les schémas Pydantic
restent la source unique de vérité, quel que soit le framework appelant.
"""

from __future__ import annotations

from typing import Literal

from langchain_openrouter import ChatOpenRouter
from pydantic_ai.models.openrouter import OpenRouterModel
from pydantic_ai.providers.openrouter import OpenRouterProvider

from app.core.config import get_settings
from app.llm.names import normalize_model_name

ModelTier = Literal["cheap", "strong"]


def _api_key() -> str:
    key = get_settings().openrouter_api_key
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY manquante. Renseigne-la dans .env (voir .env.example)."
        )
    return key


def resolve_model_name(tier: ModelTier = "cheap") -> str:
    """Slug OpenRouter, sans préfixe `openrouter:`."""
    settings = get_settings()
    raw = settings.llm_model_cheap if tier == "cheap" else settings.llm_model_strong
    return normalize_model_name(raw)


def build_agent_model(tier: ModelTier = "cheap") -> OpenRouterModel:
    """Modèle pour les agents Pydantic AI (sorties structurées, retries)."""
    return OpenRouterModel(
        resolve_model_name(tier),
        provider=OpenRouterProvider(api_key=_api_key()),
    )


def build_chat_model(tier: ModelTier = "cheap") -> ChatOpenRouter:
    """Modèle pour les chaînes LCEL / évaluations LangChain."""
    settings = get_settings()
    return ChatOpenRouter(
        model_name=resolve_model_name(tier),
        temperature=settings.llm_temperature,
        max_retries=2,
    )
