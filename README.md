[![CI](https://github.com/samishaikk/FlatProof/actions/workflows/ci.yml/badge.svg)](https://github.com/samishaikk/FlatProof/actions/workflows/ci.yml)

# FlatProof

**Live:** https://flatproof.duckdns.org

When tenants move out, landlords often keep part of the security deposit for "damage", and the tenant has no proof of how the flat looked on day one. FlatProof lets the tenant record every room with photos at move-in, get the landlord to sign it, and do the same at move-out. Every deduction then has to point to a room that got worse, with a photo.

## How it works

1. The tenant adds a flat and records each room: condition, notes and photos (straight from the phone camera).
2. The tenant signs, and the landlord gets a private link by email to check and sign. After that, the report is locked with a SHA-256 fingerprint.
3. At move-out, the app compares both reports. The landlord can only add deductions for rooms that got worse, with a photo as evidence. The tenant accepts or disputes each one and sees the refund.
4. Both sides can download the signed report as a PDF.

## Tech stack

- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL, Pydantic, Argon2, ReportLab
- **Frontend:** React, TypeScript, Vite
- **Testing:** pytest with a real Postgres test database (94 tests)
- **DevOps:** Docker Compose, Caddy (HTTPS), GitHub Actions, Oracle Cloud VM

## Problems I hit

- **Tests passed, but the app crashed** with "column does not exist". I had forgotten to generate a migration, and the tests build tables straight from the models, so they never noticed. CI now runs `alembic check`.
- **The tenant could sign as the landlord.** The landlord's link came back in the tenant's API response. Now it only goes out by email, and only its hash is stored.
- **My first production build failed with "password authentication failed".** The prod compose file shared the folder's project name with my dev one, so it reused my dev database volume, and Postgres keeps the password from when the volume was first created. I gave the prod stack its own name.

## Run it locally

You need Python 3.12, Node 22 and Docker Desktop.

```bash
# database + Mailpit (fake inbox at http://localhost:8025)
docker compose up -d

# backend
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The backend needs a `backend/.env` with `DATABASE_URL`, `TEST_DATABASE_URL` and `SECRET_KEY`.

## Tests

```bash
cd backend
pytest
```

## Production

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

See `.env.prod.example` for the settings.

---