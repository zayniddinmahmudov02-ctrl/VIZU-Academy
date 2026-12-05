import json
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_admin_panel_access
from app.db.session import get_db, release_db
from app.models.user import User
from app.schemas.vizu_multilevel import (
    VizuMultilevelCertificateStatus,
    VizuMultilevelTeacherSpeakingDetail,
    VizuMultilevelActivityStats,
    VizuMultilevelAdminAttemptItem,
    VizuMultilevelAdminAttemptsPage,
    VizuMultilevelAnalytics,
    VizuMultilevelHoerenAudioSlot,
    VizuMultilevelHoerenDiagnostics,
    VizuMultilevelLevelAnalytics,
    VizuMultilevelOverviewStats,
    VizuMultilevelQuestionInput,
    VizuMultilevelSpeakingTaskAdminCreate,
    VizuMultilevelSpeakingTaskAdminResponse,
    VizuMultilevelSpeakingTaskAdminUpdate,
    VizuMultilevelStatistics,
    VizuMultilevelStudentsPage,
    VizuMultilevelTaskAdmin,
    VizuMultilevelTaskAdminCreate,
    VizuMultilevelTaskAdminUpdate,
    VizuMultilevelWritingTaskAdminCreate,
    VizuMultilevelWritingTaskAdminResponse,
    VizuMultilevelWritingTaskAdminUpdate,
)
from app.services.admin import vizu_multilevel_admin_service as service
from app.services.admin import vizu_multilevel_writing_admin_service as writing_service
from app.services.admin import vizu_multilevel_content_admin_service as content_service
from app.services.admin import vizu_multilevel_speaking_admin_service as speaking_service
from app.services.admin.vizu_multilevel_content_admin_service import ContentConflictError
from app.services.teacher import vizu_multilevel_speaking_review_service as speaking_review_service
from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt
from app.services.vizu_multilevel import certificate_pdf, certificate_service
from app.services.vizu_multilevel import (
    hoeren_audio_service,
    hoeren_csv_import_service,
    hoeren_json_import_service,
    lesen_csv_import_service,
    lesen_json_import_service,
)

router = APIRouter(prefix="/admin/vizu-multilevel", tags=["Admin - VIZU-Multilevel"])


# ============================================================
# Overview / Analytics
# ============================================================


@router.get("/overview", response_model=VizuMultilevelOverviewStats)
def get_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.get_overview(db)


