"""AI Teacher (daily usage + own conversation) and "Ustozga Savol" (questions to teachers with replies).

Additive only: four new tables, nothing existing is touched.
* ai_teacher_usage: one row per student and Asia/Tashkent day with a counter `used` (unique user + day, CHECK used >= 0);
* ai_teacher_messages: the student's own conversation (role user / assistant);
* teacher_questions: title, body, level, category, status PENDING / IN_REVIEW / ANSWERED / CLOSED, optional assigned teacher, optional attachment
  (random storage name), content hash for duplicate detection;
* teacher_question_replies: the thread (teacher answers, student follow-ups).
Downgrade drops the four tables (and with them the stored questions): take a backup first.

Revision ID: c4e8f1a6d2b9
Revises: b9d3e6a2f8c4
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c4e8f1a6d2b9"
down_revision = "b9d3e6a2f8c4"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def _base():
    return [
        sa.Column("id", UUID, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "ai_teacher_usage", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("used", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("user_id", "day", name="uq_ai_teacher_usage_user_day"),
        sa.CheckConstraint("used >= 0", name="ck_ai_teacher_usage_used"),
    )
    op.create_index("ix_ai_teacher_usage_user_id", "ai_teacher_usage", ["user_id"])

    op.create_table(
        "ai_teacher_messages", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(10), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("level", sa.String(2), nullable=True),
        sa.CheckConstraint("role IN ('user','assistant')", name="ck_ai_teacher_messages_role"),
    )
    op.create_index("ix_ai_teacher_messages_user_created", "ai_teacher_messages", ["user_id", "created_at"])

    op.create_table(
        "teacher_questions", *_base(),
        sa.Column("student_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_teacher_id", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("level", sa.String(2), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="PENDING"),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("attachment_path", sa.String(255), nullable=True),
        sa.Column("attachment_name", sa.String(120), nullable=True),
        sa.Column("attachment_mime", sa.String(60), nullable=True),
        sa.Column("first_answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reply_count", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("status IN ('PENDING','IN_REVIEW','ANSWERED','CLOSED')", name="ck_teacher_questions_status"),
        sa.CheckConstraint("level IN ('A1','A2','B1','B2','C1')", name="ck_teacher_questions_level"),
    )
    op.create_index("ix_teacher_questions_assigned_teacher_id", "teacher_questions", ["assigned_teacher_id"])
    op.create_index("ix_teacher_questions_student_created", "teacher_questions", ["student_id", "created_at"])
    op.create_index("ix_teacher_questions_status_created", "teacher_questions", ["status", "created_at"])
    op.create_index("ix_teacher_questions_student_hash", "teacher_questions", ["student_id", "content_hash"])

    op.create_table(
        "teacher_question_replies", *_base(),
        sa.Column("question_id", UUID, sa.ForeignKey("teacher_questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_role", sa.String(8), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.CheckConstraint("author_role IN ('STUDENT','TEACHER')", name="ck_teacher_question_replies_role"),
    )
    op.create_index("ix_teacher_question_replies_question_created", "teacher_question_replies", ["question_id", "created_at"])


def downgrade() -> None:
    op.drop_table("teacher_question_replies")
    op.drop_table("teacher_questions")
    op.drop_table("ai_teacher_messages")
    op.drop_table("ai_teacher_usage")
