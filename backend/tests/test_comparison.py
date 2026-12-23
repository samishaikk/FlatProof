import re

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def emailed_token(outbox):
    return re.search(r"/sign/([\w-]+)", outbox[-1]["body"]).group(1)

def signed_move_in(client, outbox):
    flat = client.post("/api/flats", json=FLAT).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Hall"})
    client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Kitchen", "condition": "fair"})
    client.post(
        f"/api/reports/{report['id']}/submit", json={"name": "Ravi Kumar", "landlord_email": "landlord@example.com"}
    )
    client.post(f"/api/share/{emailed_token(outbox)}/sign", json={"name": "Suresh Reddy"})
    return flat

def start_move_out(client, flat):
    response = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_out"})
    assert response.status_code == 201, response.text
    return response.json()

def room_by_name(report, name):
    return next(room for room in report["rooms"] if room["name"] == name)

def comparison_rows(client, flat):
    result = client.get(f"/api/flats/{flat['id']}/comparison").json()
    return {row["name"]: row for row in result["rows"]}

def test_move_out_starts_with_the_same_rooms(client, outbox):
    flat = signed_move_in(client, outbox)

    move_out = start_move_out(client, flat)

    assert [room["name"] for room in move_out["rooms"]] == ["Hall", "Kitchen"]
    assert all(room["condition"] == "good" for room in move_out["rooms"])
    assert all(room["notes"] == "" and room["photos"] == [] for room in move_out["rooms"])

def test_comparison_needs_both_reports(client, outbox):
    flat = signed_move_in(client, outbox)
    assert client.get(f"/api/flats/{flat['id']}/comparison").status_code == 409


def test_comparison_for_missing_flat_returns_404(client):
    assert client.get("/api/flats/999999/comparison").status_code == 404


def test_room_that_got_worse_is_flagged(client, outbox):
    flat = signed_move_in(client, outbox)
    move_out = start_move_out(client, flat)
    kitchen = room_by_name(move_out, "Kitchen")
    client.patch(f"/api/rooms/{kitchen['id']}", json={"condition": "damaged", "notes": "Tap broken"})

    result = client.get(f"/api/flats/{flat['id']}/comparison").json()
    rows = {row["name"]: row for row in result["rows"]}

    assert rows["Kitchen"]["got_worse"] is True
    assert rows["Kitchen"]["move_in"]["condition"] == "fair"
    assert rows["Kitchen"]["move_out"]["notes"] == "Tap broken"
    assert rows["Hall"]["got_worse"] is False
    assert result["rooms_worse"] == 1


def test_room_that_got_better_is_not_flagged(client, outbox):
    flat = signed_move_in(client, outbox)
    start_move_out(client, flat)

    rows = comparison_rows(client, flat)

    assert rows["Kitchen"]["got_worse"] is False


def test_rooms_in_only_one_report_are_still_shown(client, outbox):
    flat = signed_move_in(client, outbox)
    move_out = start_move_out(client, flat)
    client.delete(f"/api/rooms/{room_by_name(move_out, 'Hall')['id']}")
    client.post(f"/api/reports/{move_out['id']}/rooms", json={"name": "Balcony"})

    result = client.get(f"/api/flats/{flat['id']}/comparison").json()
    rows = {row["name"]: row for row in result["rows"]}

    assert [row["name"] for row in result["rows"]] == ["Hall", "Kitchen", "Balcony"]
    assert rows["Hall"]["move_out"] is None
    assert rows["Balcony"]["move_in"] is None