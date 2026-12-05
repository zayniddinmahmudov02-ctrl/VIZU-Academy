"""Online Kurslar API. Thin: validation here, rules in app.services.teacher_market.{online,materials}.

Auth per router:
* `/online-courses/*`: `get_current_user`. The catalog shows courses on sale (plus the caller's own); materials and files need an
  ACTIVE / COMPLETED enrollment, being the course teacher or a SUPER_ADMIN (otherwise 404). Enrolling and paying are the
  existing My Teacher endpoints (`/my-teacher/courses/{id}/enroll|checkout|order`), reviewed in Admin → Payments.
* `/admin/online-courses/*`: `require_super_admin` for reads too (student payments; TEACHER is an admin-panel role). Every change
  is audited.
Bodies never carry the caller's id, a payment status or a paid amount."""

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_super_admin
from app.api.teacher_market.router import _crop
from app.core.client_ip import client_ip
from app.db.session import get_db, release_db
from app.models.user import User
from app.services.teacher_market import materials, online

router = APIRouter(prefix="/online-courses", tags=["Online courses"])
admin_router = APIRouter(prefix="/admin/online-courses", tags=["Admin online courses"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AdminCourseIn(_In):
    teacher_id: UUID | None = None
    title: str | None = Field(None, max_length=250)
    description: str | None = Field(None, max_length=7000)
    language: str | None = None
    level: str | None = None
    price: int | None = None  # 0 = free
    start_date: date | None = None
    end_date: date | None = None
    enrollment_deadline: date | None = None
    duration_weeks: int | None = None
    lesson_count: int | None = None
    lessons_per_week: int | None = None
    weekdays: list[str] | None = None
    lesson_time: str | None = Field(None, max_length=5)
    lesson_minutes: int | None = None
    max_students: int | None = None
    teacher_materials_allowed: bool | None = None


class AdminCourseCreate(AdminCourseIn):
    advertisement_id: UUID | None = None  # create the course from an existing announcement


class AssignIn(_In):
    login: str = Field(..., max_length=255)
    reason: str = Field(..., max_length=600)


class CancelIn(_In):
    reason: str = Field(..., max_length=600)
    confirm_paid: bool = False


class MaterialUpdate(_In):
    title: str | None = Field(None, max_length=250)
    body: str | None = Field(None, max_length=12000)
    url: str | None = Field(None, max_length=1000)
    position: int | None = None
    is_published: bool | None = None


# ================= students / everyone =================

@router.get("")
def catalog(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return online.catalog(db, user)


@router.get("/materials/{material_id}/file")
def material_file(material_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    path, media_type, name = materials.file_for(db, user, material_id)
    file_response = FileResponse(path, media_type=media_type, filename=name, content_disposition_type="inline",
                        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
    release_db(db)  # the pooled DB connection goes back now; get_db would hold it until the whole download has finished
    return file_response


@router.get("/{course_id}")
def course_detail(course_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return online.detail(db, user, course_id)


# ================= admin =================

@admin_router.get("")
def admin_list(status: Literal["DRAFT", "PUBLISHED", "CLOSED", "ARCHIVED"] | None = None, q: str | None = Query(None, max_length=100),
               db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return online.admin_list(db, status, q)


@admin_router.post("", status_code=201)
def admin_create(data: AdminCourseCreate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return online.admin_create(db, admin, data.model_dump(exclude_unset=True), client_ip(request))


@admin_router.get("/teachers")
def admin_teachers(db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return online.teacher_options(db)


@admin_router.get("/announcements")
def admin_announcements(db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return online.admin_announcements(db)


@admin_router.post("/enrollments/{enrollment_id}/cancel")
def admin_cancel(enrollment_id: UUID, data: CancelIn, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(require_super_admin)):
    return online.admin_cancel(db, admin, enrollment_id, data.reason, data.confirm_paid, client_ip(request))


@admin_router.get("/{course_id}")
def admin_get(course_id: UUID, db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return online.admin_get(db, course_id)


@admin_router.patch("/{course_id}")
def admin_update(course_id: UUID, data: AdminCourseIn, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(require_super_admin)):
    return online.admin_update(db, admin, course_id, data.model_dump(exclude_unset=True), client_ip(request))


@admin_router.post("/{course_id}/image")
async def admin_image(course_id: UUID, file: UploadFile = File(...), x: float | None = Form(None), y: float | None = Form(None),
                      w: float | None = Form(None), db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return await online.admin_image(db, course_id, file, *_crop(x, y, w))


@admin_router.post("/{course_id}/publish")
def admin_publish(course_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return online.admin_publish(db, admin, course_id, client_ip(request))


@admin_router.post("/{course_id}/close")
def admin_close(course_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return online.admin_close(db, admin, course_id, client_ip(request))


@admin_router.post("/{course_id}/archive")
def admin_archive(course_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return online.admin_archive(db, admin, course_id, client_ip(request))


@admin_router.delete("/{course_id}")
def admin_delete(course_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return online.admin_delete(db, admin, course_id, client_ip(request))


@admin_router.get("/{course_id}/students")
def admin_students(course_id: UUID, db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return online.admin_students(db, course_id)


@admin_router.post("/{course_id}/students", status_code=201)
def admin_assign(course_id: UUID, data: AssignIn, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(require_super_admin)):
    return online.admin_assign(db, admin, course_id, data.login, data.reason, client_ip(request))


@admin_router.put("/{course_id}/announcements/{advertisement_id}")
def admin_link(course_id: UUID, advertisement_id: UUID, request: Request, db: Session = Depends(get_db),
               admin: User = Depends(require_super_admin)):
    return online.admin_link(db, admin, course_id, advertisement_id, client_ip(request))


@admin_router.delete("/{course_id}/announcements/{advertisement_id}")
def admin_unlink(course_id: UUID, advertisement_id: UUID, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(require_super_admin)):
    return online.admin_unlink(db, admin, course_id, advertisement_id, client_ip(request))


@admin_router.get("/{course_id}/materials")
def admin_materials(course_id: UUID, db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return materials.items(db, materials.any_course(db, course_id))


@admin_router.post("/{course_id}/materials", status_code=201)
async def admin_add_material(course_id: UUID, kind: str = Form(..., max_length=10), title: str = Form(..., max_length=250),
                             url: str | None = Form(None, max_length=1000), body: str | None = Form(None, max_length=12000),
                             file: UploadFile | None = File(None), db: Session = Depends(get_db),
                             admin: User = Depends(require_super_admin)):
    return await materials.create(db, materials.any_course(db, course_id), admin, kind=kind, title=title, url=url, body=body, file=file)


@admin_router.patch("/{course_id}/materials/{material_id}")
def admin_update_material(course_id: UUID, material_id: UUID, data: MaterialUpdate, db: Session = Depends(get_db),
                          _admin: User = Depends(require_super_admin)):
    return materials.update(db, materials.any_course(db, course_id), material_id, data.model_dump(exclude_unset=True))


@admin_router.delete("/{course_id}/materials/{material_id}")
def admin_delete_material(course_id: UUID, material_id: UUID, db: Session = Depends(get_db), _admin: User = Depends(require_super_admin)):
    return materials.delete(db, materials.any_course(db, course_id), material_id)
