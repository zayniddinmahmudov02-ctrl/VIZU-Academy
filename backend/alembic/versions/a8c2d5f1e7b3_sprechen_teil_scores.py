"""Sprechen per-Teil points (Teil 1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6 = raw 21), given by a teacher or Super Admin.

Additive only: one new table `mock_speaking_teil_scores` (one row per section and Teil: points, max, feedback, evaluator, role, time; unique
(section_id, teil_key); CHECK on the Teil key and 0 <= points <= max). No existing table or row is touched; the section score itself still lives
in mock_attempt_sections (override_score / score_source / graded_by / graded_at / feedback) and every evaluation is also an ai_evaluations row.
Historical sections get NO rows from the upgrade — their old per-task / per-criterion scores cannot be mapped to the new Teile; the controlled
script app.scripts.multilevel_speaking_teile (plan / apply) lists and handles them.

Downgrade drops the new table (only evaluations made with the new scheme are lost from it; the section scores and the ai_evaluations rows stay).

Revision ID: a8c2d5f1e7b3
Revises: f1d2e8a7c9b4
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a8c2d5f1e7b3"
down_revision = "f1d2e8a7c9b4"
branch_labels = None
depends_on = None

T = "mock_speaking_teil_scores"


def upgrade() -> None:
    op.create_table(
        T,
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("mock_attempt_sections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("teil_key", sa.String(length=3), nullable=False),
        sa.Column("points", sa.Numeric(3, 1), nullable=False),
        sa.Column("max_points", sa.Numeric(3, 1), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("evaluator_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("evaluator_role", sa.String(length=20), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("section_id", "teil_key", name="uq_mock_speaking_teil_scores_section_teil"),
        sa.CheckConstraint("teil_key IN ('1.1', '1.2', '2', '3')", name="ck_mock_speaking_teil_scores_key"),
        sa.CheckConstraint("max_points > 0 AND points >= 0 AND points <= max_points", name="ck_mock_speaking_teil_scores_range"),
    )
    op.create_index("ix_mock_speaking_teil_scores_evaluator_id", T, ["evaluator_id"])


def downgrade() -> None:
    op.drop_index("ix_mock_speaking_teil_scores_evaluator_id", table_name=T)
    op.drop_table(T)
