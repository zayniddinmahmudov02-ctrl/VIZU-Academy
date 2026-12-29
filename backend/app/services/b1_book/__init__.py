"""A1 / A2 / B1 / B2 / C1 "book pages" course (2026-12): the lesson is the scanned book page with the cells laid ON TOP of it.

Per lesson one layout file `app/data/<level>_pages/lektionNN.layout.json` (pages, cells in px of a 1754-wide page, audio names) that
students may read, and one KEYS file `lektionNN.keys.json` that never leaves the server. Page images and audio live in the private
storage `app/protected_storage/<level>-book/{pages,audio}` (copyrighted paid content: not in git, only through access-checked endpoints).
The level defaults to B1 everywhere (the first book); the hand-in rows of a level carry content ids `<level>b-LNN-…`.
Where a book section has no task of its own, `lektionNN.extra.json` adds a `quiz` block under its pages (the keys in `lektionNN.extra-keys.json`);
they are separate files so that rebuilding a lesson from the book does not drop them."""

import json
import re
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.services.lms.structure import lesson_level

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "b1_pages"
STORAGE_ROOT = Path("app/protected_storage/b1-book")
LEVELS = ("A1", "A2", "B1", "B2", "C1")
# longest spoken answer of a book-page Sprechen / Frage task: the task rows carry it as `speaking_time` and the page recorder stops there
RECORDING_SECONDS = 300
AUDIO_NAME = re.compile(r"^(A1|A2|B1|B2|C1)-[A-Za-z0-9.\-]{1,40}\.mp3$")


def data_dir(level: str = "B1") -> Path:
    return DATA_DIR if level == "B1" else DATA_DIR.parent / f"{level.lower()}_pages"


def storage_root(level: str = "B1") -> Path:
    return STORAGE_ROOT if level == "B1" else STORAGE_ROOT.parent / f"{level.lower()}-book"


@lru_cache(maxsize=128)
def _read(path: Path) -> dict | None:
    return json.loads(path.read_text("utf-8")) if path.is_file() else None


def level_of(data: dict) -> str:
    """The level a layout belongs to (part of the layout file itself)."""
    return data.get("level") or "B1"


def lesson_book(db: Session, lesson: Lesson) -> tuple[str, int] | None:
    """(level, lesson number) of a lesson whose level has a book, or None (unknown lessons)."""
    course, _ = lesson_level(db, lesson)
    return (course.level, lesson.number) if course is not None and course.level in LEVELS else None


@lru_cache(maxsize=128)
def _layout(folder: Path, number: int) -> dict | None:
    data = _read(folder / f"lektion{number:02d}.layout.json")
    extra = _read(folder / f"lektion{number:02d}.extra.json")
    if data is None or extra is None:
        return data
    sections = dict(data.get("sections") or {})
    for name, blocks in extra["sections"].items():
        sections[name] = [*sections.get(name, []), {"layout": "stack", "blocks": blocks}]
    return {**data, "sections": sections}


@lru_cache(maxsize=128)
def _keys(folder: Path, number: int) -> dict | None:
    data = _read(folder / f"lektion{number:02d}.keys.json")
    extra = _read(folder / f"lektion{number:02d}.extra-keys.json")
    if data is None or extra is None:
        return data
    confirmed = {a["section"]: {"status": "confirmed"} for a in extra["answers"].values()}
    return {**data, "sections": {**(data.get("sections") or {}), **confirmed}, "answers": {**(data.get("answers") or {}), **extra["answers"]}}


def layout(number: int, level: str = "B1") -> dict | None:
    """The student-safe layout of lesson `number` (no answer keys), None while it has not been built yet."""
    return _layout(data_dir(level), number)


def keys(number: int, level: str = "B1") -> dict | None:
    """Answer keys of the lesson (server only)."""
    return _keys(data_dir(level), number)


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


def crop_image(page: int, x: int, y: int, w: int, h: int, level: str = "B1") -> bytes | None:
    """WebP bytes of one cut-out of a rendered page (the rest of the page never leaves the server)."""
    return _crop(page_file(page, level), x, y, w, h)


@lru_cache(maxsize=96)
def _crop(path: Path, x: int, y: int, w: int, h: int) -> bytes | None:
    from io import BytesIO  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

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


def task_content_id(number: int, task: str, level: str = "B1") -> str:
    """Content id of a hand-in task row. A Wiederholung task (`w1_s`) is `b1b-W01-s`: it sits on the lesson row the Wiederholung follows but is
    not one of that lesson's own tasks (Mein Weg counts `b1b-LNN-…` only)."""
    m = re.fullmatch(r"w(\d{1,2})_(.+)", task)
    prefix = f"{level.lower()}b"
    return f"{prefix}-W{int(m.group(1)):02d}-{m.group(2)}" if m else f"{prefix}-L{number:02d}-{task}"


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


def page_file(page: int, level: str = "B1") -> Path:
    return storage_root(level) / "pages" / f"{page:03d}.webp"


def audio_file(name: str, level: str = "B1") -> Path | None:
    """Storage path of a book audio file; only validated names (no path parts) of that level's own book."""
    if not AUDIO_NAME.fullmatch(name) or not name.startswith(f"{level}-"):
        return None
    return storage_root(level) / "audio" / name
