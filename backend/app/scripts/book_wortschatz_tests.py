"""Creates the published Wortschatz test sets of the A1–C1 lessons from `app/data/wortschatz/` (services/lesson_skills/book_wortschatz.py).

    python -m app.scripts.book_wortschatz_tests plan [--level A1|A2|B1|B2|C1] [--lessons 1,2]
    python -m app.scripts.book_wortschatz_tests apply --confirm <plan id> [--level A1|A2|B1|B2|C1] [--lessons 1,2]

One exercise set (skill WORTSCHATZ, source "vizu") per test type and lesson, with the stable content_id `<level>wt-LNN-<type>`.
A lesson that already has a set with that content_id is left alone: existing rows are never changed and nothing is deleted
(a published or archived set may carry attempts). `plan` is read-only; `apply` writes one transaction and an audit log entry.
Run `apply` only after a verified backup."""

import argparse
import hashlib
import json

from sqlalchemy import func, select

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.lesson_skill import SKILL_WORTSCHATZ, SkillExercise, SkillExerciseOption, SkillExerciseQuestion
from app.services.lesson_skills import admin as skill_admin
from app.services.lesson_skills import book_wortschatz
from app.services.lms import structure

AUDIT_ACTION = "book_wortschatz_tests"


def _lessons(db, level: str) -> dict:
    course = structure.level_course(db, level)
    module = structure.main_module(db, course) if course else None
    return {lesson.number: lesson for lesson in structure.level_lessons(db, module)} if module else {}


def build_plan(db, levels=book_wortschatz.LEVELS, numbers: list[int] | None = None) -> dict:
    todo, missing = [], []
    for level in levels:
        lessons = _lessons(db, level)
        for number in sorted(book_wortschatz.lessons(level)):
            if numbers and number not in numbers:
                continue
            lesson = lessons.get(number)
            if lesson is None:
                missing.append(f"{level}-{number}")
                continue
            have = set(db.scalars(select(SkillExercise.content_id).where(SkillExercise.lesson_id == lesson.id, SkillExercise.skill == SKILL_WORTSCHATZ)))
            for order, built in enumerate(book_wortschatz.build(level, number)):
                cid = book_wortschatz.content_id(level, number, built["key"])
                if cid not in have:
                    todo.append({"level": level, "lesson": number, "lesson_id": lesson.id, "content_id": cid, "order": order, "set": built})
    key = json.dumps([[t["content_id"], str(t["lesson_id"]), t["set"]] for t in todo] + [missing], sort_keys=True, ensure_ascii=False)
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "todo": todo, "missing_lessons": missing}


def apply(db, plan: dict) -> None:
    last: dict = {}
    for t in plan["todo"]:
        built = t["set"]
        if t["lesson_id"] not in last:
            last[t["lesson_id"]] = int(db.scalar(select(func.max(SkillExercise.order_index)).where(
                SkillExercise.lesson_id == t["lesson_id"], SkillExercise.skill == SKILL_WORTSCHATZ)) or 0)
        exercise = SkillExercise(lesson_id=t["lesson_id"], skill=SKILL_WORTSCHATZ, title=built["title"], instruction=built["instruction"],
                                 source=built["source"], content_id=t["content_id"], order_index=last[t["lesson_id"]] + 1 + t["order"], is_published=True)
        db.add(exercise)
        db.flush()
        for position, q in enumerate(skill_admin.validate_questions(built["questions"]), start=1):
            row = SkillExerciseQuestion(exercise_id=exercise.id, question=q["question"], question_type=q["question_type"], points=q["points"],
                                        explanation=q["explanation"], config=q["config"], order_index=position)
            db.add(row)
            db.flush()
            for n, option in enumerate(q["options"], start=1):
                db.add(SkillExerciseOption(question_id=row.id, option_text=option["text"], is_correct=option["is_correct"], order_index=n))
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: {len(plan['todo'])} Wortschatz test sets created")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--level", choices=book_wortschatz.LEVELS, help="default: every level")
    ap.add_argument("--lessons", help="comma list, default: every lesson of the data file")
    ap.add_argument("--confirm")
    args = ap.parse_args()
    levels = (args.level,) if args.level else book_wortschatz.LEVELS
    numbers = [int(x) for x in args.lessons.split(",")] if args.lessons else None
    db = SessionLocal()
    try:
        plan = build_plan(db, levels, numbers)
        questions = sum(len(t["set"]["questions"]) for t in plan["todo"])
        print(f"plan {plan['id']}: {len(plan['todo'])} sets ({questions} questions) to create, lessons without a lesson row: {plan['missing_lessons']}")
        per: dict[str, list[int]] = {}
        for t in plan["todo"]:
            row = per.setdefault(f"{t['level']} lesson {t['lesson']:>2}", [0, 0])
            row[0] += 1
            row[1] += len(t["set"]["questions"])
        for name, (sets, count) in per.items():
            print(f"  {name}: {sets} sets, {count} questions")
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
