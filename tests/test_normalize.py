from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from app.ingestion.normalize import (
    NormalizedNotice,
    detect_defense,
    normalize_cpv,
    normalize_notice,
    parse_amount,
    parse_donnees,
)
from app.ingestion.storage import notice_values


def eforms_record() -> dict[str, Any]:
    project = {
        "cbc:Description": {"@languageID": "FRA", "#text": "Prestations de traduction"},
        "cac:MainCommodityClassification": {
            "cbc:ItemClassificationCode": {"@listName": "cpv", "#text": "79540000"}
        },
        "cac:AdditionalCommodityClassification": {
            "cbc:ItemClassificationCode": {"@listName": "cpv", "#text": "79530000"}
        },
        "cac:RequestedTenderTotal": {
            "cbc:EstimatedOverallContractAmount": {"@currencyID": "EUR", "#text": "250000"}
        },
        "cac:RealizedLocation": {
            "cac:Address": {
                "cbc:CountrySubentityCode": {"@listName": "nuts", "#text": "FR101"},
            }
        },
    }
    lots = [
        {
            "cbc:ID": {"@schemeName": "Lot", "#text": "LOT-0001"},
            "cac:ProcurementProject": {
                "cbc:Name": {"@languageID": "FRA", "#text": "Interprétariat téléphonique"},
                "cbc:Description": {"@languageID": "FRA", "#text": "Interprétariat par téléphone"},
                "cac:MainCommodityClassification": {
                    "cbc:ItemClassificationCode": {"@listName": "cpv", "#text": "79540000"}
                },
                "cac:RequestedTenderTotal": {
                    "cbc:EstimatedOverallContractAmount": {
                        "@currencyID": "EUR",
                        "#text": "100000",
                    }
                },
                "cac:RealizedLocation": {
                    "cac:Address": {
                        "cbc:CountrySubentityCode": {"@listName": "nuts", "#text": "FR101"},
                        "cbc:CityName": "Paris",
                    }
                },
                "cac:PlannedPeriod": {"cbc:DurationMeasure": {"@unitCode": "MONTH", "#text": "48"}},
            },
        },
        {
            "cbc:ID": {"@schemeName": "Lot", "#text": "LOT-0002"},
            "cac:ProcurementProject": {
                "cbc:Name": {"@languageID": "FRA", "#text": "Interprétariat sur site"},
                "cac:MainCommodityClassification": {
                    "cbc:ItemClassificationCode": {"@listName": "cpv", "#text": "79530000"}
                },
                "cac:RequestedTenderTotal": {
                    "cbc:EstimatedOverallContractAmount": {
                        "@currencyID": "EUR",
                        "#text": "150000",
                    }
                },
                "cac:RealizedLocation": {
                    "cac:Address": {
                        "cbc:CountrySubentityCode": {"@listName": "nuts", "#text": "FR102"},
                    }
                },
            },
        },
    ]
    return {
        "idweb": "26-114493",
        "objet": "Prestations de traduction et d'interprétariat",
        "nomacheteur": "COALLIA",
        "perimetre": "DIRECTIVE-24",
        "donnees": json.dumps(
            {
                "EFORMS": {
                    "ContractNotice": {
                        "cac:ProcurementProject": project,
                        "cac:ProcurementProjectLot": lots,
                    }
                }
            }
        ),
    }


def fns_record(**overrides: Any) -> dict[str, Any]:
    root = {
        "FNSimple": {
            "initial": {
                "natureMarche": {
                    "intitule": "Réfection des voiries",
                    "description": "Réfection des voiries communales",
                    "codeCPV": {"objetPrincipal": {"classPrincipale": "45232130"}},
                    "valeurEstimee": {"@devise": "EUR", "valeur": "200000"},
                },
                "lots": {
                    "lot": [
                        {
                            "description": "Lot 1 — Voiries",
                            "codeCPV": {"objetPrincipal": {"classPrincipale": "45232130"}},
                            "estimationValeur": {"@devise": "EUR", "valeur": "55000"},
                        },
                        {
                            "description": "Lot 2 — Ouvrages",
                            "codeCPV": {"objetPrincipal": {"classPrincipale": "45223220"}},
                            "estimationValeur": {"@devise": "EUR", "valeur": "16500"},
                        },
                    ]
                },
            }
        }
    }
    root["FNSimple"]["initial"].update(overrides)
    return {
        "idweb": "26-115161",
        "objet": "Réfection des voiries",
        "nomacheteur": "Ville de Bouéni",
        "perimetre": "FNSimple",
        "donnees": json.dumps(root),
    }


