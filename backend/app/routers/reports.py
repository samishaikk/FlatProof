from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import storage
from app.auth import get_current_user
from app.db import get_db
from app.models import Report, Room, User
from app.schemas import ReportOut, RoomCreate, RoomOut, RoomUpdate

router = APIRouter(prefix="/api", tags=["reports"])

def get_report_or_404(db: Session, report_id: int, user: User) -> Report:
    report = db.get(Report, report_id)
    if report is None or report.flat.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


def get_room_or_404(db: Session, room_id: int, user: User) -> Room:
    room = db.get(Room, room_id)
    if room is None or room.report.flat.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


def ensure_editable(report: Report) -> None:
    if report.status != "draft":
        raise HTTPException(status_code=409, detail="This report is locked for signing and can't be changed")


@router.get("/reports/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return get_report_or_404(db, report_id, user)


@router.post("/reports/{report_id}/rooms", response_model=RoomOut, status_code=201)
def add_room(
    report_id: int, payload: RoomCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    report = get_report_or_404(db, report_id, user)
    ensure_editable(report)

    last_position = db.scalar(select(func.max(Room.position)).where(Room.report_id == report.id))
    room = Room(report_id=report.id, position=(last_position or 0) + 1, **payload.model_dump())
    db.add(room)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Room '{payload.name}' already exists in this report")
    db.refresh(room)
    return room

@router.patch("/rooms/{room_id}", response_model=RoomOut)
def update_room(
    room_id: int, payload: RoomUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    room = get_room_or_404(db, room_id, user)
    ensure_editable(room.report)

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(room, field, value)
    db.commit()
    db.refresh(room)
    return room

@router.delete("/rooms/{room_id}", status_code=204)
def delete_room(room_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    room = get_room_or_404(db, room_id, user)
    ensure_editable(room.report)
    file_names = [photo.file_name for photo in room.photos]
    db.delete(room)
    db.commit()
    for name in file_names:
        storage.delete_file(name)