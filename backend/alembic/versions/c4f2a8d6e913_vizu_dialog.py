"""VIZU Dialog: AI voice conversations with VIZU-Bot (A1 first, A2..C1 ready).

Additive only: seven new tables (`dialog_topics`, `dialog_turns`, `dialog_sessions`, `dialog_attempts`, `dialog_pronunciation_assessments`, `dialog_progress`,
`dialog_settings`); no existing table or column is touched. The five A1 topics are NOT inserted here: `app/scripts/dialog_seed.py` (plan / apply --confirm) creates them.
Downgrade drops the seven tables (all dialog history is lost; only for a local reset).

Revision ID: c4f2a8d6e913
Revises: a3d8f5b2c7e1
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c4f2a8d6e913"
down_revision = "a3d8f5b2c7e1"
branch_labels = None
depends_on = None


def _base() -> list:
    return [
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "dialog_topics",
        *_base(),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("level", sa.String(2), nullable=False, server_default="A1"),
        sa.Column("title_de", sa.String(120), nullable=False),
        sa.Column("title_uz", sa.String(120), nullable=False),
        sa.Column("description_de", sa.String(400), nullable=True),
        sa.Column("description_uz", sa.String(400), nullable=True),
        sa.Column("scene_key", sa.String(30), nullable=False, server_default="intro"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("status", sa.String(10), nullable=False, server_default="draft"),
        sa.Column("pron_config", postgresql.JSONB(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("slug", name="uq_dialog_topics_slug"),
        sa.CheckConstraint("level IN ('A1','A2','B1','B2','C1')", name="ck_dialog_topics_level"),
        sa.CheckConstraint("status IN ('draft','published')", name="ck_dialog_topics_status"),
    )
    op.create_index("ix_dialog_topics_status", "dialog_topics", ["status", "level", "sort_order"])

    op.create_table(
        "dialog_turns",
        *_base(),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(8), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("text_de", sa.Text(), nullable=False),
        sa.Column("text_uz", sa.Text(), nullable=False),
        sa.Column("intent", sa.String(30), nullable=True),
        sa.Column("slot", sa.String(30), nullable=True),
        sa.Column("accepted", postgresql.JSONB(), nullable=True),
        sa.Column("pron", postgresql.JSONB(), nullable=True),
        sa.Column("hint_de", sa.String(300), nullable=True),
        sa.Column("hint_uz", sa.String(300), nullable=True),
        sa.Column("vocab", postgresql.JSONB(), nullable=True),
        sa.Column("next_position", sa.Integer(), nullable=True),
        sa.UniqueConstraint("topic_id", "position", name="uq_dialog_turns_topic_position"),
        sa.CheckConstraint("speaker IN ('bot','student')", name="ck_dialog_turns_speaker"),
        sa.CheckConstraint("kind IN ('say','repeat','answer')", name="ck_dialog_turns_kind"),
        sa.CheckConstraint("position >= 1", name="ck_dialog_turns_position"),
    )
    op.create_index("ix_dialog_turns_topic", "dialog_turns", ["topic_id", "position"])

    op.create_table(
        "dialog_sessions",
        *_base(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="active"),
        sa.Column("position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("state", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("student_turns", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("turns_done", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("first_try", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retries", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("assisted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("typed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("pronunciation_avg", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("report", postgresql.JSONB(), nullable=True),
        sa.CheckConstraint("status IN ('active','completed','abandoned')", name="ck_dialog_sessions_status"),
    )
    op.create_index("ix_dialog_sessions_user", "dialog_sessions", ["user_id", "topic_id", "status"])
    op.create_index("uq_dialog_sessions_one_active", "dialog_sessions", ["user_id", "topic_id"], unique=True, postgresql_where=sa.text("status = 'active'"))

    op.create_table(
        "dialog_attempts",
        *_base(),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("turn_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_turns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("attempt_no", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("input_mode", sa.String(5), nullable=False, server_default="voice"),
        sa.Column("transcript", sa.Text(), nullable=False, server_default=""),
        sa.Column("stt_provider", sa.String(60), nullable=True),
        sa.Column("stt_confidence", sa.Numeric(4, 3), nullable=True),
        sa.Column("outcome", sa.String(24), nullable=False),
        sa.Column("accepted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("accuracy", sa.Integer(), nullable=True),
        sa.Column("pron_score", sa.Integer(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.UniqueConstraint("session_id", "request_id", name="uq_dialog_attempts_request"),
        sa.CheckConstraint("input_mode IN ('voice','text')", name="ck_dialog_attempts_mode"),
    )
    op.create_index("ix_dialog_attempts_session", "dialog_attempts", ["session_id", "position", "attempt_no"])
    op.create_index("ix_dialog_attempts_day", "dialog_attempts", ["created_at"])

    op.create_table(
        "dialog_pronunciation_assessments",
        *_base(),
        sa.Column("attempt_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_attempts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("basis", sa.String(20), nullable=False),
        sa.Column("phoneme_level", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("word_accuracy", sa.Integer(), nullable=True),
        sa.Column("accuracy", sa.Integer(), nullable=True),
        sa.Column("fluency", sa.Integer(), nullable=True),
        sa.Column("completeness", sa.Integer(), nullable=True),
        sa.Column("prosody", sa.Integer(), nullable=True),
        sa.Column("words", postgresql.JSONB(), nullable=True),
        sa.Column("issues", postgresql.JSONB(), nullable=True),
        sa.UniqueConstraint("attempt_id", name="uq_dialog_pron_attempt"),
    )

    op.create_table(
        "dialog_progress",
        *_base(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("completions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("best_score", sa.Integer(), nullable=True),
        sa.Column("last_score", sa.Integer(), nullable=True),
        sa.Column("best_pronunciation", sa.Integer(), nullable=True),
        sa.Column("last_position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retries_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("first_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.UniqueConstraint("user_id", "topic_id", name="uq_dialog_progress_user_topic"),
    )

    op.create_table(
        "dialog_settings",
        *_base(),
        sa.Column("key", sa.String(60), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("key", name="uq_dialog_settings_key"),
    )


def downgrade() -> None:
    for table in ("dialog_settings", "dialog_progress", "dialog_pronunciation_assessments", "dialog_attempts", "dialog_sessions", "dialog_turns", "dialog_topics"):
        op.drop_table(table)
