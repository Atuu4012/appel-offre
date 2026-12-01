"""Contrat de filtre entre le LLM et la base.

Règles :
- le LLM produit un QuerySpec validé par Pydantic ;
- le SQL est généré par un compilateur déterministe, jamais par le LLM ;
- en cas de doute, un critère doit aller dans `semantic`, pas dans `hard`
  (le pré-filtre doit maximiser le rappel).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.matching.regions import UnknownRegion, normalize_region

CPV_CODE_RE = re.compile(r"^\d{8}$")
CPV_DIVISION_RE = re.compile(r"^\d{2}$")
DEPARTMENT_RE = re.compile(r"^(?:\d{2,3}|2A|2B)$")


class ProcedureType(StrEnum):
    OUVERT = "OUVERT"
    RESTREINT = "RESTREINT"
    NEGOCIE = "NEGOCIE"
    DIALOGUE_COMPETITIF = "DIALOGUE_COMPETITIF"
    ADAPTE = "ADAPTE"
    AUTRE = "AUTRE"


class MarketType(StrEnum):
    TRAVAUX = "TRAVAUX"
    SERVICES = "SERVICES"
    FOURNITURES = "FOURNITURES"


class BuyerType(StrEnum):
    COLLECTIVITE = "COLLECTIVITE"
    ETAT = "ETAT"
    HOPITAL = "HOPITAL"
    ETABLISSEMENT_PUBLIC = "ETABLISSEMENT_PUBLIC"
    ENTREPRISE_PUBLIQUE = "ENTREPRISE_PUBLIQUE"
    AUTRE = "AUTRE"


class AmountRange(BaseModel):
    min: int | None = Field(default=None, ge=0)
    max: int | None = Field(default=None, ge=0)
    include_unknown: bool = False

    @model_validator(mode="after")
    def _check_bounds(self) -> AmountRange:
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("amount.min doit être inférieur ou égal à amount.max")
        return self


class HardFilters(BaseModel):
    cpv_codes: list[str] = Field(default_factory=list, max_length=50)
    cpv_divisions: list[str] = Field(default_factory=list, max_length=20)
    departments: list[str] = Field(default_factory=list, max_length=50)
    regions: list[str] = Field(default_factory=list, max_length=20)
    amount: AmountRange | None = None
    procedure_types: list[ProcedureType] = Field(default_factory=list, max_length=10)
    market_types: list[MarketType] = Field(default_factory=list, max_length=3)
    buyer_names: list[str] = Field(default_factory=list, max_length=20)
    buyer_types: list[BuyerType] = Field(default_factory=list, max_length=6)
    deadline_after: date | None = None
    deadline_before: date | None = None
    published_after: date | None = None
    exclude_defense: bool = False
    keywords_any: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("cpv_codes")
    @classmethod
    def _validate_cpv_codes(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values]
        invalid = [v for v in cleaned if not CPV_CODE_RE.match(v)]
        if invalid:
            raise ValueError(f"codes CPV invalides (8 chiffres attendus) : {invalid}")
        return list(dict.fromkeys(cleaned))

    @field_validator("cpv_divisions")
    @classmethod
    def _validate_cpv_divisions(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values]
        invalid = [v for v in cleaned if not CPV_DIVISION_RE.match(v)]
        if invalid:
            raise ValueError(f"divisions CPV invalides (2 chiffres attendus) : {invalid}")
        return list(dict.fromkeys(cleaned))

    @field_validator("departments")
    @classmethod
    def _validate_departments(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip().upper() for v in values]
        invalid = [v for v in cleaned if not DEPARTMENT_RE.match(v)]
        if invalid:
            raise ValueError(f"codes département invalides : {invalid}")
        return list(dict.fromkeys(cleaned))

    @field_validator("regions")
    @classmethod
    def _validate_regions(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            try:
                cleaned.append(normalize_region(value))
            except UnknownRegion as exc:
                raise ValueError(str(exc)) from exc
        return list(dict.fromkeys(cleaned))

    @field_validator("keywords_any")
    @classmethod
    def _validate_keywords(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values if v.strip()]
        if any(len(v) < 2 for v in cleaned):
            raise ValueError("les mots-clés doivent contenir au moins 2 caractères")
        return list(dict.fromkeys(cleaned))

    @model_validator(mode="after")
    def _check_dates(self) -> HardFilters:
        if (
            self.deadline_after is not None
            and self.deadline_before is not None
            and self.deadline_after > self.deadline_before
        ):
            raise ValueError("deadline_after doit précéder deadline_before")
        return self

    def is_empty(self) -> bool:
        return not any(
            [
                self.cpv_codes,
                self.cpv_divisions,
                self.departments,
                self.regions,
                self.amount,
                self.procedure_types,
                self.market_types,
                self.buyer_names,
                self.buyer_types,
                self.deadline_after,
                self.deadline_before,
                self.published_after,
                self.exclude_defense,
                self.keywords_any,
            ]
        )


class SemanticQuery(BaseModel):
    text: str = Field(min_length=10, max_length=500)
    must_have: list[str] = Field(default_factory=list, max_length=10)
    must_not_have: list[str] = Field(default_factory=list, max_length=10)


class QuerySpec(BaseModel):
    version: Literal["1.0"] = "1.0"
    hard: HardFilters = Field(default_factory=HardFilters)
    semantic: SemanticQuery | None = None
    confidence: float = Field(default=1.0, ge=0, le=1)
    ambiguities: list[str] = Field(default_factory=list, max_length=5)
    interpretation: str = Field(min_length=5, max_length=500)

    def is_empty(self) -> bool:
        return self.hard.is_empty() and self.semantic is None


def compute_query_hash(spec: QuerySpec, prompt_version: str, model: str) -> str:
    """Clé de cache de qualification : même spec + même prompt + même modèle."""
    payload = {
        "spec": spec.model_dump(mode="json", exclude_none=True),
        "prompt_version": prompt_version,
        "model": model,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
