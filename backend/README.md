# Backend FastAPI

Le backend implémente authentification, catalogue, onboarding, recommandations, favoris, profil et administration expérimentale. PostgreSQL 16, migrations Alembic, Python 3.12. Voir [démarrage](../docs/QUICKSTART.md).

API `/api/v1` : auth/csrf, auth/register, auth/login, auth/logout, me, papers, papers/categories, papers/{paper_id}, papers/{paper_id}/rating, favorites, onboarding/sessions, onboarding/sessions/active, onboarding/sessions/{session_id}/next, onboarding/sessions/{session_id}/answers/{question_id}, onboarding/sessions/{session_id}/complete, recommendations, me/profile, me/profile/history, admin/experiments. Le contrat OpenAPI vivant est disponible sur `/docs` et `/openapi.json`. Les dates de publication peuvent être nulles. Les mutations nécessitent le jeton CSRF et une origine autorisée.

## Tests

```powershell
docker compose -f compose.yaml -f compose.test.yaml -f compose.concurrency.yaml up -d --wait postgres-test
docker compose -f compose.yaml -f compose.test.yaml -f compose.concurrency.yaml run --rm --no-deps api sh -c 'uv sync --frozen --group dev --no-install-project && uv run --no-sync pytest tests -q'
docker compose -f compose.yaml -f compose.test.yaml -f compose.concurrency.yaml stop postgres-test
docker compose -f compose.yaml -f compose.test.yaml -f compose.concurrency.yaml rm -f postgres-test
```

47 tests réussis historiquement, dont concurrence sur base dédiée temporaire en mode mock. Ne jamais utiliser la base réelle pour les tests destructifs. Les overlays hybrides chargent les artefacts locaux en lecture seule. Voir [adaptateur](app/ml/README.md). Les avertissements de dépréciation restent à traiter.
