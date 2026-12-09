"""subscription_orders.previous_status: the status an order had before a review reversed it.

Additive only: one nullable column. Set when an APPROVED order is rejected by an admin (previous_status = "APPROVED"); the review flow also fills it
for PENDING -> REJECTED and APPROVED -> REFUNDED. Old rows stay NULL. Downgrade drops the column (the audit log keeps the history).

Revision ID: e7b3d1a94c25
Revises: c4f2a8d6e913
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "e7b3d1a94c25"
down_revision = "c4f2a8d6e913"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("subscription_orders", sa.Column("previous_status", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("subscription_orders", "previous_status")
