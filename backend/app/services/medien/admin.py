"""Admin side of Medienwelt: categories, books, songs, films (+ subtitles, extra video qualities, chunked video upload),
official playlists, purchase decisions and statistics. Callers (the router) have already passed the role check: `require_content_editor` for
writes, `require_admin_panel_access` for reads. Every write is audited. Deleting content removes the row first, then the
files (a file that cannot be removed shows up as `file_status` / is harmless, a row without file never blocks a student)."""

import asyncio
import hashlib
import json
import logging
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.medien import (ACCESS_COURSE, ACCESS_FREE, ACCESS_PAID, ACCESS_TYPES, KIND_BOOK, KIND_FILM, KIND_SONG, PURCHASE_GRANTED, PURCHASE_REJECTED,
                               PURCHASE_REQUESTED, PURCHASE_REVOKED, SOURCE_UPLOAD, STATUS_PUBLISHED, STATUSES, SUBTITLE_APPROVED, SUBTITLE_DRAFT,
                               Film, FilmRendition, FilmSubtitle, MediaBook,
                               MediaCategory, MediaPlayHistory, MediaProgress, MediaPurchase, Playlist, PlaylistSong, Song, UserFavoriteSong)
from app.models.user import User
from app.services.audio_files import service as audio
from app.services.medien import audio_meta, book_payments, epub, pdf_tools, readalong, song_processing, tracks
from app.services.medien import common as c
from app.services.medien import subtitles as subs

log = logging.getLogger("vizu.medien.admin")

CONTENT_FIELDS = {"title", "description", "language", "level", "access_type", "price", "old_price", "is_special_offer", "is_featured", "status"}
EXTRA = {KIND_BOOK: {"author", "category_id", "year", "preview_pages_count"}, KIND_SONG: {"artist", "album", "genre"},
         KIND_FILM: {"category_id", "genre", "year", "duration_minutes"}}
CHUNK_SIZE = 8 * c.MB
MAX_CHUNK = 16 * c.MB


def _audit(db: Session, user: User, action: str, details: str) -> None:
    write_audit(db, actor_id=user.id, action=action, details=details[:900])


def _text(value, field: str, limit: int, required: bool = False) -> str | None:
    text = " ".join(str(value).split()) if value is not None else ""
    if required and not text:
        raise c.err(422, f"{field.upper()}_REQUIRED")
    if len(text) > limit:
        raise c.err(422, f"{field.upper()}_TOO_LONG: max {limit} characters.")
    return text or None


def _int(value, field: str, low: int, high: int) -> int | None:
    if value in (None, ""):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise c.err(422, f"INVALID_{field.upper()}") from None
    if not low <= number <= high:
        raise c.err(422, f"INVALID_{field.upper()}: {low}–{high}.")
    return number


def clean(db: Session, kind: str, data: dict, current=None) -> dict:
    """Validated column values for the keys present in `data`; the access rules are checked on the merged result."""
    out: dict = {}
    allowed = CONTENT_FIELDS | EXTRA[kind]
    unknown = set(data) - allowed
    if unknown:
        raise c.err(422, f"UNKNOWN_FIELDS: {', '.join(sorted(unknown))}")
    if "title" in data or current is None:
        out["title"] = _text(data.get("title"), "title", 255, True)
    if "description" in data:
        out["description"] = (str(data["description"]).strip()[:5000] or None) if data["description"] is not None else None
    if "language" in data:
        out["language"] = _text(data["language"], "language", 10, True)
    if "level" in data:
        level = (data["level"] or None)
        if level is not None and level not in c.LEVELS:
            raise c.err(422, "INVALID_LEVEL: A1–C1.")
        out["level"] = level
    for flag in ("is_special_offer", "is_featured"):
        if flag in data:
            out[flag] = bool(data[flag])
    if "status" in data:
        if data["status"] not in STATUSES:
            raise c.err(422, "INVALID_STATUS")
        out["status"] = data["status"]
    for text_field, limit in (("author", 255), ("artist", 255), ("album", 255), ("genre", 80)):
        if text_field in data:
            out[text_field] = _text(data[text_field], text_field, limit)
    if "year" in data:
        out["year"] = _int(data["year"], "year", 1400, 2200)
    if "duration_minutes" in data:
        out["duration_minutes"] = _int(data["duration_minutes"], "duration_minutes", 1, 1000)
    if "preview_pages_count" in data:  # PAID books: how many first pages everybody may read (0 = none, default 10)
        pages = _int(data["preview_pages_count"], "preview_pages_count", 0, 500)
        out["preview_pages_count"] = 10 if pages is None else pages
    if "category_id" in data:
        cid = data["category_id"] or None
        if cid is not None:
            cat = db.get(MediaCategory, UUID(str(cid)))
            if cat is None or cat.kind != kind:
                raise c.err(422, "INVALID_CATEGORY")
        out["category_id"] = UUID(str(cid)) if cid else None
    # access: FREE has no price; PAID needs one; COURSE (level book) needs a level; an old price only counts when it is higher
    touch = {"access_type", "price", "old_price", "is_special_offer"} & set(data)
    if current is not None and "level" in data and getattr(current, "access_type", None) == ACCESS_COURSE:
        touch.add("access_type")
    if touch or current is None:
        access = data.get("access_type", current.access_type if current else ACCESS_FREE)
        if access not in ACCESS_TYPES:
            raise c.err(422, "INVALID_ACCESS_TYPE")
        price = _int(data["price"], "price", 1, 100_000_000) if "price" in data else (current.price if current else None)
        old = _int(data["old_price"], "old_price", 1, 100_000_000) if "old_price" in data else (current.old_price if current else None)
        if access == ACCESS_COURSE:  # a level book of the VIZU-Books shelf: books only, a level, one book per level, never a price or an offer
            level = out["level"] if "level" in out else (current.level if current else None)
            if kind != KIND_BOOK:
                raise c.err(422, "INVALID_ACCESS_TYPE: COURSE is for books only.")
            if level is None:
                raise c.err(422, "LEVEL_REQUIRED: a level book needs its level (A1–C1).")
            other = db.scalar(select(MediaBook.id).where(MediaBook.access_type == ACCESS_COURSE, MediaBook.level == level,
                                                         MediaBook.id != (current.id if current else None)))
            if other:
                raise c.err(409, f"LEVEL_BOOK_EXISTS: the shelf already has a book for {level}.")
            price = old = None
            out["is_special_offer"] = False
        elif access == ACCESS_PAID:
            if price is None:
                raise c.err(422, "PRICE_REQUIRED: a PAID item needs a price.")
            if old is not None and old <= price:
                old = None
        else:
            price = old = None
            out["is_special_offer"] = False
        out.update(access_type=access, price=price, old_price=old)
        if access == ACCESS_PAID and "is_special_offer" not in data and current is None:
            out["is_special_offer"] = False
    return out


