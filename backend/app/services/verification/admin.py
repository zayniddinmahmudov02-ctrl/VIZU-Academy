"""Admin -> Authentication -> Verification: counters, user lists, provider health, settings, masked challenge list, audit records and the
audited override. Nothing here returns an OTP, a token hash, a provider secret or an unmasked phone number."""

from datetime import timedelta
from uuid import UUID

import requests
from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.config import settings as env
from app.core.logging.logger import logger
from app.models.audit_log import AuditLog
from app.models.auth_rate_limit_event import AuthRateLimitEvent
from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.models.phone_verification_override import PhoneVerificationOverride
from app.models.user import User
from app.services.verification import challenges, providers, rate_limiter
from app.services.verification import enforcement
from app.services.verification import settings as vsettings
from app.services.verification.phone import mask_phone, normalize_e164
from app.services.verification.providers.base import SmsDeliveryError

STATS_DAYS = 7
OVERRIDE_REASON_MIN = 10
USER_FILTERS = ("all", "verified", "unverified", "no_phone")
PROBLEM_STATUSES = ("failed", "send_failed", "expired")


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
    total_users = db.scalar(select(func.count(User.id))) or 0
    verified_total = sum(by_method.values())
    no_phone = db.scalar(select(func.count(User.id)).where(User.phone_verified_number.is_(None), User.phone_number.is_(None), User.login_phone.is_(None))) or 0
    provider = providers.get_provider()
    return {
        "period_days": STATS_DAYS,
        "enforcement_enabled": enforcement.enforcement_enabled(),
        "users_total": total_users,
        "users_unverified": max(0, total_users - verified_total),
        "users_without_phone": no_phone,
        "verified_total": verified_total,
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
            "sms_delivery_reports": providers.selected().delivery_reports() if providers.selected() is not None else None,
            "telegram_configured": vsettings.telegram_configured(),
            "telegram_bot_username": env.TELEGRAM_BOT_USERNAME or None,
        },
        "settings": cfg.public(),
        "available_channels": vsettings.available_channels(cfg),
        "limits": {
            "ranges": {name: list(rng) for name, rng in vsettings.INT_SETTINGS},
            "cooldown_range": list(vsettings.COOLDOWN_RANGE),
            "expiry_range": list(vsettings.EXPIRY_RANGE),
        },
        "protectable_actions": list(vsettings.PROTECTABLE_ACTIONS),
    }


def update_settings(db: Session, admin: User, data: dict, ip: str | None) -> dict:
    current = vsettings.load(db)
    new = vsettings.VerificationSettings(**{**current.public(), **data})
    for name, (low, high) in vsettings.INT_SETTINGS:
        value = getattr(new, name)
        if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
            raise HTTPException(status_code=422, detail="SETTING_OUT_OF_RANGE")
    if new.default_channel not in vsettings.CHANNELS:
        raise HTTPException(status_code=422, detail="INVALID_CHANNEL")
    new.required_actions = [a for a in new.required_actions if a in vsettings.PROTECTABLE_ACTIONS]
    vsettings.save(db, new, admin.id)
    changed = ", ".join(f"{k}={v}" for k, v in new.public().items() if current.public().get(k) != v) or "no change"
    write_audit(db, str(admin.id), "phone_verification_settings_changed", details=changed, ip_address=ip)
    return new.public()


# ---------------------------------------------------------------- users

def list_users(db: Session, status: str = "all", q: str | None = None, limit: int = 50, offset: int = 0) -> dict:
    """Verified / unverified accounts with masked numbers. `q` matches the username, the display name or the digits of a phone number."""
    if status not in USER_FILTERS:
        raise HTTPException(status_code=422, detail="INVALID_FILTER")
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    stmt = select(User)
    if status == "verified":
        stmt = stmt.where(User.phone_verified_number.is_not(None))
    elif status == "unverified":
        stmt = stmt.where(User.phone_verified_number.is_(None))
    elif status == "no_phone":
        stmt = stmt.where(User.phone_verified_number.is_(None), User.phone_number.is_(None), User.login_phone.is_(None))
    needle = (q or "").strip()
    if needle:
        digits = "".join(ch for ch in needle if ch.isdigit())
        like = f"%{needle.lower()[:60]}%"
        conds = [func.lower(User.username).like(like), func.lower(func.coalesce(User.first_name, "")).like(like), func.lower(func.coalesce(User.last_name, "")).like(like)]
        if len(digits) >= 4:
            conds += [User.phone_number.like(f"%{digits}%"), User.login_phone.like(f"%{digits}%"), User.phone_verified_number.like(f"%{digits}%")]
        stmt = stmt.where(or_(*conds))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(User.created_at.desc()).limit(limit).offset(offset)).all()
    return {
        "total": total,
        "items": [
            {
                "id": str(u.id),
                "username": u.username,
                "name": " ".join(p for p in (u.first_name, u.last_name) if p) or None,
                "role": str(getattr(u.role, "value", u.role)),
                "verified": bool(u.phone_verified_number),
                "phone_masked": mask_phone(u.phone_verified_number or u.phone_number or u.login_phone) if (u.phone_verified_number or u.phone_number or u.login_phone) else None,
                "method": u.phone_verification_method,
                "verified_at": u.phone_verified_at,
                "created_at": u.created_at,
            }
            for u in rows
        ],
    }


