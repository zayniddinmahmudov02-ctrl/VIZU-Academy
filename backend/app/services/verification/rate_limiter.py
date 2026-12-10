"""Limits for starting a verification. Database-backed (no Redis in this stack) and race-free: callers take `lock_user` / `lock_phone`
(transaction-scoped PostgreSQL advisory locks) before counting, so two parallel requests cannot both slip under a limit.

* per phone number: max 3 SMS sends per hour (all users together: nobody can drain SMS credit on one number)
* per account: max 5 starts per hour (both channels)
* per IP: max 10 starts per hour (auth_rate_limit_events, the IP stored only as a keyed hash)
* resend cooldown: configurable, default 60 s, between two SMS sends of one account
The attempt limit (5 wrong codes) lives on the challenge itself (service.verify_code)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.auth_rate_limit_event import AuthRateLimitEvent
from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.services.auth import rate_limit
from app.services.auth.rate_limit import RateLimited

WINDOW = timedelta(hours=1)
MAX_SMS_PER_PHONE = 3
MAX_STARTS_PER_USER = 5
MAX_STARTS_PER_IP = 10
ACTION_START = "pv_start"
ACTION_LIMITED = "pv_limited"


class StartLimited(RateLimited):
    """RateLimited plus the reason the client shows: RESEND_COOLDOWN (wait a minute) or RATE_LIMITED (hourly limits)."""

    def __init__(self, retry_after: float, reason: str):
        super().__init__(retry_after)
        self.reason = reason


def now() -> datetime:
    return datetime.now(timezone.utc)


def _lock(db: Session, key: str) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": key})


def lock_user(db: Session, user_id) -> None:
    _lock(db, f"pv:user:{user_id}")


def lock_phone(db: Session, phone: str) -> None:
    _lock(db, f"pv:phone:{phone}")


def _retry(oldest: datetime | None, window: timedelta) -> int:
    if oldest is None:
        return int(window.total_seconds())
    return max(1, int((oldest + window - now()).total_seconds()))


def check_start_limits(db: Session, user_id, phone: str, channel: str, cooldown_seconds: int, ip: str | None, limits=None) -> None:
    """Raises RateLimited (the router answers 429 with Retry-After). Call after lock_user + lock_phone. `limits` = the VerificationSettings
    (admin-tuned, inside fixed ranges); the module constants are the defaults."""
    max_sms = getattr(limits, "max_sms_per_phone_per_hour", MAX_SMS_PER_PHONE)
    max_user = getattr(limits, "max_starts_per_user_per_hour", MAX_STARTS_PER_USER)
    max_ip = getattr(limits, "max_starts_per_ip_per_hour", MAX_STARTS_PER_IP)
    since = now() - WINDOW
    if channel == "sms":
        last = db.scalar(
            select(func.max(Challenge.created_at)).where(
                Challenge.user_id == user_id, Challenge.channel == "sms", Challenge.status != "send_failed"
            )
        )
        if last is not None and (now() - last).total_seconds() < cooldown_seconds:
            raise StartLimited(cooldown_seconds - (now() - last).total_seconds(), "RESEND_COOLDOWN")
        count, oldest = db.execute(
            select(func.count(Challenge.id), func.min(Challenge.created_at)).where(
                Challenge.phone == phone, Challenge.channel == "sms", Challenge.created_at > since
            )
        ).one()
        if count >= max_sms:
            raise StartLimited(_retry(oldest, WINDOW), "RATE_LIMITED")
    count, oldest = db.execute(
        select(func.count(Challenge.id), func.min(Challenge.created_at)).where(Challenge.user_id == user_id, Challenge.created_at > since)
    ).one()
    if count >= max_user:
        raise StartLimited(_retry(oldest, WINDOW), "RATE_LIMITED")
    ip_hash = rate_limit.ip_key(ip)
    if ip_hash:
        count, oldest = db.execute(
            select(func.count(AuthRateLimitEvent.id), func.min(AuthRateLimitEvent.created_at)).where(
                AuthRateLimitEvent.action == ACTION_START, AuthRateLimitEvent.ip_hash == ip_hash, AuthRateLimitEvent.created_at > since
            )
        ).one()
        if count >= max_ip:
            raise StartLimited(_retry(oldest, WINDOW), "RATE_LIMITED")


def record_start(db: Session, ip: str | None) -> None:
    db.add(AuthRateLimitEvent(action=ACTION_START, ip_hash=rate_limit.ip_key(ip)))


def record_limited(db: Session, ip: str | None) -> None:
    """A refused start, kept (hashed, 1 day) so the admin page can show how often limits trigger."""
    db.add(AuthRateLimitEvent(action=ACTION_LIMITED, ip_hash=rate_limit.ip_key(ip)))
    db.commit()
