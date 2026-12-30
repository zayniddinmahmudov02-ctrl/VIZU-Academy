"""Sign-in through the Telegram bot: telegram_logins (one new table, nothing else is touched).

Downgrade drops the table (the links between Telegram accounts and site accounts are lost; the accounts themselves stay).

Revision ID: e4b7a1c9d3f5
Revises: c9a5e2d7f4b8
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e4b7a1c9d3f5"
down_revision = "c9a5e2d7f4b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "telegram_logins",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("telegram_id", name="uq_telegram_logins_telegram_id"),
        sa.UniqueConstraint("user_id", name="uq_telegram_logins_user_id"),
        sa.UniqueConstraint("token_hash", name="uq_telegram_logins_token_hash"),
    )


def downgrade() -> None:
    op.drop_table("telegram_logins")
