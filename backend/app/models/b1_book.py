"""B1 book-page lessons: what a student has typed / ticked into the cells of one lesson (cell id -> value) and when each closed section was
handed in. One row per (user, lesson). Writing / speaking hand-ins are NOT stored here: they use the existing StudentWriting / StudentSpeaking
tables (teacher panel, notifications, 100-point result); this table holds the closed questions (Lesen / Hören), the Wortschatz tick and the notes."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class B1BookAnswers(BaseModel):
    __tablename__ = "b1_book_answers"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_b1_book_answers_user_lesson"),)

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    answers: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    # section ("lesen" | "hoeren") -> ISO time of the hand-in; a handed-in section is locked
    submitted: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
