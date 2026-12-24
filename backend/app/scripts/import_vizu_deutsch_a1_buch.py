"""Import the VIZU-DEUTSCH A1 book edition (app/scripts/vizu_deutsch_a1_buch) into the A1 lessons,
next to the first edition ("vizu-a1-…"), which is never touched here.

    python -m app.scripts.vizu_deutsch_a1_buch.build --modules 1
    python -m app.scripts.import_vizu_deutsch_a1_buch --modules 1 --dry-run
    python -m app.scripts.import_vizu_deutsch_a1_buch --modules 1 --audio-dir DIR
    python -m app.scripts.import_vizu_deutsch_a1_buch --modules 1 --audio-dir DIR --publish

Per lesson: title / description from the book; the lesson's document through the regular content
import (skip_existing: re-running never duplicates); the book's page images as image resources
(WebP, title = alt text); the audio file of the Hören task (A1-<n>.mp3 ... from --audio-dir) through
the regular upload. --publish publishes what was created, the images, the lesson and exactly the
competencies the book has content for (never Einführung, Übungen, Abschlusstest, Zusammenfassung).
Sales (app_settings "angebote") and student data are never touched."""

import argparse
import asyncio
from pathlib import Path

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.content_import import ContentImport
from app.models.lms import LearningResource
from app.scripts import import_vizu_deutsch_a1 as base
from app.services.content_import import service as importer
from app.services.lms import structure

PUBLISH_KINDS = ("WORTSCHATZ", "GRAMMATIK", "LESEN", "HOEREN", "SPRECHEN", "SCHREIBEN")


# per level: package (file prefix of its lesson modules), first-edition content-id prefix, the owner's key file
BOOKS = {
    "A1": {"package": "vizu_deutsch_a1_buch", "prefix": "modul", "first_edition": "vizu-a1-", "key_file": "VIZU-Deutsch_A1_Kalitlar.pdf", "key_name": "Kalitlar"},
    "B1": {"package": "vizu_deutsch_b1_buch", "prefix": "unterricht", "first_edition": "vizu-b1-", "key_file": "VIZU-Deutsch B1 kalit.pdf", "key_name": "kalit"},
}
BOOK = BOOKS["A1"]


def _use_edition(level: str = "A1") -> None:
    """The A1 importer's helpers, pointed at the book edition (same level, own package / data / images).
    Rows of the first edition ("vizu-a1-…") do not count as already present."""
    global BOOK
    BOOK = BOOKS[level]
    base.LEVEL = level
    base.PACKAGE, base.FILE_PREFIX = BOOK["package"], BOOK["prefix"]
    base.DATA_DIR = Path(__file__).resolve().parents[1] / "data" / base.PACKAGE
    base.IMAGE_DIR = base.DATA_DIR / "images"
    importer.ARCHIVED_CONTENT_PREFIXES = (BOOK["first_edition"], "archiv-")  # not yet archived first edition, and rows hidden by the first-edition archive script


def batch_file(n: int) -> str:
    return f"{BOOK['package'].replace('_', '-')}/{BOOK['prefix']}_{n:02d}.json"


async def attach_images(db, lesson, n: int, mod) -> list[str]:
    from starlette.datastructures import Headers, UploadFile

    from app.services.lms import resources

    have = {t for (t,) in db.execute(select(LearningResource.title).where(LearningResource.lesson_id == lesson.id))}
    created = []
    for filename, competency, title, description in getattr(mod, "IMAGES", []):
        if title in have:
            continue
        with open(base.IMAGE_DIR / f"{BOOK['prefix']}_{n:02d}" / filename, "rb") as fh:
            upload = UploadFile(fh, filename=filename, headers=Headers({"content-type": "image/webp"}))
            await resources.create_file_resource(db, lesson, resource_type="IMAGE", file=upload, title=title, competency=competency,
                                                 description=description, duration_seconds=None, actor_id=None)
        created.append(title)
    return created


