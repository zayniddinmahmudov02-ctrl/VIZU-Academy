from sqlalchemy import Boolean, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

TYPE_INFORMATION = "information"
TYPE_UPDATE = "update"
TYPE_EXAM = "exam"
TYPE_COURSE = "course"
TYPE_SYSTEM = "system"
# server-created only (Battle rank-up); not offered for admin broadcasts
TYPE_BATTLE = "battle"
ALL_NOTIFICATION_TYPES = {
    TYPE_INFORMATION,
    TYPE_UPDATE,
    TYPE_EXAM,
    TYPE_COURSE,
    TYPE_SYSTEM,
}


class Notification(BaseModel):

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_unread", "user_id", "is_read"),)

    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(
        String(20), default=TYPE_INFORMATION, server_default=TYPE_INFORMATION, nullable=False
    )
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    audio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # in-app page this notification leads to (set by server code only, e.g. "/ustozga-savol/<question id>")
    link_path: Mapped[str | None] = mapped_column(String(300), nullable=True)

    user = relationship("User")
