"""lots JSON null → SQL NULL

Revision ID: 9f1c2a7d4b6e
Revises: 42b28a1e3e2b
Create Date: 2026-11-30 18:00:00+00:00

Le type JSONB de SQLAlchemy sérialisait ``None`` en JSON ``null`` lors des
insertions en masse. ``lots = 'null'::jsonb`` n'est pas SQL NULL : les compteurs
``count(lots)`` et ``jsonb_array_length(lots)`` étaient donc faux. Le modèle
utilise désormais ``JSONB(none_as_null=True)`` ; cette migration nettoie les
lignes existantes.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "9f1c2a7d4b6e"
down_revision: str | None = "42b28a1e3e2b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for column in ("lots", "raw", "enrichment"):
        op.execute(f"UPDATE notices SET {column} = NULL WHERE {column} = 'null'::jsonb")


def downgrade() -> None:
    # Irréversible sans réintroduire des JSON null volontairement.
    pass
