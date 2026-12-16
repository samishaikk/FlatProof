from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["move_in", "move_out"]
Condition = Literal["good", "fair", "damaged"]

class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


#  input 
class FlatCreate(InputModel):
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=1, max_length=300)
    city: str = Field(min_length=1, max_length=80)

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


# output 
class FlatOut(OutputModel):
    id: int
    name: str
    address: str
    city: str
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
    share_token: str | None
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