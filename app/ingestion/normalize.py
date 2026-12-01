"""Normalisation des avis BOAMP : CPV, montant, lots, NUTS, défense.

Trois formes de `donnees` coexistent dans le dataset :

- **eForms** (UBL) depuis 2024 : clé racine ``EFORMS`` ;
- **legacy 2024+** : clés racines ``FNSimple``, ``MAPA``, ``DSP``, ``DIVERS`` ;
- **legacy 2015-2022** : clés majuscules ``IDENTITE`` / ``OBJET``
  (``Boamp_v230.xsd``), conservé pour les rattrapages historiques.

Deux adaptateurs suffisent : eForms et legacy. Le legacy gère les deux
variantes de casse.

Règles de normalisation :

- un code CPV est ramené à 8 chiffres (le chiffre de contrôle éventuel est
  ignoré) ; la division est les 2 premiers chiffres, la classe les 4 premiers ;
- un montant n'est conservé que s'il est en EUR, strictement positif et
  plausible ; une fourchette donne sa borne haute ;
- le montant « projet » prime sur la somme des lots ; à défaut de montant
  projet, les montants de lots sont additionnés ;
- ``is_defense`` est dérivé du champ plat ``perimetre``
  (``CMP-2006-DEFENSE``, ``DIRECTIVE-81``) avec un repli textuel explicite.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

SOURCE_PERIMETERS = frozenset({"CMP-2006-DEFENSE", "DIRECTIVE-81"})
DEFENSE_PERIMETER_RE = re.compile(r"\b(?:CMP-2006-DEFENSE|DIRECTIVE-81)\b")
DEFENSE_TEXT_RE = re.compile(
    r"march[ée] de d[ée]fense|d[ée]fense ou de s[ée]curit[ée]",
    re.IGNORECASE,
)

CPV_RE = re.compile(r"\d{8,9}")
NUTS_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{0,3}$")
LOT_ID_RE = re.compile(r"^(?:LOT[-_ ]?)?(?:N[°O]\s*)?0*(\d+)$", re.IGNORECASE)
LOT_TITLE_NUMBER_RE = re.compile(r"\blot[-_ ]*(?:n[°o]\s*)?0*(\d{1,3})(?!\d)", re.IGNORECASE)
LOT_TITLE_PREFIX_RE = re.compile(r"^\s*0*(\d{1,3})\s*[:.\-\u2013\u2014)]\s*")
LOT_PATH_RE = re.compile(r"\.lots?(?:\[|\.|$)", re.IGNORECASE)
NON_EUR_CURRENCY_RE = re.compile(
    r"(?:\b(?:USD|GBP|CHF|CAD|JPY|AUD|NZD|SEK|NOK|DKK|PLN|CZK|HUF|RON|"
    r"BGN|TRY|CNY|INR|BRL|MXN|ZAR)\b|[$£¥])",
    re.IGNORECASE,
)
AMOUNT_MULTIPLIER_RE = re.compile(
    r"(?P<value>\d+(?:[.,]\d+)?)\s*(?P<unit>md|m|k|millions?|milliers?)\s*"
    r"(?:d['\u2019]\s*)?(?:€|euros?\b|eur\b)",
    re.IGNORECASE,
)
NUTS_POLLUTION_KEYS = (
    "organisme",
    "titulaire",
    "adresse",
    "communication",
    "acheteur",
    "contact",
)
NUTS_EXECUTION_MARKERS = ("lieu", "execution", "livraison")
INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
WHITESPACE_RE = re.compile(r"\s+")
# Balise HTML plausible : `<p>`, `</p>`, `<br/>`, `<a href="…">`. Le nom doit
# commencer par une lettre ASCII pour ne pas avaler un texte entre chevrons
# (`<Bâtiment>` reste intact).
HTML_TAG_RE = re.compile(r"</?[a-zA-Z][a-zA-Z0-9:-]*(?:\s[^<>]*)?/?>")

MAX_DESCRIPTION_LENGTH = 20_000
MAX_AMOUNT = Decimal("1000000000000")

EFORMS_AMOUNT_PRIORITIES = {
    "cbc:EstimatedOverallContractAmount": 0,
    "efbc:FrameworkMaximumAmount": 1,
    "efbc:OverallMaximumFrameworkContractsAmount": 2,
    "cbc:TotalAmount": 3,
}

LEGACY_AMOUNT_PRIORITIES = {
    "valeurestimee": 0,
    "estimationvaleurtotal": 0,
    "valeurtotaleestimee": 0,
    "valeurtotal": 0,
    "valeur_totale": 0,
    "valeur": 2,
    "valeur_min": 2,
    "valeur_max": 2,
    "estimationvaleur": 2,
    "montant": 2,
}

LEGACY_FAMILIES = ("FNSimple", "MAPA", "DSP", "DIVERS")


@dataclass(frozen=True, slots=True)
class NormalizedNotice:
    """Champs dérivés de `donnees`, prêts pour `notices`."""

    description: str | None = None
    amount_eur: Decimal | None = None
    cpv_codes: list[str] = field(default_factory=list)
    cpv_divisions: list[str] = field(default_factory=list)
    cpv_classes: list[str] = field(default_factory=list)
    nuts_codes: list[str] = field(default_factory=list)
    lots: list[dict[str, Any]] | None = None
    is_defense: bool = False
    defense_reason: str | None = None


@dataclass(frozen=True, slots=True)
class _AmountCandidate:
    amount: Decimal
    priority: int
    lot_level: bool
    path: str


def parse_donnees(value: Any) -> Mapping[str, Any] | None:
    """Décode `donnees` (objet, chaîne JSON, voire double encodage) en mapping."""
    current = value
    # BOAMP a déjà été observé avec `donnees` encodé deux fois ; on décode au
    # plus deux niveaux pour ne pas masquer une vraie erreur de format.
    for _ in range(2):
        if isinstance(current, Mapping):
            return current
        if isinstance(current, str):
            text = current.strip()
            if not text:
                return None
            try:
                current = json.loads(text)
            except (json.JSONDecodeError, ValueError):
                return None
            continue
        if isinstance(current, list) and len(current) == 1 and isinstance(current[0], Mapping):
            return current[0]
        return None
    return current if isinstance(current, Mapping) else None


def detect_schema(donnees: Mapping[str, Any]) -> str:
    """Expose le schéma détecté (``eforms``, ``legacy``, ``legacy_v230``…)."""
    return _detect_schema(donnees)


def normalize_notice(record: Mapping[str, Any]) -> NormalizedNotice:
    """Extrait les champs normalisés d'un enregistrement BOAMP brut."""
    donnees = parse_donnees(record.get("donnees"))
    cpv_codes: list[str] = []
    nuts_codes: list[str] = []
    amount_eur: Decimal | None = None
    lots: list[dict[str, Any]] | None = None
    description: str | None = None

    if donnees is not None:
        schema = _detect_schema(donnees)
        if schema == "eforms":
            root = _eforms_root(donnees)
            if root is not None:
                cpv_codes = _unique_sorted(_collect_cpv_eforms(root))
                nuts_codes = _unique_sorted(_collect_nuts_eforms(root))
                amount_eur = _select_amount(list(_eforms_amount_candidates(root)))
                lots = _eforms_lots(root)
                description = _eforms_description(root)
        elif schema == "legacy":
            family, root = _legacy_root(donnees)
            cpv_codes = _unique_sorted(_collect_cpv_legacy(root))
            nuts_codes = _unique_sorted(_collect_nuts_legacy(root))
            amount_eur = _select_amount(list(_legacy_amount_candidates(root)))
            lots = _legacy_lots(root, family)
            description = _legacy_description(root, family)
        elif schema == "legacy_v230":
            cpv_codes = _unique_sorted(_collect_cpv_legacy(donnees))
            nuts_codes = _unique_sorted(_collect_nuts_legacy(donnees, v230=True))
            amount_eur = _select_amount(list(_legacy_amount_candidates(donnees)))
            lots = _legacy_lots(donnees, "v230")
            description = _legacy_description(donnees, "v230")
        else:
            # Schéma inconnu : on tente les deux extracteurs, sans échouer.
            cpv_codes = _unique_sorted(
                [*_collect_cpv_eforms(donnees), *_collect_cpv_legacy(donnees)]
            )
            nuts_codes = _unique_sorted(
                [*_collect_nuts_eforms(donnees), *_collect_nuts_legacy(donnees)]
            )
            amount_eur = _select_amount(
                [*_eforms_amount_candidates(donnees), *_legacy_amount_candidates(donnees)]
            )

    is_defense, defense_reason = detect_defense(record)
    return NormalizedNotice(
        description=description,
        amount_eur=amount_eur,
        cpv_codes=cpv_codes,
        cpv_divisions=cpv_divisions(cpv_codes),
        cpv_classes=cpv_classes(cpv_codes),
        nuts_codes=nuts_codes,
        lots=lots,
        is_defense=is_defense,
        defense_reason=defense_reason,
    )


