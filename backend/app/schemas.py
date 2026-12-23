from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Kind = Literal["move_in", "move_out"]
Condition = Literal["good", "fair", "damaged"]

class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

class AuthInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


#  auth input 
class SignupIn(AuthInput):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(AuthInput):
    email: EmailStr
    password: str = Field(max_length=128)

class EmailIn(AuthInput):
    email: EmailStr

class TokenIn(AuthInput):
    token: str = Field(min_length=10, max_length=200)


# input 
class FlatCreate(InputModel):
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=1, max_length=300)
    city: str = Field(min_length=1, max_length=80)
    deposit_amount: int | None = Field(default=None, ge=0, le=10_000_000)

class ReportCreate(InputModel):
    kind: Kind

class RoomCreate(InputModel):
    name: str = Field(min_length=1, max_length=60)
    condition: Condition = "good"
    notes: str = Field(default="", max_length=2000)

class RoomUpdate(InputModel):
    condition: Condition | None = None
    notes: str | None = Field(default=None, max_length=2000)

class SignIn(InputModel):
    name: str = Field(min_length=2, max_length=100)

class SubmitIn(SignIn):
    landlord_email: EmailStr

class DeductionCreate(InputModel):
    room_id: int
    photo_id: int
    description: str = Field(min_length=3, max_length=200)
    amount: int = Field(gt=0, le=10_000_000)

class DeductionResponse(InputModel):
    decision: Literal["accepted", "disputed"]
    comment: str = Field(default="", max_length=1000)


#  output 
class UserOut(OutputModel):
    id: int
    email: str
    email_verified_at: datetime | None

class FlatOut(OutputModel):
    id: int
    name: str
    address: str
    city: str
    deposit_amount: int | None
    created_at: datetime

class ReportSummary(OutputModel):
    id: int
    kind: str
    status: str
    created_at: datetime

class FlatDetail(FlatOut):
    reports: list[ReportSummary]

class PhotoOut(OutputModel):
    id: int
    original_name: str
    size_bytes: int
    sha256: str
    uploaded_at: datetime

class RoomOut(OutputModel):
    id: int
    name: str
    position: int
    condition: str
    notes: str
    photos: list[PhotoOut]

class ReportOut(ReportSummary):
    flat_id: int
    flat: FlatOut
    signed_at: datetime | None
    tenant_name: str | None
    tenant_signed_at: datetime | None
    landlord_name: str | None
    landlord_email: str | None
    landlord_link_expires_at: datetime | None
    content_hash: str | None
    rooms: list[RoomOut]

class VerifyOut(BaseModel):
    ok: bool
    report_matches: bool
    stored_hash: str
    current_hash: str
    photos_checked: int
    changed_photo_ids: list[int]

class ComparisonRow(BaseModel):
    name: str
    move_in: RoomOut | None
    move_out: RoomOut | None
    got_worse: bool

class ComparisonOut(BaseModel):
    flat: FlatOut
    move_in: ReportSummary
    move_out: ReportSummary
    rows: list[ComparisonRow]
    rooms_worse: int

class DeductionOut(OutputModel):
    id: int
    room_id: int
    room_name: str
    photo_id: int
    description: str
    amount: int
    status: str
    tenant_comment: str
    created_at: datetime

class SettlementOut(BaseModel):
    flat: FlatOut
    move_out_report_id: int
    deposit_amount: int | None
    deductions: list[DeductionOut]
    worse_rooms: list[RoomOut]
    total_proposed: int
    total_accepted: int
    total_disputed: int
    refund: int | None