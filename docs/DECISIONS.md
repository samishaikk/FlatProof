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
27. **Report is locked as soon as the tenant signs** — the landlord must sign exactly what the tenant signed; the tenant can reopen until the landlord signs, which cancels the old link.
28. **One SHA-256 fingerprint for the whole report** — built from rooms, conditions, notes and photo hashes as JSON with sorted keys, so the same data always gives the same hash.
29. **Landlord's signature re-checks the fingerprint** — if anything changed in the database after the tenant signed, signing is refused.
30. **Verify checks two things** — the fingerprint from the database, and every photo file re-hashed from disk.
31. **Share link uses secrets.token_urlsafe(32), not the report id** — ids are guessable (1, 2, 3…); the token is 256 random bits.
32. **Typed name + timestamp, not a legal e-signature** — it records that both sides agreed; it isn't Aadhaar eSign or a notarised document.
33. **Autogenerate missed the CHECK constraint change** — wrote that part of the migration by hand and tested downgrade + upgrade.
34. **Known limits:** the share token is stored as plain text and never expires; someone with full access to both the database and the disk could rewrite everything and recalculate the hash — the fix is for both sides to keep the fingerprint outside the app (PDF/WhatsApp, next steps).
35. **Move-out starts with the move-in's rooms** — same names and order, so every room has something to compare against; the tenant can still add or remove rooms.
36. **Rooms are matched by name** — rooms that exist in only one report are still shown, marked "Not in this report". Names are case-sensitive ("kitchen" ≠ "Kitchen"), a known limit.
37. **"Got worse" uses a rank (good 0, fair 1, damaged 2)** — comparing the words alphabetically would give wrong answers.
38. **Comparison is calculated on each request, not stored** — it's cheap (a few rooms) and always matches the current reports.
39. **No automatic image comparison** — photos taken months apart differ in light and angle, so a pixel diff would flag everything; the app puts the evidence side by side and people decide.
40. **No deduction without evidence** — each one must point to a move-out room that is worse than at move-in, and to a photo of that same room. Checked in the backend; the UI only offers valid choices.
41. **Deductions start only after both sides sign the move-out** — the condition must be agreed before money is discussed.
42. **Deductions are not part of the report fingerprint** — they're a negotiation that happens after signing; the signed evidence they point to stays locked.
43. **Tenant answers each deduction once; a dispute needs a reason** — the landlord can only withdraw deductions that haven't been answered.
44. **Refund = deposit − accepted deductions** — disputed amounts are shown but not taken; the app records the disagreement, it doesn't settle it.
45. **Money as whole rupees (integer), never float** — floats round wrongly; deposits don't use paise.
46. **"Got worse" rule lives in one function** — used by both the comparison page and deductions, so they can never disagree.
47. **Autogenerate again missed a CHECK** — a new CHECK on an existing table (flats.deposit_amount) was added to the migration by hand.
48. **Known limits:** deposit can't be edited after creating a flat; disputes are recorded, not resolved; anyone with the move-out link can propose deductions (no login yet).  
49. Tenants log in with email + password. Passwords are hashed with Argon2.
50. Logins use a cookie session, not JWT. The cookie is HttpOnly, and only a hash of it is saved, so logout really ends the session.
51. Email has to be verified before the first login. The link expires in 24 hours and works once. In development the mail goes to Mailpit.
52. If you open someone else's flat you get 404, not 403, so you can't tell it exists.
53. Landlord pages still use the share link without a login. Their photos load through that link and only for that report.
54. Wiped the dev database for this change, since old flats had no owner and there are no real users yet.
55. Still open: anyone with the link can sign as landlord (fixed next step), no limit on login attempts, signup says if an email is already taken.
56. The landlord's link only goes out by email now. Before, it came back in the tenant's API response, so the tenant could sign as the landlord.
57. Only the SHA-256 of the link token is saved, same as sessions. A leaked database doesn't give working links.
58. Links expire after 14 days. They aren't single-use because the landlord comes back for deductions. Sending a new link kills the old one.
59. The tenant can't enter their own email as the landlord's. I can't prove the email is really the landlord's, but it's saved on the report.