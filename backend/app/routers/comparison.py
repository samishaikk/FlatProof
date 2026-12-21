from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Room, User
from app.routers.flats import get_flat_or_404
from app.schemas import ComparisonOut, ComparisonRow, FlatOut, ReportSummary, RoomOut

router = APIRouter(prefix="/api", tags=["comparison"])

# higher number means worse condition
CONDITION_RANK = {"good": 0, "fair": 1, "damaged": 2}

def got_worse(before: Room | None, after: Room | None) -> bool:
    if before is None or after is None:
        return False
    return CONDITION_RANK[after.condition] > CONDITION_RANK[before.condition]

def matching_move_in_room(room: Room) -> Room | None:
    """The room with the same name in the flat's move-in report."""
    move_in = next((r for r in room.report.flat.reports if r.kind == "move_in"), None)
    if move_in is None:
        return None
    return next((r for r in move_in.rooms if r.name == room.name), None)

def make_row(name: str, before: Room | None, after: Room | None) -> ComparisonRow:
    return ComparisonRow(
        name=name,
        move_in=RoomOut.model_validate(before) if before else None,
        move_out=RoomOut.model_validate(after) if after else None,
        got_worse=got_worse(before, after),
    )


@router.get("/flats/{flat_id}/comparison", response_model=ComparisonOut)
def compare_reports(flat_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    flat = get_flat_or_404(db, flat_id, user)
    move_in = next((r for r in flat.reports if r.kind == "move_in"), None)
    move_out = next((r for r in flat.reports if r.kind == "move_out"), None)
    if move_in is None or move_out is None:
        raise HTTPException(status_code=409, detail="Both the move-in and move-out reports are needed to compare")

    move_out_rooms = {room.name: room for room in move_out.rooms}
    rows = []
    for room in move_in.rooms:
        rows.append(make_row(room.name, room, move_out_rooms.pop(room.name, None)))
    for room in move_out_rooms.values():  # rooms that were only added at move-out
        rows.append(make_row(room.name, None, room))

    return ComparisonOut(
        flat=FlatOut.model_validate(flat),
        move_in=ReportSummary.model_validate(move_in),
        move_out=ReportSummary.model_validate(move_out),
        rows=rows,
        rooms_worse=sum(1 for row in rows if row.got_worse),
    )