# ---------------- categories ----------------


def list_categories(db: Session, kind: str) -> list[dict]:
    model = MediaBook if kind == KIND_BOOK else Film
    counts = dict(db.execute(select(model.category_id, func.count()).group_by(model.category_id)).all())
    rows = db.scalars(select(MediaCategory).where(MediaCategory.kind == kind).order_by(MediaCategory.sort_order, MediaCategory.name)).all()
    return [{"id": r.id, "kind": r.kind, "name": r.name, "slug": r.slug, "sort_order": r.sort_order, "is_active": r.is_active,
             "item_count": counts.get(r.id, 0)} for r in rows]


def _slug(name: str) -> str:
    table = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
    return re.sub(r"[^a-z0-9]+", "-", name.lower().translate(table)).strip("-") or uuid4().hex[:8]


def save_category(db: Session, user: User, kind: str, data: dict, category: MediaCategory | None = None) -> MediaCategory:
    if kind not in (KIND_BOOK, KIND_FILM):
        raise c.err(422, "INVALID_KIND")
    name = _text(data.get("name", category.name if category else None), "name", 120, True)
    slug = _slug(name)
    clash = db.scalar(select(MediaCategory.id).where(MediaCategory.kind == kind, MediaCategory.slug == slug, MediaCategory.id != (category.id if category else UUID(int=0))))
    if clash:
        raise c.err(409, "CATEGORY_EXISTS")
    if category is None:
        category = MediaCategory(kind=kind, name=name, slug=slug)
        db.add(category)
    category.name, category.slug = name, slug
    if "sort_order" in data:
        category.sort_order = _int(data["sort_order"], "sort_order", 0, 100000) or 0
    if "is_active" in data:
        category.is_active = bool(data["is_active"])
    db.commit()
    db.refresh(category)
    _audit(db, user, "medien_category_saved", f"{kind} {category.id} {category.name}")
    return category


def delete_category(db: Session, user: User, category: MediaCategory) -> None:
    model = MediaBook if category.kind == KIND_BOOK else Film
    if db.scalar(select(func.count()).select_from(model).where(model.category_id == category.id)):
        raise c.err(409, "CATEGORY_IN_USE: move or delete its content first, or hide the category.")
    cid = category.id
    db.delete(category)
    db.commit()
    _audit(db, user, "medien_category_deleted", str(cid))


# ---------------- generic item operations ----------------


def _file_status(key: str | None) -> str:
    if not key:
        return "none"
    return "ok" if c.file_path(key) else "missing"


def admin_card(kind: str, item, db: Session) -> dict:
    out = {**c.base_card(kind, item, None, True), "created_at": item.created_at, "updated_at": item.updated_at, "has_cover": bool(item.cover_key)}
    if kind == KIND_BOOK:
        out.update(author=item.author, category_id=item.category_id, year=item.year, file_format=item.file_format, file_size=item.file_size,
                   original_name=item.original_name, file_status=_file_status(item.file_key), views=item.view_count,
                   preview_pages_count=item.preview_pages_count, page_count=item.page_count, track_count=tracks.counts(db, [item.id]).get(item.id, 0))
    elif kind == KIND_SONG:
        out.update(artist=item.artist, album=item.album, genre=item.genre, duration_ms=item.duration_ms, file_size=item.file_size,
                   original_name=item.original_name, file_status=_file_status(item.file_key), plays=item.play_count, audio_format=item.audio_format,
                   bitrate_kbps=item.bitrate_kbps, metadata_status=item.metadata_status, metadata_note=item.metadata_note)
    else:
        subtitle_rows = db.scalars(select(FilmSubtitle).where(FilmSubtitle.film_id == item.id).order_by(FilmSubtitle.language)).all()
        renditions = db.scalars(select(FilmRendition).where(FilmRendition.film_id == item.id)).all()
        out.update(category_id=item.category_id, genre=item.genre, year=item.year, duration_minutes=item.duration_minutes, video_size=item.video_size,
                   video_duration_ms=item.video_duration_ms, original_name=item.original_name, external_url=item.external_url,
                   processing_status=item.processing_status, file_status=_file_status(item.video_key), views=item.view_count,
                   video_format=Path(item.video_key).suffix.lstrip(".") if item.video_key else None,
                   subtitles=[_subtitle_card(s) for s in subtitle_rows],
                   renditions=[{"id": r.id, "label": r.label, "height": r.height, "size": r.size, "original_name": r.original_name,
                                "file_status": _file_status(r.file_key)} for r in sorted(renditions, key=lambda r: -(r.height or 0))])
    return out


def _subtitle_card(s: FilmSubtitle) -> dict:
    return {"id": s.id, "language": s.language, "label": s.label, "file_status": _file_status(s.file_key), "cue_count": s.cue_count,
            "last_ms": s.last_ms, "format": s.source_format, "original_name": s.original_name, "file_size": s.file_size,
            "warnings": s.warnings or [], "updated_at": s.updated_at, "status": s.status, "source": s.source,
            "source_language": s.source_language, "ai_model": s.ai_model, "approved_at": s.approved_at, "edited_at": s.edited_at}


def admin_list(db: Session, kind: str, *, q: str | None = None, status: str | None = None, access: str | None = None, page: int = 1,
               page_size: int = 30, category=None) -> dict:
    model = c.MODELS[kind]
    stmt = select(model)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(model.title.ilike(like) | model.author.ilike(like)) if kind == KIND_BOOK else stmt.where(model.title.ilike(like))
    if category is not None and hasattr(model, "category_id"):
        stmt = stmt.where(model.category_id.is_(None) if category == "none" else model.category_id == category)
    if status in STATUSES:
        stmt = stmt.where(model.status == status)
    if access in ACCESS_TYPES:
        stmt = stmt.where(model.access_type == access)
    size, page = max(1, min(page_size, 100)), max(1, page)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(model.created_at.desc()).limit(size).offset((page - 1) * size)).all()
    return {"items": [admin_card(kind, r, db) for r in rows], "total": total, "page": page, "page_size": size}


def get_item(db: Session, kind: str, item_id: UUID):
    item = db.get(c.MODELS[kind], item_id)
    if item is None:
        raise c.err(404, "NOT_FOUND")
    return item


def create_item(db: Session, user: User, kind: str, data: dict, **columns):
    item = c.MODELS[kind](**clean(db, kind, data), **columns)
    db.add(item)
    db.commit()
    db.refresh(item)
    _audit(db, user, f"medien_{kind.lower()}_created", f"{item.id} {item.title}")
    return item


def drop_previews(book_id: UUID) -> None:
    """Removes the cached preview PDFs of a book (after its PDF or its preview length changed, or when it is deleted)."""
    folder = c.storage.ROOT / "previews"
    for path in folder.glob(f"{book_id}-*.pdf") if folder.is_dir() else ():
        try:
            path.unlink()
        except OSError:
            pass


