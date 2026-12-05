from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

ROLE_USER = "user"
ROLE_ASSISTANT = "assistant"


class AiTeacherUsage(BaseModel):
    """Questions a student has asked the AI Teacher on one Asia/Tashkent calendar day (services/ai_teacher/service.py).
    One row per student and day; the counter is changed only by a single conditional UPDATE / INSERT ... ON CONFLICT, so concurrent
    requests can never push it past the daily limit. A failed answer gives its slot back."""

    __tablename__ = "ai_teacher_usage"
    __table_args__ = (
        UniqueConstraint("user_id", "day", name="uq_ai_teacher_usage_user_day"),
        CheckConstraint("used >= 0", name="ck_ai_teacher_usage_used"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False)
    used: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class AiTeacherMessage(BaseModel):
    """One message of the student's own AI Teacher conversation (only the owner can read or clear it)."""

    __tablename__ = "ai_teacher_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user','assistant')", name="ck_ai_teacher_messages_role"),
        Index("ix_ai_teacher_messages_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str | None] = mapped_column(String(2), nullable=True)
