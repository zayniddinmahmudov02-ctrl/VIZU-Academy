"""Ustozga Savol — questions of students to the real teachers. Rules (all server side):

* Limit: 5 NEW questions per student and Asia/Tashkent day. The count and the insert run under a per-student advisory lock, so parallel
  submissions cannot pass the limit. Follow-up messages in an open thread do not count.
* The same title + text from the same student within 24 h is refused (409 DUPLICATE), so a double click never costs a second question.
* A question is stored at once (PENDING) whether or not a teacher is online. Status PENDING -> IN_REVIEW (a teacher took it) -> ANSWERED (a reply);
  a student follow-up reopens it to IN_REVIEW; CLOSED stops the thread.
* Visibility: a student sees only own questions; a TEACHER sees unassigned questions and the ones assigned to them; the SUPER_ADMIN sees all and is the
  only one who assigns questions and reads statistics. Anything outside the scope is a 404, never a 403, so ids are not probeable.
* Attachment (optional): PNG / JPEG / PDF, <= 5 MB, accepted only when extension, declared type and first bytes agree; stored under a random name in the
  private storage and returned only through the access-checked endpoint, never as a path."""

import hashlib
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session, selectinload

from app.models.notification import TYPE_UPDATE, Notification
from app.models.teacher_question import (
    AUTHOR_STUDENT,
    AUTHOR_TEACHER,
    CATEGORIES,
    LEVELS,
    STATUS_ANSWERED,
    STATUS_CLOSED,
    STATUS_IN_REVIEW,
    STATUS_PENDING,
    STATUSES,
    TeacherQuestion,
    TeacherQuestionReply,
)
from app.models.user import User
from app.services.lesson_skills.admin import listening_storage
from app.services.study_groups.access import display_name

DAILY_LIMIT = 5
TITLE_MIN, TITLE_MAX = 3, 160
BODY_MIN, BODY_MAX = 10, 4000
REPLY_MAX = 4000
THREAD_MAX = 100  # messages per question: a student cannot grow one thread (and notify the teacher) without end
ATTACHMENT_MAX = 5 * 1024 * 1024
STORAGE_PREFIX = "teacher-questions"
TZ = ZoneInfo("Asia/Tashkent")
DUPLICATE_WINDOW = timedelta(hours=24)
PAGE_SIZE = 20
ATTACHMENTS = {  # extension -> (content type, accepted declared types)
    "png": ("image/png", {"image/png"}),
    "jpg": ("image/jpeg", {"image/jpeg", "image/jpg"}),
    "jpeg": ("image/jpeg", {"image/jpeg", "image/jpg"}),
    "pdf": ("application/pdf", {"application/pdf"}),
}


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=TZ)
    return start.astimezone(timezone.utc), (start + timedelta(days=1)).astimezone(timezone.utc)


def _used_today(db: Session, student_id) -> int:
    start, end = _day_bounds(datetime.now(TZ).date())
    return db.scalar(select(func.count()).select_from(TeacherQuestion).where(
        TeacherQuestion.student_id == student_id, TeacherQuestion.created_at >= start, TeacherQuestion.created_at < end)) or 0


def usage(db: Session, user: User) -> dict:
    used = _used_today(db, user.id)
    return {"limit": DAILY_LIMIT, "used": used, "remaining": max(DAILY_LIMIT - used, 0),
            "day": datetime.now(TZ).date().isoformat(), "timezone": "Asia/Tashkent"}


# ---------------------------------------------------------------- attachment
def _detect(head: bytes) -> str | None:
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpg"
    if head[:5] == b"%PDF-":
        return "pdf"
    return None


def _store_attachment(upload: UploadFile) -> tuple[str, str, str]:
    """(storage name, original name, content type) after checking extension, declared type and content."""
    original = Path(upload.filename or "").name
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in ATTACHMENTS:
        raise _err(422, "ATTACHMENT_TYPE: only PNG, JPEG or PDF")
    data = upload.file.read(ATTACHMENT_MAX + 1)
    if not data:
        raise _err(422, "ATTACHMENT_EMPTY")
    if len(data) > ATTACHMENT_MAX:
        raise _err(413, "ATTACHMENT_TOO_LARGE: max 5 MB")
    kind = _detect(data[:16])
    content_type, declared = ATTACHMENTS[ext]
    norm = {"jpeg": "jpg"}.get(ext, ext)
    if kind != norm or (upload.content_type or "").lower() not in declared:
        raise _err(422, "ATTACHMENT_CONTENT: file type does not match its content")
    name = f"{STORAGE_PREFIX}/{uuid4().hex}.{norm}"
    target = listening_storage.ROOT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    safe = re.sub(r"[^A-Za-z0-9._ -]", "_", original)[:100] or f"attachment.{norm}"
    return name, safe, content_type


