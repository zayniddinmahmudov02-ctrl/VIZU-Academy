"""Group invite links (2026-12-26, owner: they replace the 8-character join codes).

The link is /group-invite/<token>. token = HMAC-SHA256(SECRET_KEY, "group-invite:v1:<row id>"): unguessable, the teacher can
copy it again at any time, and only its SHA-256 is stored (table study_group_join_codes, built for the former codes — no token
matches an old code row, so the old codes stopped working). A group has one current link; a new one revokes the previous one.
Wrong tokens are rate limited per user and per IP (database-backed, shared by all workers — the login limiter's table)."""

import base64
import hashlib
import hmac
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.auth_rate_limit_event import AuthRateLimitEvent
from app.models.study_group import CODE_ACTIVE, CODE_PAUSED, CODE_REVOKED, StudyGroup, StudyGroupJoinCode
from app.services.auth.rate_limit import RateLimited, _check, ip_key
from app.services.study_groups.access import now

PATH_PREFIX = "/group-invite/"
MAX_TOKEN_LENGTH = 128
ACTION_JOIN_FAILED = "group_join_failed"
JOIN_WINDOW = timedelta(minutes=15)
MAX_FAILED_JOINS_PER_USER = 10
MAX_FAILED_JOINS_PER_IP = 30


def token_for(link_id) -> str:
    mac = hmac.new(settings.SECRET_KEY.encode(), f"group-invite:v1:{link_id}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).rstrip(b"=").decode()


def token_hash(token: str) -> str:
    return hashlib.sha256((token or "").encode()).hexdigest()


def is_link(row: StudyGroupJoinCode) -> bool:
    """False for a row of the former join codes."""
    return row.code_hash == token_hash(token_for(row.id))


def user_key(user_id) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"user:{user_id}".encode(), hashlib.sha256).hexdigest()


def current(db: Session, group_id) -> StudyGroupJoinCode | None:
    row = db.scalar(select(StudyGroupJoinCode).where(StudyGroupJoinCode.group_id == group_id,
                                                     StudyGroupJoinCode.status != CODE_REVOKED)
                    .order_by(StudyGroupJoinCode.created_at.desc()).limit(1))
    return row if row is not None and is_link(row) else None


def revoke_all(db: Session, group_id) -> None:
    db.execute(update(StudyGroupJoinCode).where(StudyGroupJoinCode.group_id == group_id, StudyGroupJoinCode.status != CODE_REVOKED)
               .values(status=CODE_REVOKED, revoked_at=now()))


def create(db: Session, group: StudyGroup, actor_id, expires_at=None, max_uses: int | None = None) -> str:
    """Revokes the previous link and returns the new link's token."""
    revoke_all(db, group.id)
    link_id = uuid4()
    token = token_for(link_id)
    db.add(StudyGroupJoinCode(id=link_id, group_id=group.id, code_hash=token_hash(token), status=CODE_ACTIVE, expires_at=expires_at,
                              max_uses=max_uses, created_by=actor_id))
    db.flush()
    return token


def describe(link: StudyGroupJoinCode | None) -> dict | None:
    """For group managers only: the path carries the token."""
    if link is None:
        return None
    expired = link.expires_at is not None and link.expires_at <= now()
    used_up = link.max_uses is not None and link.use_count >= link.max_uses
    return {"status": link.status, "expires_at": link.expires_at, "max_uses": link.max_uses, "use_count": link.use_count,
            "created_at": link.created_at, "usable": link.status == CODE_ACTIVE and not expired and not used_up,
            "expired": expired, "used_up": used_up, "path": PATH_PREFIX + token_for(link.id)}


def check_rate(db: Session, user_id, ip: str | None) -> None:
    try:
        _check(db, ACTION_JOIN_FAILED, AuthRateLimitEvent.email_hash, user_key(user_id), MAX_FAILED_JOINS_PER_USER, JOIN_WINDOW)
        _check(db, ACTION_JOIN_FAILED, AuthRateLimitEvent.ip_hash, ip_key(ip), MAX_FAILED_JOINS_PER_IP, JOIN_WINDOW)
    except RateLimited as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="too_many_attempts",
                            headers={"Retry-After": str(exc.retry_after)})


def record_failure(db: Session, user_id, ip: str | None) -> None:
    db.add(AuthRateLimitEvent(action=ACTION_JOIN_FAILED, email_hash=user_key(user_id), ip_hash=ip_key(ip)))
    db.commit()


def lookup(db: Session, token: str) -> StudyGroupJoinCode | None:
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    return db.scalar(select(StudyGroupJoinCode).where(StudyGroupJoinCode.code_hash == token_hash(token)))


def set_state(link: StudyGroupJoinCode, paused: bool | None = None, expires_at=..., max_uses=...) -> None:
    if paused is not None and link.status != CODE_REVOKED:
        link.status = CODE_PAUSED if paused else CODE_ACTIVE
    if expires_at is not ...:
        link.expires_at = expires_at
    if max_uses is not ...:
        link.max_uses = max_uses