def test_eforms_extracts_cpv_amount_nuts_and_lots() -> None:
    normalized = normalize_notice(eforms_record())

    assert normalized.cpv_codes == ["79530000", "79540000"]
    assert normalized.cpv_divisions == ["79"]
    assert normalized.cpv_classes == ["7953", "7954"]
    assert normalized.nuts_codes == ["FR101", "FR102"]
    assert normalized.amount_eur == Decimal("250000.00")
    assert normalized.description == "Prestations de traduction"
    assert normalized.lots is not None
    assert len(normalized.lots) == 2

    first = normalized.lots[0]
    assert first["number"] == "1"
    assert first["title"] == "Interprétariat téléphonique"
    assert first["description"] == "Interprétariat par téléphone"
    assert first["cpv_codes"] == ["79540000"]
    assert first["nuts_codes"] == ["FR101"]
    assert first["amount_eur"] == 100000.0
    assert first["duration_months"] == 48
    assert first["location"] == "Paris"


def test_eforms_amount_falls_back_to_lots_sum() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    del donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]["cac:RequestedTenderTotal"]
    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert normalized.amount_eur == Decimal("250000.00")


def test_eforms_estimated_lot_amount_beats_project_framework_maximum() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    project = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]
    del project["cac:RequestedTenderTotal"]
    project["ext:UBLExtensions"] = {
        "efbc:FrameworkMaximumAmount": {"@currencyID": "EUR", "#text": "500000"}
    }
    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert normalized.amount_eur == Decimal("250000.00")


def test_eforms_ignores_non_cpv_classification_codes() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    project = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]
    project["cac:MainCommodityClassification"]["cbc:ItemClassificationCode"] = [
        {"@listName": "cpv", "#text": "45232130-2"},
        {"@listName": "nuts", "#text": "FR101"},
    ]
    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert "45232130" in normalized.cpv_codes
    assert "FR101" not in normalized.cpv_codes


def test_legacy_fns_extracts_project_amount_and_lots() -> None:
    normalized = normalize_notice(fns_record())

    assert normalized.cpv_codes == ["45223220", "45232130"]
    assert normalized.amount_eur == Decimal("200000.00")
    assert normalized.description == "Réfection des voiries communales"
    assert normalized.lots is not None
    assert len(normalized.lots) == 2
    assert normalized.lots[0]["title"] == "Lot 1 — Voiries"
    assert normalized.lots[0]["description"] is None
    assert normalized.lots[0]["cpv_codes"] == ["45232130"]
    assert normalized.lots[0]["amount_eur"] == 55000.0


def test_legacy_fns_fourchette_uses_high_bound() -> None:
    record = fns_record(
        natureMarche={
            "description": "Fourchette",
            "valeurEstimee": {
                "@devise": "EUR",
                "fourchette": {"valeurBasse": "70000", "valeurHaute": "90000"},
            },
        },
        lots=None,
    )

    normalized = normalize_notice(record)

    assert normalized.amount_eur == Decimal("90000.00")


