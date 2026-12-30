"""Answers of the A1 / A2 / B1 / B2 book-page lessons: saving the cells, handing in the closed sections, grading them on the server, the hand-in tasks.

* Cells (`tf`, `gap`, `choice`, `text`) on a page or items of an added `quiz` block, the Wortschatz tick and the notes are saved in `B1BookAnswers.answers` (cell id -> text).
* Lesen / Hören are closed (richtig-falsch, gaps): graded here against the server-only keys. A section whose keys are still "unconfirmed"
  (the owner has not checked them) is NEVER shown as right / wrong to the student and counts as "pending"; once the owner sets the status to
  "confirmed" in the keys file the saved answers are graded on the next read, no student action needed.
* Grammatik free sentences, Schreiben, Sprechen and Frage are checked by the AI (teacher may correct). All are handed in through the existing Writing / Speaking tables
  (rows with content_id `<level>b-LNN-<task>`, created by app.scripts.b1_book_tasks), so the teacher panel, notifications and the 100-point
  result of Mein Weg need no second pipeline."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.b1_book import B1BookAnswers
from app.models.speaking import Speaking
from app.models.student_speaking import StudentSpeaking
from app.models.student_writing import StudentWriting
from app.models.writing import Writing
from app.services import b1_book
from app.services.lms import lesson_batch

# a section is closed (graded on the server) when it has cells with a printed answer: richtig / falsch, gaps, a / b / c. A Grammatik of
# free sentences (only `text` cells) is teacher work; "wiederholung" is the Wiederholung page set that follows a few lessons (no points)
CLOSED_SECTIONS = ("lesen", "hoeren", "grammatik", "wiederholung")
GRADED_TYPES = ("tf", "gap", "choice")
MAX_VALUE = 4000
MAX_CELLS = 400


def cells_of(data: dict, section: str | None = None) -> dict[str, str]:
    """cell id -> cell type for one section (or all): tf / gap / text cells and quiz items, the Wortschatz tick ("learned") and the notes of responses."""
    found: dict[str, str] = {}
    sections = data.get("sections") or {}
    for name, items in sections.items():
        if section is not None and name != section:
            continue

        def visit(block: dict, _m: str | None) -> None:
            if block.get("type") in ("page", "quiz"):
                for cell in block.get("cells" if block["type"] == "page" else "items", []):
                    found[cell["id"]] = cell["type"]
            elif block.get("type") == "learned":
                found[block["id"]] = "learned"
            elif block.get("type") in ("response", "notes"):  # `notes` = a free answer box under pages whose cells could not be placed
                found[block["id"]] = "note"

        b1_book._walk(items, visit)
    return found


def graded_ids(data: dict, section: str) -> list[str]:
    return [cid for cid, typ in cells_of(data, section).items() if typ in GRADED_TYPES]


def is_closed(data: dict, section: str) -> bool:
    return section in CLOSED_SECTIONS and bool(graded_ids(data, section))


def row_of(db: Session, user_id: UUID, lesson_id: UUID, create: bool = False) -> B1BookAnswers | None:
    mine = select(B1BookAnswers).where(B1BookAnswers.user_id == user_id)
    row = next(iter(lesson_batch.rows(db, ("book_answers", user_id), mine, B1BookAnswers.lesson_id, lesson_id)), None)
    if row is None and create:
        row = B1BookAnswers(user_id=user_id, lesson_id=lesson_id, answers={}, submitted={})
        db.add(row)
        db.flush()
    return row


def save_answers(db: Session, user_id: UUID, lesson_id: UUID, data: dict, incoming: dict[str, str]) -> B1BookAnswers:
    """Merges the typed cells of a lesson. Unknown ids are refused; the cells of a handed-in closed section are locked."""
    known = cells_of(data)
    if len(incoming) > MAX_CELLS:
        raise HTTPException(status_code=422, detail="B1_TOO_MANY_CELLS")
    row = row_of(db, user_id, lesson_id, create=True)
    # only the graded cells lock: a free sentence / note on the same sheet is handed in separately
    locked = {cid for sec in CLOSED_SECTIONS if sec in (row.submitted or {}) and is_closed(data, sec) for cid in graded_ids(data, sec)}
    merged = dict(row.answers or {})
    for cid, value in incoming.items():
        if cid not in known:
            raise HTTPException(status_code=422, detail="B1_UNKNOWN_CELL")
        if not isinstance(value, str) or len(value) > MAX_VALUE:
            raise HTTPException(status_code=422, detail="B1_BAD_VALUE")
        if cid in locked:
            continue
        if value == "":
            merged.pop(cid, None)
        else:
            merged[cid] = value
    row.answers = merged
    db.commit()
    return row


def submit_closed(db: Session, user_id: UUID, lesson_id: UUID, data: dict, section: str) -> B1BookAnswers:
    if not is_closed(data, section):
        raise HTTPException(status_code=404, detail="B1_SECTION_NOT_AVAILABLE")
    row = row_of(db, user_id, lesson_id, create=True)
    if section not in (row.submitted or {}):
        row.submitted = {**(row.submitted or {}), section: datetime.now(timezone.utc).isoformat()}
        db.commit()
    return row


def _norm(text: str) -> str:
    return " ".join(text.replace("\u00a0", " ").split()).casefold()


def has_grammar_task(data: dict) -> bool:
    """The Grammatik of the lesson also has free sentences handed in as a written task (next to, or instead of, its closed cells)."""
    return b1_book.task_ids(data).get("gram") == "writing"


def grade(number: int, data: dict, section: str, answers: dict) -> dict:
    """Grades one closed section from the saved answers. {"confirmed", "total", "correct", "cells"}; "cells" (right / wrong per cell) is only
    for a confirmed key."""
    keys = b1_book.keys(number, b1_book.level_of(data)) or {}
    confirmed = ((keys.get("sections") or {}).get(section) or {}).get("status") == "confirmed"
    key_answers = keys.get("answers") or {}
    ids = graded_ids(data, section)
    cells, correct = {}, 0
    for cid in ids:
        accept = (key_answers.get(cid) or {}).get("accept") or []
        given = _norm(str(answers.get(cid, "")))
        ok = bool(given) and any(given == _norm(a) for a in accept)
        cells[cid] = ok
        correct += ok
    return {"confirmed": confirmed, "total": len(ids), "correct": correct, "cells": cells if confirmed else None}


def closed_ratio(number: int, data: dict, section: str, row: B1BookAnswers | None) -> tuple[str, float | None]:
    """(status, share 0..1) of a closed section for the 100-point result: not_started | pending_teacher (handed in, keys unconfirmed) | completed."""
    if row is None or section not in (row.submitted or {}):
        return "not_started", None
    g = grade(number, data, section, row.answers or {})
    if not g["confirmed"] or not g["total"]:
        return "pending_teacher", None
    return "completed", g["correct"] / g["total"]


def student_state(db: Session, user_id: UUID, lesson_id: UUID, number: int, data: dict) -> dict:
    row = row_of(db, user_id, lesson_id)
    answers = dict(row.answers) if row else {}
    submitted = dict(row.submitted) if row else {}
    closed = {}
    for sec in CLOSED_SECTIONS:
        if not is_closed(data, sec):
            continue
        if sec in submitted:
            g = grade(number, data, sec, answers)
            closed[sec] = {"submitted": True, "graded": g["confirmed"], "total": g["total"],
                           **({"correct": g["correct"], "cells": g["cells"]} if g["confirmed"] else {})}
        else:
            closed[sec] = {"submitted": False, "graded": False}
    rows = task_rows(db, lesson_id, number, data)
    done = handed_in(db, user_id, lesson_id, number, data)
    return {"answers": answers, "closed": closed, "tasks": {t: {**r, "submitted": t in done} for t, r in rows.items()}}


def task_rows(db: Session, lesson_id: UUID, number: int, data: dict) -> dict[str, dict]:
    """The Writing / Speaking rows of the lesson's hand-in tasks: task id -> {"kind", "id", "ai", "max_attempts"}, a spoken one with `max_seconds`
    (missing rows = tasks not created yet)."""
    wanted = {b1_book.task_content_id(number, t, b1_book.level_of(data)): (t, kind) for t, kind in b1_book.task_ids(data).items()}
    out: dict[str, dict] = {}
    for w in db.scalars(select(Writing).where(Writing.lesson_id == lesson_id, Writing.content_id.in_(wanted), Writing.is_published.is_(True))):
        out[wanted[w.content_id][0]] = {"kind": "writing", "id": str(w.id), "ai": bool(w.ai_evaluation_enabled), "max_attempts": w.max_attempts}
    for s in db.scalars(select(Speaking).where(Speaking.lesson_id == lesson_id, Speaking.content_id.in_(wanted), Speaking.is_published.is_(True))):
        out[wanted[s.content_id][0]] = {"kind": "speaking", "id": str(s.id), "ai": bool(s.ai_evaluation_enabled), "max_attempts": s.max_attempts,
                                          "max_seconds": s.speaking_time}
    return out


def handed_in(db: Session, user_id: UUID, lesson_id: UUID, number: int, data: dict) -> set[str]:
    """Task ids the student has handed in (a submitted writing / speaking row)."""
    rows = task_rows(db, lesson_id, number, data)
    done: set[str] = set()
    w_ids = [r["id"] for r in rows.values() if r["kind"] == "writing"]
    s_ids = [r["id"] for r in rows.values() if r["kind"] == "speaking"]
    by_id = {r["id"]: t for t, r in rows.items()}
    if w_ids:
        for wid in db.scalars(select(StudentWriting.writing_id).where(StudentWriting.user_id == user_id, StudentWriting.writing_id.in_(w_ids),
                                                                       StudentWriting.submitted_at.is_not(None))):
            done.add(by_id[str(wid)])
    if s_ids:
        for sid in db.scalars(select(StudentSpeaking.speaking_id).where(StudentSpeaking.user_id == user_id, StudentSpeaking.speaking_id.in_(s_ids),
                                                                         StudentSpeaking.submitted_at.is_not(None))):
            done.add(by_id[str(sid)])
    return done
