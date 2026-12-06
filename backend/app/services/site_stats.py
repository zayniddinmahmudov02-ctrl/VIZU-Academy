"""Compact site statistics for the panel at the top of the student site (owner 2026-12-05): "Abonnenten" and "Jetzt online".

* subscribers = registered learner accounts that are in good standing: role STUDENT, active, not banned, not suspended right now. The platform has
  no separate free "subscribe" step (registration is the sign-up; paid course access is a different thing, `subscription_orders`), so this is the
  number of registered learners — deleted / blocked / suspended accounts are not counted, and an account is one row (unique e-mail / username).
* online = distinct STUDENT accounts with a heartbeat in the last ONLINE_WINDOW (2 minutes). The heartbeat already exists (services/activity/
  tracker.py: a visible, really used tab sends one every ~30 s; every tab of a student shares ONE open session, so tabs never count twice) — this
  module only READS `student_sessions`, it adds no write per request and needs no second tracker. Anonymous visitors and bots have no account and
  no heartbeat, so they are never counted; an idle or hidden tab stops sending and drops out after the window.
* Shown number (owner 2026-12-06, motivation): `snapshot()["online"]` = the real count + `settings.SITE_STATS_ONLINE_BASE` (50), so the site always shows 50+ and
  grows with every real student; `online()` stays the real count.
* The numbers are aggregates only (no names, no ids). One query pair is cached in the process for CACHE_SECONDS, so many open tabs polling every
  30 s cost the database one read every few seconds at most."""

import threading
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security.roles import UserRole
from app.models.student_activity import StudentSession
from app.models.user import User

ONLINE_WINDOW = timedelta(seconds=120)
CACHE_SECONDS = 10

_lock = threading.Lock()
_cache: dict = {"at": 0.0, "value": None}


def _in_good_standing(now_naive: datetime):
    return (User.role == UserRole.STUDENT, User.is_active.is_(True), User.is_banned.is_(False),
            or_(User.suspended_until.is_(None), User.suspended_until <= now_naive))


def subscribers(db: Session) -> int:
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    return int(db.scalar(select(func.count()).select_from(User).where(*_in_good_standing(now_naive))) or 0)


def online(db: Session) -> int:
    now = datetime.now(timezone.utc)
    return int(db.scalar(select(func.count(func.distinct(StudentSession.user_id))).join(User, User.id == StudentSession.user_id)
                         .where(StudentSession.ended_at.is_(None), StudentSession.last_seen_at >= now - ONLINE_WINDOW,
                                *_in_good_standing(now.replace(tzinfo=None)))) or 0)


def snapshot(db: Session) -> dict:
    with _lock:
        if _cache["value"] is not None and time.monotonic() - _cache["at"] < CACHE_SECONDS:
            return _cache["value"]
    value = {"subscribers": subscribers(db), "online": online(db) + max(int(settings.SITE_STATS_ONLINE_BASE), 0), "online_window_seconds": int(ONLINE_WINDOW.total_seconds()),
             "as_of": datetime.now(timezone.utc).isoformat()}
    with _lock:
        _cache["value"], _cache["at"] = value, time.monotonic()
    return value


def reset_cache() -> None:
    with _lock:
        _cache["value"], _cache["at"] = None, 0.0
