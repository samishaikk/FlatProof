import re

from sqlalchemy import select
from app.auth import hash_token
from app.models import LoginSession, User

EMAIL = "new@example.com"
PASSWORD = "correct-horse-1"

def signup(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/signup", json={"email": email, "password": password})

def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})

def token_from(email):
    return re.search(r"token=([\w-]+)", email["body"]).group(1)


def signup_and_verify(client, outbox):
    signup(client)
    client.post("/api/auth/verify-email", json={"token": token_from(outbox[-1])})


def test_signup_sends_a_verification_email(anon_client, outbox):
    response = signup(anon_client)

    assert response.status_code == 201
    assert response.json()["email_verified_at"] is None
    assert "password" not in str(response.json())
    assert outbox[0]["to"] == EMAIL
    assert "/verify-email?token=" in outbox[0]["body"]


def test_email_is_case_insensitive_and_unique(anon_client):
    signup(anon_client, email="Ravi@Example.com")
    assert signup(anon_client, email="ravi@example.com").status_code == 409


def test_short_password_is_rejected(anon_client):
    assert signup(anon_client, password="short").status_code == 422


def test_password_is_stored_as_a_hash(anon_client, db):
    signup(anon_client)
    stored = db.scalar(select(User.password_hash).where(User.email == EMAIL))
    assert stored != PASSWORD
    assert stored.startswith("$argon2")


def test_login_before_verifying_is_refused(anon_client):
    signup(anon_client)
    assert login(anon_client).status_code == 403


def test_verification_link_works_only_once(anon_client, outbox):
    signup(anon_client)
    token = token_from(outbox[0])

    assert anon_client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    assert anon_client.post("/api/auth/verify-email", json={"token": token}).status_code == 400


def test_wrong_password_and_unknown_email_give_the_same_error(anon_client, outbox):
    signup_and_verify(anon_client, outbox)

    wrong_password = login(anon_client, password="not-my-password")
    unknown_email = login(anon_client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_login_me_logout(anon_client, outbox, db):
    signup_and_verify(anon_client, outbox)

    response = login(anon_client)
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()

    cookie = response.cookies["fp_session"]
    stored = db.scalar(select(LoginSession.token_hash))
    assert stored == hash_token(cookie) and stored != cookie  # only the hash is in the database

    assert anon_client.get("/api/auth/me").json()["email"] == EMAIL
    assert anon_client.post("/api/auth/logout").status_code == 204
    assert anon_client.get("/api/auth/me").status_code == 401