@router.get("/activity", response_model=VizuMultilevelActivityStats)
def get_activity(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.get_activity(db, days)


@router.get("/level-analytics", response_model=VizuMultilevelLevelAnalytics)
def get_level_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.get_level_analytics(db)


@router.get("/statistics", response_model=VizuMultilevelStatistics)
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.get_statistics(db)


@router.get("/analytics", response_model=VizuMultilevelAnalytics)
def get_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.get_analytics(db)


@router.get("/students", response_model=VizuMultilevelStudentsPage)
def list_students(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    sort: str = Query("best_score", pattern="^(best_score|level|attempts|date)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Per-student analytics: attempts used/remaining, Bestes Ergebnis (best of
    all final attempts), best level, last attempt. Default: best score desc."""
    return service.list_students(db, page=page, page_size=page_size, search=search, sort=sort, order=order)


# ============================================================
# Oxirgi testlar / Natijalar
# ============================================================


@router.get("/attempts", response_model=VizuMultilevelAdminAttemptsPage)
def list_attempts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    level: str | None = Query(None),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return service.list_attempts(db, page=page, page_size=page_size, search=search, level=level, status=status)


@router.get("/attempts/{attempt_id}", response_model=VizuMultilevelAdminAttemptItem)
def get_attempt_detail(
    attempt_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    detail = service.get_attempt_detail(db, attempt_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    return detail


def _attempt_or_404(db: Session, attempt_id: UUID) -> VizuMultilevelAttempt:
    attempt = db.get(VizuMultilevelAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    return attempt


@router.get("/attempts/{attempt_id}/certificate", response_model=VizuMultilevelCertificateStatus)
def get_attempt_certificate_status(
    attempt_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Certificate availability, number, level, Gesamtergebnis, date (read-only)."""
    attempt = _attempt_or_404(db, attempt_id)
    return {
        "attempt_id": attempt.id,
        "student_name": certificate_service.student_name(attempt.user),
        **certificate_service.certificate_status(db, attempt),
    }


@router.get("/attempts/{attempt_id}/certificate/pdf")
def download_attempt_certificate_pdf(
    attempt_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """The same PDF the student downloads (data of the attempt's owner)."""
    attempt = _attempt_or_404(db, attempt_id)
    try:
        data = certificate_service.build_certificate(db, attempt, attempt.user)
    except certificate_service.CertificateUnavailable as exc:
        raise HTTPException(status_code=404, detail=f"NO_CERTIFICATE_{exc.reason}")
    return certificate_pdf.certificate_pdf_response(data)


# ============================================================
# Lesen — read-only preview of the seeded content, plus a CSV import for
# re-entering/updating it (see services/vizu_multilevel/
# lesen_csv_import_service.py) — no manual question-by-question editor,
# per the module's original scope.
# ============================================================


@router.get("/lesen-content", response_model=list[VizuMultilevelTaskAdmin])
def get_lesen_content(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return content_service.list_tasks(db, "lesen")


@router.post("/lesen-content/import-csv")
async def import_lesen_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """CSV import for VIZU-Multilevel's own Lesen Aufgabe/question/option
    content. Safe to re-run: matches existing tasks/questions/options by
    their natural key and updates them in place instead of duplicating."""
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.")

    try:
        return lesen_csv_import_service.import_csv_text(db, text)
    except lesen_csv_import_service.CsvImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/lesen-content/import-json")
async def import_lesen_json(
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Replaces the Lesen content from a structured JSON dataset — the
    uploaded file, or the bundled app/content/vizu_multilevel/lesen.json when
    no file is sent. Transactional (a failure changes nothing); importing an
    identical dataset again is a no-op. Only Lesen content is affected."""
    try:
        if file is None:
            data = lesen_json_import_service.load_default()
        else:
            data = json.loads((await file.read()).decode("utf-8-sig"))
        return lesen_json_import_service.import_lesen(db, data)
    except (ValueError, UnicodeDecodeError) as exc:  # invalid JSON / encoding
        raise HTTPException(status_code=400, detail=f"Invalid JSON file: {exc}") from exc
    except lesen_json_import_service.LesenImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ============================================================
# Hören — read-only view of the already-seeded content, including each
# Aufgabe's attached audio (used by the "Hören" admin tab to drive
# per-Aufgabe audio upload/replace/preview)
# ============================================================


@router.get("/hoeren-content", response_model=list[VizuMultilevelTaskAdmin])
def get_hoeren_content(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return content_service.list_tasks(db, "hoeren")


@router.post("/hoeren-content/import-csv")
async def import_hoeren_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """CSV import for VIZU-Multilevel's own Hören Aufgabe/question/option
    content (see services/vizu_multilevel/hoeren_csv_import_service.py) —
    entirely independent of the regular course lesson's Quiz system.
    Safe to re-run: matches existing tasks/questions/options by their
    natural key and updates them in place instead of duplicating."""
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.")

    try:
        return hoeren_csv_import_service.import_csv_text(db, text)
    except hoeren_csv_import_service.CsvImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ============================================================
# Hören audio — one PROTECTED audio file per Aufgabe (1-5). The admin picks
# the Aufgabe explicitly; uploading again replaces the previous file.
# ============================================================


@router.get("/hoeren/diagnostics", response_model=VizuMultilevelHoerenDiagnostics)
def hoeren_diagnostics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Real database counts for Hören (Aufgaben / Tests / Optionen / Audio)."""
    return hoeren_json_import_service.content_stats(db)


@router.get("/hoeren/audio", response_model=list[VizuMultilevelHoerenAudioSlot])
def list_hoeren_audio(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return hoeren_audio_service.list_slots(db)


@router.post("/hoeren/audio", response_model=VizuMultilevelHoerenAudioSlot, status_code=201)
async def upload_hoeren_audio(
    aufgabe_number: int = Form(...),
    duration_seconds: int | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    await hoeren_audio_service.upload(db, aufgabe_number, file, duration_seconds)
    return next(slot for slot in hoeren_audio_service.list_slots(db) if slot["aufgabe_number"] == aufgabe_number)


@router.put("/hoeren/audio/{audio_id}", response_model=VizuMultilevelHoerenAudioSlot)
async def replace_hoeren_audio(
    audio_id: UUID,
    duration_seconds: int | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    audio = await hoeren_audio_service.replace(db, audio_id, file, duration_seconds)
    if audio is None:
        raise HTTPException(status_code=404, detail="Audio not found.")
    return next(slot for slot in hoeren_audio_service.list_slots(db) if slot["aufgabe_number"] == audio.aufgabe_number)


@router.delete("/hoeren/audio/{audio_id}", status_code=204)
def delete_hoeren_audio(
    audio_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    if not hoeren_audio_service.delete(db, audio_id):
        raise HTTPException(status_code=404, detail="Audio not found.")


@router.get("/hoeren/audio/{audio_id}/file")
def preview_hoeren_audio(
    audio_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Admin preview — streamed through the authenticated endpoint, no public URL."""
    audio = hoeren_audio_service.get_by_id(db, audio_id)
    if audio is None or not audio.storage_path:
        raise HTTPException(status_code=404, detail="Audio not found.")
    path = hoeren_audio_service.resolve_path(audio)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio file missing on disk.")
    file_response = FileResponse(path=path, media_type=audio.content_type)
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response


@router.post("/hoeren-content/import-json")
def import_hoeren_json(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Loads the bundled hoeren.json (5 Aufgaben x 4 questions, 1 point
    each). Replaces only Hören content, transactional, no-op when identical;
    uploaded audio is kept."""
    try:
        return hoeren_json_import_service.import_default(db)
    except hoeren_json_import_service.HoerenImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ============================================================
# Schreiben — full Aufgabe management (topic/instruction/word limits/
# image/points/rubric/order/status), unlike Lesen/Hören's read-only
# preview — this module explicitly asked for a real admin editor.
# ============================================================


@router.get("/schreiben-content", response_model=list[VizuMultilevelWritingTaskAdminResponse])
def list_schreiben_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return writing_service.list_tasks(db)


@router.post("/schreiben-content", response_model=VizuMultilevelWritingTaskAdminResponse, status_code=201)
def create_schreiben_task(
    data: VizuMultilevelWritingTaskAdminCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return writing_service.create_task(db, data)


@router.put("/schreiben-content/{task_id}", response_model=VizuMultilevelWritingTaskAdminResponse)
def update_schreiben_task(
    task_id: UUID,
    data: VizuMultilevelWritingTaskAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    task = writing_service.update_task(db, task_id, data)
    if task is None:
        raise HTTPException(status_code=404, detail="Aufgabe not found.")
    return task


@router.delete("/schreiben-content/{task_id}", status_code=204)
def delete_schreiben_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    if not writing_service.delete_task(db, task_id):
        raise HTTPException(status_code=404, detail="Aufgabe not found.")


# ============================================================
# Lesen / Hören content authoring (Aufgabe + questions + options)
# ============================================================


def _skill_or_404(skill: str) -> str:
    if skill not in content_service.CONTENT_SKILLS:
        raise HTTPException(status_code=404, detail="Unknown skill.")
    return skill


@router.post("/content/{skill}/tasks", response_model=VizuMultilevelTaskAdmin, status_code=201)
def create_content_task(
    skill: str,
    data: VizuMultilevelTaskAdminCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        return content_service.create_task(db, _skill_or_404(skill), data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.put("/content/tasks/{task_id}", response_model=VizuMultilevelTaskAdmin)
def update_content_task(
    task_id: UUID,
    data: VizuMultilevelTaskAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        task = content_service.update_task(db, task_id, data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Aufgabe not found.")
    return task


@router.delete("/content/tasks/{task_id}", status_code=204)
def delete_content_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    if not content_service.delete_task(db, task_id):
        raise HTTPException(status_code=404, detail="Aufgabe not found.")


@router.post("/content/tasks/{task_id}/questions", response_model=VizuMultilevelTaskAdmin, status_code=201)
def create_content_question(
    task_id: UUID,
    data: VizuMultilevelQuestionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        task = content_service.create_question(db, task_id, data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Aufgabe not found.")
    return task


@router.put("/content/questions/{question_id}", response_model=VizuMultilevelTaskAdmin)
def update_content_question(
    question_id: UUID,
    data: VizuMultilevelQuestionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        task = content_service.update_question(db, question_id, data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    return task


@router.delete("/content/questions/{question_id}", response_model=VizuMultilevelTaskAdmin)
def delete_content_question(
    question_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    task = content_service.delete_question(db, question_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    return task


# ============================================================
# Sprechen content authoring
# ============================================================


@router.get("/sprechen-content", response_model=list[VizuMultilevelSpeakingTaskAdminResponse])
def list_sprechen_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return speaking_service.list_tasks(db)


@router.post("/sprechen-content", response_model=VizuMultilevelSpeakingTaskAdminResponse, status_code=201)
def create_sprechen_task(
    data: VizuMultilevelSpeakingTaskAdminCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        return speaking_service.create_task(db, data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.put("/sprechen-content/{task_id}", response_model=VizuMultilevelSpeakingTaskAdminResponse)
def update_sprechen_task(
    task_id: UUID,
    data: VizuMultilevelSpeakingTaskAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        task = speaking_service.update_task(db, task_id, data)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Aufgabe not found.")
    return task


@router.delete("/sprechen-content/{task_id}", status_code=204)
def delete_sprechen_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    try:
        deleted = speaking_service.delete_task(db, task_id)
    except ContentConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Aufgabe not found.")


@router.get("/attempts/{attempt_id}/sprechen", response_model=VizuMultilevelTeacherSpeakingDetail)
def get_attempt_sprechen_detail(
    attempt_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """A student's Sprechen: audio (via the endpoint below), transcript,
    AI scores per Aufgabe, AI feedback and the internal task levels."""
    detail = speaking_review_service.get_speaking_detail_for_teacher(db, attempt_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Sprechen not submitted for this attempt.")
    return detail


@router.get("/attempts/{attempt_id}/sprechen/submissions/{submission_id}/audio")
def get_attempt_sprechen_audio(
    attempt_id: UUID,
    submission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    found = speaking_review_service.get_audio(db, attempt_id, submission_id)
    if found is None or not found[0].exists():
        raise HTTPException(status_code=404, detail="Recording not found.")
    path, content_type = found
    file_response = FileResponse(path=path, media_type=content_type)
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response
