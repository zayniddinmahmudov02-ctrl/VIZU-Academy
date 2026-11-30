"""Goethe A1 Modelltests (Vorbereitung → Goethe A1). Only the overview lives here: a started attempt uses the generic exam endpoints
(/multilevel-exam/attempts/..., own attempts only), answer keys / preview / override / AI re-run the /admin/multilevel-exam endpoints, the Hören
audio /admin/multilevel-audio?exam=goethe-a1. Scoring rules: services/mock_exam/goethe_a1.py.

Student lists `get_current_user`; the admin test list `require_admin_panel_access`, the attempts (personal data) `require_content_editor`."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor
from app.db.session import get_db
from app.models.user import User
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import multilevel_exam_service as exam

router = APIRouter(prefix="/goethe-a1", tags=["Goethe A1 Modelltests (student)"])
admin_router = APIRouter(prefix="/admin/goethe-a1", tags=["Goethe A1 Modelltests (staff)"])


@router.get("/exams")
def list_exams(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return exam.list_exams(db, user, goethe.level_ids(db))


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return exam.history(db, user, goethe.level_ids(db))


@admin_router.get("/tests")
def admin_tests(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return exam.admin_tests(db, goethe.level_ids(db))


@admin_router.get("/attempts")
def admin_attempts(model_test_id: UUID | None = None, status: str | None = None, db: Session = Depends(get_db),
                   _: User = Depends(require_content_editor)):
    return exam.admin_attempts(db, model_test_id, status, level_ids=goethe.level_ids(db))
