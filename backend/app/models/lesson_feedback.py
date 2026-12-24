"""A student's own closing note of a lesson ("Natijalar" sheet of the Mein-Weg lesson view): 1-5 stars and a free text for the teacher.

One row per (user, lesson), replaced in place. `sent_at` is set when the student pressed "send to teacher" (the teachers were notified then).
Only the student's own row is ever read or written."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class LessonFeedback(BaseModel):
    __tablename__ = "lesson_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_feedback_user_lesson"),
        CheckConstraint("stars IS NULL OR (stars >= 1 AND stars <= 5)", name="ck_lesson_feedback_stars"),
    )

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    stars: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
