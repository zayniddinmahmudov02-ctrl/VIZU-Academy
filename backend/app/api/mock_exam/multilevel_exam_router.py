"""Multilevel exam mode — rules in app/services/mock_exam/multilevel_exam_service.py.

Student (`get_current_user`, own attempts only; someone else's attempt is a 404): /multilevel-exam/...
Staff (2026-11-28, owner: teachers only look, the Super Admin changes scores): results + recordings + statistics `require_content_editor`
(teachers see their groups' results under /groups/{id}/multilevel), score override / clear + AI re-evaluation `require_super_admin`,
preview `require_admin_panel_access`, scoring settings read `require_admin_panel_access` / write `require_super_admin`,
answer keys (Lesen / Hören table, import) read `require_admin_panel_access` / write `require_content_editor`."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Path, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor, require_super_admin
from app.db.session import get_db
from app.models.user import User
from app.services.mock_exam import multilevel_ai
from app.services.mock_exam import multilevel_exam_service as svc
from app.services.mock_exam import multilevel_keys as keys

router = APIRouter(prefix="/multilevel-exam", tags=["Multilevel exam (student)"])
admin_router = APIRouter(prefix="/admin/multilevel-exam", tags=["Multilevel exam (staff)"])

SectionType = Path(pattern="^(LESEN|HOEREN|SCHREIBEN|SPRECHEN)$")


class StartAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_test_id: UUID


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: UUID
    option_ids: list[UUID] = Field(default_factory=list, max_length=20)


class WritingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer_text: str = Field(default="", max_length=svc.MAX_TEXT)


class GradeIn(BaseModel):
    """Super Admin override of one section score; `score` null clears the override (the rule / AI score counts again)."""

    model_config = ConfigDict(extra="forbid")
    # 100 = the largest section maximum of any exam (Goethe B1); override_section checks the exam own maximum (Multilevel 75, Goethe A1 12, A2 20)
    score: int | None = Field(default=None, ge=0, le=100)
    # Schreiben 0–36 / Sprechen 0–21: converted by the official table on the server (convert_raw); the final score is then not needed
    raw_score: float | None = Field(default=None, ge=0, le=36)
    reason: str = Field(min_length=3, max_length=1000)
    feedback: str | None = Field(default=None, max_length=5000)


class SettingsIn(BaseModel):
    """Every field optional — what is not sent stays. Tables: lesen_table = 36 scores (0–35 correct), schreiben_table = [from, to, score] rows."""

    model_config = ConfigDict(extra="forbid")
    score_50: str | None = Field(default=None, pattern="^(UNGEKLAERT|B1|B2)$")
    overall_rule: str | None = Field(default=None, pattern="^(UNCONFIRMED|AVERAGE|LOWEST)$")
    bands: dict[str, int] | None = None
    lesen_table: list[int] | None = Field(default=None, min_length=36, max_length=36)
    schreiben_table: list[list[float]] | None = Field(default=None, min_length=1, max_length=200)
    sprechen_table: list[int] | None = Field(default=None, min_length=43, max_length=43)


class KeysIn(BaseModel):
    """{"section": "HOEREN", "answers": {"1": "b", "2": "R", …}} — numbers are the running question numbers of the section."""

    model_config = ConfigDict(extra="forbid")
    section: str = Field(default="HOEREN", pattern="^(LESEN|HOEREN)$")
    answers: dict[str, str] = Field(min_length=1, max_length=100)
    require_complete: bool = False


class KeysImportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    section: str = Field(default="HOEREN", pattern="^(LESEN|HOEREN)$")
    text: str = Field(max_length=keys.MAX_TEXT)
    dry_run: bool = True


def _private_audio(path, media_type: str) -> FileResponse:
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


# ── student ────────────────────────────────────────────────────


@router.get("/exams")
def list_exams(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.list_exams(db, user)


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.history(db, user)


@router.post("/attempts")
def start_attempt(data: StartAttempt, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    attempt = svc.start_attempt(db, user, data.model_test_id)
    return svc.attempt_view(db, user, attempt.id)


@router.get("/attempts/{attempt_id}")
def attempt_view(attempt_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.attempt_view(db, user, attempt_id)


@router.post("/attempts/{attempt_id}/sections/{section_type}/start")
def start_section(attempt_id: UUID, section_type: str = SectionType, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    svc.start_section(db, user, attempt_id, section_type)
    return svc.section_paper(db, user, attempt_id, section_type)


@router.get("/attempts/{attempt_id}/sections/{section_type}")
def section_paper(attempt_id: UUID, section_type: str = SectionType, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.section_paper(db, user, attempt_id, section_type)


@router.put("/attempts/{attempt_id}/sections/{section_type}/answers")
def save_answer(attempt_id: UUID, data: AnswerIn, section_type: str = SectionType, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    return svc.save_answer(db, user, attempt_id, section_type, data.question_id, data.option_ids)


@router.put("/attempts/{attempt_id}/writing/{writing_task_id}")
def save_writing(attempt_id: UUID, writing_task_id: UUID, data: WritingIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.save_writing(db, user, attempt_id, writing_task_id, data.answer_text)


@router.post("/attempts/{attempt_id}/speaking/{speaking_task_id}")
async def upload_recording(attempt_id: UUID, speaking_task_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    return await svc.upload_recording(db, user, attempt_id, speaking_task_id, file)


@router.post("/attempts/{attempt_id}/sections/{section_type}/submit")
def submit_section(attempt_id: UUID, section_type: str = SectionType, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.submit_section(db, user, attempt_id, section_type)


@router.post("/attempts/{attempt_id}/finish")
def finish_attempt(attempt_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.finish_attempt(db, user, attempt_id)


@router.get("/attempts/{attempt_id}/results")
def results(attempt_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.results(db, user, attempt_id)


@router.get("/recordings/{submission_id}")
def own_recording(submission_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _private_audio(*svc.recording_file(db, user, submission_id, staff=False))


# ── staff ──────────────────────────────────────────────────────


@admin_router.get("/attempts")
def admin_attempts(model_test_id: UUID | None = None, status: str | None = None, db: Session = Depends(get_db),
                   _: User = Depends(require_content_editor)):
    return svc.admin_attempts(db, model_test_id, status)


@admin_router.get("/attempts/{attempt_id}")
def admin_attempt(attempt_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_content_editor)):
    return svc.admin_attempt_detail(db, attempt_id)


@admin_router.put("/attempts/{attempt_id}/sections/{section_type}/grade")
def grade_section(attempt_id: UUID, data: GradeIn, section_type: str = SectionType, db: Session = Depends(get_db),
                  user: User = Depends(require_super_admin)):
    """Override (or clear) any section score — Lesen, Hören, Schreiben, Sprechen. History: ai_evaluations + audit log."""
    return svc.override_section(db, user, attempt_id, section_type, data.score, data.reason, data.feedback, raw=data.raw_score)


@admin_router.post("/attempts/{attempt_id}/sections/{section_type}/reevaluate")
def reevaluate_section(attempt_id: UUID, background_tasks: BackgroundTasks, section_type: str = SectionType, db: Session = Depends(get_db),
                       user: User = Depends(require_super_admin)):
    """Run the AI again for Schreiben / Sprechen; an override stays in force."""
    detail = svc.request_reevaluation(db, user, attempt_id, section_type)
    section_id = next((s.get("section_id") for s in detail["sections"] if s["type"] == section_type), None)
    if section_id:
        background_tasks.add_task(multilevel_ai.run_section, section_id)
    return detail


@admin_router.get("/recordings/{submission_id}")
def staff_recording(submission_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return _private_audio(*svc.recording_file(db, user, submission_id, staff=True))


@admin_router.get("/statistics")
def statistics(db: Session = Depends(get_db), _: User = Depends(require_content_editor)):
    return svc.statistics(db)


@admin_router.get("/model-tests/{model_test_id}/preview")
def preview(model_test_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return svc.admin_preview(db, model_test_id, user.id)


@admin_router.get("/model-tests/{model_test_id}/answer-keys")
def get_answer_keys(model_test_id: UUID, section: str = Query(default="HOEREN", pattern="^(LESEN|HOEREN)$"), db: Session = Depends(get_db),
                    _: User = Depends(require_admin_panel_access)):
    """The numbered answer-key table of one section (Hören by default) and what still blocks publishing."""
    return keys.key_table(db, model_test_id, section)


@admin_router.put("/model-tests/{model_test_id}/answer-keys")
def put_answer_keys(model_test_id: UUID, data: KeysIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    """Saves answers ({number: letter}); `require_complete` demands every question (and nothing beyond) — all or nothing."""
    entries: dict[int, str] = {}
    for number, token in data.answers.items():
        if not number.isdigit() or len(number) > 3 or int(number) in entries:
            raise HTTPException(status_code=422, detail=f"INVALID_KEYS: „{number[:10]}“ ist keine Fragennummer.")
        entries[int(number)] = token
    return keys.apply_keys(db, user, model_test_id, data.section, entries, require_complete=data.require_complete, source="admin")


@admin_router.post("/model-tests/{model_test_id}/answer-keys/import")
def import_answer_keys(model_test_id: UUID, data: KeysImportIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    """Reads "1-b, 2-b, …": a dry run checks it (count, letters per question type) and shows the result; without dry_run a fully valid list is saved."""
    return keys.import_text(db, user, model_test_id, data.section, data.text, dry_run=data.dry_run)


@admin_router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return svc.settings_view(svc.get_settings(db)) | {"score_50_choices": list(svc.SCORE_50_CHOICES), "overall_rules": list(svc.OVERALL_RULES)}


@admin_router.put("/settings")
def put_settings(data: SettingsIn, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    return svc.update_settings(db, user, data.score_50, data.overall_rule, bands=data.bands, lesen_table=data.lesen_table,
                               schreiben_table=data.schreiben_table, sprechen_table=data.sprechen_table)
