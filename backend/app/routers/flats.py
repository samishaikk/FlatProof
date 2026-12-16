from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Flat, Report, Room
from app.schemas import FlatCreate, FlatDetail, FlatOut, ReportCreate, ReportOut

router = APIRouter(prefix="/api/flats", tags=["flats"])

def get_flat_or_404(db: Session, flat_id: int) -> Flat:
    flat = db.get(Flat, flat_id)
    if flat is None:
        raise HTTPException(status_code=404, detail="Flat not found")
    return flat


@router.post("", response_model=FlatOut, status_code=201)
def create_flat(payload: FlatCreate, db: Session = Depends(get_db)):
    flat = Flat(**payload.model_dump())
    db.add(flat)
    db.commit()
    db.refresh(flat)
    return flat


@router.get("", response_model=list[FlatOut])
def list_flats(db: Session = Depends(get_db)):
    return db.scalars(select(Flat).order_by(Flat.id.desc())).all()


@router.get("/{flat_id}", response_model=FlatDetail)
def get_flat(flat_id: int, db: Session = Depends(get_db)):
    return get_flat_or_404(db, flat_id)


@router.post("/{flat_id}/reports", response_model=ReportOut, status_code=201)
def create_report(flat_id: int, payload: ReportCreate, db: Session = Depends(get_db)):
    get_flat_or_404(db, flat_id)
    report = Report(flat_id=flat_id, kind=payload.kind)

    if payload.kind == "move_out":
        move_in = db.scalar(select(Report).where(Report.flat_id == flat_id, Report.kind == "move_in"))
        if move_in is None or move_in.status != "signed":
            raise HTTPException(status_code=409, detail="The move-in report must be signed before starting move-out")
        report.rooms = [Room(name=room.name, position=room.position) for room in move_in.rooms]

    db.add(report)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"This flat already has a {payload.kind} report")
    db.refresh(report)
    return report