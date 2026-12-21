import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import LoginSession, User

SESSION_COOKIE = "fp_session"
password_hasher = PasswordHasher()

def now() -> datetime:
    return datetime.now(timezone.utc)

def new_token() -> str:
    return secrets.token_urlsafe(32)

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def check_password(password_hash: str, password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def create_session(db: Session, user: User) -> str:
    token = new_token()
    db.add(
        LoginSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=now() + timedelta(days=settings.session_days),
        )
    )
    db.commit()
    return token

def get_current_user(
    db: Session = Depends(get_db),
    fp_session: str | None = Cookie(default=None),
) -> User:
    if fp_session:
        login = db.scalar(select(LoginSession).where(LoginSession.token_hash == hash_token(fp_session)))
        if login is not None and login.expires_at > now():
            return login.user
    raise HTTPException(status_code=401, detail="Please log in")