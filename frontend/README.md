# Frontend — Research Discovery

Interface React du prototype de recommandation d’articles scientifiques
(cold start). L’application fonctionne entièrement avec des données simulées
(`mock-v1`) tant que l’API backend n’est pas branchée.

## Démarrage

```bash
npm install
npm run dev      # serveur de développement Vite
npm run build    # vérification TypeScript + build de production
npm run lint     # ESLint
npm run preview  # prévisualisation du build
```

## Comptes de démonstration

- N’importe quel email/mot de passe non vides permet de se connecter.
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
```

Le client API est isolé dans `src/services/api` : remplacer `mock.ts` par un
client REST sans modifier les composants visuels.
