"""Creates the hand-in task rows of the B1 book-page lessons, so the existing teacher panel, notifications and 100-point result work for them.

    python -m app.scripts.b1_book_tasks plan [--lessons 1,2]
    python -m app.scripts.b1_book_tasks apply --confirm <plan id> [--lessons 1,2]

For every lesson that has `app/data/b1_pages/lektionNN.layout.json`, one row per hand-in task of the layout (Schreiben s1 / s2 -> Writing, grammar
sentences "gram" -> Writing competency GRAMMATIK, Sprechen p1 / p2 -> Speaking SPRECHEN, Frage f1 -> Speaking FRAGE), published, with the stable
content_id `b1b-LNN-<task>`. The task text itself is the book page: the row only carries a title and a pointer. Existing rows are never changed,
nothing is deleted; the first edition's rows are hidden by the separate archive step. `plan` is read-only; `apply` writes one audit log entry.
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
            found[block["task"]] = f"Grammatik · Lektion {data['lesson']}"

    b1_book._walk(data.get("sections", {}), visit)
    return found


def available_numbers() -> list[int]:
    return sorted(int(m.group(1)) for p in b1_book.DATA_DIR.glob("lektion*.layout.json") if (m := re.fullmatch(r"lektion(\d+)\.layout\.json", p.name)))


def build_plan(db, numbers: list[int]) -> dict:
    course = structure.level_course(db, "B1")
    module = structure.main_module(db, course) if course else None
    lessons = {lesson.number: lesson for lesson in structure.level_lessons(db, module)} if module else {}
    todo, missing = [], []
    for n in numbers:
        data, lesson = b1_book.layout(n), lessons.get(n)
        if data is None or lesson is None:
            missing.append(n)
            continue
        titles = _titles(data)
        for task, kind in b1_book.task_ids(data).items():
            cid = b1_book.task_content_id(n, task)
            model = Writing if kind == "writing" else Speaking
            if db.scalar(select(model.id).where(model.lesson_id == lesson.id, model.content_id == cid)) is None:
                todo.append({"lesson": n, "lesson_id": str(lesson.id), "task": task, "kind": kind, "content_id": cid, "title": titles.get(task, task)})
    key = json.dumps([[t["content_id"], t["lesson_id"]] for t in todo] + [missing])
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "todo": todo, "missing_lessons": missing}


def apply(db, plan: dict) -> None:
    for t in plan["todo"]:
        common = {"lesson_id": t["lesson_id"], "title": t["title"][:255], "instruction": POINTER, "is_published": True, "content_id": t["content_id"],
                  "order_index": 1 if t["task"] in ("s1", "p1", "f1", "gram") else 2}
        if t["kind"] == "writing":
            db.add(Writing(**common, competency="GRAMMATIK" if t["task"] == "gram" else None, min_words=None, max_words=None))
        else:
            db.add(Speaking(**common, topic=t["title"][:255], task_kind=TASK_KIND_FRAGE if t["kind"] == "speaking_frage" else TASK_KIND_SPRECHEN))
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: {len(plan['todo'])} task rows created")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--lessons", help="comma list, default: every lesson with a layout")
    ap.add_argument("--confirm")
    args = ap.parse_args()
    numbers = [int(x) for x in args.lessons.split(",")] if args.lessons else available_numbers()
    db = SessionLocal()
    try:
        plan = build_plan(db, numbers)
        print(f"plan {plan['id']}: {len(plan['todo'])} task rows to create, lessons without layout / lesson row: {plan['missing_lessons']}")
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
