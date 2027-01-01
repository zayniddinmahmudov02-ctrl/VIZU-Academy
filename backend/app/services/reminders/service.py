"""What a student does with reminders (own data only) and how one message reaches the student's browsers."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.lesson import Lesson
from app.models.lms import StudentCompetencyProgress
from app.models.reminder import PushSubscription, ReminderSetting
from app.models.student_progress import StudentProgress
from app.services.reminders import slots, texts, webpush

MAX_SUBSCRIPTIONS = 8
TEST_PAUSE = timedelta(seconds=10)
# an app that has not synced for this long (uninstalled, never opened) no longer mutes Android browsers
APP_ACTIVE_FOR = timedelta(days=30)
# a reminder that the phone could not receive for this long is pointless afterwards
TTL_SECONDS = 4 * 3600


def _now() -> datetime:
    return datetime.now(timezone.utc)


def configured() -> bool:
    return bool(settings.REMINDERS_ENABLED and settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def get_setting(db: Session, user_id) -> ReminderSetting | None:
    return db.scalar(select(ReminderSetting).where(ReminderSetting.user_id == user_id))


def _ensure_setting(db: Session, user_id) -> ReminderSetting:
    """The student's row, created switched OFF (only an explicit action switches reminders on)."""
    db.execute(pg_insert(ReminderSetting).values(user_id=user_id, enabled=False).on_conflict_do_nothing(index_elements=["user_id"]))
    return db.scalar(select(ReminderSetting).where(ReminderSetting.user_id == user_id))


def enabled_kinds(row: ReminderSetting) -> set[str]:
    return {kind for kind in slots.KINDS if getattr(row, f"{kind}_enabled")}


def present(db: Session, user_id) -> dict:
    row = get_setting(db, user_id)
    times = row.times if row else {}
    devices = db.scalars(select(PushSubscription.id).where(PushSubscription.user_id == user_id)).all()
    return {
        "available": configured(),
        "public_key": settings.VAPID_PUBLIC_KEY if configured() else None,
        "devices": len(devices),
        "settings": {
            "enabled": bool(row and row.enabled),
            "timezone": row.timezone if row else slots.DEFAULT_TIMEZONE,
            "kinds": {kind: (getattr(row, f"{kind}_enabled") if row else True) for kind in slots.KINDS},
            "slots": [{"key": s.key, "kind": s.kind, "time": slots.slot_time(s, times), "default": s.default} for s in slots.SLOTS],
        },
    }


def update_settings(db: Session, user_id, *, enabled: bool | None = None, tz: str | None = None,
                    kinds: dict | None = None, times: dict | None = None) -> dict:
    if tz is not None and not slots.valid_zone(tz):
        raise HTTPException(status_code=422, detail="INVALID_TIMEZONE")
    for key, value in (times or {}).items():
        if key not in slots.SLOT_KEYS or not slots.TIME_RE.match(value or ""):
            raise HTTPException(status_code=422, detail="INVALID_TIME")
    row = _ensure_setting(db, user_id)
    rescheduled = bool(enabled and not row.enabled)
    if enabled is not None:
        row.enabled = enabled
    if tz is not None and tz != row.timezone:
        row.timezone, rescheduled = tz, True
    for kind, value in (kinds or {}).items():
        if value and not getattr(row, f"{kind}_enabled"):
            rescheduled = True
        setattr(row, f"{kind}_enabled", bool(value))
    if times:
        merged = {**row.times, **times}
        if merged != row.times:
            row.times, rescheduled = merged, True
    if rescheduled:
        row.active_since = _now()
    db.commit()
    return present(db, user_id)


def save_subscription(db: Session, user_id, *, endpoint: str, p256dh: str, auth: str, user_agent: str,
                      user_action: bool, tz: str | None = None) -> dict:
    """`user_action`: the student pressed "switch on" here. False = the page only refreshes a subscription it already has."""
    if not configured():
        raise HTTPException(status_code=503, detail="REMINDERS_UNAVAILABLE")
    if not webpush.endpoint_allowed(endpoint) or not webpush.keys_valid(p256dh, auth):
        raise HTTPException(status_code=422, detail="INVALID_SUBSCRIPTION")
    # the same browser used by another account moves to the account that is signed in now
    values = {"user_id": user_id, "p256dh": p256dh, "auth": auth, "user_agent": (user_agent or "")[:300], "failures": 0}
    db.execute(pg_insert(PushSubscription).values(endpoint=endpoint, **values)
               .on_conflict_do_update(index_elements=["endpoint"], set_={**values, "updated_at": _now()}))
    extra = db.scalars(select(PushSubscription.id).where(PushSubscription.user_id == user_id)
                       .order_by(PushSubscription.updated_at.desc(), PushSubscription.id).offset(MAX_SUBSCRIPTIONS)).all()
    if extra:
        db.execute(delete(PushSubscription).where(PushSubscription.id.in_(extra)))
    if user_action:
        row = _ensure_setting(db, user_id)
        if not row.enabled:
            row.enabled, row.active_since = True, _now()
        if tz and slots.valid_zone(tz):
            row.timezone = tz
        if "Android" in (user_agent or ""):
            row.app_synced_at = None  # asked for reminders in this Android browser on purpose
    db.commit()
    return present(db, user_id)


