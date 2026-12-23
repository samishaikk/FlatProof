import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db import engine
from app.routers import accounts, comparison, deductions, flats, pdf, photos, reports, signing

logger = logging.getLogger(__name__)

app = FastAPI(title="FlatProof API", version="0.1.0")

app.include_router(accounts.router)
app.include_router(flats.router)
app.include_router(reports.router)
app.include_router(photos.router)
app.include_router(signing.router)
app.include_router(comparison.router)
app.include_router(deductions.router)
app.include_router(pdf.router)

@app.get("/api/health")
def health() -> JSONResponse:
    """Can the API serve requests? Checks the database. Used by the frontend, Docker and monitoring."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        logger.exception("health check: database failed")
        database = "error"

    healthy = database == "ok"
    return JSONResponse(
        {"status": "ok" if healthy else "error", "database": database},
        status_code=200 if healthy else 503,
    )