"""Brings lesson titles / descriptions up to the contents pages of the owner's new books (VIZU-Deutsch A1 / A2, 2026-12).

    python -m app.scripts.book_lesson_titles plan [--reverse]
    python -m app.scripts.book_lesson_titles apply --confirm <plan id> [--reverse]

Only `lessons.title` / `lessons.description`: no ids, numbers, content or progress. A row is changed only while it still holds the old value
listed here (a text edited in the admin since then is left alone and reported). `--reverse` puts the old values back. `plan` is read-only;
`apply` writes one audit log entry."""

import argparse
import hashlib
import json

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.services.lms import structure

AUDIT_ACTION = "book_lesson_titles"

# (level, lesson number, column, old, new)
CHANGES = [
    ("A1", 5, "title", "Warum stellt man in Deutschland die Uhr um?", "Mein Tagesablauf"),
    ("A1", 5, "description", "Thema: Warum stellt man in Deutschland die Uhr um? · Grammatik: Ja/Nein-Fragen · W-Fragen · Die Uhrzeiten",
     "Thema: Mein Tagesablauf · Grammatik: Fragesätze und Uhrzeiten"),
    ("A1", 6, "title", "Was essen die Deutschen?", "Essen und Trinken"),
    ("A1", 6, "description", "Thema: Was essen die Deutschen? · Grammatik: Modalverben · nicht und kein", "Thema: Essen und Trinken · Grammatik: Modalverben · nicht und kein"),
    ("A1", 13, "title", "Termine und Alltag in Deutschland", "Termine und Alltag"),
    ("A1", 13, "description", "Thema: Termine und Alltag in Deutschland · Grammatik: Modalverben im Präteritum", "Thema: Termine und Alltag · Grammatik: Modalverben im Präteritum"),
    ("A2", 14, "description", "Wiederholung — im Buch (Inhaltsverzeichnis) ohne eigene Seiten.", "Thema: Wiederholung · Grammatik: Alle grammatischen Themen"),
]


def _lessons(db, level: str) -> dict:
    course = structure.level_course(db, level)
    module = structure.main_module(db, course) if course else None
    return {lesson.number: lesson for lesson in structure.level_lessons(db, module)} if module else {}


def build_plan(db, reverse: bool = False) -> dict:
    todo, done, other = [], [], []
    lessons: dict[str, dict] = {}
    for level, number, column, old, new in CHANGES:
        if reverse:
            old, new = new, old
        if level not in lessons:
            lessons[level] = _lessons(db, level)
        lesson = lessons[level].get(number)
        row = {"level": level, "number": number, "column": column, "old": old, "new": new}
        if lesson is None:
            other.append({**row, "found": None})
            continue
        found = getattr(lesson, column)
        if found == old:
            todo.append({**row, "lesson_id": str(lesson.id), "lesson": lesson})
        elif found == new:
            done.append(row)
        else:
            other.append({**row, "found": found})
    key = json.dumps([[t["lesson_id"], t["column"], t["old"], t["new"]] for t in todo], ensure_ascii=False)
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "todo": todo, "done": done, "other": other}


def print_plan(plan: dict) -> None:
    print(f"plan {plan['id']}: {len(plan['todo'])} change(s), {len(plan['done'])} already in place, {len(plan['other'])} left alone")
    for t in plan["todo"]:
        print(f"  {t['level']} {t['number']:>2} {t['column']}: {t['old']!r} -> {t['new']!r}")
    for o in plan["other"]:
        print(f"  left alone {o['level']} {o['number']} {o['column']}: now {o['found']!r}")


def apply(db, plan: dict) -> None:
    for t in plan["todo"]:
        setattr(t["lesson"], t["column"], t["new"])
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: {len(plan['todo'])} lesson title / description change(s)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--confirm")
    ap.add_argument("--reverse", action="store_true")
    args = ap.parse_args()
    db = SessionLocal()
    try:
        plan = build_plan(db, args.reverse)
        print_plan(plan)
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
