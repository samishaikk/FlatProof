import hashlib
import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import storage
from app.auth import get_current_user
from app.db import get_db
from app.models import Photo, User
from app.routers.reports import ensure_editable, get_room_or_404
from app.routers.signing import get_report_by_token_or_404
from app.schemas import PhotoOut

router = APIRouter(prefix="/api", tags=["photos"])

MAX_PHOTO_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


def get_photo_or_404(db: Session, photo_id: int, user: User) -> Photo:
    photo = db.get(Photo, photo_id)
    if photo is None or photo.room.report.flat.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Photo not found")
    return photo

def file_response(photo: Photo) -> FileResponse:
    path = storage.file_path(photo.file_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Photo file is missing")
    return FileResponse(path)


def check_image(data: bytes) -> str:
    try:
        with Image.open(io.BytesIO(data)) as image:
            image_format = image.format
            image.verify()
    except Exception:
        raise HTTPException(status_code=415, detail="This file is not a valid image")

    if image_format not in ALLOWED_FORMATS:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG and WEBP photos are allowed")
    return ALLOWED_FORMATS[image_format]


@router.post("/rooms/{room_id}/photos", response_model=PhotoOut, status_code=201)
def upload_photo(
    room_id: int, file: UploadFile, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    room = get_room_or_404(db, room_id, user)
    ensure_editable(room.report)

    data = file.file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=413, detail="Photo is too big (max 10 MB)")

    extension = check_image(data)
    file_name = uuid.uuid4().hex + extension
    storage.save_file(file_name, data)

    photo = Photo(
        room_id=room.id,
        file_name=file_name,
        original_name=(file.filename or "photo")[:200],
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )
    db.add(photo)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        storage.delete_file(file_name)  # don't leave the file behind
        raise HTTPException(status_code=409, detail="This photo is already added to this room")
    db.refresh(photo)
    return photo


@router.get("/photos/{photo_id}/file")
def get_photo_file(photo_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return file_response(get_photo_or_404(db, photo_id, user))


@router.get("/share/{token}/photos/{photo_id}/file")
def get_shared_photo_file(token: str, photo_id: int, db: Session = Depends(get_db)):
    
    """For the landlord's page: only photos that belong to the report this link is for."""
    
    report = get_report_by_token_or_404(db, token)
    photo = db.get(Photo, photo_id)
    if photo is None or photo.room.report_id != report.id:
        raise HTTPException(status_code=404, detail="Photo not found")
    return file_response(photo)


@router.delete("/photos/{photo_id}", status_code=204)
def delete_photo(photo_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    photo = get_photo_or_404(db, photo_id, user)
    ensure_editable(photo.room.report)
    file_name = photo.file_name
    db.delete(photo)
    db.commit()
    storage.delete_file(file_name)