# Veille Marchés

Veille des appels d'offres publics français (BOAMP) avec **filtres hybrides** : critères prédéfinis compilés en SQL + requête en langage naturel traduite en `QuerySpec`, recherche sémantique et qualification LLM.

> **Statut : développement local (Jour 7).** Pas encore de démo en ligne.
> La mémoire technique complète du projet est dans [`AGENT.md`](./AGENT.md).

## Stack

- **Backend** : Python 3.12, FastAPI, SQLAlchemy 2, Alembic
- **Données** : Postgres 16 + pgvector
- **Ingestion** : client BOAMP (httpx), pagination par jour, stockage brut idempotent
- **Normalisation** : 2 adaptateurs (eForms / legacy), CPV, montant, NUTS, lots, défense
- **Matching** : `QuerySpec` compilé en SQL déterministe (CPV, régions, montants, acheteurs, échéances), presets métier
- **Agents** : Pydantic AI (raisonnement structuré) + LangChain (retrieval/embeddings) + LangGraph (orchestration)
- **Observabilité / éval** : LangSmith
- **Front** : Next.js (App Router), TypeScript, Tailwind
- **LLM** : OpenRouter (modèle économique par défaut, escalade ciblée)

## Démarrage local

> Prérequis installés sans `sudo` sur cette machine : `uv` (`~/.local/bin`), Node 22 via `nvm`,
> GNU Make via micromamba (`.tools/bin`). Les ajouter au `PATH` avant `make` :
> `export PATH="$PWD/.tools/bin:$HOME/.local/bin:$HOME/.nvm/versions/node/v22.23.5/bin:$PATH"`.

> **Windows / PowerShell** : tout le backend (venv Linux, `uv`, Node, Postgres) vit dans **WSL**.
> Ne pas lancer `make` avec le make Windows : `db-local`, `dev`, `web`, `test` échoueront.
> Depuis PowerShell, soit ouvrir WSL, soit préfixer :
> ```powershell
> wsl --cd /mnt/c/Users/Arthur/Desktop/appel-offre -e bash -lc 'export PATH="$PWD/.tools/bin:$HOME/.local/bin:$HOME/.nvm/versions/node/v22.23.5/bin:$PATH" && make db-local'
> ```
> Alternative sans WSL : `docker compose up -d db` (Docker Desktop) puis lancer l'API dans WSL.

```bash
make install          # uv sync, extra ml inclus (repli embeddings locaux)
cp .env.example .env  # puis renseigner OPENROUTER_API_KEY / LANGSMITH_API_KEY
make db-up            # Postgres + pgvector sur le port 5433
make migrate
make dev              # API sur http://localhost:8000
make ingest           # 2 derniers jours d'avis BOAMP
make backfill DAYS=90 # rattrapage sur 90 jours
python -m app.ingestion.pipeline --renormalize  # recalculer CPV/montant/lots/défense
python -m app.ingestion.validation --days 90   # valider 90 j sans écrire en base
cd web && cp .env.example .env.local && npm install && npm run dev
                      # front sur http://localhost:3000
```

L'interface est disponible sur `http://localhost:3000/avis` : filtres sectoriels, région,
montant, procédure, échéance, facettes et fiche détaillée des avis.

Sans Docker : `make db-local` (Postgres via micromamba, même port).

## API locale

- `GET /api/v1/notices` — liste paginée : `preset`, `q`, `regions`, `departments`,
  `cpv_codes`, `cpv_divisions`, `min_amount`, `max_amount`, `procedure_types`,
  `market_types`, `buyer_types`, `families`, `deadline_after`, `deadline_before`,
  `published_after`, `exclude_defense`, `open_only`, `page`, `page_size`, `sort`.
- `GET /api/v1/notices/{uuid|source_id}` — fiche complète, lots inclus.
- `GET /api/v1/filters` — presets, régions et tris disponibles.
- `GET /api/v1/meta`, `GET /health`, `GET /health/ready` — méta et santé.

Documentation interactive : `http://localhost:8000/docs`.

## Structure

```
app/        backend FastAPI (ingestion, matching, alertes, éval)
web/        front Next.js
tests/      tests unitaires et d'intégration
migrations/ migrations Alembic
scripts/    backfill, seed démo, annotation, DB locale
reports/    rapports de validation et de backfill (couverture, volumes)
.opencode/  skills des agents (dont `impeccable` pour le design front)
AGENT.md    mémoire du projet : décisions, schéma, conventions, roadmap
```

## Licence des données

Avis BOAMP : Licence Ouverte 2.0 (Etalab), source BOAMP/DILA. Attribution affichée dans l'interface.
