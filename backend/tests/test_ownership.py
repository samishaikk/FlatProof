import io
import re

from PIL import Image

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def make_image(color="red"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(buffer, format="PNG")
    return buffer.getvalue()


def flat_with_photo(client, color="red"):
    flat = client.post("/api/flats", json=FLAT).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    room = client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Kitchen"}).json()
    photo = client.post(
        f"/api/rooms/{room['id']}/photos", files={"file": ("k.png", make_image(color), "image/png")}
    ).json()
    return flat, report, room, photo


def send_to_landlord(client, outbox, report):
    client.post(
        f"/api/reports/{report['id']}/submit", json={"name": "Ravi Kumar", "landlord_email": "landlord@example.com"}
    )
    return re.search(r"/sign/([\w-]+)", outbox[-1]["body"]).group(1)


def test_logged_out_user_gets_401(anon_client):
    assert anon_client.get("/api/flats").status_code == 401
    assert anon_client.post("/api/flats", json=FLAT).status_code == 401


def test_users_only_see_their_own_flats(client, make_client):
    client.post("/api/flats", json=FLAT)
    other = make_client("other@example.com")
    assert other.get("/api/flats").json() == []


def test_other_user_gets_404_for_everything_that_is_not_theirs(client, make_client):
    flat, report, room, photo = flat_with_photo(client)
    other = make_client("other@example.com")

    assert other.get(f"/api/flats/{flat['id']}").status_code == 404
    assert other.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_out"}).status_code == 404
    assert other.get(f"/api/reports/{report['id']}").status_code == 404
    assert other.patch(f"/api/rooms/{room['id']}", json={"notes": "x"}).status_code == 404
    assert other.get(f"/api/photos/{photo['id']}/file").status_code == 404
    assert other.delete(f"/api/photos/{photo['id']}").status_code == 404


def test_other_user_cannot_send_a_new_landlord_link(client, make_client, outbox):
    _, report, _, _ = flat_with_photo(client)
    send_to_landlord(client, outbox, report)
    other = make_client("other@example.com")

    assert other.post(f"/api/reports/{report['id']}/resend-link").status_code == 404
    assert len(outbox) == 1


def test_landlord_link_shows_photos_without_login(client, anon_client, outbox):
    _, report, _, photo = flat_with_photo(client)
    token = send_to_landlord(client, outbox, report)

    assert anon_client.get(f"/api/share/{token}/photos/{photo['id']}/file").status_code == 200


def test_link_cannot_open_photos_of_another_report(client, outbox):
    _, report, _, _ = flat_with_photo(client, color="red")
    _, _, _, other_photo = flat_with_photo(client, color="blue")
    token = send_to_landlord(client, outbox, report)

    assert client.get(f"/api/share/{token}/photos/{other_photo['id']}/file").status_code == 404