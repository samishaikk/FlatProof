# Decisions

1. **FastAPI + React (not Django)** — Project 1 already shows Django; this one shows a separate API and a SPA.
2. **Postgres in Docker on port 5434** — 5433 is used by Offer Check, so both can run together.
3. **pydantic-settings for config** — the app refuses to start if DATABASE_URL or SECRET_KEY is missing.
4. **All routes under /api** — the Vite dev proxy forwards /api to FastAPI, so no CORS setup is needed in dev.
5. **/api/health checks the database and returns 503 on failure** — and logs the real error, so a failing check explains itself.