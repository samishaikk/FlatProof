import io
import re
from datetime import datetime, timedelta, timezone

from PIL import Image
from app.auth import hash_token
from app.models import Report, Room

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}
LANDLORD = "landlord@example.com"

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


def emailed_token(outbox):
    """The landlord only gets the link by email, so tests read it from there too."""
    return re.search(r"/sign/([\w-]+)", outbox[-1]["body"]).group(1)


def submit(client, report_id, name="Ravi Kumar", landlord_email=LANDLORD):
    return client.post(f"/api/reports/{report_id}/submit", json={"name": name, "landlord_email": landlord_email})


def sign(client, token, name="Suresh Reddy"):
    return client.post(f"/api/share/{token}/sign", json={"name": name})


def submit_and_sign(client, outbox, report_id):
    submit(client, report_id)
    return sign(client, emailed_token(outbox))


# tenant sends 
def test_submit_locks_report_and_emails_the_landlord(client, outbox):
    _, report, _ = make_report(client)

    response = submit(client, report["id"])

    assert response.status_code == 200
    sent = response.json()
    assert sent["status"] == "awaiting_landlord"
    assert sent["tenant_name"] == "Ravi Kumar"
    assert sent["landlord_email"] == LANDLORD
    assert len(sent["content_hash"]) == 64

    assert len(outbox) == 1
    assert outbox[0]["to"] == LANDLORD
    assert emailed_token(outbox) not in response.text  # the tenant never sees the link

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


def test_tenant_cannot_use_their_own_email_as_landlord(client, outbox):
    _, report, _ = make_report(client)
    assert submit(client, report["id"], landlord_email="Tenant@Example.com").status_code == 400
    assert outbox == []


def test_landlord_email_is_required(client):
    _, report, _ = make_report(client)
    response = client.post(f"/api/reports/{report['id']}/submit", json={"name": "Ravi Kumar"})
    assert response.status_code == 422


def test_database_keeps_only_the_hash_of_the_link(client, db, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])
    token = emailed_token(outbox)

    saved = db.get(Report, report["id"])
    assert saved.landlord_token_hash == hash_token(token)
    assert saved.landlord_token_hash != token


# landlord 
def test_landlord_opens_report_with_link(client, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])

    response = client.get(f"/api/share/{emailed_token(outbox)}")

    assert response.status_code == 200
    shared = response.json()
    assert shared["rooms"][0]["name"] == "Kitchen"
    assert shared["flat"]["city"] == "Hyderabad"


def test_wrong_link_returns_404(client):
    assert client.get("/api/share/not-a-real-token").status_code == 404


def test_expired_link_returns_410(client, db, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])

    saved = db.get(Report, report["id"])
    saved.landlord_link_expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()

    assert client.get(f"/api/share/{emailed_token(outbox)}").status_code == 410


def test_landlord_signs(client, outbox):
    _, report, _ = make_report(client)

    response = submit_and_sign(client, outbox, report["id"])
    assert response.status_code == 200
    signed = response.json()
    assert signed["status"] == "signed"
    assert signed["landlord_name"] == "Suresh Reddy"
    assert signed["signed_at"] is not None


def test_report_cannot_be_signed_twice(client, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])
    token = emailed_token(outbox)
    sign(client, token)
    assert sign(client, token).status_code == 409


def test_new_link_replaces_the_old_one(client, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])
    old_token = emailed_token(outbox)

    response = client.post(f"/api/reports/{report['id']}/resend-link")

    assert response.status_code == 200
    assert len(outbox) == 2
    new_token = emailed_token(outbox)
    assert client.get(f"/api/share/{old_token}").status_code == 404
    assert client.get(f"/api/share/{new_token}").status_code == 200


def test_draft_report_has_no_link_to_resend(client, outbox):
    _, report, _ = make_report(client)
    assert client.post(f"/api/reports/{report['id']}/resend-link").status_code == 409
    assert outbox == []


def test_reopen_cancels_link_and_allows_edits(client, outbox):
    _, report, _ = make_report(client)
    submit(client, report["id"])
    token = emailed_token(outbox)

    response = client.post(f"/api/reports/{report['id']}/reopen")

    assert response.status_code == 200
    assert response.json()["status"] == "draft"
    assert response.json()["landlord_link_expires_at"] is None
    assert client.get(f"/api/share/{token}").status_code == 404
    assert client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Hall"}).status_code == 201


def test_signed_report_cannot_be_reopened(client, outbox):
    _, report, _ = make_report(client)
    submit_and_sign(client, outbox, report["id"])
    assert client.post(f"/api/reports/{report['id']}/reopen").status_code == 409

# checks 
def test_sign_is_refused_if_report_changed_after_sending(client, db, outbox):
    _, report, room = make_report(client)
    submit(client, report["id"])

    saved = db.get(Room, room["id"])
    saved.notes = "changed behind the tenant's back"
    db.commit()

    assert sign(client, emailed_token(outbox)).status_code == 409


def test_verify_passes_for_untouched_report(client, outbox):
    _, report, _ = make_report(client)
    submit_and_sign(client, outbox, report["id"])

    result = client.get(f"/api/reports/{report['id']}/verify").json()

    assert result["ok"] is True
    assert result["photos_checked"] == 1
    assert result["changed_photo_ids"] == []


def test_verify_catches_a_swapped_photo_file(client, outbox, upload_dir):
    _, report, _ = make_report(client)
    submit_and_sign(client, outbox, report["id"])

    photo_file = next(upload_dir.iterdir())
    photo_file.write_bytes(make_image(color="blue"))

    result = client.get(f"/api/reports/{report['id']}/verify").json()
    assert result["ok"] is False
    assert len(result["changed_photo_ids"]) == 1
    assert result["report_matches"] is True


def test_verify_catches_edited_notes(client, db, outbox):
    _, report, room = make_report(client)
    submit_and_sign(client, outbox, report["id"])

    saved = db.get(Room, room["id"])
    saved.notes = "edited after signing"
    db.commit()

    result = client.get(f"/api/reports/{report['id']}/verify").json()
    assert result["ok"] is False
    assert result["report_matches"] is False


# move-out rule 
def test_move_out_needs_a_signed_move_in(client, outbox):
    flat, report, _ = make_report(client)
    url = f"/api/flats/{flat['id']}/reports"

    assert client.post(url, json={"kind": "move_out"}).status_code == 409
    submit_and_sign(client, outbox, report["id"])
    assert client.post(url, json={"kind": "move_out"}).status_code == 201