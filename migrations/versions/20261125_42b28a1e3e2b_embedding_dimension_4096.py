"""embedding dimension 4096

Revision ID: 42b28a1e3e2b
Revises: 64f3ccc261b9
Create Date: 2026-11-25 19:01:51.747134+00:00

"""

from __future__ import annotations

from collections.abc import Sequence

import pgvector
from alembic import op

revision: str = "42b28a1e3e2b"
down_revision: str | None = "64f3ccc261b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Les vecteurs de l'ancien modèle (1024 dims) ne sont pas comparables aux
    # nouveaux (4096 dims) : on les invalide avant de changer le type.
    op.execute("UPDATE notices SET embedding = NULL")
    op.alter_column(
        "notices",
        "embedding",
        existing_type=pgvector.sqlalchemy.vector.VECTOR(dim=1024),
        type_=pgvector.sqlalchemy.vector.VECTOR(dim=4096),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.execute("UPDATE notices SET embedding = NULL")
    op.alter_column(
        "notices",
        "embedding",
        existing_type=pgvector.sqlalchemy.vector.VECTOR(dim=4096),
        type_=pgvector.sqlalchemy.vector.VECTOR(dim=1024),
        existing_nullable=True,
    )
