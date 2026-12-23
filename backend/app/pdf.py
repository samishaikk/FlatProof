import io
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import storage
from app.models import Photo, Report

KIND_LABEL = {"move_in": "Move-in", "move_out": "Move-out"}
IST = timezone(timedelta(hours=5, minutes=30), "IST")
PHOTO_WIDTH = 8 * cm

styles = getSampleStyleSheet()
body = styles["BodyText"]
small = ParagraphStyle("small", parent=body, fontSize=8, leading=10, textColor=colors.grey)


def fmt(value: datetime | None) -> str:
    return value.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST") if value else "-"


def text(value: str | None, style=body) -> Paragraph:
    # Paragraph reads tags like <b>, so user text must be escaped first
    return Paragraph(escape(value or "-"), style)


def photo_cell(photo: Photo) -> list:
    path = storage.file_path(photo.file_name)
    caption = text(f"SHA-256: {photo.sha256}", small)
    if not path.exists():
        return [text("(photo file missing)"), caption]

    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((800, 800))
        width, height = img.size
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=80)
    buffer.seek(0)
    return [Image(buffer, width=PHOTO_WIDTH, height=PHOTO_WIDTH * height / width), caption]


def build_report_pdf(report: Report) -> bytes:
    flat = report.flat
    kind = KIND_LABEL[report.kind]
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, title=f"{kind} report - {flat.name}",
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
    )

    story = [
        text(f"{kind} report: {flat.name}", styles["Title"]),
        text(f"{flat.address}, {flat.city}"),
        Spacer(1, 0.5 * cm),
    ]

    details = Table(
        [
            [text("Tenant"), text(f"{report.tenant_name}, signed {fmt(report.tenant_signed_at)}")],
            [text("Landlord"), text(f"{report.landlord_name} ({report.landlord_email}), signed {fmt(report.signed_at)}")],
            [text("Fingerprint (SHA-256)"), text(report.content_hash, small)],
        ],
        colWidths=[4.5 * cm, 12.5 * cm],
    )
    details.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [details, Spacer(1, 0.5 * cm)]

    for room in report.rooms:
        story.append(text(f"{room.name}: {room.condition}", styles["Heading2"]))
        if room.notes:
            story.append(text(room.notes))
        if not room.photos:
            story.append(text("No photos.", small))
        else:
            cells = [photo_cell(photo) for photo in room.photos]
            if len(cells) % 2:
                cells.append("")
            rows = [cells[i:i + 2] for i in range(0, len(cells), 2)]
            photos = Table(rows, colWidths=[8.5 * cm, 8.5 * cm])
            photos.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story.append(photos)
        story.append(Spacer(1, 0.4 * cm))

    story.append(text(
        f"Made by FlatProof on {fmt(datetime.now(timezone.utc))}. To check nothing changed after signing, "
        "compare the fingerprint above with the one shown in the app.",
        small,
    ))

    doc.build(story)
    return buffer.getvalue()