"""Audio tracks of a Bibliothek book (2026-12-30): the listening CD of a reader, or an audio book (a book without a text file). Titles are part of
the book page; the audio itself follows the book's access rule — a short-lived signed URL, checked again when it is streamed. Tracks live in the
private storage (`tracks/`) under random names."""

import asyncio
import logging
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.medien import KIND_BOOK, MediaBook, MediaBookTrack
from app.models.user import User
from app.services.medien import audio_meta
from app.services.medien import common as c

log = logging.getLogger("vizu.medien.tracks")
MAX_TRACKS = 200
FOLDER = "tracks"


def card(track: MediaBookTrack) -> dict:
    return {"id": track.id, "position": track.position, "title": track.title, "duration_ms": track.duration_ms, "file_size": track.file_size}


def of_book(db: Session, book_id: UUID) -> list[MediaBookTrack]:
    return list(db.scalars(select(MediaBookTrack).where(MediaBookTrack.book_id == book_id).order_by(MediaBookTrack.position, MediaBookTrack.created_at)))


def counts(db: Session, book_ids: list) -> dict:
    if not book_ids:
        return {}
    return dict(db.execute(select(MediaBookTrack.book_id, func.count()).where(MediaBookTrack.book_id.in_(book_ids)).group_by(MediaBookTrack.book_id)).all())


def duration_of(path: Path) -> int | None:
    """Best effort: a missing ffprobe / unreadable header leaves the length empty, the track still plays."""
    try:
        return audio_meta.read(path).duration_ms
    except Exception as exc:  # noqa: BLE001 - metadata only
        log.warning("track length could not be read (%s)", type(exc).__name__)
        return None


def _track(db: Session, book: MediaBook, track_id: UUID) -> MediaBookTrack:
    track = db.get(MediaBookTrack, track_id)
    if track is None or track.book_id != book.id:
        raise c.err(404, "NOT_FOUND")
    return track


def play_url(db: Session, user: User, book_id: UUID, track_id: UUID) -> dict:
    book = c.item_or_404(db, KIND_BOOK, book_id, user)
    c.require_access(db, user, KIND_BOOK, book)
    track = _track(db, book, track_id)
    if not c.file_path(track.file_key):
        raise c.err(404, "FILE_MISSING")
    return {"id": track.id, "url": c.signed_url(f"/api/v1/medien/track/{track.id}", track.id, user, "track")}


def stream_target(db: Session, track_id: UUID, token: str):
    """(path, content type) for a valid track token whose user still has access to the book."""
    user = c.read_token(db, token, track_id, "track")
    track = db.get(MediaBookTrack, track_id)
    if track is None:
        raise c.err(404, "NOT_FOUND")
    book = c.item_or_404(db, KIND_BOOK, track.book_id, user)
    c.require_access(db, user, KIND_BOOK, book)
    path = c.file_path(track.file_key)
    if path is None:
        raise c.err(404, "FILE_MISSING")
    return path, track.content_type


async def add(db: Session, user: User, book: MediaBook, file: UploadFile) -> MediaBookTrack:
    have, last = db.execute(select(func.count(), func.max(MediaBookTrack.position)).where(MediaBookTrack.book_id == book.id)).one()
    if have >= MAX_TRACKS:
        raise c.err(409, f"TOO_MANY_TRACKS: at most {MAX_TRACKS} per book.")
    key, ext, size = await c.save_upload(file, FOLDER, c.sniff_audio, c.MAX_AUDIO, "The audio file")
    duration = await asyncio.to_thread(duration_of, c.storage.ROOT / key)
    title = " ".join(Path(file.filename or "").stem.replace("_", " ").split())[:255] or f"Track {have + 1}"
    track = MediaBookTrack(book_id=book.id, position=(last or 0) + 1, title=title, file_key=key, content_type=c.CONTENT_TYPES[ext], file_size=size,
                           duration_ms=duration)
    db.add(track)
    db.commit()
    db.refresh(track)
    write_audit(db, actor_id=user.id, action="medien_book_track_added", details=f"{book.id} {track.id} {size} bytes")
    return track


async def delete(db: Session, user: User, book: MediaBook, track_id: UUID) -> None:
    track = _track(db, book, track_id)
    key = track.file_key
    db.delete(track)
    db.commit()
    await c.remove_file(key)
    write_audit(db, actor_id=user.id, action="medien_book_track_deleted", details=f"{book.id} {track_id}")
