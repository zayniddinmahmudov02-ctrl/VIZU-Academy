"""Retention of phone verification challenges (privacy: no OTP / token material and no attempt history kept longer than needed).

Runs from the background scheduler (services/teacher_market/scheduler.py, one process at a time under an advisory lock), at most once per
hour per process, and is idempotent. Two stages:
  1. SECRETS: a challenge that is no longer usable (status other than "pending", or expired for more than SECRET_GRACE_HOURS) loses `code_hash`
     and `token_hash` (the HMACs of the OTP / deep-link token). The row stays as audit history, a replay is impossible anyway.
  2. HISTORY: rows older than settings.PHONE_VERIFICATION_RETENTION_DAYS (default 365) are deleted; 0 keeps them forever.
Never touched: `users.phone_verified_number` / `phone_verified_at` (the proof the account relies on) and `phone_verification_overrides`
(append-only audit trail kept by a database trigger). Challenges of a deleted user are removed by the foreign key cascade.
Only counts are logged, never a phone number."""

import logging
import time
from datetime import timedelta

from sqlalchemy import and_, delete, or_, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.services.verification.rate_limiter import now

SECRET_GRACE_HOURS = 24
MIN_INTERVAL_SECONDS = 3600
log = logging.getLogger(__name__)
_last_run = 0.0


def purge(db: Session, at=None) -> dict:
    """One retention pass (no throttle): returns {"secrets_cleared": n, "deleted": n}."""
    moment = at or now()
    dead = or_(Challenge.status != "pending", Challenge.expires_at < moment - timedelta(hours=SECRET_GRACE_HOURS))
    cleared = db.execute(
        update(Challenge)
        .where(and_(dead, or_(Challenge.code_hash.is_not(None), Challenge.token_hash.is_not(None))))
        .values(code_hash=None, token_hash=None)
    ).rowcount
    deleted = 0
    days = int(settings.PHONE_VERIFICATION_RETENTION_DAYS or 0)
    if days > 0:
        deleted = db.execute(delete(Challenge).where(Challenge.created_at < moment - timedelta(days=days))).rowcount
    db.commit()
    return {"secrets_cleared": int(cleared or 0), "deleted": int(deleted or 0)}


def tick(db: Session) -> None:
    """Scheduler entry: at most once per MIN_INTERVAL_SECONDS in this process."""
    global _last_run
    if time.monotonic() - _last_run < MIN_INTERVAL_SECONDS and _last_run:
        return
    _last_run = time.monotonic()
    result = purge(db)
    if result["secrets_cleared"] or result["deleted"]:
        log.info("phone verification retention: %s", result)
