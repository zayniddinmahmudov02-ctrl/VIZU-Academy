"""Hide the A1 / B1 first edition ("vizu-a1-…" / "vizu-b1-…") of the book lessons (A1 1-14, B1 1-20) so the book edition ("vizu-a1buch-…" /
"vizu-b1buch-…", import_vizu_deutsch_a1_buch --level) replaces it.

    python -m app.scripts.a1_buch_archive_first_edition [--level B1 [--lessons 1,2]] plan
    python -m app.scripts.a1_buch_archive_first_edition [--level B1] apply --confirm <plan id> --archive-dir DIR
    python -m app.scripts.a1_buch_archive_first_edition [--level B1] restore --archive-dir DIR --confirm <plan id>

Nothing is deleted. Per lesson (<level> -> module 1 -> the book's lessons):
* every Lesen / Hören / Schreiben / Sprechen / Frage / Grammatik / Wortschatz / exercise row whose content_id starts with "vizu-a1-" becomes
  unpublished, its title "[Archiv] …" and its content_id "archiv-<stamp>-<old id>" (student attempts / submissions stay attached to the row);
* the Einführung / Zusammenfassung texts of the first edition are cleared (the A1 Einführung slot now shows "Frage des Themas");
* image resources of the lesson that are published and are not part of the book edition (the first edition's cover pictures) are unpublished.
The original values go to DIR/archive.jsonl first (restore puts them back); an audit log entry is written. Run it BEFORE the book import
(`import_vizu_deutsch_a1_buch --modules 1 … --publish`) and after a verified backup. Student data, sales and other levels are never touched."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.grammar import Grammar
from app.models.lesson import Lesson
from app.models.lesson_skill import SkillExercise
from app.models.listening import Listening
from app.models.lms import LearningResource, LessonCompetency
from app.models.reading import Reading
from app.models.speaking import Speaking
from app.models.vocabulary import Vocabulary
from app.models.writing import Writing
from app.scripts import import_vizu_deutsch_a1 as first

AUDIT_ACTION = "a1_buch_archive_first_edition"  # B1: "b1_buch_archive_first_edition"
CONTENT = (("readings", Reading), ("listenings", Listening), ("writings", Writing), ("speakings", Speaking), ("grammars", Grammar),
           ("vocabularies", Vocabulary), ("skill_exercises", SkillExercise))
ARCHIVE_PREFIX = "archiv-"
EDITIONS = {
    "A1": {"first": "vizu-a1-", "book": "vizu-a1buch-", "package": "vizu_deutsch_a1_buch", "prefix": "modul", "lessons": 14},
    "B1": {"first": "vizu-b1-", "book": "vizu-b1buch-", "package": "vizu_deutsch_b1_buch", "prefix": "unterricht", "lessons": 20},
}
EDITION = EDITIONS["A1"]
ONLY_LESSONS: set[int] | None = None  # --lessons: archive only these lessons (staged roll-out)
FIRST_PREFIX, BOOK_PREFIX = EDITION["first"], EDITION["book"]
TEXT_COMPETENCIES = ("EINFUEHRUNG", "ZUSAMMENFASSUNG")


def use_level(level: str) -> None:
    global EDITION, FIRST_PREFIX, BOOK_PREFIX, AUDIT_ACTION
    EDITION = EDITIONS[level]
    FIRST_PREFIX, BOOK_PREFIX = EDITION["first"], EDITION["book"]
    AUDIT_ACTION = f"{level.lower()}_buch_archive_first_edition"
    first.set_level(level)


def _book_titles() -> set[str]:
    """Titles of the book edition's page images / audio resources (never hidden here)."""
    titles = set()
    for n in range(1, EDITION["lessons"] + 1):
        try:
            mod = first.importlib.import_module(f"app.scripts.{EDITION['package']}.{EDITION['prefix']}_{n:02d}")
        except ModuleNotFoundError:  # a lesson the book edition does not have yet
            continue
        titles |= {i[2] for i in getattr(mod, "IMAGES", [])} | {i[2] for i in getattr(mod, "RESOURCE_AUDIO", [])}
    return titles


def lessons(db) -> list[Lesson]:
    return [lesson for n in range(1, EDITION["lessons"] + 1) if (ONLY_LESSONS is None or n in ONLY_LESSONS) and (lesson := first.lesson_of(db, n)) is not None]


def build_plan(db) -> dict:
    book = _book_titles()
    rows, texts, images, skipped = [], [], [], []
    for lesson in lessons(db):
        for table, model in CONTENT:
            for row in db.scalars(select(model).where(model.lesson_id == lesson.id)):
                cid = row.content_id or ""
                if cid.startswith(FIRST_PREFIX):
                    rows.append((lesson, table, model, row))
                elif not cid.startswith((BOOK_PREFIX, ARCHIVE_PREFIX)):
                    skipped.append(f"{table} {row.id} content_id={cid!r}")
        for comp in db.scalars(select(LessonCompetency).where(LessonCompetency.lesson_id == lesson.id, LessonCompetency.kind.in_(TEXT_COMPETENCIES))):
            if (comp.body or "").strip():
                texts.append((lesson, comp))
        for res in db.scalars(select(LearningResource).where(LearningResource.lesson_id == lesson.id, LearningResource.resource_type == "IMAGE")):
            if res.is_published and res.title not in book:
                images.append((lesson, res))
    key = json.dumps(sorted([[t, str(r.id)] for _, t, _, r in rows] + [[c.kind, str(c.id)] for _, c in texts] + [["image", str(r.id)] for _, r in images]))
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "rows": rows, "texts": texts, "images": images, "skipped": skipped}


