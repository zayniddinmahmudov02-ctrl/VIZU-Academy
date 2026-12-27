"""Daily study reminders (push notifications).

`PushSubscription` = one browser that asked for Web Push; `ReminderSetting` = one student's switches and times; `ReminderSend` =
the journal of reminders: its unique key (user, local date, slot) is what keeps one reminder from going out twice."""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PushSubscription(BaseModel):
    __tablename__ = "push_subscriptions"
    __table_args__ = (
        UniqueConstraint("endpoint", name="uq_push_subscriptions_endpoint"),
        Index("ix_push_subscriptions_user_id", "user_id"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # a capability URL of the browser's push service: never logged, never returned to a client
    endpoint: Mapped[str] = mapped_column(Text, nullable=False)
    p256dh: Mapped[str] = mapped_column(String(200), nullable=False)
    auth: Mapped[str] = mapped_column(String(64), nullable=False)
    user_agent: Mapped[str] = mapped_column(String(300), nullable=False, default="", server_default="")
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class ReminderSetting(BaseModel):
    __tablename__ = "reminder_settings"
    __table_args__ = (UniqueConstraint("user_id", name="uq_reminder_settings_user_id"),)

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Tashkent", server_default="Asia/Tashkent")
    kurs_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    wortschatz_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    media_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    # only the changed times: {"kurs_1": "08:30", ...}; the rest are the defaults of services/reminders/slots.py
    times: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    # a slot earlier than this (switched on / time changed after it) is not sent afterwards
    active_since: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    # the Android app schedules the reminders itself; while it does, Android browsers of the same student get no Web Push
    app_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReminderSend(BaseModel):
    __tablename__ = "reminder_sends"
    __table_args__ = (
        UniqueConstraint("user_id", "local_date", "slot", name="uq_reminder_sends_user_date_slot"),
        Index("ix_reminder_sends_user_kind", "user_id", "kind", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    slot: Mapped[str] = mapped_column(String(32), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    message_index: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    delivered: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
