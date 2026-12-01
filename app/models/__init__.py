"""Modèles SQLAlchemy. Importer ce module enregistre toutes les tables."""

from app.models.alert import Alert, AlertMatch
from app.models.base import Base
from app.models.llm import IngestionRun, LlmUsage, Qualification
from app.models.notice import Buyer, Notice
from app.models.user import MagicLink, User

__all__ = [
    "Alert",
    "AlertMatch",
    "Base",
    "Buyer",
    "IngestionRun",
    "LlmUsage",
    "MagicLink",
    "Notice",
    "Qualification",
    "User",
]
