import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db import engine

logger = logging.getLogger(__name__)

app = FastAPI(title="FlatProof API", version="0.1.0")


@app.get("/api/health")
def health() -> JSONResponse:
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