def test_legacy_dsp_single_lot_and_nuts() -> None:
    record = {
        "idweb": "26-115267",
        "objet": "Délégation de service public",
        "perimetre": "DSP",
        "donnees": json.dumps(
            {
                "DSP": {
                    "organisme": {"codeNUTS": "FRI23"},
                    "initial": {
                        "descriptionMarche": {
                            "titreMarche": "Gestion du centre équestre",
                            "description": "Délégation de service public",
                            "CPV": {"objetPrincipal": {"classPrincipale": "92610000"}},
                            "estimationValeurTotal": {"@devise": "EUR", "valeur": "7500000"},
                            "lot": {
                                "intituleLot": "Lot unique",
                                "description": "Gestion et exploitation",
                                "CPV": {"objetComplementaire": {"classPrincipale": "92610000"}},
                                "lieuCodeNUTS": {"codeNUTS": "FRI23"},
                                "dureeLot": {
                                    "dateACompterDu": "2027-08-01",
                                    "dateJusquau": "2036-07-31",
                                },
                                "estimationValeur": {"@devise": "EUR", "valeur": "7500000"},
                            },
                        }
                    },
                }
            }
        ),
    }

    normalized = normalize_notice(record)

    assert normalized.amount_eur == Decimal("7500000.00")
    assert normalized.nuts_codes == ["FRI23"]
    assert normalized.lots is not None
    assert len(normalized.lots) == 1
    lot = normalized.lots[0]
    assert lot["title"] == "Lot unique"
    assert lot["description"] == "Gestion et exploitation"
    assert lot["start_date"] == "2027-08-01"
    assert lot["end_date"] == "2036-07-31"
    assert lot["amount_eur"] == 7500000.0


def test_legacy_mapa_lots_without_cpv_or_amount() -> None:
    record = {
        "idweb": "26-115207",
        "objet": "Travaux de désamiantage",
        "perimetre": "MAPA",
        "donnees": json.dumps(
            {
                "MAPA": {
                    "initial": {
                        "description": {"objet": "Travaux de désamiantage"},
                        "lots": {
                            "lot": [
                                {"numLot": "1", "description": "Lot A"},
                                {"numLot": "2", "description": "Lot B"},
                            ]
                        },
                    }
                }
            }
        ),
    }

    normalized = normalize_notice(record)

    assert normalized.cpv_codes == []
    assert normalized.amount_eur is None
    assert normalized.lots is not None
    assert [lot["number"] for lot in normalized.lots] == ["1", "2"]
    assert normalized.lots[0]["title"] == "Lot A"


def test_legacy_divers_amount_from_attribution() -> None:
    record = {
        "idweb": "26-113706",
        "objet": "Mission d'économie de la construction",
        "perimetre": "AUTRE",
        "donnees": json.dumps(
            {
                "DIVERS": {
                    "initial": {
                        "description": {
                            "descriptionMarche": {
                                "CPV": {"objetPrincipal": {"classPrincipale": "71241000"}}
                            }
                        }
                    },
                    "attribution": {
                        "autresInformations": {
                            "valeurTotaleEstimee": {"@devise": "EUR", "valeur": "15972"}
                        }
                    },
                }
            }
        ),
    }

    normalized = normalize_notice(record)

    assert normalized.cpv_codes == ["71241000"]
    assert normalized.amount_eur == Decimal("15972.00")


def test_legacy_v230_uppercase_schema() -> None:
    record = {
        "idweb": "23-73480",
        "objet": "Réfection de la toiture",
        "perimetre": "FNSimple",
        "donnees": json.dumps(
            {
                "IDENTITE": {"DENOMINATION": "COMMUNE DE MARTIGUES"},
                "OBJET": {
                    "TITRE_MARCHE": "Réfection de la toiture",
                    "OBJET_COMPLET": "Réfection de la toiture de la salle",
                    "CPV": {"PRINCIPAL": "45260000"},
                    "CARACTERISTIQUES": {"VALEUR_TOTALE": {"@DEVISE": "EUR", "#text": "151000"}},
                    "LOTS": {
                        "LOT": [
                            {
                                "DESCRIPTION": "Lot 1 — Couverture",
                                "CPV": {"PRINCIPAL": "45260000"},
                                "CODE_NUTS": "FRK26",
                                "VALEUR": {"@DEVISE": "EUR", "#text": "151000"},
                                "DUREE_MOIS": "3",
                            }
                        ]
                    },
                },
            }
        ),
    }

    normalized = normalize_notice(record)

    assert normalized.cpv_codes == ["45260000"]
    assert normalized.amount_eur == Decimal("151000.00")
    assert normalized.nuts_codes == ["FRK26"]
    assert normalized.description == "Réfection de la toiture de la salle"
    assert normalized.lots is not None
    assert normalized.lots[0]["title"] == "Lot 1 — Couverture"
    assert normalized.lots[0]["duration_months"] == 3