def delete_subscription(db: Session, user_id, endpoint: str) -> None:
    db.execute(delete(PushSubscription).where(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint))
    db.commit()


# ---------------------------------------------------------------- delivery

def targets(db: Session, row: ReminderSetting | None, user_id, now: datetime) -> list[PushSubscription]:
    found = db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)).all()
    if row and row.app_synced_at and now - row.app_synced_at < APP_ACTIVE_FOR:
        # the Android app shows the same reminders on that phone: one of the two is enough
        found = [s for s in found if "Android" not in s.user_agent]
    return list(found)


def post_all(jobs: list[tuple[PushSubscription, dict, str | None]], *, ttl: int = TTL_SECONDS, urgency: str = "normal") -> list[int]:
    """One HTTP status per (subscription, message, topic); the requests run side by side, the database is not touched."""
    plain = [(s.endpoint, s.p256dh, s.auth, message, topic) for s, message, topic in jobs]

    def one(job) -> int:
        endpoint, p256dh, auth, message, topic = job
        return webpush.send(endpoint, p256dh, auth, message, public_key=settings.VAPID_PUBLIC_KEY,
                            private_key=settings.VAPID_PRIVATE_KEY, subject=settings.VAPID_SUBJECT, ttl=ttl, topic=topic, urgency=urgency)

    if not plain:
        return []
    with ThreadPoolExecutor(max_workers=16) as pool:
        return list(pool.map(one, plain))


def record_result(db: Session, subscription_id, status: int) -> bool:
    """404 / 410 = the browser dropped the subscription: it is removed. True when the message was accepted."""
    if status in (404, 410):
        db.execute(delete(PushSubscription).where(PushSubscription.id == subscription_id))
        return False
    ok = 200 <= status < 300
    change = {"last_success_at": _now(), "failures": 0} if ok else {"failures": PushSubscription.failures + 1}
    db.execute(update(PushSubscription).where(PushSubscription.id == subscription_id).values(**change))
    return ok


def send_test(db: Session, user_id, endpoint: str | None = None) -> dict:
    if not configured():
        raise HTTPException(status_code=503, detail="REMINDERS_UNAVAILABLE")
    row = _ensure_setting(db, user_id)
    now = _now()
    if row.last_test_at and now - row.last_test_at < TEST_PAUSE:
        raise HTTPException(status_code=429, detail="TOO_MANY_REQUESTS")
    query = select(PushSubscription).where(PushSubscription.user_id == user_id)
    if endpoint:
        query = query.where(PushSubscription.endpoint == endpoint)
    found = list(db.scalars(query).all())
    if not found:
        raise HTTPException(status_code=409, detail="NO_DEVICE")
    row.last_test_at = now
    jobs = [(s, texts.test_payload(), "reminder-test") for s in found]
    ids = [s.id for s in found]
    statuses = post_all(jobs)
    sent = sum(record_result(db, sid, status) for sid, status in zip(ids, statuses))
    db.commit()
    return {"sent": sent, "failed": len(ids) - sent}


# ---------------------------------------------------------------- the Android app

def app_sync(db: Session, user_id, *, permission: bool) -> dict:
    """The plan the app schedules on the phone. While it can show notifications, Android browsers get none (no doubles)."""
    row = get_setting(db, user_id)
    on = bool(row and row.enabled)
    if row:
        row.app_synced_at = _now() if permission and on else None
        db.commit()
    times = row.times if row else {}
    kinds = enabled_kinds(row) if row else set(slots.KINDS)
    data = texts.load()
    return {
        "enabled": on,
        "timezone": row.timezone if row else slots.DEFAULT_TIMEZONE,
        "slots": [{"key": s.key, "kind": s.kind, "time": slots.slot_time(s, times), "url": slots.URLS[s.kind]}
                  for s in slots.SLOTS if s.kind in kinds],
        "texts": {kind: data[kind] for kind in slots.KINDS},
        "test": data["test"],
    }


# ---------------------------------------------------------------- where a "Kurs" reminder leads

def resume_path(db: Session, user_id: UUID) -> str:
    """The lesson the student stopped at: the newest sheet they opened or worked on; a finished one leads to the next lesson."""
    lesson_id = db.scalar(
        select(StudentCompetencyProgress.lesson_id)
        .where(StudentCompetencyProgress.user_id == user_id, StudentCompetencyProgress.last_activity_at.is_not(None))
        .order_by(StudentCompetencyProgress.last_activity_at.desc()).limit(1)
    ) or db.scalar(
        select(StudentProgress.lesson_id).where(StudentProgress.user_id == user_id)
        .order_by(StudentProgress.updated_at.desc()).limit(1)
    )
    lesson = db.get(Lesson, lesson_id) if lesson_id else None
    if lesson is None or not lesson.is_published:
        return "/kurse"
    done = db.scalar(select(StudentProgress.lesson_completed)
                     .where(StudentProgress.user_id == user_id, StudentProgress.lesson_id == lesson.id))
    if done:
        following = db.scalar(select(Lesson.id).where(Lesson.module_id == lesson.module_id, Lesson.number > lesson.number,
                                                      Lesson.is_published.is_(True)).order_by(Lesson.number).limit(1))
        return f"/weg/{following}" if following else "/kurse"
    return f"/weg/{lesson.id}"
