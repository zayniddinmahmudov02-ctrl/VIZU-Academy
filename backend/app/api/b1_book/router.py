"""Student endpoints of the B1 book-page lessons: layout (no answer keys), page images and audio.

Every route needs the lesson gate (`require_lesson_access`: free preview / purchase / staff + LMS lock rules). Pages and audio are only
served when the lesson's own layout uses them (a student of lesson 1 cannot read lesson 9's pages) and never return storage paths."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.dependencies.progress import require_lesson_access
from app.db.session import get_db, release_db
from app.models.lesson import Lesson
from app.models.user import User
from app.services import b1_book

router = APIRouter(prefix="/b1-book", tags=["B1 book pages"])

_PAGE_CACHE = {"Cache-Control": "private, max-age=86400"}
_AUDIO_CACHE = {"Cache-Control": "private, no-store"}


def _lesson_layout(db: Session, lesson_id: UUID) -> dict:
    lesson = db.get(Lesson, lesson_id)
    number = b1_book.b1_lesson_number(db, lesson) if lesson else None
    data = b1_book.layout(number) if number else None
    if data is None:
        raise HTTPException(status_code=404, detail="B1_BOOK_NOT_AVAILABLE")
    return data


@router.get("/{lesson_id}/layout")
def get_layout(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    data = _lesson_layout(db, lesson_id)
    release_db(db)
    return data


@router.get("/{lesson_id}/pages/{page}")
def get_page(lesson_id: UUID, page: int, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    data = _lesson_layout(db, lesson_id)
    path = b1_book.page_file(page)
    if page not in b1_book.layout_pages(data) or not path.is_file():
        raise HTTPException(status_code=404, detail="Page not found.")
    release_db(db)
    return FileResponse(path, media_type="image/webp", headers=_PAGE_CACHE)


@router.get("/{lesson_id}/audio/{name}")
def get_audio(lesson_id: UUID, name: str, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    data = _lesson_layout(db, lesson_id)
    path = b1_book.audio_file(name)
    if path is None or name not in b1_book.layout_audio(data) or not path.is_file():
        raise HTTPException(status_code=404, detail="Audio not found.")
    release_db(db)
    return FileResponse(path, media_type="audio/mpeg", headers=_AUDIO_CACHE)
