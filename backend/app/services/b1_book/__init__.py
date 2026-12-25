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


def _walk(node, visit, model_of: str | None = None) -> None:
    """Calls visit(block, model_of) for every block of the layout; `model_of` is the id of the response whose Musterlösung the block belongs to."""
    if isinstance(node, dict):
        if "type" in node:
            visit(node, model_of)
        owner = node["id"] if node.get("type") == "response" and isinstance(node.get("id"), str) else None
        for key, value in node.items():
            _walk(value, visit, owner if (owner and key == "model") else model_of)
    elif isinstance(node, list):
        for value in node:
            _walk(value, visit, model_of)


def layout_pages(data: dict) -> set[int]:
    """The book pages served whole (page blocks outside any Musterlösung, plus the cover). Pages that are only cut up (crops) are never served
    whole: a crop's page also holds the model answer of the same task."""
    found: set[int] = set()

    def visit(block: dict, model_of: str | None) -> None:
        if block.get("type") == "page" and isinstance(block.get("page"), int) and model_of is None:
            found.add(block["page"])

    _walk(data.get("sections", {}), visit)
    cover = data.get("cover_page")
    if isinstance(cover, int):
        found.add(cover)
    return found


def model_pages(data: dict) -> dict[int, set[str]]:
    """Musterlösung pages (whole) -> ids of the responses they belong to: served only after one of them was handed in."""
    found: dict[int, set[str]] = {}

    def visit(block: dict, model_of: str | None) -> None:
        if block.get("type") == "page" and isinstance(block.get("page"), int) and model_of is not None:
            found.setdefault(block["page"], set()).add(model_of)

    _walk(data.get("sections", {}), visit)
    return found


def crop_specs(data: dict) -> dict[tuple[int, int, int, int, int], str | None]:
    """(page, x, y, w, h) of every cut-out -> the response whose Musterlösung it is (None = a public cut such as the task text)."""
    found: dict[tuple[int, int, int, int, int], str | None] = {}

    def visit(block: dict, model_of: str | None) -> None:
        if block.get("type") == "crop" and isinstance(block.get("page"), int):
            r = block["rect"]
            found[(block["page"], round(r["x"]), round(r["y"]), round(r["w"]), round(r["h"]))] = model_of

    _walk(data.get("sections", {}), visit)
    return found


def crop_image(page: int, x: int, y: int, w: int, h: int) -> bytes | None:
    """WebP bytes of one cut-out of a rendered page (the rest of the page never leaves the server)."""
    return _crop(page, x, y, w, h)


@lru_cache(maxsize=96)
def _crop(page: int, x: int, y: int, w: int, h: int) -> bytes | None:
    from io import BytesIO  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    path = page_file(page)
    if not path.is_file():
        return None
    with Image.open(path) as img:
        box = (max(0, x), max(0, y), min(img.width, x + w), min(img.height, y + h))
        if box[2] <= box[0] or box[3] <= box[1]:
            return None
        out = BytesIO()
        img.crop(box).save(out, "WEBP", quality=88, method=4)
        return out.getvalue()


def task_ids(data: dict) -> dict[str, str]:
    """Hand-in tasks of the layout: task id -> "writing" | "speaking" | "speaking_frage" (the rows are created by app.scripts.b1_book_tasks)."""
    found: dict[str, str] = {}
    for section, items in (data.get("sections") or {}).items():
        def visit(block: dict, _m: str | None, section=section) -> None:
            if block.get("type") == "response":
                found[block["id"]] = "speaking_frage" if section == "frage" else ("speaking" if block.get("kind") == "speaking" else "writing")
            elif block.get("type") == "submit" and block.get("task"):
                found[block["task"]] = "writing"

        _walk(items, visit)
    return found


def task_content_id(number: int, task: str) -> str:
    """Content id of a hand-in task row. A Wiederholung task (`w1_s`) is `b1b-W01-s`: it sits on the lesson row the Wiederholung follows but is
    not one of that lesson's own tasks (Mein Weg counts `b1b-LNN-…` only)."""
    m = re.fullmatch(r"w(\d{1,2})_(.+)", task)
    return f"b1b-W{int(m.group(1)):02d}-{m.group(2)}" if m else f"b1b-L{number:02d}-{task}"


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