# ---------------------------------------------------------------- challenges, audit, overrides

def recent_challenges(db: Session, limit: int = 50, only_problems: bool = False, status: str | None = None) -> list[dict]:
    stmt = select(Challenge).order_by(Challenge.created_at.desc()).limit(max(1, min(limit, 200)))
    if status:
        stmt = stmt.where(Challenge.status == status)
    elif only_problems:
        stmt = stmt.where(Challenge.status.in_(PROBLEM_STATUSES))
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
            "delivery_status": c.delivery_status,
            "created_at": c.created_at,
            "expires_at": c.expires_at,
            "verified_at": c.verified_at,
        }
        for c in db.scalars(stmt).all()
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


def override_records(db: Session, limit: int = 100) -> list[dict]:
    """The append-only override history (who verified whose number, why)."""
    rows = db.scalars(select(PhoneVerificationOverride).order_by(PhoneVerificationOverride.created_at.desc()).limit(max(1, min(limit, 300)))).all()
    return [
        {"id": str(r.id), "admin_id": str(r.admin_id), "user_id": str(r.user_id), "phone_masked": r.phone_masked, "reason": r.reason, "created_at": r.created_at}
        for r in rows
    ]


def override(db: Session, admin: User, user_id: UUID, reason: str, ip: str | None) -> dict:
    """Super admin marks a user's number verified without a code (e.g. a student verified by phone call at the office). Needs a written reason
    (>= 10 characters), uses the account's own number, respects "one verified owner per number". The decision is written in ONE transaction to
    the append-only `phone_verification_overrides` table (database trigger: no update / delete) and to the audit log; it can never be silent."""
    reason = (reason or "").strip()
    if len(reason) < OVERRIDE_REASON_MIN:
        raise HTTPException(status_code=422, detail="REASON_REQUIRED")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="USER_NOT_FOUND")
    phone = normalize_e164(user.login_phone or user.phone_number)
    if phone is None:
        raise HTTPException(status_code=422, detail="NO_PHONE")
    admin_id = admin.id
    stamp = rate_limiter.now()
    user.phone_number = phone
    user.phone_verified_number = phone
    user.phone_verified_at = stamp
    user.phone_verification_method = "admin_override"
    db.add(PhoneVerificationOverride(admin_id=admin_id, user_id=user_id, phone_masked=mask_phone(phone), reason=reason[:500]))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="PHONE_ALREADY_VERIFIED")
    challenges.supersede_pending(db, user_id)
    db.commit()
    write_audit(db, str(admin_id), "phone_verification_override", target_user_id=str(user_id), details=f"phone={mask_phone(phone)} reason={reason[:300]}", ip_address=ip)
    return {"status": "verified", "phone_masked": mask_phone(phone), "method": "admin_override"}


# ---------------------------------------------------------------- provider health / delivery

