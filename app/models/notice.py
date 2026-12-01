"""Avis d'appel d'offres et acheteurs."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

EMBEDDING_DIM = 4096


class Buyer(Base, TimestampMixin):
    __tablename__ = "buyers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    normalized_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str | None] = mapped_column(String(32))
    department: Mapped[str | None] = mapped_column(String(3))
    siret: Mapped[str | None] = mapped_column(String(14))

    notices: Mapped[list[Notice]] = relationship(back_populates="buyer")


class Notice(Base, TimestampMixin):
    __tablename__ = "notices"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_notices_source_source_id"),
        Index("ix_notices_cpv_codes", "cpv_codes", postgresql_using="gin"),
        Index("ix_notices_cpv_divisions", "cpv_divisions", postgresql_using="gin"),
        Index("ix_notices_cpv_classes", "cpv_classes", postgresql_using="gin"),
        Index("ix_notices_departments", "departments", postgresql_using="gin"),
        Index("ix_notices_deadline_at", "deadline_at"),
        Index("ix_notices_publication_date", "publication_date"),
        Index("ix_notices_amount_eur", "amount_eur"),
        Index("ix_notices_is_defense", "is_defense"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="boamp")
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    idweb: Mapped[str | None] = mapped_column(String(64), unique=True)
    family: Mapped[str | None] = mapped_column(String(16))
    notice_type: Mapped[str | None] = mapped_column(String(64))
    procedure_type: Mapped[str | None] = mapped_column(String(64))
    market_type: Mapped[str | None] = mapped_column(String(32))

    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    buyer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("buyers.id", ondelete="SET NULL"), index=True
    )
    buyer_name_raw: Mapped[str | None] = mapped_column(String(512))

    publication_date: Mapped[date | None] = mapped_column(Date)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    amount_eur: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    cpv_codes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    cpv_divisions: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    cpv_classes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    departments: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    nuts_codes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)

    is_defense: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    defense_reason: Mapped[str | None] = mapped_column(String(255))

    lots: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB(none_as_null=True))
    url: Mapped[str | None] = mapped_column(Text)
    raw: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    content_hash: Mapped[str | None] = mapped_column(String(64), index=True)

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))
    embedding_model: Mapped[str | None] = mapped_column(String(64))
    enrichment: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    enriched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    buyer: Mapped[Buyer | None] = relationship(back_populates="notices")