def attachment_file(question: TeacherQuestion) -> tuple[Path, str, str]:
    if not question.attachment_path:
        raise _err(404, "NOT_FOUND")
    root = listening_storage.ROOT.resolve()
    path = (listening_storage.ROOT / question.attachment_path).resolve()
    if root not in path.parents or not path.is_file():
        raise _err(404, "NOT_FOUND")
    return path, question.attachment_name or path.name, question.attachment_mime or "application/octet-stream"


# ---------------------------------------------------------------- serialising
def _reply_view(r: TeacherQuestionReply) -> dict:
    return {"id": str(r.id), "author_role": r.author_role, "author_name": display_name(r.author), "body": r.body, "created_at": r.created_at.isoformat()}


def _view(q: TeacherQuestion, detail: bool = False, staff: bool = False) -> dict:
    out = {
        "id": str(q.id), "title": q.title, "level": q.level, "category": q.category, "status": q.status,
        "created_at": q.created_at.isoformat(), "updated_at": q.updated_at.isoformat(), "reply_count": q.reply_count,
        "first_answered_at": q.first_answered_at.isoformat() if q.first_answered_at else None,
        "has_attachment": bool(q.attachment_path), "attachment_name": q.attachment_name,
        "teacher_name": display_name(q.assigned_teacher) if q.assigned_teacher_id else None,
    }
    if staff:
        out.update({"student_id": str(q.student_id), "student_name": display_name(q.student), "assigned_teacher_id": str(q.assigned_teacher_id) if q.assigned_teacher_id else None})
    if detail:
        out["body"] = q.body
        out["replies"] = [_reply_view(r) for r in q.replies]
    return out


def _notify(db: Session, user_id, title: str, message: str, link: str) -> None:
    db.add(Notification(user_id=user_id, type=TYPE_UPDATE, title=title, message=message, link_path=link))


# ---------------------------------------------------------------- student
def _clean(value: str | None, lo: int, hi: int, code: str) -> str:
    text_value = re.sub(r"[ \t]+", " ", (value or "").replace("\r", "")).strip()
    if not (lo <= len(text_value) <= hi):
        raise _err(422, f"{code}: {lo}-{hi} characters")
    return text_value


def create(db: Session, student: User, title: str, body: str, level: str, category: str, upload: UploadFile | None = None) -> dict:
    title = _clean(title, TITLE_MIN, TITLE_MAX, "TITLE")
    body = _clean(body, BODY_MIN, BODY_MAX, "BODY")
    if level not in LEVELS:
        raise _err(422, "LEVEL")
    if category not in CATEGORIES:
        raise _err(422, "CATEGORY")
    digest = hashlib.sha256(f"{title.lower()}\n{body.lower()}".encode("utf-8")).hexdigest()
    stored = _store_attachment(upload) if upload is not None and upload.filename else None  # validated before anything is written to the database
    try:
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"teacher-question:{student.id}"})
        if _used_today(db, student.id) >= DAILY_LIMIT:
            raise _err(429, "TEACHER_QUESTION_LIMIT: Du hast heute bereits 5 Fragen gestellt. Morgen kannst du wieder fragen.")
        duplicate = db.scalar(select(TeacherQuestion.id).where(
            TeacherQuestion.student_id == student.id, TeacherQuestion.content_hash == digest, TeacherQuestion.created_at >= _now() - DUPLICATE_WINDOW).limit(1))
        if duplicate:
            raise _err(409, "DUPLICATE: Diese Frage hast du bereits gestellt.")
        q = TeacherQuestion(student_id=student.id, title=title, body=body, level=level, category=category, content_hash=digest)
        if stored:
            q.attachment_path, q.attachment_name, q.attachment_mime = stored
        db.add(q)
        db.commit()
    except Exception:
        db.rollback()
        if stored:
            (listening_storage.ROOT / stored[0]).unlink(missing_ok=True)
        raise
    db.refresh(q)
    return {**_view(q, detail=True), "usage": usage(db, student)}


def list_mine(db: Session, student: User, status: str | None = None, page: int = 1) -> dict:
    stmt = select(TeacherQuestion).where(TeacherQuestion.student_id == student.id)
    if status:
        if status not in STATUSES:
            raise _err(422, "STATUS")
        stmt = stmt.where(TeacherQuestion.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.options(selectinload(TeacherQuestion.assigned_teacher)).order_by(TeacherQuestion.created_at.desc())
                      .offset((max(page, 1) - 1) * PAGE_SIZE).limit(PAGE_SIZE)).all()
    return {"items": [_view(q) for q in rows], "total": total, "page": max(page, 1), "page_size": PAGE_SIZE}


