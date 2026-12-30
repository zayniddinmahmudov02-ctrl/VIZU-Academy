"""Adds a prepared folder of books (manifest.json + files) to the Bibliothek.

    python -m app.scripts.medien_books_import plan  <folder>
    python -m app.scripts.medien_books_import apply <folder> --confirm <plan id>

`plan` changes nothing. `apply` creates the missing categories, the books (with cover and audio tracks) and the listed updates of existing books.
Nothing is deleted, and what is there already (the same book file, or the same title) is skipped, so a second run adds nothing. A new book is stored
completely or not at all. Updates of existing books move them to a category and fill EMPTY fields only.

manifest.json — every path is relative to the folder:
    {"categories": [{"name": "Dramen", "sort_order": 14}],
     "books": [{"title", "author", "description", "level", "year", "language", "category": <category name>, "status": "PUBLISHED"|"DRAFT",
                "file": "books/x.pdf" | null, "cover": "covers/x.jpg" | null, "tracks": [{"file": "audio/x/01.mp3", "title": "Track 1"}],
                "readalong": "sync/x.json"}],   # optional: a PDF with exactly one track (services/medien/readalong.py)
     "updates": [{"title": <existing book>, "category", "level", "author", "year", "description"}]}

Take a backup first (database + medien storage)."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.medien import KIND_BOOK, MediaBook, MediaBookTrack, MediaCategory
from app.services.medien import admin, common as c, readalong, tracks

BOOK_FIELDS = ("title", "author", "description", "level", "year", "language", "status")
FILL_FIELDS = ("level", "author", "year", "description")


class ManifestError(ValueError):
    pass


def _norm(title: str | None) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", title or "").casefold())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _source(folder: Path, name: str, sniff, max_bytes: int) -> tuple[Path, str]:
    """A file of the manifest: inside the folder, of an allowed type (by content) and size."""
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ManifestError(f"missing file: {name}")
    if not 0 < path.stat().st_size <= max_bytes:
        raise ManifestError(f"empty or too large: {name}")
    with path.open("rb") as handle:
        ext = sniff(handle.read(64))
    if ext is None:
        raise ManifestError(f"unsupported file format: {name}")
    return path, ext


def _readalong(folder: Path, item: dict) -> dict:
    """The checked sync file of a manifest entry; it needs the PDF whose pages it marks and the one track it was timed on."""
    path = (folder / item["readalong"]).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ManifestError(f"missing file: {item['readalong']}")
    if not str(item.get("file") or "").lower().endswith(".pdf") or len(item.get("tracks", [])) != 1:
        raise ManifestError(f"a read-along book needs a PDF and exactly one track: {item['title']}")
    try:
        return readalong.parse(path.read_bytes())
    except ValueError as exc:
        raise ManifestError(f"bad sync file {item['readalong']}: {exc}") from None


def _load(folder: Path) -> dict:
    return json.loads((folder / "manifest.json").read_text(encoding="utf-8"))


def _existing(db: Session) -> tuple[dict, dict]:
    books = db.scalars(select(MediaBook).order_by(MediaBook.created_at)).all()
    titles: dict[str, list[MediaBook]] = {}
    hashes: dict[str, MediaBook] = {}
    for book in books:
        titles.setdefault(_norm(book.title), []).append(book)
        path = c.file_path(book.file_key)
        if path:
            hashes[_sha256(path)] = book
    return titles, hashes


def _categories(db: Session) -> dict[str, MediaCategory]:
    return {r.slug: r for r in db.scalars(select(MediaCategory).where(MediaCategory.kind == KIND_BOOK))}


def build_plan(db: Session, folder: Path) -> dict:
    manifest = _load(folder)
    titles, hashes = _existing(db)
    categories = _categories(db)
    new_categories = [x for x in manifest.get("categories", []) if admin._slug(x["name"]) not in categories]
    known = set(categories) | {admin._slug(x["name"]) for x in new_categories}

    create, skip, updates = [], [], []
    seen_titles: set[str] = set()
    seen_hashes: set[str] = set()
    for item in manifest.get("books", []):
        title = item["title"]
        key = _norm(title)
        if key in seen_titles:
            raise ManifestError(f"title twice in the manifest: {title}")
        seen_titles.add(key)
        if item.get("category") and admin._slug(item["category"]) not in known:
            raise ManifestError(f"unknown category {item['category']!r}: {title}")
        files: dict = {"file": None, "cover": None, "tracks": []}
        if item.get("file"):
            path, _ = _source(folder, item["file"], c.sniff_book, c.MAX_BOOK_LARGE)
            sha = _sha256(path)
            if sha in seen_hashes:
                raise ManifestError(f"the same book file twice in the manifest: {item['file']}")
            seen_hashes.add(sha)
            files["file"] = sha
            if sha in hashes:
                skip.append({"title": title, "reason": f"same file as “{hashes[sha].title}”"})
                continue
        if key in titles:
            skip.append({"title": title, "reason": "same title exists"})
            continue
        if not item.get("file") and not item.get("tracks"):
            raise ManifestError(f"neither a book file nor audio: {title}")
        if item.get("cover"):
            files["cover"] = _sha256(_source(folder, item["cover"], c.sniff_image, c.MAX_COVER)[0])
        for track in item.get("tracks", []):
            files["tracks"].append(_sha256(_source(folder, track["file"], c.sniff_audio, c.MAX_AUDIO)[0]))
        if item.get("readalong"):
            _readalong(folder, item)
            files["readalong"] = _sha256(folder / item["readalong"])
        create.append({"item": item, "sha": files})

    for change in manifest.get("updates", []):
        matches = titles.get(_norm(change["title"]), [])
        if len(matches) != 1:
            skip.append({"title": change["title"], "reason": f"update: {len(matches)} books with this title"})
            continue
        book, fields = matches[0], {}
        if change.get("category"):
            slug = admin._slug(change["category"])
            if slug not in known:
                raise ManifestError(f"unknown category {change['category']!r}: {change['title']}")
            if slug not in categories or book.category_id != categories[slug].id:
                fields["category"] = change["category"]
        for name in FILL_FIELDS:
            if change.get(name) and not getattr(book, name):
                fields[name] = change[name]
        if fields:
            updates.append({"id": str(book.id), "title": book.title, "fields": fields})

    actions = {"categories": new_categories, "create": create, "updates": updates}
    plan_id = hashlib.sha256(json.dumps(actions, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    return {**actions, "skip": skip, "plan_id": plan_id}


def _store(source: Path, folder: str, ext: str, written: list[Path]) -> tuple[str, int]:
    key = f"{folder}/{uuid4().hex}.{ext}"
    target = c.storage.ROOT / key
    target.parent.mkdir(parents=True, exist_ok=True)
    written.append(target)
    shutil.copyfile(source, target)
    return key, target.stat().st_size


def _create_book(db: Session, folder: Path, item: dict, category_id) -> MediaBook:
    written: list[Path] = []
    try:
        data = {name: item[name] for name in BOOK_FIELDS if item.get(name) is not None}
        data.setdefault("language", "de")
        data.setdefault("status", "DRAFT")
        data["category_id"] = category_id
        book = MediaBook(**admin.clean(db, KIND_BOOK, data))
        if item.get("file"):
            path, ext = _source(folder, item["file"], c.sniff_book, c.MAX_BOOK_LARGE)
            book.file_key, book.file_size = _store(path, "books", ext, written)
            book.file_format, book.original_name = ext, path.name[:255]
            book.page_count = admin.book_pages(c.storage.ROOT / book.file_key)
        if item.get("cover"):
            path, ext = _source(folder, item["cover"], c.sniff_image, c.MAX_COVER)
            book.cover_key, _ = _store(path, "covers", ext, written)
        db.add(book)
        db.flush()
        rows = []
        for position, track in enumerate(item.get("tracks", []), start=1):
            path, ext = _source(folder, track["file"], c.sniff_audio, c.MAX_AUDIO)
            key, size = _store(path, "tracks", ext, written)
            rows.append(MediaBookTrack(book_id=book.id, position=position, title=(track.get("title") or f"Track {position}")[:255], file_key=key,
                                       content_type=c.CONTENT_TYPES[ext], file_size=size, duration_ms=tracks.duration_of(c.storage.ROOT / key)))
            db.add(rows[-1])
        if item.get("readalong"):
            db.flush()  # the track id goes into the sync file
            written.append(readalong.write(book.id, rows[0].id, _readalong(folder, item)))
        db.commit()
    except Exception:
        db.rollback()
        for path in written:
            path.unlink(missing_ok=True)
        raise
    return book


def apply_plan(db: Session, folder: Path, confirm: str) -> dict:
    plan = build_plan(db, folder)
    if plan["plan_id"] != confirm:
        raise ManifestError(f"the plan changed (now {plan['plan_id']}): run plan again")
    actor = SimpleNamespace(id=None)  # audit entries of a script have no user
    for category in plan["categories"]:
        admin.save_category(db, actor, KIND_BOOK, {"name": category["name"], "sort_order": category.get("sort_order", 0)})
    categories = _categories(db)
    category_id = lambda name: str(categories[admin._slug(name)].id) if name else None  # noqa: E731
    created = 0
    for entry in plan["create"]:
        item = entry["item"]
        book = _create_book(db, folder, item, category_id(item.get("category")))
        write_audit(db, None, "medien_book_imported", details=f"{book.id} {book.status} {book.title}"[:900])
        created += 1
        print(f"  + {book.status:9} {book.title}")
    for change in plan["updates"]:
        book = db.get(MediaBook, change["id"])
        fields = dict(change["fields"])
        if "category" in fields:
            fields["category_id"] = category_id(fields.pop("category"))
        for name, value in admin.clean(db, KIND_BOOK, fields, current=book).items():
            setattr(book, name, value)
        db.commit()
        write_audit(db, None, "medien_book_import_update", details=f"{book.id} {','.join(sorted(change['fields']))}")
    return {"categories": len(plan["categories"]), "created": created, "updated": len(plan["updates"]), "skipped": len(plan["skip"])}


def _print(plan: dict) -> None:
    for category in plan["categories"]:
        print(f"category  + {category['name']}")
    for entry in plan["create"]:
        item = entry["item"]
        print(f"create    + {item.get('status', 'DRAFT'):9} [{item.get('category') or '-'} {item.get('level') or ''}] {item['title']}"
              f"{'' if item.get('file') else ' (audio only)'}{' +%d tracks' % len(item['tracks']) if item.get('tracks') else ''}"
              f"{' (read-along)' if item.get('readalong') else ''}"
              f"{'' if item.get('cover') else ' (NO COVER)'}")
    for change in plan["updates"]:
        print(f"update    ~ {change['title']}: {', '.join(sorted(change['fields']))}")
    for entry in plan["skip"]:
        print(f"skip      = {entry['title']}: {entry['reason']}")
    print(f"\n{len(plan['create'])} to create, {len(plan['updates'])} to update, {len(plan['skip'])} skipped. plan id: {plan['plan_id']}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage", required=True)
    sub.add_parser("plan").add_argument("folder", type=Path)
    apply_parser = sub.add_parser("apply")
    apply_parser.add_argument("folder", type=Path)
    apply_parser.add_argument("--confirm", required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if args.stage == "plan":
                _print(build_plan(db, args.folder))
            else:
                print(json.dumps(apply_plan(db, args.folder, args.confirm)))
    except ManifestError as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
