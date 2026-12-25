[![CI](https://github.com/samishaikk/FlatProof/actions/workflows/ci.yml/badge.svg)](https://github.com/samishaikk/FlatProof/actions/workflows/ci.yml)

# FlatProof

A web app for tenants to record the condition of a rented flat at move-in and move-out, with photos, so security deposit deductions need evidence.

## What it does

- Tenant adds rooms with condition, notes and photos (camera on phones)
- Each photo gets a SHA-256 hash, and the signed report gets a fingerprint, so changes can be detected later
- The landlord gets a private signing link by email (stored only as a hash, expires in 14 days)
- At move-out, rooms are compared with move-in. The landlord can only deduct for rooms that got worse, with a photo as evidence
- The tenant accepts or disputes each deduction and sees the refund
- Signed reports download as a PDF

## Tech stack

- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL, Pydantic, Argon2, ReportLab
- **Frontend:** React, TypeScript, Vite
- **Testing:** pytest (with a real Postgres test database)
- **DevOps:** Docker Compose, Caddy, GitHub Actions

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

See `.env.prod.example` for the settings. Caddy serves the React build and forwards `/api` to FastAPI.

---