def _own(db: Session, student: User, question_id: UUID) -> TeacherQuestion:
    q = db.scalar(select(TeacherQuestion).where(TeacherQuestion.id == question_id, TeacherQuestion.student_id == student.id)
                  .options(selectinload(TeacherQuestion.replies).selectinload(TeacherQuestionReply.author), selectinload(TeacherQuestion.assigned_teacher))
                  .execution_options(populate_existing=True))
    if q is None:
        raise _err(404, "NOT_FOUND")
    return q


def get_mine(db: Session, student: User, question_id: UUID) -> dict:
    return _view(_own(db, student, question_id), detail=True)


def my_attachment(db: Session, student: User, question_id: UUID):
    return attachment_file(_own(db, student, question_id))


def follow_up(db: Session, student: User, question_id: UUID, body: str) -> dict:
    body = _clean(body, 1, REPLY_MAX, "BODY")
    q = _own(db, student, question_id)
    if q.status == STATUS_CLOSED:
        raise _err(409, "CLOSED: Diese Frage ist abgeschlossen.")
    if q.reply_count >= THREAD_MAX:
        raise _err(409, "THREAD_FULL: Diese Unterhaltung ist voll. Bitte stelle eine neue Frage.")
    db.add(TeacherQuestionReply(question_id=q.id, author_id=student.id, author_role=AUTHOR_STUDENT, body=body))
    q.reply_count += 1
    if q.status == STATUS_ANSWERED:
        q.status = STATUS_IN_REVIEW
    if q.assigned_teacher_id:
        _notify(db, q.assigned_teacher_id, "Ustozga Savol: yangi xabar / Neue Nachricht", f"«{q.title}»", f"/teacher/fragen/{q.id}")
    db.commit()
    return get_mine(db, student, question_id)


# ---------------------------------------------------------------- staff
def _is_super(staff: User) -> bool:
    return staff.role == "SUPER_ADMIN"


def _visible(staff: User):
    if _is_super(staff):
        return None
    return or_(TeacherQuestion.assigned_teacher_id.is_(None), TeacherQuestion.assigned_teacher_id == staff.id)


def list_for_staff(db: Session, staff: User, status: str | None = None, level: str | None = None, student: str | None = None,
                   unassigned: bool = False, page: int = 1) -> dict:
    stmt = select(TeacherQuestion).join(User, User.id == TeacherQuestion.student_id)
    cond = _visible(staff)
    if cond is not None:
        stmt = stmt.where(cond)
    if status:
        if status not in STATUSES:
            raise _err(422, "STATUS")
        stmt = stmt.where(TeacherQuestion.status == status)
    if level:
        if level not in LEVELS:
            raise _err(422, "LEVEL")
        stmt = stmt.where(TeacherQuestion.level == level)
    if student:
        like = f"%{student.strip()[:60]}%"
        stmt = stmt.where(or_(User.username.ilike(like), User.first_name.ilike(like), User.last_name.ilike(like)))
    if unassigned:
        stmt = stmt.where(TeacherQuestion.assigned_teacher_id.is_(None))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.options(selectinload(TeacherQuestion.student), selectinload(TeacherQuestion.assigned_teacher))
                      .order_by(TeacherQuestion.created_at.desc()).offset((max(page, 1) - 1) * PAGE_SIZE).limit(PAGE_SIZE)).all()
    return {"items": [_view(q, staff=True) for q in rows], "total": total, "page": max(page, 1), "page_size": PAGE_SIZE}


def _for_staff(db: Session, staff: User, question_id: UUID, lock: bool = False) -> TeacherQuestion:
    stmt = select(TeacherQuestion).where(TeacherQuestion.id == question_id).options(
        selectinload(TeacherQuestion.replies).selectinload(TeacherQuestionReply.author), selectinload(TeacherQuestion.student), selectinload(TeacherQuestion.assigned_teacher))
    cond = _visible(staff)
    if cond is not None:
        stmt = stmt.where(cond)
    if lock:
        stmt = stmt.with_for_update(of=TeacherQuestion)
    q = db.scalar(stmt.execution_options(populate_existing=True))  # the reply / status calls re-read after their commit: never serve the loaded, stale replies
    if q is None:
        raise _err(404, "NOT_FOUND")
    return q


def get_for_staff(db: Session, staff: User, question_id: UUID) -> dict:
    return _view(_for_staff(db, staff, question_id), detail=True, staff=True)


def staff_attachment(db: Session, staff: User, question_id: UUID):
    return attachment_file(_for_staff(db, staff, question_id))


