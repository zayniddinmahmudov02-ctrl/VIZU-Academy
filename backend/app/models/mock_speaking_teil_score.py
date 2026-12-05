from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

TEIL_KEYS = ("1.1", "1.2", "2", "3")


class MockSpeakingTeilScore(BaseModel):
    """The points a teacher / Super Admin gave to ONE Teil of a Multilevel Sprechen section (owner 2026-12-05: Teil 1.1 0–5, Teil 1.2 0–5,
    Teil 2 0–5, Teil 3 0–6 → raw 0–21 → the official Speaking table → 0–75). One row per section and Teil (unique); a re-evaluation updates
    the four rows in place, the history of every evaluation stays in ai_evaluations (kind ML_SECTION, source MANUAL_OVERRIDE).

    The section keeps what it always had: `override_score` (the converted 0–75 score of this evaluation, so an AI run never replaces it),
    `score_source` MANUAL, `graded_by` / `graded_at` (evaluator and date) and `feedback` (the overall comment). Rows exist ONLY for a
    person's evaluation — an AI result keeps its per-Teil scores in its ai_evaluations row, a historical (3-task / 6-criteria) result has
    no rows at all (its per-Teil split cannot be mapped to this scheme) and is shown as "needs manual review", never as zeros.
    `evaluator_role` is the role at the time of the evaluation (TEACHER / SUPER_ADMIN)."""

    __tablename__ = "mock_speaking_teil_scores"
    __table_args__ = (
        UniqueConstraint("section_id", "teil_key", name="uq_mock_speaking_teil_scores_section_teil"),
        CheckConstraint("teil_key IN ('1.1', '1.2', '2', '3')", name="ck_mock_speaking_teil_scores_key"),
        CheckConstraint("max_points > 0 AND points >= 0 AND points <= max_points", name="ck_mock_speaking_teil_scores_range"),
    )

    section_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("mock_attempt_sections.id", ondelete="CASCADE"), nullable=False)
    teil_key: Mapped[str] = mapped_column(String(3), nullable=False)
    points: Mapped[float] = mapped_column(Numeric(3, 1, asdecimal=False), nullable=False)
    max_points: Mapped[float] = mapped_column(Numeric(3, 1, asdecimal=False), nullable=False)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluator_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    evaluator_role: Mapped[str | None] = mapped_column(String(20), nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
