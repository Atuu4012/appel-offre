"""Tracing LangSmith unique pour les deux frameworks.

- LangChain : auto-tracing via LANGSMITH_TRACING / LANGSMITH_API_KEY.
- Pydantic AI : instrumentation OpenTelemetry exportée vers LangSmith.
"""

from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_configured = False


def configure_tracing() -> bool:
    """Idempotent. Retourne True si le tracing a été activé."""
    global _configured
    if _configured:
        return True

    settings = get_settings()
    if not settings.langsmith_tracing or not settings.langsmith_api_key:
        logger.info("langsmith_tracing_disabled")
        return False

    try:
        from langsmith.integrations.otel import configure as configure_langsmith_otel
        from pydantic_ai import Agent

        configure_langsmith_otel()
        Agent.instrument_all()
    except Exception:
        logger.exception("langsmith_tracing_setup_failed")
        return False

    _configured = True
    logger.info("langsmith_tracing_enabled", project=settings.langsmith_project)
    return True
