"""Mandatory phone verification, part 2: SMS delivery status on challenges + an immutable record of manual overrides.

Additive only (nothing existing is changed or removed):
* `phone_verification_challenges.delivery_status` / `delivery_checked_at` (nullable): what the SMS provider reported for the message.
* table `phone_verification_overrides`: one row per manual "mark this phone verified" decision of a super admin (admin id, user id, masked
  number, written reason). It has NO foreign keys (the record must outlive the user / admin rows) and a trigger that refuses UPDATE,
  DELETE and TRUNCATE, so the history cannot be edited or erased through the application or an ad-hoc statement of the app's DB role.

Downgrade drops the trigger, the function, the table and the two columns (the override history is lost; users keep their verified state).

Revision ID: d5a1f7c3e9b2
Revises: c4e8b2a7d915
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d5a1f7c3e9b2"
down_revision = "c4e8b2a7d915"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("phone_verification_challenges", sa.Column("delivery_status", sa.String(length=16), nullable=True))
    op.add_column("phone_verification_challenges", sa.Column("delivery_checked_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "phone_verification_overrides",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("admin_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("phone_masked", sa.String(length=24), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pv_overrides_user", "phone_verification_overrides", ["user_id", "created_at"])
    op.execute(
        """
        CREATE FUNCTION phone_verification_overrides_immutable() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'phone_verification_overrides is append-only';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        "CREATE TRIGGER trg_pv_overrides_row_immutable BEFORE UPDATE OR DELETE ON phone_verification_overrides "
        "FOR EACH ROW EXECUTE FUNCTION phone_verification_overrides_immutable()"
    )
    op.execute(
        "CREATE TRIGGER trg_pv_overrides_truncate_immutable BEFORE TRUNCATE ON phone_verification_overrides "
        "FOR EACH STATEMENT EXECUTE FUNCTION phone_verification_overrides_immutable()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_pv_overrides_truncate_immutable ON phone_verification_overrides")
    op.execute("DROP TRIGGER IF EXISTS trg_pv_overrides_row_immutable ON phone_verification_overrides")
    op.execute("DROP FUNCTION IF EXISTS phone_verification_overrides_immutable()")
    op.drop_index("ix_pv_overrides_user", table_name="phone_verification_overrides")
    op.drop_table("phone_verification_overrides")
    op.drop_column("phone_verification_challenges", "delivery_checked_at")
    op.drop_column("phone_verification_challenges", "delivery_status")
