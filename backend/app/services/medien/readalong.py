"""Read-along audio books (2026-12-30): the pages of a Bibliothek PDF light up while the book's audio plays. Beside the book's audio track there is a
sync file in private storage, `readalong/<book id>.json`: the box of every spoken word on its PDF page (1/10000 of the page) with the moment it is
spoken. No table: the file names the track it belongs to and is ignored when that track is gone; it is removed with the book or a replaced PDF.
The text of the book is not stored in it. Access = the whole book (never the preview)."""

import json
import logging
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.medien import KIND_BOOK, MediaBook
from app.models.user import User
from app.services.medien import common as c
from app.services.medien import tracks

log = logging.getLogger("vizu.medien.readalong")
VERSION = 1
FOLDER = "readalong"
MAX_BYTES = 8 * c.MB
MAX_WORDS = 100_000
SCALE = 10_000


def path_of(book_id) -> Path:
    return c.storage.ROOT / FOLDER / f"{book_id}.json"


def _int(value, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def parse(raw: bytes) -> dict:
    """The checked content of a sync file: `words` = [page, line, x, y, w, h, start_ms, end_ms] in the order they are spoken, `chapters` =
    {title, start_ms, page}. ValueError when anything else is in it."""
    if len(raw) > MAX_BYTES:
        raise ValueError("the sync file is too large")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise ValueError(f"not a sync file of version {VERSION}")
    words, chapters, duration = data.get("words"), data.get("chapters", []), data.get("duration_ms")
    if not isinstance(words, list) or not 0 < len(words) <= MAX_WORDS or not isinstance(chapters, list) or len(chapters) > 500 or not _int(duration, 1, 10**9):
        raise ValueError("duration_ms, words or chapters are missing or too long")
    last = 0
    for word in words:
        if not (isinstance(word, list) and len(word) == 8 and _int(word[0], 1, 100_000) and _int(word[1], 0, MAX_WORDS)
                and all(_int(v, 0, SCALE) for v in word[2:6]) and _int(word[6], last, duration) and _int(word[7], word[6], duration)):
            raise ValueError("a word entry is not valid (8 numbers, inside the page, in the order of the audio)")
        last = word[6]
    out = []
    for chapter in chapters:
        if not (isinstance(chapter, dict) and isinstance(chapter.get("title"), str) and 0 < len(chapter["title"]) <= 120
                and _int(chapter.get("start_ms"), 0, duration) and _int(chapter.get("page"), 1, 100_000)):
            raise ValueError("a chapter entry is not valid")
        out.append({"title": chapter["title"], "start_ms": chapter["start_ms"], "page": chapter["page"]})
    return {"version": VERSION, "track_id": data.get("track_id"), "duration_ms": duration, "words": words, "chapters": out}


def write(book_id, track_id, data: dict) -> Path:
    path = path_of(book_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**data, "track_id": str(track_id)}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path


def current(db: Session, book: MediaBook) -> dict | None:
    """The sync data that fits the book as it is now (a PDF and the track it was made for), else None."""
    path = path_of(book.id)
    if book.file_format != "pdf" or not path.is_file():
        return None
    try:
        data = parse(path.read_bytes())
        track_id = UUID(str(data["track_id"]))
    except (OSError, ValueError) as exc:
        log.warning("sync file of book %s cannot be used (%s)", book.id, type(exc).__name__)
        return None
    return data if any(t.id == track_id for t in tracks.of_book(db, book.id)) else None


def remove(book_id) -> None:
    try:
        path_of(book_id).unlink(missing_ok=True)
    except OSError:
        log.warning("sync file of book %s could not be removed", book_id)


def open_book(db: Session, user: User, book_id: UUID) -> dict:
    """The signed audio URL and the word boxes; the pages themselves come from the reader's `open`."""
    book = c.item_or_404(db, KIND_BOOK, book_id, user)
    c.require_access(db, user, KIND_BOOK, book)
    data = current(db, book)
    if data is None:
        raise c.err(404, "NOT_FOUND")
    audio = tracks.play_url(db, user, book.id, UUID(data["track_id"]))
    return {"audio_url": audio["url"], "duration_ms": data["duration_ms"], "words": data["words"], "chapters": data["chapters"]}