def test_defense_from_perimetre() -> None:
    assert detect_defense({"perimetre": "CMP-2006-DEFENSE"}) == (
        True,
        "périmètre CMP-2006-DEFENSE",
    )
    assert detect_defense({"perimetre": "DIRECTIVE-81"}) == (True, "périmètre DIRECTIVE-81")


def test_defense_from_explicit_wording() -> None:
    is_defense, reason = detect_defense(
        {"objet": "Accord-cadre de défense ou de sécurité pour la maintenance"}
    )
    assert is_defense is True
    assert reason is not None


def test_defense_defaults_to_false() -> None:
    assert detect_defense({"perimetre": "DIRECTIVE-24", "objet": "Fournitures"}) == (False, None)


def test_defense_from_perimetre_list_and_exact_code() -> None:
    assert detect_defense({"perimetre": ["DIRECTIVE-24", "DIRECTIVE-81"]}) == (
        True,
        "périmètre DIRECTIVE-81",
    )
    assert detect_defense({"perimetre": "DIRECTIVE-810"}) == (False, None)


def test_legacy_dsp_nuts_ignore_buyer_and_holder() -> None:
    record = {
        "idweb": "26-115055",
        "objet": "Délégation de service public",
        "perimetre": "DSP",
        "donnees": json.dumps(
            {
                "DSP": {
                    "organisme": {"codeNUTS": "FRK24"},
                    "initial": {
                        "communication": {
                            "infosCompl": {"adresseInfosCompl": {"codeNUTS": "FRK24"}}
                        },
                        "descriptionMarche": {
                            "lot": {
                                "intituleLot": "Lot unique",
                                "lieuCodeNUTS": {"codeNUTS": "FRJ15"},
                            }
                        },
                    },
                    "attribution": {
                        "attribution": {
                            "lotMarche": {
                                "attributionOui": {"titulaire": {"adresse": {"codeNUTS": "FRK24"}}}
                            }
                        }
                    },
                }
            }
        ),
    }

    assert normalize_notice(record).nuts_codes == ["FRJ15"]


def test_legacy_lot_number_is_derived_from_title() -> None:
    record = fns_record(
        lots={
            "lot": [
                {"description": "Lot 3 : Travaux de voirie"},
                {"description": "07 - Peinture intérieure"},
                {"description": "Lot 2Plantes bulbeuses"},
            ]
        }
    )

    normalized = normalize_notice(record)

    assert normalized.lots is not None
    assert [lot["number"] for lot in normalized.lots] == ["3", "7", "2"]


def test_duplicate_lots_are_deduplicated() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    lots = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProjectLot"]
    lots.append(json.loads(json.dumps(lots[0])))
    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert normalized.lots is not None
    assert len(normalized.lots) == 2


def test_eforms_lot_number_prefers_human_title() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    lot = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProjectLot"][0]
    lot["cbc:ID"]["#text"] = "LOT-0010"
    lot["cac:ProcurementProject"]["cbc:Name"]["#text"] = "Lot 2 : Interprétariat"

    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert normalized.lots is not None
    assert normalized.lots[0]["number"] == "2"


def test_duplicate_lot_number_keeps_the_richest_entry() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    lots = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProjectLot"]
    lots.append(
        {
            "cbc:ID": {"@schemeName": "Lot", "#text": "LOT-0002"},
            "cac:ProcurementProject": {"cbc:Name": {"#text": "Version pauvre"}},
        }
    )
    record["donnees"] = json.dumps(donnees)

    normalized = normalize_notice(record)

    assert normalized.lots is not None
    assert len(normalized.lots) == 2
    assert normalized.lots[1]["title"] == "Interprétariat sur site"


def test_parse_donnees_handles_double_encoding_and_single_item_list() -> None:
    payload = {"EFORMS": {"ContractNotice": {}}}

    assert parse_donnees(payload) == payload
    assert parse_donnees(json.dumps(payload)) == payload
    assert parse_donnees(json.dumps(json.dumps(payload))) == payload
    assert parse_donnees([payload]) == payload
    assert parse_donnees(json.dumps([payload])) == payload
    assert parse_donnees("not json") is None