def detect_defense(record: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Détecte un marché de défense/sécurité.

    ``perimetre`` est la source fiable : ``CMP-2006-DEFENSE`` (ancien code) et
    ``DIRECTIVE-81`` (directive défense/sécurité) couvrent les deux époques.
    Le champ peut être une chaîne ou une liste selon l'avis.
    """
    for value in _text_values(record.get("perimetre")):
        match = DEFENSE_PERIMETER_RE.search(value.upper())
        if match:
            return True, f"périmètre {match.group(0)}"

    text = " ".join(
        part
        for part in (_clean_text(record.get("objet")), _clean_text(record.get("nomacheteur")))
        if part
    )
    if text and DEFENSE_TEXT_RE.search(text):
        return True, "mention explicite dans l'avis"
    return False, None


def normalize_cpv(value: Any) -> str | None:
    """Ramène un code CPV à 8 chiffres, ou ``None``."""
    text = _plain(value)
    if not text:
        return None
    digits = re.sub(r"\D", "", text)
    if len(digits) < 8:
        return None
    code = digits[:8]
    return None if code == "00000000" else code


def cpv_divisions(codes: list[str]) -> list[str]:
    return _unique_sorted(code[:2] for code in codes)


def cpv_classes(codes: list[str]) -> list[str]:
    return _unique_sorted(code[:4] for code in codes)


def parse_amount(value: Any) -> Decimal | None:
    """Parse un montant texte en EUR, ou ``None`` si invalide/non plausible."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, (int, float)):
        try:
            amount = Decimal(str(value))
        except InvalidOperation:
            return None
    else:
        text = _plain(value)
        if not text:
            return None
        if NON_EUR_CURRENCY_RE.search(text):
            return None
        text = text.replace("\u202f", "").replace("\xa0", "").replace(" ", "")

        multiplier = _amount_multiplier(text)
        if multiplier is not None:
            base, factor = multiplier
            amount = base * factor
        else:
            parsed = _decimal_number(text)
            if parsed is None:
                return None
            amount = parsed

    if not amount.is_finite() or amount <= 0 or amount > MAX_AMOUNT:
        return None
    try:
        return amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def _amount_multiplier(text: str) -> tuple[Decimal, Decimal] | None:
    """Décode ``2,5 M€`` / ``1 000 k€`` en (valeur, multiplicateur)."""
    match = AMOUNT_MULTIPLIER_RE.search(text)
    if match is None:
        return None
    value = _decimal_number(match.group("value"))
    if value is None:
        return None
    unit = match.group("unit").lower()
    if unit == "md":
        factor = Decimal("1000000000")
    elif unit in {"m", "million", "millions"}:
        factor = Decimal("1000000")
    else:
        factor = Decimal("1000")
    return value, factor


def _decimal_number(text: str) -> Decimal | None:
    """Convertit un nombre avec séparateurs français/anglais en ``Decimal``."""
    text = re.sub(r"(?i)\b(?:EUR|EUROS?)\b", "", text).replace("€", "")
    text = re.sub(r"[^\d.,\-]", "", text)
    if not text or text.startswith("-") or text.endswith("-"):
        return None

    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        parts = text.split(",")
        text = "".join(parts) if len(parts) > 2 else text.replace(",", ".")
    elif text.count(".") > 1:
        # « 1.234.567 » : points utilisés comme séparateurs de milliers.
        text = text.replace(".", "")
    elif text.count(".") == 1:
        integer, fraction = text.split(".")
        # « 1.234 » est plus probablement 1 234 € que 1,234 €.
        if integer and integer != "0" and len(fraction) == 3:
            text = integer + fraction

    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def _detect_schema(donnees: Mapping[str, Any]) -> str:
    eforms = donnees.get("EFORMS")
    if isinstance(eforms, Mapping) and eforms:
        return "eforms"
    if any(key in donnees for key in LEGACY_FAMILIES):
        return "legacy"
    if "OBJET" in donnees or "IDENTITE" in donnees:
        return "legacy_v230"
    return "unknown"


def _eforms_root(donnees: Mapping[str, Any]) -> Mapping[str, Any] | None:
    eforms = donnees.get("EFORMS")
    if not isinstance(eforms, Mapping):
        return None
    for value in eforms.values():
        if isinstance(value, Mapping):
            return value
    return None


def _legacy_root(donnees: Mapping[str, Any]) -> tuple[str, Mapping[str, Any]]:
    for family in LEGACY_FAMILIES:
        value = donnees.get(family)
        if isinstance(value, Mapping):
            return family, value
    return "legacy", donnees


def _walk(value: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    yield path, value
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            yield from _walk(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk(child, f"{path}[{index}]")


def _iter_mappings(value: Any) -> Iterator[Mapping[str, Any]]:
    if isinstance(value, Mapping):
        yield value
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, Mapping):
                yield item


def _last_key(path: str) -> str:
    if not path:
        return ""
    segment = path.rsplit(".", 1)[-1]
    return segment.split("[", 1)[0]


def _is_lot_path(path: str) -> bool:
    return bool(LOT_PATH_RE.search(path))


def _unique_sorted(values: Iterator[str] | list[str]) -> list[str]:
    return sorted(dict.fromkeys(value for value in values if value))


def _text_values(value: Any) -> Iterator[str]:
    """Aplatit une valeur BOAMP (chaîne, liste, mapping) en textes."""
    if isinstance(value, Mapping):
        text = _plain(value)
        if text:
            yield text
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            yield from _text_values(item)
    else:
        text = _plain(value)
        if text:
            yield text


def _clean_text(value: Any) -> str | None:
    text = _plain(value)
    if not text:
        return None
    # BOAMP double-échappe parfois le HTML (`&amp;lt;br/&amp;gt;`).
    text = html.unescape(html.unescape(text))
    text = HTML_TAG_RE.sub(" ", text)
    text = INVISIBLE_RE.sub("", text)
    text = WHITESPACE_RE.sub(" ", text).strip()
    return text or None


def clean_text(value: Any) -> str | None:
    """Nettoie un texte BOAMP (entités HTML, balises, espaces)."""
    return _clean_text(value)


def _plain(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, Mapping):
        for key in ("#text", "valeur", "libelle", "intitule", "nom"):
            if key in value:
                return _plain(value[key])
        return None
    if isinstance(value, (list, tuple)):
        parts = [_plain(item) for item in value]
        text = " ".join(part for part in parts if part)
        return text or None
    text = str(value).strip()
    return text or None


def _get(obj: Any, *path: str) -> Any:
    current = obj
    for key in path:
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
        if current is None:
            return None
    return current


def _cpv_from_node(node: Any) -> Iterator[str]:
    """Extrait les codes d'un nœud legacy ``CPV``/``codeCPV``."""
    if isinstance(node, Mapping):
        for key, value in node.items():
            lowered = str(key).lower()
            if lowered == "#text":
                code = normalize_cpv(value)
                if code:
                    yield code
            elif lowered in {
                "objetprincipal",
                "objetcomplementaire",
                "objetsecondaire",
                "principal",
                "complementaire",
                "secondaire",
                "classprincipale",
                "classsecondaire",
            }:
                yield from _cpv_from_node(value)
    elif isinstance(node, list):
        for item in node:
            yield from _cpv_from_node(item)
    else:
        code = normalize_cpv(node)
        if code:
            yield code


def _eforms_project_cpv(project: Mapping[str, Any]) -> Iterator[str]:
    for key in ("cac:MainCommodityClassification", "cac:AdditionalCommodityClassification"):
        for classification in _iter_mappings(project.get(key)):
            for item in _iter_mappings(classification.get("cbc:ItemClassificationCode")):
                list_name = str(item.get("@listName") or "").lower()
                if list_name and list_name != "cpv":
                    continue
                code = normalize_cpv(item.get("#text"))
                if code:
                    yield code


def _collect_cpv_eforms(root: Any) -> Iterator[str]:
    # On se limite aux `ProcurementProject` : les organisations contiennent
    # aussi des codes de classification qui ne sont pas des CPV d'avis.
    for _, node in _walk(root):
        if not isinstance(node, Mapping) or "cac:ProcurementProject" not in node:
            continue
        for project in _iter_mappings(node["cac:ProcurementProject"]):
            yield from _eforms_project_cpv(project)


def _collect_cpv_legacy(root: Any) -> Iterator[str]:
    for path, node in _walk(root):
        key = _last_key(path).lower()
        if key in {"cpv", "codecpv"}:
            yield from _cpv_from_node(node)


def _normalize_nuts(value: Any) -> str | None:
    text = _plain(value)
    if not text:
        return None
    code = re.sub(r"[^A-Za-z0-9]", "", text).upper()
    if not NUTS_RE.match(code):
        return None
    return code


def _nuts_from_location(location: Any) -> Iterator[str]:
    for _, node in _walk(location):
        if not isinstance(node, Mapping) or "cbc:CountrySubentityCode" not in node:
            continue
        for item in _iter_mappings(node["cbc:CountrySubentityCode"]):
            list_name = str(item.get("@listName") or "").lower()
            if list_name and list_name != "nuts":
                continue
            code = _normalize_nuts(item.get("#text"))
            if code:
                yield code


def _eforms_project_nuts(project: Mapping[str, Any]) -> Iterator[str]:
    for location in _iter_mappings(project.get("cac:RealizedLocation")):
        yield from _nuts_from_location(location)


def _collect_nuts_eforms(root: Any) -> Iterator[str]:
    # Seuls les lieux d'exécution comptent : les adresses des organisations
    # (acheteur, titulaire, etc.) polluaient le filtrage géographique.
    for _, node in _walk(root):
        if not isinstance(node, Mapping) or "cac:RealizedLocation" not in node:
            continue
        for location in _iter_mappings(node["cac:RealizedLocation"]):
            yield from _nuts_from_location(location)


def _collect_nuts_legacy(root: Any, *, v230: bool = False) -> Iterator[str]:
    # `codeNUTS` apparaît aussi pour l'organisme acheteur, le contact et le
    # titulaire. Seuls les lieux d'exécution/livraison comptent ; le schéma
    # v230 place le code sous ``OBJET.LOTS.LOT`` sans mot-clé « lieu ».
    for path, node in _walk(root):
        key = _last_key(path).lower()
        if key not in {"codenuts", "code_nuts"}:
            continue
        lowered = path.lower()
        if any(bad in lowered for bad in (*NUTS_POLLUTION_KEYS, "identite")):
            continue
        if not v230 and not any(marker in lowered for marker in NUTS_EXECUTION_MARKERS):
            continue
        code = _normalize_nuts(node)
        if code:
            yield code


def _amount_from_node(node: Any) -> Decimal | None:
    if isinstance(node, Mapping):
        currency = node.get("@currencyID") or node.get("@devise") or node.get("@DEVISE")
        if currency is not None and str(currency).upper() not in {"EUR", "EURO", "€"}:
            return None
        fourchette = node.get("fourchette")
        if isinstance(fourchette, Mapping):
            for key in ("valeurHaute", "valeurBasse"):
                amount = _amount_from_node(fourchette.get(key))
                if amount is not None:
                    return amount
        for key in ("#text", "valeur", "montant", "VALEUR", "VALEUR_MAX", "valeurMax"):
            if key in node:
                amount = _amount_from_node(node[key])
                if amount is not None:
                    return amount
        return None
    if isinstance(node, (list, tuple)):
        for item in node:
            amount = _amount_from_node(item)
            if amount is not None:
                return amount
        return None
    return parse_amount(node)


def _eforms_amount_candidates(root: Any) -> Iterator[_AmountCandidate]:
    for path, node in _walk(root):
        key = _last_key(path)
        priority = EFORMS_AMOUNT_PRIORITIES.get(key)
        if priority is None:
            continue
        amount = _amount_from_node(node)
        if amount is None:
            continue
        yield _AmountCandidate(
            amount=amount,
            priority=priority,
            lot_level="ProcurementProjectLot" in path,
            path=path,
        )


def _has_amount_ancestor(path: str) -> bool:
    """Vrai si un nœud parent est déjà un porteur de montant.

    Évite de compter deux fois ``valeurEstimee`` et son enfant ``valeur``, ou
    ``estimationValeur`` et son enfant ``valeur`` dans la somme des lots.
    """
    parts = path.split(".")
    for index in range(1, len(parts)):
        key = _last_key(".".join(parts[:index])).lower()
        if key in LEGACY_AMOUNT_PRIORITIES:
            return True
    return False


def _legacy_amount_candidates(root: Any) -> Iterator[_AmountCandidate]:
    for path, node in _walk(root):
        key = _last_key(path).lower()
        priority = LEGACY_AMOUNT_PRIORITIES.get(key)
        if priority is None or _has_amount_ancestor(path):
            continue
        amount = _amount_from_node(node)
        if amount is None:
            continue
        yield _AmountCandidate(
            amount=amount,
            priority=priority,
            lot_level=_is_lot_path(path),
            path=path,
        )


def _select_amount(candidates: list[_AmountCandidate]) -> Decimal | None:
    """Choisit le montant le plus fiable, puis projet avant somme des lots.

    La priorité est globale : un ``EstimatedOverallContractAmount`` de lot
    reste préférable à un ``FrameworkMaximumAmount`` de projet. À priorité
    égale, un montant projet prime ; sinon les lots sont additionnés.
    """
    if not candidates:
        return None

    best_priority = min(candidate.priority for candidate in candidates)
    at_priority = [candidate for candidate in candidates if candidate.priority == best_priority]

    project = [candidate for candidate in at_priority if not candidate.lot_level]
    if project:
        values = sorted({candidate.amount for candidate in project})
        return values[0] if len(values) == 1 else max(values)

    total = sum((candidate.amount for candidate in at_priority), Decimal("0"))
    return total if total <= MAX_AMOUNT else None


def _eforms_description(root: Mapping[str, Any]) -> str | None:
    for project in _iter_mappings(root.get("cac:ProcurementProject")):
        text = _clean_text(project.get("cbc:Description")) or _clean_text(project.get("cbc:Name"))
        if text:
            return _clip_description(text)
    for lot in _iter_mappings(root.get("cac:ProcurementProjectLot")):
        for project in _iter_mappings(lot.get("cac:ProcurementProject")):
            text = _clean_text(project.get("cbc:Description")) or _clean_text(
                project.get("cbc:Name")
            )
            if text:
                return _clip_description(text)
    return None


def _legacy_description(root: Mapping[str, Any], family: str) -> str | None:
    candidates: list[Any] = []
    if family == "FNSimple":
        candidates = [
            _get(root, "initial", "natureMarche", "description"),
            _get(root, "initial", "natureMarche", "intitule"),
            _get(root, "rectificatif", "natureMarche", "description"),
        ]
    elif family == "MAPA":
        candidates = [
            _get(root, "initial", "description", "objet"),
            _get(root, "initial", "caracteristiques", "principales"),
        ]
    elif family == "DSP":
        candidates = [
            _get(root, "initial", "descriptionMarche", "description"),
            _get(root, "initial", "descriptionMarche", "titreMarche"),
        ]
    elif family == "DIVERS":
        candidates = [
            _get(root, "initial", "description", "objet", "intLibre", "intituleLibreLibelle"),
            _get(root, "initial", "description", "descriptionMarche", "description"),
            _get(root, "initial", "description", "descriptionMarche", "objet"),
        ]
    elif family == "v230":
        candidates = [
            _get(root, "OBJET", "OBJET_COMPLET"),
            _get(root, "OBJET", "TITRE_MARCHE"),
        ]

    for candidate in candidates:
        text = _clean_text(candidate)
        if text:
            return _clip_description(text)
    return None


def _clip_description(text: str) -> str:
    return text[:MAX_DESCRIPTION_LENGTH]


def _eforms_lots(root: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    lots: list[dict[str, Any]] = []
    for lot in _iter_mappings(root.get("cac:ProcurementProjectLot")):
        project = next(_iter_mappings(lot.get("cac:ProcurementProject")), {})
        title = _clean_text(project.get("cbc:Name"))
        number = _lot_number(lot.get("cbc:ID"), title, prefer_title=True)
        description = _clean_text(project.get("cbc:Description"))
        cpv_codes = _unique_sorted(_eforms_project_cpv(project))
        nuts_codes = _unique_sorted(_eforms_project_nuts(project))
        amount = _select_amount(list(_eforms_amount_candidates(project)))
        duration = _duration_months(project.get("cac:PlannedPeriod"))
        start_date, end_date = _period_dates(project.get("cac:PlannedPeriod"))
        location = _eforms_location(project)

        if not any((number, title, description, cpv_codes, nuts_codes, amount)):
            continue
        lots.append(
            _lot_dict(
                number=number,
                title=title,
                description=description,
                cpv_codes=cpv_codes,
                nuts_codes=nuts_codes,
                amount=amount,
                duration_months=duration,
                start_date=start_date,
                end_date=end_date,
                location=location,
            )
        )
    return _dedupe_lots(lots)


def _legacy_lots(root: Mapping[str, Any], family: str) -> list[dict[str, Any]] | None:
    if family == "DSP":
        lots_node = _get(root, "initial", "descriptionMarche", "lots", "lot")
        if lots_node is None:
            lots_node = _get(root, "initial", "descriptionMarche", "lot")
    elif family in {"FNSimple", "MAPA", "DIVERS"}:
        lots_node = _get(root, "initial", "lots", "lot")
    elif family == "v230":
        lots_node = _get(root, "OBJET", "LOTS", "LOT")
    else:
        return None

    lots: list[dict[str, Any]] = []
    for lot in _iter_mappings(lots_node):
        description = _clean_text(lot.get("description")) or _clean_text(lot.get("DESCRIPTION"))
        title = _clean_text(lot.get("intituleLot")) or _clean_text(lot.get("INTITULE"))
        if title is None and family in {"FNSimple", "MAPA", "DIVERS", "v230"}:
            title = description
            description = None
        number = _lot_number(lot.get("numLot") or lot.get("NUM_LOT"), title)
        cpv_codes = _unique_sorted(_cpv_from_node(lot.get("codeCPV") or lot.get("CPV")))
        nuts_codes = _unique_sorted(_legacy_lot_nuts(lot))
        amount = _amount_from_node(lot.get("estimationValeur") or lot.get("VALEUR"))
        duration = _legacy_lot_duration(lot)
        start_date, end_date = _legacy_lot_dates(lot)
        location = _clean_text(lot.get("lieuExecutionLivraison")) or _clean_text(
            lot.get("LIEU_PRINCIPAL")
        )

        if not any((number, title, description, cpv_codes, nuts_codes, amount)):
            continue
        lots.append(
            _lot_dict(
                number=number,
                title=title,
                description=description,
                cpv_codes=cpv_codes,
                nuts_codes=nuts_codes,
                amount=amount,
                duration_months=duration,
                start_date=start_date,
                end_date=end_date,
                location=location,
            )
        )
    return _dedupe_lots(lots)


def _legacy_lot_nuts(lot: Mapping[str, Any]) -> Iterator[str]:
    for key in ("lieuCodeNUTS", "CODE_NUTS", "codeNUTS"):
        value = lot.get(key)
        if isinstance(value, Mapping):
            code = _normalize_nuts(value.get("codeNUTS") or value.get("#text"))
        else:
            code = _normalize_nuts(value)
        if code:
            yield code


def _legacy_lot_duration(lot: Mapping[str, Any]) -> int | None:
    duree = lot.get("dureeLot")
    if isinstance(duree, Mapping):
        return _int_or_none(duree.get("nbMois"))
    return _int_or_none(lot.get("DUREE_MOIS"))


def _legacy_lot_dates(lot: Mapping[str, Any]) -> tuple[str | None, str | None]:
    duree = lot.get("dureeLot")
    if isinstance(duree, Mapping):
        return _iso_date(duree.get("dateACompterDu")), _iso_date(duree.get("dateJusquau"))
    return _iso_date(lot.get("DATE_DEBUT")), _iso_date(lot.get("DATE_FIN"))


def _eforms_location(project: Mapping[str, Any]) -> str | None:
    for node in _iter_mappings(project.get("cac:RealizedLocation")):
        address = node.get("cac:Address")
        if isinstance(address, Mapping):
            city = _clean_text(address.get("cbc:CityName"))
            if city:
                return city
    return None


def _lot_number(
    value: Any,
    title: str | None = None,
    *,
    prefer_title: bool = False,
) -> str | None:
    text = _clean_text(value)
    if text:
        match = LOT_ID_RE.match(text)
        if match:
            number = match.group(1)
            # Le numéro humain peut différer de l'identifiant technique eForms
            # (`LOT-0010` avec un titre « Lot 2 ») : le titre prime alors.
            if prefer_title and title:
                derived = _lot_number_from_title(title)
                if derived is not None:
                    return derived
            # `LOT-0000` est le lot unique placeholder d'eForms : pas de numéro.
            return None if number == "0" else number
        return text[:32]

    # Legacy FNS/MAPA : le numéro est souvent absent et vit dans l'intitulé
    # (« Lot 3 : … », « 03 : … »).
    if title:
        return _lot_number_from_title(title)
    return None


def _lot_number_from_title(title: str) -> str | None:
    match = LOT_TITLE_NUMBER_RE.search(title)
    if match is None:
        match = LOT_TITLE_PREFIX_RE.match(title)
    if match is None:
        return None
    number = match.group(1)
    return None if number == "0" else number


def _dedupe_lots(lots: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """Dédoublonne les lots exacts et les numéros répétés.

    Les avis legacy contiennent parfois deux entrées pour le même lot (avis
    rectificatif). On garde alors la plus complète ; les lots sans numéro
    restent distincts.
    """
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    by_number: dict[str, int] = {}

    for lot in lots:
        key = json.dumps(lot, sort_keys=True, ensure_ascii=False, default=str)
        if key in seen:
            continue
        seen.add(key)

        number = lot.get("number")
        if number is None:
            result.append(lot)
            continue
        if number in by_number:
            index = by_number[number]
            if _lot_score(lot) > _lot_score(result[index]):
                result[index] = lot
            continue
        by_number[number] = len(result)
        result.append(lot)

    return result or None


def _lot_score(lot: Mapping[str, Any]) -> int:
    fields = (
        "title",
        "description",
        "amount_eur",
        "duration_months",
        "start_date",
        "end_date",
        "location",
    )
    score = sum(1 for field in fields if lot.get(field) not in (None, "", []))
    score += len(lot.get("cpv_codes") or [])
    score += len(lot.get("nuts_codes") or [])
    return score


def _lot_dict(
    *,
    number: str | None,
    title: str | None,
    description: str | None,
    cpv_codes: list[str],
    nuts_codes: list[str],
    amount: Decimal | None,
    duration_months: int | None,
    start_date: str | None,
    end_date: str | None,
    location: str | None,
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "description": description,
        "cpv_codes": cpv_codes,
        "nuts_codes": nuts_codes,
        "amount_eur": float(amount) if amount is not None else None,
        "duration_months": duration_months,
        "start_date": start_date,
        "end_date": end_date,
        "location": location,
    }


def _duration_months(period: Any) -> int | None:
    if not isinstance(period, Mapping):
        return None
    measure = period.get("cbc:DurationMeasure")
    if isinstance(measure, Mapping):
        text = _plain(measure.get("#text"))
        unit = str(measure.get("@unitCode") or "").upper()
    else:
        text = _plain(measure)
        unit = ""

    value = _int_or_none(text)
    if value is None:
        return None
    if unit in {"MONTH", "MONTHS", "MOIS"}:
        return value
    if unit in {"YEAR", "YEARS", "ANNEE", "AN", "ANS"}:
        return value * 12
    if unit in {"DAY", "DAYS", "JOUR", "JOURS"}:
        return max(1, value // 30)
    return None


def _period_dates(period: Any) -> tuple[str | None, str | None]:
    if not isinstance(period, Mapping):
        return None, None
    return _iso_date(period.get("cbc:StartDate")), _iso_date(period.get("cbc:EndDate"))


def _iso_date(value: Any) -> str | None:
    text = _clean_text(value)
    if not text:
        return None
    candidate = text[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(candidate, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _int_or_none(value: Any) -> int | None:
    text = _plain(value)
    if not text:
        return None
    match = re.search(r"-?\d+(?:[.,]\d+)?", text)
    if match is None:
        return None
    try:
        number = int(float(match.group().replace(",", ".")))
    except ValueError:
        return None
    return number if number >= 0 else None
