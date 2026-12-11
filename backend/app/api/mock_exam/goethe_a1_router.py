"""Goethe A1 Modelltests (Vorbereitung → Goethe A1). Only the overview lives here: a started attempt uses the generic exam endpoints
(/multilevel-exam/attempts/..., own attempts only), answer keys / preview / override / AI re-run the /admin/multilevel-exam endpoints, the Hören
audio /admin/multilevel-audio?exam=goethe-a1. Scoring rules: services/mock_exam/goethe_a1.py.

Student lists `get_current_user`; the admin test list `require_admin_panel_access`, the attempts (personal data) `require_content_editor`.
Illustrations (new pilot pictures, services/mock_exam/goethe_a1_illustrations.py): list + files `require_admin_panel_access` (no-store), decision
`require_content_editor`; a decision never changes a Modelltest."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor
from app.db.session import get_db
from app.models.user import User
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import goethe_a1_illustrations as illustrations
from app.services.mock_exam import multilevel_exam_service as exam

PRIVATE = {"Cache-Control": "private, no-store"}


class IllustrationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["PENDING", "APPROVED", "REJECTED"]
    note: str | None = Field(default=None, max_length=300)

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


@admin_router.get("/illustrations")
def illustrations_overview(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return illustrations.overview(db)


@admin_router.get("/illustrations/composite/{name}")
def illustration_composite(name: str, _: User = Depends(require_admin_panel_access)):
    return FileResponse(illustrations.composite_path(name), media_type="image/png", headers=PRIVATE)


@admin_router.get("/illustrations/{asset_id}/image")
def illustration_image(asset_id: str, _: User = Depends(require_admin_panel_access)):
    return FileResponse(illustrations.image_path(asset_id), media_type="image/png", headers=PRIVATE)


@admin_router.put("/illustrations/{asset_id}")
def illustration_decide(asset_id: str, data: IllustrationDecision, request: Request, db: Session = Depends(get_db),
                        admin: User = Depends(require_content_editor)):
    return illustrations.decide(db, admin.id, asset_id, data.status, data.note, request.client.host if request.client else None)
