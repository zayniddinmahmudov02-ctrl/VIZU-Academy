"""Course materials of a teacher / online course: files, links and texts.

* Writing: the course teacher (own course only — others 404; `teacher_materials_allowed` on and the profile not disabled) or a
  SUPER_ADMIN.
* Reading: students with an ACTIVE / COMPLETED enrollment (published items only), the course teacher and a SUPER_ADMIN.
  Everyone else gets 404 for the file.
* Files: PDF (≤ 20 MB, must start with %PDF-), JPEG / PNG / WebP (≤ 8 MB, re-encoded to WebP) or MP3 / M4A audio (≤ 50 MB,
  checked by content). Stored under a random name in protected storage and served only through
  GET /online-courses/materials/{id}/file (private, no-store); storage names never reach a client.
* Links: absolute http(s) addresses only."""

import re
import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.storage.local import LocalStorage
from app.models.teacher_market import (
    EN_ACCESS,
    MATERIAL_FILE,
    MATERIAL_KINDS,
    MATERIAL_LINK,
    MATERIAL_TEXT,
    TeacherCourse,
    TeacherCourseEnrollment,
    TeacherCourseMaterial,
)
from app.models.user import User
from app.services.a2_audio.assets import detect_format
from app.services.advertisement_validation import validate_target_url
from app.services.teacher_market import common as c
from app.services.teacher_market import media

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_AUDIO_BYTES = 50 * 1024 * 1024
MAX_MATERIALS_PER_COURSE = 200
MAX_BODY = 10_000
MEDIA_TYPES = {".pdf": "application/pdf", ".webp": "image/webp", ".mp3": "audio/mpeg", ".m4a": "audio/mp4"}
AUDIO_EXT = (".mp3", ".m4a")


class _Materials(LocalStorage):
    ROOT = Path("app/protected_storage/course-materials")


store = _Materials()


# ---------- access ----------

def teacher_course(db: Session, teacher: User, course_id, write: bool = False) -> TeacherCourse:
    """The teacher's own course; writing needs the SUPER_ADMIN's permission and an enabled profile."""
    from app.services.teacher_market.courses import _own

    course = _own(db, teacher, course_id)
    if write:
        if not course.teacher_materials_allowed:
            raise c.err(403, "MATERIALS_NOT_ALLOWED")
        if not c.bookable(teacher, c.profile_of(db, teacher.id)):
            raise c.err(403, "PROFILE_DISABLED")
    return course


def any_course(db: Session, course_id) -> TeacherCourse:
    course = db.get(TeacherCourse, c.parse_uuid(course_id))
    if course is None:
        raise c.err(404, "COURSE_NOT_FOUND")
    return course


def is_staff(viewer: User, course: TeacherCourse) -> bool:
    return c.is_super_admin(viewer) or viewer.id == course.teacher_id


def has_access(db: Session, viewer: User, course: TeacherCourse) -> bool:
    if is_staff(viewer, course):
        return True
    return db.scalar(select(TeacherCourseEnrollment.id).where(
        TeacherCourseEnrollment.course_id == course.id, TeacherCourseEnrollment.student_id == viewer.id,
        TeacherCourseEnrollment.status.in_(EN_ACCESS)).limit(1)) is not None


# ---------- read ----------

def _out(m: TeacherCourseMaterial) -> dict:
    return {"id": m.id, "kind": m.kind, "title": m.title, "url": m.url, "body": m.body, "file_type": m.file_type, "file_size": m.file_size,
            "file_url": f"/api/v1/online-courses/materials/{m.id}/file" if m.kind == MATERIAL_FILE else None,
            "position": m.position, "is_published": m.is_published, "created_at": m.created_at}


def items(db: Session, course: TeacherCourse, published_only: bool = False) -> list[dict]:
    q = select(TeacherCourseMaterial).where(TeacherCourseMaterial.course_id == course.id)
    if published_only:
        q = q.where(TeacherCourseMaterial.is_published.is_(True))
    return [_out(m) for m in db.scalars(q.order_by(TeacherCourseMaterial.position, TeacherCourseMaterial.created_at))]


def published_count(db: Session, course_id) -> int:
    return int(db.scalar(select(func.count()).select_from(TeacherCourseMaterial).where(
        TeacherCourseMaterial.course_id == course_id, TeacherCourseMaterial.is_published.is_(True))) or 0)


def file_for(db: Session, viewer: User, material_id) -> tuple[Path, str, str]:
    m = db.get(TeacherCourseMaterial, c.parse_uuid(material_id))
    course = db.get(TeacherCourse, m.course_id) if m is not None else None
    if m is None or course is None or m.kind != MATERIAL_FILE or not has_access(db, viewer, course) \
            or not (m.is_published or is_staff(viewer, course)):
        raise c.err(404, "MATERIAL_NOT_FOUND")
    path = store._inside_root(m.file_name)
    if not path.is_file():
        raise c.err(404, "FILE_NOT_FOUND")
    safe = re.sub(r"[^\w \-]+", "", m.title).strip()[:80] or "material"
    return path, MEDIA_TYPES.get(path.suffix, "application/octet-stream"), safe + path.suffix


