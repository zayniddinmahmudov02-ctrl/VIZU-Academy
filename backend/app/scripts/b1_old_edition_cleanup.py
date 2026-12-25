"""Remove the earlier editions of a level (B1, A1, A2) now that the book-page lessons (b1_book, content ids "<level>b-…") replace them.

    python -m app.scripts.b1_old_edition_cleanup plan [--level A1|A2|B1]
    python -m app.scripts.b1_old_edition_cleanup apply --confirm <plan id> --archive-dir DIR [--level A1|A2|B1]

Old rows by level (EDITIONS): B1 "vizu-b1-…"; A1 / A2 the first edition, the text book edition of 2026-12-24 and what was archived then.
A row without a content id (added by hand in the admin) is never deleted, only hidden.

Owner decision 2026-12-25: delete what no student touched, keep student data. Per row of the B1 content tables (Lesen, Hören, Schreiben, Sprechen,
Grammatik, Wortschatz, exercises) of an old edition:
* a row that holds student data (a submission, a writing version, a skill attempt, a learned-word record) or audio of the private Hören storage is
  NOT deleted: it is hidden like the A1 archive does (unpublished, title "[Archiv] …", content_id "archiv-<stamp>-<old id>") and its student
  data stays attached;
* every other row is deleted; its questions / options / answer-key reviews go with it (database cascade).
Never touched: rows "<level>b-…" (book-page edition), videos, Einführung / Zusammenfassung texts, files in the storage folders, other levels, users, sales.
Every deleted / archived row is written to DIR (deleted.jsonl, archived.jsonl) before the change, `plan` is read-only, `apply` needs the plan id
(refuses when the data changed since), runs in one transaction and writes an audit log entry. There is no restore command: take a verified backup first
(the database dump is the way back)."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, select

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.course import Course
from app.models.grammar import Grammar
from app.models.lesson import Lesson
from app.models.lesson_skill import LessonSkillAttempt, SkillExercise
from app.models.listening import Listening
from app.models.listening_audio_archive import ListeningAudioArchive
from app.models.listening_audio_track import ListeningAudioTrack
from app.models.module import Module
from app.models.reading import Reading
from app.models.speaking import Speaking
from app.models.student_speaking import StudentSpeaking
from app.models.student_writing import StudentWriting, StudentWritingVersion
from app.models.vocabulary import Vocabulary, VocabularyUserWord
from app.models.writing import Writing

AUDIT_ACTION = "b1_old_edition_cleanup"
ARCHIVE_PREFIX = "archiv-"
# level -> content id prefixes of the editions the book pages replace
EDITIONS = {"B1": ("vizu-b1-",), "A1": ("vizu-a1", ARCHIVE_PREFIX), "A2": ("vizu-a2", ARCHIVE_PREFIX)}
CONTENT = (("readings", Reading), ("listenings", Listening), ("writings", Writing), ("speakings", Speaking), ("grammars", Grammar),
           ("vocabularies", Vocabulary), ("skill_exercises", SkillExercise))

# (table, model, column on the student-data table): a row of the content table that appears there must be kept
GUARDS = {
    "writings": ((StudentWriting, "writing_id"), (StudentWritingVersion, "writing_id")),
    "speakings": ((StudentSpeaking, "speaking_id"),),
    "skill_exercises": ((LessonSkillAttempt, "exercise_id"),),
    "listenings": ((LessonSkillAttempt, "listening_id"), (ListeningAudioTrack, "listening_id"), (ListeningAudioArchive, "listening_id")),
    "vocabularies": ((VocabularyUserWord, "vocabulary_id"),),
}


def b1_lessons(db, lesson_ids=None, level: str = "B1") -> list[Lesson]:
    stmt = select(Lesson).join(Module, Module.id == Lesson.module_id).join(Course, Course.id == Module.course_id).where(Course.level == level)
    if lesson_ids is not None:
        stmt = stmt.where(Lesson.id.in_(lesson_ids))
    return list(db.scalars(stmt.order_by(Lesson.number)))


def hand_made_archive(row) -> bool:
    """A hand-added row that an earlier run hid ("archiv-<stamp>-<row id>", no edition id inside): it stays hidden, a later run must not delete it."""
    cid = row.content_id or ""
    return cid.startswith(ARCHIVE_PREFIX) and "vizu-" not in cid


def protected_ids(db, table: str, ids: list) -> set:
    """Ids of `ids` that student data (or private audio) refers to."""
    found: set = set()
    for model, column in GUARDS.get(table, ()):
        col = getattr(model, column)
        found |= set(db.scalars(select(col).where(col.in_(ids)).distinct())) if ids else set()
    return found


def build_plan(db, lesson_ids=None, level: str = "B1") -> dict:
    old, new = EDITIONS[level], f"{level.lower()}b-"
    delete_rows, keep_rows, other = [], [], []
    for lesson in b1_lessons(db, lesson_ids, level):
        for table, model in CONTENT:
            everything = list(db.scalars(select(model).where(model.lesson_id == lesson.id)))
            rows = [r for r in everything if (r.content_id or "").startswith(old) and not hand_made_archive(r)]
            guarded = protected_ids(db, table, [r.id for r in rows])
            for r in rows:
                if r.id not in guarded:
                    delete_rows.append((lesson.number, table, model, r))
                elif not ((r.content_id or "").startswith(ARCHIVE_PREFIX) and not r.is_published):  # already hidden: leave it
                    keep_rows.append((lesson.number, table, model, r))
            if level != "B1":  # hand-made rows of the old lessons: hidden, never deleted
                keep_rows += [(lesson.number, table, model, r) for r in everything if not r.content_id and r.is_published]
            other += [r for r in everything if not (r.content_id or "").startswith((*old, new, ARCHIVE_PREFIX))]
    key = json.dumps(sorted([["del", t, str(r.id)] for _, t, _, r in delete_rows] + [["keep", t, str(r.id)] for _, t, _, r in keep_rows]))
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "delete": delete_rows, "keep": keep_rows, "other": other}


def print_plan(plan: dict) -> None:
    print(f"plan {plan['id']}: {len(plan['delete'])} first-edition rows to DELETE, {len(plan['keep'])} to KEEP hidden (student data attached)")
    per: dict[str, list[int]] = {}
    for _, table, _, _ in plan["delete"]:
        per.setdefault(table, [0, 0])[0] += 1
    for _, table, _, _ in plan["keep"]:
        per.setdefault(table, [0, 0])[1] += 1
    for table, (d, k) in per.items():
        print(f"  {table:<16} delete {d:>4}   keep (archive) {k:>3}")
    print(f"  rows of other content ids left alone: {len(plan['other'])}")
    for number, table, _, row in plan["keep"]:
        print(f"    keep: lesson {number:>2} {table} {row.content_id}")


def apply(db, plan_id: str, archive_dir: Path, level: str = "B1") -> None:
    plan = build_plan(db, level=level)
    if plan["id"] != plan_id:
        raise SystemExit(f"plan changed (now {plan['id']}): run plan again, nothing written")
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / "plan-id.txt").write_text(plan_id + "\n", encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

    def rec(number, table, row) -> dict:
        return {"lesson": number, "table": table, "id": str(row.id), "title": getattr(row, "title", None), "content_id": row.content_id,
                "is_published": row.is_published}

    with open(archive_dir / "deleted.jsonl", "a", encoding="utf-8") as gone, open(archive_dir / "archived.jsonl", "a", encoding="utf-8") as kept:
        for number, table, _, row in plan["delete"]:
            gone.write(json.dumps(rec(number, table, row), ensure_ascii=False) + "\n")
        for number, table, _, row in plan["keep"]:
            kept.write(json.dumps(rec(number, table, row), ensure_ascii=False) + "\n")
    for number, table, _, row in plan["keep"]:
        row.is_published = False
        title = getattr(row, "title", None)
        if title and not title.startswith("[Archiv]"):
            row.title = f"[Archiv] {title}"[:255]
        row.content_id = f"{ARCHIVE_PREFIX}{stamp}-{row.content_id or row.id}"[:120]
    by_model: dict = {}
    for _, table, model, row in plan["delete"]:
        by_model.setdefault((table, model), []).append(row.id)
    for (table, model), ids in by_model.items():
        # the last guard: never delete a row student data refers to, whatever the plan said
        still = protected_ids(db, table, ids)
        if still:
            db.rollback()
            raise SystemExit(f"{table}: student data appeared during apply ({len(still)} rows), nothing written, run plan again")
        db.execute(delete(model).where(model.id.in_(ids)))
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan_id}: {len(plan['delete'])} rows deleted, {len(plan['keep'])} archived; list in {archive_dir}")
    print(f"applied plan {plan_id}: {len(plan['delete'])} rows deleted, {len(plan['keep'])} archived (student data kept); lists in {archive_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--level", choices=tuple(EDITIONS), default="B1")
    a = sub.add_parser("apply")
    a.add_argument("--level", choices=tuple(EDITIONS), default="B1")
    a.add_argument("--confirm", required=True)
    a.add_argument("--archive-dir", required=True)
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.cmd == "plan":
            print_plan(build_plan(db, level=args.level))
        else:
            apply(db, args.confirm, Path(args.archive_dir), args.level)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
