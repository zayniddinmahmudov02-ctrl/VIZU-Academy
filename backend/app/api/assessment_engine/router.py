import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_super_admin
from app.api.dependencies.progress import require_lesson_access
from app.api.dependencies.section_gate import require_lesen_unlocked
from app.db.session import get_db, release_db
from app.models.user import User
from app.services.teacher.scope import teacher_course_ids_or_none

from app.schemas.assessment_engine import (
    AnswerResponse,
    AnswerSubmit,
    AssessmentAttemptCreate,
    AssessmentAttemptResponse,
    AssessmentFullResponse,
    AssessmentResponse,
    AssessmentResultResponse,
    AssessmentSectionResponse,
    AssessmentTaskResponse,
    AudioPlayStatusResponse,
    PendingSpeakingReviewItem,
    PendingWritingReviewItem,
    PublicAssessment,
    SpeakingEvaluationResponse,
    SpeakingResultResponse,
    SpeakingReviewInput,
    SpeakingSubmissionResponse,
    TaskValidationResponse,
    TeacherReviewInput,
    WritingEvaluationResponse,
    WritingResultResponse,
    WritingSubmissionResponse,
    WritingSubmissionSave,
)

from app.services.assessment_engine import (
    attempt_service,
    audio_service,
    crud_service,
    public_service,
    speaking_service,
    writing_service,
)

router = APIRouter(tags=["Assessment Engine"])


# ============================================================
# Assessments (admin — Super Admin only per spec section 11)
# ============================================================

