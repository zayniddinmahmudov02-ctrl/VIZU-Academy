"""B1 "book pages" course (2026-12): the lesson is the scanned book page with the cells laid ON TOP of it.

Per lesson one layout file `app/data/b1_pages/lektionNN.layout.json` (pages, cells in px of a 1754-wide page, audio names) that
students may read, and one KEYS file `lektionNN.keys.json` that never leaves the server. Page images and audio live in the private
storage `app/protected_storage/b1-book/{pages,audio}` (copyrighted paid content: not in git, only through access-checked endpoints)."""

import json
import re
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.services.lms.structure import lesson_level

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "b1_pages"
STORAGE_ROOT = Path("app/protected_storage/b1-book")
LEVEL = "B1"
AUDIO_NAME = re.compile(r"^B1-[A-Za-z0-9.\-]{1,40}\.mp3$")


@lru_cache(maxsize=64)
def _read(name: str) -> dict | None:
    path = DATA_DIR / name
    return json.loads(path.read_text("utf-8")) if path.is_file() else None


def b1_lesson_number(db: Session, lesson: Lesson) -> int | None:
    """The B1 lesson number (1..20) of a lesson, or None when it is not a B1 lesson."""
    course, _ = lesson_level(db, lesson)
    return lesson.number if course is not None and course.level == LEVEL else None


def layout(number: int) -> dict | None:
    """The student-safe layout of B1 lesson `number` (no answer keys), None while it has not been built yet."""
    return _read(f"lektion{number:02d}.layout.json")


def keys(number: int) -> dict | None:
    """Answer keys of the lesson (server only)."""
    return _read(f"lektion{number:02d}.keys.json")


def layout_pages(data: dict) -> set[int]:
    """Every book page the layout uses (page blocks, crops, Musterlösung pages)."""
    found: set[int] = set()

    def walk(node) -> None:
        if isinstance(node, dict):
            if node.get("type") in ("page", "crop") and isinstance(node.get("page"), int):
                found.add(node["page"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data.get("sections", {}))
    cover = data.get("cover_page")
    if isinstance(cover, int):
        found.add(cover)
    return found


def layout_audio(data: dict) -> set[str]:
    found: set[str] = set()

    def walk(node) -> None:
        if isinstance(node, dict):
            if node.get("type") == "audio" and isinstance(node.get("file"), str):
                found.add(node["file"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data.get("sections", {}))
    return found


def page_file(page: int) -> Path:
    return STORAGE_ROOT / "pages" / f"{page:03d}.webp"


def audio_file(name: str) -> Path | None:
    """Storage path of a book audio file; only validated names (no path parts)."""
    return STORAGE_ROOT / "audio" / name if AUDIO_NAME.fullmatch(name) else None
