# Frontend Research Discovery

React, TypeScript, Vite. Interface française : inscription, connexion, onboarding, découverte, détail, favoris et profil. Le mode hybride utilise l’API réelle ; le mode mock reste disponible pour les tests. Voir [démarrage](../docs/QUICKSTART.md).

```powershell
npm ci
npm run dev -- --force
npm run lint
npm run build
npm run test
```

Sous Windows, utiliser le chemin physique plutôt qu’un lecteur SUBST si React signale Invalid hook call. Les tests de scripts Linux doivent être vérifiés sous Linux. Les dates nulles ou invalides affichent « Date non disponible ». Ne pas remplacer les dates manquantes par des dates inventées. Vérifier la version réelle du modèle dans les réponses API et dans l’interface avant une démonstration. Le mode mock ne constitue pas une validation du moteur réel.
