#!/usr/bin/env bash
# Postgres 16 + pgvector local, sans Docker ni root, via micromamba.
# Usage : ./scripts/dev_db.sh start|stop|status|psql
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAMBA="$ROOT/.tools/bin/micromamba"
ENV_PREFIX="$ROOT/.pg"
# Les données doivent vivre sur un FS Linux : /mnt/c ne respecte pas chmod 0700.
DATA_DIR="${PGDATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/veillemarches/pgdata}"
PORT="${PGPORT:-5433}"
DB_NAME="${PGDATABASE:-veillemarches}"
DB_USER="${PGUSER:-postgres}"

export LD_LIBRARY_PATH="$ENV_PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

ensure_micromamba() {
  if [[ -x "$MAMBA" ]]; then return; fi
  echo "Installation de micromamba dans .tools/ ..."
  mkdir -p "$ROOT/.tools"
  local archive="$ROOT/.tools/micromamba.tar.bz2"
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest -o "$archive"
  python3 - "$archive" "$ROOT/.tools" <<'PY'
import sys, tarfile
archive, dest = sys.argv[1], sys.argv[2]
with tarfile.open(archive, "r:bz2") as tar:
    tar.extract("bin/micromamba", path=dest, filter="data")
PY
  rm -f "$archive"
  chmod +x "$MAMBA"
}

ensure_env() {
  if [[ -x "$ENV_PREFIX/bin/postgres" ]]; then return; fi
  ensure_micromamba
  echo "Création de l'environnement Postgres 16 + pgvector ..."
  "$MAMBA" create -y -p "$ENV_PREFIX" -c conda-forge postgresql=16 pgvector
}

is_running() {
  "$ENV_PREFIX/bin/pg_isready" -h localhost -p "$PORT" -U "$DB_USER" >/dev/null 2>&1
}

start() {
  ensure_env
  if [[ ! -d "$DATA_DIR" ]]; then
    echo "Initialisation du cluster dans $DATA_DIR ..."
    "$ENV_PREFIX/bin/initdb" -D "$DATA_DIR" -U "$DB_USER" --auth=trust --encoding=UTF8 >/dev/null
  fi
  if is_running; then
    echo "Postgres tourne déjà sur le port $PORT."
  else
    "$ENV_PREFIX/bin/pg_ctl" -D "$DATA_DIR" -l "$DATA_DIR/postgres.log" \
      -o "-p $PORT -k $DATA_DIR" start >/dev/null
    for _ in $(seq 1 30); do
      is_running && break
      sleep 0.5
    done
  fi
  if ! "$ENV_PREFIX/bin/psql" -h localhost -p "$PORT" -U "$DB_USER" -lqt \
      | cut -d '|' -f 1 | grep -qw "$DB_NAME"; then
    "$ENV_PREFIX/bin/createdb" -h localhost -p "$PORT" -U "$DB_USER" "$DB_NAME"
  fi
  "$ENV_PREFIX/bin/psql" -h localhost -p "$PORT" -U "$DB_USER" -d "$DB_NAME" \
    -c "CREATE EXTENSION IF NOT EXISTS vector;" >/dev/null
  echo "Postgres prêt : postgresql://$DB_USER@localhost:$PORT/$DB_NAME"
}

stop() {
  if [[ -x "$ENV_PREFIX/bin/pg_ctl" && -d "$DATA_DIR" ]]; then
    "$ENV_PREFIX/bin/pg_ctl" -D "$DATA_DIR" stop -m fast >/dev/null || true
    echo "Postgres arrêté."
  else
    echo "Aucun cluster local trouvé."
  fi
}

status() {
  if is_running; then
    echo "Postgres actif sur le port $PORT."
  else
    echo "Postgres inactif."
  fi
}

psql_cmd() {
  "$ENV_PREFIX/bin/psql" -h localhost -p "$PORT" -U "$DB_USER" -d "$DB_NAME"
}

case "${1:-start}" in
  start) start ;;
  stop) stop ;;
  status) status ;;
  psql) psql_cmd ;;
  *) echo "Usage: $0 start|stop|status|psql" >&2; exit 1 ;;
esac
