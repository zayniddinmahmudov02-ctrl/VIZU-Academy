"""Kreuzwortraetsel - Deutschland Reise (A1 crossword adventure): tables + the 10 city rooms with 60 words.

Additive only: six new tables, no existing table, column or row is touched.
* crossword_audio_tracks (admin-uploaded background music), crossword_rooms (city rooms, layout JSON without letters), crossword_words (6 active per room),
  crossword_progress (unique per user + room), crossword_attempts (one active attempt per user + room via a partial unique index), crossword_settings.
* Seed (app/data/crossword/rooms.json): 10 published rooms (Berlin ... Heidelberg), 60 words with definition clue + gap sentence + example; room n unlocks after room n-1;
  `layout` stays NULL and is generated (and stored) on first use by services/games/crossword/admin.ensure_layout.
Downgrade drops the six tables (all crossword progress is lost): take a backup first; never run it on production automatically.

Revision ID: a9d4e7c1b3f6
Revises: f2a8c4d6e1b9
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a9d4e7c1b3f6"
down_revision = "f2a8c4d6e1b9"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB()


def _base():
    return [
        sa.Column("id", UUID, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _ts(name, nullable=True):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _seed() -> None:
    import json
    import uuid
    from datetime import datetime, timezone
    from pathlib import Path

    now = datetime.now(timezone.utc)
    data = json.loads((Path(__file__).resolve().parents[2] / "app" / "data" / "crossword" / "rooms.json").read_text(encoding="utf-8"))
    rooms = sa.table(
        "crossword_rooms", sa.column("id", UUID), sa.column("number", sa.Integer), sa.column("slug", sa.String), sa.column("city", sa.String), sa.column("title", sa.String),
        sa.column("theme", sa.String), sa.column("intro_de", sa.Text), sa.column("intro_uz", sa.Text), sa.column("background_key", sa.String),
        sa.column("unlock_after", sa.Integer), sa.column("status", sa.String), sa.column("is_enabled", sa.Boolean), sa.column("published_at", sa.DateTime(timezone=True)),
    )
    words = sa.table(
        "crossword_words", sa.column("id", UUID), sa.column("room_id", UUID), sa.column("position", sa.Integer), sa.column("answer", sa.String), sa.column("display", sa.String),
        sa.column("uz", sa.String), sa.column("level", sa.String), sa.column("kind", sa.String), sa.column("clue_type", sa.String), sa.column("clue", sa.String),
        sa.column("gap_sentence", sa.String), sa.column("example_de", sa.String), sa.column("example_uz", sa.String), sa.column("hint", sa.String), sa.column("is_active", sa.Boolean),
    )
    room_rows, word_rows = [], []
    for room in data["rooms"]:
        room_id = uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-crossword-room:{room['slug']}")
        room_rows.append({"id": room_id, "number": room["number"], "slug": room["slug"], "city": room["city"], "title": room["title"], "theme": room["theme"],
                          "intro_de": room["intro_de"], "intro_uz": room["intro_uz"], "background_key": f"builtin:{room['slug']}",
                          "unlock_after": room["number"] - 1 if room["number"] > 1 else None, "status": "published", "is_enabled": True, "published_at": now})
        for position, w in enumerate(room["words"], start=1):
            word_rows.append({"id": uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-crossword-word:{room['slug']}:{w['answer']}"), "room_id": room_id, "position": position,
                              "answer": w["answer"], "display": w["display"], "uz": w["uz"], "level": "A1", "kind": w["kind"], "clue_type": w["clue_type"], "clue": w["clue"],
                              "gap_sentence": w["gap"], "example_de": w["example_de"], "example_uz": w["example_uz"], "hint": w.get("hint"), "is_active": True})
    op.bulk_insert(rooms, room_rows)
    op.bulk_insert(words, word_rows)


def upgrade() -> None:
    op.create_table(
        "crossword_audio_tracks", *_base(),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.String(300), nullable=True),
        sa.Column("storage_name", sa.String(80), nullable=False),
        sa.Column("ext", sa.String(4), nullable=False),
        sa.Column("mime", sa.String(40), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("storage_name", name="uq_crossword_audio_tracks_storage_name"),
        sa.CheckConstraint("size_bytes >= 0", name="ck_crossword_audio_tracks_size"),
    )
    op.create_table(
        "crossword_rooms", *_base(),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("city", sa.String(60), nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("theme", sa.String(80), nullable=True),
        sa.Column("intro_de", sa.Text(), nullable=True),
        sa.Column("intro_uz", sa.Text(), nullable=True),
        sa.Column("background_key", sa.String(80), nullable=True),
        sa.Column("music_track_id", UUID, sa.ForeignKey("crossword_audio_tracks.id", ondelete="SET NULL"), nullable=True),
        sa.Column("unlock_after", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(10), nullable=False, server_default="draft"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("layout", JSONB, nullable=True),
        _ts("published_at"),
        sa.UniqueConstraint("number", name="uq_crossword_rooms_number"),
        sa.UniqueConstraint("slug", name="uq_crossword_rooms_slug"),
        sa.CheckConstraint("number >= 1", name="ck_crossword_rooms_number"),
        sa.CheckConstraint("status IN ('draft','published')", name="ck_crossword_rooms_status"),
    )
    op.create_index("ix_crossword_rooms_status", "crossword_rooms", ["status", "number"])
    op.create_table(
        "crossword_words", *_base(),
        sa.Column("room_id", UUID, sa.ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("answer", sa.String(40), nullable=False),
        sa.Column("display", sa.String(60), nullable=False),
        sa.Column("uz", sa.String(120), nullable=False),
        sa.Column("level", sa.String(2), nullable=False, server_default="A1"),
        sa.Column("kind", sa.String(12), nullable=False, server_default="noun"),
        sa.Column("clue_type", sa.String(10), nullable=False, server_default="definition"),
        sa.Column("clue", sa.String(300), nullable=True),
        sa.Column("gap_sentence", sa.String(300), nullable=True),
        sa.Column("example_de", sa.String(300), nullable=True),
        sa.Column("example_uz", sa.String(300), nullable=True),
        sa.Column("hint", sa.String(200), nullable=True),
        sa.Column("audio_name", sa.String(80), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.UniqueConstraint("room_id", "position", name="uq_crossword_words_room_position"),
        sa.CheckConstraint("clue_type IN ('definition','gap')", name="ck_crossword_words_clue_type"),
    )
    op.create_index("ix_crossword_words_room", "crossword_words", ["room_id", "is_active"])
    op.create_table(
        "crossword_progress", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("room_id", UUID, sa.ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="in_progress"),
        sa.Column("best_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("best_seconds", sa.Integer(), nullable=True),
        _ts("first_completed_at"),
        sa.UniqueConstraint("user_id", "room_id", name="uq_crossword_progress_user_room"),
        sa.CheckConstraint("status IN ('in_progress','completed')", name="ck_crossword_progress_status"),
        sa.CheckConstraint("best_score >= 0 AND completions >= 0 AND attempts >= 0", name="ck_crossword_progress_counts"),
    )
    op.create_index("ix_crossword_progress_user", "crossword_progress", ["user_id", "status"])
    op.create_table(
        "crossword_attempts", *_base(),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("room_id", UUID, sa.ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="active"),
        sa.Column("layout_hash", sa.String(16), nullable=False),
        sa.Column("state", JSONB, nullable=False, server_default="{}"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_words", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("mistakes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        _ts("started_at", nullable=False),
        _ts("completed_at"),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.CheckConstraint("status IN ('active','completed','abandoned')", name="ck_crossword_attempts_status"),
        sa.CheckConstraint("score >= 0 AND mistakes >= 0 AND hints_used >= 0 AND correct_words >= 0", name="ck_crossword_attempts_counts"),
    )
    op.create_index("ix_crossword_attempts_user_room", "crossword_attempts", ["user_id", "room_id", "status"])
    op.create_index("uq_crossword_attempts_one_active", "crossword_attempts", ["user_id", "room_id"], unique=True, postgresql_where=sa.text("status = 'active'"))
    op.create_table(
        "crossword_settings", *_base(),
        sa.Column("key", sa.String(40), nullable=False),
        sa.Column("value", JSONB, nullable=True),
        sa.Column("updated_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("key", name="uq_crossword_settings_key"),
    )
    _seed()


def downgrade() -> None:
    for table in ("crossword_settings", "crossword_attempts", "crossword_progress", "crossword_words", "crossword_rooms", "crossword_audio_tracks"):
        op.drop_table(table)