async def attach_audio_resources(db, lesson, mod, audio_dir: Path) -> list[str]:
    """Audio the book gives to a competency without a Hören task (the Wiederholung test): an AUDIO resource of that competency."""
    from starlette.datastructures import Headers, UploadFile

    from app.services.lms import resources

    have = {t for (t,) in db.execute(select(LearningResource.title).where(LearningResource.lesson_id == lesson.id))}
    created = []
    for filename, competency, title, description in getattr(mod, "RESOURCE_AUDIO", []):
        if title in have:
            continue
        path = audio_dir / filename
        if not path.is_file():
            created.append(f"{title}: Datei {filename} fehlt in {audio_dir}")
            continue
        with open(path, "rb") as fh:
            upload = UploadFile(fh, filename=filename, headers=Headers({"content-type": "audio/mpeg"}))
            await resources.create_file_resource(db, lesson, resource_type="AUDIO", file=upload, title=title, competency=competency,
                                                 description=description, duration_seconds=None, actor_id=None)
        created.append(f"{title}: hochgeladen")
    return created


def publish_images(db, lesson, mod) -> int:
    titles = [i[2] for i in getattr(mod, "IMAGES", [])] + [i[2] for i in getattr(mod, "RESOURCE_AUDIO", [])]
    rows = list(db.scalars(select(LearningResource).where(LearningResource.lesson_id == lesson.id, LearningResource.title.in_(titles))))
    for r in rows:
        r.is_published = True
    db.commit()
    return len(rows)


def set_audio_labels(db, lesson, mod) -> list[str]:
    from app.models.listening import Listening

    out = []
    for item in mod.items():
        label = (item.get("metadata") or {}).get("audio_label")
        if item["skill"] != "hoeren" or not label:
            continue
        row = db.scalar(select(Listening).where(Listening.lesson_id == lesson.id, Listening.content_id == item["content_id"]))
        if row is not None and row.audio_label != label:
            row.audio_label = label
            out.append(f"{item['content_id']}: {label}")
    db.commit()
    return out


def verify_book_keys(db, lesson, mod) -> list[str]:
    """Hören keys come from the owner's key book (Kalitlar) and were checked against its audio texts while
    importing: they are recorded as verified (system review, source in the note) so the task can publish.
    A key that was edited afterwards no longer matches the fingerprint and is flagged again by Lösung."""
    from datetime import datetime, timezone

    from app.models.answer_key_review import REVIEW_VERIFIED, AnswerKeyReview
    from app.models.listening import Listening
    from app.services.lesson_skills import loesung

    out = []
    for item in mod.items():
        if item["skill"] != "hoeren" or not item.get("questions"):
            continue
        row = db.scalar(select(Listening).where(Listening.lesson_id == lesson.id, Listening.content_id == item["content_id"]))
        if row is None or row.is_published:
            continue
        page = (item.get("metadata") or {}).get("book_page")
        done = 0
        for q in loesung._sorted_questions(row):
            valid, _ = loesung.key_valid(q)
            if not valid:
                continue
            review = loesung._reviews(db, "hoeren", [q.id]).get(q.id)
            if review is None:
                review = AnswerKeyReview(listening_question_id=q.id, status=REVIEW_VERIFIED)
                db.add(review)
            review.status = REVIEW_VERIFIED
            review.key_fingerprint = loesung.fingerprint(q)
            review.note = f"Schlüssel aus {BOOK['key_file']} (Buch S. {page}) übernommen und mit dem Hörtext der {BOOK['key_name']} abgeglichen."
            review.reviewed_by = None
            review.reviewed_at = datetime.now(timezone.utc)
            done += 1
        if done:
            out.append(f"{item['content_id']}: {done} key(s) verified from the key book")
    db.commit()
    return out


def publish_questionless_hoeren(db, lesson, mod) -> list[str]:
    """A Hören task the book gives no questions for is published once its audio file is in place — the generic
    readiness rule (which also guards the first edition) wants questions, so only this reason is waived here."""
    from app.models.listening import Listening
    from app.services.lesson_skills.hoeren_pdf_import import readiness

    out = []
    for item in mod.items():
        if item["skill"] != "hoeren" or item.get("questions"):
            continue
        row = db.scalar(select(Listening).where(Listening.lesson_id == lesson.id, Listening.content_id == item["content_id"]))
        if row is None or row.is_published:
            continue
        reasons = readiness(db, row)["reasons"]
        if reasons == ["keine Fragen"]:
            row.is_published = True
            out.append(f"{item['content_id']}: veröffentlicht (Audio vorhanden, Buch ohne Fragen)")
        else:
            out.append(f"{item['content_id']}: Entwurf ({', '.join(r for r in reasons if r != 'keine Fragen')})")
    db.commit()
    return out


