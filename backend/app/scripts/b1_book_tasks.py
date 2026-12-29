"""Creates the hand-in task rows of the A1 / A2 / B1 / C1 book-page lessons, so the existing teacher panel, notifications and 100-point result work for them.

    python -m app.scripts.b1_book_tasks plan [--level A1|A2|B1|B2|C1] [--lessons 1,2]
    python -m app.scripts.b1_book_tasks apply --confirm <plan id> [--level A1|A2|B1|B2|C1] [--lessons 1,2]

For every lesson that has `app/data/<level>_pages/lektionNN.layout.json` (default level B1), one row per hand-in task of the layout (Schreiben s1 / s2 -> Writing, grammar
sentences "gram" -> Writing competency GRAMMATIK, C1 Wiederholung transforms "wN_s" -> Writing, Sprechen p1 / p2 -> Speaking SPRECHEN, Frage f1 -> Speaking FRAGE), published, with the stable
content_id `<level>b-LNN-<task>`. The task text itself is the book page: the row only carries a title and a pointer. Nothing is deleted; the first
edition's rows are hidden by the separate archive step. A spoken answer may last `b1_book.RECORDING_SECONDS`: rows still carrying the model default
of 90 seconds (the server refused every longer recording) are raised to it, a length set by hand in the admin panel stays.
Schreiben, Sprechen, Frage and the free Grammatik sentences are also switched to AI evaluation, with the task text of the book page (`app/data/<level>_pages/task_texts.json`,
OCR) as the server-only instruction of the evaluator. `plan` is read-only; `apply` writes one audit log entry.
Run `apply` only after a verified backup."""

import argparse
import hashlib
import json
import re

from sqlalchemy import select

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.lesson_skill import TASK_KIND_FRAGE, TASK_KIND_SPRECHEN
from app.models.speaking import Speaking
from app.models.writing import Writing
from app.services import b1_book
from app.services.lms import structure

AUDIT_ACTION = "b1_book_tasks"
POINTER = "Die Aufgabe steht auf der Buchseite dieser Lektion."


def _titles(data: dict) -> dict[str, str]:
    found: dict[str, str] = {}

    def visit(block: dict, _m) -> None:
        if block.get("type") == "response":
            found[block["id"]] = block.get("title") or block["id"]
        elif block.get("type") == "submit" and block.get("task"):
            unit = re.match(r"w(\d+)_", block["task"])
            found[block["task"]] = f"Wiederholung {unit.group(1)} · Umformen" if unit else f"Grammatik · Lektion {data['lesson']}"

    b1_book._walk(data.get("sections", {}), visit)
    return found


def available_numbers(level: str = "B1") -> list[int]:
    return sorted(int(m.group(1)) for p in b1_book.data_dir(level).glob("lektion*.layout.json") if (m := re.fullmatch(r"lektion(\d+)\.layout\.json", p.name)))


AI_ATTEMPTS = 3
DEFAULT_SECONDS = 90  # Speaking.speaking_time when nobody set it


def _lessons(db, level: str) -> dict:
    course = structure.level_course(db, level)
    module = structure.main_module(db, course) if course else None
    return {lesson.number: lesson for lesson in structure.level_lessons(db, module)} if module else {}


def ai_instructions(number: int, task: str, title: str, level: str = "B1") -> str | None:
    """Server-only evaluator instruction of a hand-in task: the text of its book page(s)."""
    path = b1_book.data_dir(level) / "task_texts.json"
    text = json.loads(path.read_text(encoding="utf-8")).get(str(number), {}).get(task) if path.exists() else None
    if not text:
        return None
    return (f"Quyida kitob sahifasidagi topshiriq matni (OCR, mayda o'qish xatolari bo'lishi mumkin). O'quvchi aynan \"{title}\" (id {task}) "
            f"topshirig'ini bajaradi; javobni shu topshiriq mazmuniga muvofiqligi va grammatik xatolar bo'yicha bahola.\n{text}")


def ai_updates(db, numbers: list[int], level: str = "B1") -> list[dict]:
    """Existing hand-in rows that still need AI evaluation switched on (or whose task text changed)."""
    found = []
    lessons = _lessons(db, level)
    for n in numbers:
        data, lesson = b1_book.layout(n, level), lessons.get(n)
        if data is None or lesson is None:
            continue
        titles = _titles(data)
        for task, kind in b1_book.task_ids(data).items():
            text = ai_instructions(n, task, titles.get(task, task), level)
            if text is None:
                continue
            model = Writing if kind == "writing" else Speaking
            cid = b1_book.task_content_id(n, task, level)
            row = db.scalar(select(model).where(model.lesson_id == lesson.id, model.content_id == cid))
            if row is None or not row.ai_evaluation_enabled or row.ai_instructions != text:
                found.append({"model": model, "lesson_id": lesson.id, "content_id": cid, "text": text})
    return found


