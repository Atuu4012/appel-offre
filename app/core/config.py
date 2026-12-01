"""Configuration centralisée (pydantic-settings).

Le fichier .env est lu à la racine du dépôt. Les variables sont aussi exportées
dans os.environ pour les libs qui n'utilisent pas pydantic-settings
(LangChain, LangSmith, OpenTelemetry).
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Veille Marchés"
    app_env: str = "dev"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000"]

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/veillemarches"

    # LLM (OpenRouter)
    openrouter_api_key: str = ""
    llm_model_cheap: str = "openrouter:nvidia/nemotron-3.5-lightning:free"
    llm_model_strong: str = "openrouter:baidu/ernie-5.5-flash-preview:free"
    llm_temperature: float = 0.0
    max_daily_llm_usd: float = 2.0

    # Embeddings (OpenRouter par défaut, ou modèle local HuggingFace)
    embedding_model: str = "openrouter:nvidia/nemotron-3.5-embed-8b:free"
    embedding_dim: int = 4096
    embedding_batch_size: int = 128
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # Observabilité
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "veille-marches-dev"
    langsmith_endpoint: str = "https://api.smith.langchain.com"

    # Sources
    boamp_base_url: str = "https://boamp-datadila.opendatasoft.com/api/explore/v2.1"
    boamp_dataset: str = "boamp"
    boamp_page_size: int = 100
    boamp_timeout_seconds: float = 30.0
    boamp_max_retries: int = 4
    boamp_max_offset: int = 9_900

    @property
    def is_dev(self) -> bool:
        return self.app_env in {"dev", "test", "local"}

    def export_env(self) -> None:
        """Rend les secrets visibles aux SDK qui lisent os.environ."""
        mapping = {
            "OPENROUTER_API_KEY": self.openrouter_api_key,
            "LANGSMITH_API_KEY": self.langsmith_api_key,
            "LANGSMITH_PROJECT": self.langsmith_project,
            "LANGSMITH_ENDPOINT": self.langsmith_endpoint,
            "LANGSMITH_TRACING": "true" if self.langsmith_tracing else "false",
        }
        for key, value in mapping.items():
            if value:
                os.environ.setdefault(key, value)


@lru_cache
def get_settings() -> Settings:
    load_dotenv(override=False)
    settings = Settings()
    settings.export_env()
    return settings
