"""Phone verification enforcement, the single rule every layer asks (api/dependencies/auth.py, login / register responses).
Since 2026-12-12 the switch is OFF by default: verification is optional (skip button on /verify-phone, entry in Settings) and the
rules below apply only when `PHONE_VERIFICATION_REQUIRED=true` is set again.

An account is *verified* when `users.phone_verified_number` and `users.phone_verified_at` are set (only services/verification writes them).
While `settings.PHONE_VERIFICATION_REQUIRED` is on, an unverified account of ANY role gets 403 PHONE_VERIFICATION_REQUIRED from every
endpoint that resolves the user with `get_current_user`; only the dependency `get_current_user_unverified_ok` (verification, session and
profile-read endpoints) lets it through. There is no role exemption and no admin / settings switch."""

from fastapi import HTTPException, status

from app.core.config import settings

ERROR_CODE = "PHONE_VERIFICATION_REQUIRED"
HEADERS = {"X-Verification-Required": "phone"}


def is_verified(user) -> bool:
    return bool(user.phone_verified_number and user.phone_verified_at)


def enforcement_enabled() -> bool:
    return bool(settings.PHONE_VERIFICATION_REQUIRED)


def requires_verification(user) -> bool:
    """True when this account must verify a phone before it may use the platform."""
    return enforcement_enabled() and not is_verified(user)


def raise_if_unverified(user) -> None:
    if requires_verification(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_CODE, headers=HEADERS)
