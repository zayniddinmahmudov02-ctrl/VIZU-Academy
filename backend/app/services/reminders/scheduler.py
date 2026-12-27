"""The round that sends the reminders which are due. It runs as one job of the existing background round
(services/teacher_market/scheduler.py: every 30 s, one process at a time).

A reminder is first written to the journal (unique per student, local day and slot) and committed, and only then sent: after a
crash or in a second process it is not sent again."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, exists, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.reminder import PushSubscription, ReminderSend, ReminderSetting
from app.models.user import User
from app.services.reminders import service, slots, texts

log = logging.getLogger(__name__)
KEEP_JOURNAL = timedelta(days=90)


def _claim(db: Session, row: ReminderSetting, slot: slots.Slot, local_date) -> tuple | None:
    """(journal id, message number) when this call took the reminder, None when it went out already."""
    last = db.scalar(select(ReminderSend.message_index)
                     .where(ReminderSend.user_id == row.user_id, ReminderSend.kind == slot.kind)
                     .order_by(ReminderSend.created_at.desc(), ReminderSend.local_date.desc()).limit(1))
    index = texts.next_index(slot.kind, last, row.user_id.int)
    send_id = db.execute(
        pg_insert(ReminderSend)
        .values(user_id=row.user_id, slot=slot.key, kind=slot.kind, local_date=local_date, message_index=index)
        .on_conflict_do_nothing(constraint="uq_reminder_sends_user_date_slot")
        .returning(ReminderSend.id)
    ).scalar()
    db.commit()
    return (send_id, index) if send_id else None


def tick(db: Session, now: datetime | None = None) -> int:
    """Sends what is due now; the number of accepted messages."""
    if not service.configured():
        return 0
    now = now or datetime.now(timezone.utc)
    rows = db.scalars(
        select(ReminderSetting).join(User, User.id == ReminderSetting.user_id)
        .where(ReminderSetting.enabled.is_(True), User.is_active.is_(True), User.is_banned.is_(False),
               exists().where(PushSubscription.user_id == ReminderSetting.user_id))
    ).all()
    due = [(row, slot, day) for row in rows
           for slot, day in slots.due_slots(now, row.timezone, row.times, service.enabled_kinds(row), row.active_since)]

    jobs, owners = [], []
    for row, slot, day in due:
        claimed = _claim(db, row, slot, day)
        if not claimed:
            continue
        send_id, index = claimed
        message = texts.payload(slot.kind, index, slots.URLS[slot.kind])
        for subscription in service.targets(db, row, row.user_id, now):
            jobs.append((subscription, message, f"reminder-{slot.kind}"))
            owners.append((send_id, subscription.id))

    statuses = service.post_all(jobs)
    delivered: dict = {}
    for (send_id, subscription_id), status in zip(owners, statuses):
        if service.record_result(db, subscription_id, status):
            delivered[send_id] = delivered.get(send_id, 0) + 1
    for send_id, count in delivered.items():
        db.execute(update(ReminderSend).where(ReminderSend.id == send_id).values(delivered=count))
    if now.minute == 17:  # once an hour is plenty
        db.execute(delete(ReminderSend).where(ReminderSend.created_at < now - KEEP_JOURNAL))
    db.commit()
    return sum(delivered.values())
