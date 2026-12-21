from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.models import Flat, Report, Room, User


def make_flat(db):
    owner = User(email="owner@example.com", password_hash="not-a-real-hash")
    db.add(owner)
    db.flush()
    flat = Flat(owner_id=owner.id, name="2BHK Madhapur", address="Flat 302, Example Residency", city="Hyderabad")
    db.add(flat)
    db.flush()
    return flat

def test_flat_with_move_in_report_and_rooms_saves(db):
    flat = make_flat(db)
    report = Report(flat=flat, kind="move_in")
    report.rooms = [
        Room(name="Kitchen", position=2, condition="fair", notes="Tap leaks"),
        Room(name="Hall", position=1),
    ]
    db.add(report)
    db.flush()
    db.expire_all()

    saved = db.get(Report, report.id)
    assert saved.flat.city == "Hyderabad"
    assert [room.name for room in saved.rooms] == ["Hall", "Kitchen"]  # ordered by position
    assert saved.rooms[0].condition == "good"  # default


def test_new_report_is_draft(db):
    report = Report(flat=make_flat(db), kind="move_in")
    db.add(report)
    db.flush()
    assert report.status == "draft"
    assert report.signed_at is None


def test_second_move_in_report_for_same_flat_is_rejected(db):
    flat = make_flat(db)
    db.add_all([Report(flat=flat, kind="move_in"), Report(flat=flat, kind="move_in")])
    with pytest.raises(IntegrityError):
        db.flush()


def test_duplicate_room_name_in_report_is_rejected(db):
    report = Report(flat=make_flat(db), kind="move_in")
    report.rooms = [Room(name="Kitchen"), Room(name="Kitchen")]
    db.add(report)
    with pytest.raises(IntegrityError):
        db.flush()


def test_invalid_room_condition_is_rejected(db):
    report = Report(flat=make_flat(db), kind="move_in")
    report.rooms = [Room(name="Hall", condition="broken")]
    db.add(report)
    with pytest.raises(IntegrityError):
        db.flush()


def test_signed_report_without_signed_at_is_rejected(db):
    db.add(Report(flat=make_flat(db), kind="move_in", status="signed"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_signed_report_with_signed_at_saves(db):
    report = Report(flat=make_flat(db), kind="move_in", status="signed", signed_at=datetime.now(timezone.utc))
    db.add(report)
    db.flush()
    assert report.id is not None


def test_deleting_flat_deletes_its_reports_and_rooms_in_the_database(db):
    flat = make_flat(db)
    report = Report(flat=flat, kind="move_in")
    report.rooms = [Room(name="Hall"), Room(name="Kitchen")]
    db.add(report)
    db.flush()

    db.execute(delete(Flat).where(Flat.id == flat.id))  

    assert db.scalar(select(func.count()).select_from(Report)) == 0
    assert db.scalar(select(func.count()).select_from(Room)) == 0