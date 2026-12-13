import hashlib
import io
from datetime import datetime, timezone

import pytest
from PIL import Image

from app.models import Report
from app.routers import photos


def make_image(fmt="PNG", color="red"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(buffer, format=fmt)
    return buffer.getvalue()


def make_room(client):
    flat = client.post(
        "/api/flats", json={"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}
    ).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    room = client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Kitchen"}).json()
    return report, room


def upload(client, room_id, data, name="kitchen.png"):
    return client.post(f"/api/rooms/{room_id}/photos", files={"file": (name, data, "image/png")})


def test_upload_saves_file_and_hash(client, upload_dir):
    report, room = make_room(client)
    data = make_image()

    response = upload(client, room["id"], data)

    assert response.status_code == 201
    photo = response.json()
    assert photo["sha256"] == hashlib.sha256(data).hexdigest()
    assert photo["original_name"] == "kitchen.png"
    assert len(list(upload_dir.iterdir())) == 1

    rooms = client.get(f"/api/reports/{report['id']}").json()["rooms"]
    assert rooms[0]["photos"][0]["id"] == photo["id"]


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_allowed_formats(client, fmt):
    _, room = make_room(client)
    assert upload(client, room["id"], make_image(fmt)).status_code == 201


def test_download_returns_the_same_bytes(client):
    _, room = make_room(client)
    data = make_image()
    photo = upload(client, room["id"], data).json()

    response = client.get(f"/api/photos/{photo['id']}/file")

    assert response.status_code == 200
    assert response.content == data


def test_text_file_renamed_to_jpg_is_rejected(client, upload_dir):
    _, room = make_room(client)
    response = upload(client, room["id"], b"not really an image", name="photo.jpg")
    assert response.status_code == 415
    assert list(upload_dir.iterdir()) == []


def test_gif_is_rejected(client):
    _, room = make_room(client)
    assert upload(client, room["id"], make_image("GIF")).status_code == 415

def test_too_big_photo_is_rejected(client, monkeypatch):
    monkeypatch.setattr(photos, "MAX_PHOTO_BYTES", 10)
    _, room = make_room(client)
    assert upload(client, room["id"], make_image()).status_code == 413

def test_same_photo_twice_in_a_room_is_rejected(client, upload_dir):
    _, room = make_room(client)
    data = make_image()
    upload(client, room["id"], data)
    
    response = upload(client, room["id"], data)
    assert response.status_code == 409
    assert len(list(upload_dir.iterdir())) == 1  

def test_delete_photo_removes_the_file(client, upload_dir):
    _, room = make_room(client)
    photo = upload(client, room["id"], make_image()).json()

    assert client.delete(f"/api/photos/{photo['id']}").status_code == 204
    assert list(upload_dir.iterdir()) == []
    assert client.get(f"/api/photos/{photo['id']}/file").status_code == 404

def test_delete_room_removes_its_photo_files(client, upload_dir):
    _, room = make_room(client)
    upload(client, room["id"], make_image(color="red"))
    upload(client, room["id"], make_image(color="blue"))

    assert client.delete(f"/api/rooms/{room['id']}").status_code == 204
    assert list(upload_dir.iterdir()) == []

def test_photos_are_locked_after_signing(client, db):
    report, room = make_room(client)
    photo = upload(client, room["id"], make_image(color="red")).json()

    saved = db.get(Report, report["id"])
    saved.status = "signed"
    saved.signed_at = datetime.now(timezone.utc)
    db.commit()

    assert upload(client, room["id"], make_image(color="blue")).status_code == 409
    assert client.delete(f"/api/photos/{photo['id']}").status_code == 409

def test_upload_to_missing_room_returns_404(client):
    assert upload(client, 999999, make_image()).status_code == 404