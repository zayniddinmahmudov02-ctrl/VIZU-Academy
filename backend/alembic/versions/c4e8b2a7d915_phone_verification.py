"""Phone verification (Telegram contact share / SMS code): `phone_verification_challenges` + three nullable `users` columns.

Additive only. `users.phone_verified_number / phone_verified_at / phone_verification_method` start NULL for everybody (no existing number is
marked verified); a partial unique index lets one number have one verified owner. `phone_verification_challenges` keeps one row per attempt
(HMAC of the OTP or of the Telegram deep-link token, never the code itself). No data is written. Downgrade drops the table, the index and the
columns (verification state is lost; nothing else depends on it).

Revision ID: c4e8b2a7d915
Revises: a6c3e9f2b8d1
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c4e8b2a7d915"
down_revision = "a6c3e9f2b8d1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("phone_verified_number", sa.String(length=20), nullable=True))
    op.add_column("users", sa.Column("phone_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("phone_verification_method", sa.String(length=20), nullable=True))
    op.create_index(
        "uq_users_phone_verified_number", "users", ["phone_verified_number"], unique=True, postgresql_where=sa.text("phone_verified_number IS NOT NULL")
    )

    op.create_table(
        "phone_verification_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("channel", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=True),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("resend_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_reference", sa.String(length=100), nullable=True),
        sa.Column("failure_reason", sa.String(length=40), nullable=True),
        sa.Column("ip_hash", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pv_challenges_user_status", "phone_verification_challenges", ["user_id", "status"])
    op.create_index("ix_pv_challenges_phone_created", "phone_verification_challenges", ["phone", "created_at"])
    op.create_index(
        "uq_pv_challenges_token_hash", "phone_verification_challenges", ["token_hash"], unique=True, postgresql_where=sa.text("token_hash IS NOT NULL")
    )


def downgrade() -> None:
    op.drop_index("uq_pv_challenges_token_hash", table_name="phone_verification_challenges")
    op.drop_index("ix_pv_challenges_phone_created", table_name="phone_verification_challenges")
    op.drop_index("ix_pv_challenges_user_status", table_name="phone_verification_challenges")
    op.drop_table("phone_verification_challenges")
    op.drop_index("uq_users_phone_verified_number", table_name="users")
    op.drop_column("users", "phone_verification_method")
    op.drop_column("users", "phone_verified_at")
    op.drop_column("users", "phone_verified_number")
