"""Phone verification flows used by the routers (api/auth/phone_verification.py) and the Telegram handler.

Rules:
* A number is verified only by proof of possession: the SMS code (SMS) or the user's own Telegram contact, shared with the native button
  (telegram_bot.py). A Telegram username or id alone proves nothing.
* Challenges are one-time, expire (default 5 min), allow 5 wrong codes, and a new one supersedes the older ones.
* Nothing here tells a caller whether a number is registered elsewhere: starting a verification behaves the same for every number; a number
  already verified by another account is reported (409 PHONE_ALREADY_VERIFIED) only at the last step, to someone who just proved possession.
* Existing users are never auto-verified; `users.is_verified` (a historical flag, always true) is untouched.
* OTPs are never stored, logged or returned; audit rows carry the masked number only."""

from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.config import settings as env
from app.core.logging.logger import logger
from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.models.user import User
from app.services.auth import rate_limit
from app.services.verification import challenges, otp, providers, rate_limiter
from app.services.verification import settings as vsettings
from app.services.verification.phone import mask_phone, normalize_e164
from app.services.verification.providers.base import SmsDeliveryError

MAX_ATTEMPTS = 5  # default; the effective value is settings.max_attempts (max_attempts(db))


def max_attempts(db: Session) -> int:
    return vsettings.load(db).max_attempts


def _audit(db: Session, user: User, action: str, details: str, ip: str | None = None) -> None:
    write_audit(db, str(user.id), action, target_user_id=str(user.id), details=details, ip_address=ip)


def deep_link(token: str) -> str:
    return f"https://t.me/{env.TELEGRAM_BOT_USERNAME}?start={otp.TOKEN_PREFIX}{token}"


def _login_phone_verified_elsewhere(db: Session, user: User) -> bool:
    """True when the number this account logs in with is already verified by ANOTHER account: it can never be verified here, so the owner of
    this account must prove a number of their own (the login number stays the sign-in identifier; nothing is merged or transferred)."""
    return db.query(User.id).filter(User.phone_verified_number == user.login_phone, User.id != user.id).first() is not None


# ---------------------------------------------------------------- start / resend

def start(db: Session, user: User, channel: str, raw_phone: str, ip: str | None) -> dict:
    cfg = vsettings.load(db)
    if channel not in vsettings.CHANNELS:
        raise HTTPException(status_code=422, detail="INVALID_CHANNEL")
    if channel not in vsettings.available_channels(cfg):
        raise HTTPException(status_code=409, detail="CHANNEL_UNAVAILABLE")
    phone = normalize_e164(raw_phone)
    if phone is None:
        raise HTTPException(status_code=422, detail="PHONE_INVALID")
    if user.phone_verified_number == phone:
        raise HTTPException(status_code=409, detail="ALREADY_VERIFIED")
    if user.login_phone and user.login_phone != phone and not _login_phone_verified_elsewhere(db, user):
        # a phone-registered account proves the number it logs in with; changing the login number is not part of this feature
        raise HTTPException(status_code=422, detail="PHONE_MISMATCH_LOGIN")

    rate_limiter.lock_user(db, user.id)
    rate_limiter.lock_phone(db, phone)
    try:
        rate_limiter.check_start_limits(db, user.id, phone, channel, cfg.resend_cooldown_seconds, ip, cfg)
    except rate_limiter.StartLimited as exc:
        db.rollback()  # releases the advisory locks
        rate_limiter.record_limited(db, ip)
        raise HTTPException(status_code=429, detail=exc.reason, headers={"Retry-After": str(exc.retry_after)})

    previous = challenges.pending_for_user(db, user.id, channel)
    challenge_id = uuid4()
    started = rate_limiter.now()
    challenge = Challenge(
        id=challenge_id,
        user_id=user.id,
        phone=phone,
        channel=channel,
        status="pending",
        expires_at=started + timedelta(seconds=cfg.expiry_seconds),
        resend_count=(previous.resend_count + 1) if previous is not None and previous.phone == phone else 0,
        ip_hash=rate_limit.ip_key(ip),
    )
    code = token = None
    if channel == "sms":
        code = otp.generate_otp()
        challenge.code_hash = otp.hash_code(challenge_id, phone, code)
    else:
        token = otp.new_telegram_token()
        challenge.token_hash = otp.hash_token(token)
    challenges.supersede_pending(db, user.id)
    db.add(challenge)
    rate_limiter.record_start(db, ip)
    db.commit()  # persists the challenge + counters and releases the locks BEFORE any network call
    expires_at = challenge.expires_at

    result = {"channel": channel, "phone_masked": mask_phone(phone), "expires_at": expires_at}
    if channel == "sms":
        if _send_sms(db, user, challenge_id, phone, code, ip):
            result["delivery_uncertain"] = True  # the provider may or may not have queued the SMS: the code stays valid, resend only after the cooldown
        result["resend_available_at"] = started + timedelta(seconds=cfg.resend_cooldown_seconds)
    else:
        result["deep_link"] = deep_link(token)
        result["bot_username"] = env.TELEGRAM_BOT_USERNAME
    _audit(db, user, "phone_verification_started", f"channel={channel} phone={mask_phone(phone)}", ip)
    return result