# ---------- write ----------

def _url(value: str | None) -> str:
    try:
        return validate_target_url(value or "")
    except ValueError:
        raise c.err(422, "URL_INVALID") from None


def _prepare_file(data: bytes, filename: str | None, declared: str | None) -> tuple[str, str, bytes]:
    """(extension, file type, bytes to store) — decided by the content, the name and the declared type must agree."""
    if not data:
        raise c.err(400, "FILE_EMPTY")
    lower = (filename or "").lower()
    declared = (declared or "").lower()
    if lower.endswith(".pdf"):
        if len(data) > MAX_PDF_BYTES:
            raise c.err(413, "FILE_TOO_LARGE")
        if not data.startswith(b"%PDF-") or declared not in ("", "application/pdf"):
            raise c.err(400, "PDF_INVALID")
        return ".pdf", "pdf", data
    if lower.endswith(media.IMAGE_EXT):
        img = media._open_image(data, filename, declared or None, media.MAX_IMAGE_BYTES)
        return ".webp", "image", media._webp(img, max_side=media.CERT_MAX_SIDE)
    if lower.endswith(AUDIO_EXT):
        if len(data) > MAX_AUDIO_BYTES:
            raise c.err(413, "FILE_TOO_LARGE")
        kind = detect_format(data[:16])
        if kind is None or not lower.endswith(f".{kind}") or (declared and not declared.startswith(("audio/", "video/mp4"))):
            raise c.err(400, "AUDIO_INVALID")
        return f".{kind}", "audio", data
    raise c.err(400, "FILE_TYPE_NOT_ALLOWED")


async def create(db: Session, course: TeacherCourse, actor: User, *, kind: str, title: str, url: str | None, body: str | None,
                 file) -> dict:
    if kind not in MATERIAL_KINDS:
        raise c.err(422, "KIND_INVALID")
    count = db.scalar(select(func.count()).select_from(TeacherCourseMaterial).where(TeacherCourseMaterial.course_id == course.id)) or 0
    if count >= MAX_MATERIALS_PER_COURSE:
        raise c.err(409, "TOO_MANY_MATERIALS")
    last = db.scalar(select(func.max(TeacherCourseMaterial.position)).where(TeacherCourseMaterial.course_id == course.id))
    m = TeacherCourseMaterial(course_id=course.id, kind=kind, title=c.one_line(title, "title", 200, min_len=2, required=True),
                              body=c.block(body, MAX_BODY), position=0 if last is None else last + 1, is_published=True,
                              created_by=actor.id)
    has_file = file is not None and bool(file.filename)
    if kind == MATERIAL_FILE:
        if not has_file:
            raise c.err(422, "FILE_REQUIRED")
        data = await file.read(MAX_AUDIO_BYTES + 1)
        ext, file_type, payload = _prepare_file(data, file.filename, file.content_type)
        name = f"{uuid.uuid4().hex}{ext}"
        target = store._inside_root(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        m.file_name, m.file_type, m.file_size = name, file_type, len(payload)
    elif has_file:
        raise c.err(422, "FILE_NOT_EXPECTED")
    elif kind == MATERIAL_LINK:
        m.url = _url(url)
    elif kind == MATERIAL_TEXT and not m.body:
        raise c.err(422, "BODY_REQUIRED")
    db.add(m)
    try:
        db.commit()
    except Exception:
        db.rollback()
        remove_file(m.file_name)
        raise
    db.refresh(m)
    return _out(m)


def _material(db: Session, course: TeacherCourse, material_id) -> TeacherCourseMaterial:
    m = db.get(TeacherCourseMaterial, c.parse_uuid(material_id))
    if m is None or m.course_id != course.id:
        raise c.err(404, "MATERIAL_NOT_FOUND")
    return m


def update(db: Session, course: TeacherCourse, material_id, data: dict) -> dict:
    m = _material(db, course, material_id)
    if "title" in data:
        m.title = c.one_line(data["title"], "title", 200, min_len=2, required=True)
    if "body" in data:
        m.body = c.block(data["body"], MAX_BODY)
        if m.kind == MATERIAL_TEXT and not m.body:
            raise c.err(422, "BODY_REQUIRED")
    if "url" in data and m.kind == MATERIAL_LINK:
        m.url = _url(data["url"])
    if data.get("position") is not None:
        m.position = max(0, min(10_000, data["position"]))
    if data.get("is_published") is not None:
        m.is_published = data["is_published"]
    db.commit()
    db.refresh(m)
    return _out(m)


def remove_file(name: str | None) -> None:
    if not name:
        return
    try:
        store._inside_root(name).unlink(missing_ok=True)
    except (OSError, ValueError):
        pass


def delete(db: Session, course: TeacherCourse, material_id) -> dict:
    m = _material(db, course, material_id)
    name = m.file_name
    db.delete(m)
    db.commit()
    remove_file(name)
    return {"deleted": True}
