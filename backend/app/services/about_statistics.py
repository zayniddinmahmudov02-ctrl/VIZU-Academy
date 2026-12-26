"""Public "VIZU Academy natijalari" (results) on the Ma'lumot page - ONE service, real data only, nothing typed in by hand.

Who counts: the shared rules of `services/admin/student_stats` (so the public number can never disagree with the admin dashboard):
student = role STUDENT and not a test account (reserved e-mail domains); blocked = banned, deactivated or suspended right now.
Deleted accounts do not exist as rows (users are never soft-deleted, a hard delete cascades every row below), so nothing extra is needed.

The four headline numbers (distinct user ids, SQL aggregation, every number >= 0):
* active_students - students, not blocked, with a login (`users.last_login`) or lesson progress (`student_progress.updated_at`) in the last
  `activity_period_days` (default 30, admin-configurable 1-365). Same rule as the admin "Aktiv" number.
* certificates_issued - certificates that exist now, summed over the three real sources, held by students (never test accounts):
  `certificates` rows with is_valid (revoked ones are not counted), VIZU-Multilevel attempts with a final result whose number was issued, and the derived
  Vorbereitung certificates (Multilevel Modelltest B1-C1, Goethe A1 with a passed part). One attempt / row = one certificate. There is no draft or pending
  certificate state in the database, so nothing of that kind can be counted.
* video_course_completers - distinct students for whom `achievements.level_course_completed` holds for at least one A1-C1 level course
  (the course has published lessons and every one of them is `student_progress.lesson_completed`). A student finishing three levels counts once.
* active_online_students - distinct students with a `teacher_course_enrollments` row in status ACTIVE (not pending, cancelled, rejected, refunded or
  completed), activated (activated_at <= now), not ended (ended_at empty or in the future), on an APPROVED, not archived course that is not
  finished / cancelled and whose end date has not passed (Tashkent calendar day).

Optional extras (each can be switched off by an admin; only reliably countable ones exist): total_registered_users, total_video_courses,
total_online_courses, completed_model_tests, completed_lessons, total_teachers, learned_words.

Settings live in `app_settings["about_statistics"]` (activity period + optional switches, changes are audited). The computed snapshot is stored in
`app_settings["about_statistics_snapshot"]` so every uvicorn worker shares it: it is reused for `ABOUT_STATISTICS_CACHE_SECONDS` (default 300) and
recomputed automatically afterwards; an admin can force a refresh. Admins can change the period and the switches, never a number."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, not_, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings as app_config
from app.core.security.roles import UserRole
from app.models.app_setting import AppSetting
from app.models.audit_log import AuditLog
from app.models.certificate import SOURCE_COURSE, SOURCE_VIZU_MULTILEVEL, SOURCE_VORBEREITUNG, Certificate
from app.models.mock_test_attempt import STATUS_GRADED, STATUS_SUBMITTED, MockTestAttempt
from app.models.student_progress import StudentProgress
from app.models.teacher_market import (
    APPROVAL_APPROVED,
    EN_ACTIVE,
    ST_ABGESAGT,
    ST_ABGESCHLOSSEN,
    TeacherCourse,
    TeacherCourseEnrollment,
)
from app.models.user import User
from app.models.vocabulary import VocabularyUserWord
from app.services.admin import student_stats
from app.services.certificate import registry as certificate_registry
from app.services.lms import structure

SETTINGS_KEY = "about_statistics"
SNAPSHOT_KEY = "about_statistics_snapshot"
DEFAULT_PERIOD_DAYS = 30
MIN_PERIOD_DAYS, MAX_PERIOD_DAYS = 1, 365
HEADLINE_KEYS = ("active_students", "certificates_issued", "video_course_completers", "active_online_students")
OPTIONAL_KEYS = ("total_registered_users", "total_video_courses", "total_online_courses", "completed_model_tests", "completed_lessons",
                 "total_teachers", "learned_words")
CERTIFICATE_CATEGORIES = (SOURCE_COURSE, SOURCE_VORBEREITUNG, SOURCE_VIZU_MULTILEVEL)

# key -> (label, rule, tables). Shown in the admin panel and returned as metadata by the public endpoint.
DEFINITIONS: dict[str, dict] = {
    "active_students": {
        "label": "Faol o'quvchilar",
        "rule": "Schüler-Konten (Rolle STUDENT, keine Testkonten), nicht gesperrt / deaktiviert / suspendiert, mit Login oder Lernfortschritt im eingestellten Zeitraum. Jedes Konto einmal.",
        "tables": ["users", "student_progress"]},
    "certificates_issued": {
        "label": "Topshirilgan sertifikatlar",
        "rule": "Ausgestellte Zertifikate von Schülern (keine Testkonten): gültige Zeilen in certificates (widerrufene zählen nicht), VIZU-Multilevel-Ergebnisse mit vergebener Nummer, "
                "Vorbereitung-Zertifikate (Multilevel Modelltest, Goethe A1). Ein Zertifikat / ein Versuch = eine Zählung.",
        "tables": ["certificates", "vizu_multilevel_attempts", "mock_test_attempts", "mock_attempt_sections", "users"]},
    "video_course_completers": {
        "label": "Video kurslarni tugatganlar",
        "rule": "Schüler, die mindestens einen A1–C1-Videokurs abgeschlossen haben: alle veröffentlichten Lektionen des Kurses sind abgeschlossen. Jeder Schüler einmal.",
        "tables": ["courses", "modules", "lessons", "student_progress", "users"]},
    "active_online_students": {
        "label": "Online kurslarda tahsil olayotganlar",
        "rule": "Schüler mit aktiver Einschreibung (Status ACTIVE, aktiviert, nicht beendet) in einem freigegebenen, laufenden Online-Kurs eines Lehrers. "
                "Abgelaufene, stornierte, abgelehnte, erstattete und abgeschlossene Einschreibungen zählen nicht. Jeder Schüler einmal.",
        "tables": ["teacher_course_enrollments", "teacher_courses", "users"]},
    "total_registered_users": {
        "label": "Ro'yxatdan o'tgan foydalanuvchilar",
        "rule": "Alle Schüler-Konten (Rolle STUDENT, keine Testkonten), unabhängig vom Status.",
        "tables": ["users"]},
    "total_video_courses": {
        "label": "Video kurslar",
        "rule": "A1–C1-Kurse der Sprache Deutsch mit mindestens einer veröffentlichten Lektion.",
        "tables": ["courses", "modules", "lessons"]},
    "total_online_courses": {
        "label": "Online kurslar",
        "rule": "Freigegebene (APPROVED), nicht archivierte Lehrer-Kurse, die nicht abgesagt sind.",
        "tables": ["teacher_courses"]},
    "completed_model_tests": {
        "label": "Modelltest topshirishlari",
        "rule": "Abgegebene (SUBMITTED) oder bewertete (GRADED) Modelltest-Versuche von Schülern. Laufende und abgebrochene Versuche zählen nicht.",
        "tables": ["mock_test_attempts", "users"]},
    "completed_lessons": {
        "label": "Tugallangan darslar",
        "rule": "Lektionen mit lesson_completed = true bei Schülern (ein Schüler + eine Lektion = eine Zählung).",
        "tables": ["student_progress", "users"]},
    "total_teachers": {
        "label": "O'qituvchilar",
        "rule": "Konten mit Rolle TEACHER, die aktiv und nicht gesperrt sind.",
        "tables": ["users"]},
    "learned_words": {
        "label": "O'rganilgan so'zlar",
        "rule": "Wörter, die Schüler selbst als gelernt markiert haben (vocabulary_user_words.learned = true, ein Schüler + ein Wort = eine Zählung).",
        "tables": ["vocabulary_user_words", "users"]},
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ settings ----

def default_settings() -> dict:
    return {"activity_period_days": DEFAULT_PERIOD_DAYS, "optional": {key: True for key in OPTIONAL_KEYS}}


def _read_row(db: Session, key: str) -> dict:
    value = db.scalar(select(AppSetting.value).where(AppSetting.key == key))
    return dict(value) if isinstance(value, dict) else {}


def _clean_period(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not MIN_PERIOD_DAYS <= value <= MAX_PERIOD_DAYS:
        raise ValueError(f"INVALID_ACTIVITY_PERIOD: {MIN_PERIOD_DAYS}–{MAX_PERIOD_DAYS} Tage")
    return value


def get_settings(db: Session) -> dict:
    """The stored settings merged over the defaults; a broken stored value falls back to the default."""
    stored = _read_row(db, SETTINGS_KEY)
    out = default_settings()
    try:
        out["activity_period_days"] = _clean_period(stored.get("activity_period_days", DEFAULT_PERIOD_DAYS))
    except ValueError:
        pass
    optional = stored.get("optional")
    if isinstance(optional, dict):
        for key in OPTIONAL_KEYS:
            if isinstance(optional.get(key), bool):
                out["optional"][key] = optional[key]
    return out


def _upsert(db: Session, key: str, value: dict, actor_id=None) -> None:
    stmt = pg_insert(AppSetting).values(id=uuid4(), key=key, value=value, updated_by=actor_id)
    db.execute(stmt.on_conflict_do_update(index_elements=[AppSetting.key], set_={"value": value, "updated_by": actor_id, "updated_at": func.now()}))


def _audit(db: Session, actor, action: str, details: dict) -> None:
    db.add(AuditLog(actor_id=str(actor.id), action=action, details=json.dumps(details, ensure_ascii=False)))


def update_settings(db: Session, actor, activity_period_days=None, optional: dict | None = None) -> dict:
    """Admin change of the period / optional switches (never of a number). Validated, stored, audited (old -> new), snapshot dropped."""
    before = get_settings(db)
    after = {"activity_period_days": before["activity_period_days"], "optional": dict(before["optional"])}
    if activity_period_days is not None:
        try:
            after["activity_period_days"] = _clean_period(activity_period_days)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if optional is not None:
        unknown = sorted(set(optional) - set(OPTIONAL_KEYS))
        if unknown or any(not isinstance(v, bool) for v in optional.values()):
            raise HTTPException(status_code=422, detail="INVALID_OPTIONAL_METRIC")
        after["optional"].update(optional)
    if after != before:
        _upsert(db, SETTINGS_KEY, after, actor.id)
        db.execute(AppSetting.__table__.delete().where(AppSetting.key == SNAPSHOT_KEY))
        _audit(db, actor, "PUBLIC_STATISTICS_SETTINGS_UPDATED", {"before": before, "after": after})
        db.commit()
    return after


# ------------------------------------------------------------------ the counts ----

def _count_users(db: Session, *conditions) -> int:
    return int(db.scalar(select(func.count(func.distinct(User.id))).where(*conditions)) or 0)


def active_students(db: Session, now: datetime, days: int) -> int:
    return _count_users(db, student_stats.is_student(), student_stats.is_active(now, days))


def _level_lesson_ids(db: Session) -> dict[str, list]:
    """Published lesson ids of every A1-C1 course that has some (the same lessons `achievements.level_course_completed` checks)."""
    out: dict[str, list] = {}
    for level in structure.LEVELS:
        course = structure.level_course(db, level)
        module = structure.main_module(db, course) if course else None
        ids = [lesson.id for lesson in structure.level_lessons(db, module, published_only=True)]
        if ids:
            out[level] = ids
    return out


def total_video_courses(db: Session) -> int:
    return len(_level_lesson_ids(db))


def video_course_completers(db: Session, level_lessons: dict[str, list] | None = None) -> int:
    """Distinct students with every published lesson of at least one level course completed (one grouped query per level)."""
    level_lessons = _level_lesson_ids(db) if level_lessons is None else level_lessons
    users: set = set()
    for ids in level_lessons.values():
        done = (select(StudentProgress.user_id).where(StudentProgress.lesson_id.in_(ids), StudentProgress.lesson_completed.is_(True))
                .group_by(StudentProgress.user_id).having(func.count(func.distinct(StudentProgress.lesson_id)) == len(ids)))
        users.update(db.scalars(done))
    if not users:
        return 0
    return _count_users(db, student_stats.is_student(), User.id.in_(users))


def _tashkent_today(now: datetime):
    return now.astimezone(student_stats.TASHKENT).date()


def active_online_students(db: Session, now: datetime) -> int:
    course, enrollment = TeacherCourse, TeacherCourseEnrollment
    query = (select(func.count(func.distinct(enrollment.student_id)))
             .join(course, course.id == enrollment.course_id).join(User, User.id == enrollment.student_id)
             .where(student_stats.is_student(), not_(student_stats.is_blocked(now)),
                    enrollment.status == EN_ACTIVE, enrollment.activated_at.isnot(None), enrollment.activated_at <= now,
                    or_(enrollment.ended_at.is_(None), enrollment.ended_at > now),
                    course.approval_status == APPROVAL_APPROVED, course.archived_at.is_(None),
                    course.status.not_in((ST_ABGESCHLOSSEN, ST_ABGESAGT)),
                    or_(course.end_date.is_(None), course.end_date >= _tashkent_today(now))))
    return int(db.scalar(query) or 0)


def certificates(db: Session) -> dict:
    """{"total": n, "by_category": {COURSE, VORBEREITUNG, VIZU_MULTILEVEL}} - student holders only, revoked / not issued excluded."""
    by_category = dict.fromkeys(CERTIFICATE_CATEGORIES, 0)
    student = student_stats.is_student()
    for source, count in db.execute(select(Certificate.source, func.count(func.distinct(Certificate.id))).join(User, User.id == Certificate.user_id)
                                    .where(Certificate.is_valid.is_(True), student).group_by(Certificate.source)):
        by_category[source] = by_category.get(source, 0) + int(count)
    final = certificate_registry._final_attempts().subquery()
    issued = db.scalar(select(func.count(func.distinct(final.c.id))).select_from(final).join(User, User.id == final.c.user_id)
                       .where(final.c.certificate_number.isnot(None), student))
    by_category[SOURCE_VIZU_MULTILEVEL] += int(issued or 0)
    derived = (certificate_registry.modelltest_certificates.collect(db) + certificate_registry.goethe_certificates.collect(db)
               + certificate_registry.goethe_a2_certificates.collect(db) + certificate_registry.goethe_b1_certificates.collect(db))
    if derived:
        holders = {item["attempt"].user_id for item in derived}
        eligible = set(db.scalars(select(User.id).where(User.id.in_(holders), student)))
        by_category[SOURCE_VORBEREITUNG] += len({item["attempt"].id for item in derived if item["attempt"].user_id in eligible})
    return {"total": sum(by_category.values()), "by_category": by_category}


def _optional(db: Session, key: str, now: datetime, level_lessons: dict[str, list]) -> int:
    student = student_stats.is_student()
    if key == "total_registered_users":
        return _count_users(db, student)
    if key == "total_video_courses":
        return len(level_lessons)
    if key == "total_online_courses":
        return int(db.scalar(select(func.count(TeacherCourse.id)).where(
            TeacherCourse.approval_status == APPROVAL_APPROVED, TeacherCourse.archived_at.is_(None), TeacherCourse.status != ST_ABGESAGT)) or 0)
    if key == "completed_model_tests":
        return int(db.scalar(select(func.count(MockTestAttempt.id)).join(User, User.id == MockTestAttempt.user_id)
                             .where(MockTestAttempt.status.in_((STATUS_SUBMITTED, STATUS_GRADED)), student)) or 0)
    if key == "completed_lessons":
        return int(db.scalar(select(func.count(StudentProgress.id)).join(User, User.id == StudentProgress.user_id)
                             .where(StudentProgress.lesson_completed.is_(True), student)) or 0)
    if key == "total_teachers":
        naive = now.astimezone(timezone.utc).replace(tzinfo=None)
        return _count_users(db, User.role == UserRole.TEACHER, User.is_active.is_(True), User.is_banned.is_(False),
                            or_(User.suspended_until.is_(None), User.suspended_until <= naive))
    if key == "learned_words":
        return int(db.scalar(select(func.count(VocabularyUserWord.id)).join(User, User.id == VocabularyUserWord.user_id)
                             .where(VocabularyUserWord.learned.is_(True), student)) or 0)
    raise KeyError(key)


def compute(db: Session, now: datetime | None = None, config: dict | None = None) -> dict:
    """Fresh numbers from the database. Disabled optional metrics are None. Never negative."""
    now = now or utc_now()
    config = config or get_settings(db)
    days = config["activity_period_days"]
    level_lessons = _level_lesson_ids(db)
    cert = certificates(db)
    values: dict = {
        "active_students": active_students(db, now, days),
        "certificates_issued": cert["total"],
        "video_course_completers": video_course_completers(db, level_lessons),
        "active_online_students": active_online_students(db, now),
    }
    for key in OPTIONAL_KEYS:
        values[key] = _optional(db, key, now, level_lessons) if config["optional"].get(key) else None
    values = {key: (max(int(v), 0) if v is not None else None) for key, v in values.items()}
    values.update({
        "certificates_by_category": {k: max(int(v), 0) for k, v in cert["by_category"].items()},
        "activity_period_days": days,
        "enabled_optional": [key for key in OPTIONAL_KEYS if config["optional"].get(key)],
        "generated_at": now.isoformat(),
    })
    return values


# ------------------------------------------------------------------ the cached snapshot ----

def _fresh(snapshot: dict, now: datetime, days: int) -> bool:
    try:
        age = (now - datetime.fromisoformat(snapshot["generated_at"])).total_seconds()
    except (KeyError, TypeError, ValueError):
        return False
    return 0 <= age < max(int(app_config.ABOUT_STATISTICS_CACHE_SECONDS), 0) and snapshot.get("activity_period_days") == days


def refresh(db: Session, actor=None) -> dict:
    """Recompute now and store the snapshot (the admin button; also the automatic refresh when the stored one is stale)."""
    value = compute(db)
    try:
        _upsert(db, SNAPSHOT_KEY, value)
        if actor is not None:
            _audit(db, actor, "PUBLIC_STATISTICS_REFRESHED", {"generated_at": value["generated_at"]})
        db.commit()
    except Exception:  # a concurrent worker wrote the same row: the numbers are the same, serve them
        db.rollback()
    return value


def snapshot(db: Session) -> dict:
    """The numbers for the public page: the stored snapshot while it is fresh, else a recomputation. An empty database gives zeros."""
    now = utc_now()
    stored = _read_row(db, SNAPSHOT_KEY)
    config = get_settings(db)
    if stored and _fresh(stored, now, config["activity_period_days"]) and stored.get("enabled_optional") == [k for k in OPTIONAL_KEYS if config["optional"].get(k)]:
        return stored
    return refresh(db)


def public_payload(db: Session) -> dict:
    """`GET /public/statistics/about`: numbers + metadata (definitions only - no tables, no personal data)."""
    value = dict(snapshot(db))
    value["definitions"] = {key: {"label": d["label"], "rule": d["rule"]} for key, d in DEFINITIONS.items() if key in HEADLINE_KEYS or key in value["enabled_optional"]}
    return value


def admin_payload(db: Session) -> dict:
    """The admin view: settings, the last stored snapshot (or None), every definition with its tables, and what is deliberately not counted."""
    stored = _read_row(db, SNAPSHOT_KEY)
    row = db.execute(select(AppSetting.updated_at).where(AppSetting.key == SNAPSHOT_KEY)).scalar()
    return {
        "settings": get_settings(db), "snapshot": stored or None, "last_refresh": stored.get("generated_at") if stored else None,
        "cache_seconds": int(app_config.ABOUT_STATISTICS_CACHE_SECONDS), "snapshot_stored_at": row.isoformat() if row else None,
        "period_range": [MIN_PERIOD_DAYS, MAX_PERIOD_DAYS], "headline_keys": list(HEADLINE_KEYS), "optional_keys": list(OPTIONAL_KEYS),
        "definitions": DEFINITIONS,
        "exclusions": ["Testkonten (reservierte E-Mail-Domains example.com/.net/.org, *.test, *.invalid, *.localhost)", "Admins, Lehrer und anderes Personal (nur Rolle STUDENT)",
                       "Gesperrte, suspendierte und deaktivierte Konten (aktive Schüler, Online-Schüler)", "Widerrufene Zertifikate", "Nicht aktivierte, abgelaufene, stornierte, abgelehnte, erstattete und abgeschlossene Einschreibungen"],
    }
