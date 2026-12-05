"""Ustozga Savol API. Students (`get_current_user`, own questions only) under /teacher-questions; teachers and the Super Admin
(`require_teacher_panel_access`) under /teacher/questions. Rules: app/services/teacher_questions/service.py."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_teacher_panel_access
from app.db.session import get_db, release_db
from app.models.user import User
from app.services.teacher_questions import service

router = APIRouter(prefix="/teacher-questions", tags=["Ustozga Savol"])
staff_router = APIRouter(prefix="/teacher/questions", tags=["Ustozga Savol (teacher panel)"])


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=1, max_length=service.REPLY_MAX * 2)


class StaffReplyIn(MessageIn):
    status: str | None = Field(default=None, max_length=12)


class StatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(max_length=12)


class AssignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    teacher_id: UUID | None = None


def _private(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"


# ------------------------------------------------------------------ student
@router.get("/usage")
def get_usage(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _private(response)
    return service.usage(db, user)


@router.post("", status_code=201)
def submit(response: Response, title: str = Form(...), body: str = Form(...), level: str = Form(...), category: str = Form(...),
           file: UploadFile | None = File(None), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _private(response)
    return service.create(db, user, title, body, level, category, file)


@router.get("/my-questions")
def my_questions(response: Response, status: str | None = None, page: int = 1, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _private(response)
    return service.list_mine(db, user, status, page)


@router.get("/{question_id}")
def get_question(question_id: UUID, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _private(response)
    return service.get_mine(db, user, question_id)


@router.post("/{question_id}/follow-up")
def post_follow_up(question_id: UUID, payload: MessageIn, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _private(response)
    return service.follow_up(db, user, question_id, payload.body)


@router.get("/{question_id}/attachment")
def get_attachment(question_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    path, name, mime = service.my_attachment(db, user, question_id)
    release_db(db)
    return FileResponse(path, media_type=mime, filename=name, headers={"Cache-Control": "private, no-store"})


# ------------------------------------------------------------------ teacher panel
@staff_router.get("")
def staff_list(response: Response, status: str | None = None, level: str | None = None, student: str | None = None, unassigned: bool = False,
               page: int = 1, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.list_for_staff(db, staff, status, level, student, unassigned, page)


@staff_router.get("/statistics")
def staff_statistics(response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.statistics(db, staff)


@staff_router.get("/teachers")
def staff_teachers(response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return {"items": service.teachers(db)}


@staff_router.get("/{question_id}")
def staff_get(question_id: UUID, response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.get_for_staff(db, staff, question_id)


@staff_router.post("/{question_id}/reply")
def staff_reply(question_id: UUID, payload: StaffReplyIn, response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.reply(db, staff, question_id, payload.body, payload.status)


@staff_router.post("/{question_id}/status")
def staff_status(question_id: UUID, payload: StatusIn, response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.set_status(db, staff, question_id, payload.status)


@staff_router.post("/{question_id}/assign")
def staff_assign(question_id: UUID, payload: AssignIn, response: Response, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    _private(response)
    return service.assign(db, staff, question_id, payload.teacher_id)


@staff_router.get("/{question_id}/attachment")
def staff_attachment(question_id: UUID, db: Session = Depends(get_db), staff: User = Depends(require_teacher_panel_access)):
    path, name, mime = service.staff_attachment(db, staff, question_id)
    release_db(db)
    return FileResponse(path, media_type=mime, filename=name, headers={"Cache-Control": "private, no-store"})
