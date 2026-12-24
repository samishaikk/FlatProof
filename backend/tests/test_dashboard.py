FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def test_flat_list_includes_reports(client):
    flat = client.post("/api/flats", json=FLAT).json()
    client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"})

    flats = client.get("/api/flats").json()

    assert flats[0]["id"] == flat["id"]
    assert [(r["kind"], r["status"]) for r in flats[0]["reports"]] == [("move_in", "draft")]


def test_new_flat_has_no_reports(client):
    client.post("/api/flats", json=FLAT)
    assert client.get("/api/flats").json()[0]["reports"] == []