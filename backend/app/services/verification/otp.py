"""OTP and token primitives. The 6-digit code comes from `secrets` (CSPRNG); only a keyed hash is stored (HMAC-SHA256 with SECRET_KEY, bound
to the challenge id and phone, so a hash cannot be replayed on another challenge) and compared in constant time. Plaintext codes exist only in
memory between generation and the SMS call: never stored, logged or returned by an API."""

import hashlib
import hmac
import secrets
from uuid import UUID

from app.core.config import settings

OTP_DIGITS = 6
TOKEN_PREFIX = "v_"  # Telegram /start parameter: "v_" + token (A-Z a-z 0-9 _ - only, max 64 characters)


def generate_otp() -> str:
    return f"{secrets.randbelow(10**OTP_DIGITS):0{OTP_DIGITS}d}"


def _hmac(purpose: str, value: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"phone-verification:{purpose}:{value}".encode(), hashlib.sha256).hexdigest()


def hash_code(challenge_id: UUID, phone: str, code: str) -> str:
    return _hmac("otp", f"{challenge_id}:{phone}:{code}")


def code_matches(stored_hash: str | None, challenge_id: UUID, phone: str, code: str) -> bool:
    if not stored_hash or not (code or "").isascii() or not (code or "").isdigit() or len(code) != OTP_DIGITS:
        return False
    return hmac.compare_digest(stored_hash, hash_code(challenge_id, phone, code))


def new_telegram_token() -> str:
    return secrets.token_urlsafe(24)  # 32 URL-safe characters, 192 bits


def hash_token(token: str) -> str:
    return _hmac("tg", token)
