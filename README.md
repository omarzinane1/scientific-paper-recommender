# scientific-paper-recommender

Scientific paper recommendation system using Hybrid Active Learning for User Cold Start.

The repository contains a React frontend prototype that uses simulated data
(`mock-v1`) and a FastAPI backend with an authentication slice.

## Quick start

Linux and macOS, from the repository root:

```bash
./scripts/dev.linux.sh
```

The script checks prerequisites, creates `backend/.env` when missing, starts
Postgres through Docker when available (otherwise SQLite), applies migrations,
waits for the API, then runs Vite. Open <http://127.0.0.1:5173> and press
Ctrl+C to stop the API and the frontend. Postgres keeps running.

Optional environment variables: `SPR_DB=postgres|sqlite|auto`,
`SPR_DATABASE_URL`, `SPR_HOST`, `SPR_PORT`, `SPR_API_PORT`, and
`SPR_ADMIN_EMAILS`.

Windows: start the backend manually from `backend/` (see the
[backend README](backend/README.md)) and the frontend with
`scripts\run.win.bat`.

## Documentation

- [Backend](backend/README.md): FastAPI auth contract, session security, Postgres,
  migrations, tests, and next slices.
- [Frontend](frontend/README.md): setup, run scripts, demo accounts, routes,
  tests, design limits, and structure.
- [Scripts](scripts/): platform launchers for the frontend.
