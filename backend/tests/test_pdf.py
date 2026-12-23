import io
import re

from PIL import Image

FLAT = {"name": "Test flat", "address": "Flat 1", "city": "Hyderabad"}

def make_image(color="red"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(buffer, format="PNG")
    return buffer.getvalue()


def make_report(client, notes="Small crack near the window"):
    flat = client.post("/api/flats", json=FLAT).json()
    report = client.post(f"/api/flats/{flat['id']}/reports", json={"kind": "move_in"}).json()
    room = client.post(f"/api/reports/{report['id']}/rooms", json={"name": "Kitchen", "notes": notes}).json()
    client.post(f"/api/rooms/{room['id']}/photos", files={"file": ("k.png", make_image(), "image/png")})
    return report


def send(client, outbox, report):
    client.post(
        f"/api/reports/{report['id']}/submit", json={"name": "Ravi Kumar", "landlord_email": "landlord@example.com"}
    )
    return re.search(r"/sign/([\w-]+)", outbox[-1]["body"]).group(1)


def signed_report(client, outbox, **kwargs):
    report = make_report(client, **kwargs)
    token = send(client, outbox, report)
    client.post(f"/api/share/{token}/sign", json={"name": "Suresh Reddy"})
    return report, token


def test_tenant_downloads_pdf_of_signed_report(client, outbox):
    report, _ = signed_report(client, outbox)

    response = client.get(f"/api/reports/{report['id']}/pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")


def test_landlord_downloads_pdf_with_link(client, anon_client, outbox):
    _, token = signed_report(client, outbox)
    response = anon_client.get(f"/api/share/{token}/pdf")
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_no_pdf_before_both_sides_sign(client, outbox):
    report = make_report(client)
    assert client.get(f"/api/reports/{report['id']}/pdf").status_code == 409

    token = send(client, outbox, report)
    assert client.get(f"/api/reports/{report['id']}/pdf").status_code == 409
    assert client.get(f"/api/share/{token}/pdf").status_code == 409


def test_other_user_cannot_download_my_pdf(client, make_client, outbox):
    report, _ = signed_report(client, outbox)
    other = make_client("other@example.com")
    assert other.get(f"/api/reports/{report['id']}/pdf").status_code == 404


def test_notes_with_tags_do_not_break_the_pdf(client, outbox):
    report, _ = signed_report(client, outbox, notes="<b>broken & <i>stained")
    assert client.get(f"/api/reports/{report['id']}/pdf").status_code == 200


def test_missing_photo_file_does_not_break_the_pdf(client, outbox, upload_dir):
    report, _ = signed_report(client, outbox)
    for photo_file in upload_dir.iterdir():
        photo_file.unlink()

    assert client.get(f"/api/reports/{report['id']}/pdf").status_code == 200