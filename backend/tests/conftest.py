import os
from datetime import datetime, timezone

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import mailer
from app import models  # noqa: F401
from app.auth import SESSION_COOKIE, create_session, hash_password
from app.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import User

load_dotenv()
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]


@pytest.fixture(scope="session")
def engine():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def make_client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    def _make(email: str | None = None) -> TestClient:
        if email is None:
            return TestClient(app)
        user = User(
            email=email,
            password_hash=hash_password("correct-horse-1"),
            email_verified_at=datetime.now(timezone.utc),
        )
        db.add(user)
        db.commit()
        return TestClient(app, cookies={SESSION_COOKIE: create_session(db, user)})

    yield _make
    app.dependency_overrides.clear()


@pytest.fixture
def client(make_client):
    """Logged in as a verified tenant. Most tests use this one."""
    return make_client("tenant@example.com")

@pytest.fixture
def anon_client(make_client):
    return make_client()

@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """Every test: emails are collected in a list instead of being sent."""
    sent = []
    monkeypatch.setattr(
        mailer, "send_email", lambda to, subject, body: sent.append({"to": to, "subject": subject, "body": body})
    )
    return sent

@pytest.fixture(autouse=True)
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path