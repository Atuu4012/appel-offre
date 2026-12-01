"""Compilation déterministe d'un ``QuerySpec`` en SQLAlchemy.

Aucun SQL n'est produit par le LLM : ce module traduit uniquement le contrat
validé ``HardFilters`` en prédicats SQL. Les règles sont volontairement
explicites et testables :

- CPV, départements et NUTS utilisent les index GIN ``&&`` / ``LIKE`` ;
- une région couvre **NUTS ou départements** (les avis legacy n'ont pas de NUTS) ;
- ``buyer_types`` s'appuie sur l'heuristique documentée de ``buyers.py`` ;
- ``keywords_any`` cherche dans le titre et la description, sans accents
  normalisés (Postgres ``ILIKE``, insensible à la casse seulement) ;
- ``amount.include_unknown`` ajoute ``amount_eur IS NULL`` au prédicat.

Les dates de clôture sont interprétées en UTC, borne de fin incluse.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import Any, Literal

from sqlalchemy import Select, and_, func, not_, or_, select, true
from sqlalchemy.sql.elements import ColumnElement

from app.matching.buyers import ALL_BUYER_KEYWORDS, BUYER_TYPE_KEYWORDS
from app.matching.regions import get_region
from app.matching.schemas import (
    BuyerType,
    HardFilters,
    ProcedureType,
    QuerySpec,
)
from app.models.notice import Notice

SortOrder = Literal["recent", "deadline", "amount"]

# Valeurs réellement observées dans ``notices.procedure_type``. ``MAPA`` est
# stocké ``PROCEDURE_ADAPTE`` ; on garde aussi ``ADAPTE`` par prudence.
PROCEDURE_DB_VALUES: dict[ProcedureType, tuple[str, ...]] = {
    ProcedureType.OUVERT: ("OUVERT",),
    ProcedureType.RESTREINT: ("RESTREINT",),
    ProcedureType.NEGOCIE: ("NEGOCIE", "NEGOCIEE", "PROCEDURE_NEGOCIEE"),
    ProcedureType.DIALOGUE_COMPETITIF: ("DIALOGUE_COMPETITIF",),
    ProcedureType.ADAPTE: ("ADAPTE", "PROCEDURE_ADAPTE"),
    ProcedureType.AUTRE: ("AUTRE", "DSP"),
}


def _escape_like(value: str) -> str:
    """Échappe les jokers ``%`` et ``_`` d'un motif ``LIKE``."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _ilike_any(column: Any, value: str) -> ColumnElement[bool]:
    pattern = f"%{_escape_like(value)}%"
    return column.ilike(pattern, escape="\\")  # type: ignore[no-any-return]


def _contains_token(column: Any, values: list[str]) -> ColumnElement[bool]:
    """Matche une colonne mono- ou multi-valeurs séparée par des virgules."""
    upper = func.upper(column)
    clauses: list[ColumnElement[bool]] = [upper.in_(values)]
    for value in values:
        clauses.extend(
            (
                upper.like(f"{value},%"),
                upper.like(f"%,{value}"),
                upper.like(f"%,{value},%"),
            )
        )
    return or_(*clauses)


def _buyer_type_clause(buyer_type: BuyerType) -> ColumnElement[bool]:
    if buyer_type is BuyerType.AUTRE:
        known = or_(*[_ilike_any(Notice.buyer_name_raw, kw) for kw in ALL_BUYER_KEYWORDS])
        return or_(Notice.buyer_name_raw.is_(None), not_(known))
    keywords = BUYER_TYPE_KEYWORDS[buyer_type]
    return or_(*[_ilike_any(Notice.buyer_name_raw, kw) for kw in keywords])


