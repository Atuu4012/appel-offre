"""Référentiel des régions françaises pour le compilateur SQL.

Les avis eForms portent des codes NUTS (``FR101``…) tandis que les avis
legacy n'exposent souvent qu'un ``code_departement``. Une région est donc
compilée en **deux prédicats** : préfixe NUTS **ou** appartenance à la liste
des départements. Cela évite de perdre les avis FNS/MAPA, qui n'ont pas de
NUTS.

Le contrat exposé au LLM accepte un code INSEE (``11``) ou un nom normalisé
(``Île-de-France``, ``ile de france``, ``IDF``). Les noms sont ramenés au code
INSEE avant stockage dans ``HardFilters.regions``.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


class UnknownRegion(ValueError):
    """Région absente du référentiel."""


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    nuts_prefixes: tuple[str, ...]
    departments: tuple[str, ...]


# Codes INSEE des régions (métropole + outre-mer). Les préfixes NUTS 2021
# couvrent les codes à 3 caractères utilisés par les avis BOAMP.
REGIONS: dict[str, Region] = {
    "11": Region("11", "Île-de-France", ("FR1",), ("75", "77", "78", "91", "92", "93", "94", "95")),
    "24": Region(
        "24",
        "Centre-Val de Loire",
        ("FRB",),
        ("18", "28", "36", "37", "41", "45"),
    ),
    "27": Region(
        "27",
        "Bourgogne-Franche-Comté",
        ("FRC",),
        ("21", "25", "39", "58", "70", "71", "89", "90"),
    ),
    "28": Region("28", "Normandie", ("FRD",), ("14", "27", "50", "61", "76")),
    "32": Region("32", "Hauts-de-France", ("FRE",), ("02", "59", "60", "62", "80")),
    "44": Region(
        "44",
        "Grand Est",
        ("FRF",),
        ("08", "10", "51", "52", "54", "55", "57", "67", "68", "88"),
    ),
    "52": Region("52", "Pays de la Loire", ("FRG",), ("44", "49", "53", "72", "85")),
    "53": Region("53", "Bretagne", ("FRH",), ("22", "29", "35", "56")),
    "75": Region(
        "75",
        "Nouvelle-Aquitaine",
        ("FRI",),
        ("16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"),
    ),
    "76": Region(
        "76",
        "Occitanie",
        ("FRJ",),
        ("09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"),
    ),
    "84": Region(
        "84",
        "Auvergne-Rhône-Alpes",
        ("FRK",),
        ("01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"),
    ),
    "93": Region(
        "93", "Provence-Alpes-Côte d'Azur", ("FRL",), ("04", "05", "06", "13", "83", "84")
    ),
    "94": Region("94", "Corse", ("FRM",), ("2A", "2B")),
    "01": Region("01", "Guadeloupe", ("FRY1",), ("971",)),
    "02": Region("02", "Martinique", ("FRY2",), ("972",)),
    "03": Region("03", "Guyane", ("FRY3",), ("973",)),
    "04": Region("04", "La Réunion", ("FRY4",), ("974",)),
    "06": Region("06", "Mayotte", ("FRY5",), ("976",)),
}

ALIASES: dict[str, str] = {
    "ile-de-france": "11",
    "ile de france": "11",
    "idf": "11",
    "centre-val-de-loire": "24",
    "centre val de loire": "24",
    "centre": "24",
    "bourgogne-franche-comte": "27",
    "bourgogne franche comte": "27",
    "bfc": "27",
    "normandie": "28",
    "hauts-de-france": "32",
    "hauts de france": "32",
    "grand-est": "44",
    "grand est": "44",
    "pays-de-la-loire": "52",
    "pays de la loire": "52",
    "bretagne": "53",
    "nouvelle-aquitaine": "75",
    "nouvelle aquitaine": "75",
    "occitanie": "76",
    "auvergne-rhone-alpes": "84",
    "auvergne rhone alpes": "84",
    "ara": "84",
    "provence-alpes-cote-d-azur": "93",
    "provence alpes cote d azur": "93",
    "provence-alpes-cote-dazur": "93",
    "paca": "93",
    "corse": "94",
    "guadeloupe": "01",
    "martinique": "02",
    "guyane": "03",
    "la-reunion": "04",
    "la reunion": "04",
    "reunion": "04",
    "mayotte": "06",
}

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _slug(value: str) -> str:
    lowered = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return _NON_ALNUM.sub("-", lowered.strip().lower()).strip("-")


def normalize_region(value: str) -> str:
    """Ramène un code INSEE ou un nom de région au code INSEE canonique."""
    raw = value.strip()
    if not raw:
        raise UnknownRegion("région vide")

    if raw in REGIONS:
        return raw

    # Un code à un chiffre est complété (« 1 » → « 01 », Guadeloupe).
    padded = raw.zfill(2)
    if padded in REGIONS:
        return padded

    key = _slug(raw)
    code = ALIASES.get(key)
    if code is not None:
        return code

    # « Île de France » et « ile-de-france » produisent le même slug.
    raise UnknownRegion(f"région inconnue : {value!r}")


def get_region(code: str) -> Region:
    try:
        return REGIONS[code]
    except KeyError as exc:
        raise UnknownRegion(f"région inconnue : {code!r}") from exc
