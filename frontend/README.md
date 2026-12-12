# Frontend : Research Discovery

Interface React du prototype de recommandation d’articles scientifiques
(cold start). L’application utilise des données simulées (`mock-v1`) tant que
l’API backend n’est pas branchée.

## Prérequis

Node.js avec `npm`.

## Démarrage

Depuis la racine du dépôt, Linux / macOS :

```bash
./scripts/run.linux.sh
```

Windows :

```bat
scripts\run.win.bat
```

Le script installe les dépendances au premier lancement, puis démarre Vite sur
<http://127.0.0.1:5173>. `SPR_HOST` change l’adresse, `SPR_PORT` change le port.

Depuis `frontend/` :

```bash
npm install
npm run dev      # serveur de développement Vite
npm run build    # vérification TypeScript + build de production
npm run lint     # ESLint
npm test         # tests Vitest
npm run preview  # prévisualisation du build
```

## Tests

`npm test` lance Vitest avec React Testing Library et jsdom. Les tests couvrent
les écrans, les parcours d’authentification et d’onboarding, le client mock, les
gardes de routes et les scripts de lancement. Le stockage reste dans
`localStorage` et aucune requête réseau n’est émise.

Les fichiers se trouvent dans `tests/`.

## Comptes de démonstration

- N’importe quel email et mot de passe non vides permettent de se connecter.
- L’inscription crée un compte local dans `localStorage`.
- Un email commençant par `admin@` reçoit le rôle administrateur pour la démo.
  En production, le rôle est attribué uniquement côté serveur.
- « Réinitialiser la démo » dans la barre latérale efface le compte local, les
  évaluations, les favoris et la session d’onboarding.

Toutes les données restent dans le navigateur : aucune requête réseau, aucun
compte réel, aucun mot de passe stocké.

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

- Scores de classement étiquetés `mock-v1` : ce ne sont pas des probabilités.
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
  services/api/ # DTO, contrat d’API et implémentation mock
tests/          # tests Vitest et React Testing Library
```

Le client API est isolé dans `src/services/api` : remplacer `mock.ts` par un
client REST sans modifier les composants visuels.
