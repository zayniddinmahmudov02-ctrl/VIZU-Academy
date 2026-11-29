""""Online Kurslar" (2026-11-29): the sale catalog of the online courses and their SUPER_ADMIN management.

One source of truth: an online course IS a `teacher_courses` row. Price, teacher, enrollments, the VIZU Pay payment (manual card
transfer / a verified provider webhook) and the classroom group are the existing My Teacher mechanisms — nothing is duplicated here.

* Students see a course in the catalog only while it is PUBLISHED (courses.sale_status), its teacher is listed and a place is free.
  A student's own live enrollment stays visible whatever the sale state is; it never ends because sales are closed or archived.
* Materials appear only with an ACTIVE / COMPLETED enrollment.
* SUPER_ADMIN: create (draft) → publish → close / archive. Delete only without any enrollment and any order (payment history is
  never removed). Manual enrollment (source "admin", 0 UZS, not a purchase) and cancellation are audited; a PENDING payment is
  decided in Admin → Payments, and cancelling a paid enrollment needs an explicit confirmation (the order stays; refunds are done
  in Payments).
* Course announcements = the existing Werbung-Banner rows: linking sets `advertisements.course_id` only (every other field stays);
  while the course is on sale the banner opens it. A course without a picture shows the announcement's picture."""

from datetime import timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.advertisement import Advertisement
from app.models.study_group import GROUP_ARCHIVED, MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember
from app.models.subscription_order import SubscriptionOrder
from app.models.teacher_market import (
    APPROVAL_APPROVED,
    APPROVAL_DRAFT,
    COURSE_FREE,
    COURSE_PAID,
    COURSE_UPCOMING,
    EN_ACCESS,
    EN_ACTIVE,
    EN_CANCELLED,
    EN_LIVE,
    EN_PENDING_PAYMENT,
    ST_ANMELDUNG,
    ST_VORBEREITUNG,
    TeacherCourse,
    TeacherCourseEnrollment,
    TeacherCourseMaterial,
)
from app.models.teacher_profile import TeacherProfile
from app.models.user import User
from app.services import advertisement_service
from app.services.teacher_market import common as c
from app.services.teacher_market import courses, enrollments, materials, media

DEFAULT_MAX_STUDENTS = 30


# ---------- shared ----------

def listed(db: Session, course: TeacherCourse) -> bool:
    return c.listed(course.teacher, c.profile_of(db, course.teacher_id))


def on_sale(db: Session, course: TeacherCourse) -> bool:
    """Published with a visible teacher (a full course counts: the announcement still leads to it)."""
    return courses.sale_status(course) == courses.SALE_PUBLISHED and listed(db, course)


# ---------- students ----------

def _announcements(db: Session, course_ids: list) -> dict:
    """course id → the current announcement shown for it (highest priority first, one per course)."""
    out: dict = {}
    if not course_ids:
        return out
    rows = db.scalars(select(Advertisement).where(Advertisement.course_id.in_(course_ids), advertisement_service.eligible_filter(c.now()))
                      .order_by(Advertisement.priority.desc(), Advertisement.updated_at.desc()))
    for ad in rows:
        out.setdefault(ad.course_id, {"id": ad.id, "title": ad.title, "description": ad.description})
    return out


def _card(db: Session, course: TeacherCourse, viewer: User, taken: int, announcement: dict | None) -> dict:
    mine = courses._viewer_part(db, course, viewer, taken)
    sale = courses.sale_status(course)
    shown = sale == courses.SALE_PUBLISHED and listed(db, course)
    mine["can_enroll"], mine["enroll_open"] = mine["can_enroll"] and shown, mine["enroll_open"] and shown
    profile = c.profile_of(db, course.teacher_id)
    body = {**courses._base_out(course, taken), **mine}
    body["teacher"]["photo_url"] = profile.photo_path if profile else None
    return {**body, "on_sale": shown, "announcement": announcement, "materials_count": materials.published_count(db, course.id)}


def _live_course_ids(db: Session, student_id) -> set:
    return set(db.scalars(select(TeacherCourseEnrollment.course_id).where(TeacherCourseEnrollment.student_id == student_id,
                                                                          TeacherCourseEnrollment.status.in_(EN_LIVE))))


