"""Heuristique déterministe de typage d'acheteur.

La table ``buyers`` n'est pas encore alimentée : aucune donnée d'entreprise
n'est utilisée dans le MVP, et BOAMP ne fournit pas de type d'acheteur
normalisé. En attendant l'enrichissement (J8), ``buyer_types`` est compilé en
motifs sur ``buyer_name_raw``.

C'est volontairement **approximatif** : le filtre sert au pré-filtrage, jamais
à une décision finale. Les motifs couvrent les dénominations françaises
courantes (« Ville de… », « CHU… », « Ministère… »). ``AUTRE`` correspond aux
noms qui ne matchent aucun motif connu.
"""

from __future__ import annotations

from app.matching.schemas import BuyerType

BUYER_TYPE_KEYWORDS: dict[BuyerType, tuple[str, ...]] = {
    BuyerType.HOPITAL: (
        "hopital",
        "hôpital",
        "chu",
        "chr",
        "centre hospitalier",
        "centre hospitalier universitaire",
        "groupe hospitalier",
        "hospices",
        "polyclinique",
        "clinique",
        "e.h.p.a.d",
        "ehpad",
    ),
    BuyerType.ETAT: (
        "etat",
        "état",
        "ministere",
        "ministère",
        "prefecture",
        "préfecture",
        "sous-prefecture",
        "sous-préfecture",
        "direction generale",
        "direction générale",
        "direction departementale",
        "direction départementale",
        "direction regionale",
        "direction régionale",
        "gendarmerie",
        "armee",
        "armée",
        "defense",
        "défense",
        "tribunal",
        "cour d'appel",
        "conseil d'etat",
        "conseil d'état",
        "agence nationale",
    ),
    BuyerType.COLLECTIVITE: (
        "commune",
        "ville",
        "mairie",
        "departement",
        "département",
        "region",
        "région",
        "metropole",
        "métropole",
        "eurometropole",
        "eurométropole",
        "agglomeration",
        "agglomération",
        "communaute urbaine",
        "communauté urbaine",
        "communaute d'agglomeration",
        "communauté d'agglomération",
        "communaute de communes",
        "communauté de communes",
        "conseil general",
        "conseil général",
        "conseil regional",
        "conseil régional",
        "collectivite",
        "collectivité",
        "syndicat",
        "ccas",
        "caisse des ecoles",
        "caisse des écoles",
    ),
    BuyerType.ETABLISSEMENT_PUBLIC: (
        "etablissement",
        "établissement",
        "universite",
        "université",
        "ecole",
        "école",
        "institut",
        "agence",
        "office",
        "chambre",
        "centre national",
        "cnrs",
        "inserm",
        "ademe",
        "cerema",
        "anru",
        "voies navigables",
        "mobilites",
        "mobilités",
        "hopitaux",
        "hôpitaux",
    ),
    BuyerType.ENTREPRISE_PUBLIQUE: (
        "societe",
        "société",
        "epic",
        "sem",
        "spl",
        "scic",
        "edf",
        "engie",
        "sncf",
        "ratp",
        "la poste",
        "veolia",
        "suez",
        "totalenergies",
        "orange",
        "societe du grand paris",
        "société du grand paris",
    ),
}

ALL_BUYER_KEYWORDS: tuple[str, ...] = tuple(
    dict.fromkeys(keyword for keywords in BUYER_TYPE_KEYWORDS.values() for keyword in keywords)
)
