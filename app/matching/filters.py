"""Filtres prédéfinis proposés à l'utilisateur et au front.

Chaque preset est un ``QuerySpec`` complet, donc compilable par
``app.matching.compiler`` sans passer par le LLM. Les divisions CPV sont
préférées aux codes à 8 chiffres : elles maximisent le rappel et restent
lisibles dans l'UI.

Les presets ne filtrent ni la date de clôture ni le type d'acheteur : ces
critères restent des options explicites. Le front ajoutera un toggle « avis
encore ouverts » au J7.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.matching.schemas import (
    HardFilters,
    MarketType,
    QuerySpec,
    SemanticQuery,
)


@dataclass(frozen=True)
class FilterPreset:
    slug: str
    label: str
    description: str
    spec: QuerySpec

    @property
    def hard(self) -> HardFilters:
        return self.spec.hard


def _preset(
    slug: str,
    label: str,
    description: str,
    *,
    cpv_divisions: list[str],
    market_types: list[MarketType] | None = None,
    semantic_text: str | None = None,
) -> FilterPreset:
    spec = QuerySpec(
        hard=HardFilters(
            cpv_divisions=cpv_divisions,
            market_types=market_types or [],
        ),
        semantic=(
            SemanticQuery(text=semantic_text)
            if semantic_text is not None and len(semantic_text) >= 10
            else None
        ),
        confidence=1.0,
        interpretation=description,
    )
    return FilterPreset(slug=slug, label=label, description=description, spec=spec)


PRESETS: tuple[FilterPreset, ...] = (
    _preset(
        "informatique-telecoms",
        "Informatique & télécoms",
        "Matériel, logiciels, services informatiques et réseaux",
        cpv_divisions=["30", "32", "48", "72"],
        market_types=None,
        semantic_text="prestations informatiques, développement logiciel, hébergement et réseaux",
    ),
    _preset(
        "travaux-batiment",
        "Travaux de bâtiment",
        "Construction, rénovation et second œuvre",
        cpv_divisions=["45"],
        market_types=[MarketType.TRAVAUX],
    ),
    _preset(
        "sante-medico-social",
        "Santé & médico-social",
        "Équipements médicaux, services de santé et action sociale",
        cpv_divisions=["33", "85"],
    ),
    _preset(
        "formation-insertion",
        "Formation & insertion",
        "Formation professionnelle, enseignement et insertion",
        cpv_divisions=["80"],
        market_types=[MarketType.SERVICES],
    ),
    _preset(
        "proprete-dechets",
        "Propreté, déchets & espaces verts",
        "Nettoyage, collecte des déchets, assainissement et entretien des espaces verts",
        cpv_divisions=["77", "90"],
        market_types=[MarketType.SERVICES],
    ),
    _preset(
        "energie-renovation",
        "Énergie & rénovation",
        "Électricité, gaz, travaux et ingénierie de la rénovation énergétique",
        cpv_divisions=["09", "31", "45", "71"],
    ),
    _preset(
        "transport-mobilites",
        "Transport & mobilités",
        "Véhicules, services de transport et mobilité",
        cpv_divisions=["34", "60", "63"],
    ),
)

PRESETS_BY_SLUG: dict[str, FilterPreset] = {preset.slug: preset for preset in PRESETS}


def get_preset(slug: str) -> FilterPreset | None:
    return PRESETS_BY_SLUG.get(slug)
