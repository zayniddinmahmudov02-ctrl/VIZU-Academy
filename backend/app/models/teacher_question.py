from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

STATUS_PENDING = "PENDING"
STATUS_IN_REVIEW = "IN_REVIEW"
STATUS_ANSWERED = "ANSWERED"
STATUS_CLOSED = "CLOSED"
STATUSES = (STATUS_PENDING, STATUS_IN_REVIEW, STATUS_ANSWERED, STATUS_CLOSED)
CATEGORIES = ("GRAMMATIK", "WORTSCHATZ", "SCHREIBEN", "SPRECHEN", "LESEN", "HOEREN", "PRUEFUNGSVORBEREITUNG", "SONSTIGES")
LEVELS = ("A1", "A2", "B1", "B2", "C1")
AUTHOR_STUDENT = "STUDENT"
AUTHOR_TEACHER = "TEACHER"


class TeacherQuestion(BaseModel):
    """"Ustozga Savol": a question of a student to the real teachers (services/teacher_questions/service.py). At most 5 new questions per
    student and Asia/Tashkent day; the question is stored even while no teacher has answered. `assigned_teacher_id` is set by the Super Admin
    or by the teacher who takes the question; an unassigned question is visible to every teacher."""

    __tablename__ = "teacher_questions"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','IN_REVIEW','ANSWERED','CLOSED')", name="ck_teacher_questions_status"),
        CheckConstraint("level IN ('A1','A2','B1','B2','C1')", name="ck_teacher_questions_level"),
        Index("ix_teacher_questions_student_created", "student_id", "created_at"),
        Index("ix_teacher_questions_status_created", "status", "created_at"),
        Index("ix_teacher_questions_student_hash", "student_id", "content_hash"),
    )

    student_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    assigned_teacher_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(String(2), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default=STATUS_PENDING, server_default=STATUS_PENDING)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    attachment_path: Mapped[str | None] = mapped_column(String(255), nullable=True)  # random name under protected storage, never returned
    attachment_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    attachment_mime: Mapped[str | None] = mapped_column(String(60), nullable=True)
    first_answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reply_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    student = relationship("User", foreign_keys=[student_id])
    assigned_teacher = relationship("User", foreign_keys=[assigned_teacher_id])
    replies = relationship("TeacherQuestionReply", back_populates="question", cascade="all, delete-orphan",
                           order_by="TeacherQuestionReply.created_at")


class TeacherQuestionReply(BaseModel):
    """One message in a question thread: the teacher's answer / explanation, or the student's follow-up while the question is open."""

    __tablename__ = "teacher_question_replies"
    __table_args__ = (
        CheckConstraint("author_role IN ('STUDENT','TEACHER')", name="ck_teacher_question_replies_role"),
        Index("ix_teacher_question_replies_question_created", "question_id", "created_at"),
    )

    question_id: Mapped[str] = mapped_column(ForeignKey("teacher_questions.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    author_role: Mapped[str] = mapped_column(String(8), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    question = relationship("TeacherQuestion", back_populates="replies")
    author = relationship("User", foreign_keys=[author_id])
