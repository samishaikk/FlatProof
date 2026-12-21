from datetime import timedelta
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import mailer
from app.auth import (
    SESSION_COOKIE,
    check_password,
    create_session,
    get_current_user,
    hash_password,
    hash_token,
    new_token,
    now,
)
from app.config import settings
from app.db import get_db
from app.models import EmailVerification, LoginSession, User
from app.schemas import EmailIn, LoginIn, SignupIn, TokenIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

VERIFY_HOURS = 24


def send_verification(db: Session, user: User) -> None:
    token = new_token()
    db.add(
        EmailVerification(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=now() + timedelta(hours=VERIFY_HOURS),
        )
    )
    db.commit()

    link = f"{settings.frontend_url}/verify-email?token={token}"
    mailer.send_email(
        user.email,
        "Verify your FlatProof email",
        f"Hi,\n\nPlease confirm your email by opening this link within {VERIFY_HOURS} hours:\n\n{link}\n\n"
        "If you didn't sign up for FlatProof, you can ignore this email.",
    )


@router.post("/signup", response_model=UserOut, status_code=201)
def signup(payload: SignupIn, db: Session = Depends(get_db)):
    user = User(email=payload.email.lower(), password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    db.refresh(user)
    send_verification(db, user)
    return user


@router.post("/verify-email", response_model=UserOut)
def verify_email(payload: TokenIn, db: Session = Depends(get_db)):
    row = db.scalar(select(EmailVerification).where(EmailVerification.token_hash == hash_token(payload.token)))
    if row is None or row.used_at is not None or row.expires_at < now():
        raise HTTPException(status_code=400, detail="This link is invalid or has expired")

    row.used_at = now()
    row.user.email_verified_at = now()
    db.commit()
    return row.user


@router.post("/resend-verification", status_code=202)
def resend_verification(payload: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is not None and user.email_verified_at is None:
        send_verification(db, user)
    
    return {"detail": "If that account still needs verifying, we've sent a new link"}


@router.post("/login", response_model=UserOut)
def login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not check_password(user.password_hash, payload.password):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    if user.email_verified_at is None:
        raise HTTPException(status_code=403, detail="Please verify your email first. Check your inbox.")

    response.set_cookie(
        SESSION_COOKIE,
        create_session(db, user),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.session_days * 24 * 60 * 60,
    )
    return user

@router.post("/logout", status_code=204)
def logout(response: Response, db: Session = Depends(get_db), fp_session: str | None = Cookie(default=None)) -> None:
    if fp_session:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == hash_token(fp_session)))
        db.commit()
    response.delete_cookie(SESSION_COOKIE)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user