"""Delivery reports pushed by the SMS provider (Play Mobile: `<partner base url>/status`, body {"messages": [{"message-id", "channel", "status",
"status-date", "description"}]}), applied to the challenge whose `provider_reference` is that message-id.

Rules: only our own ids are accepted (prefix + length + charset); an unknown id is ignored; a result can only move forward (pending -> delivered |
failed, a final state is never overwritten), so a replayed or reordered callback changes nothing; `description` and every unknown field are
dropped; the report never touches the verification itself (a delivered SMS is not a verified phone, a failed report does not cancel a code).
Documented Play Mobile statuses: Delivered, Transmitted (handed to the operator, not yet confirmed), NotDelivered, Rejected, Failed, Expired."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.phone_verification_challenge import PhoneVerificationChallenge as Challenge
from app.services.verification import rate_limiter
from app.services.verification.providers.playmobile import MESSAGE_ID_PREFIX

MAX_REPORTS = 200
_ID_RE = re.compile(rf"^{MESSAGE_ID_PREFIX}[0-9a-f]{{32}}$")
_STATUS_MAP = {"delivered": "delivered", "transmitted": "pending", "notdelivered": "failed", "rejected": "failed", "failed": "failed", "expired": "failed"}
_FINAL = ("delivered", "failed")


def normalize_status(raw: object) -> str | None:
    """Play Mobile status text -> pending | delivered | failed, or None when it is not one of the documented values."""
    return _STATUS_MAP.get(str(raw or "").strip().lower().replace("_", "").replace(" ", ""))


def apply_reports(db: Session, items: object) -> dict:
    """Applies a callback body's `messages` list. Returns counts only; never raises on a bad item (it is skipped)."""
    if not isinstance(items, list):
        return {"received": 0, "applied": 0, "ignored": 0}
    items = items[:MAX_REPORTS]
    applied = ignored = 0
    for item in items:
        mid = item.get("message-id") if isinstance(item, dict) else None
        state = normalize_status(item.get("status")) if isinstance(item, dict) else None
        if not isinstance(mid, str) or not _ID_RE.match(mid) or state is None:
            ignored += 1
            continue
        row = db.scalar(select(Challenge).where(Challenge.channel == "sms", Challenge.provider_reference == mid).with_for_update())
        if row is None or row.delivery_status in _FINAL or row.delivery_status == state:
            ignored += 1  # unknown id, or a replay / late duplicate of a state we already hold
            continue
        row.delivery_status = state
        row.delivery_checked_at = rate_limiter.now()
        applied += 1
    db.commit()
    return {"received": len(items), "applied": applied, "ignored": ignored}
