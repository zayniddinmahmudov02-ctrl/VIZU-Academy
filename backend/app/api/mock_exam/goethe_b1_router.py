"""Goethe B1 Modelltests (Vorbereitung → Goethe B1). Only the overview lives here: a started attempt uses the generic exam endpoints
(/multilevel-exam/attempts/..., own attempts only), answer keys / preview / override / AI re-run the /admin/multilevel-exam endpoints.
Scoring rules: services/mock_exam/goethe_b1.py.

Student lists `get_current_user`; the admin test list `require_admin_panel_access`, the attempts (personal data) `require_content_editor`.
The footer texts carry no answers or transcripts."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor
from app.db.session import get_db
from app.models.user import User
from app.services.mock_exam import goethe_b1 as goethe
from app.services.mock_exam import multilevel_exam_service as exam

router = APIRouter(prefix="/goethe-b1", tags=["Goethe B1 Modelltests (student)"])
admin_router = APIRouter(prefix="/admin/goethe-b1", tags=["Goethe B1 Modelltests (staff)"])


@router.get("/exams")
def list_exams(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return exam.list_exams(db, user, goethe.level_ids(db))


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return exam.history(db, user, goethe.level_ids(db))


@router.get("/info")
def info(_: User = Depends(get_current_user)):
    """Footer texts (disclaimer, credits) and the exam rules shown on the start page."""
    return {"disclaimer": goethe.DISCLAIMER, "credits": goethe.CREDITS, "rule": goethe.pass_rule(), "minutes": goethe.DEFAULT_MINUTES}


@admin_router.get("/tests")
def admin_tests(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return exam.admin_tests(db, goethe.level_ids(db))


@admin_router.get("/attempts")
def admin_attempts(model_test_id: UUID | None = None, status: str | None = None, db: Session = Depends(get_db),
                   _: User = Depends(require_content_editor)):
    return exam.admin_attempts(db, model_test_id, status, level_ids=goethe.level_ids(db))
