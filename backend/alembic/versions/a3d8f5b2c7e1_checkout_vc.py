"""VIZU Coin part payment at checkout: two integer columns on `subscription_orders`.

Additive: `vc_amount` (VC paid on the order) and `vc_discount_amount` (the same value in UZS, part of `discount_amount`), both NOT NULL DEFAULT 0, so every existing
order keeps its meaning. Downgrade drops the two columns (only safe while no order was paid partly with VC; the ledger keeps the VC bookings either way).

Revision ID: a3d8f5b2c7e1
Revises: f2c9a4e7d1b6
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "a3d8f5b2c7e1"
down_revision = "f2c9a4e7d1b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("subscription_orders", sa.Column("vc_amount", sa.Integer(), server_default="0", nullable=False))
    op.add_column("subscription_orders", sa.Column("vc_discount_amount", sa.Integer(), server_default="0", nullable=False))


def downgrade() -> None:
    op.drop_column("subscription_orders", "vc_discount_amount")
    op.drop_column("subscription_orders", "vc_amount")
