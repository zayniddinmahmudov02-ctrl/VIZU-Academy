"""Set the A1 course package price to 49 000 UZS.

Existing orders keep their stored amount. This migration changes only the
currently sellable course package and leaves the default/order history intact.

Revision ID: f1d2e8a7c9b4
Revises: e1a7c4b9f2d6
Create Date: 2026-12-01
"""

from alembic import op


revision = "f1d2e8a7c9b4"
down_revision = "e1a7c4b9f2d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE course_packages "
        "SET price = 49000, original_price = 100000, discount_percent = 51 "
        "WHERE code = 'A1'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE course_packages "
        "SET price = 50000, original_price = 100000, discount_percent = 50 "
        "WHERE code = 'A1'"
    )
