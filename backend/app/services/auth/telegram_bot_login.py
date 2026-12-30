"""Sign-in without a password through the Telegram bot @vizu_academy_bot (owner 2026-12-30): no registration form, no verification.

Flow: the site button opens `t.me/vizu_academy_bot?start=login`. The bot (its own server process) calls `POST /auth/telegram-bot/link` with the
shared secret TELEGRAM_LOGIN_SECRET; a person the site does not know yet is asked for a name first. The answer is a one-time address of this
site, which the bot sends to that Telegram user only. Opening it and pressing the button exchanges the code for a normal session.

Rules: the identity lives in `telegram_logins`, never in `users.telegram_id` (the Mini App login trusts that column and is only as safe as the
bot token, so a leaked token must not open these accounts); a code works once, for LINK_MINUTES, and only its hash is stored; only student
accounts sign in this way; a banned, suspended or closed account gets no session."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.core.security.roles import UserRole
from app.models.telegram_login import TelegramLogin
from app.models.user import User
from app.services.auth.service import _split_name, _unique_username

LINK_MINUTES = 10
NAME_MARKS = " -'`ʼʻ‘’"  # besides letters; Uzbek oʻ / gʻ are written with several different apostrophes
EMAIL_DOMAIN = "telegram.local"  # reserved placeholder (identifier.RESERVED_EMAIL_DOMAINS), never mailed


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def clean_name(raw: str | None) -> str | None:
    """The name as typed in the bot with single spaces, or None when it is not a name (2–60 characters, letters and NAME_MARKS only)."""
    name = " ".join((raw or "").split())
    if not 2 <= len(name) <= 60 or sum(c.isalpha() for c in name) < 2 or not all(c.isalpha() or c in NAME_MARKS for c in name):
        return None
    return name


def _by_telegram_id(db: Session, telegram_id: int) -> TelegramLogin | None:
    return db.scalar(select(TelegramLogin).where(TelegramLogin.telegram_id == telegram_id).with_for_update())


def is_linked(db: Session, telegram_id: int) -> bool:
    return db.scalar(select(TelegramLogin.id).where(TelegramLogin.telegram_id == telegram_id)) is not None


def _ensure_may_sign_in(user: User | None) -> User:
    if user is None or not user.is_active or user.is_banned:
        raise HTTPException(status_code=403, detail="ACCOUNT_BLOCKED")
    if user.suspended_until and user.suspended_until > datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(status_code=403, detail="ACCOUNT_BLOCKED")
    if user.role != UserRole.STUDENT:
        raise HTTPException(status_code=403, detail="STAFF_PASSWORD_ONLY")
    return user


def _create(db: Session, telegram_id: int, username: str | None, name: str) -> TelegramLogin:
    first_name, last_name = _split_name(name)
    user = User(
        email=f"tg_{telegram_id}@{EMAIL_DOMAIN}",
        username=_unique_username(db, username or f"tg_{telegram_id}"),
        password_hash=hash_password(secrets.token_urlsafe(32)),
        first_name=first_name,
        last_name=last_name,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    row = TelegramLogin(telegram_id=telegram_id, user_id=user.id)
    db.add(row)
    db.flush()
    return row


def request_link(db: Session, telegram_id: int, username: str | None, name: str | None) -> dict:
    """{"url", "first_name"} for a known Telegram account or with a name; {"need_name": True} for a new one without a name."""
    row = _by_telegram_id(db, telegram_id)
    if row is None:
        if name is None:
            return {"need_name": True}
        cleaned = clean_name(name)
        if cleaned is None:
            raise HTTPException(status_code=422, detail="NAME_INVALID")
        try:
            row = _create(db, telegram_id, username, cleaned)
        except IntegrityError:  # the same person twice at once: the other request made the account
            db.rollback()
            row = _by_telegram_id(db, telegram_id)
            if row is None:
                raise
    user = _ensure_may_sign_in(db.get(User, row.user_id))
    code = secrets.token_urlsafe(32)
    row.token_hash = _hash(code)
    row.token_expires_at = _now() + timedelta(minutes=LINK_MINUTES)
    first_name = user.first_name or user.username
    db.commit()
    # the code travels in the fragment: it never reaches a web server log or a Referer header
    return {"url": f"{settings.PUBLIC_SITE_URL.rstrip('/')}/login/telegram#{code}", "first_name": first_name}


def _by_code(db: Session, code: str, for_update: bool = False) -> TelegramLogin:
    query = select(TelegramLogin).where(TelegramLogin.token_hash == _hash(code))
    row = db.scalar(query.with_for_update() if for_update else query)
    if row is None or row.token_expires_at is None or row.token_expires_at < _now():
        raise HTTPException(status_code=400, detail="LINK_INVALID")
    return row


def preview(db: Session, code: str) -> str:
    """The name behind a still valid code (the confirmation page shows it, so nobody is signed into someone else's account unnoticed)."""
    user = _ensure_may_sign_in(db.get(User, _by_code(db, code).user_id))
    return user.first_name or user.username


def redeem(db: Session, code: str) -> User:
    """Uses the code up and returns its account. The caller commits (with the login history)."""
    row = _by_code(db, code, for_update=True)
    row.token_hash = None
    row.token_expires_at = None
    return _ensure_may_sign_in(db.get(User, row.user_id))
