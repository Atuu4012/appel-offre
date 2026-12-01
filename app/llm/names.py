"""Normalisation des identifiants de modèles.

Pydantic AI accepte la forme `openrouter:<slug>` dans les chaînes de modèle,
mais `OpenRouterModel` et `ChatOpenRouter` attendent le slug brut.
On accepte donc les deux formes dans la configuration.
"""

from __future__ import annotations

PROVIDER_PREFIX = "openrouter:"


def normalize_model_name(model: str) -> str:
    """Retire le préfixe `openrouter:` s'il est présent."""
    name = model.strip()
    if name.startswith(PROVIDER_PREFIX):
        return name[len(PROVIDER_PREFIX) :]
    return name