def print_plan(plan: dict) -> None:
    per: dict[int, dict] = {}
    for lesson, table, _, row in plan["rows"]:
        per.setdefault(lesson.number, {}).setdefault(table, [0, 0])[0] += 1
        per[lesson.number][table][1] += 1 if row.is_published else 0
    print(f"plan {plan['id']}: {len(plan['rows'])} first-edition rows to archive, {len(plan['texts'])} text(s) to clear, {len(plan['images'])} image(s) to hide")
    for n in sorted(per):
        print(f"  lesson {n:>2}: " + ", ".join(f"{t} {c[0]} ({c[1]} published)" for t, c in per[n].items()))
    for lesson, comp in plan["texts"][:3]:
        print(f"  text  lesson {lesson.number} {comp.kind} ({len(comp.body)} chars)")
    if plan["skipped"]:
        print(f"  left alone (not first edition): {len(plan['skipped'])}")
        for s in plan["skipped"][:10]:
            print(f"    {s}")


def apply(db, plan_id: str, archive_dir: Path) -> None:
    plan = build_plan(db)
    if plan["id"] != plan_id:
        raise SystemExit(f"plan changed (now {plan['id']}): run plan again — nothing written")
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / "plan-id.txt").write_text(plan_id + "\n", encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    with open(archive_dir / "archive.jsonl", "a", encoding="utf-8") as fh:
        def keep(rec: dict) -> None:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

        for lesson, table, model, row in plan["rows"]:
            title = getattr(row, "title", None)
            keep({"kind": "row", "table": table, "id": str(row.id), "title": title, "content_id": row.content_id, "is_published": row.is_published})
            row.is_published = False
            if title and not title.startswith("[Archiv]"):
                row.title = f"[Archiv] {title}"[:255]
            row.content_id = f"{ARCHIVE_PREFIX}{stamp}-{row.content_id}"[:120]
        for lesson, comp in plan["texts"]:
            keep({"kind": "text", "id": str(comp.id), "competency": comp.kind, "body": comp.body})
            comp.body = None
        for lesson, res in plan["images"]:
            keep({"kind": "image", "id": str(res.id), "title": res.title, "is_published": True})
            res.is_published = False
        db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan_id}: {len(plan['rows'])} rows archived, {len(plan['texts'])} texts cleared, {len(plan['images'])} images hidden; originals in {archive_dir}")
    print(f"applied plan {plan_id}: {len(plan['rows'])} rows archived, {len(plan['texts'])} texts cleared, {len(plan['images'])} images hidden; originals: {archive_dir / 'archive.jsonl'}")


def restore(db, archive_dir: Path, confirm: str) -> None:
    records = [json.loads(line) for line in (archive_dir / "archive.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    if confirm != (archive_dir / "plan-id.txt").read_text(encoding="utf-8").strip():
        raise SystemExit("--confirm must be the plan id of the apply run (archive_dir/plan-id.txt) — nothing written")
    models = dict(CONTENT)
    for r in records:
        if r["kind"] == "row":
            row = db.get(models[r["table"]], r["id"])
            if row is not None:
                row.is_published, row.content_id = r["is_published"], r["content_id"]
                if r.get("title") is not None:
                    row.title = r["title"]
        elif r["kind"] == "text":
            comp = db.get(LessonCompetency, r["id"])
            if comp is not None:
                comp.body = r["body"]
        elif r["kind"] == "image":
            res = db.get(LearningResource, r["id"])
            if res is not None:
                res.is_published = r["is_published"]
    db.commit()
    write_audit(db, None, AUDIT_ACTION + "_restore", details=f"{len(records)} records restored from {archive_dir}")
    print(f"restored {len(records)} records")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--level", choices=sorted(EDITIONS), default="A1")
    parser.add_argument("--lessons", help="only these lessons, comma separated, e.g. 1 or 1,2,3 (default: all lessons of the book)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--archive-dir", required=True)
    r = sub.add_parser("restore")
    r.add_argument("--archive-dir", required=True)
    r.add_argument("--confirm", required=True, help="the plan id of the apply run")
    args = parser.parse_args()
    use_level(args.level)
    global ONLY_LESSONS
    ONLY_LESSONS = {int(x) for x in args.lessons.split(",")} if args.lessons else None
    db = SessionLocal()
    try:
        if args.cmd == "plan":
            print_plan(build_plan(db))
        elif args.cmd == "apply":
            apply(db, args.confirm, Path(args.archive_dir))
        else:
            restore(db, Path(args.archive_dir), args.confirm)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