@router.get("/assessments", response_model=list[AssessmentResponse])
def list_assessments(
    assessment_type: str | None = None,
    status: str | None = None,
    lesson_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    return crud_service.list_assessments(db, assessment_type, status, lesson_id)


@router.get("/assessments/{assessment_id}", response_model=AssessmentResponse)
def get_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    assessment = crud_service.get_assessment(db, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return assessment


@router.get("/assessments/{assessment_id}/full", response_model=AssessmentFullResponse)
def get_assessment_full(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    """Assessment with every section -> task -> question -> option eagerly
    loaded, for the builder UI (avoids N+1 waterfall requests)."""
    assessment = crud_service.get_assessment_with_sections(db, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return assessment


# ============================================================
# Sections
# ============================================================

@router.get("/assessments/{assessment_id}/sections", response_model=list[AssessmentSectionResponse])
def list_sections(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    return crud_service.list_sections(db, assessment_id)


# ============================================================
# Tasks
# ============================================================

@router.get("/sections/{section_id}/tasks", response_model=list[AssessmentTaskResponse])
def list_tasks(
    section_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    return crud_service.list_tasks(db, section_id)


@router.get("/tasks/{task_id}", response_model=AssessmentTaskResponse)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    task = crud_service.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task


# ============================================================
# Kompetenz integration points — Course Lesson admin and ModelTest admin
# both call these to get the AssessmentSection for a given skill,
# creating it (and its wrapping Assessment) on first use. This is the
# reusable attachment point the Task Manager component builds on for
# either source without the admin ever managing an Assessment directly.
# ============================================================

@router.get("/tasks/{task_id}/validate", response_model=TaskValidationResponse)
def validate_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    """Called by the builder before allowing Publish — e.g. a
    MULTIPLE_CHOICE question with zero correct options, or a CLOZE_TEXT
    gap with no correct answer set."""
    errors = crud_service.validate_task(db, task_id)
    return {"task_id": task_id, "is_publishable": len(errors) == 0, "errors": errors}


# ============================================================
# Audio (HOEREN) — admin upload/replace/delete, secure serving,
# server-enforced play count
# ============================================================

@router.get("/audio/{task_id}")
def get_task_audio(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The only real way to fetch audio bytes — not a public URL, not the
    /uploads static mount. Re-checks permission on every single request:
    super admin, or a PUBLISHED assessment (and, for MOCK_TEST, an
    existing attempt on it) — see audio_service.authorize_audio_access."""
    audio = audio_service.authorize_audio_access(db, task_id, current_user)
    path = audio_service.resolve_audio_path(audio)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio file missing on disk.")
    file_response = FileResponse(path=path, media_type=audio.content_type, filename=audio.filename)
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response


@router.get("/tasks/{task_id}/audio-status", response_model=AudioPlayStatusResponse)
def get_audio_status(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return audio_service.get_play_status(db, task_id, current_user)


@router.post("/tasks/{task_id}/audio-play", response_model=AudioPlayStatusResponse)
def register_audio_play(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Called once per actual playback start (not per frontend render) —
    increments the server-side play count and re-validates the limit.
    The frontend disabling its own button is a UX nicety, not the
    security boundary; this endpoint is."""
    return audio_service.register_play(db, task_id, current_user)


# Manual Lesen/Hören question & option authoring (task_question/
# task_option CRUD) was removed from the admin panel — that content is
# now produced externally and inserted directly into the DB. The
# underlying models/attempt-scoring code path is untouched.


# ============================================================
# Writing rubric criteria (SCHREIBEN) — admin builder
# ============================================================

# ============================================================
# Public (published-only — any authenticated user)
# ============================================================

@router.get("/public/assessments/{assessment_id}", response_model=PublicAssessment)
def get_public_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assessment = public_service.get_published_assessment(db, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found or not published.")
    return public_service.to_public_schema(assessment)


@router.get("/public/lessons/{lesson_id}/assessment", response_model=PublicAssessment | None)
def get_public_lesson_assessment(
    lesson_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lesson_access),
    __: User = Depends(require_lesen_unlocked),
):
    """Returns null (not 404) when no PUBLISHED assessment exists for this
    lesson yet — the frontend renders the empty state
    ("Für diese Lektion sind noch keine Aufgaben verfügbar.") rather than
    treating it as an error. require_lesson_access gates Lesen/Hören/
    Schreiben/Sprechen (all bundled into this one assessment) behind the
    free-3-lessons / Premium rule; require_lesen_unlocked is a permanent
    no-op now (sections are no longer sequentially gated) kept only to
    avoid touching this call site."""
    assessment = public_service.get_published_assessment_for_lesson(db, lesson_id)
    if assessment is None:
        return None
    return public_service.to_public_schema(assessment)


@router.get("/public/model-tests/{model_test_id}/assessment", response_model=PublicAssessment | None)
def get_public_model_test_assessment(
    model_test_id: str,
    db: Session = Depends(get_db),
):
    """Vorbereitung's counterpart to get_public_lesson_assessment — no
    login required (matches the Vorbereitung public API's own auth
    posture, mock-exam/public_router.py), returns null rather than 404
    when nothing's published yet for this ModelTest."""
    assessment = public_service.get_published_assessment_for_model_test(db, model_test_id)
    if assessment is None:
        return None
    return public_service.to_public_schema(assessment)


# ============================================================
# Attempts
# ============================================================

@router.post("/attempts", response_model=AssessmentAttemptResponse, status_code=201)
def start_attempt(
    data: AssessmentAttemptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return attempt_service.start_attempt(db, data.assessment_id, current_user)


@router.post("/attempts/{attempt_id}/answers", response_model=AnswerResponse)
def submit_answer(
    attempt_id: str,
    data: AnswerSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return attempt_service.submit_answer(db, attempt_id, current_user, data)


@router.post("/attempts/{attempt_id}/submit", response_model=AssessmentAttemptResponse)
def submit_attempt(
    attempt_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return attempt_service.submit_attempt(db, attempt_id, current_user)


@router.get("/attempts/{attempt_id}/result", response_model=AssessmentResultResponse)
def get_attempt_result(
    attempt_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return attempt_service.get_result(db, attempt_id, current_user)


# ============================================================
# Writing (SCHREIBEN) submissions — Speichern / Abgeben / results
# ============================================================

@router.get("/attempts/{attempt_id}/writing/{task_id}", response_model=WritingSubmissionResponse | None)
def get_writing_submission(
    attempt_id: str,
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return writing_service.get_submission(db, attempt_id, task_id, current_user)


@router.put("/attempts/{attempt_id}/writing/{task_id}", response_model=WritingSubmissionResponse)
def save_writing_draft(
    attempt_id: str,
    task_id: str,
    data: WritingSubmissionSave,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Speichern — creates or updates the DRAFT in place."""
    return writing_service.save_draft(db, attempt_id, task_id, current_user, data.content)


@router.post("/attempts/{attempt_id}/writing/{task_id}/submit", response_model=WritingSubmissionResponse)
async def submit_writing(
    attempt_id: str,
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Abgeben — locks in the current draft content, validates
    min/max words, and (per the task's evaluation_mode) synchronously
    triggers AI evaluation before returning."""
    return await writing_service.submit_submission(db, attempt_id, task_id, current_user)


@router.get("/attempts/{attempt_id}/writing/{task_id}/result", response_model=WritingResultResponse)
def get_writing_result(
    attempt_id: str,
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return writing_service.get_writing_result(db, attempt_id, task_id, current_user)


# ============================================================
# Teacher review — AI_AND_TEACHER / TEACHER_ONLY evaluation modes
# ============================================================

@router.get("/writing/pending-review", response_model=list[PendingWritingReviewItem])
def list_pending_writing_reviews(
    assessment_id: str | None = None,
    bucket: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return writing_service.list_pending_reviews(
        db, assessment_id, bucket, course_ids=teacher_course_ids_or_none(db, current_user)
    )


@router.post("/writing/{submission_id}/review", response_model=WritingEvaluationResponse)
def review_writing_submission(
    submission_id: str,
    data: TeacherReviewInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Teacher sees the AI's preliminary score/feedback (via
    pending-review) plus the student's text, and can override the score —
    this is what actually finalizes it. Every criterion score is
    re-validated against its own max_score server-side; the frontend's
    numbers are never trusted as-is."""
    return writing_service.submit_teacher_review(
        db,
        submission_id,
        current_user,
        data.rubric_scores,
        data.feedback,
        course_ids=teacher_course_ids_or_none(db, current_user),
    )


# ============================================================
# Speaking (SPRECHEN) submissions — Aufnahme upload/re-record, results
# ============================================================

@router.get("/attempts/{attempt_id}/speaking/{task_id}", response_model=SpeakingSubmissionResponse | None)
def get_speaking_submission(
    attempt_id: str,
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return speaking_service.get_submission(db, attempt_id, task_id, current_user)


@router.post("/attempts/{attempt_id}/speaking/{task_id}", response_model=SpeakingSubmissionResponse, status_code=201)
async def upload_speaking_submission(
    attempt_id: str,
    task_id: str,
    file: UploadFile = File(...),
    duration_seconds: int | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Abgeben (or a re-record, per assessment policy) — always the
    complete recording in one call, never a partial/draft upload."""
    return await speaking_service.upload_submission(db, attempt_id, task_id, current_user, file, duration_seconds)


@router.get("/speaking-submissions/{submission_id}/audio")
def get_speaking_submission_audio(
    submission_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The only way to fetch a submission's audio bytes — never a public
    URL. Re-checks on every request: the submitting student, or any
    admin-panel/teacher role. See speaking_service.authorize_submission_access."""
    submission = speaking_service.authorize_submission_access(db, submission_id, current_user)
    path = speaking_service.resolve_submission_audio_path(submission)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio file missing on disk.")
    file_response = FileResponse(path=path, media_type=submission.content_type, filename=submission.filename)
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response


@router.get("/attempts/{attempt_id}/speaking/{task_id}/result", response_model=SpeakingResultResponse)
def get_speaking_result(
    attempt_id: str,
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return speaking_service.get_speaking_result(db, attempt_id, task_id, current_user)


# ============================================================
# Teacher review — Sprechen (teacher-only in this phase)
# ============================================================

@router.get("/speaking/pending-review", response_model=list[PendingSpeakingReviewItem])
def list_pending_speaking_reviews(
    assessment_id: str | None = None,
    bucket: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return speaking_service.list_pending_reviews(
        db, assessment_id, bucket, course_ids=teacher_course_ids_or_none(db, current_user)
    )


@router.post("/speaking/{submission_id}/review", response_model=SpeakingEvaluationResponse)
async def review_speaking_submission(
    submission_id: str,
    data: SpeakingReviewInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    return await speaking_service.submit_teacher_review(
        db,
        submission_id,
        current_user,
        data.rubric_scores,
        data.feedback,
        data.finalize,
        course_ids=teacher_course_ids_or_none(db, current_user),
    )


@router.post("/speaking/{submission_id}/review-audio", response_model=SpeakingEvaluationResponse)
async def review_speaking_submission_with_audio(
    submission_id: str,
    rubric_scores: str = Form(...),
    feedback: str | None = Form(None),
    finalize: bool = Form(True),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_panel_access),
):
    """Same as /speaking/{submission_id}/review but for voice feedback —
    a teacher records or uploads a short audio clip instead of (or
    alongside) typed feedback. rubric_scores arrives as a JSON-encoded
    string because this is a multipart request."""
    try:
        scores = json.loads(rubric_scores)
    except ValueError:
        raise HTTPException(status_code=400, detail="rubric_scores must be a JSON object.")

    return await speaking_service.submit_teacher_review(
        db,
        submission_id,
        current_user,
        scores,
        feedback,
        finalize,
        audio_file=file,
        course_ids=teacher_course_ids_or_none(db, current_user),
    )


@router.get("/speaking/evaluations/{evaluation_id}/feedback-audio")
def get_speaking_feedback_audio(
    evaluation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The playable audio URL referenced by grading notifications — same
    protected-storage pattern as student speaking submissions, never a
    public URL."""
    evaluation = speaking_service.authorize_feedback_audio_access(db, evaluation_id, current_user)
    path = speaking_service.resolve_feedback_audio_path(evaluation)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio file missing on disk.")
    file_response = FileResponse(
        path=path, media_type=evaluation.feedback_audio_content_type, filename=evaluation.feedback_audio_filename
    )
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response
