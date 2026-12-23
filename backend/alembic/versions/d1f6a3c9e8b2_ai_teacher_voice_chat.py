"""VIZU-Teacher voice chat: daily conversation time per student.

Additive only: one new table `ai_teacher_voice_usage` (one row per student and Asia/Tashkent day: `seconds_used`, `turns`; unique user + day,
CHECK >= 0). Nothing existing is touched. Downgrade drops the table (only the daily counters are lost): take a backup first.

Revision ID: d1f6a3c9e8b2
Revises: e8c4a1f7b3d6
Create Date: 2026-12-23
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d1f6a3c9e8b2"
down_revision = "e8c4a1f7b3d6"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "ai_teacher_voice_usage",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("seconds_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("turns", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("user_id", "day", name="uq_ai_teacher_voice_usage_user_day"),
        sa.CheckConstraint("seconds_used >= 0", name="ck_ai_teacher_voice_usage_seconds"),
        sa.CheckConstraint("turns >= 0", name="ck_ai_teacher_voice_usage_turns"),
    )
    op.create_index("ix_ai_teacher_voice_usage_user_id", "ai_teacher_voice_usage", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_ai_teacher_voice_usage_user_id", table_name="ai_teacher_voice_usage")
    op.drop_table("ai_teacher_voice_usage")
