#!/usr/bin/env bash
set -euo pipefail

# Démarre l'environnement de développement complet : base de données,
# migrations Alembic, API FastAPI puis frontend Vite. Ctrl+C arrête l'API et
# le frontend. Postgres reste lancé (les données persistent).
#
# Variables optionnelles :
#   SPR_HOST          adresse du frontend       (défaut 127.0.0.1)
#   SPR_PORT          port du frontend          (défaut 5173)
#   SPR_API_PORT      port de l'API             (défaut 8000)
#   SPR_DB            auto | postgres | sqlite  (défaut auto)
#   SPR_DATABASE_URL  URL SQLAlchemy complète   (prioritaire)
#   SPR_ADMIN_EMAILS  emails administrateurs    (optionnel)

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

HOST="${SPR_HOST:-127.0.0.1}"
PORT="${SPR_PORT:-5173}"
API_PORT="${SPR_API_PORT:-8000}"
DB_MODE="${SPR_DB:-auto}"
API_URL="http://${HOST}:${API_PORT}"

BACKEND_PID=""

fail() {
  printf 'Erreur : %s\n' "$1" >&2
  exit 1
}

cleanup() {
  if [ -n "$BACKEND_PID" ]; then
    kill "$BACKEND_PID" 2>/dev/null || true
    pkill -P "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if ! command -v uv >/dev/null 2>&1; then
  for candidate in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
    if [ -x "$candidate" ]; then
      PATH="$(dirname -- "$candidate"):$PATH"
      export PATH
      break
    fi
  done
fi

command -v node >/dev/null 2>&1 ||
  fail "Node.js est requis. Installez-le depuis https://nodejs.org."
command -v npm >/dev/null 2>&1 ||
  fail "npm est requis. Il est normalement fourni avec Node.js."
command -v uv >/dev/null 2>&1 ||
  fail "uv est requis. Installez-le depuis https://docs.astral.sh/uv/."
command -v curl >/dev/null 2>&1 || fail "curl est requis."
[ -f "$BACKEND_DIR/pyproject.toml" ] ||
  fail "backend/pyproject.toml est introuvable."
[ -f "$FRONTEND_DIR/package.json" ] ||
  fail "frontend/package.json est introuvable."

if [ ! -f "$BACKEND_DIR/.env" ]; then
  printf 'Création de backend/.env depuis .env.example\n'
  cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
fi
if [ -n "${SPR_ADMIN_EMAILS:-}" ]; then
  export ADMIN_EMAILS="$SPR_ADMIN_EMAILS"
fi
export APP_ORIGIN="http://${HOST}:${PORT}"

printf 'Synchronisation du backend (uv)...\n'
(cd "$BACKEND_DIR" && uv sync --locked)

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  printf 'Installation des dépendances frontend...\n'
  (cd "$FRONTEND_DIR" && npm install)
fi

docker_ready() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1
}

need_postgres=0
if [ -n "${SPR_DATABASE_URL:-}" ]; then
  DB_URL="$SPR_DATABASE_URL"
  case "$DB_URL" in
    postgresql*) need_postgres=1 ;;
  esac
elif [ "$DB_MODE" = "postgres" ]; then
  DB_URL="postgresql+psycopg://spr:spr@localhost:5432/spr"
  need_postgres=1
elif [ "$DB_MODE" = "sqlite" ]; then
  DB_URL="sqlite+pysqlite:///$BACKEND_DIR/spr.db"
elif [ "$DB_MODE" = "auto" ]; then
  if docker_ready; then
    DB_URL="postgresql+psycopg://spr:spr@localhost:5432/spr"
    need_postgres=1
  else
    printf 'Docker indisponible : bascule sur SQLite.\n'
    DB_URL="sqlite+pysqlite:///$BACKEND_DIR/spr.db"
  fi
else
  fail "SPR_DB doit valoir auto, postgres ou sqlite."
fi

if [ "$need_postgres" = "1" ]; then
  docker_ready ||
    fail "Docker est requis pour Postgres. Lancez Docker ou utilisez SPR_DB=sqlite."
  printf 'Démarrage de Postgres (Docker)...\n'
  (cd "$BACKEND_DIR" && docker compose up -d --wait db)
fi

export DATABASE_URL="$DB_URL"
printf 'Base de données : %s\n' "$DB_URL"

printf 'Application des migrations...\n'
(cd "$BACKEND_DIR" && uv run --locked alembic upgrade head)

printf 'Démarrage de l’API sur %s\n' "$API_URL"
(cd "$BACKEND_DIR" &&
  uv run --locked uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT" --reload) &
BACKEND_PID=$!

printf 'Attente de l’API'
ready=0
for ((attempt = 0; attempt < 60; attempt++)); do
  if curl -fsS "$API_URL/health/ready" >/dev/null 2>&1; then
    ready=1
    break
  fi
  printf '.'
  sleep 0.5
done
printf '\n'
if [ "$ready" != "1" ]; then
  fail "L’API n’a pas répondu. Consultez les journaux affichés plus haut."
fi

printf '\nFrontend : http://%s:%s\n' "$HOST" "$PORT"
printf 'API      : %s/docs\n' "$API_URL"
printf 'Ctrl+C pour tout arrêter.\n\n'

cd "$FRONTEND_DIR"
SPR_API_URL="$API_URL" npm run dev -- --host "$HOST" --port "$PORT"
