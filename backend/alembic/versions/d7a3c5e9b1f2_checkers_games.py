"""VIZU Dame (online checkers) tables + a ledger index for the weekly / monthly Battle boards.

Additive only: eight new tables and one new index on `battle_points_ledger(created_at)`; no existing row, column or constraint is changed or
converted (Battle Points stay as they are, the new 500-point levels are computed from them).
* checkers_players (Elo rating, counters), checkers_matches (canonical game state), checkers_moves (one row per valid move + its motivation card),
  checkers_rating_history (unique per user + match), checkers_queue, checkers_words (German–Uzbek motivation vocabulary), checkers_reports,
  checkers_settings (admin-tunable integers).
Downgrade drops the eight tables and the index (game history is lost): take a backup first.

Revision ID: d7a3c5e9b1f2
Revises: c4e8f1a6d2b9
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d7a3c5e9b1f2"
down_revision = "c4e8f1a6d2b9"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def _base():
    return [
        sa.Column("id", UUID, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _ts(name, nullable=True):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _seed_words() -> None:
    """The curated German–Uzbek motivation words (app/data/checkers/motivation_words.json) become the first rows of checkers_words; ids are
    derived from the German word, so a second run of this seed would collide instead of duplicating."""
    import json
    import uuid
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "app" / "data" / "checkers" / "motivation_words.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    table = sa.table(
        "checkers_words", sa.column("id", UUID), sa.column("german", sa.String), sa.column("uzbek", sa.String), sa.column("sentence_de", sa.String),
        sa.column("sentence_uz", sa.String), sa.column("level", sa.String), sa.column("kind", sa.String), sa.column("audio_text", sa.String),
    )
    op.bulk_insert(table, [
        {"id": uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-checkers-word:{w['german']}"), "german": w["german"], "uzbek": w["uzbek"],
         "sentence_de": w.get("sentence_de"), "sentence_uz": w.get("sentence_uz"), "level": w["level"], "kind": w["kind"], "audio_text": w["german"]}
        for w in words
    ])


def upgrade() -> None:
    op.create_table(
        "checkers_players", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False, server_default="1000"),
        sa.Column("peak_rating", sa.Integer(), nullable=False, server_default="1000"),
        sa.Column("games", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("losses", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("draws", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rated_games", sa.Integer(), nullable=False, server_default="0"),
        _ts("last_game_at"),
        sa.UniqueConstraint("user_id", name="uq_checkers_players_user_id"),
        sa.CheckConstraint("rating >= 100", name="ck_checkers_players_rating"),
    )
    op.create_index("ix_checkers_players_rating", "checkers_players", ["rating"])

    op.create_table(
        "checkers_words", *_base(),
        sa.Column("german", sa.String(80), nullable=False),
        sa.Column("uzbek", sa.String(200), nullable=False),
        sa.Column("sentence_de", sa.String(200), nullable=True),
        sa.Column("sentence_uz", sa.String(200), nullable=True),
        sa.Column("level", sa.String(2), nullable=False, server_default="A1"),
        sa.Column("kind", sa.String(12), nullable=False, server_default="noun"),
        sa.Column("audio_text", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("german", name="uq_checkers_words_german"),
    )
    op.create_index("ix_checkers_words_active", "checkers_words", ["is_active", "level"])
    _seed_words()

    op.create_table(
        "checkers_matches", *_base(),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("room_code", sa.String(8), nullable=True),
        sa.Column("white_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("black_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("board", sa.String(50), nullable=False),
        sa.Column("turn", sa.String(1), nullable=False, server_default="w"),
        sa.Column("ply", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quiet_plies", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("positions", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("base_seconds", sa.Integer(), nullable=False, server_default="600"),
        sa.Column("increment_seconds", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("white_ms", sa.Integer(), nullable=False, server_default="600000"),
        sa.Column("black_ms", sa.Integer(), nullable=False, server_default="600000"),
        _ts("turn_started_at"), _ts("white_seen_at"), _ts("black_seen_at"),
        sa.Column("draw_offer_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("result", sa.String(5), nullable=True),
        sa.Column("finish_reason", sa.String(16), nullable=True),
        sa.Column("rated", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("rating_applied", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("white_rating_before", sa.Integer(), nullable=True),
        sa.Column("black_rating_before", sa.Integer(), nullable=True),
        sa.Column("white_rating_after", sa.Integer(), nullable=True),
        sa.Column("black_rating_after", sa.Integer(), nullable=True),
        _ts("started_at"), _ts("finished_at"),
        sa.UniqueConstraint("room_code", name="uq_checkers_matches_room_code"),
        sa.CheckConstraint("mode IN ('rated','friendly')", name="ck_checkers_matches_mode"),
        sa.CheckConstraint("status IN ('waiting','active','finished','cancelled')", name="ck_checkers_matches_status"),
        sa.CheckConstraint("turn IN ('w','b')", name="ck_checkers_matches_turn"),
        sa.CheckConstraint("ply >= 0", name="ck_checkers_matches_ply"),
    )
    op.create_index("ix_checkers_matches_status", "checkers_matches", ["status", "mode"])
    op.create_index("ix_checkers_matches_white", "checkers_matches", ["white_id", "status"])
    op.create_index("ix_checkers_matches_black", "checkers_matches", ["black_id", "status"])
    op.create_index("ix_checkers_matches_finished", "checkers_matches", ["finished_at"])

    op.create_table(
        "checkers_moves", *_base(),
        sa.Column("match_id", UUID, sa.ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ply", sa.Integer(), nullable=False),
        sa.Column("color", sa.String(1), nullable=False),
        sa.Column("path", postgresql.JSONB(), nullable=False),
        sa.Column("captured", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("notation", sa.String(80), nullable=False),
        sa.Column("word_id", UUID, sa.ForeignKey("checkers_words.id", ondelete="SET NULL"), nullable=True),
        sa.Column("spent_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("match_id", "ply", name="uq_checkers_moves_match_ply"),
        sa.CheckConstraint("ply >= 1", name="ck_checkers_moves_ply"),
        sa.CheckConstraint("color IN ('w','b')", name="ck_checkers_moves_color"),
    )
    op.create_index("ix_checkers_moves_match_id", "checkers_moves", ["match_id"])

    op.create_table(
        "checkers_rating_history", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("match_id", UUID, sa.ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("before", sa.Integer(), nullable=False),
        sa.Column("after", sa.Integer(), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("opponent_rating", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(5), nullable=False),
        sa.UniqueConstraint("user_id", "match_id", name="uq_checkers_rating_history_user_match"),
    )
    op.create_index("ix_checkers_rating_history_user", "checkers_rating_history", ["user_id", "created_at"])

    op.create_table(
        "checkers_queue", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        _ts("joined_at", nullable=False), _ts("last_seen_at", nullable=False),
        sa.UniqueConstraint("user_id", name="uq_checkers_queue_user_id"),
    )
    op.create_index("ix_checkers_queue_rating", "checkers_queue", ["rating"])

    op.create_table(
        "checkers_reports", *_base(),
        sa.Column("match_id", UUID, sa.ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reporter_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.String(20), nullable=False),
        sa.Column("note", sa.String(500), nullable=True),
        sa.Column("status", sa.String(10), nullable=False, server_default="open"),
        sa.Column("resolved_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        _ts("resolved_at"),
        sa.Column("resolution_note", sa.String(500), nullable=True),
        sa.UniqueConstraint("match_id", "reporter_id", name="uq_checkers_reports_match_reporter"),
        sa.CheckConstraint("status IN ('open','resolved','dismissed')", name="ck_checkers_reports_status"),
    )
    op.create_index("ix_checkers_reports_match_id", "checkers_reports", ["match_id"])

    op.create_table(
        "checkers_settings", *_base(),
        sa.Column("key", sa.String(40), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("updated_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("key", name="uq_checkers_settings_key"),
    )

    # weekly / monthly Battle boards sum the ledger by date
    op.create_index("ix_battle_points_ledger_created_at", "battle_points_ledger", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_battle_points_ledger_created_at", table_name="battle_points_ledger")
    for table in ("checkers_settings", "checkers_reports", "checkers_queue", "checkers_rating_history", "checkers_moves", "checkers_matches",
                  "checkers_words", "checkers_players"):
        op.drop_table(table)
