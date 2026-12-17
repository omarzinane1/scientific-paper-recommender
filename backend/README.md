# Backend

FastAPI service for the scientific paper recommender. The current slice
implements account registration, login, session handling, logout, and account
read/update/delete. Paper, onboarding, recommendation, and admin routes remain
empty placeholders.

## Layout

```text
backend/
  app/
    api/v1/endpoints/   # auth and me routes
    core/               # settings, security, error contract
    db/                 # engine and SQLAlchemy Base
    middleware/         # request id
    models/             # users, auth_sessions
    repositories/       # SQLAlchemy queries
    schemas/            # request and response DTOs
    services/           # AuthService
  migrations/           # Alembic
  tests/                # unit, integration, contract
  compose.yaml          # Postgres + API for local development
```

Transport, business logic, persistence, and security stay in separate modules.
The recommender engine is not part of this slice.

## Run with Docker Compose

```bash
cd backend
cp .env.example .env
docker compose up --build
```

The API listens on <http://127.0.0.1:8000>, Swagger on `/docs`, and readiness on
`/health/ready`. The API container runs `alembic upgrade head` before starting
Uvicorn.

## Run locally

Install uv, then synchronize the locked environment:

```bash
cd backend
uv sync --locked
cp .env.example .env
```

Start Postgres separately or use `docker compose up -d db`, then:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

If Postgres is unavailable, a file SQLite database works for local checks:

```bash
DATABASE_URL=sqlite+pysqlite:///./spr.db uv run alembic upgrade head
DATABASE_URL=sqlite+pysqlite:///./spr.db uv run uvicorn app.main:app --reload
```

SQLite is a development fallback. The target database is Postgres.

## Authentication contract

Base path: `/api/v1`. JSON uses UTF-8; timestamps are ISO 8601 UTC.

| Method | Route | Success |
| --- | --- | --- |
| `GET` | `/auth/csrf` | `200 {csrf_token}` |
| `POST` | `/auth/register` | `201 {user, csrf_token}` + session cookie |
| `POST` | `/auth/login` | `200 {user, csrf_token}` + session cookie |
| `POST` | `/auth/logout` | `204` |
| `GET` | `/me` | `200 User` |
| `PATCH` | `/me` | `200 User` |
| `DELETE` | `/me` | `204` |

`POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `PATCH /me`, and
`DELETE /me` require `X-CSRF-Token`. Login and registration use the pre-auth token
from `GET /auth/csrf`; authenticated mutations use the token returned by login,
registration, or a later `GET /auth/csrf`.

Errors use one envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Vérifiez les champs du formulaire.",
    "fields": {"email": "Format d’email invalide."},
    "request_id": "req-..."
  }
}
```

Status codes: `401` missing or expired session, `403` CSRF or password
confirmation failure, `404` unknown resource, `409` duplicate email, `422`
validation, `500` generic internal error.

## Session and security rules

- Argon2id password hashing; passwords are never returned.
- Opaque 256-bit session token, stored as a SHA-256 hash.
- Session cookie: `HttpOnly`, `SameSite=Lax`, `Path=/`; `Secure` and the
  `__Host-session` name in production. Development uses `spr_session` because
  `__Host-` requires HTTPS.
- CSRF token hashed with the session; constant-time comparison.
- Origin check on mutations when the `Origin` header is present.
- Absolute session lifetime 24 hours; idle timeout 30 minutes.
- Login and registration rotate the session; logout and account deletion revoke
  it.
- Account deletion removes sessions and the user row.
- Admin role is assigned server-side from `ADMIN_EMAILS`; the client cannot
  choose a role.
- Generic login failure message; no account enumeration.
- No secrets in response bodies or logs.

## Configuration

See `.env.example`. Main variables:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy URL, Postgres by default |
| `APP_ORIGIN` | Allowed browser origin |
| `SESSION_COOKIE_SECURE` | Force or disable the `Secure` flag |
| `SESSION_IDLE_MINUTES` | Inactivity timeout |
| `SESSION_ABSOLUTE_HOURS` | Absolute session lifetime |
| `ADMIN_EMAILS` | Comma-separated accounts promoted to admin |

## Tests and quality

```bash
cd backend
uv run pytest
uv run ruff check app migrations tests
uv run ruff format --check app migrations tests
```

The suite covers the full auth flow, CSRF rejection, session rotation, expiry,
idle timeout, duplicate email, validation fields, account deletion, admin role
assignment, cookie flags, the error envelope, and the OpenAPI surface. Tests use
an in-memory SQLite database so they run without Postgres.

Docker Compose and Postgres were not executed in the development environment
because the Docker daemon was unavailable; the Alembic migration was validated
against SQLite.

## Next slice

1. Connect the frontend auth client to these routes.
2. Add login rate limiting.
3. Add `papers` and `paper_embeddings` tables and the catalogue routes.
4. Add the onboarding session tables and state machine.
5. Add the `RecommenderEngine` interface and a mock adapter.
