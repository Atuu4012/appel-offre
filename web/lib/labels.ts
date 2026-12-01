export const FAMILY_LABELS: Record<string, string> = {
  JOUE: "Avis européen",
  FNS: "Avis national",
  MAPA: "Procédure adaptée",
  DSP: "Service public",
  DIVERS: "Avis divers",
};

export const MARKET_LABELS: Record<string, string> = {
  TRAVAUX: "Travaux",
  SERVICES: "Services",
  FOURNITURES: "Fournitures",
};

export const PROCEDURE_LABELS: Record<string, string> = {
  OUVERT: "Ouvert",
  RESTREINT: "Restreint",
  NEGOCIE: "Négocié",
  NEGOCIEE: "Négocié",
  PROCEDURE_NEGOCIEE: "Négocié",
  DIALOGUE_COMPETITIF: "Dialogue compétitif",
  ADAPTE: "Adapté",
  PROCEDURE_ADAPTE: "Adapté / MAPA",
  AUTRE: "Autre",
  DSP: "Délégation de service public",
};

export const CPV_DIVISIONS: Record<string, string> = {
  "03": "Produits agricoles et pêche",
  "09": "Énergie et combustibles",
  "14": "Industries extractives",
  "15": "Alimentation et boissons",
  "16": "Machines agricoles",
  "18": "Vêtements et chaussures",
  "19": "Cuir, textile, plastique",
  "22": "Imprimés",
  "24": "Produits chimiques",
  "30": "Matériel de bureau",
  "31": "Machines électriques",
  "32": "Radio, télévision, communication",
  "33": "Équipements médicaux",
  "34": "Véhicules et transport",
  "35": "Équipements de sécurité",
  "37": "Sport, jeux, musique",
  "38": "Laboratoire et optique",
  "39": "Ameublement",
  "41": "Eau",
  "42": "Machines industrielles",
  "43": "Machines de chantier",
  "44": "Matériaux de construction",
  "45": "Travaux de construction",
  "48": "Logiciels et matériel informatique",
  "50": "Réparation et entretien",
  "51": "Installation",
  "55": "Hôtellerie et restauration",
  "60": "Transport",
  "63": "Services de transport",
  "64": "Télécommunications",
  "65": "Distribution d'eau et d'énergie",
  "66": "Services financiers",
  "70": "Services immobiliers",
  "71": "Architecture et ingénierie",
  "72": "Conseil informatique",
  "73": "Recherche et développement",
  "75": "Administration publique",
  "76": "Administration pétrolière",
  "77": "Services agricoles et paysagers",
  "79": "Services aux entreprises",
  "80": "Enseignement et formation",
  "85": "Santé et action sociale",
  "90": "Eau, déchets, propreté",
  "92": "Loisirs, culture, sport",
  "98": "Services communautaires",
};

