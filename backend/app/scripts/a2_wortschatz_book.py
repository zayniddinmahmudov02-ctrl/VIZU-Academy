"""A2 (owner, 2026-11-30): the book's word lists of lessons 5-13 in the lesson Wortschatz (German - Uzbek, linked to the Wörterbuch like the
other lesson words), and the stored A2 lesson progress recomputed for the new completion rule (Lesen, Hören, Schreiben, Sprechen only;
lms/progress.CORE_COMPETENCIES). Default is the read-only plan.

    python -m app.scripts.a2_wortschatz_book plan
    python -m app.scripts.a2_wortschatz_book apply --confirm <plan id> --report <file.json>

Words: app/data/a2_wortliste.json. A word the lesson already shows (same article + word) is not added again; empty grammar fields and the
example are filled only from a verified Wörterbuch entry (services/lesson_skills/wortschatz.enrichment). The six words of lesson 9 whose
"translation" was a German explanation get the Uzbek word in front of it (only while it still reads exactly like that).
Progress: every A2 progress row is recomputed; a lesson that is stored as completed is never taken back (reported, left alone).
Idempotent. Nothing is deleted. Take a DB backup before apply."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.models.user import User
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.module import Module
from app.models.student_progress import StudentProgress
from app.models.vocabulary import Vocabulary
from app.services.lesson_skills import wortschatz
from app.services.lms import progress as lms_progress

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "a2_wortliste.json"
LEVEL = "A2"


def load_data(path: Path = DATA_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _lessons(db: Session) -> dict[int, Lesson]:
    rows = db.scalars(select(Lesson).join(Module, Lesson.module_id == Module.id).join(Course, Module.course_id == Course.id)
                      .where(Course.level == LEVEL, ~Lesson.title.startswith("[Archiv]")))
    out: dict[int, Lesson] = {}
    for lesson in rows:
        if lesson.number in out:
            raise RuntimeError(f"two {LEVEL} lessons with number {lesson.number} — nothing was changed")
        out[lesson.number] = lesson
    return out


def _key(article: str | None, word: str) -> tuple[str, str]:
    return wortschatz._norm(article), wortschatz._norm(word)


def _words(db: Session, data: dict) -> tuple[list[dict], list[tuple[Vocabulary, dict]], list[str]]:
    lessons = _lessons(db)
    create, update, problems = [], [], []
    for number_text, block in sorted(data["lessons"].items(), key=lambda kv: int(kv[0])):
        lesson = lessons.get(int(number_text))
        if lesson is None:
            problems.append(f"lesson {number_text} not found")
            continue
        existing = list(db.scalars(select(Vocabulary).where(Vocabulary.lesson_id == lesson.id)))
        shown = {_key(v.article, v.german_word) for v in existing if v.is_published}
        ids = {v.content_id for v in existing}
        for position, word in enumerate(block["words"], start=1):
            content_id = f"vizu-a2buch-l{lesson.number:02d}-wort-{position:03d}"
            key = _key(word["article"], word["german_word"])
            if content_id in ids or key in shown:
                continue
            shown.add(key)
            create.append({**word, "lesson_id": lesson.id, "lesson": lesson.number, "page": block["page"], "content_id": content_id, "position": position})
        for item in data["bilingual"]:
            if item["lesson"] != number_text:
                continue
            for v in existing:
                if v.is_published and _key(v.article, v.german_word) == _key(item["article"], item["german_word"]) and v.translation == item["old"]:
                    update.append((v, item))
    return create, update, problems


def _progress(db: Session) -> list[dict]:
    lessons = {lesson.id: lesson for lesson in _lessons(db).values()}
    out = []
    for row in db.scalars(select(StudentProgress).where(StudentProgress.lesson_id.in_(list(lessons)))
                          .order_by(StudentProgress.user_id, StudentProgress.lesson_id)).all():
        out.append({"user_id": row.user_id, "lesson_id": row.lesson_id, "lesson": lessons[row.lesson_id].number, "completed": bool(row.lesson_completed),
                    "total": row.competencies_total, "done": row.competencies_completed})
    return out


def build_plan(db: Session, data: dict | None = None) -> dict:
    data = data or load_data()
    create, update, problems = _words(db, data)
    progress = _progress(db)
    new_completed, kept = 0, 0
    for p in progress:
        user, lesson = db.get(User, p["user_id"]), db.get(Lesson, p["lesson_id"])
        state = lms_progress.compute(db, user, lesson)
        p["would"] = bool(state["completed"])
        new_completed += int(state["completed"] and not p["completed"])
        kept += int(p["completed"] and not state["completed"])
    db.rollback()  # compute() may create missing competency rows: the plan keeps nothing
    per_lesson: dict[int, int] = {}
    for w in create:
        per_lesson[w["lesson"]] = per_lesson.get(w["lesson"], 0) + 1
    state = {"create": [w["content_id"] + w["translation"] for w in create], "update": [item["new"] for _v, item in update]}
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "create": per_lesson, "update": len(update),
            "progress_rows": len(progress), "newly_completed": new_completed, "completed_kept": kept, "problems": problems}


def apply_plan(db: Session, confirm: str, data: dict | None = None) -> dict:
    data = data or load_data()
    plan = build_plan(db, data)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} — nothing was changed")
    if plan["problems"]:
        raise RuntimeError(f"STOP — {plan['problems']} — nothing was changed")
    create, update, _ = _words(db, data)
    index = wortschatz.entry_index(db)
    report = {"plan_id": plan["plan_id"], "created": [], "updated": [], "progress": []}
    try:
        for w in create:
            sources = {"german_word": f"book:p.{w['page']}", "translation": w["source"]}
            row = Vocabulary(lesson_id=w["lesson_id"], german_word=w["german_word"], article=w["article"], plural=w["plural"], translation=w["translation"],
                             content_id=w["content_id"], order_index=w["position"], is_published=True)
            entry = wortschatz.match_entry(index, row)
            if entry is not None:
                row.dictionary_entry_id = entry.id
            for column, (value, source) in wortschatz.enrichment(row, entry).items():
                setattr(row, column, value)
                sources[column] = source
            if w["plural"]:
                sources["plural"] = sources["german_word"]
            row.data_sources = sources
            db.add(row)
            db.flush()
            report["created"].append({"id": str(row.id), "content_id": row.content_id, "linked": entry is not None})
        for row, item in update:
            report["updated"].append({"id": str(row.id), "from": row.translation, "to": item["new"]})
            row.translation = item["new"]
            row.data_sources = {**(row.data_sources or {}), "translation": "vizu"}
        db.commit()
    except Exception:
        db.rollback()
        raise
    for p in _progress(db):
        user, lesson = db.get(User, p["user_id"]), db.get(Lesson, p["lesson_id"])
        completes = bool(lms_progress.compute(db, user, lesson)["completed"])
        db.rollback()
        if p["completed"] and not completes:
            continue  # a completed lesson is never taken back
        state = lms_progress.sync_lesson(db, p["user_id"], p["lesson_id"])
        report["progress"].append({"user_id": str(p["user_id"]), "lesson": p["lesson"], "before": [p["completed"], p["done"], p["total"]],
                                   "after": [state["completed"], state["competencies_completed"], state["competencies_total"]]})
    write_audit(db, actor_id=None, action="a2_wortschatz_book",
                details=f"plan={plan['plan_id']}; words added {len(report['created'])}, translations {len(report['updated'])}, progress rows {len(report['progress'])}")
    return report


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage")
    sub.add_parser("plan")
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if (args.stage or "plan") == "plan":
                p = build_plan(db)
                print(f"A2 Wortschatz + progress — plan id {p['plan_id']}")
                print(f"  words to add per lesson: {p['create']} (total {sum(p['create'].values())}); bilingual translations: {p['update']}")
                print(f"  progress rows {p['progress_rows']}: newly completed {p['newly_completed']}, completed and kept as they are {p['completed_kept']}")
                if p["problems"]:
                    print(f"  PROBLEMS: {p['problems']}")
                print("READ-ONLY: nothing was changed.")
            else:
                if args.report.exists():
                    raise RuntimeError(f"{args.report} already exists — nothing was changed")
                report = apply_plan(db, args.confirm)
                args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"words added {len(report['created'])} (linked to the Wörterbuch {sum(c['linked'] for c in report['created'])}), "
                      f"translations {len(report['updated'])}, progress rows recomputed {len(report['progress'])}, "
                      f"now completed {sum(1 for x in report['progress'] if x['after'][0] and not x['before'][0])}; report {args.report}")
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
