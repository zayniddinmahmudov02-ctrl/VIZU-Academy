"""Notifications are written in Uzbek and translated automatically: broadcast_notifications.translations (new column)
and Uzbek as the default language of new accounts.

Existing rows keep their German text: it is copied into translations.de. Nothing is removed.
Downgrade drops the new column (the en / ru / tr translations are lost) and restores the old default.

Revision ID: a7c3e9d2b5f8
Revises: c7e1a4b9f2d6
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a7c3e9d2b5f8"
down_revision = "c7e1a4b9f2d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("broadcast_notifications", sa.Column("translations", postgresql.JSONB(), nullable=True))
    op.execute("UPDATE broadcast_notifications SET translations = jsonb_build_object('de', jsonb_build_object('title', title_de, 'message', message_de))")
    op.alter_column("users", "preferred_language", server_default="uz")


def downgrade() -> None:
    op.alter_column("users", "preferred_language", server_default="de")
    op.drop_column("broadcast_notifications", "translations")
