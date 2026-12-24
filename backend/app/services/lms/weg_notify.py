"""Teacher notification of the Mein-Weg lesson view: a student sent a Schreiben / Sprechen answer or the lesson result.

Who is told: the teachers of the student's active study groups (`study_groups.teacher_id`); a student without a group tells the SUPER_ADMINs.
Channels: an in-app notification in the same transaction (teacher panel bell) and, when `TEACHER_NOTIFY_BOT_TOKEN` is set in the environment,
a Telegram message to the teachers' linked accounts (`users.telegram_id`) and to `TEACHER_NOTIFY_CHAT_IDS`. Telegram is best effort: a failure is
logged by class only (the exception text can carry the token) and never breaks the request. The same message is not repeated within 5 minutes."""

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.lesson import Lesson
from app.models.notification import Notification
from app.models.study_group import MEMBER_ACTIVE, GROUP_ACTIVE, StudyGroup, StudyGroupMember
from app.models.user import User
from app.services.teacher_market.common import notify, super_admin_ids

logger = logging.getLogger(__name__)

KINDS = {"schreiben": "Schreiben", "sprechen": "Sprechen", "result": "Natijalar"}
_REPEAT_WINDOW = timedelta(minutes=5)


def teacher_ids(db: Session, student_id: UUID) -> list:
    ids = list(db.scalars(
        select(StudyGroup.teacher_id).join(StudyGroupMember, StudyGroupMember.group_id == StudyGroup.id).where(
            StudyGroupMember.user_id == student_id, StudyGroupMember.status == MEMBER_ACTIVE, StudyGroup.status == GROUP_ACTIVE
        ).distinct()
    ))
    return ids or super_admin_ids(db)


def _telegram(chat_ids: list[int], text: str) -> int:
    token = (settings.TEACHER_NOTIFY_BOT_TOKEN or "").strip()
    if not token or not chat_ids:
        return 0
    sent = 0
    for chat_id in chat_ids:
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": text[:3500]}, timeout=(3, 5))
            sent += 1
        except Exception as exc:
            logger.warning("teacher telegram message failed: %s", type(exc).__name__)
    return sent


def _extra_chat_ids() -> list[int]:
    out = []
    for part in (settings.TEACHER_NOTIFY_CHAT_IDS or "").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.append(int(part))
    return out


def notify_teachers(db: Session, student: User, lesson: Lesson, level: str | None, kind: str, detail: str | None = None) -> dict:
    """Creates the notifications (current transaction, the caller commits) and sends Telegram. Returns counts only."""
    label = KINDS[kind]
    title = f"Mein Weg · {label}"
    name = " ".join(p for p in (student.first_name, getattr(student, "last_name", None)) if p) or student.username
    message = f"{name} · {level or ''} {lesson.number}-dars «{lesson.title}»: {label}".replace("  ", " ")
    if detail:
        message += f"\n{detail.strip()[:600]}"
    link = {"schreiben": "/teacher/schreiben", "sprechen": "/teacher/sprechen"}.get(kind, "/teacher/students")
    since = datetime.now(timezone.utc) - _REPEAT_WINDOW
    ids = teacher_ids(db, student.id)
    created = 0
    chat_ids = list(_extra_chat_ids())
    for tid in ids:
        if db.scalar(select(Notification.id).where(Notification.user_id == tid, Notification.title == title, Notification.message == message[:2000],
                                                   Notification.created_at > since).limit(1)):
            continue
        notify(db, tid, title, message, link)
        created += 1
        tg = db.scalar(select(User.telegram_id).where(User.id == tid))
        if tg:
            chat_ids.append(int(tg))
    telegram = _telegram(sorted(set(chat_ids)), f"{title}\n{message}") if created else 0
    return {"teachers": created, "telegram": telegram}
