# Sous Windows (PowerShell/cmd), make ne peut pas utiliser bash.
# Les cibles POSIX (install, dev, test, db-local...) doivent tourner dans WSL ;
# seules `db-up` / `db-down` (Docker Desktop) sont utilisables directement.
ifneq ($(OS),Windows_NT)
SHELL := /bin/bash
endif
.DEFAULT_GOAL := help

UV := $(shell command -v uv 2>/dev/null || echo $(HOME)/.local/bin/uv)
NPM := $(shell command -v npm 2>/dev/null || ls -d $(HOME)/.nvm/versions/node/*/bin/npm 2>/dev/null | tail -1)
NODE_BIN := $(dir $(NPM))

.PHONY: help install dev web test test-all lint format typecheck check db-up db-down db-local db-local-stop migrate revision ingest backfill eval

help:
	@echo "install      Installer les dépendances Python (uv sync)"
	@echo "dev          Lancer FastAPI en reload (http://localhost:8000)"
	@echo "web          Lancer Next.js (http://localhost:3000)"
	@echo "test         Tests unitaires (sans base)"
	@echo "test-all     Tous les tests (base requise)"
	@echo "lint         ruff check"
	@echo "format       ruff format"
	@echo "typecheck    mypy"
	@echo "check        lint + typecheck + test"
	@echo "db-up        Postgres+pgvector via Docker (port 5433)"
	@echo "db-local     Postgres local sans Docker (micromamba)"
	@echo "migrate      alembic upgrade head"
	@echo "revision     alembic revision --autogenerate -m \"...\""

install:
	$(UV) sync --all-groups --extra ml

dev:
	$(UV) run uvicorn app.api.main:app --reload --port 8000

web:
	cd web && PATH="$(NODE_BIN):$$PATH" $(NPM) run dev

test:
	$(UV) run pytest -m "not integration"

test-all:
	$(UV) run pytest

lint:
	$(UV) run ruff check app tests

format:
	$(UV) run ruff format app tests

typecheck:
	$(UV) run mypy app

check: lint typecheck test

db-up:
	docker compose up -d db

db-down:
	docker compose down

ifeq ($(OS),Windows_NT)
$(warning Ce Makefile cible WSL/Linux. Lancez `make` depuis WSL, ou utilisez `docker compose up -d db` dans PowerShell.)

db-local:
	@echo "db-local : lancer depuis WSL (wsl), ou utiliser 'docker compose up -d db'."
	@exit /b 1

db-local-stop:
	@echo "db-local-stop : lancer depuis WSL (wsl)."
	@exit /b 1
else
db-local:
	./scripts/dev_db.sh start

db-local-stop:
	./scripts/dev_db.sh stop
endif

migrate:
	$(UV) run alembic upgrade head

revision:
	$(UV) run alembic revision --autogenerate -m "$(m)"

ingest:
	$(UV) run python -m app.ingestion.pipeline

backfill:
	$(UV) run python -m app.ingestion.pipeline --days $(or $(DAYS),90)

eval:
	$(UV) run python -m app.eval.run_experiment
