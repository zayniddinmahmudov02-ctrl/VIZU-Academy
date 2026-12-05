"""Teacher Panel → Imtihonlar (owner 2026-12-05): the exams of the students the viewer may see, one profile per attempt, the Sprechen evaluation Teil
by Teil and the recordings. Every route: require_teacher_panel_access (TEACHER or SUPER_ADMIN, own password set); what a teacher may see is decided
in app.services.teacher.exams (a student outside the scope is a 404, a SUPER_ADMIN sees everything); the Sprechen scoring is validated again on the
server (app.services.mock_exam.multilevel_speaking_eval). Responses are never cached."""

from datetime import date
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_teacher_panel_access
from app.core.client_ip import client_ip
from app.db.session import get_db, release_db
from app.models.user import User
from app.services.teacher import exams

router = APIRouter(prefix="/teacher/exams", tags=["Teacher Panel - Exams"])

NO_STORE = "private, no-store"
Status = Literal["IN_PROGRESS", "SUBMITTED", "AWAITING_EVALUATION", "EVALUATED"]
SectionStatus = Literal["NOT_STARTED", "IN_PROGRESS", "SUBMITTED", "AWAITING_EVALUATION", "EVALUATED"]
Section = Literal["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"]


def _private(response: Response) -> None:
    response.headers["Cache-Control"] = NO_STORE


@router.get("/overview")
def overview(response: Response, db: Session = Depends(get_db), user: User = Depends(require_teacher_panel_access)):
    """Every exam type that exists (Multilevel, Goethe A1, the VIZU level check …) with the students, attempts, evaluated / awaiting counts, the average
    and the four sections of each."""
    _private(response)
    return exams.overview(db, user)


@router.get("/attempts")
def attempts(response: Response, exam: str = Query(..., min_length=1, max_length=80), status: Status | None = None, section: Section | None = None,
             section_status: SectionStatus | None = None, search: str | None = Query(None, max_length=120), date_from: date | None = None,
             date_to: date | None = None, sort: Literal["newest", "oldest", "name", "score"] = "newest", page: int = Query(1, ge=1),
             page_size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_teacher_panel_access)):
    """One page of the attempts of one exam type (exam = the key of /overview), filtered by status, by the status of one section, by student
    (name, user name, e-mail, id) and by date; `counts` are the tab numbers of the same filter without the status."""
    _private(response)
    return exams.list_attempts(db, user, exam_key=exam, status=status, section=section, section_status=section_status, search=search,
                               date_from=date_from, date_to=date_to, sort=sort, page=page, page_size=page_size)


@router.get("/attempts/{attempt_id}")
def attempt(attempt_id: UUID, response: Response, db: Session = Depends(get_db), user: User = Depends(require_teacher_panel_access)):
    """The profile of one attempt: student, exam, attempt number / date / status, total, the four sections and their Teile with answers, points,
    maximum, percentage, status, comment and evaluator."""
    _private(response)
    return exams.attempt_detail(db, user, attempt_id)


class SpeakingEvaluationIn(BaseModel):
    """`points`: {"1.1": 0–5, "1.2": 0–5, "2": 0–5, "3": 0–6}, steps of 0.5, all four required — the server validates every value."""

    model_config = ConfigDict(extra="forbid")
    points: dict[str, Any]
    feedback: str | None = None
    teil_feedback: dict[str, Any] | None = None


@router.post("/attempts/{attempt_id}/speaking-evaluation")
def evaluate_speaking(attempt_id: UUID, data: SpeakingEvaluationIn, request: Request, response: Response, db: Session = Depends(get_db),
                      user: User = Depends(require_teacher_panel_access)):
    """Score the Sprechen section of a Multilevel attempt Teil by Teil (raw 0–21 → the official 0–75 table). A teacher may only evaluate attempts of
    their students and never replaces a colleague's evaluation (409); the Super Admin may always."""
    _private(response)
    return exams.evaluate_speaking(db, user, attempt_id, data.points, data.feedback, data.teil_feedback, client_ip(request))


@router.get("/recordings/{submission_id}")
def recording(submission_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_teacher_panel_access)):
    """A Sprechen recording of an attempt the viewer may see (else 404)."""
    path, media_type = exams.recording(db, user, submission_id)
    file_response = FileResponse(path, media_type=media_type, headers={"Cache-Control": NO_STORE, "X-Content-Type-Options": "nosniff"})
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response
