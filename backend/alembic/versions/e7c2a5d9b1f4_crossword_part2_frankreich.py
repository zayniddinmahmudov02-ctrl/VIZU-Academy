"""Kreuzwortraetsel part 2 - Frankreich Reise (A2): crossword_rooms.part + 10 French city rooms with 70 words.

Additive: one new column `crossword_rooms.part` (NOT NULL, default 1 -> every existing room stays part 1 = Deutschland, A1) with a check part >= 1,
plus 10 new published rooms (numbers 11-20, part 2) and 70 words (7 per room, level A2) from app/data/crossword/rooms_fr.json.
Room 11 (Paris) is open from the start, room n unlocks after room n-1; the grids come pre-computed from rooms_fr_layouts.json (they are regenerated
automatically when a word is edited).
Downgrade removes the 10 seeded French rooms (their words cascade) and drops the column - it REFUSES when any student has progress or
attempts in a part-2 room (learner history is never deleted); take a backup first and never run it on production automatically.

Revision ID: e7c2a5d9b1f4
Revises: d4b7f1a9c6e2
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e7c2a5d9b1f4"
down_revision = "d4b7f1a9c6e2"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def _data() -> dict:
    import json
    from pathlib import Path

    return json.loads((Path(__file__).resolve().parents[2] / "app" / "data" / "crossword" / "rooms_fr.json").read_text(encoding="utf-8"))


def _seed() -> None:
    import uuid
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    data = _data()
    part, level = data["part"], data["level"]
    rooms = sa.table(
        "crossword_rooms", sa.column("id", UUID), sa.column("number", sa.Integer), sa.column("slug", sa.String), sa.column("city", sa.String), sa.column("title", sa.String),
        sa.column("theme", sa.String), sa.column("intro_de", sa.Text), sa.column("intro_uz", sa.Text), sa.column("background_key", sa.String),
        sa.column("unlock_after", sa.Integer), sa.column("status", sa.String), sa.column("is_enabled", sa.Boolean), sa.column("published_at", sa.DateTime(timezone=True)),
        sa.column("part", sa.Integer),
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
                          "unlock_after": None if room is data["rooms"][0] else room["number"] - 1, "status": "published", "is_enabled": True, "published_at": now,
                          "part": part})
        for position, w in enumerate(room["words"], start=1):
            word_rows.append({"id": uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-crossword-word:{room['slug']}:{w['answer']}"), "room_id": room_id, "position": position,
                              "answer": w["answer"], "display": w["display"], "uz": w["uz"], "level": level, "kind": w["kind"], "clue_type": w["clue_type"], "clue": w["clue"],
                              "gap_sentence": w["gap"], "example_de": w["example_de"], "example_uz": w["example_uz"], "hint": w.get("hint"), "is_active": True})
    op.bulk_insert(rooms, room_rows)
    op.bulk_insert(words, word_rows)
    # the grids are pre-computed (app/scripts/crossword_fr_layouts.py): building ten seven-word grids at the first admin overview takes ~18 s
    import json
    from pathlib import Path

    layouts = json.loads((Path(__file__).resolve().parents[2] / "app" / "data" / "crossword" / "rooms_fr_layouts.json").read_text(encoding="utf-8"))
    for slug, layout in layouts.items():
        op.execute(sa.text("UPDATE crossword_rooms SET layout = CAST(:layout AS jsonb) WHERE slug = :slug").bindparams(slug=slug, layout=json.dumps(layout, ensure_ascii=False)))


def upgrade() -> None:
    op.add_column("crossword_rooms", sa.Column("part", sa.Integer(), nullable=False, server_default="1"))
    op.create_check_constraint("ck_crossword_rooms_part", "crossword_rooms", "part >= 1")
    _seed()


def downgrade() -> None:
    bind = op.get_bind()
    used = bind.execute(sa.text(
        "SELECT (SELECT count(*) FROM crossword_progress p JOIN crossword_rooms r ON r.id = p.room_id WHERE r.part >= 2)"
        " + (SELECT count(*) FROM crossword_attempts a JOIN crossword_rooms r ON r.id = a.room_id WHERE r.part >= 2)"
    )).scalar()
    if used:
        raise RuntimeError("Downgrade refused: students already have progress or attempts in the Frankreich rooms (part 2).")
    bind.execute(sa.text("DELETE FROM crossword_rooms WHERE part >= 2"))
    op.drop_constraint("ck_crossword_rooms_part", "crossword_rooms", type_="check")
    op.drop_column("crossword_rooms", "part")
