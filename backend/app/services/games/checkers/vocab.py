"""The German motivation card after every valid move.

One card per move, chosen on the server when the move is stored (`checkers_moves.word_id`), so both players, a reconnecting player and the replay all see
the same word and a repeated request cannot create a second card. The words come from the curated table `checkers_words` (seeded by the migration from
`app/data/checkers/motivation_words.json`, editable in the admin panel; inactive words are never shown). The order inside a match is a shuffle seeded by
the match id: no word repeats before the whole pool has been shown, and two games get different orders. If the table has no active word the shipped list
is used (the card then carries no id)."""

import json
import random
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.checkers import CheckersWord

DATA_FILE = Path(__file__).resolve().parents[3] / "data" / "checkers" / "motivation_words.json"
LEVELS = ("A1", "A2", "B1", "B2", "C1")
KINDS = ("noun", "verb", "adjective", "phrase", "adverb")
_TTL_S = 60
_cache: dict = {"at": 0.0, "pool": []}


def shipped_words() -> list[dict]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def card(word) -> dict:
    """Public card of a CheckersWord row or a shipped dict."""
    g = (lambda k: getattr(word, k, None)) if not isinstance(word, dict) else word.get
    return {"id": str(g("id")) if g("id") else None, "german": g("german"), "uzbek": g("uzbek"), "sentence_de": g("sentence_de"),
            "sentence_uz": g("sentence_uz"), "level": g("level"), "kind": g("kind")}


def invalidate() -> None:
    _cache["at"] = 0.0


def pool(db: Session) -> list[dict]:
    """Active cards in a stable order (cached for a minute; the admin screens call `invalidate`)."""
    if time.monotonic() - _cache["at"] > _TTL_S:
        rows = db.execute(select(CheckersWord).where(CheckersWord.is_active.is_(True)).order_by(CheckersWord.german, CheckersWord.id)).scalars().all()
        _cache["pool"] = [card(r) for r in rows] or [card(w) for w in shipped_words()]
        _cache["at"] = time.monotonic()
    return _cache["pool"]


def pick(db: Session, match_id, ply: int) -> dict:
    """The card of move number `ply` (1-based) in this match."""
    cards = pool(db)
    order = list(range(len(cards)))
    random.Random(match_id.int).shuffle(order)
    return cards[order[(ply - 1) % len(cards)]]


def by_ids(db: Session, ids: set) -> dict[str, dict]:
    if not ids:
        return {}
    return {str(r.id): card(r) for r in db.execute(select(CheckersWord).where(CheckersWord.id.in_(ids))).scalars()}
