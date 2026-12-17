# Frontend : Research Discovery

Interface React du prototype de recommandation d’articles scientifiques
(cold start). L’authentification utilise l’API FastAPI ; les autres domaines
(catalogue, onboarding, recommandations, favoris) restent simulés par `mock-v1`
tant que leurs routes backend ne sont pas disponibles.

## Prérequis

Node.js avec `npm`. Pour l’authentification réelle, Python et `uv` pour le
backend.

## Démarrage

Depuis la racine du dépôt, un seul script démarre Postgres (ou SQLite),
applique les migrations, lance l’API et le frontend :

```bash
./scripts/dev.linux.sh
```

Ouvrir <http://127.0.0.1:5173>. Ctrl+C arrête l’API et le frontend.

Sinon, démarrer le backend depuis `backend/` :

```bash
uv sync --locked
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Puis, depuis la racine du dépôt, Linux / macOS :

```bash
./scripts/run.linux.sh
```

Windows :

```bat
scripts\run.win.bat
```

Le script installe les dépendances au premier lancement, puis démarre Vite sur
<http://127.0.0.1:5173>. `SPR_HOST` change l’adresse, `SPR_PORT` change le port.
Vite proxifie `/api` vers `http://127.0.0.1:8000` ; `SPR_API_URL` change la cible.

Depuis `frontend/` :

```bash
npm install
npm run dev      # serveur de développement Vite
npm run build    # vérification TypeScript + build de production
npm run lint     # ESLint
npm test         # tests Vitest
npm run preview  # prévisualisation du build
```

## Mode API

`VITE_API_MODE` contrôle le client :

- `hybrid` (défaut) : authentification via FastAPI, autres domaines via le mock.
- `mock` : tout via `localStorage`, sans backend. C’est le mode des tests.

Copier `frontend/.env.example` vers `frontend/.env` pour changer le mode ou
l’URL de base.

## Tests

`npm test` lance Vitest avec React Testing Library et jsdom. Les tests couvrent
les écrans, les parcours d’authentification et d’onboarding, le client mock, le
client REST, les gardes de routes et les scripts de lancement. Le mode `mock` est
forcé dans `vitest.config.ts`.

## Comptes

Avec le backend :

- L’inscription crée un compte réel ; le mot de passe doit contenir au moins 12
  caractères.
- Le rôle administrateur est attribué côté serveur via `ADMIN_EMAILS`. Un email
  commençant par `admin@` ne suffit plus.
- La suppression du compte demande le mot de passe.

En mode `mock` :

- N’importe quel email et mot de passe non vides permettent de se connecter.
- Un email commençant par `admin@` reçoit le rôle administrateur pour la démo.
- « Réinitialiser la démo » efface le compte local, les évaluations, les favoris
  et la session d’onboarding, puis déconnecte la session backend.

## Routes

| Route | Écran | Accès |
| --- | --- | --- |
| `/` | Accueil public | Public |
| `/login`, `/register` | Authentification | Public |
| `/onboarding` | Questionnaire adaptatif | Connecté |
| `/app/recommendations` | Sélection personnalisée | Connecté |
| `/app/papers` | Catalogue, recherche, filtres, pagination | Connecté |
| `/app/papers/:id` | Détail d’un article | Connecté |
| `/app/favorites` | Articles sauvegardés | Connecté |
| `/app/profile` | Profil, intérêts, historique, compte | Connecté |
| `/admin/experiments` | Résultats expérimentaux agrégés | Admin |

## Points de conception

- L’authentification réelle utilise un cookie de session `HttpOnly` et un jeton
  CSRF ; aucun token n’est stocké dans `localStorage`.
- Les scores de classement restent étiquetés `mock-v1` : ce ne sont pas des
  probabilités.
- Aucun résultat expérimental n’est inventé ; la page admin reste vide tant que
  le backend n’expose pas de runs réels.
- Les parutions et résumés restent dans leur langue d’origine ; l’interface est
  en français.
- États de chargement, vide et erreur récupérable sur chaque écran asynchrone.
- Actions en cours désactivées, navigation clavier, focus visible et contrastes
  visés WCAG AA.
- Déploiement SPA : configurer un fallback vers `index.html` pour les liens
  profonds (`/app/...`, `/admin/...`).

## Structure

```text
src/
  components/   # UI partagée, layout, cartes et boutons d’article
  features/     # authentification, routes protégées
  hooks/        # useAsync (chargement asynchrone)
  mocks/        # catalogue fictif d’articles
  pages/        # écrans par domaine
  services/api/ # DTO, client REST, contrat d’API et implémentation mock
tests/          # tests Vitest et React Testing Library
```

`src/services/api/index.ts` choisit l’implémentation selon `VITE_API_MODE`. Les
composants visuels ne connaissent ni les URL backend ni le mode actif.
