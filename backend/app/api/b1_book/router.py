"""Student endpoints of the A1 / A2 / B1 / C1 book-page lessons: layout (no answer keys), page images, cut-outs, audio, the saved answers and the hand-in of the
closed sections.

Every route needs the lesson gate (`require_lesson_access`: free preview / purchase / staff + LMS lock rules). Pages, cut-outs and audio are only
served when the lesson's own layout uses them (a student of lesson 1 cannot read lesson 9's pages), never return storage paths, and a
Musterlösung only after the student handed in the task it belongs to. Answers are only ever read / written for the caller."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.progress import require_lesson_access
from app.db.session import get_db, release_db
from app.models.lesson import Lesson
from app.models.user import User
from app.services import b1_book
from app.services.b1_book import answers as book_answers
from app.services.lms import progress as lms_progress

router = APIRouter(prefix="/b1-book", tags=["Book pages"])

_PAGE_CACHE = {"Cache-Control": "private, max-age=86400"}
_AUDIO_CACHE = {"Cache-Control": "private, no-store"}
_MODEL_CACHE = {"Cache-Control": "private, no-store"}  # a Musterlösung is never cached: it must disappear if the hand-in is withdrawn


def _lesson_layout(db: Session, lesson_id: UUID) -> tuple[int, dict]:
    lesson = db.get(Lesson, lesson_id)
    book = b1_book.lesson_book(db, lesson) if lesson else None
    data = b1_book.layout(book[1], book[0]) if book else None
    number = book[1] if book else None
    if data is None:
        raise HTTPException(status_code=404, detail="B1_BOOK_NOT_AVAILABLE")
    return number, data


def _model_unlocked(db: Session, user: User, lesson_id: UUID, number: int, data: dict, owners: set[str]) -> bool:
    return bool(owners & book_answers.handed_in(db, user.id, lesson_id, number, data))


@router.get("/{lesson_id}/layout")
def get_layout(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    _, data = _lesson_layout(db, lesson_id)
    release_db(db)
    return data


@router.get("/{lesson_id}/pages/{page}")
def get_page(lesson_id: UUID, page: int, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    number, data = _lesson_layout(db, lesson_id)
    path = b1_book.page_file(page, b1_book.level_of(data))
    headers = _PAGE_CACHE
    if page not in b1_book.layout_pages(data):
        owners = b1_book.model_pages(data).get(page)
        if not owners or not _model_unlocked(db, user, lesson_id, number, data, owners):
            raise HTTPException(status_code=404, detail="Page not found.")
        headers = _MODEL_CACHE
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Page not found.")
    release_db(db)
    return FileResponse(path, media_type="image/webp", headers=headers)


@router.get("/{lesson_id}/crops/{page}/{x}/{y}/{w}/{h}")
def get_crop(lesson_id: UUID, page: int, x: int, y: int, w: int, h: int, db: Session = Depends(get_db),
             user: User = Depends(require_lesson_access)):
    """A cut-out of a page, exactly as the layout lists it (the task text of Schreiben, a Musterlösung): the rest of the page stays on the server."""
    number, data = _lesson_layout(db, lesson_id)
    specs = b1_book.crop_specs(data)
    key = (page, x, y, w, h)
    if key not in specs:
        raise HTTPException(status_code=404, detail="Page not found.")
    owner = specs[key]
    if owner is not None and not _model_unlocked(db, user, lesson_id, number, data, {owner}):
        raise HTTPException(status_code=404, detail="Page not found.")
    release_db(db)
    image = b1_book.crop_image(*key, b1_book.level_of(data))
    if image is None:
        raise HTTPException(status_code=404, detail="Page not found.")
    return Response(image, media_type="image/webp", headers=_PAGE_CACHE if owner is None else _MODEL_CACHE)


@router.get("/{lesson_id}/audio/{name}")
def get_audio(lesson_id: UUID, name: str, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    _, data = _lesson_layout(db, lesson_id)
    path = b1_book.audio_file(name, b1_book.level_of(data))
    if path is None or name not in b1_book.layout_audio(data) or not path.is_file():
        raise HTTPException(status_code=404, detail="Audio not found.")
    release_db(db)
    return FileResponse(path, media_type="audio/mpeg", headers=_AUDIO_CACHE)


class AnswersIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: dict[str, str] = Field(default_factory=dict, max_length=book_answers.MAX_CELLS)


@router.get("/{lesson_id}/state")
def get_state(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    """The caller's saved cells, the result of the handed-in closed sections (right / wrong only for confirmed keys) and the hand-in tasks."""
    number, data = _lesson_layout(db, lesson_id)
    state = book_answers.student_state(db, user.id, lesson_id, number, data)
    release_db(db)
    return state


@router.put("/{lesson_id}/answers")
def put_answers(lesson_id: UUID, body: AnswersIn, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    _, data = _lesson_layout(db, lesson_id)
    book_answers.save_answers(db, user.id, lesson_id, data, body.answers)
    if "learn" in body.answers:  # the Wortschatz tick counts for the lesson's completion
        lms_progress.sync_lesson(db, user.id, lesson_id)
    return {"saved": len(body.answers)}


@router.post("/{lesson_id}/submit/{section}")
def post_submit(lesson_id: UUID, section: str, db: Session = Depends(get_db), user: User = Depends(require_lesson_access)):
    """Hands in Lesen or Hören. The answers are graded on the server; the student only sees right / wrong once the owner confirmed the key."""
    number, data = _lesson_layout(db, lesson_id)
    row = book_answers.submit_closed(db, user.id, lesson_id, data, section)
    grade = book_answers.grade(number, data, section, row.answers or {})
    lms_progress.sync_lesson(db, user.id, lesson_id)
    return {"submitted": True, "graded": grade["confirmed"], "total": grade["total"],
            **({"correct": grade["correct"], "cells": grade["cells"]} if grade["confirmed"] else {})}