def compile_hard_filters(filters: HardFilters) -> ColumnElement[bool]:
    """Traduit ``HardFilters`` en une expression booléenne SQL."""
    clauses: list[ColumnElement[bool]] = []

    if filters.cpv_codes:
        clauses.append(Notice.cpv_codes.overlap(filters.cpv_codes))
    if filters.cpv_divisions:
        clauses.append(Notice.cpv_divisions.overlap(filters.cpv_divisions))
    if filters.departments:
        clauses.append(Notice.departments.overlap(filters.departments))

    for code in filters.regions:
        region = get_region(code)
        region_clauses: list[ColumnElement[bool]] = [
            Notice.departments.overlap(list(region.departments))
        ]
        # ``ARRAY.any`` place la constante à gauche (``'FR1%' LIKE ANY(...)``),
        # donc on passe par la concaténation du tableau pour un préfixe.
        nuts_text = func.array_to_string(Notice.nuts_codes, ",")
        region_clauses.extend(nuts_text.like(f"%{prefix}%") for prefix in region.nuts_prefixes)
        clauses.append(or_(*region_clauses))

    if filters.amount is not None:
        range_clauses: list[ColumnElement[bool]] = []
        if filters.amount.min is not None:
            range_clauses.append(Notice.amount_eur >= filters.amount.min)
        if filters.amount.max is not None:
            range_clauses.append(Notice.amount_eur <= filters.amount.max)
        if range_clauses:
            amount_clause = and_(*range_clauses)
            if filters.amount.include_unknown:
                amount_clause = or_(amount_clause, Notice.amount_eur.is_(None))
            clauses.append(amount_clause)

    if filters.procedure_types:
        values = sorted(
            {value for ptype in filters.procedure_types for value in PROCEDURE_DB_VALUES[ptype]}
        )
        clauses.append(func.upper(Notice.procedure_type).in_(values))

    if filters.market_types:
        clauses.append(
            _contains_token(Notice.market_type, [market.value for market in filters.market_types])
        )

    if filters.buyer_names:
        clauses.append(
            or_(*[_ilike_any(Notice.buyer_name_raw, name) for name in filters.buyer_names])
        )

    if filters.buyer_types:
        clauses.append(or_(*[_buyer_type_clause(bt) for bt in filters.buyer_types]))

    if filters.deadline_after is not None:
        clauses.append(
            Notice.deadline_at >= datetime.combine(filters.deadline_after, time.min, tzinfo=UTC)
        )
    if filters.deadline_before is not None:
        # Borne de fin incluse : « avant le 15 » signifie jusqu'au 15 à 23:59.
        end = datetime.combine(filters.deadline_before + timedelta(days=1), time.min, tzinfo=UTC)
        clauses.append(Notice.deadline_at < end)

    if filters.published_after is not None:
        clauses.append(Notice.publication_date >= filters.published_after)

    if filters.exclude_defense:
        clauses.append(Notice.is_defense.is_(False))

    if filters.keywords_any:
        keyword_clauses: list[ColumnElement[bool]] = []
        for keyword in filters.keywords_any:
            keyword_clauses.append(
                or_(
                    _ilike_any(Notice.title, keyword),
                    _ilike_any(func.coalesce(Notice.description, ""), keyword),
                )
            )
        clauses.append(or_(*keyword_clauses))

    return and_(*clauses) if clauses else true()


def compile_query(
    spec: QuerySpec,
    *,
    limit: int = 20,
    offset: int = 0,
    sort: SortOrder = "recent",
    extra_where: ColumnElement[bool] | None = None,
) -> Select[Notice]:
    """Construit la requête paginée des avis correspondant à ``spec``."""
    if limit < 1:
        raise ValueError("limit doit être >= 1")
    if offset < 0:
        raise ValueError("offset doit être >= 0")

    where = compile_hard_filters(spec.hard)
    if extra_where is not None:
        where = and_(where, extra_where)
    stmt = select(Notice).where(where)
    if sort == "deadline":
        stmt = stmt.order_by(
            Notice.deadline_at.asc().nulls_last(),
            Notice.publication_date.desc().nulls_last(),
            Notice.source_id.desc(),
        )
    elif sort == "amount":
        stmt = stmt.order_by(
            Notice.amount_eur.desc().nulls_last(),
            Notice.publication_date.desc().nulls_last(),
            Notice.source_id.desc(),
        )
    elif sort == "recent":
        stmt = stmt.order_by(
            Notice.publication_date.desc().nulls_last(),
            Notice.source_id.desc(),
        )
    else:
        raise ValueError(f"tri inconnu : {sort}")
    return stmt.limit(limit).offset(offset)


def compile_count(
    spec: QuerySpec,
    *,
    extra_where: ColumnElement[bool] | None = None,
) -> Select[int]:
    """Compte les avis correspondant à ``spec`` (sans pagination)."""
    where = compile_hard_filters(spec.hard)
    if extra_where is not None:
        where = and_(where, extra_where)
    return select(func.count()).select_from(Notice).where(where)