def catalog(db: Session, viewer: User) -> dict:
    mine = _live_course_ids(db, viewer.id)
    published = (TeacherCourse.approval_status == APPROVAL_APPROVED) & TeacherCourse.archived_at.is_(None) \
        & TeacherCourse.sales_closed_at.is_(None) & (TeacherCourse.status == ST_ANMELDUNG)
    rows = list(db.scalars(select(TeacherCourse).where(or_(published, TeacherCourse.id.in_(mine or {None})))
                           .order_by(TeacherCourse.start_date.asc().nulls_last(), TeacherCourse.created_at.desc()).limit(300)))
    announced = _announcements(db, [r.id for r in rows])
    out = []
    for course in rows:
        taken = courses.seats_taken(db, course.id)
        if course.id not in mine and not (on_sale(db, course) and taken < course.max_students):
            continue
        out.append(_card(db, course, viewer, taken, announced.get(course.id)))
    out.sort(key=lambda x: x["announcement"] is None)  # announced courses first, otherwise the order above
    return {"items": out}


def detail(db: Session, viewer: User, course_id) -> dict:
    course = materials.any_course(db, course_id)
    taken = courses.seats_taken(db, course.id)
    live = course.id in _live_course_ids(db, viewer.id)
    # a full course stays reachable by its link (it shows "no free place"); drafts, closed and archived ones do not
    if not (live or materials.is_staff(viewer, course) or on_sale(db, course)):
        raise c.err(404, "COURSE_NOT_FOUND")
    body = _card(db, course, viewer, taken, _announcements(db, [course.id]).get(course.id))
    access = materials.has_access(db, viewer, course)
    body["access"] = access
    body["materials"] = materials.items(db, course, published_only=not materials.is_staff(viewer, course)) if access else None
    return body


# ---------- admin: courses ----------

def _locked(db: Session, course_id) -> TeacherCourse:
    course = db.scalar(select(TeacherCourse).where(TeacherCourse.id == c.parse_uuid(course_id)).with_for_update(of=TeacherCourse))
    if course is None:
        raise c.err(404, "COURSE_NOT_FOUND")
    return course


def _teacher(db: Session, teacher_id) -> User:
    user = db.get(User, c.parse_uuid(teacher_id)) if teacher_id else None
    if user is None or not c.teacher_account_ok(user, c.profile_of(db, user.id)):
        raise c.err(422, "TEACHER_INVALID")
    return user


def teacher_options(db: Session) -> list[dict]:
    rows = db.execute(select(User, TeacherProfile).outerjoin(TeacherProfile, TeacherProfile.user_id == User.id)
                      .where(c.teaching_clause(), User.is_active.is_(True), User.is_banned.is_not(True))
                      .order_by(func.lower(func.coalesce(User.first_name, User.username))).limit(500)).all()
    return [{"id": u.id, "name": c.display_name(u), "listed": c.listed(u, p)} for u, p in rows]


def _admin_out(db: Session, course: TeacherCourse) -> dict:
    revenue = db.scalar(select(func.coalesce(func.sum(SubscriptionOrder.final_amount), 0)).where(
        SubscriptionOrder.teacher_course_id == course.id, SubscriptionOrder.status == "APPROVED")) or 0
    announcements = db.scalar(select(func.count()).select_from(Advertisement).where(Advertisement.course_id == course.id)) or 0
    return {**courses._teacher_out(db, course), "teacher_listed": listed(db, course), "revenue": int(revenue),
            "announcement_count": int(announcements), "materials_count": materials.published_count(db, course.id)}


def admin_list(db: Session, status: str | None, q: str | None) -> list[dict]:
    stmt = select(TeacherCourse)
    if q and q.strip():
        stmt = stmt.where(TeacherCourse.title.ilike(f"%{q.strip()}%"))
    rows = db.scalars(stmt.order_by(TeacherCourse.created_at.desc()).limit(500))
    return [_admin_out(db, r) for r in rows if status is None or courses.sale_status(r) == status]


def admin_get(db: Session, course_id) -> dict:
    return _admin_out(db, materials.any_course(db, course_id))


