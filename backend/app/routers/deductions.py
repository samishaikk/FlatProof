from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Deduction, Flat, Report, Room, User
from app.routers.comparison import got_worse, matching_move_in_room
from app.routers.flats import get_flat_or_404
from app.routers.signing import get_report_by_token_or_404
from app.schemas import (
    DeductionCreate,
    DeductionOut,
    DeductionResponse,
    FlatOut,
    RoomOut,
    SettlementOut,
)

router = APIRouter(prefix="/api", tags=["deductions"])

NOT_READY = "Deductions start after both sides sign the move-out report"


def get_signed_move_out(flat: Flat) -> Report:
    move_out = next((r for r in flat.reports if r.kind == "move_out"), None)
    if move_out is None or move_out.status != "signed":
        raise HTTPException(status_code=409, detail=NOT_READY)
    return move_out


def worse_rooms(report: Report) -> list[Room]:
    return [room for room in report.rooms if got_worse(matching_move_in_room(room), room)]


def build_settlement(flat: Flat) -> SettlementOut:
    move_out = get_signed_move_out(flat)

    totals = {"proposed": 0, "accepted": 0, "disputed": 0}
    for deduction in move_out.deductions:
        totals[deduction.status] += deduction.amount

    refund = None
    if flat.deposit_amount is not None:
        refund = max(flat.deposit_amount - totals["accepted"], 0)

    return SettlementOut(
        flat=FlatOut.model_validate(flat),
        move_out_report_id=move_out.id,
        deposit_amount=flat.deposit_amount,
        deductions=[DeductionOut.model_validate(d) for d in move_out.deductions],
        worse_rooms=[RoomOut.model_validate(room) for room in worse_rooms(move_out)],
        total_proposed=totals["proposed"],
        total_accepted=totals["accepted"],
        total_disputed=totals["disputed"],
        refund=refund,
    )


#  tenant (logged in) 
@router.get("/flats/{flat_id}/settlement", response_model=SettlementOut)
def tenant_settlement(flat_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return build_settlement(get_flat_or_404(db, flat_id, user))


@router.post("/deductions/{deduction_id}/respond", response_model=DeductionOut)
def respond_to_deduction(
    deduction_id: int,
    payload: DeductionResponse,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    deduction = db.get(Deduction, deduction_id)
    if deduction is None or deduction.report.flat.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Deduction not found")
    if deduction.status != "proposed":
        raise HTTPException(status_code=409, detail="You already answered this deduction")
    if payload.decision == "disputed" and not payload.comment:
        raise HTTPException(status_code=400, detail="Please say why you dispute this deduction")

    deduction.status = payload.decision
    deduction.tenant_comment = payload.comment
    db.commit()
    db.refresh(deduction)
    return deduction


#  landlord (through the move-out link) 
@router.get("/share/{token}/settlement", response_model=SettlementOut)
def landlord_settlement(token: str, db: Session = Depends(get_db)):
    report = get_report_by_token_or_404(db, token)
    if report.kind != "move_out":
        raise HTTPException(status_code=409, detail="Use the link for the move-out report")
    return build_settlement(report.flat)


@router.post("/share/{token}/deductions", response_model=DeductionOut, status_code=201)
def propose_deduction(token: str, payload: DeductionCreate, db: Session = Depends(get_db)):
    report = get_report_by_token_or_404(db, token)
    if report.kind != "move_out":
        raise HTTPException(status_code=409, detail="Deductions can only be added to the move-out report")
    if report.status != "signed":
        raise HTTPException(status_code=409, detail=NOT_READY)

    room = db.get(Room, payload.room_id)
    if room is None or room.report_id != report.id:
        raise HTTPException(status_code=400, detail="That room isn't in this report")
    if not any(photo.id == payload.photo_id for photo in room.photos):
        raise HTTPException(status_code=400, detail="Pick a photo of that room as evidence")
    if not got_worse(matching_move_in_room(room), room):
        raise HTTPException(
            status_code=409, detail=f"{room.name} isn't in worse condition than at move-in, so it can't be deducted"
        )

    deduction = Deduction(report_id=report.id, **payload.model_dump())
    db.add(deduction)
    db.commit()
    db.refresh(deduction)
    return deduction

@router.delete("/share/{token}/deductions/{deduction_id}", status_code=204)
def withdraw_deduction(token: str, deduction_id: int, db: Session = Depends(get_db)) -> None:
    report = get_report_by_token_or_404(db, token)
    deduction = db.get(Deduction, deduction_id)
    if deduction is None or deduction.report_id != report.id:
        raise HTTPException(status_code=404, detail="Deduction not found")
    if deduction.status != "proposed":
        raise HTTPException(status_code=409, detail="The tenant already answered this deduction")
    db.delete(deduction)
    db.commit()