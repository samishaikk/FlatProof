import io
import re

from PIL import Image

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def make_image(color):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(buffer, format="PNG")
    return buffer.getvalue()

def upload(client, room_id, color):
    response = client.post(
        f"/api/rooms/{room_id}/photos", files={"file": (f"{color}.png", make_image(color), "image/png")}
    )
    return response.json()

def emailed_token(outbox):
    return re.search(r"/sign/([\w-]+)", outbox[-1]["body"]).group(1)

def sign_report(client, outbox, report_id):
    client.post(
        f"/api/reports/{report_id}/submit", json={"name": "Ravi Kumar", "landlord_email": "landlord@example.com"}
    )
    token = emailed_token(outbox)
    client.post(f"/api/share/{token}/sign", json={"name": "Suresh Reddy"})
    return token


def setup_flat(client, outbox):
    flat = client.post("/api/flats", json={**FLAT, "deposit_amount": 30000}).json()

    move_in = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    client.post(f"/api/reports/{move_in['id']}/rooms", json={"name": "Hall"})
    client.post(f"/api/reports/{move_in['id']}/rooms", json={"name": "Kitchen"})
    move_in_token = sign_report(client, outbox, move_in["id"])

    move_out = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_out"}).json()
    hall, kitchen = move_out["rooms"]
    client.patch(f"/api/rooms/{kitchen['id']}", json={"condition": "damaged", "notes": "Tap broken"})
    hall_photo = upload(client, hall["id"], "white")
    kitchen_photo = upload(client, kitchen["id"], "red")
    token = sign_report(client, outbox, move_out["id"])

    return {
        "flat": flat,
        "move_in_token": move_in_token,
        "token": token,
        "hall": hall,
        "kitchen": kitchen,
        "hall_photo": hall_photo,
        "kitchen_photo": kitchen_photo,
    }


def propose(client, s, room=None, photo=None, amount=2000, token=None):
    return client.post(
        f"/api/share/{token or s['token']}/deductions",
        json={
            "room_id": (room or s["kitchen"])["id"],
            "photo_id": (photo or s["kitchen_photo"])["id"],
            "description": "Replace broken kitchen tap",
            "amount": amount,
        },
    )


def respond(client, deduction, decision, comment=""):
    return client.post(
        f"/api/deductions/{deduction['id']}/respond", json={"decision": decision, "comment": comment}
    )


def settlement(client, s):
    return client.get(f"/api/flats/{s['flat']['id']}/settlement").json()


# when deductions are allowed 
def test_settlement_needs_a_signed_move_out(client):
    flat = client.post("/api/flats", json=FLAT).json()
    assert client.get(f"/api/flats/{flat['id']}/settlement").status_code == 409


def test_move_in_link_cannot_add_deductions(client, outbox):
    s = setup_flat(client, outbox)
    assert propose(client, s, token=s["move_in_token"]).status_code == 409


# landlord proposes 
def test_landlord_proposes_deduction_with_evidence(client, outbox):
    s = setup_flat(client, outbox)

    response = propose(client, s)

    assert response.status_code == 201
    assert response.json()["room_name"] == "Kitchen"
    assert response.json()["status"] == "proposed"

    result = settlement(client, s)
    assert result["total_proposed"] == 2000
    assert result["refund"] == 30000
    assert [room["name"] for room in result["worse_rooms"]] == ["Kitchen"]


def test_no_deduction_for_a_room_that_did_not_get_worse(client, outbox):
    s = setup_flat(client, outbox)
    assert propose(client, s, room=s["hall"], photo=s["hall_photo"]).status_code == 409

def test_evidence_photo_must_be_from_the_same_room(client, outbox):
    s = setup_flat(client, outbox)
    assert propose(client, s, photo=s["hall_photo"]).status_code == 400

def test_amount_must_be_positive(client, outbox):
    s = setup_flat(client, outbox)
    assert propose(client, s, amount=0).status_code == 422


# tenant answers 
def test_tenant_accepts_and_refund_drops(client, outbox):
    s = setup_flat(client, outbox)
    deduction = propose(client, s).json()

    response = respond(client, deduction, "accepted")

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    result = settlement(client, s)
    assert result["total_accepted"] == 2000
    assert result["refund"] == 28000


def test_dispute_needs_a_reason(client, outbox):
    s = setup_flat(client, outbox)
    deduction = propose(client, s).json()

    assert respond(client, deduction, "disputed").status_code == 400

    response = respond(client, deduction, "disputed", "The tap was already loose at move-in")
    assert response.status_code == 200
    assert response.json()["tenant_comment"] == "The tap was already loose at move-in"
    result = settlement(client, s)
    assert result["total_disputed"] == 2000
    assert result["refund"] == 30000


def test_deduction_can_only_be_answered_once(client, outbox):
    s = setup_flat(client, outbox)
    deduction = propose(client, s).json()
    respond(client, deduction, "accepted")
    assert respond(client, deduction, "disputed", "changed my mind").status_code == 409

def test_landlord_can_withdraw_only_unanswered_deductions(client, outbox):
    s = setup_flat(client, outbox)
    first = propose(client, s).json()
    second = propose(client, s, amount=500).json()
    respond(client, second, "accepted")

    assert client.delete(f"/api/share/{s['token']}/deductions/{first['id']}").status_code == 204
    assert client.delete(f"/api/share/{s['token']}/deductions/{second['id']}").status_code == 409

def test_deposit_cannot_be_negative(client):
    response = client.post("/api/flats", json={**FLAT, "deposit_amount": -1})
    assert response.status_code == 422