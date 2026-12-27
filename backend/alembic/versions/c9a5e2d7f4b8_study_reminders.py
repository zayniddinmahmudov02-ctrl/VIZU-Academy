"""Daily study reminders: push_subscriptions, reminder_settings, reminder_sends (three new tables, nothing else is touched).

Downgrade drops the three tables (the subscriptions and switches are lost; no other data depends on them).

Revision ID: c9a5e2d7f4b8
Revises: b1f7c3a9d2e5
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c9a5e2d7f4b8"
down_revision = "b1f7c3a9d2e5"
branch_labels = None
depends_on = None


def _base() -> list:
    return [
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "push_subscriptions",
        *_base(),
        sa.Column("endpoint", sa.Text(), nullable=False),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(64), nullable=False),
        sa.Column("user_agent", sa.String(300), server_default="", nullable=False),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failures", sa.Integer(), server_default="0", nullable=False),
        sa.UniqueConstraint("endpoint", name="uq_push_subscriptions_endpoint"),
    )
    op.create_index("ix_push_subscriptions_user_id", "push_subscriptions", ["user_id"])

    op.create_table(
        "reminder_settings",
        *_base(),
        sa.Column("enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("timezone", sa.String(64), server_default="Asia/Tashkent", nullable=False),
        sa.Column("kurs_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("wortschatz_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("media_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("times", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("active_since", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("app_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", name="uq_reminder_settings_user_id"),
    )

    op.create_table(
        "reminder_sends",
        *_base(),
        sa.Column("slot", sa.String(32), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("message_index", sa.SmallInteger(), nullable=False),
        sa.Column("delivered", sa.SmallInteger(), server_default="0", nullable=False),
        sa.UniqueConstraint("user_id", "local_date", "slot", name="uq_reminder_sends_user_date_slot"),
    )
    op.create_index("ix_reminder_sends_user_kind", "reminder_sends", ["user_id", "kind", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_reminder_sends_user_kind", table_name="reminder_sends")
    op.drop_table("reminder_sends")
    op.drop_table("reminder_settings")
    op.drop_index("ix_push_subscriptions_user_id", table_name="push_subscriptions")
    op.drop_table("push_subscriptions")
