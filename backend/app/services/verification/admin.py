"""Admin -> Authentication -> Verification: counters, provider status, settings, masked challenge list, audit records and the audited override.
Nothing here returns an OTP, a token hash, a provider secret or an unmasked phone number."""

from datetime import timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.config import settings as env
from app.models.audit_log import AuditLog
from app.models.auth_rate_limit_event import AuthRateLimitEvent
from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.models.user import User
from app.services.verification import challenges, providers, rate_limiter
from app.services.verification import settings as vsettings
from app.services.verification.phone import mask_phone, normalize_e164

STATS_DAYS = 7
OVERRIDE_REASON_MIN = 10


def overview(db: Session) -> dict:
    cfg = vsettings.load(db)
    now = rate_limiter.now()
    since = now - timedelta(days=STATS_DAYS)
    by_method = dict(
        db.execute(select(User.phone_verification_method, func.count(User.id)).where(User.phone_verified_number.is_not(None)).group_by(User.phone_verification_method)).all()
    )
    pending = db.scalar(select(func.count(Challenge.id)).where(Challenge.status == "pending", Challenge.expires_at > now)) or 0
    failed = db.scalar(select(func.count(Challenge.id)).where(Challenge.status == "failed", Challenge.created_at > since)) or 0
    wrong_attempts = db.scalar(select(func.coalesce(func.sum(Challenge.attempts), 0)).where(Challenge.created_at > since)) or 0
    send_failures = db.scalar(select(func.count(Challenge.id)).where(Challenge.status == "send_failed", Challenge.created_at > since)) or 0
    limited = (
        db.scalar(
            select(func.count(AuthRateLimitEvent.id)).where(
                AuthRateLimitEvent.action == rate_limiter.ACTION_LIMITED, AuthRateLimitEvent.created_at > now - timedelta(days=1)
            )
        )
        or 0
    )
    provider = providers.get_provider()
    return {
        "period_days": STATS_DAYS,
        "verified_total": sum(by_method.values()),
        "verified_telegram": by_method.get("telegram", 0),
        "verified_sms": by_method.get("sms", 0),
        "verified_override": by_method.get("admin_override", 0),
        "pending": pending,
        "failed_challenges": failed,
        "wrong_attempts": int(wrong_attempts),
        "sms_send_failures": send_failures,
        "rate_limit_events_24h": limited,
        "provider": {
            "sms_provider": (env.SMS_PROVIDER or "").strip().lower() or None,
            "sms_configured": provider is not None,
            "telegram_configured": vsettings.telegram_configured(),
            "telegram_bot_username": env.TELEGRAM_BOT_USERNAME or None,
        },
        "settings": cfg.public(),
        "available_channels": vsettings.available_channels(cfg),
        "limits": {
            "max_attempts": 5,
            "max_sms_per_phone_per_hour": rate_limiter.MAX_SMS_PER_PHONE,
            "max_starts_per_user_per_hour": rate_limiter.MAX_STARTS_PER_USER,
            "max_starts_per_ip_per_hour": rate_limiter.MAX_STARTS_PER_IP,
            "cooldown_range": list(vsettings.COOLDOWN_RANGE),
            "expiry_range": list(vsettings.EXPIRY_RANGE),
        },
        "protectable_actions": list(vsettings.PROTECTABLE_ACTIONS),
    }


def update_settings(db: Session, admin: User, data: dict, ip: str | None) -> dict:
    current = vsettings.load(db)
    new = vsettings.VerificationSettings(**{**current.public(), **data})
    for name, (low, high) in (("resend_cooldown_seconds", vsettings.COOLDOWN_RANGE), ("expiry_seconds", vsettings.EXPIRY_RANGE)):
        if not low <= getattr(new, name) <= high:
            raise HTTPException(status_code=422, detail="SETTING_OUT_OF_RANGE")
    if new.default_channel not in vsettings.CHANNELS:
        raise HTTPException(status_code=422, detail="INVALID_CHANNEL")
    new.required_actions = [a for a in new.required_actions if a in vsettings.PROTECTABLE_ACTIONS]
    vsettings.save(db, new, admin.id)
    changed = ", ".join(f"{k}={v}" for k, v in new.public().items() if current.public().get(k) != v) or "no change"
    write_audit(db, str(admin.id), "phone_verification_settings_changed", details=changed, ip_address=ip)
    return new.public()


def recent_challenges(db: Session, limit: int = 50) -> list[dict]:
    rows = db.scalars(select(Challenge).order_by(Challenge.created_at.desc()).limit(max(1, min(limit, 200)))).all()
    return [
        {
            "id": str(c.id),
            "user_id": str(c.user_id),
            "phone_masked": mask_phone(c.phone),
            "channel": c.channel,
            "status": c.status,
            "attempts": c.attempts,
            "resend_count": c.resend_count,
            "failure_reason": c.failure_reason,
            "created_at": c.created_at,
            "expires_at": c.expires_at,
            "verified_at": c.verified_at,
        }
        for c in rows
    ]


def audit_records(db: Session, limit: int = 100) -> list[dict]:
    rows = db.scalars(
        select(AuditLog).where(AuditLog.action.like("phone_verification_%")).order_by(AuditLog.created_at.desc()).limit(max(1, min(limit, 300)))
    ).all()
    return [
        {
            "id": str(r.id),
            "action": r.action,
            "actor_id": str(r.actor_id) if r.actor_id else None,
            "target_user_id": str(r.target_user_id) if r.target_user_id else None,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


def override(db: Session, admin: User, user_id: UUID, reason: str, ip: str | None) -> dict:
    """Super admin marks a user's number verified without a code (e.g. a student verified by phone call at the office). Needs a written reason
    (>= 10 characters), uses the account's own number, respects "one verified owner per number", and is audited with admin, user and reason."""
    reason = (reason or "").strip()
    if len(reason) < OVERRIDE_REASON_MIN:
        raise HTTPException(status_code=422, detail="REASON_REQUIRED")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="USER_NOT_FOUND")
    phone = normalize_e164(user.login_phone or user.phone_number)
    if phone is None:
        raise HTTPException(status_code=422, detail="NO_PHONE")
    stamp = rate_limiter.now()
    user.phone_number = phone
    user.phone_verified_number = phone
    user.phone_verified_at = stamp
    user.phone_verification_method = "admin_override"
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="PHONE_ALREADY_VERIFIED")
    challenges.supersede_pending(db, user.id)
    db.commit()
    write_audit(db, str(admin.id), "phone_verification_override", target_user_id=str(user_id), details=f"phone={mask_phone(phone)} reason={reason[:300]}", ip_address=ip)
    return {"status": "verified", "phone_masked": mask_phone(phone), "method": "admin_override"}
