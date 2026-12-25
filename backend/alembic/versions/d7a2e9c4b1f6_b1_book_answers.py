"""B1 book-page lessons: the student's answers in the cells (Lesen / Hören closed questions, Wortschatz tick, notes).

New table `b1_book_answers` only; nothing existing is changed. Downgrade drops the table (it holds only these answers).

Revision ID: d7a2e9c4b1f6
Revises: b4d8f2a6c1e9
Create Date: 2026-12-25
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d7a2e9c4b1f6"
down_revision = "b4d8f2a6c1e9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "b1_book_answers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("answers", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("submitted", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "lesson_id", name="uq_b1_book_answers_user_lesson"),
    )
    op.create_index("ix_b1_book_answers_user_id", "b1_book_answers", ["user_id"])
    op.create_index("ix_b1_book_answers_lesson_id", "b1_book_answers", ["lesson_id"])


def downgrade() -> None:
    op.drop_index("ix_b1_book_answers_lesson_id", table_name="b1_book_answers")
    op.drop_index("ix_b1_book_answers_user_id", table_name="b1_book_answers")
    op.drop_table("b1_book_answers")
