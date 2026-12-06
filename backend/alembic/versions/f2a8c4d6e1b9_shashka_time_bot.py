"""Shashka: game length (3 / 5 / 7 minutes), bot matches.

Additive: three nullable / defaulted columns and one widened CHECK constraint; no row is rewritten (existing games keep NULL / the default).
* checkers_matches.time_minutes (nullable): minutes on each clock chosen for the game; NULL = a game of the first edition (10x10).
* checkers_matches.bot_level (nullable, 1..3): the bot's level of a `mode = 'bot'` match; black_id stays NULL in such a match.
* checkers_queue.minutes (default 5): quick-match players are only paired with the same length.
* ck_checkers_matches_mode now also allows 'bot'; new ck_checkers_matches_bot_level.
Downgrade removes the bot matches (they have no second player; their moves cascade), the new columns and restores the old constraint.

Revision ID: f2a8c4d6e1b9
Revises: e1f6b3a9c8d4
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import op

revision = "f2a8c4d6e1b9"
down_revision = "e1f6b3a9c8d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("checkers_matches", sa.Column("time_minutes", sa.Integer(), nullable=True))
    op.add_column("checkers_matches", sa.Column("bot_level", sa.Integer(), nullable=True))
    op.add_column("checkers_queue", sa.Column("minutes", sa.Integer(), nullable=False, server_default="5"))
    op.drop_constraint("ck_checkers_matches_mode", "checkers_matches", type_="check")
    op.create_check_constraint("ck_checkers_matches_mode", "checkers_matches", "mode IN ('rated','friendly','bot')")
    op.create_check_constraint("ck_checkers_matches_bot_level", "checkers_matches", "bot_level IS NULL OR bot_level IN (1,2,3)")


def downgrade() -> None:
    op.drop_constraint("ck_checkers_matches_bot_level", "checkers_matches", type_="check")
    op.execute("DELETE FROM checkers_matches WHERE mode = 'bot'")
    op.drop_constraint("ck_checkers_matches_mode", "checkers_matches", type_="check")
    op.create_check_constraint("ck_checkers_matches_mode", "checkers_matches", "mode IN ('rated','friendly')")
    op.drop_column("checkers_queue", "minutes")
    op.drop_column("checkers_matches", "bot_level")
    op.drop_column("checkers_matches", "time_minutes")
