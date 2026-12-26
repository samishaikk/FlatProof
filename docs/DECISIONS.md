# Decisions

1. FastAPI + React instead of Django, because my first project already uses Django and I wanted to build a separate API and frontend.
2. Rules are also in the database (CHECK, UNIQUE, CASCADE), so bad data can't get in even if the code has a bug.
3. Every schema change is an Alembic migration. CI runs `alembic check`, because once I forgot a migration and the app crashed while the tests still passed.
4. 422 for bad input, 404 for missing, 409 when something clashes, like editing a signed report. Other users' flats give 404, so you can't tell they exist.
5. Photos are checked with Pillow, saved with random names and get a SHA-256 hash. Only storage.py touches the disk.
6. When the tenant signs, the report locks and gets one fingerprint (SHA-256 of rooms, notes and photo hashes). The landlord can only sign if it still matches.
7. The landlord's link only goes out by email, only its hash is saved, and it expires in 14 days. At first the tenant could see the link and sign as the landlord.
8. Logins use Argon2 passwords and an HttpOnly cookie session, and the email must be verified first. Mailpit locally, Gmail in production.
9. A deduction needs a room that got worse and a photo of it. Refund = deposit minus accepted deductions. Disputes are recorded, not decided. Money is whole rupees, never float.
10. The PDF (ReportLab) is only for signed reports, and user text is escaped before it goes in.
11. Production is 3 containers: Postgres, FastAPI, and Caddy for HTTPS and the React files. Only Caddy is public. The prod compose file has its own name, after it once took over my dev database.
12. It runs on a free Oracle VM. On every push, CI runs the tests, lint, the build and a smoke test of the real containers.

## Known limits

- Typed name + timestamp records that both agreed. It isn't a legal e-signature.
- Rooms are matched by name, and photos keep their EXIF data (which can include location).
- No limit on login attempts yet, and the PDF font only covers English.