def _priced(data: dict) -> dict:
    """The admin enters a price only: 0 = free course, otherwise paid."""
    if data.get("price") is not None:
        data["course_type"] = COURSE_PAID if data["price"] else COURSE_FREE
    else:
        data.pop("price", None)
    return data


def admin_create(db: Session, admin: User, data: dict, ip: str | None) -> dict:
    for key in ("teacher_id", "title", "level"):
        if not data.get(key):
            raise c.err(422, f"{key.upper()}_REQUIRED")
    teacher = _teacher(db, data.pop("teacher_id"))
    ad_id = data.pop("advertisement_id", None)
    allowed = data.pop("teacher_materials_allowed", None)
    data["price"] = data.get("price") or 0
    _priced(data)
    course = TeacherCourse(teacher_id=teacher.id, title="", level=data["level"], course_type=data["course_type"], language="Deutsch",
                           status=ST_VORBEREITUNG, approval_status=APPROVAL_DRAFT, max_students=DEFAULT_MAX_STUDENTS, price=0,
                           teacher_materials_allowed=True if allowed is None else allowed)
    course.teacher = teacher
    courses._apply(course, data)
    db.add(course)
    db.flush()
    if ad_id:
        _link(db, course, ad_id)
    c.notify(db, teacher.id, "Yangi kurs biriktirildi / Neuer Kurs zugewiesen", f"«{course.title}» ({course.level}).", "/teacher/meine-kurse")
    db.commit()
    db.refresh(course)
    write_audit(db, actor_id=admin.id, action="online_course_created", target_user_id=teacher.id,
                details=f"course={course.id} {course.title}, price={course.price}" + (f", announcement={ad_id}" if ad_id else ""),
                ip_address=ip)
    return _admin_out(db, course)


def admin_update(db: Session, admin: User, course_id, data: dict, ip: str | None) -> dict:
    course = _locked(db, course_id)
    taken = courses.seats_taken(db, course.id)
    teacher_id = data.pop("teacher_id", None)
    allowed = data.pop("teacher_materials_allowed", None)
    _priced(data)
    if data.get("max_students") is not None and data["max_students"] < taken:
        raise c.err(409, "MAX_BELOW_ENROLLED")
    if "course_type" in data and data["course_type"] != course.course_type and taken:
        raise c.err(409, "TYPE_LOCKED_WITH_ENROLLMENTS")
    changes = []
    old_price = course.price
    if "course_type" in data and course.course_type == COURSE_UPCOMING:
        course.status = ST_VORBEREITUNG  # an announced course gets a price: it leaves the "coming soon" state (publish opens it)
    changes.extend(courses._apply(course, data))
    if allowed is not None and allowed != course.teacher_materials_allowed:
        course.teacher_materials_allowed = allowed
        changes.append("teacher_materials_allowed")
    old_teacher = course.teacher_id
    if teacher_id and c.parse_uuid(teacher_id) != course.teacher_id:
        teacher = _teacher(db, teacher_id)
        course.teacher_id, course.teacher = teacher.id, teacher
        changes.append("teacher")
        _move_group(db, course)
        c.notify(db, teacher.id, "Kurs sizga biriktirildi / Kurs zugewiesen", f"«{course.title}» ({course.level}).", "/teacher/meine-kurse")
        c.notify(db, old_teacher, "Kurs boshqa o‘qituvchiga o‘tdi / Kurs neu zugewiesen", f"«{course.title}».", "/teacher/meine-kurse")
    db.commit()
    db.refresh(course)
    if changes:
        detail_text = f"course={course.id}, changed={','.join(changes)}"
        if "price" in changes:
            detail_text += f", price {old_price} -> {course.price}"
        if "teacher" in changes:
            detail_text += f", teacher {old_teacher} -> {course.teacher_id}"
        write_audit(db, actor_id=admin.id, action="online_course_updated", target_user_id=course.teacher_id, details=detail_text, ip_address=ip)
    return _admin_out(db, course)


def _move_group(db: Session, course: TeacherCourse) -> None:
    from app.services.study_groups.access import audit
    from app.services.study_groups.groups import _set_teacher_member

    group = db.get(StudyGroup, course.group_id) if course.group_id else None
    if group is None:
        return
    group.teacher_id = course.teacher_id
    group.teacher = course.teacher
    _set_teacher_member(db, group)
    audit(db, group.id, None, "group.teacher", "group", group.id, {"teacher_course_id": str(course.id), "teacher_id": str(course.teacher_id)})


