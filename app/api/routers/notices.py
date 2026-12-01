"""API des avis : liste filtrée, facettes, détail et presets.

Les filtres HTTP sont traduits en ``HardFilters`` puis compilés par
``app.matching.compiler``. Aucun paramètre utilisateur n'est interpolé dans du
SQL : les valeurs passent par des binds SQLAlchemy.

``open_only=True`` par défaut : la veille affiche les marchés dont la date
limite n'est pas dépassée (UTC). Les avis sans date limite sont exclus.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from math import ceil
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.api.schemas import (
    FacetValue,
    FiltersResponse,
    NoticeDetail,
    NoticeFacets,
    NoticeListItem,
    NoticeListResponse,
    PresetResponse,
    RegionOption,
    SortOption,
)
from app.core.db import get_session
from app.matching.compiler import compile_count, compile_hard_filters, compile_query
from app.matching.filters import PRESETS, get_preset
from app.matching.regions import REGIONS
from app.matching.schemas import HardFilters, QuerySpec
from app.models.notice import Notice

router = APIRouter(tags=["notices"])

SortOrder = Literal["recent", "deadline", "amount"]

FAMILY_LABELS = {
    "JOUE": "Avis européen (JOUE)",
    "FNS": "Avis national (FNS)",
    "MAPA": "Marché à procédure adaptée",
    "DSP": "Délégation de service public",
    "DIVERS": "Avis divers",
}

PROCEDURE_LABELS = {
    "OUVERT": "Ouvert",
    "RESTREINT": "Restreint",
    "NEGOCIE": "Négocié",
    "DIALOGUE_COMPETITIF": "Dialogue compétitif",
    "ADAPTE": "Adapté",
    "PROCEDURE_ADAPTE": "Adapté / MAPA",
    "AUTRE": "Autre",
    "DSP": "Délégation de service public",
}

MARKET_LABELS = {
    "TRAVAUX": "Travaux",
    "SERVICES": "Services",
    "FOURNITURES": "Fournitures",
}

AMOUNT_BUCKETS: tuple[tuple[str, str], ...] = (
    ("inconnu", "Montant inconnu"),
    ("0-50k", "Moins de 50 k€"),
    ("50-100k", "50 - 100 k€"),
    ("100-250k", "100 - 250 k€"),
    ("250-500k", "250 - 500 k€"),
    ("500k-1m", "500 k€ - 1 M€"),
    ("1m+", "1 M€ et plus"),
)

SORT_OPTIONS: tuple[SortOption, ...] = (
    SortOption(value="recent", label="Plus récents"),
    SortOption(value="deadline", label="Échéance proche"),
    SortOption(value="amount", label="Montant décroissant"),
)


def _split(values: list[str] | None) -> list[str]:
    """Accepte les paramètres répétés et/ou séparés par des virgules."""
    if not values:
        return []
    cleaned: list[str] = []
    for raw in values:
        cleaned.extend(part.strip() for part in raw.split(",") if part.strip())
    return cleaned


def _non_empty(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    return _split(values)


def _build_spec(
    *,
    preset: str | None,
    q: str | None,
    cpv_codes: list[str] | None,
    cpv_divisions: list[str] | None,
    departments: list[str] | None,
    regions: list[str] | None,
    min_amount: int | None,
    max_amount: int | None,
    include_unknown: bool | None,
    procedure_types: list[str] | None,
    market_types: list[str] | None,
    buyer_types: list[str] | None,
    buyer_name: str | None,
    deadline_after: date | None,
    deadline_before: date | None,
    published_after: date | None,
    exclude_defense: bool | None,
) -> QuerySpec:
    preset_obj = get_preset(preset) if preset else None
    if preset and preset_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Preset inconnu : {preset}",
        )

    data: dict[str, Any] = (
        preset_obj.spec.hard.model_dump() if preset_obj is not None else HardFilters().model_dump()
    )

    for field, values in (
        ("cpv_codes", cpv_codes),
        ("cpv_divisions", cpv_divisions),
        ("departments", departments),
        ("regions", regions),
        ("procedure_types", procedure_types),
        ("market_types", market_types),
        ("buyer_types", buyer_types),
    ):
        parsed = _non_empty(values)
        if parsed is not None:
            data[field] = parsed

    if q:
        data["keywords_any"] = [q]
    if buyer_name:
        data["buyer_names"] = [buyer_name]

    if min_amount is not None or max_amount is not None or include_unknown is not None:
        current = data.get("amount") or {}
        data["amount"] = {
            "min": min_amount if min_amount is not None else current.get("min"),
            "max": max_amount if max_amount is not None else current.get("max"),
            "include_unknown": (
                include_unknown
                if include_unknown is not None
                else current.get("include_unknown", False)
            ),
        }

    if deadline_after is not None:
        data["deadline_after"] = deadline_after
    if deadline_before is not None:
        data["deadline_before"] = deadline_before
    if published_after is not None:
        data["published_after"] = published_after
    if exclude_defense is not None:
        data["exclude_defense"] = exclude_defense

    try:
        hard = HardFilters(**data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_url=False, include_context=False, include_input=False),
        ) from exc

    if preset_obj is not None:
        return preset_obj.spec.model_copy(update={"hard": hard})
    return QuerySpec(
        hard=hard,
        interpretation="Recherche d'avis selon les filtres sélectionnés",
    )


async def _scalar_facet(
    session: AsyncSession,
    where: ColumnElement[bool],
    column: Any,
    labels: dict[str, str],
    *,
    limit: int,
) -> list[FacetValue]:
    stmt = (
        select(column, func.count())
        .where(where, column.is_not(None))
        .group_by(column)
        .order_by(func.count().desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [
        FacetValue(value=str(value), label=labels.get(str(value), str(value)), count=count)
        for value, count in rows
    ]


async def _array_facet(
    session: AsyncSession,
    where: ColumnElement[bool],
    column: Any,
    *,
    limit: int,
) -> list[FacetValue]:
    value = func.unnest(column).label("value")
    unnested = select(Notice.id, value).where(where).subquery()
    stmt = (
        select(unnested.c.value, func.count())
        .where(unnested.c.value.is_not(None), unnested.c.value != "")
        .group_by(unnested.c.value)
        .order_by(func.count().desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [FacetValue(value=str(value), label=str(value), count=count) for value, count in rows]


async def _market_facet(
    session: AsyncSession,
    where: ColumnElement[bool],
) -> list[FacetValue]:
    value = func.trim(func.unnest(func.string_to_array(Notice.market_type, ","))).label("value")
    unnested = select(Notice.id, value).where(where).subquery()
    stmt = (
        select(unnested.c.value, func.count())
        .where(unnested.c.value.is_not(None), unnested.c.value != "")
        .group_by(unnested.c.value)
        .order_by(func.count().desc())
    )
    rows = (await session.execute(stmt)).all()
    return [
        FacetValue(
            value=str(value),
            label=MARKET_LABELS.get(str(value), str(value)),
            count=count,
        )
        for value, count in rows
    ]


async def _amount_facet(
    session: AsyncSession,
    where: ColumnElement[bool],
) -> list[FacetValue]:
    bucket = case(
        (Notice.amount_eur.is_(None), "inconnu"),
        (Notice.amount_eur < 50_000, "0-50k"),
        (Notice.amount_eur < 100_000, "50-100k"),
        (Notice.amount_eur < 250_000, "100-250k"),
        (Notice.amount_eur < 500_000, "250-500k"),
        (Notice.amount_eur < 1_000_000, "500k-1m"),
        else_="1m+",
    ).label("bucket")
    stmt = select(bucket, func.count()).where(where).group_by(bucket)
    rows = (await session.execute(stmt)).all()
    counts = {str(value): count for value, count in rows}
    return [
        FacetValue(value=value, label=label, count=counts[value])
        for value, label in AMOUNT_BUCKETS
        if counts.get(value, 0) > 0
    ]


async def _build_facets(
    session: AsyncSession,
    where: ColumnElement[bool],
) -> NoticeFacets:
    return NoticeFacets(
        families=await _scalar_facet(session, where, Notice.family, FAMILY_LABELS, limit=10),
        market_types=await _market_facet(session, where),
        procedure_types=await _scalar_facet(
            session, where, Notice.procedure_type, PROCEDURE_LABELS, limit=10
        ),
        departments=await _array_facet(session, where, Notice.departments, limit=15),
        cpv_divisions=await _array_facet(session, where, Notice.cpv_divisions, limit=15),
        amount_ranges=await _amount_facet(session, where),
    )


@router.get("/notices", response_model=NoticeListResponse)
async def list_notices(
    session: AsyncSession = Depends(get_session),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort: SortOrder = Query("recent"),
    preset: str | None = Query(None),
    q: str | None = Query(None, min_length=2, max_length=200),
    cpv_codes: list[str] | None = Query(None),
    cpv_divisions: list[str] | None = Query(None),
    departments: list[str] | None = Query(None),
    regions: list[str] | None = Query(None),
    min_amount: int | None = Query(None, ge=0),
    max_amount: int | None = Query(None, ge=0),
    include_unknown: bool | None = Query(None),
    procedure_types: list[str] | None = Query(None),
    market_types: list[str] | None = Query(None),
    buyer_types: list[str] | None = Query(None),
    buyer_name: str | None = Query(None, min_length=2, max_length=200),
    families: list[str] | None = Query(None),
    deadline_after: date | None = Query(None),
    deadline_before: date | None = Query(None),
    published_after: date | None = Query(None),
    exclude_defense: bool | None = Query(None),
    open_only: bool = Query(True),
) -> NoticeListResponse:
    spec = _build_spec(
        preset=preset,
        q=q,
        cpv_codes=cpv_codes,
        cpv_divisions=cpv_divisions,
        departments=departments,
        regions=regions,
        min_amount=min_amount,
        max_amount=max_amount,
        include_unknown=include_unknown,
        procedure_types=procedure_types,
        market_types=market_types,
        buyer_types=buyer_types,
        buyer_name=buyer_name,
        deadline_after=deadline_after,
        deadline_before=deadline_before,
        published_after=published_after,
        exclude_defense=exclude_defense,
    )

    extra: list[ColumnElement[bool]] = []
    if open_only:
        extra.append(Notice.deadline_at >= datetime.now(UTC))
    family_values = _split(families)
    if family_values:
        extra.append(func.upper(Notice.family).in_([value.upper() for value in family_values]))
    extra_where = and_(*extra) if extra else None

    total = (await session.execute(compile_count(spec, extra_where=extra_where))).scalar_one()
    rows = (
        await session.execute(
            compile_query(
                spec,
                limit=page_size,
                offset=(page - 1) * page_size,
                sort=sort,
                extra_where=extra_where,
            )
        )
    ).scalars()
    items = [NoticeListItem.from_notice(notice) for notice in rows]

    where = compile_hard_filters(spec.hard)
    if extra_where is not None:
        where = and_(where, extra_where)

    return NoticeListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
        sort=sort,
        facets=await _build_facets(session, where),
    )


@router.get("/notices/{notice_id}", response_model=NoticeDetail)
async def get_notice(
    notice_id: str,
    session: AsyncSession = Depends(get_session),
) -> NoticeDetail:
    notice: Notice | None = None
    try:
        identifier = UUID(notice_id)
    except ValueError:
        identifier = None
    if identifier is not None:
        notice = await session.get(Notice, identifier)
    if notice is None:
        notice = (
            await session.execute(select(Notice).where(Notice.source_id == notice_id))
        ).scalar_one_or_none()
    if notice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avis introuvable",
        )
    return NoticeDetail.from_notice(notice)


@router.get("/filters", response_model=FiltersResponse)
async def list_filters() -> FiltersResponse:
    return FiltersResponse(
        presets=[
            PresetResponse(
                slug=preset.slug,
                label=preset.label,
                description=preset.description,
                spec=preset.spec,
            )
            for preset in PRESETS
        ],
        regions=[RegionOption(code=region.code, name=region.name) for region in REGIONS.values()],
        sorts=list(SORT_OPTIONS),
    )
