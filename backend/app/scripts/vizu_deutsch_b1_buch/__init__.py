"""VIZU-DEUTSCH B1 — book edition 2026-12-24 ("VIZU-Deutsch_B1.pdf", 559 pages, 20 lessons).

Everything in a lesson comes from the book page by page, in the book's order:
Frage des Themas, Grammatik, Lesen, Hören, Schreiben, Sprechen, Wortschatz. Nothing is
written by VIZU: no Einführung / Zusammenfassung, no Übungen, no Abschlusstest (the book's
"Abschluss-Wiederholung" is not imported either) and no questions the book does not have.
Where the book has no key for a task (e.g. the open Grammatik sentences) the task is shown
without a test. Answer keys come only from "VIZU-Deutsch B1 kalit.pdf"; what the key leaves
open is listed in the item's metadata ("key_source") and is not auto-graded.

Content ids "vizu-b1buch-l<NN>-…": the first edition ("vizu-b1-…") keeps its ids and is
never touched; re-running the import skips what exists.

    python -m app.scripts.vizu_deutsch_b1_buch.build --modules 1
"""

from app.scripts.vizu_deutsch_a1 import (  # noqa: F401  (shared item helpers)
    choice_gap,
    exercise,
    gap,
    gap_paragraphs,
    html_table,
    match,
    mc,
    short,
    text_gap,
    tf,
    ul,
    words,
)

LEVEL = "B1"
MODULE = 1  # every book lesson ("Unterricht") is a lesson of the B1 course's module 1
NEW_PREFIX = "vizu-b1buch-"
EDITION = "buch-2026-12-24"
RECORDER_CAP_SECONDS = 300  # technical recording limit, not from the book


def cid(lesson: int, skill: str, n: int = 1) -> str:
    return f"{NEW_PREFIX}l{lesson:02d}-{skill}-{n:02d}"


def base(lesson: int, skill: str, n: int, title: str, page: int | str | None = None, **extra) -> dict:
    item = {"content_id": cid(lesson, skill, n), "level": LEVEL, "module": MODULE, "lesson": lesson, "skill": skill,
            "title": title, "source": "book"}
    meta = {"edition": EDITION}
    if page is not None:
        meta["book_page"] = page
    meta.update(extra.pop("metadata", None) or {})
    item["metadata"] = meta
    item.update({k: v for k, v in extra.items() if v is not None})
    return item
