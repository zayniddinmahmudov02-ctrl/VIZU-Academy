"""Lesson feedback: the student's closing note (stars + text) of a lesson, "send to teacher" (Mein-Weg lesson view).

New table `lesson_feedback` only; nothing existing is changed. Downgrade drops the table (it holds only these notes).

Revision ID: a9c4e7d2b6f1
Revises: e5b7c9d1f3a2
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a9c4e7d2b6f1"
down_revision = "e5b7c9d1f3a2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("stars", sa.Integer(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("stars IS NULL OR (stars >= 1 AND stars <= 5)", name="ck_lesson_feedback_stars"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "lesson_id", name="uq_lesson_feedback_user_lesson"),
    )
    op.create_index("ix_lesson_feedback_user_id", "lesson_feedback", ["user_id"])
    op.create_index("ix_lesson_feedback_lesson_id", "lesson_feedback", ["lesson_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_feedback_lesson_id", table_name="lesson_feedback")
    op.drop_index("ix_lesson_feedback_user_id", table_name="lesson_feedback")
    op.drop_table("lesson_feedback")