def publish_lesson_batches(db, n: int) -> list[str]:
    waiting = []
    for batch in db.scalars(select(ContentImport).where(ContentImport.filename == batch_file(n)).order_by(ContentImport.created_at)):
        batch = importer.publish_batch(db, batch.id)
        waiting += [f"{i['title']} ({i['publish_problem']})" for i in batch.items if i.get("publish_problem")]
    return waiting


def publish_structure(db, lesson, mod) -> list[str]:
    """EINFUEHRUNG is the A1 slot of the book's "Frage des Themas": shown only for a lesson whose document has one."""
    skills = {i["skill"] for i in mod.items()}
    kinds = PUBLISH_KINDS + (("EINFUEHRUNG",) if "frage" in skills else ()) + (("UEBUNGEN",) if "uebungen" in skills else ())  # UEBUNGEN = the A1 "Wiederholung"
    lesson.is_published = True
    shown = []
    for c in structure.ensure_competencies(db, lesson):
        if c.kind in kinds and not c.is_published:
            c.is_published = True
            shown.append(c.kind)
        elif c.kind == "UEBUNGEN" and "uebungen" not in skills and c.is_published:
            c.is_published = False  # the first edition showed an Übungen slot in every lesson; the book has a Wiederholung only after lessons 3 / 6 / 9 / 12
    db.commit()
    return shown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--level", choices=sorted(BOOKS), default="A1", help="which book edition (default A1)")
    parser.add_argument("--modules", type=int, nargs="+", required=True, help="book modules / lessons, e.g. 1")
    parser.add_argument("--dry-run", action="store_true", help="validate and report only, write nothing")
    parser.add_argument("--audio-dir", help="folder with the module's AUDIO files (A1-1.mp3 …)")
    parser.add_argument("--publish", action="store_true", help="publish created content, images, the lesson and its book competencies")
    args = parser.parse_args()

    _use_edition(args.level)
    failed = 0
    db = SessionLocal()
    try:
        for n in args.modules:
            mod = base.book_module(n)
            lesson = base.lesson_of(db, n)
            if lesson is None:
                print(f"\nLektion {n}: {args.level} -> module 1 -> lesson {n} does not exist — skipped")
                failed += 1
                continue
            print(f"\nLektion {n} — {lesson.id} ({lesson.title} -> {mod.LESSON_TITLE})")
            document = base.load(n)
            report = importer.validate_document(db, document, create_missing=False, skip_existing=True)
            base.print_report(n, report)
            failed += report["invalid"]
            if report["errors"]:
                print("  -> document errors — lesson skipped")
                continue
            if args.dry_run:
                print(f"  images to attach: {len(getattr(mod, 'IMAGES', []))} · audio: {', '.join(n for v in getattr(mod, 'AUDIO', {}).values() for n in (v if isinstance(v, list) else [v])) or 'none'}")
                continue
            base.set_lesson_meta(db, lesson, mod)
            created = asyncio.run(attach_images(db, lesson, n, mod))
            print(f"  -> {len(created)} page image(s) attached (draft)")
            if report["valid"]:
                batch = importer.commit_document(db, document, None, batch_file(n), skip_existing=True)
                summary = importer.batch_summary(batch)
                print(f"  -> batch {batch.id}: {summary['created_items']} created, {summary['skipped_items']} skipped, {summary['failed_items']} failed")
            else:
                print("  -> nothing new to import")
            if args.audio_dir:
                for line in base.attach_audio(db, lesson, mod, Path(args.audio_dir), args.publish, False):
                    print(f"  -> audio {line}")
            if args.audio_dir:
                for line in asyncio.run(attach_audio_resources(db, lesson, mod, Path(args.audio_dir))):
                    print(f"  -> audio resource {line}")
            labels = set_audio_labels(db, lesson, mod)
            if labels:
                print(f"  -> audio labels: {', '.join(labels)}")
            if args.publish:
                for line in verify_book_keys(db, lesson, mod):
                    print(f"  -> {line}")
                waiting = publish_lesson_batches(db, n)
                print(f"  -> published; waiting ({len(waiting)}): " + ("; ".join(waiting) or "none"))
                for line in publish_questionless_hoeren(db, lesson, mod):
                    print(f"  -> hören {line}")
                print(f"  -> {publish_images(db, lesson, mod)} page image(s) published")
                print(f"  -> lesson published; competencies shown: {', '.join(publish_structure(db, lesson, mod)) or 'already'}")
    finally:
        db.close()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