export const DEPARTMENTS: Record<string, string> = {
  "01": "Ain",
  "02": "Aisne",
  "03": "Allier",
  "04": "Alpes-de-Haute-Provence",
  "05": "Hautes-Alpes",
  "06": "Alpes-Maritimes",
  "07": "Ardèche",
  "08": "Ardennes",
  "09": "Ariège",
  "10": "Aube",
  "11": "Aude",
  "12": "Aveyron",
  "13": "Bouches-du-Rhône",
  "14": "Calvados",
  "15": "Cantal",
  "16": "Charente",
  "17": "Charente-Maritime",
  "18": "Cher",
  "19": "Corrèze",
  "2A": "Corse-du-Sud",
  "2B": "Haute-Corse",
  "21": "Côte-d'Or",
  "22": "Côtes-d'Armor",
  "23": "Creuse",
  "24": "Dordogne",
  "25": "Doubs",
  "26": "Drôme",
  "27": "Eure",
  "28": "Eure-et-Loir",
  "29": "Finistère",
  "30": "Gard",
  "31": "Haute-Garonne",
  "32": "Gers",
  "33": "Gironde",
  "34": "Hérault",
  "35": "Ille-et-Vilaine",
  "36": "Indre",
  "37": "Indre-et-Loire",
  "38": "Isère",
  "39": "Jura",
  "40": "Landes",
  "41": "Loir-et-Cher",
  "42": "Loire",
  "43": "Haute-Loire",
  "44": "Loire-Atlantique",
  "45": "Loiret",
  "46": "Lot",
  "47": "Lot-et-Garonne",
  "48": "Lozère",
  "49": "Maine-et-Loire",
  "50": "Manche",
  "51": "Marne",
  "52": "Haute-Marne",
  "53": "Mayenne",
  "54": "Meurthe-et-Moselle",
  "55": "Meuse",
  "56": "Morbihan",
  "57": "Moselle",
  "58": "Nièvre",
  "59": "Nord",
  "60": "Oise",
  "61": "Orne",
  "62": "Pas-de-Calais",
  "63": "Puy-de-Dôme",
  "64": "Pyrénées-Atlantiques",
  "65": "Hautes-Pyrénées",
  "66": "Pyrénées-Orientales",
  "67": "Bas-Rhin",
  "68": "Haut-Rhin",
  "69": "Rhône",
  "70": "Haute-Saône",
  "71": "Saône-et-Loire",
  "72": "Sarthe",
  "73": "Savoie",
  "74": "Haute-Savoie",
  "75": "Paris",
  "76": "Seine-Maritime",
  "77": "Seine-et-Marne",
  "78": "Yvelines",
  "79": "Deux-Sèvres",
  "80": "Somme",
  "81": "Tarn",
  "82": "Tarn-et-Garonne",
  "83": "Var",
  "84": "Vaucluse",
  "85": "Vendée",
  "86": "Vienne",
  "87": "Haute-Vienne",
  "88": "Vosges",
  "89": "Yonne",
  "90": "Territoire de Belfort",
  "91": "Essonne",
  "92": "Hauts-de-Seine",
  "93": "Seine-Saint-Denis",
  "94": "Val-de-Marne",
  "95": "Val-d'Oise",
  "971": "Guadeloupe",
  "972": "Martinique",
  "973": "Guyane",
  "974": "La Réunion",
  "976": "Mayotte",
};

export function familyLabel(value: string | null | undefined): string {
  if (!value) return "Avis";
  return FAMILY_LABELS[value.toUpperCase()] ?? value;
}

export function procedureLabel(value: string | null | undefined): string {
  if (!value) return "Procédure non précisée";
  return PROCEDURE_LABELS[value.toUpperCase()] ?? value;
}

export function marketLabel(value: string): string {
  return MARKET_LABELS[value.toUpperCase()] ?? value;
}

export function marketTypes(value: string | null | undefined): string[] {
  if (!value) return [];
  return value
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean)
    .map(marketLabel);
}

export function cpvDivisionLabel(code: string): string {
  return CPV_DIVISIONS[code] ?? `Division CPV ${code}`;
}

export function departmentLabel(code: string): string {
  return DEPARTMENTS[code] ?? `Département ${code}`;
}

export function formatCpvCode(code: string): string {
  if (code.length !== 8) return code;
  return `${code.slice(0, 2)}.${code.slice(2, 4)}.${code.slice(4, 6)}-${code.slice(6)}`;
}

export function amountBucketRange(value: string): {
  min: number;
  max: number | null;
} | null {
  switch (value) {
    case "0-50k":
      return { min: 0, max: 50_000 };
    case "50-100k":
      return { min: 50_001, max: 100_000 };
    case "100-250k":
      return { min: 100_001, max: 250_000 };
    case "250-500k":
      return { min: 250_001, max: 500_000 };
    case "500k-1m":
      return { min: 500_001, max: 1_000_000 };
    case "1m+":
      return { min: 1_000_001, max: null };
    default:
      return null;
  }
}