def reply(db: Session, staff: User, question_id: UUID, body: str, status: str | None = None) -> dict:
    body = _clean(body, 1, REPLY_MAX, "BODY")
    if status is not None and status not in (STATUS_ANSWERED, STATUS_CLOSED, STATUS_IN_REVIEW):
        raise _err(422, "STATUS")
    q = _for_staff(db, staff, question_id, lock=True)
    if q.status == STATUS_CLOSED:
        raise _err(409, "CLOSED")
    now = _now()
    db.add(TeacherQuestionReply(question_id=q.id, author_id=staff.id, author_role=AUTHOR_TEACHER, body=body))
    q.reply_count += 1
    if q.assigned_teacher_id is None and staff.role == "TEACHER":
        q.assigned_teacher_id = staff.id
    if q.first_answered_at is None:
        q.first_answered_at = now
    q.status = status or STATUS_ANSWERED
    if q.status == STATUS_CLOSED:
        q.closed_at = now
    _notify(db, q.student_id, "Ustozingiz javob berdi / Dein Lehrer hat geantwortet", f"«{q.title}»", f"/ustozga-savol/{q.id}")
    db.commit()
    return get_for_staff(db, staff, question_id)


def set_status(db: Session, staff: User, question_id: UUID, status: str) -> dict:
    if status not in STATUSES or status == STATUS_PENDING:
        raise _err(422, "STATUS")
    q = _for_staff(db, staff, question_id, lock=True)
    if q.status == status:
        return get_for_staff(db, staff, question_id)
    if status == STATUS_CLOSED:
        q.closed_at = _now()
    elif q.status == STATUS_CLOSED:
        q.closed_at = None
    if status == STATUS_IN_REVIEW and q.assigned_teacher_id is None and staff.role == "TEACHER":
        q.assigned_teacher_id = staff.id
    q.status = status
    db.commit()
    return get_for_staff(db, staff, question_id)


def assign(db: Session, admin: User, question_id: UUID, teacher_id: UUID | None) -> dict:
    if not _is_super(admin):
        raise _err(403, "Super admin access required")
    q = _for_staff(db, admin, question_id, lock=True)
    if teacher_id is not None:
        teacher = db.get(User, teacher_id)
        if teacher is None or teacher.role != "TEACHER" or not teacher.is_active:
            raise _err(422, "TEACHER")
        _notify(db, teacher.id, "Ustozga Savol: yangi savol / Neue Frage", f"«{q.title}»", f"/teacher/fragen/{q.id}")
    q.assigned_teacher_id = teacher_id
    if teacher_id is not None and q.status == STATUS_PENDING:
        q.status = STATUS_IN_REVIEW
    db.commit()
    return get_for_staff(db, admin, question_id)


def teachers(db: Session) -> list[dict]:
    rows = db.scalars(select(User).where(User.role == "TEACHER", User.is_active.is_(True)).order_by(User.first_name, User.username)).all()
    return [{"id": str(u.id), "name": display_name(u)} for u in rows]


def statistics(db: Session, admin: User) -> dict:
    if not _is_super(admin):
        raise _err(403, "Super admin access required")
    by_status = dict(db.execute(select(TeacherQuestion.status, func.count()).group_by(TeacherQuestion.status)).all())
    avg_seconds = db.scalar(select(func.avg(func.extract("epoch", TeacherQuestion.first_answered_at - TeacherQuestion.created_at)))
                            .where(TeacherQuestion.first_answered_at.is_not(None)))
    oldest = db.scalar(select(func.min(TeacherQuestion.created_at)).where(TeacherQuestion.status == STATUS_PENDING))
    per_teacher = db.execute(
        select(TeacherQuestionReply.author_id, func.count(func.distinct(TeacherQuestionReply.question_id)))
        .where(TeacherQuestionReply.author_role == AUTHOR_TEACHER).group_by(TeacherQuestionReply.author_id)).all()
    names = {u.id: display_name(u) for u in db.scalars(select(User).where(User.id.in_([a for a, _ in per_teacher]))).all()} if per_teacher else {}
    since = datetime.now(TZ) - timedelta(days=6)
    start, _ = _day_bounds(since.date())
    day_expr = func.date(func.timezone("Asia/Tashkent", TeacherQuestion.created_at))
    per_day = db.execute(select(day_expr, func.count()).where(TeacherQuestion.created_at >= start).group_by(day_expr).order_by(day_expr)).all()
    active_students = db.scalar(select(func.count(func.distinct(TeacherQuestion.student_id))).where(TeacherQuestion.created_at >= start)) or 0
    return {
        "by_status": {s: int(by_status.get(s, 0)) for s in STATUSES},
        "unanswered": int(by_status.get(STATUS_PENDING, 0)),
        "oldest_unanswered_at": oldest.isoformat() if oldest else None,
        "avg_first_response_hours": round(float(avg_seconds) / 3600, 1) if avg_seconds is not None else None,
        "answered_by_teacher": [{"teacher_id": str(a), "name": names.get(a, "—"), "questions": int(n)} for a, n in per_teacher],
        "per_day": [{"day": d.isoformat(), "count": int(n)} for d, n in per_day],
        "active_students_7d": int(active_students),
    }