def limit_updates(db, numbers: list[int], level: str = "B1") -> list[dict]:
    """Existing Sprechen / Frage rows whose answer limit is still the default (too short for the book's tasks)."""
    found = []
    lessons = _lessons(db, level)
    for n in numbers:
        data, lesson = b1_book.layout(n, level), lessons.get(n)
        if data is None or lesson is None:
            continue
        for task, kind in b1_book.task_ids(data).items():
            if kind == "writing":
                continue
            cid = b1_book.task_content_id(n, task, level)
            row = db.scalar(select(Speaking).where(Speaking.lesson_id == lesson.id, Speaking.content_id == cid))
            if row is not None and row.speaking_time == DEFAULT_SECONDS:
                found.append({"lesson_id": lesson.id, "content_id": cid})
    return found


def build_plan(db, numbers: list[int], level: str = "B1") -> dict:
    lessons = _lessons(db, level)
    todo, missing = [], []
    for n in numbers:
        data, lesson = b1_book.layout(n, level), lessons.get(n)
        if data is None or lesson is None:
            missing.append(n)
            continue
        titles = _titles(data)
        for task, kind in b1_book.task_ids(data).items():
            cid = b1_book.task_content_id(n, task, level)
            model = Writing if kind == "writing" else Speaking
            if db.scalar(select(model.id).where(model.lesson_id == lesson.id, model.content_id == cid)) is None:
                todo.append({"lesson": n, "lesson_id": str(lesson.id), "task": task, "kind": kind, "content_id": cid, "title": titles.get(task, task)})
    ai = ai_updates(db, numbers, level)
    limits = limit_updates(db, numbers, level)
    key = json.dumps([[t["content_id"], t["lesson_id"]] for t in todo] + [missing] + [[a["content_id"], a["text"]] for a in ai] + [[r["content_id"], str(r["lesson_id"])] for r in limits])
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "todo": todo, "missing_lessons": missing, "ai": ai, "limits": limits}


def apply(db, plan: dict) -> None:
    for t in plan["todo"]:
        common = {"lesson_id": t["lesson_id"], "title": t["title"][:255], "instruction": POINTER, "is_published": True, "content_id": t["content_id"],
                  "order_index": 1 if t["task"] in ("s1", "p1", "f1", "gram") else 2}
        if t["kind"] == "writing":
            db.add(Writing(**common, competency="GRAMMATIK" if t["task"] == "gram" else None, min_words=None, max_words=None))
        else:
            db.add(Speaking(**common, topic=t["title"][:255], task_kind=TASK_KIND_FRAGE if t["kind"] == "speaking_frage" else TASK_KIND_SPRECHEN,
                            speaking_time=b1_book.RECORDING_SECONDS))
    db.flush()
    for a in plan["ai"]:
        row = db.scalar(select(a["model"]).where(a["model"].lesson_id == a["lesson_id"], a["model"].content_id == a["content_id"]))
        row.ai_evaluation_enabled, row.ai_instructions, row.max_attempts = True, a["text"], AI_ATTEMPTS
    for r in plan["limits"]:
        db.scalar(select(Speaking).where(Speaking.lesson_id == r["lesson_id"], Speaking.content_id == r["content_id"])).speaking_time = b1_book.RECORDING_SECONDS
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: {len(plan['todo'])} task rows created, AI evaluation on {len(plan['ai'])} rows, "
                                                f"answer limit {b1_book.RECORDING_SECONDS} s on {len(plan['limits'])} rows")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--level", choices=b1_book.LEVELS, default="B1")
    ap.add_argument("--lessons", help="comma list, default: every lesson with a layout")
    ap.add_argument("--confirm")
    args = ap.parse_args()
    numbers = [int(x) for x in args.lessons.split(",")] if args.lessons else available_numbers(args.level)
    db = SessionLocal()
    try:
        plan = build_plan(db, numbers, args.level)
        print(f"plan {plan['id']}: {len(plan['todo'])} task rows to create, lessons without layout / lesson row: {plan['missing_lessons']}, AI evaluation to switch on: {len(plan['ai'])}, answer limit to raise: {len(plan['limits'])}")
        for t in plan["todo"]:
            print(f"  lesson {t['lesson']:>2}  {t['kind']:<15} {t['content_id']}  {t['title']}")
        if args.stage == "apply":
            if args.confirm != plan["id"]:
                raise SystemExit("--confirm must be the plan id printed by `plan` (the data changed if it differs) - nothing written")
            apply(db, plan)
            print("applied")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