def test_parse_amount_edge_cases() -> None:
    assert parse_amount("1.234.567 €") == Decimal("1234567.00")
    assert parse_amount("1.234") == Decimal("1234.00")
    assert parse_amount("2,5 M€") == Decimal("2500000.00")
    assert parse_amount("1 000 k€") == Decimal("1000000.00")
    assert parse_amount("1,5 million d'euros") == Decimal("1500000.00")
    assert parse_amount("$1,000") is None
    assert parse_amount("1000 USD") is None
    assert parse_amount(float("nan")) is None
    assert parse_amount(float("inf")) is None


def test_non_eur_and_zero_amounts_are_ignored() -> None:
    usd = fns_record(
        natureMarche={
            "description": "En dollars",
            "valeurEstimee": {"@devise": "USD", "valeur": "1000"},
        },
        lots=None,
    )
    zero = fns_record(
        natureMarche={
            "description": "Montant nul",
            "valeurEstimee": {"@devise": "EUR", "valeur": "0"},
        },
        lots=None,
    )

    assert normalize_notice(usd).amount_eur is None
    assert normalize_notice(zero).amount_eur is None


def test_missing_or_malformed_donnees_is_safe() -> None:
    for donnees in (None, "", "not json", "[]", "{}", '{"EFORMS": {}}'):
        normalized = normalize_notice({"idweb": "26-000001", "donnees": donnees})
        assert isinstance(normalized, NormalizedNotice)
        assert normalized.cpv_codes == []
        assert normalized.amount_eur is None
        assert normalized.lots is None


def test_description_cleaning_removes_invisible_and_collapses_spaces() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]["cbc:Description"] = {
        "#text": "\u200b  Bonjour\n\n  le   monde  "
    }
    record["donnees"] = json.dumps(donnees)

    assert normalize_notice(record).description == "Bonjour le monde"


def test_description_cleaning_strips_double_escaped_html() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]["cbc:Description"] = {
        "#text": (
            "Travaux &amp;lt;br/&amp;gt; de voirie &amp;lt;p&amp;gt;Centre-ville&amp;lt;/p&amp;gt;"
        )
    }
    record["donnees"] = json.dumps(donnees)

    description = normalize_notice(record).description

    assert description == "Travaux de voirie Centre-ville"


def test_description_cleaning_keeps_angle_bracket_text() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]["cbc:Description"] = {
        "#text": "Bâtiment <Bâtiment principal> à rénover"
    }
    record["donnees"] = json.dumps(donnees)

    assert normalize_notice(record).description == "Bâtiment <Bâtiment principal> à rénover"


def test_eforms_description_falls_back_to_project_name() -> None:
    record = eforms_record()
    donnees = json.loads(record["donnees"])
    project = donnees["EFORMS"]["ContractNotice"]["cac:ProcurementProject"]
    del project["cbc:Description"]
    project["cbc:Name"] = {"#text": "Prestations de traduction"}

    record["donnees"] = json.dumps(donnees)

    assert normalize_notice(record).description == "Prestations de traduction"


def test_cpv_helpers() -> None:
    assert normalize_cpv("45232130-2") == "45232130"
    assert normalize_cpv("45 232 130") == "45232130"
    assert normalize_cpv("123") is None
    assert normalize_cpv("00000000") is None
    assert parse_amount("215 000,50 €") == Decimal("215000.50")
    assert parse_amount("1,234.56") == Decimal("1234.56")
    assert parse_amount("-10") is None


def test_notice_values_includes_normalized_fields() -> None:
    values = notice_values(eforms_record())

    assert values["amount_eur"] == Decimal("250000.00")
    assert values["cpv_codes"] == ["79530000", "79540000"]
    assert values["cpv_divisions"] == ["79"]
    assert values["cpv_classes"] == ["7953", "7954"]
    assert values["nuts_codes"] == ["FR101", "FR102"]
    assert values["description"] == "Prestations de traduction"
    assert values["lots"] is not None
    assert len(values["lots"]) == 2
    assert values["is_defense"] is False
