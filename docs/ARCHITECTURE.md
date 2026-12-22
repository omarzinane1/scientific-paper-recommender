# Architecture

```mermaid
flowchart LR
  U[Utilisateur] --> F[React / Vite]
  F -->|REST /api/v1| B[FastAPI]
  B --> P[(PostgreSQL)]
  B --> M[Moteur hybride Python]
  M --> A[Artefacts locaux vérifiés]
  K[Kaggle / notebooks hors ligne] --> A
```

Le backend gère les comptes, sessions, questions, réponses, favoris et recommandations. Le moteur indépendant calcule le prior global, la personnalisation logistique et la sélection active. Les embeddings sont calculés hors ligne ; aucune inférence Transformer n’est nécessaire à chaque requête. Les artefacts sont montés en lecture seule. MiniLM utilise une matrice dense mmap ; TF-IDF une matrice CSR.

La sélection combine entropie prédictive normalisée I, diversité D et popularité A. A est un proxy, pas une probabilité d’obtention d’une réponse. Les skips consomment le budget sans devenir des dislikes. Les articles déjà interrogés ou évalués sont exclus des recommandations. Les sessions conservent leur version de modèle.

Sécurité locale : sessions par cookie, CSRF, contrôle d’origine et rôles. Les paramètres de développement ne constituent pas une configuration de déploiement public. Les ports Compose sont exposés sur l’hôte ; restreindre leur accès avant tout déploiement. Ne pas publier de secrets ni de données utilisateur.
