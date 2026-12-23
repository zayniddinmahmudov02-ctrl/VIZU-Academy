from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class AiTeacherVoiceUsage(BaseModel):
    """Conversation time a student has used with VIZU-Teacher (voice chat) on one Asia/Tashkent calendar day.
    One row per student and day. `seconds_used` counts the student's recorded speech plus the teacher's spoken answer of every successful turn and is
    changed only by a single INSERT ... ON CONFLICT DO UPDATE (capped at the daily limit), so parallel requests cannot lose or exceed it
    (services/ai_teacher/voice_chat.py). No audio and no transcripts are stored."""

    __tablename__ = "ai_teacher_voice_usage"
    __table_args__ = (
        UniqueConstraint("user_id", "day", name="uq_ai_teacher_voice_usage_user_day"),
        CheckConstraint("seconds_used >= 0", name="ck_ai_teacher_voice_usage_seconds"),
        CheckConstraint("turns >= 0", name="ck_ai_teacher_voice_usage_turns"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False)
    seconds_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    turns: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
