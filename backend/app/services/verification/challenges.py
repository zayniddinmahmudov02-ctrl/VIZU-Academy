"""Challenge repository: the small queries the flows share. Status values: pending | verified | expired | failed | superseded | send_failed."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.services.verification.rate_limiter import now


def pending_for_user(db: Session, user_id, channel: str | None = None, for_update: bool = False) -> Challenge | None:
    """The user's newest pending challenge (older ones are superseded, so there is at most one)."""
    stmt = select(Challenge).where(Challenge.user_id == user_id, Challenge.status == "pending")
    if channel:
        stmt = stmt.where(Challenge.channel == channel)
    stmt = stmt.order_by(Challenge.created_at.desc()).limit(1)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def supersede_pending(db: Session, user_id, keep_id=None) -> None:
    stmt = update(Challenge).where(Challenge.user_id == user_id, Challenge.status == "pending")
    if keep_id is not None:
        stmt = stmt.where(Challenge.id != keep_id)
    db.execute(stmt.values(status="superseded"))


def is_expired(challenge: Challenge, at: datetime | None = None) -> bool:
    return challenge.expires_at <= (at or now())


def by_token_hash(db: Session, token_hash: str, for_update: bool = False) -> Challenge | None:
    stmt = select(Challenge).where(Challenge.token_hash == token_hash)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def pending_for_telegram_user(db: Session, telegram_user_id: int, for_update: bool = False) -> Challenge | None:
    stmt = (
        select(Challenge)
        .where(Challenge.channel == "telegram", Challenge.status == "pending", Challenge.telegram_user_id == telegram_user_id)
        .order_by(Challenge.created_at.desc())
        .limit(1)
    )
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)