def _telegram_health() -> dict:
    token = vsettings.telegram_token()
    out = {"configured": vsettings.telegram_configured(), "ok": False, "error": None, "bot_username": None, "webhook_set": False, "webhook_path_ok": False,
           "pending_updates": None, "last_error": None}
    if not token:
        out["error"] = "NOT_CONFIGURED"
        return out
    base = f"https://api.telegram.org/bot{token}"
    try:
        me = requests.get(f"{base}/getMe", timeout=(3, 5))
        if me.status_code != 200 or not me.json().get("ok"):
            out["error"] = "BOT_REJECTED"
            return out
        username = (me.json().get("result") or {}).get("username")
        out["bot_username"] = username
        out["ok"] = True
        if env.TELEGRAM_BOT_USERNAME and username and username.lower() != env.TELEGRAM_BOT_USERNAME.lower():
            out["ok"] = False
            out["error"] = "USERNAME_MISMATCH"
        info = requests.get(f"{base}/getWebhookInfo", timeout=(3, 5)).json().get("result") or {}
        url = str(info.get("url") or "")
        out["webhook_set"] = bool(url)
        out["webhook_path_ok"] = url.endswith("/telegram/verification-webhook")
        out["pending_updates"] = info.get("pending_update_count")
        last = info.get("last_error_message")
        out["last_error"] = str(last)[:120] if last else None
    except Exception as exc:  # the exception text can contain the URL, i.e. the token: keep the class only
        logger.warning("telegram health check failed: %s", type(exc).__name__)
        out["ok"] = False
        out["error"] = "UNREACHABLE"
    return out


def _sms_activity(db: Session) -> dict:
    """Last SMS the provider accepted without any problem, and the last provider problem (the stored short code only: no text, number or credential)."""
    ok_at = db.scalar(select(func.max(Challenge.created_at)).where(Challenge.channel == "sms", Challenge.provider_reference.is_not(None), Challenge.failure_reason.is_(None)))
    err = db.execute(
        select(Challenge.created_at, Challenge.failure_reason)
        .where(Challenge.channel == "sms", Challenge.failure_reason.startswith("PROVIDER_", autoescape=True))
        .order_by(Challenge.created_at.desc())
        .limit(1)
    ).first()
    return {"last_accepted_at": ok_at, "last_error_at": err[0] if err else None, "last_error": err[1] if err else None}


def provider_health(db: Session | None) -> dict:
    """Read-only checks on the providers (no SMS is sent, no Telegram message, no webhook is changed). Called only when an admin asks.
    For Play Mobile the SMS check is configuration readiness only (the provider has no credential-check endpoint): `credentials_checked` says so."""
    selected = providers.selected()
    provider = providers.get_provider()
    sms = {"configured": provider is not None, "provider": (env.SMS_PROVIDER or "").strip().lower() or None, "ok": False, "error": None, "balance": None,
           "delivery_reports": selected.delivery_reports() if selected is not None else None}
    if provider is None:
        reason = getattr(selected, "readiness_error", None)  # an adapter that can say WHY it is not ready (Play Mobile)
        sms["error"] = (reason() if callable(reason) else None) or "NOT_CONFIGURED"
        if selected is not None and callable(reason):
            sms.update({k: v for k, v in selected.health().items() if k not in ("ok", "error")})
    else:
        try:
            sms.update(provider.health())
        except Exception as exc:  # an adapter must not raise here, but the admin page must still answer
            logger.warning("sms health check failed: %s", type(exc).__name__)
            sms["error"] = "PROVIDER_ERROR"
    if db is not None:
        sms.update(_sms_activity(db))
    return {"sms": sms, "telegram": _telegram_health(), "checked_at": rate_limiter.now()}


def refresh_delivery(db: Session, limit: int = 20) -> dict:
    """Asks the SMS provider about the newest messages whose delivery is not known yet (last 24 h). Sends nothing."""
    provider = providers.get_provider()
    if provider is None:
        raise HTTPException(status_code=409, detail="CHANNEL_UNAVAILABLE")
    if provider.delivery_reports() != "query":
        # Play Mobile: reports are pushed to the callback (api/auth/sms_callback.py), there is nothing to ask; "unavailable" = callback not set up
        return {"checked": 0, "provider_errors": 0, "mode": provider.delivery_reports()}
    since = rate_limiter.now() - timedelta(hours=24)
    rows = db.scalars(
        select(Challenge)
        .where(Challenge.channel == "sms", Challenge.provider_reference.is_not(None), Challenge.created_at > since,
               or_(Challenge.delivery_status.is_(None), Challenge.delivery_status.in_(("pending", "unknown"))))
        .order_by(Challenge.created_at.desc())
        .limit(max(1, min(limit, 50)))
    ).all()
    checked = failed_calls = 0
    for row in rows:
        try:
            row.delivery_status = provider.delivery_status(row.provider_reference)
            row.delivery_checked_at = rate_limiter.now()
            checked += 1
        except SmsDeliveryError:
            failed_calls += 1
            break  # the provider is unreachable: stop instead of hammering it
    db.commit()
    return {"checked": checked, "provider_errors": failed_calls}
