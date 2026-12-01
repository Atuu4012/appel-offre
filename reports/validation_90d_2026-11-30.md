# Validation de normalisation — 90 jours

- **Fenêtre** : 2026-09-02 → 2026-12-01 (90 jours)
- **Avis analysés** : 29 717
- **Erreurs de normalisation** : 0
- **Jours en échec** : 0
- **Commande** : `python -m app.ingestion.validation --days 90 --json-out reports/validation_90d_2026-11-30.json`

| Famille | Avis | CPV | Montant | Lots | NUTS | Défense |
|---|---:|---:|---:|---:|---:|---:|
| JOUE | 17 487 | 100,0 % | 64,6 % | 100,0 % | 79,7 % | 35 |
| FNS | 10 206 | 95,0 % | 25,2 % | 27,5 % | 0,0 % | 0 |
| MAPA | 1 900 | 6,3 % | 8,6 % | 18,2 % | 0,0 % | 0 |
| DSP | 87 | 100,0 % | 43,7 % | 78,2 % | 87,4 % | 0 |
| DIVERS | 37 | 91,9 % | 8,1 % | 10,8 % | 0,0 % | 0 |

- Lots sans numéro : 8 072 (majoritairement des avis mono-lot `LOT-0000` ou des lots legacy sans intitulé numéroté).
- Numéros de lot dupliqués : 0.

## Limites de la source

- **MAPA legacy** : CPV, montant et lots rarement exposés dans `donnees`.
- **FNS legacy** : pas de NUTS ; le filtrage géographique doit passer par `code_departement`.
- **Lots legacy** : `numLot` souvent absent ; le numéro est dérivé de l'intitulé quand il existe.
- **eForms mono-lot** : `LOT-0000` est un placeholder, volontairement sans numéro.
