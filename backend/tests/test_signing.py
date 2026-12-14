import io

from PIL import Image
from app.models import Room

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def make_image(color="red"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(buffer, format="PNG")
    return buffer.getvalue()


def make_report(client):
    """A move-in report with one room (Kitchen) and one photo."""
    flat = client.post("/api/flats", json=FLAT).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    room = client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Kitchen"}).json()
    client.post(f"/api/rooms/{room['id']}/photos", files={"file": ("k.png", make_image(), "image/png")})
    return flat, report, room


def submit(client, report_id, name="Ravi Kumar"):
    return client.post(f"/api/reports/{report_id}/submit", json={"name": name})


def sign(client, token, name="Suresh Reddy"):
    return client.post(f"/api/share/{token}/sign", json={"name": name})


def submit_and_sign(client, report_id):
    token = submit(client, report_id).json()["share_token"]
    return sign(client, token)


# tenant sends 
def test_submit_locks_report_and_creates_link(client):
    _, report, _ = make_report(client)

    response = submit(client, report["id"])

    assert response.status_code == 200
    sent = response.json()
    assert sent["status"] == "awaiting_landlord"
    assert sent["tenant_name"] == "Ravi Kumar"
    assert sent["tenant_signed_at"] is not None
    assert sent["share_token"]
    assert len(sent["content_hash"]) == 64

    add_room = client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Hall"})
    assert add_room.status_code == 409


def test_empty_report_cannot_be_sent(client):
    flat = client.post("/api/flats", json=FLAT).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    assert submit(client, report["id"]).status_code == 409


def test_report_cannot_be_sent_twice(client):
    _, report, _ = make_report(client)
    submit(client, report["id"])
    assert submit(client, report["id"]).status_code == 409


# landlord 
def test_landlord_opens_report_with_link(client):
    _, report, _ = make_report(client)
    token = submit(client, report["id"]).json()["share_token"]

    response = client.get(f"/api/share/{token}")

    assert response.status_code == 200
    shared = response.json()
    assert shared["rooms"][0]["name"] == "Kitchen"
    assert shared["flat"]["city"] == "Hyderabad"

def test_wrong_link_returns_404(client):
    assert client.get("/api/share/not-a-real-token").status_code == 404

def test_landlord_signs(client):
    _, report, _ = make_report(client)

    response = submit_and_sign(client, report["id"])
    assert response.status_code == 200
    signed = response.json()
    assert signed["status"] == "signed"
    assert signed["landlord_name"] == "Suresh Reddy"
    assert signed["signed_at"] is not None

def test_report_cannot_be_signed_twice(client):
    _, report, _ = make_report(client)
    token = submit(client, report["id"]).json()["share_token"]
    sign(client, token)
    assert sign(client, token).status_code == 409

def test_reopen_cancels_link_and_allows_edits(client):
    _, report, _ = make_report(client)
    token = submit(client, report["id"]).json()["share_token"]

    response = client.post(f"/api/reports/{report['id']}/reopen")

    assert response.status_code == 200
    assert response.json()["status"] == "draft"
    assert response.json()["share_token"] is None
    assert client.get(f"/api/share/{token}").status_code == 404
    assert client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Hall"}).status_code == 201


def test_signed_report_cannot_be_reopened(client):
    _, report, _ = make_report(client)
    submit_and_sign(client, report["id"])
    assert client.post(f"/api/reports/{report['id']}/reopen").status_code == 409

# checks 
def test_sign_is_refused_if_report_changed_after_sending(client, db):
    _, report, room = make_report(client)
    token = submit(client, report["id"]).json()["share_token"]

    saved = db.get(Room, room["id"])
    saved.notes = "changed behind the tenant's back"
    db.commit()

    assert sign(client, token).status_code == 409


def test_verify_passes_for_untouched_report(client):
    _, report, _ = make_report(client)
    submit_and_sign(client, report["id"])

    result = client.get(f"/api/reports/{report['id']}/verify").json()

    assert result["ok"] is True
    assert result["photos_checked"] == 1
    assert result["changed_photo_ids"] == []


def test_verify_catches_a_swapped_photo_file(client, upload_dir):
    _, report, _ = make_report(client)
    submit_and_sign(client, report["id"])

    photo_file = next(upload_dir.iterdir())
    photo_file.write_bytes(make_image(color="blue"))

    result = client.get(f"/api/reports/{report['id']}/verify").json()
    assert result["ok"] is False
    assert len(result["changed_photo_ids"]) == 1
    assert result["report_matches"] is True  


def test_verify_catches_edited_notes(client, db):
    _, report, room = make_report(client)
    submit_and_sign(client, report["id"])

    saved = db.get(Room, room["id"])
    saved.notes = "edited after signing"
    db.commit()

    result = client.get(f"/api/reports/{report['id']}/verify").json()
    assert result["ok"] is False
    assert result["report_matches"] is False


# move-out rule 
def test_move_out_needs_a_signed_move_in(client):
    flat, report, _ = make_report(client)
    url = f"/api/flats/{flat['id']}/reports"

    assert client.post(url, json={"kind": "move_out"}).status_code == 409
    submit_and_sign(client, report["id"])
    assert client.post(url, json={"kind": "move_out"}).status_code == 201