async def admin_image(db: Session, course_id, file, x, y, w) -> dict:
    course = materials.any_course(db, course_id)
    data = await file.read(media.MAX_IMAGE_BYTES + 1)
    url = media.save_course_image(data, file.filename, file.content_type, x, y, w)
    old, course.image_path = course.image_path, url
    db.commit()
    media.remove_public(old)
    return {"image_url": url}


def admin_publish(db: Session, admin: User, course_id, ip: str | None) -> dict:
    course = _locked(db, course_id)
    if course.course_type == COURSE_UPCOMING:
        raise c.err(409, "UPCOMING_NEEDS_PRICE")
    if not listed(db, course):
        raise c.err(409, "TEACHER_NOT_VISIBLE")
    if course.enrollment_deadline and course.enrollment_deadline < c.now().astimezone(c.TASHKENT).date():
        raise c.err(409, "DEADLINE_PASSED")
    if courses.sale_status(course) == courses.SALE_PUBLISHED:
        return _admin_out(db, course)
    course.sales_closed_at = course.archived_at = None
    course.status = ST_ANMELDUNG
    if course.approval_status != APPROVAL_APPROVED:
        courses._approve(db, course, admin)  # study group (classroom), teacher + interested students notified
    else:
        courses.ensure_group(db, course, admin.id)
        courses._announce_open(db, course)
    db.commit()
    db.refresh(course)
    write_audit(db, actor_id=admin.id, action="online_course_published", target_user_id=course.teacher_id,
                details=f"course={course.id} {course.title}, price={course.price}", ip_address=ip)
    return _admin_out(db, course)


def admin_close(db: Session, admin: User, course_id, ip: str | None) -> dict:
    course = _locked(db, course_id)
    if course.archived_at or course.approval_status != APPROVAL_APPROVED:
        raise c.err(409, "COURSE_NOT_PUBLISHED")
    if course.sales_closed_at is None:
        course.sales_closed_at = c.now()
        db.commit()
        write_audit(db, actor_id=admin.id, action="online_course_closed", target_user_id=course.teacher_id,
                    details=f"course={course.id} {course.title}", ip_address=ip)
    return _admin_out(db, course)


def admin_archive(db: Session, admin: User, course_id, ip: str | None) -> dict:
    course = _locked(db, course_id)
    if course.archived_at is None:
        course.archived_at = c.now()
        course.sales_closed_at = course.sales_closed_at or course.archived_at
        db.commit()
        write_audit(db, actor_id=admin.id, action="online_course_archived", target_user_id=course.teacher_id,
                    details=f"course={course.id} {course.title}", ip_address=ip)
    return _admin_out(db, course)


def admin_delete(db: Session, admin: User, course_id, ip: str | None) -> dict:
    course = _locked(db, course_id)
    enrolled = db.scalar(select(TeacherCourseEnrollment.id).where(TeacherCourseEnrollment.course_id == course.id).limit(1))
    ordered = db.scalar(select(SubscriptionOrder.id).where(SubscriptionOrder.teacher_course_id == course.id).limit(1))
    if enrolled is not None or ordered is not None:
        raise c.err(409, "COURSE_HAS_PURCHASES")
    files = list(db.scalars(select(TeacherCourseMaterial.file_name).where(TeacherCourseMaterial.course_id == course.id)))
    group = db.get(StudyGroup, course.group_id) if course.group_id else None
    if group is not None and db.scalar(select(StudyGroupMember.id).where(
            StudyGroupMember.group_id == group.id, StudyGroupMember.role == MEMBER_STUDENT,
            StudyGroupMember.status == MEMBER_ACTIVE).limit(1)) is None:
        group.status = GROUP_ARCHIVED  # the empty classroom is kept (messages), only archived
    info = f"course={course.id} {course.title}, price={course.price}"
    image, teacher_id = course.image_path, course.teacher_id
    db.delete(course)  # materials and interests cascade; linked announcements stay (course_id is set to NULL)
    db.commit()
    media.remove_public(image)
    for name in files:
        materials.remove_file(name)
    write_audit(db, actor_id=admin.id, action="online_course_deleted", target_user_id=teacher_id, details=info, ip_address=ip)
    return {"deleted": True}