def update_item(db: Session, user: User, kind: str, item, data: dict):
    values = clean(db, kind, data, current=item)
    for key, value in values.items():
        setattr(item, key, value)
    if kind == KIND_BOOK and "preview_pages_count" in values:
        drop_previews(item.id)
    db.commit()
    db.refresh(item)
    _audit(db, user, f"medien_{kind.lower()}_updated", f"{item.id} {','.join(sorted(data))}")
    return item


async def set_cover(db: Session, user: User, kind: str, item, file: UploadFile):
    key, _, _ = await c.save_upload(file, "covers", c.sniff_image, c.MAX_COVER, "The cover image")
    old, item.cover_key = item.cover_key, key
    db.commit()
    await c.remove_file(old)
    db.refresh(item)
    _audit(db, user, f"medien_{kind.lower()}_cover", str(item.id))
    return item


async def delete_item(db: Session, user: User, kind: str, item) -> None:
    keys = [item.cover_key, getattr(item, "file_key", None), getattr(item, "video_key", None)]
    if kind == KIND_FILM:
        keys += list(db.scalars(select(FilmSubtitle.file_key).where(FilmSubtitle.film_id == item.id)))
        keys += list(db.scalars(select(FilmRendition.file_key).where(FilmRendition.film_id == item.id)))
    item_id, title = item.id, item.title
    if kind == KIND_BOOK:
        drop_previews(item_id)
        readalong.remove(item_id)
        keys += [t.file_key for t in tracks.of_book(db, item_id)]  # the rows go with the book (ON DELETE CASCADE)
    db.execute(delete(MediaPurchase).where(MediaPurchase.content_type == kind, MediaPurchase.content_id == item_id))
    if kind in (KIND_BOOK, KIND_FILM):
        db.execute(delete(MediaProgress).where(MediaProgress.content_type == kind, MediaProgress.content_id == item_id))
    db.delete(item)  # favorites, playlist entries, history, subtitles cascade
    db.commit()
    for key in keys:
        await c.remove_file(key)
    _audit(db, user, f"medien_{kind.lower()}_deleted", f"{item_id} {title}")


# ---------------- books ----------------


def book_pages(path: Path) -> int | None:
    """Pages of a PDF, chapters of an EPUB; None = unreadable."""
    return epub.chapter_count(path) if path.suffix == ".epub" else pdf_tools.page_count(path)


async def set_book_file(db: Session, user: User, book: MediaBook, file: UploadFile) -> MediaBook:
    key, ext, size = await c.save_upload(file, "books", c.sniff_book, c.MAX_BOOK, "The book file (PDF or EPUB)")
    pages = await asyncio.to_thread(book_pages, c.storage.ROOT / key)  # None = unreadable: the file is kept, a preview is then unavailable
    old = book.file_key
    book.file_key, book.file_format, book.file_size, book.page_count = key, ext, size, pages
    book.original_name = (file.filename or "")[:255] or None
    db.commit()
    drop_previews(book.id)
    readalong.remove(book.id)  # its word boxes belong to the old PDF
    await c.remove_file(old)
    db.refresh(book)
    _audit(db, user, "medien_book_file", f"{book.id} {size} bytes {pages} pages")
    return book


