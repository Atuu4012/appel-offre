"""Schémas HTTP de l'API notices.

L'API n'expose que des champs utiles au front : le brut BOAMP reste en base
et n'est jamais renvoyé. Les montants sont convertis en ``float`` pour un JSON
numérique, les dates restent ISO 8601.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.matching.schemas import QuerySpec
from app.models.notice import Notice


class NoticeListItem(BaseModel):
    id: UUID
    source_id: str
    family: str | None = None
    title: str
    buyer_name: str | None = None
    publication_date: date | None = None
    deadline_at: datetime | None = None
    amount_eur: float | None = None
    cpv_codes: list[str] = Field(default_factory=list)
    cpv_divisions: list[str] = Field(default_factory=list)
    departments: list[str] = Field(default_factory=list)
    is_defense: bool = False
    procedure_type: str | None = None
    market_type: str | None = None
    url: str | None = None
    lots_count: int = 0

    @classmethod
    def from_notice(cls, notice: Notice) -> NoticeListItem:
        return cls(
            id=notice.id,
            source_id=notice.source_id,
            family=notice.family,
            title=notice.title,
            buyer_name=notice.buyer_name_raw,
            publication_date=notice.publication_date,
            deadline_at=notice.deadline_at,
            amount_eur=float(notice.amount_eur) if notice.amount_eur is not None else None,
            cpv_codes=list(notice.cpv_codes or []),
            cpv_divisions=list(notice.cpv_divisions or []),
            departments=list(notice.departments or []),
            is_defense=notice.is_defense,
            procedure_type=notice.procedure_type,
            market_type=notice.market_type,
            url=notice.url,
            lots_count=len(notice.lots or []),
        )


class NoticeDetail(NoticeListItem):
    description: str | None = None
    notice_type: str | None = None
    defense_reason: str | None = None
    lots: list[dict[str, Any]] | None = None

    @classmethod
    def from_notice(cls, notice: Notice) -> NoticeDetail:
        base = NoticeListItem.from_notice(notice).model_dump()
        return cls(
            **base,
            description=notice.description,
            notice_type=notice.notice_type,
            defense_reason=notice.defense_reason,
            lots=notice.lots,
        )


class FacetValue(BaseModel):
    value: str
    label: str
    count: int


class NoticeFacets(BaseModel):
    families: list[FacetValue] = Field(default_factory=list)
    market_types: list[FacetValue] = Field(default_factory=list)
    procedure_types: list[FacetValue] = Field(default_factory=list)
    departments: list[FacetValue] = Field(default_factory=list)
    cpv_divisions: list[FacetValue] = Field(default_factory=list)
    amount_ranges: list[FacetValue] = Field(default_factory=list)


class NoticeListResponse(BaseModel):
    items: list[NoticeListItem]
    total: int
    page: int
    page_size: int
    pages: int
    sort: str
    facets: NoticeFacets


class PresetResponse(BaseModel):
    slug: str
    label: str
    description: str
    spec: QuerySpec


class RegionOption(BaseModel):
    code: str
    name: str


class SortOption(BaseModel):
    value: str
    label: str


class FiltersResponse(BaseModel):
    presets: list[PresetResponse]
    regions: list[RegionOption]
    sorts: list[SortOption]