# ---------- admin: students ----------

def _aware(value):
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


def _payment(e: TeacherCourseEnrollment, order: SubscriptionOrder | None) -> dict:
    if order is None:
        return {"status": "ADMIN" if e.source == "admin" else "FREE" if e.source == "free" else "UNKNOWN", "amount": 0, "date": None,
                "order_id": None}
    when = order.reviewed_at if order.status != "PENDING" and order.reviewed_at else order.paid_at or order.created_at
    return {"status": order.status, "amount": order.final_amount, "date": _aware(when), "order_id": order.id}


def admin_students(db: Session, course_id) -> dict:
    course = materials.any_course(db, course_id)
    rows = list(db.scalars(select(TeacherCourseEnrollment).where(TeacherCourseEnrollment.course_id == course.id)
                           .order_by(TeacherCourseEnrollment.created_at.desc())))
    orders = {o.id: o for o in db.scalars(select(SubscriptionOrder).where(SubscriptionOrder.id.in_([r.order_id for r in rows if r.order_id] or [None])))}
    items = [{
        "id": r.id,
        "student": {"id": r.student_id, "first_name": r.student.first_name, "last_name": r.student.last_name, "username": r.student.username,
                    "name": c.display_name(r.student)},
        "status": r.status, "source": r.source, "access": r.status in EN_ACCESS, "enrolled_at": r.created_at,
        "activated_at": r.activated_at, "ended_at": r.ended_at, "price": r.price_snapshot, "payment": _payment(r, orders.get(r.order_id)),
    } for r in rows]
    paid = db.scalar(select(func.coalesce(func.sum(SubscriptionOrder.final_amount), 0)).where(
        SubscriptionOrder.teacher_course_id == course.id, SubscriptionOrder.status == "APPROVED")) or 0
    return {"course": _admin_out(db, course), "items": items,
            "summary": {"active": sum(i["status"] == EN_ACTIVE for i in items),
                        "pending": sum(i["status"] == EN_PENDING_PAYMENT for i in items), "total": len(items), "paid_amount": int(paid)}}


def _reason(value) -> str:
    return c.one_line(value, "reason", 500, min_len=3, required=True)


def admin_assign(db: Session, admin: User, course_id, login: str, reason: str, ip: str | None) -> dict:
    text = _reason(reason)
    needle = (login or "").strip()
    if not needle:
        raise c.err(422, "LOGIN_REQUIRED")
    course = _locked(db, course_id)
    if course.archived_at:
        raise c.err(409, "COURSE_ARCHIVED")
    if course.approval_status != APPROVAL_APPROVED:
        raise c.err(409, "COURSE_NOT_PUBLISHED")
    student = db.scalar(select(User).where(or_(func.lower(User.email) == needle.lower(), User.username == needle,
                                               User.login_phone == needle)).limit(1))
    if student is None:
        raise c.err(404, "STUDENT_NOT_FOUND")
    if student.role != "STUDENT":
        raise c.err(409, "NOT_A_STUDENT")
    live = enrollments._live_enrollment(db, course.id, student.id)
    if live is not None:
        raise c.err(409, "PAYMENT_PENDING" if live.status == EN_PENDING_PAYMENT else "ALREADY_ENROLLED")
    if courses.seats_taken(db, course.id) >= course.max_students:
        raise c.err(409, "COURSE_FULL")
    courses.ensure_group(db, course, admin.id)
    e = TeacherCourseEnrollment(course_id=course.id, student_id=student.id, status=EN_PENDING_PAYMENT, source="admin", price_snapshot=0)
    e.student = student
    db.add(e)
    db.flush()
    enrollments._activate(db, course, e)
    db.commit()
    write_audit(db, actor_id=admin.id, action="online_course_enrollment_added", target_user_id=student.id,
                details=f"course={course.id}, enrollment={e.id}, reason={text}", ip_address=ip)
    return admin_students(db, course.id)