async def book_file_init(db: Session, user: User, book: MediaBook, filename: str, size: int) -> dict:
    """Starts a chunked book upload (a PDF up to 1 GB; the Cloudflare request limit rules out one request). Same chunk flow as the films."""
    if not 0 < size <= c.MAX_BOOK_LARGE:
        raise c.err(422, f"INVALID_SIZE: 1 byte – {c.MAX_BOOK_LARGE // (1024 * c.MB)} GB.")
    if not (filename or "").lower().endswith((".pdf", ".epub")):
        raise c.err(422, "UNSUPPORTED_FILE: the book must be a PDF or an EPUB.")
    upload_id = uuid4().hex
    folder = _chunk_dir(upload_id)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "meta.json").write_text(json.dumps({"book_id": str(book.id), "user_id": str(user.id), "name": (filename or "")[:255], "size": size}))
    return {"upload_id": upload_id, "chunk_size": CHUNK_SIZE, "chunks": -(-size // CHUNK_SIZE), "max_size": c.MAX_BOOK_LARGE}


def _book_meta(upload_id: str, book: MediaBook) -> tuple[Path, dict]:
    folder = _chunk_dir(upload_id)
    try:
        meta = json.loads((folder / "meta.json").read_text())
    except (OSError, ValueError):
        raise c.err(404, "UPLOAD_NOT_FOUND") from None
    if meta.get("book_id") != str(book.id):
        raise c.err(404, "UPLOAD_NOT_FOUND")
    return folder, meta


async def book_file_part(book: MediaBook, upload_id: str, index: int, stream) -> int:
    folder, meta = _book_meta(upload_id, book)
    if not 0 <= index < -(-meta["size"] // CHUNK_SIZE):
        raise c.err(422, "INVALID_CHUNK_INDEX")
    target, written = folder / f"part_{index:06d}", 0
    with open(target, "wb") as handle:
        async for piece in stream:
            written += len(piece)
            if written > MAX_CHUNK:
                handle.close()
                target.unlink(missing_ok=True)
                raise c.err(413, "CHUNK_TOO_LARGE")
            await asyncio.to_thread(handle.write, piece)
    return written


async def book_file_complete(db: Session, user: User, book: MediaBook, upload_id: str) -> MediaBook:
    folder, meta = _book_meta(upload_id, book)
    total = -(-meta["size"] // CHUNK_SIZE)
    missing = [i for i in range(total) if not (folder / f"part_{i:06d}").is_file()]
    if missing:
        raise c.err(409, f"MISSING_CHUNKS: {len(missing)} of {total} chunks are missing (first: {missing[0]}).")
    ext = c.sniff_book((folder / "part_000000").read_bytes()[:64])
    if ext is None:
        shutil.rmtree(folder, ignore_errors=True)
        raise c.err(400, "UNSUPPORTED_FILE: the book file (PDF or EPUB) has an unsupported or unreadable format.")
    key = f"books/{uuid4().hex}.{ext}"
    size = await asyncio.to_thread(_assemble, folder, total, meta["size"], key)
    shutil.rmtree(folder, ignore_errors=True)
    if size != meta["size"]:
        await c.remove_file(key)
        raise c.err(422, "SIZE_MISMATCH: the assembled file does not have the announced size.")
    pages = await asyncio.to_thread(book_pages, c.storage.ROOT / key)
    old = book.file_key
    book.file_key, book.file_format, book.file_size, book.page_count = key, ext, size, pages
    book.original_name = (meta["name"] or "")[:255] or None
    db.commit()
    drop_previews(book.id)
    readalong.remove(book.id)
    await c.remove_file(old)
    db.refresh(book)
    _audit(db, user, "medien_book_file", f"{book.id} {size} bytes {pages} pages (chunked)")
    return book


def book_file_abort(book: MediaBook, upload_id: str) -> None:
    folder, _ = _book_meta(upload_id, book)
    shutil.rmtree(folder, ignore_errors=True)


# ---------------- songs ----------------


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


async def _store_song_file(file: UploadFile, read_meta: bool = True) -> tuple[str, str, int, audio_meta.AudioInfo | None, str]:
    """Stores the ORIGINAL (checked by content: MP3, WAV, M4A, AAC, OGG, FLAC) — nothing is converted or re-encoded — with its SHA-256 and, unless the
    bulk upload asks to queue it (`read_meta=False` → song_processing), reads its metadata. A file the tool says is not audio is removed again and
    refused; when the metadata tool itself is unavailable or fails the original is KEPT and the song is saved without metadata (status FAILED,
    shown to the admin) — a missing tool never blocks the upload."""
    key, ext, size = await c.save_upload(file, "songs", c.sniff_audio, c.MAX_AUDIO, "The audio file")
    path = c.storage.ROOT / key
    sha = await asyncio.to_thread(_sha256_of, path)
    log.info("song upload stored: ext=%s size=%s", ext, size)
    if not read_meta:
        return key, ext, size, None, sha
    try:
        info = await asyncio.to_thread(audio_meta.read, path)
    except audio_meta.AudioUnreadable:
        path.unlink(missing_ok=True)
        log.warning("song upload refused: not readable as audio (ext=%s)", ext)
        raise c.err(400, "UNSUPPORTED_FILE: the audio file could not be read.") from None
    except Exception:  # never lose an upload because of a metadata problem
        log.exception("song metadata step crashed; the original is kept")
        info = audio_meta.AudioInfo(status="FAILED", note="metadata step failed")
    return key, ext, size, info, sha


SHA256 = re.compile(r"^[0-9a-f]{64}$")


def song_duplicates(db: Session, hashes: list[str]) -> dict[str, dict]:
    """Which of these file hashes are already stored as a song (the oldest one per hash) — the bulk upload asks before it sends a file."""
    wanted = {h.lower() for h in hashes if isinstance(h, str) and SHA256.match(h.lower())}
    if not wanted:
        return {}
    out: dict[str, dict] = {}
    for s in db.scalars(select(Song).where(Song.sha256.in_(wanted)).order_by(Song.created_at)):
        out.setdefault(s.sha256, {"id": s.id, "title": s.title, "artist": s.artist, "status": s.status})
    return out


def song_states(db: Session, ids: list[UUID]) -> list[dict]:
    """The bulk upload's view of songs it sent: processing state and what the queue read (format, duration, bitrate, title / artist)."""
    rows = db.scalars(select(Song).where(Song.id.in_(ids))).all() if ids else []
    return [{"id": s.id, "title": s.title, "artist": s.artist, "audio_format": s.audio_format, "duration_ms": s.duration_ms, "bitrate_kbps": s.bitrate_kbps,
             "file_size": s.file_size, "metadata_status": s.metadata_status, "metadata_note": s.metadata_note, "status": s.status} for s in rows]


async def create_song(db: Session, user: User, data: dict, file: UploadFile, cover: UploadFile | None = None, *, client_sha256: str | None = None,
                      defer_metadata: bool = False, check_duplicate: bool = False) -> Song:
    """One song = one request (the bulk upload sends up to 500 this way, a few at a time, each with its own metadata, progress and result; one failure
    never stops the others). Every stored song gets the SHA-256 of its file.
    * The stored file's SHA-256 must equal the browser's (`client_sha256`), else the file did not arrive complete: removed, 400 CHECKSUM_MISMATCH —
      a song is only reported as uploaded when the whole file is on the disk.
    * `check_duplicate` (the bulk upload): the same file (same SHA-256) as an existing song is removed again, 409 SONG_DUPLICATE (+ the existing id).
      Checked under an advisory lock on the hash, so two parallel uploads of one file cannot both pass. The same NAME with other content is not a
      duplicate.
    * `defer_metadata`: the metadata is read by the background queue (song_processing) instead of in this request."""
    values = clean(db, KIND_SONG, data)
    key, ext, size, info, sha = await _store_song_file(file, read_meta=not defer_metadata)
    if client_sha256 and client_sha256.strip().lower() != sha:
        await c.remove_file(key)
        log.warning("song upload refused: checksum mismatch (size=%s)", size)
        raise c.err(400, "CHECKSUM_MISMATCH: the file did not arrive complete; upload it again.")
    stem = song_processing.stem_of(file.filename)
    cover_key = None
    try:
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:h))"), {"h": sha})
        if check_duplicate:
            dup = db.scalars(select(Song).where(Song.sha256 == sha).order_by(Song.created_at).limit(1)).first()
            if dup is not None:
                raise c.err(409, f"SONG_DUPLICATE: {dup.id} {dup.title}"[:300])
        if cover is not None:
            cover_key, _, _ = await c.save_upload(cover, "covers", c.sniff_image, c.MAX_COVER, "The cover image")
        song = Song(**values, file_key=key, content_type=c.CONTENT_TYPES[ext], file_size=size, cover_key=cover_key,
                    original_name=(file.filename or "")[:255] or None, sha256=sha)
        if info is None:
            song.audio_format, song.metadata_status, song.metadata_note = ext, song_processing.PENDING, None
        else:
            song_processing.fill_from_tags(song, info, stem)
            song_processing.apply_audio(song, ext, info)
        db.add(song)
        db.commit()
    except Exception:
        db.rollback()
        await c.remove_file(key)
        await c.remove_file(cover_key)
        raise
    db.refresh(song)
    _audit(db, user, "medien_song_created", f"{song.id} {song.title}")
    if info is None:
        song_processing.kick()
    return song


async def replace_song_file(db: Session, user: User, song: Song, file: UploadFile) -> Song:
    key, ext, size, info, sha = await _store_song_file(file)
    old = song.file_key
    song.file_key, song.content_type, song.file_size, song.sha256 = key, c.CONTENT_TYPES[ext], size, sha
    song_processing.apply_audio(song, ext, info)
    song.original_name = (file.filename or "")[:255] or None
    db.commit()
    await c.remove_file(old)
    db.refresh(song)
    _audit(db, user, "medien_song_file", str(song.id))
    return song


# ---------------- films ----------------


def set_external_url(db: Session, user: User, film: Film, url: str | None) -> Film:
    url = (url or "").strip() or None
    if url is not None and not re.match(r"^https://[^\s]+$", url):
        raise c.err(422, "INVALID_URL: only https:// links are allowed.")
    film.external_url = url
    db.commit()
    db.refresh(film)
    _audit(db, user, "medien_film_external_url", f"{film.id} set={bool(url)}")
    return film


def _finish_video(db: Session, film: Film, key: str, ext: str, size: int, name: str | None) -> tuple[str | None, int | None]:
    old, film.video_key = film.video_key, key
    film.video_content_type, film.video_size, film.original_name, film.processing_status = c.CONTENT_TYPES[ext], size, name, "READY"
    try:
        duration = audio.probe_duration_ms(c.storage.ROOT / key)
    except HTTPException:  # no ffmpeg / ffprobe found: the video is kept, its length stays unknown
        log.warning("film video length not read: media tool unavailable")
        duration = None
    film.video_duration_ms = duration or None  # never keep the length of the video that was replaced
    if duration and not film.duration_minutes:
        film.duration_minutes = max(1, round(duration / 60000))
    db.commit()
    return old, duration


async def set_video_file(db: Session, user: User, film: Film, file: UploadFile) -> Film:
    """Single request for a video up to 90 MB; larger files use the chunked upload below."""
    key, ext, size = await c.save_upload(file, "films", c.sniff_video, c.MAX_VIDEO_SINGLE, "The video file")
    old, _ = await asyncio.to_thread(_finish_video, db, film, key, ext, size, (file.filename or "")[:255] or None)
    await c.remove_file(old)
    db.refresh(film)
    _audit(db, user, "medien_film_video", f"{film.id} {size} bytes")
    return film


def _chunk_dir(upload_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", upload_id):
        raise c.err(404, "UPLOAD_NOT_FOUND")
    return c.storage.ROOT / "chunks" / upload_id


QUALITY = re.compile(r"^(\d{3,4})p$")


def quality_label(value: str | None) -> str | None:
    """"720p" style label of an additional quality (240p – 4320p); None for the film's own file."""
    if value in (None, ""):
        return None
    label = str(value).strip().lower()
    m = QUALITY.match(label)
    if not m or not 144 <= int(m.group(1)) <= 4320:
        raise c.err(422, "INVALID_QUALITY: use a label like 360p, 480p, 720p or 1080p.")
    return label


def video_init(db: Session, user: User, film: Film, filename: str, size: int, quality: str | None = None) -> dict:
    """Starts a chunked upload. Without `quality` it is the film's own video (status UPLOADING while it runs); with `quality`
    it is an additional rendition: the film keeps playing its current file until the new one is complete."""
    if not 0 < size <= c.MAX_VIDEO:
        raise c.err(422, f"INVALID_SIZE: 1 byte – {c.MAX_VIDEO // (1024 * c.MB)} GB.")
    label = quality_label(quality)
    if label and not film.video_key:
        raise c.err(409, "MAIN_VIDEO_REQUIRED: upload the film's own video first, then additional qualities.")
    upload_id = uuid4().hex
    folder = _chunk_dir(upload_id)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "meta.json").write_text(json.dumps({"film_id": str(film.id), "user_id": str(user.id), "name": (filename or "")[:255], "size": size,
                                                  "quality": label}))
    if not label:
        film.processing_status = "UPLOADING"
        db.commit()
    return {"upload_id": upload_id, "chunk_size": CHUNK_SIZE, "chunks": -(-size // CHUNK_SIZE)}


def _meta(upload_id: str, film: Film) -> tuple[Path, dict]:
    folder = _chunk_dir(upload_id)
    try:
        meta = json.loads((folder / "meta.json").read_text())
    except (OSError, ValueError):
        raise c.err(404, "UPLOAD_NOT_FOUND") from None
    if meta["film_id"] != str(film.id):
        raise c.err(404, "UPLOAD_NOT_FOUND")
    return folder, meta


async def video_part(film: Film, upload_id: str, index: int, stream) -> int:
    """Writes one chunk (raw request body) to disk without holding it in memory; a repeated index replaces it (retry)."""
    folder, meta = _meta(upload_id, film)
    total = -(-meta["size"] // CHUNK_SIZE)
    if not 0 <= index < total:
        raise c.err(422, "INVALID_CHUNK_INDEX")
    target, written = folder / f"part_{index:06d}", 0
    with open(target, "wb") as handle:
        async for piece in stream:
            written += len(piece)
            if written > MAX_CHUNK:
                handle.close()
                target.unlink(missing_ok=True)
                raise c.err(413, "CHUNK_TOO_LARGE")
            await asyncio.to_thread(handle.write, piece)
    return written


def _assemble(folder: Path, total: int, size: int, key: str) -> int:
    destination = c.storage.ROOT / key
    destination.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with open(destination, "wb") as out:
        for i in range(total):
            with open(folder / f"part_{i:06d}", "rb") as part:
                written += shutil.copyfileobj(part, out) or 0
    return destination.stat().st_size


async def video_complete(db: Session, user: User, film: Film, upload_id: str) -> Film:
    folder, meta = _meta(upload_id, film)
    total = -(-meta["size"] // CHUNK_SIZE)
    missing = [i for i in range(total) if not (folder / f"part_{i:06d}").is_file()]
    if missing:
        raise c.err(409, f"MISSING_CHUNKS: {len(missing)} of {total} chunks are missing (first: {missing[0]}).")
    label = meta.get("quality")  # None = the film's own video
    first = (folder / "part_000000").read_bytes()[:16]
    ext = c.sniff_video(first)
    if ext is None:
        shutil.rmtree(folder, ignore_errors=True)
        if not label:
            film.processing_status = "FAILED"
            db.commit()
        raise c.err(400, "UNSUPPORTED_FILE: the video must be MP4, MOV or WebM.")
    key = f"films/{uuid4().hex}.{ext}"
    size = await asyncio.to_thread(_assemble, folder, total, meta["size"], key)
    shutil.rmtree(folder, ignore_errors=True)
    if size != meta["size"]:
        await c.remove_file(key)
        if not label:
            film.processing_status = "FAILED"
            db.commit()
        raise c.err(422, "SIZE_MISMATCH: the assembled file does not have the announced size.")
    if label:
        old = _set_rendition(db, film, label, key, ext, size, meta["name"] or None)
        await c.remove_file(old)
        db.refresh(film)
        _audit(db, user, "medien_film_rendition", f"{film.id} {label} {size} bytes")
        return film
    old, _ = await asyncio.to_thread(_finish_video, db, film, key, ext, size, meta["name"] or None)
    await c.remove_file(old)
    db.refresh(film)
    _audit(db, user, "medien_film_video", f"{film.id} {size} bytes (chunked)")
    return film


def _set_rendition(db: Session, film: Film, label: str, key: str, ext: str, size: int, name: str | None) -> str | None:
    """Adds or replaces the rendition with this label; returns the replaced file's key (to be removed)."""
    row = db.scalar(select(FilmRendition).where(FilmRendition.film_id == film.id, FilmRendition.label == label))
    old = row.file_key if row else None
    height = int(QUALITY.match(label).group(1))
    if row is None:
        db.add(FilmRendition(film_id=film.id, label=label, height=height, file_key=key, content_type=c.CONTENT_TYPES[ext], size=size, original_name=name))
    else:
        row.file_key, row.content_type, row.size, row.original_name = key, c.CONTENT_TYPES[ext], size, name
    db.commit()
    return old


async def delete_rendition(db: Session, user: User, film: Film, rendition_id: UUID) -> None:
    row = db.get(FilmRendition, rendition_id)
    if row is None or row.film_id != film.id:
        raise c.err(404, "NOT_FOUND")
    key, label = row.file_key, row.label
    db.delete(row)
    db.commit()
    await c.remove_file(key)
    _audit(db, user, "medien_film_rendition_deleted", f"{film.id} {label}")


def video_abort(db: Session, film: Film, upload_id: str) -> None:
    folder, meta = _meta(upload_id, film)
    shutil.rmtree(folder, ignore_errors=True)
    if not meta.get("quality") and film.processing_status == "UPLOADING":
        film.processing_status = "READY" if film.video_key else "NONE"
        db.commit()


SUBTITLE_LANGUAGES = ("de", "uz", "en", "ru")
SUBTITLE_LABELS = {"de": "Deutsch", "uz": "O'zbekcha", "en": "English", "ru": "Русский"}
SUBTITLE_EXTENSIONS = (".srt", ".vtt")


def _subtitle_language(value: str | None) -> str:
    language = (value or "").strip().lower()
    if language not in SUBTITLE_LANGUAGES:
        raise c.err(422, "INVALID_LANGUAGE: de, uz, en or ru.")
    return language


def _video_ms(film: Film) -> int | None:
    """The length the subtitle is checked against: the probed length, else the (rounded) minutes of the form."""
    return film.video_duration_ms or (film.duration_minutes * 60_000 if film.duration_minutes else None)


async def _read_subtitle(film: Film, file: UploadFile) -> tuple[bytes, subs.Analysis]:
    """Reads and checks one uploaded subtitle: extension (.srt / .vtt), size, content. Raises a coded 400 when it is not usable."""
    name = (file.filename or "").lower()
    if name and not name.endswith(SUBTITLE_EXTENSIONS):
        raise c.err(400, "UNSUPPORTED_FILE: subtitles must be .srt (SubRip) or .vtt (WebVTT) files.")
    raw = await file.read(c.MAX_SUBTITLE + 1)
    if len(raw) > c.MAX_SUBTITLE:
        raise c.err(400, "FILE_TOO_LARGE: subtitles are limited to 2 MB.")
    try:
        return raw, subs.analyze(raw, _video_ms(film))
    except subs.SubtitleError as exc:
        raise c.err(400, f"{exc.code}: {exc}") from None


async def check_subtitle(film: Film, file: UploadFile) -> dict:
    """Dry run for "check the file": the report and the first cues, nothing is stored."""
    _, analysis = await _read_subtitle(film, file)
    return {"report": analysis.report(), "preview": subs.cues_json(analysis.cues[:subs.PREVIEW_CUES]), "video_ms": _video_ms(film)}


async def save_subtitle(db: Session, user: User, film: Film, language: str, label: str | None, file: UploadFile) -> FilmSubtitle:
    """Stores the normalised, sanitised WebVTT of the upload as the film's subtitle in that language (replaces an existing one)."""
    language = _subtitle_language(language)
    _, analysis = await _read_subtitle(film, file)
    vtt = subs.to_vtt(analysis.cues)
    key = f"subtitles/{uuid4().hex}.vtt"
    path = c.storage.ROOT / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(vtt)
    try:
        sub = db.scalar(select(FilmSubtitle).where(FilmSubtitle.film_id == film.id, FilmSubtitle.language == language))
        old = sub.file_key if sub else None
        if sub is None:
            sub = FilmSubtitle(film_id=film.id, language=language, label=_text(label, "label", 80) or SUBTITLE_LABELS[language], file_key=key)
            db.add(sub)
        else:
            sub.file_key = key
            if label:
                sub.label = _text(label, "label", 80) or sub.label
        sub.cue_count, sub.last_ms, sub.source_format = len(analysis.cues), analysis.last_ms, analysis.format
        sub.original_name, sub.file_size, sub.warnings = (file.filename or "")[:255] or None, len(vtt), analysis.warnings
        # a file the admin uploads is visible at once (the admin chose it); it replaces an AI draft of that language completely
        sub.status, sub.source, sub.source_language, sub.ai_model = SUBTITLE_APPROVED, SOURCE_UPLOAD, None, None
        sub.approved_at, sub.approved_by_id, sub.edited_at = datetime.now(timezone.utc), user.id, None
        db.commit()
    except Exception:
        db.rollback()
        await c.remove_file(key)
        raise
    await c.remove_file(old)
    _audit(db, user, "medien_film_subtitle", f"{film.id} {language} {len(analysis.cues)} cues")
    return sub


def _subtitle_of(db: Session, film: Film, subtitle_id: UUID) -> FilmSubtitle:
    sub = db.get(FilmSubtitle, subtitle_id)
    if sub is None or sub.film_id != film.id:
        raise c.err(404, "NOT_FOUND")
    return sub


def subtitle_preview(db: Session, film: Film, subtitle_id: UUID) -> dict:
    """The whole stored track (plain text cues) and a fresh check against the film's length, for the admin preview."""
    sub = _subtitle_of(db, film, subtitle_id)
    path = c.file_path(sub.file_key)
    if path is None:
        raise c.err(404, "FILE_MISSING")
    try:
        analysis = subs.analyze(path.read_bytes(), _video_ms(film))
    except subs.SubtitleError as exc:
        raise c.err(422, f"{exc.code}: {exc}") from None
    return {**_subtitle_card(sub), "report": analysis.report(), "cues": subs.cues_json(analysis.cues), "video_ms": _video_ms(film)}


def recheck_subtitle(db: Session, user: User, film: Film, subtitle_id: UUID) -> FilmSubtitle:
    """Re-reads the stored file and stores the new check result (for tracks uploaded before checks existed, or after the film's length changed)."""
    sub = _subtitle_of(db, film, subtitle_id)
    path = c.file_path(sub.file_key)
    if path is None:
        raise c.err(404, "FILE_MISSING")
    try:
        analysis = subs.analyze(path.read_bytes(), _video_ms(film))
    except subs.SubtitleError as exc:
        raise c.err(422, f"{exc.code}: {exc}") from None
    sub.cue_count, sub.last_ms, sub.source_format, sub.warnings = len(analysis.cues), analysis.last_ms, analysis.format, analysis.warnings
    db.commit()
    _audit(db, user, "medien_film_subtitle_checked", f"{film.id} {sub.language}")
    return sub


def update_subtitle(db: Session, user: User, film: Film, subtitle_id: UUID, language: str | None, label: str | None) -> FilmSubtitle:
    """Re-assigns the language of a track and / or renames it (no file is touched)."""
    sub = _subtitle_of(db, film, subtitle_id)
    if language is not None:
        language = _subtitle_language(language)
        if language != sub.language:
            if db.scalar(select(FilmSubtitle.id).where(FilmSubtitle.film_id == film.id, FilmSubtitle.language == language)):
                raise c.err(409, "SUBTITLE_EXISTS: this film already has a subtitle in that language; delete or replace it first.")
            if (sub.label or "") == SUBTITLE_LABELS.get(sub.language):
                sub.label = SUBTITLE_LABELS[language]
            sub.language = language
    if label is not None:
        sub.label = _text(label, "label", 80, True)
    db.commit()
    _audit(db, user, "medien_film_subtitle_updated", f"{film.id} {sub.language}")
    return sub


def approve_subtitle(db: Session, user: User, film: Film, subtitle_id: UUID, approved: bool) -> FilmSubtitle:
    """APPROVED = students see the track; DRAFT = only the admin panel does (an AI track starts as DRAFT)."""
    sub = _subtitle_of(db, film, subtitle_id)
    if approved and c.file_path(sub.file_key) is None:
        raise c.err(409, "FILE_MISSING: the subtitle file is missing; upload or generate it again.")
    sub.status = SUBTITLE_APPROVED if approved else SUBTITLE_DRAFT
    sub.approved_at, sub.approved_by_id = (datetime.now(timezone.utc), user.id) if approved else (None, None)
    db.commit()
    _audit(db, user, "medien_film_subtitle_approved" if approved else "medien_film_subtitle_withdrawn", f"{film.id} {sub.language} {sub.source}")
    return sub


MAX_EDIT_CUES = subs.MAX_CUES


def edit_cues(db: Session, user: User, film: Film, subtitle_id: UUID, rows: list) -> FilmSubtitle:
    """The admin's corrected cue list ([[start_ms, end_ms, text], …]) becomes the track: every text goes through the same cleaning as an
    upload, rows without text are dropped, times must be valid; the track keeps its status (an approved track stays visible with the fix)."""
    sub = _subtitle_of(db, film, subtitle_id)
    if not isinstance(rows, list) or not rows:
        raise c.err(422, "SUBTITLE_NO_CUES: at least one line is needed.")
    if len(rows) > MAX_EDIT_CUES:
        raise c.err(422, f"SUBTITLE_TOO_LARGE: at most {MAX_EDIT_CUES} lines.")
    cues: list[subs.Cue] = []
    for n, row in enumerate(rows, start=1):
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise c.err(422, f"INVALID_CUE: line {n}.")
        start, end, text = row
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (start, end)) or not 0 <= start < end <= subs.MAX_DAY_MS:
            raise c.err(422, f"INVALID_CUE_TIME: line {n} (the end must be after the start).")
        clean = subs.clean_text(str(text or ""))[:subs.MAX_CUE_TEXT]
        if clean:
            cues.append(subs.Cue(start, end, clean))
    if not cues:
        raise c.err(422, "SUBTITLE_NO_CUES: every line was empty.")
    cues.sort(key=lambda cue: (cue.start, cue.end))
    warnings: list[dict] = []
    subs.check(cues, _video_ms(film), warnings)
    vtt = subs.to_vtt(cues)
    key = f"subtitles/{uuid4().hex}.vtt"
    path = c.storage.ROOT / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(vtt)
    old = sub.file_key
    try:
        sub.file_key, sub.cue_count, sub.last_ms, sub.file_size, sub.warnings = key, len(cues), max(cue.end for cue in cues), len(vtt), warnings
        sub.edited_at = datetime.now(timezone.utc)
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    old_path = c.file_path(old)
    if old_path:
        old_path.unlink(missing_ok=True)
    _audit(db, user, "medien_film_subtitle_edited", f"{film.id} {sub.language} {len(cues)} cues")
    return sub


def export_subtitle(db: Session, film: Film, subtitle_id: UUID, fmt: str) -> tuple[bytes, str, str]:
    """The stored track as a file to download: (bytes, file name, media type) — WebVTT as stored, or SubRip."""
    from app.services.medien import subtitle_ai

    sub = _subtitle_of(db, film, subtitle_id)
    path = c.file_path(sub.file_key)
    if path is None:
        raise c.err(404, "FILE_MISSING")
    cues = subs.read_cues(path.read_bytes())
    name = c.safe_filename(f"{film.title} {sub.language}", fmt)
    if fmt == "srt":
        return subtitle_ai.to_srt(cues), name, "application/x-subrip"
    return subs.to_vtt(cues), name, "text/vtt"


async def delete_subtitle(db: Session, user: User, film: Film, subtitle_id: UUID) -> None:
    sub = db.get(FilmSubtitle, subtitle_id)
    if sub is None or sub.film_id != film.id:
        raise c.err(404, "NOT_FOUND")
    key = sub.file_key
    db.delete(sub)
    db.commit()
    await c.remove_file(key)
    _audit(db, user, "medien_film_subtitle_deleted", f"{film.id} {subtitle_id}")


# ---------------- official playlists ----------------


def list_playlists(db: Session) -> list[dict]:
    counts = dict(db.execute(select(PlaylistSong.playlist_id, func.count()).group_by(PlaylistSong.playlist_id)).all())
    rows = db.scalars(select(Playlist).where(Playlist.owner_id.is_(None)).order_by(Playlist.sort_order, Playlist.created_at)).all()
    return [{"id": p.id, "name": p.name, "description": p.description, "status": p.status, "sort_order": p.sort_order, "song_count": counts.get(p.id, 0),
             "has_cover": bool(p.cover_key), "cover_url": f"/api/v1/medien/cover/PLAYLIST/{p.id}?v={int(p.updated_at.timestamp())}" if p.cover_key else None} for p in rows]


def _official(db: Session, playlist_id: UUID) -> Playlist:
    pl = db.get(Playlist, playlist_id)
    if pl is None or pl.owner_id is not None:
        raise c.err(404, "NOT_FOUND")
    return pl


def save_playlist(db: Session, user: User, data: dict, playlist: Playlist | None = None) -> Playlist:
    name = _text(data.get("name", playlist.name if playlist else None), "name", 160, True)
    if playlist is None:
        playlist = Playlist(owner_id=None, name=name)
        db.add(playlist)
    playlist.name = name
    if "description" in data:
        playlist.description = (data["description"] or "").strip()[:2000] or None
    if "status" in data:
        if data["status"] not in STATUSES:
            raise c.err(422, "INVALID_STATUS")
        playlist.status = data["status"]
    if "sort_order" in data:
        playlist.sort_order = _int(data["sort_order"], "sort_order", 0, 100000) or 0
    db.commit()
    db.refresh(playlist)
    _audit(db, user, "medien_playlist_saved", f"{playlist.id} {playlist.name}")
    return playlist


async def playlist_cover(db: Session, user: User, playlist: Playlist, file: UploadFile) -> Playlist:
    key, _, _ = await c.save_upload(file, "covers", c.sniff_image, c.MAX_COVER, "The cover image")
    old, playlist.cover_key = playlist.cover_key, key
    db.commit()
    await c.remove_file(old)
    db.refresh(playlist)
    return playlist


async def delete_playlist(db: Session, user: User, playlist: Playlist) -> None:
    key, pid = playlist.cover_key, playlist.id
    db.delete(playlist)
    db.commit()
    await c.remove_file(key)
    _audit(db, user, "medien_playlist_deleted", str(pid))


def playlist_songs(db: Session, playlist: Playlist) -> list[dict]:
    rows = db.execute(select(Song, PlaylistSong.position).join(PlaylistSong, PlaylistSong.song_id == Song.id)
                      .where(PlaylistSong.playlist_id == playlist.id).order_by(PlaylistSong.position)).all()
    return [{"id": s.id, "title": s.title, "artist": s.artist, "status": s.status, "position": p} for s, p in rows]


def playlist_set_songs(db: Session, user: User, playlist: Playlist, song_ids: list[UUID]) -> list[dict]:
    """Replaces the songs and their order by `song_ids` (no duplicates, every song must exist)."""
    if len(set(song_ids)) != len(song_ids):
        raise c.err(422, "DUPLICATE_SONGS")
    found = set(db.scalars(select(Song.id).where(Song.id.in_(song_ids)))) if song_ids else set()
    if found != set(song_ids):
        raise c.err(422, "UNKNOWN_SONG")
    db.execute(delete(PlaylistSong).where(PlaylistSong.playlist_id == playlist.id))
    db.add_all([PlaylistSong(playlist_id=playlist.id, song_id=sid, position=i) for i, sid in enumerate(song_ids)])
    db.commit()
    _audit(db, user, "medien_playlist_songs", f"{playlist.id} {len(song_ids)} songs")
    return playlist_songs(db, playlist)


# ---------------- purchases ----------------


def list_purchases(db: Session, status: str | None = None, limit: int = 200) -> list[dict]:
    stmt = select(MediaPurchase, User.email, User.username).join(User, User.id == MediaPurchase.user_id).order_by(MediaPurchase.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(MediaPurchase.status == status)
    out = []
    for p, email, username in db.execute(stmt).all():
        item = db.get(c.MODELS[p.content_type], p.content_id)
        out.append({"id": p.id, "user_id": p.user_id, "user_email": email, "user_name": username, "kind": p.content_type, "content_id": p.content_id,
                    "title": item.title if item else None, "price": p.price, "status": p.status, "note": p.note, "created_at": p.created_at,
                    "decided_at": p.decided_at})
    return out


def decide_purchase(db: Session, user: User, purchase_id: UUID, new_status: str, note: str | None) -> MediaPurchase:
    from datetime import datetime, timezone

    row = db.scalar(select(MediaPurchase).where(MediaPurchase.id == purchase_id).with_for_update())
    if row is None:
        raise c.err(404, "NOT_FOUND")
    allowed = {PURCHASE_GRANTED: {PURCHASE_REQUESTED}, PURCHASE_REJECTED: {PURCHASE_REQUESTED}, PURCHASE_REVOKED: {PURCHASE_GRANTED}}
    if new_status not in allowed or row.status not in allowed[new_status]:
        raise c.err(409, f"INVALID_TRANSITION: {row.status} -> {new_status}")
    row.status, row.note = new_status, (note or "").strip()[:500] or None
    row.decided_by_id, row.decided_at = user.id, datetime.now(timezone.utc)
    db.commit()
    _audit(db, user, f"medien_purchase_{new_status.lower()}", f"{row.id} user={row.user_id} {row.content_type} {row.content_id}")
    return row


def grant_to_user(db: Session, user: User, target_user_id: UUID, kind: str, item_id: UUID, note: str | None) -> MediaPurchase:
    """Admin gives a student access without a request (e.g. after a payment arrived by the usual manual way)."""
    from datetime import datetime, timezone

    item = get_item(db, kind, item_id)
    if item.access_type != ACCESS_PAID:
        raise c.err(409, "NOT_PAID: this content is free.")
    if db.get(User, target_user_id) is None:
        raise c.err(404, "USER_NOT_FOUND")
    row = db.scalar(select(MediaPurchase).where(MediaPurchase.user_id == target_user_id, MediaPurchase.content_type == kind,
                                                 MediaPurchase.content_id == item.id, MediaPurchase.status.in_(("REQUESTED", "GRANTED"))).with_for_update())
    if row is not None and row.status == PURCHASE_GRANTED:
        return row
    if row is None:
        row = MediaPurchase(user_id=target_user_id, content_type=kind, content_id=item.id, price=item.price)
        db.add(row)
    row.status, row.note = PURCHASE_GRANTED, (note or "").strip()[:500] or None
    row.decided_by_id, row.decided_at = user.id, datetime.now(timezone.utc)
    db.commit()
    _audit(db, user, "medien_purchase_granted", f"{row.id} user={target_user_id} {kind} {item.id} (direct)")
    return row


# ---------------- statistics ----------------


def stats(db: Session) -> dict:
    def count(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where)) or 0

    def top(model, counter, label):
        rows = db.execute(select(model.id, model.title, counter).where(counter > 0).order_by(counter.desc()).limit(5)).all()
        return [{"id": r[0], "title": r[1], label: r[2]} for r in rows]

    books = {"total": count(MediaBook), "free": count(MediaBook, MediaBook.access_type == ACCESS_FREE), "paid": count(MediaBook, MediaBook.access_type == ACCESS_PAID),
             "published": count(MediaBook, MediaBook.status == STATUS_PUBLISHED)}
    songs = {"total": count(Song), "published": count(Song, Song.status == STATUS_PUBLISHED), "playlists": count(Playlist, Playlist.owner_id.is_(None)),
             "student_playlists": count(Playlist, Playlist.owner_id.is_not(None))}
    films = {"total": count(Film), "free": count(Film, Film.access_type == ACCESS_FREE), "paid": count(Film, Film.access_type == ACCESS_PAID),
             "published": count(Film, Film.status == STATUS_PUBLISHED)}
    total = books["total"] + songs["total"] + films["total"]
    published = books["published"] + songs["published"] + films["published"]
    return {"books": books, "songs": songs, "films": films, "published": published, "draft": total - published, "total": total,
            "pending_purchases": count(MediaPurchase, MediaPurchase.status == PURCHASE_REQUESTED),
            "pending_book_payments": book_payments.counts(db)["PENDING"],
            "most_read_books": top(MediaBook, MediaBook.view_count, "views"), "most_played_songs": top(Song, Song.play_count, "plays"),
            "most_watched_films": top(Film, Film.view_count, "views"), "plays_total": db.scalar(select(func.count()).select_from(MediaPlayHistory)) or 0}
