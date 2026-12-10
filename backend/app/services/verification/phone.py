"""E.164 normalisation and masking for verification. One canonical form ("+<digits>") everywhere: users.phone_number,
users.phone_verified_number, challenges. Reuses the login normaliser so "90 123 45 67", "+998 90 123-45-67" and Telegram's
"998901234567" all become "+998901234567"."""

import re

from app.services.auth.identifier import normalize_phone

_E164 = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_e164(raw: str | None) -> str | None:
    """The E.164 form ("+" and 8-15 digits, no leading 0) or None."""
    if not raw:
        return None
    phone = normalize_phone(raw)
    if phone is None or not _E164.match(phone):
        return None
    return phone


def mask_phone(phone: str | None) -> str:
    """"+998901234567" -> "+998*******67": enough for the owner to recognise it, useless to anyone else (admin screens, audit)."""
    if not phone:
        return ""
    if len(phone) <= 7:
        return phone[:1] + "*" * (len(phone) - 1)
    return phone[:4] + "*" * (len(phone) - 6) + phone[-2:]
