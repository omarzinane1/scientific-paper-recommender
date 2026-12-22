# Démarrage local

Prérequis : Docker Compose V2, Node.js compatible avec Vite 8, npm, Python 3.11 et uv pour les expériences. Exécuter depuis la racine du dépôt (R: dans notre environnement Windows).

## Backend MiniLM

```powershell
Set-Location R:\backend
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Configurer APP_ORIGIN=http://localhost:5173 dans `.env` si le navigateur utilise localhost. Vérifier la présence du bundle MiniLM décrit dans REPRODUCIBILITY.md.

```powershell
docker compose -f compose.yaml -f compose.hybrid.minilm.yaml up -d --build
docker compose -f compose.yaml -f compose.hybrid.minilm.yaml logs --tail=50 api
```

Une base neuve nécessite l’import du catalogue avant le démarrage hybride. Démarrer d’abord le backend standard, consulter `python scripts/import_catalog.py --help` dans le conteneur et importer le catalogue selon les arguments du script. Redémarrer ensuite en mode hybride. Ne pas supprimer les volumes existants.

API : http://localhost:8000/docs. Attendre la fin du chargement du modèle.

## Frontend

```powershell
Set-Location R:\frontend
$realPath = node -p "require('fs').realpathSync.native(process.cwd())"
Set-Location -LiteralPath $realPath
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev -- --force
```

VITE_API_MODE=hybrid, VITE_API_BASE_URL=/api/v1, SPR_API_URL=http://127.0.0.1:8000. Ouvrir http://localhost:5173. Utiliser exactement l’origine autorisée par le backend. Créer un compte de test, répondre aux questions et vérifier les recommandations et la version du modèle. Les dates absentes sont affichées comme indisponibles.

Le mode mock reste destiné aux tests et démonstrations sans artefacts. Pour TF-IDF, remplacer l’overlay MiniLM par compose.hybrid.tfidf.yaml. Ne pas mélanger les deux overlays. Une session active peut être liée à une ancienne version du modèle.
