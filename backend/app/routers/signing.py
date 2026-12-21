import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import storage
from app.auth import get_current_user
from app.db import get_db
from app.hashing import file_sha256, report_hash
from app.models import Report, User
from app.routers.reports import get_report_or_404
from app.schemas import ReportOut, SignIn, VerifyOut

router = APIRouter(prefix="/api", tags=["signing"])

def get_report_by_token_or_404(db: Session, token: str) -> Report:
    report = db.scalar(select(Report).where(Report.share_token == token))
    if report is None:
        raise HTTPException(status_code=404, detail="This link is not valid")
    return report


# tenant (logged in) 
@router.post("/reports/{report_id}/submit", response_model=ReportOut)
def submit_for_signing(
    report_id: int, payload: SignIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    report = get_report_or_404(db, report_id, user)
    if report.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft report can be sent for signing")
    if not report.rooms:
        raise HTTPException(status_code=409, detail="Add at least one room before sending")

    report.status = "awaiting_landlord"
    report.tenant_name = payload.name
    report.tenant_signed_at = datetime.now(timezone.utc)
    report.share_token = secrets.token_urlsafe(32)
    report.content_hash = report_hash(report)
    db.commit()
    db.refresh(report)
    return report


@router.post("/reports/{report_id}/reopen", response_model=ReportOut)
def reopen_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report = get_report_or_404(db, report_id, user)
    if report.status != "awaiting_landlord":
        raise HTTPException(status_code=409, detail="Only a report waiting for the landlord can be reopened")

    report.status = "draft"
    report.tenant_name = None
    report.tenant_signed_at = None
    report.share_token = None  
    report.content_hash = None
    db.commit()
    db.refresh(report)
    return report


@router.get("/reports/{report_id}/verify", response_model=VerifyOut)
def verify_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report = get_report_or_404(db, report_id, user)
    if report.content_hash is None:
        raise HTTPException(status_code=409, detail="This report hasn't been signed yet")

    photos_checked = 0
    changed_photo_ids = []
    for room in report.rooms:
        for photo in room.photos:
            photos_checked += 1
            path = storage.file_path(photo.file_name)
            if not path.exists() or file_sha256(path) != photo.sha256:
                changed_photo_ids.append(photo.id)

    current_hash = report_hash(report)
    report_matches = current_hash == report.content_hash
    return VerifyOut(
        ok=report_matches and not changed_photo_ids,
        report_matches=report_matches,
        stored_hash=report.content_hash,
        current_hash=current_hash,
        photos_checked=photos_checked,
        changed_photo_ids=changed_photo_ids,
    )


# landlord (through the link, no login) 
@router.get("/share/{token}", response_model=ReportOut)
def get_shared_report(token: str, db: Session = Depends(get_db)):
    return get_report_by_token_or_404(db, token)


@router.post("/share/{token}/sign", response_model=ReportOut)
def landlord_sign(token: str, payload: SignIn, db: Session = Depends(get_db)):
    report = get_report_by_token_or_404(db, token)
    if report.status != "awaiting_landlord":
        raise HTTPException(status_code=409, detail="This report is not waiting for a signature")
    if report_hash(report) != report.content_hash:
        raise HTTPException(
            status_code=409, detail="The report changed after the tenant signed it. Ask the tenant for a new link."
        )

    report.status = "signed"
    report.landlord_name = payload.name
    report.signed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(report)
    return report