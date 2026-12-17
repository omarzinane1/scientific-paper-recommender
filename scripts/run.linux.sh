#!/usr/bin/env bash
set -euo pipefail

# Démarre le frontend du prototype. Le backend FastAPI doit tourner séparément
# pour l'authentification.
# Variables optionnelles : SPR_HOST (défaut 127.0.0.1), SPR_PORT (défaut 5173)
# et SPR_API_URL (défaut http://127.0.0.1:8000).

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
HOST="${SPR_HOST:-127.0.0.1}"
PORT="${SPR_PORT:-5173}"

fail() {
  printf 'Erreur : %s\n' "$1" >&2
  exit 1
}

command -v node >/dev/null 2>&1 ||
  fail "Node.js est requis. Installez-le depuis https://nodejs.org."
command -v npm >/dev/null 2>&1 ||
  fail "npm est requis. Il est normalement fourni avec Node.js."
[ -f "$FRONTEND_DIR/package.json" ] ||
  fail "frontend/package.json est introuvable."

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  printf 'Installation des dépendances frontend...\n'
  (cd "$FRONTEND_DIR" && npm install)
fi

printf 'Démarrage du frontend sur http://%s:%s\n' "$HOST" "$PORT"
printf 'Appuyez sur Ctrl+C pour arrêter.\n'

cd "$FRONTEND_DIR"
exec npm run dev -- --host "$HOST" --port "$PORT"
