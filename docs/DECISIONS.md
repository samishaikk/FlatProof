# Decisions

1. **FastAPI + React (not Django)** — Project 1 already shows Django; this one shows a separate API and a SPA.
2. **Postgres in Docker on port 5434** — 5433 is used by Offer Check, so both can run together.
3. **pydantic-settings for config** — the app refuses to start if DATABASE_URL or SECRET_KEY is missing.
4. **All routes under /api** — the Vite dev proxy forwards /api to FastAPI, so no CORS setup is needed in dev.
5. **/api/health checks the database and returns 503 on failure** — and logs the real error, so a failing check explains itself.
6. **Alembic migrations, not create_all, for real databases** — every schema change is a versioned file; `alembic check` catches models and DB drifting apart. Tests use create_all on a throwaway test database for speed.
7. **Rules live in the database too** (CHECK, UNIQUE, ON DELETE CASCADE) — bad data can't get in through a bug or manual SQL.
8. **Strings + CHECK instead of native Postgres ENUM** — adding a value to a Postgres enum needs special migration handling; a CHECK is a one-line change.
9. **One move-in and one move-out report per flat (MVP)** — enforced by UNIQUE(flat_id, kind). Multiple tenancies on the same flat would need a tenancies table later.
10. **Separate test database; each test rolls back** — tests never touch dev data and always start empty.
11. **"flats", not "properties"** — matches the product, and avoids shadowing Python's built-in `property`.
12. **Status codes: 422 bad input, 404 missing, 409 conflict with current state** — the client can tell "fix your input" from "this clashes with what exists".
13. **Duplicates: catch IntegrityError → 409, instead of check-then-insert** — check-then-insert races under concurrent requests; the UNIQUE constraint is the real guard.
14. **Separate input/output schemas, extra="forbid"** — clients can't set id, status or signed_at; unknown fields are an error, not silently dropped.
15. **Move-out requires a move-in** — a move-out with nothing to compare against is meaningless.
16. **Signed reports are read-only (409)** — base for tamper evidence later.
17. **API tests use the real Postgres test DB via dependency_overrides** — endpoint commits become savepoints that are rolled back after each test.
18. **React Router for real URLs** — each flat and report has its own URL that survives a refresh; needed later for the landlord's share link.
19. **All API calls in one typed `api.ts`** — pages never call fetch directly; FastAPI's 404/409 strings and 422 field lists become one readable message.
20. **Edits save immediately** (condition on change, notes on blur) — no "Save" button to forget.
21. **UI hides actions the backend would reject** (move-out before move-in, editing signed reports) — but the backend still enforces every rule; the UI is a convenience, not the guard.
22. **Photos stored as files on disk, only details in Postgres** — the database stays small; storage.py is the only file that touches the disk, so moving to S3 later is one file.
23. **Check the image with Pillow, not the file name or content type** — both come from the user and can be faked.
24. **Random file names (uuid4)** — no clashes between users, and a name like "../../x" can't escape the folder.
25. **SHA-256 of every photo** — the base for proving later that a photo wasn't swapped after signing.
26. **Known limits for now:** photos keep their EXIF data (which can include GPS); uploads are read fully into memory (fine at 10 MB).