def admin_cancel(db: Session, admin: User, enrollment_id, reason: str, confirm_paid: bool, ip: str | None) -> dict:
    text = _reason(reason)
    e = db.scalar(select(TeacherCourseEnrollment).where(TeacherCourseEnrollment.id == c.parse_uuid(enrollment_id))
                  .with_for_update(of=TeacherCourseEnrollment))
    if e is None:
        raise c.err(404, "ENROLLMENT_NOT_FOUND")
    if e.status == EN_PENDING_PAYMENT:
        raise c.err(409, "PAYMENT_PENDING")  # approve / reject it in Payments, so money and access never disagree
    if e.status not in EN_ACCESS:
        raise c.err(409, "ENROLLMENT_NOT_LIVE")
    order = db.get(SubscriptionOrder, e.order_id) if e.order_id else None
    paid = order is not None and order.status == "APPROVED" and order.final_amount > 0
    if paid and not confirm_paid:
        raise c.err(409, "PAID_ENROLLMENT")
    course = db.get(TeacherCourse, e.course_id)
    e.status, e.ended_at = EN_CANCELLED, c.now()
    courses.leave_group(db, course, e.student_id)
    c.notify(db, e.student_id, "Kursga kirish bekor qilindi / Kurszugang beendet", f"«{course.title}»: {text}", "/my-teacher/meine-kurse", course=True)
    db.commit()
    write_audit(db, actor_id=admin.id, action="online_course_enrollment_cancelled", target_user_id=e.student_id,
                details=f"course={course.id}, enrollment={e.id}, reason={text}"
                        + (f", order={order.id} stays {order.status} ({order.final_amount} UZS)" if order else ""), ip_address=ip)
    return admin_students(db, course.id)


# ---------- admin: announcements (the existing Werbung-Banner rows) ----------

def admin_announcements(db: Session) -> list[dict]:
    rows = list(db.scalars(select(Advertisement).order_by(Advertisement.is_active.desc(), Advertisement.updated_at.desc()).limit(300)))
    linked = {x.id: x for x in db.scalars(select(TeacherCourse).where(TeacherCourse.id.in_([a.course_id for a in rows if a.course_id] or [None])))}
    out = []
    for ad in rows:
        course = linked.get(ad.course_id)
        out.append({"id": ad.id, "title": ad.title, "description": ad.description, "image_url": ad.image_url, "is_active": ad.is_active,
                    "current": advertisement_service.is_eligible(ad), "starts_at": ad.starts_at, "ends_at": ad.ends_at,
                    "course": {"id": course.id, "title": course.title, "sale_status": courses.sale_status(course)} if course else None})
    return out


def _link(db: Session, course: TeacherCourse, ad_id) -> Advertisement:
    ad = db.scalar(select(Advertisement).where(Advertisement.id == c.parse_uuid(ad_id)).with_for_update())
    if ad is None:
        raise c.err(404, "ANNOUNCEMENT_NOT_FOUND")
    if ad.course_id is not None and ad.course_id != course.id:
        raise c.err(409, "ANNOUNCEMENT_ALREADY_LINKED")
    ad.course_id = course.id
    if not course.image_path and ad.image_url and len(ad.image_url) <= 300:
        course.image_path = ad.image_url  # the announcement's own file; media.remove_public never deletes it
    return ad


def admin_link(db: Session, admin: User, course_id, ad_id, ip: str | None) -> list[dict]:
    course = _locked(db, course_id)
    ad = _link(db, course, ad_id)
    db.commit()
    write_audit(db, actor_id=admin.id, action="online_course_announcement_linked", details=f"course={course.id}, announcement={ad.id}",
                ip_address=ip)
    return admin_announcements(db)


def admin_unlink(db: Session, admin: User, course_id, ad_id, ip: str | None) -> list[dict]:
    ad = db.get(Advertisement, c.parse_uuid(ad_id))
    if ad is None or ad.course_id != c.parse_uuid(course_id):
        raise c.err(404, "ANNOUNCEMENT_NOT_FOUND")
    course = db.get(TeacherCourse, ad.course_id)
    if course is not None and course.image_path and course.image_path == ad.image_url:
        course.image_path = None
    ad.course_id = None
    db.commit()
    write_audit(db, actor_id=admin.id, action="online_course_announcement_unlinked", details=f"course={course_id}, announcement={ad.id}",
                ip_address=ip)
    return admin_announcements(db)
