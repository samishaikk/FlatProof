from datetime import datetime, timezone

from app.models import Report


def create_flat(client, name="2BHK Madhapur"):
    response = client.post(
        "/api/flats",
        json={"name": name, "address": "Flat 302, Example Residency", "city": "Hyderabad"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_report(client, flat_id, kind="move_in"):
    response = client.post(f"/api/flats/{flat_id}/reports", json={"kind": kind})
    assert response.status_code == 201, response.text
    return response.json()


def add_room(client, report_id, **body):
    return client.post(f"/api/reports/{report_id}/rooms", json=body)


#  flats 
def test_create_flat_and_list_it(client):
    flat = create_flat(client)
    assert flat["city"] == "Hyderabad"

    names = [f["name"] for f in client.get("/api/flats").json()]
    assert "2BHK Madhapur" in names


def test_blank_flat_name_is_rejected(client):
    response = client.post("/api/flats", json={"name": "   ", "address": "x", "city": "Hyderabad"})
    assert response.status_code == 422


def test_unknown_field_is_rejected(client):
    response = client.post(
        "/api/flats", json={"name": "A", "address": "x", "city": "Hyderabad", "rent": 15000}
    )
    assert response.status_code == 422


def test_missing_flat_returns_404(client):
    assert client.get("/api/flats/999999").status_code == 404


# reports 
def test_new_move_in_report_starts_as_empty_draft(client):
    flat = create_flat(client)
    report = create_report(client, flat["id"])

    assert report["status"] == "draft"
    assert report["rooms"] == []
    assert report["signed_at"] is None

    detail = client.get(f"/api/flats/{flat['id']}").json()
    assert [r["kind"] for r in detail["reports"]] == ["move_in"]


def test_second_move_in_report_returns_409(client):
    flat = create_flat(client)
    create_report(client, flat["id"])
    response = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"})
    assert response.status_code == 409


def test_move_out_before_move_in_returns_409(client):
    flat = create_flat(client)
    response = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_out"})
    assert response.status_code == 409
    assert "move-in" in response.json()["detail"]


# rooms 
def test_rooms_get_next_position_and_come_back_in_order(client):
    report = create_report(client, create_flat(client)["id"])
    add_room(client, report["id"], name="Hall")
    kitchen = add_room(client, report["id"], name="Kitchen", condition="fair", notes="Tap leaks").json()

    assert kitchen["position"] == 2
    rooms = client.get(f"/api/reports/{report['id']}").json()["rooms"]
    assert [r["name"] for r in rooms] == ["Hall", "Kitchen"]


def test_duplicate_room_name_returns_409(client):
    report = create_report(client, create_flat(client)["id"])
    add_room(client, report["id"], name="Kitchen")
    assert add_room(client, report["id"], name="Kitchen").status_code == 409


def test_invalid_condition_returns_422(client):
    report = create_report(client, create_flat(client)["id"])
    assert add_room(client, report["id"], name="Hall", condition="broken").status_code == 422


def test_update_room_changes_only_sent_fields(client):
    report = create_report(client, create_flat(client)["id"])
    room = add_room(client, report["id"], name="Hall", condition="fair").json()

    updated = client.patch(f"/api/rooms/{room['id']}", json={"notes": "Crack near window"}).json()
    assert updated["notes"] == "Crack near window"
    assert updated["condition"] == "fair"


def test_delete_room(client):
    report = create_report(client, create_flat(client)["id"])
    room = add_room(client, report["id"], name="Hall").json()

    assert client.delete(f"/api/rooms/{room['id']}").status_code == 204
    assert client.get(f"/api/reports/{report['id']}").json()["rooms"] == []


# signed = locked 
def test_signed_report_cannot_be_changed(client, db):
    report = create_report(client, create_flat(client)["id"])
    room = add_room(client, report["id"], name="Hall").json()

    saved = db.get(Report, report["id"])
    saved.status = "signed"
    saved.signed_at = datetime.now(timezone.utc)
    db.commit()

    assert add_room(client, report["id"], name="Kitchen").status_code == 409
    assert client.patch(f"/api/rooms/{room['id']}", json={"notes": "x"}).status_code == 409
    assert client.delete(f"/api/rooms/{room['id']}").status_code == 409