from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Report, User
from app.pdf import build_report_pdf
from app.routers.reports import get_report_or_404
from app.routers.signing import get_report_by_token_or_404

router = APIRouter(prefix="/api", tags=["pdf"])


def pdf_response(report: Report) -> Response:
    if report.status != "signed":
        raise HTTPException(status_code=409, detail="The PDF is ready once both sides have signed")

    filename = f"flatproof-{report.kind.replace('_', '-')}-{report.id}.pdf"
    return Response(
        build_report_pdf(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/reports/{report_id}/pdf")
def tenant_pdf(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return pdf_response(get_report_or_404(db, report_id, user))


@router.get("/share/{token}/pdf")
def landlord_pdf(token: str, db: Session = Depends(get_db)):
    return pdf_response(get_report_by_token_or_404(db, token))