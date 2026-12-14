import hashlib
import json
from pathlib import Path

from app.models import Report


def report_fingerprint(report: Report) -> dict:
    """Everything both sides agree on: rooms, conditions, notes and photo hashes."""
    return {
        "report_id": report.id,
        "flat_id": report.flat_id,
        "kind": report.kind,
        "rooms": [
            {
                "name": room.name,
                "condition": room.condition,
                "notes": room.notes,
                "photos": sorted(photo.sha256 for photo in room.photos),
            }
            for room in sorted(report.rooms, key=lambda r: r.position)
        ],
    }


def report_hash(report: Report) -> str:
    text = json.dumps(report_fingerprint(report), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()