def _send_sms(db: Session, user: User, challenge_id, phone: str, code: str, ip: str | None) -> bool:
    """Sends the OTP. Returns True when the outcome is UNCERTAIN (the provider may have queued the message: the challenge stays pending so the
    code that may arrive still works and the normal resend cooldown prevents a second SMS); raises 502 SMS_SEND_FAILED only for a known failure."""
    provider = providers.get_provider()
    failure = "PROVIDER_NOT_CONFIGURED"
    reference = None
    uncertain = False
    if provider is not None:
        try:
            reference = provider.send(phone, env.SMS_OTP_TEMPLATE.replace("{code}", code)).reference
            failure = None
        except SmsDeliveryError as exc:
            failure = exc.code
            if exc.ambiguous:
                uncertain, reference = True, exc.reference
        except Exception:  # an adapter bug must not leak a stack trace with the phone or code to the client
            logger.exception("sms adapter crashed")
            failure = "PROVIDER_ERROR"
    challenge = db.get(Challenge, challenge_id)
    if failure is None:
        challenge.provider_reference = reference
        db.commit()
        return False
    if uncertain:
        challenge.provider_reference = reference
        challenge.failure_reason = failure  # status stays "pending": the SMS may still arrive
        db.commit()
        _audit(db, user, "phone_verification_send_uncertain", f"channel=sms phone={mask_phone(phone)} reason={failure}", ip)
        return True
    challenge.status = "send_failed"
    challenge.failure_reason = failure
    db.commit()
    _audit(db, user, "phone_verification_send_failed", f"channel=sms phone={mask_phone(phone)} reason={failure}", ip)
    raise HTTPException(status_code=502, detail="SMS_SEND_FAILED")


def resend(db: Session, user: User, ip: str | None) -> dict:
    last = db.query(Challenge).filter(Challenge.user_id == user.id, Challenge.status.in_(("pending", "expired", "failed", "send_failed"))).order_by(
        Challenge.created_at.desc()
    ).first()
    if last is None:
        raise HTTPException(status_code=404, detail="NO_PENDING_CHALLENGE")
    return start(db, user, last.channel, last.phone, ip)


# ---------------------------------------------------------------- verify (SMS)

def verify_code(db: Session, user: User, code: str) -> dict:
    challenge = challenges.pending_for_user(db, user.id, "sms", for_update=True)
    if challenge is None:
        raise HTTPException(status_code=400, detail="NO_PENDING_CHALLENGE")
    if challenges.is_expired(challenge):
        challenge.status = "expired"
        db.commit()
        raise HTTPException(status_code=400, detail="CODE_EXPIRED")
    if not otp.code_matches(challenge.code_hash, challenge.id, challenge.phone, (code or "").strip()):
        challenge.attempts += 1
        exhausted = challenge.attempts >= max_attempts(db)
        phone = challenge.phone
        if exhausted:
            challenge.status = "failed"
            challenge.failure_reason = "TOO_MANY_ATTEMPTS"
        db.commit()
        if exhausted:
            _audit(db, user, "phone_verification_failed", f"channel=sms phone={mask_phone(phone)} reason=TOO_MANY_ATTEMPTS")
            raise HTTPException(status_code=429, detail="TOO_MANY_ATTEMPTS")
        raise HTTPException(status_code=400, detail="CODE_INVALID")
    return complete(db, user, challenge, "sms")


def complete(db: Session, user: User, challenge: Challenge, method: str) -> dict:
    """Marks the number verified. `challenge` must be locked (FOR UPDATE) and pending. The unique index on users.phone_verified_number makes
    "one verified owner per number" hold even for two simultaneous completions."""
    challenge_id, user_id, phone = challenge.id, user.id, challenge.phone
    stamp = rate_limiter.now()
    challenge.status = "verified"
    challenge.verified_at = stamp
    user.phone_number = phone
    user.phone_verified_number = phone
    user.phone_verified_at = stamp
    user.phone_verification_method = method
    try:
        db.flush()  # the unique index fires here (not in the later UPDATE of superseded rows)
    except IntegrityError:
        db.rollback()
        failed = db.get(Challenge, challenge_id)
        failed.status = "failed"
        failed.failure_reason = "PHONE_TAKEN"
        db.commit()
        raise HTTPException(status_code=409, detail="PHONE_ALREADY_VERIFIED")
    challenges.supersede_pending(db, user_id, keep_id=challenge_id)
    db.commit()
    _audit(db, db.get(User, user_id), "phone_verification_verified", f"channel={method} phone={mask_phone(phone)}")
    return {"status": "verified", "phone_masked": mask_phone(phone), "method": method, "verified_at": stamp}


# ---------------------------------------------------------------- status / helpers

def status(db: Session, user: User) -> dict:
    cfg = vsettings.load(db)
    verified = bool(user.phone_verified_number)
    pending = None
    challenge = challenges.pending_for_user(db, user.id)
    if challenge is not None and not challenges.is_expired(challenge):
        pending = {
            "channel": challenge.channel,
            "phone_masked": mask_phone(challenge.phone),
            "expires_at": challenge.expires_at,
            "attempts_left": max(0, cfg.max_attempts - challenge.attempts),
            "resend_available_at": challenge.created_at + timedelta(seconds=cfg.resend_cooldown_seconds) if challenge.channel == "sms" else None,
            "telegram_state": (("waiting_contact" if challenge.telegram_user_id else "waiting_start") if challenge.channel == "telegram" else None),
        }
    return {
        "required": bool(env.PHONE_VERIFICATION_REQUIRED),  # off: the site shows no verification at all
        "verified": verified,
        "phone_masked": mask_phone(user.phone_verified_number) if verified else None,
        "method": user.phone_verification_method if verified else None,
        "verified_at": user.phone_verified_at if verified else None,
        "login_phone_masked": mask_phone(user.login_phone) if user.login_phone else None,
        "channels": vsettings.available_channels(cfg),
        "default_channel": vsettings.default_channel(cfg),
        "resend_cooldown_seconds": cfg.resend_cooldown_seconds,
        "expiry_seconds": cfg.expiry_seconds,
        "pending": pending,
    }


def clear_verification(user: User) -> None:
    user.phone_verified_number = None
    user.phone_verified_at = None
    user.phone_verification_method = None


def reset_if_phone_changed(user: User, new_phone_raw: str | None) -> None:
    """Called when the profile phone is edited: a different number is unverified again (the proof was for the old one)."""
    if user.phone_verified_number and normalize_e164(new_phone_raw) != user.phone_verified_number:
        clear_verification(user)


def ensure_verified_for(db: Session, user: User, action: str) -> None:
    """Gate for a sensitive operation: 403 PHONE_VERIFICATION_REQUIRED when a super admin listed `action` as protected (Admin ->
    Verification) and the account has no verified phone. Not wired to any existing endpoint yet (no business rule decided)."""
    if action in vsettings.load(db).required_actions and not user.phone_verified_number:
        raise HTTPException(status_code=403, detail="PHONE_VERIFICATION_REQUIRED")
