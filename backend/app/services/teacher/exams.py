"""Teacher Panel → Imtihonlar: every exam the students took, who evaluated it and what still waits (owner 2026-12-05).

Exam types are never hard-coded: every exam-mode level (Multilevel, Goethe A1 — multilevel_exam_service._exam_level_ids, so a level that is
switched to exam mode later appears by itself) plus the VIZU-Multilevel level check, a separate product with its own tables and 0–100 scale
(shown read-only here with its section results; its Schreiben / Sprechen are graded in the existing Schreiben / Sprechen pages).

Visibility — one rule for every route: a SUPER_ADMIN sees every attempt; a TEACHER only the attempts of the students of their scope
(panel.Scope: the active students of their groups + the students of their assigned courses). An attempt, a recording or a student outside
it is answered with 404, exactly like one that does not exist. Cancelled attempts (their Modelltest was replaced) are never listed.

Status model (attempt and section; nothing unavailable is shown as 0 — a missing value is None):
  NOT_STARTED          the section has no row yet
  IN_PROGRESS          the attempt / section is still open
  SUBMITTED            closed, nothing to evaluate (e.g. a Lesen / Hören without any answer key)
  AWAITING_EVALUATION  closed Schreiben / Sprechen without a score (the AI run, a teacher or the Super Admin will score it)
  EVALUATED            has its score (Lesen / Hören by the table, Schreiben / Sprechen by the AI or by a person)
An attempt is AWAITING_EVALUATION while any of its closed Schreiben / Sprechen sections has no score, EVALUATED when it is GRADED.

A Sprechen section is evaluated Teil by Teil (1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6 points → raw 21, multilevel_speaking_eval); a result of the
former schemes is shown as it was and marked needs_teil_review, never converted or zero-filled."""

import json
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Text, and_, case, cast, exists, false, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security.roles import UserRole
from app.models.certification_provider import CertificationProvider
from app.models.listening_content import ListeningContent
from app.models.mock_attempt_section import SECTION_OPEN, MockAttemptSection
from app.models.mock_exam_level import MockExamLevel
from app.models.mock_question import MockQuestion
from app.models.mock_question_answer import MockQuestionAnswer
from app.models.mock_speaking_submission import MockSpeakingSubmission
from app.models.mock_test_attempt import STATUS_CANCELLED, STATUS_GRADED, STATUS_IN_PROGRESS, MockTestAttempt
from app.models.mock_writing_submission import MockWritingSubmission
from app.models.model_test import ModelTest
from app.models.reading_content import ReadingContent
from app.models.speaking_task import SpeakingTask
from app.models.study_group import MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember
from app.models.teil import Teil
from app.models.user import User
from app.models.vizu_multilevel_attempt import STATUS_COMPLETED as VIZU_COMPLETED
from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt
from app.models.writing_task import WritingTask
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import goethe_a2
from app.services.mock_exam import goethe_b1
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.mock_exam import multilevel_scoring as scoring
from app.services.mock_exam import multilevel_speaking_eval as speaking_eval
from app.services.study_groups.access import display_name
from app.services.teacher import panel

ST_NOT_STARTED, ST_IN_PROGRESS, ST_SUBMITTED, ST_AWAITING, ST_EVALUATED = (
    "NOT_STARTED", "IN_PROGRESS", "SUBMITTED", "AWAITING_EVALUATION", "EVALUATED")
STATUSES = (ST_IN_PROGRESS, ST_SUBMITTED, ST_AWAITING, ST_EVALUATED)
SECTION_STATUSES = (ST_NOT_STARTED, ST_IN_PROGRESS, ST_SUBMITTED, ST_AWAITING, ST_EVALUATED)
SORTS = ("newest", "oldest", "name", "score")
KIND_MULTILEVEL, KIND_GOETHE, KIND_VIZU = "MULTILEVEL", "GOETHE_A1", "VIZU_LEVEL_CHECK"
KIND_GOETHE_A2 = "GOETHE_A2"
KIND_GOETHE_B1 = "GOETHE_B1"
VIZU_KEY = "vizu"
VIZU_MAX = 100
GRADED = tuple(sorted(exam.GRADED_SECTIONS))
SECTION_TITLES = {"LESEN": "Lesen", "HOEREN": "Hören", "SCHREIBEN": "Schreiben", "SPRECHEN": "Sprechen"}


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _aware(dt):
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _level(value: str | None) -> str | None:
    """The result level of an attempt. The internal PENDING marker (a section still waits for a person) is not a level: nothing yet → None."""
    return None if value == exam.PENDING else value


def _pct(value, maximum) -> float | None:
    """Percentage of a score; None (not 0) when there is no score or no maximum."""
    return None if value is None or not maximum else round(float(value) * 100 / float(maximum), 1)


class Visibility:
    """Which students' attempts the viewer may see (see the module docstring)."""

    def __init__(self, db: Session, viewer: User):
        self.viewer = viewer
        self.everyone = viewer.role == UserRole.SUPER_ADMIN
        self.scope = None if self.everyone else panel.Scope(db, viewer)
        self.ids = None if self.everyone else self.scope.student_ids

    def allows(self, user_id) -> bool:
        return self.everyone or user_id in self.ids

    def restrict(self, column):
        """SQL condition for a user-id column; None = no restriction."""
        if self.everyone:
            return None
        return column.in_(list(self.ids)) if self.ids else false()

    def groups_of(self, db: Session, student_id) -> list[dict]:
        if self.scope is not None:
            return [{"id": g["id"], "name": g["name"], "level": g["level"]} for g in self.scope.members.get(student_id, [])]
        rows = db.execute(select(StudyGroup.id, StudyGroup.name, StudyGroup.level).join(StudyGroupMember, StudyGroupMember.group_id == StudyGroup.id)
                          .where(StudyGroupMember.user_id == student_id, StudyGroupMember.role == MEMBER_STUDENT,
                                 StudyGroupMember.status == MEMBER_ACTIVE).order_by(StudyGroup.name))
        return [{"id": i, "name": n, "level": lv} for i, n, lv in rows]


# ============================================================
# Exam types
# ============================================================


def exam_types(db: Session) -> list[dict]:
    """The exam-mode levels that exist, with provider and level — read from the database, nothing invented."""
    ids = exam._exam_level_ids(db)
    if not ids:
        return []
    goethe_ids = set(goethe.level_ids(db))
    goethe_a2_ids = set(goethe_a2.level_ids(db))
    goethe_b1_ids = set(goethe_b1.level_ids(db))
    rows = db.execute(select(MockExamLevel, CertificationProvider).join(CertificationProvider, MockExamLevel.provider_id == CertificationProvider.id)
                      .where(MockExamLevel.id.in_(ids)).order_by(CertificationProvider.sort_order, CertificationProvider.name, MockExamLevel.sort_order))
    return [{"key": f"level:{lv.id}", "kind": KIND_GOETHE if lv.id in goethe_ids else KIND_GOETHE_A2 if lv.id in goethe_a2_ids else KIND_GOETHE_B1 if lv.id in goethe_b1_ids else KIND_MULTILEVEL, "level_id": lv.id,
             "name": f"{p.name} · {lv.level}", "provider": p.name, "level": lv.level,
             "max_section": goethe.RAW_MAX if lv.id in goethe_ids or lv.id in goethe_a2_ids else goethe_b1.RAW_MAX if lv.id in goethe_b1_ids else exam.SECTION_MAX}
            for lv, p in rows]


def _find_type(db: Session, key: str) -> dict | None:
    return next((t for t in exam_types(db) if t["key"] == key), None)


def attempt_status(attempt_status_value: str, awaiting: bool) -> str:
    if attempt_status_value == STATUS_IN_PROGRESS:
        return ST_IN_PROGRESS
    if awaiting:
        return ST_AWAITING
    return ST_EVALUATED if attempt_status_value == STATUS_GRADED else ST_SUBMITTED


def section_state(s: MockAttemptSection | None) -> str:
    if s is None:
        return ST_NOT_STARTED
    if s.status == SECTION_OPEN:
        return ST_IN_PROGRESS
    if s.score is None:
        return ST_AWAITING if s.section_type in exam.GRADED_SECTIONS else ST_SUBMITTED
    return ST_EVALUATED


def _awaiting_expr():
    return exists().where(MockAttemptSection.attempt_id == MockTestAttempt.id, MockAttemptSection.section_type.in_(GRADED),
                          MockAttemptSection.status != SECTION_OPEN, MockAttemptSection.score.is_(None))


def _status_cond(awaiting, wanted: str):
    """SQL condition: the attempt is in the attempt status `wanted` (see attempt_status)."""
    A = MockTestAttempt
    return {ST_IN_PROGRESS: A.status == STATUS_IN_PROGRESS, ST_AWAITING: and_(A.status != STATUS_IN_PROGRESS, awaiting),
            ST_EVALUATED: and_(A.status == STATUS_GRADED, ~awaiting), ST_SUBMITTED: and_(A.status != STATUS_IN_PROGRESS, A.status != STATUS_GRADED, ~awaiting)}[wanted]


def _section_status_cond(section_type: str, wanted: str):
    """SQL condition: the attempt's section `section_type` is in the status `wanted` (a missing row = NOT_STARTED)."""
    S = MockAttemptSection
    mine = and_(S.attempt_id == MockTestAttempt.id, S.section_type == section_type)
    if wanted == ST_NOT_STARTED:
        return ~exists().where(mine)
    graded = section_type in exam.GRADED_SECTIONS
    cond = {ST_IN_PROGRESS: S.status == SECTION_OPEN,
            ST_AWAITING: and_(S.status != SECTION_OPEN, S.score.is_(None)) if graded else false(),
            ST_EVALUATED: S.score.is_not(None),
            ST_SUBMITTED: and_(S.status != SECTION_OPEN, S.score.is_(None)) if not graded else false()}[wanted]
    return exists().where(mine, cond)


# ---- VIZU level check (separate product, read-only here)


def vizu_status(v: VizuMultilevelAttempt) -> str:
    return vizu_status_of(v.status, v.result_score is not None, v.discarded_reason == "NO_CONTENT")


def _vizu_sections(v: VizuMultilevelAttempt) -> dict[str, dict]:
    def auto(started, submitted, score):
        if submitted is not None:
            return ST_EVALUATED if score is not None else ST_SUBMITTED
        return ST_IN_PROGRESS if started is not None else ST_NOT_STARTED

    def by_teacher(started, submitted, score):
        if submitted is not None:
            return ST_EVALUATED if score is not None else ST_AWAITING
        return ST_IN_PROGRESS if started is not None else ST_NOT_STARTED

    return {"LESEN": {"status": auto(v.lesen_started_at, v.lesen_submitted_at, v.lesen_score), "score": v.lesen_score, "level": v.lesen_level},
            "HOEREN": {"status": auto(v.hoeren_started_at, v.hoeren_submitted_at, v.hoeren_score), "score": v.hoeren_score, "level": v.hoeren_level},
            "SCHREIBEN": {"status": by_teacher(v.schreiben_started_at, v.schreiben_submitted_at, v.schreiben_score), "score": v.schreiben_score,
                          "level": v.schreiben_level},
            "SPRECHEN": {"status": by_teacher(v.sprechen_started_at, v.sprechen_submitted_at, v.sprechen_score), "score": v.sprechen_score,
                         "level": v.sprechen_level}}


def vizu_status_of(status: str, scored: bool, no_content: bool) -> str:
    if status != VIZU_COMPLETED:
        return ST_IN_PROGRESS
    if scored:
        return ST_EVALUATED
    return ST_SUBMITTED if no_content else ST_AWAITING


def _vizu_status_cond(wanted: str):
    V = VizuMultilevelAttempt
    open_, done = V.status != VIZU_COMPLETED, V.status == VIZU_COMPLETED
    return {ST_IN_PROGRESS: open_, ST_EVALUATED: and_(done, V.result_score.is_not(None)),
            ST_SUBMITTED: and_(done, V.result_score.is_(None), V.discarded_reason == "NO_CONTENT"),
            ST_AWAITING: and_(done, V.result_score.is_(None), or_(V.discarded_reason.is_(None), V.discarded_reason != "NO_CONTENT"))}[wanted]


def _vizu_section_cond(section_type: str, wanted: str):
    V = VizuMultilevelAttempt
    started, submitted, score, teacher = {
        "LESEN": (V.lesen_started_at, V.lesen_submitted_at, V.lesen_score, False), "HOEREN": (V.hoeren_started_at, V.hoeren_submitted_at, V.hoeren_score, False),
        "SCHREIBEN": (V.schreiben_started_at, V.schreiben_submitted_at, V.schreiben_score, True),
        "SPRECHEN": (V.sprechen_started_at, V.sprechen_submitted_at, V.sprechen_score, True)}[section_type]
    return {ST_NOT_STARTED: and_(started.is_(None), submitted.is_(None)),
            ST_IN_PROGRESS: and_(submitted.is_(None), started.is_not(None)),
            ST_EVALUATED: and_(submitted.is_not(None), score.is_not(None)),
            ST_AWAITING: and_(submitted.is_not(None), score.is_(None)) if teacher else false(),
            ST_SUBMITTED: and_(submitted.is_not(None), score.is_(None)) if not teacher else false()}[wanted]


# ============================================================
# Overview
# ============================================================


def overview(db: Session, viewer: User) -> dict:
    vis = Visibility(db, viewer)
    types = exam_types(db)
    stats = _modelltest_stats(db, vis, types)
    out = []
    for t in types:
        s = stats.get(t["level_id"], {})
        out.append(_type_view(t, s, [{"type": k, **(s.get("sections", {}).get(k) or _empty_section(k))} for k in exam.SECTIONS], t["max_section"]))
    vizu = _vizu_stats(db, vis)
    out.append(_type_view({"key": VIZU_KEY, "kind": KIND_VIZU, "name": "VIZU-Multilevel · Einstufungstest", "provider": "VIZU", "level": "A1–C1",
                           "level_id": None}, vizu, [{"type": k, **(vizu.get("sections", {}).get(k) or _empty_section(k))} for k in exam.SECTIONS], VIZU_MAX))
    totals = {"attempts": sum(t["attempts"] for t in out), "awaiting": sum(t["awaiting"] for t in out), "evaluated": sum(t["evaluated"] for t in out),
              "in_progress": sum(t["in_progress"] for t in out)}
    return {"exam_types": out, "totals": totals, "scope": "ALL" if vis.everyone else "TEACHER", "sections": list(exam.SECTIONS)}


def _empty_section(kind: str) -> dict:
    return {"started": 0, "in_progress": 0, "awaiting": 0, "evaluated": 0, "average": None}


def _type_view(t: dict, s: dict, sections: list[dict], section_max) -> dict:
    n = s.get("attempts", 0)
    scored = s.get("scored", 0)
    return {"key": t["key"], "kind": t["kind"], "name": t["name"], "provider": t["provider"], "level": t["level"], "students": s.get("students", 0),
            "attempts": n, "in_progress": s.get("in_progress", 0), "submitted": s.get("submitted", 0), "awaiting": s.get("awaiting", 0),
            "evaluated": s.get("evaluated", 0), "completed": n - s.get("in_progress", 0),
            "average_score": round(s["sum_total"] / scored, 1) if scored else None,
            "average_max": round(s["sum_max"] / scored, 1) if scored else None,
            "average_percentage": _pct(s.get("sum_total"), s.get("sum_max")) if scored else None,
            "sections": [{**x, "max": section_max} for x in sections]}


def _modelltest_stats(db: Session, vis: Visibility, types: list[dict]) -> dict:
    """{level id: counts} for the exam-mode levels: three aggregate queries, no per-attempt loop."""
    ids = [t["level_id"] for t in types]
    if not ids:
        return {}
    A, T, S = MockTestAttempt, ModelTest, MockAttemptSection
    cond = [T.level_id.in_(ids), A.status != STATUS_CANCELLED]
    restrict = vis.restrict(A.user_id)
    if restrict is not None:
        cond.append(restrict)
    awaiting = _awaiting_expr().label("awaiting")
    out: dict = {}
    for level_id, status, is_waiting, n, scored, sum_total, sum_max in db.execute(
            select(T.level_id, A.status, awaiting, func.count(A.id), func.count(A.total_score), func.coalesce(func.sum(A.total_score), 0),
                   func.coalesce(func.sum(case((A.total_score.is_not(None), A.max_score))), 0))
            .select_from(A).join(T, A.model_test_id == T.id).where(*cond).group_by(T.level_id, A.status, awaiting)):
        d = out.setdefault(level_id, {"attempts": 0, "in_progress": 0, "submitted": 0, "awaiting": 0, "evaluated": 0, "scored": 0, "sum_total": 0, "sum_max": 0,
                                      "students": 0, "sections": {}})
        bucket = {ST_IN_PROGRESS: "in_progress", ST_SUBMITTED: "submitted", ST_AWAITING: "awaiting", ST_EVALUATED: "evaluated"}[attempt_status(status, is_waiting)]
        d["attempts"] += n
        d[bucket] += n
        d["scored"] += scored
        d["sum_total"] += int(sum_total)
        d["sum_max"] += int(sum_max)
    for level_id, n in db.execute(select(T.level_id, func.count(func.distinct(A.user_id))).select_from(A).join(T, A.model_test_id == T.id)
                                  .where(*cond).group_by(T.level_id)):
        out[level_id]["students"] = n
    pending = case((and_(S.section_type.in_(GRADED), S.status != SECTION_OPEN, S.score.is_(None)), 1))
    for level_id, section, n, open_, wait, scored, avg in db.execute(
            select(T.level_id, S.section_type, func.count(S.id), func.count(case((S.status == SECTION_OPEN, 1))), func.count(pending), func.count(S.score),
                   func.avg(S.score)).select_from(S).join(A, S.attempt_id == A.id).join(T, A.model_test_id == T.id).where(*cond)
            .group_by(T.level_id, S.section_type)):
        out[level_id]["sections"][section] = {"started": n, "in_progress": open_, "awaiting": wait, "evaluated": scored,
                                              "average": round(float(avg), 1) if avg is not None else None}
    return out


def _vizu_stats(db: Session, vis: Visibility) -> dict:
    V = VizuMultilevelAttempt
    q = select(V)
    restrict = vis.restrict(V.user_id)
    if restrict is not None:
        q = q.where(restrict)
    d = {"attempts": 0, "in_progress": 0, "submitted": 0, "awaiting": 0, "evaluated": 0, "scored": 0, "sum_total": 0, "sum_max": 0, "sections": {}}
    users, sums = set(), {k: [] for k in exam.SECTIONS}
    for v in db.scalars(q):
        users.add(v.user_id)
        status = vizu_status(v)
        d["attempts"] += 1
        d[{ST_IN_PROGRESS: "in_progress", ST_SUBMITTED: "submitted", ST_AWAITING: "awaiting", ST_EVALUATED: "evaluated"}[status]] += 1
        if v.result_score is not None:
            d["scored"] += 1
            d["sum_total"] += v.result_score
            d["sum_max"] += VIZU_MAX
        for kind, info in _vizu_sections(v).items():
            sec = d["sections"].setdefault(kind, {"started": 0, "in_progress": 0, "awaiting": 0, "evaluated": 0})
            if info["status"] != ST_NOT_STARTED:
                sec["started"] += 1
            sec["in_progress"] += info["status"] == ST_IN_PROGRESS
            sec["awaiting"] += info["status"] == ST_AWAITING
            sec["evaluated"] += info["status"] == ST_EVALUATED
            if info["score"] is not None:
                sums[kind].append(float(info["score"]))
    for kind, sec in d["sections"].items():
        sec["average"] = round(sum(sums[kind]) / len(sums[kind]), 1) if sums[kind] else None
    d["students"] = len(users)
    return d


# ============================================================
# Attempt list
# ============================================================


def _like(q: str) -> str:
    return "%" + q.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _search_cond(search: str | None):
    if not search or not search.strip():
        return None
    like = _like(search)
    return or_(func.lower(User.first_name).like(like, escape="\\"), func.lower(User.last_name).like(like, escape="\\"),
               func.lower(func.concat(User.first_name, " ", User.last_name)).like(like, escape="\\"),
               func.lower(User.username).like(like, escape="\\"), func.lower(User.email).like(like, escape="\\"), func.lower(cast(User.id, Text)).like(like, escape="\\"))


def _day_start(d: date) -> datetime:
    return datetime.combine(d, time.min, tzinfo=timezone.utc)


def _page(page: int, page_size: int) -> tuple[int, int]:
    return max(1, page), max(1, min(page_size, 100))


def list_attempts(db: Session, viewer: User, *, exam_key: str, status: str | None = None, section: str | None = None, section_status: str | None = None,
                  search: str | None = None, date_from: date | None = None, date_to: date | None = None, sort: str = "newest", page: int = 1,
                  page_size: int = 25) -> dict:
    if status is not None and status not in STATUSES:
        raise _err(422, "STATUS_INVALID")
    if (section is None) != (section_status is None) or (section is not None and (section not in exam.SECTIONS or section_status not in SECTION_STATUSES)):
        raise _err(422, "SECTION_FILTER_INVALID")
    if sort not in SORTS:
        raise _err(422, "SORT_INVALID")
    vis = Visibility(db, viewer)
    page, page_size = _page(page, page_size)
    if exam_key == VIZU_KEY:
        return _list_vizu(db, vis, status, section, section_status, search, date_from, date_to, sort, page, page_size)
    t = _find_type(db, exam_key)
    if t is None:
        raise _err(404, "EXAM_NOT_FOUND")
    return _list_modelltest(db, vis, t, status, section, section_status, search, date_from, date_to, sort, page, page_size)


def _empty_counts() -> dict:
    return {ST_IN_PROGRESS: 0, ST_SUBMITTED: 0, ST_AWAITING: 0, ST_EVALUATED: 0}


def _list_modelltest(db, vis, t, status, section, section_status, search, date_from, date_to, sort, page, page_size) -> dict:
    A, T, U, S = MockTestAttempt, ModelTest, User, MockAttemptSection
    awaiting = _awaiting_expr()
    base = [T.level_id == t["level_id"], A.status != STATUS_CANCELLED]
    restrict = vis.restrict(A.user_id)
    if restrict is not None:
        base.append(restrict)
    if section is not None:
        base.append(_section_status_cond(section, section_status))
    s_cond = _search_cond(search)
    if s_cond is not None:
        base.append(s_cond)
    if date_from:
        base.append(A.started_at >= _day_start(date_from))
    if date_to:
        base.append(A.started_at < _day_start(date_to) + timedelta(days=1))
    joined = A.__table__.join(T.__table__, A.model_test_id == T.id).join(U.__table__, A.user_id == U.id)
    counts = _empty_counts()
    waiting = awaiting.label("awaiting")
    for attempt_state, is_waiting, n in db.execute(select(A.status, waiting, func.count(A.id)).select_from(joined).where(*base).group_by(A.status, waiting)):
        counts[attempt_status(attempt_state, is_waiting)] += n
    cond = base + ([_status_cond(awaiting, status)] if status else [])
    total = db.scalar(select(func.count(A.id)).select_from(joined).where(*cond)) or 0
    number = (select(A.id.label("id"), func.row_number().over(partition_by=(A.user_id, T.level_id), order_by=(A.started_at, A.id)).label("n"))
              .join(T, A.model_test_id == T.id).where(T.level_id == t["level_id"], A.status != STATUS_CANCELLED).subquery())
    order = {"newest": [A.started_at.desc(), A.id], "oldest": [A.started_at, A.id], "score": [A.total_score.desc().nulls_last(), A.started_at.desc()],
             "name": [func.lower(func.coalesce(U.last_name, U.username)), func.lower(func.coalesce(U.first_name, "")), A.started_at.desc()]}[sort]
    rows = db.execute(select(A, T, U, number.c.n, awaiting.label("awaiting")).join(T, A.model_test_id == T.id).join(U, A.user_id == U.id)
                      .join(number, number.c.id == A.id).where(*cond).order_by(*order).limit(page_size).offset((page - 1) * page_size)).all()
    secs: dict = {}
    if rows:
        for s in db.scalars(select(S).where(S.attempt_id.in_([r[0].id for r in rows]))):
            secs.setdefault(s.attempt_id, {})[s.section_type] = s
    people = _people(db, {s.graded_by for per in secs.values() for s in per.values() if s.graded_by})
    maximum = t["max_section"]
    items = []
    for a, test, user, n, is_waiting in rows:
        per = secs.get(a.id, {})
        items.append({
            "attempt_id": a.id, "kind": t["kind"], "exam_key": t["key"], "exam_name": t["name"], "test_title": test.title, "attempt_number": n,
            "student": _student(user), "started_at": a.started_at, "submitted_at": a.submitted_at, "attempt_status": a.status,
            "status": attempt_status(a.status, is_waiting), "total_score": a.total_score, "max_score": a.max_score, "result_level": _level(a.result_level),
            "sections": {k: {"status": section_state(per.get(k)), "score": per[k].score if k in per else None, "max": maximum,
                             "source": per[k].score_source if k in per else None} for k in exam.SECTIONS},
            "pending_sections": [k for k in exam.SECTIONS if section_state(per.get(k)) == ST_AWAITING],
            "evaluators": sorted({people[s.graded_by] for s in per.values() if s.graded_by in people and s.score_source == "MANUAL"})})
    return {"items": items, "total": total, "page": page, "page_size": page_size, "counts": counts, "exam": {"key": t["key"], "name": t["name"], "kind": t["kind"]}}


def _list_vizu(db, vis, status, section, section_status, search, date_from, date_to, sort, page, page_size) -> dict:
    V, U = VizuMultilevelAttempt, User
    base = []
    restrict = vis.restrict(V.user_id)
    if restrict is not None:
        base.append(restrict)
    if section is not None:
        base.append(_vizu_section_cond(section, section_status))
    s_cond = _search_cond(search)
    if s_cond is not None:
        base.append(s_cond)
    if date_from:
        base.append(V.started_at >= _day_start(date_from))
    if date_to:
        base.append(V.started_at < _day_start(date_to) + timedelta(days=1))
    counts = _empty_counts()
    joined = V.__table__.join(U.__table__, V.user_id == U.id)
    scored, no_content = V.result_score.is_not(None).label("scored"), (V.discarded_reason == "NO_CONTENT").label("no_content")
    for state, is_scored, is_empty, n in db.execute(select(V.status, scored, no_content, func.count(V.id)).select_from(joined).where(*base)
                                                    .group_by(V.status, scored, no_content)):
        counts[vizu_status_of(state, bool(is_scored), bool(is_empty))] += n
    cond = base + ([_vizu_status_cond(status)] if status else [])
    total = db.scalar(select(func.count(V.id)).select_from(joined).where(*cond)) or 0
    order = {"newest": [V.started_at.desc(), V.id], "oldest": [V.started_at, V.id], "score": [V.result_score.desc().nulls_last(), V.started_at.desc()],
             "name": [func.lower(func.coalesce(U.last_name, U.username)), func.lower(func.coalesce(U.first_name, "")), V.started_at.desc()]}[sort]
    rows = db.execute(select(V, U).join(U, V.user_id == U.id).where(*cond).order_by(*order).limit(page_size).offset((page - 1) * page_size)).all()
    items = []
    for v, user in rows:
        sections = _vizu_sections(v)
        items.append({"attempt_id": v.id, "kind": KIND_VIZU, "exam_key": VIZU_KEY, "exam_name": "VIZU-Multilevel · Einstufungstest", "test_title": None,
                      "attempt_number": v.attempt_number, "student": _student(user), "started_at": v.started_at, "submitted_at": v.completed_at,
                      "attempt_status": v.status, "status": vizu_status(v), "total_score": v.result_score, "max_score": VIZU_MAX if v.result_score is not None else None,
                      "result_level": v.overall_level,
                      "sections": {k: {"status": i["status"], "score": i["score"], "max": VIZU_MAX, "source": None} for k, i in sections.items()},
                      "pending_sections": [k for k, i in sections.items() if i["status"] == ST_AWAITING], "evaluators": []})
    return {"items": items, "total": total, "page": page, "page_size": page_size, "counts": counts,
            "exam": {"key": VIZU_KEY, "name": "VIZU-Multilevel · Einstufungstest", "kind": KIND_VIZU}}


def _student(user: User) -> dict:
    return {"id": user.id, "name": display_name(user), "username": user.username, "email": user.email}


def _people(db: Session, ids: set) -> dict:
    """{user id: display name} in one query."""
    if not ids:
        return {}
    return {u.id: display_name(u) for u in db.scalars(select(User).where(User.id.in_(list(ids))))}


# ============================================================
# One attempt ("Profil öffnen")
# ============================================================


def attempt_detail(db: Session, viewer: User, attempt_id: UUID) -> dict:
    vis = Visibility(db, viewer)
    attempt = db.get(MockTestAttempt, attempt_id)
    if attempt is not None:
        test = db.get(ModelTest, attempt.model_test_id)
        t = next((x for x in exam_types(db) if test is not None and x["level_id"] == test.level_id), None)
        if t is None or attempt.status == STATUS_CANCELLED or not vis.allows(attempt.user_id):
            raise _err(404, "ATTEMPT_NOT_FOUND")
        return _modelltest_detail(db, vis, attempt, test, t)
    v = db.get(VizuMultilevelAttempt, attempt_id)
    if v is None or not vis.allows(v.user_id):
        raise _err(404, "ATTEMPT_NOT_FOUND")
    return _vizu_detail(db, vis, v)


def _student_profile(db: Session, vis: Visibility, user: User) -> dict:
    return _student(user) | {"groups": vis.groups_of(db, user.id)}


def _attempt_number(db: Session, attempt: MockTestAttempt, level_id) -> int:
    A, T = MockTestAttempt, ModelTest
    return db.scalar(select(func.count(A.id)).join(T, A.model_test_id == T.id).where(
        A.user_id == attempt.user_id, T.level_id == level_id, A.status != STATUS_CANCELLED,
        or_(A.started_at < attempt.started_at, and_(A.started_at == attempt.started_at, A.id <= attempt.id)))) or 1


def _modelltest_detail(db: Session, vis: Visibility, attempt: MockTestAttempt, test: ModelTest, t: dict) -> dict:
    user = db.get(User, attempt.user_id)
    secs = exam._sections(db, attempt)
    komps = exam._kompetenzen(db, attempt.model_test_id)
    is_goethe = t["kind"] in (KIND_GOETHE, KIND_GOETHE_A2, KIND_GOETHE_B1)
    maximum = t["max_section"]
    summary = exam._summary(db, attempt)
    awaiting = any(section_state(secs.get(k)) == ST_AWAITING for k in exam.SECTIONS)
    rows = speaking_eval.rows_of(db, [secs["SPRECHEN"].id]) if "SPRECHEN" in secs else {}
    people = _people(db, {s.graded_by for s in secs.values() if s.graded_by} | {r.evaluator_id for rr in rows.values() for r in rr if r.evaluator_id})
    sections = []
    for k in exam.SECTIONS:
        s, komp = secs.get(k), komps.get(k)
        item = _section_head(db, k, s, komp, maximum, people)
        if s is not None and komp is not None:
            if k in exam.AUTO_SECTIONS:
                item["teile"] = _auto_teile(db, attempt, s, komp)
            elif k == "SCHREIBEN":
                item["teile"] = _writing_teile(db, attempt, s, komp, item)
            else:
                item.update(_speaking_detail(db, vis, attempt, s, komp, item, rows.get(s.id), people, is_goethe))
        else:
            item["teile"] = []
        sections.append(item)
    total_max = attempt.max_score or (goethe.TOTAL_MAX if is_goethe else exam.TOTAL_MAX)
    return {"kind": t["kind"], "exam": {"key": t["key"], "name": t["name"], "provider": t["provider"], "level": t["level"]},
            "attempt": {"id": attempt.id, "number": _attempt_number(db, attempt, test.level_id), "test_title": test.title, "started_at": attempt.started_at,
                        "submitted_at": attempt.submitted_at, "duration_seconds": attempt.time_spent_seconds, "attempt_status": attempt.status,
                        "status": attempt_status(attempt.status, awaiting), "total_score": attempt.total_score, "max_score": total_max,
                        "percentage": _pct(attempt.total_score, total_max), "result_level": _level(attempt.result_level),
                        "final_score": summary.get("final_score"), "final_max": summary.get("final_max"), "cefr_level": summary.get("cefr_level"),
                        "passed": summary.get("passed"), "pass_points": summary.get("pass_points")},
            "student": _student_profile(db, vis, user), "sections": sections,
            "evaluation": {"status": attempt_status(attempt.status, awaiting), "pending_sections": [x["type"] for x in sections if x["status"] == ST_AWAITING],
                           "evaluators": sorted({x["evaluated_by"]["name"] for x in sections if x["evaluated_by"] and x["evaluated_by"]["kind"] == "PERSON"
                                                 and x["evaluated_by"]["name"]})}}


def _section_head(db: Session, kind: str, s: MockAttemptSection | None, komp, maximum, people: dict) -> dict:
    """The part every section has: status, score / max / percentage / level, where the score comes from, who evaluated, the comment."""
    head = {"type": kind, "title": SECTION_TITLES[kind], "status": section_state(s), "score": s.score if s else None, "max": maximum,
            "percentage": _pct(s.score if s else None, maximum), "level": s.level if s else None, "source": s.score_source if s else None,
            "raw_points": s.raw_points if s else None, "raw_max": s.raw_max if s else None, "feedback": s.feedback if s else None,
            "ai_status": s.ai_status if s else None, "started_at": s.started_at if s else None, "submitted_at": s.submitted_at if s else None,
            "no_key": exam._unscorable(s), "evaluated_by": None, "teile": []}
    if s is not None and s.score is not None:
        if s.score_source == "MANUAL":
            head["evaluated_by"] = {"kind": "PERSON", "name": people.get(s.graded_by), "at": s.graded_at}
        elif s.score_source == "AI":
            latest = exam._latest_ai(db, s.id)
            head["evaluated_by"] = {"kind": "AI", "name": None, "at": latest["created_at"] if latest else None}
        else:
            head["evaluated_by"] = {"kind": "AUTO", "name": None, "at": s.submitted_at}
    return head


def _choice_ids(answer: MockQuestionAnswer | None) -> list[str]:
    if answer is None or not answer.answer_data:
        return []
    try:
        value = json.loads(answer.answer_data)
    except ValueError:
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def _auto_teile(db: Session, attempt: MockTestAttempt, s: MockAttemptSection, komp) -> list[dict]:
    """Lesen / Hören per Teil: every question with the student's answer, the correct answer and the points (a question without an answer key has
    no points — never 0)."""
    teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == komp.id).order_by(Teil.sort_order, Teil.title)))
    questions: dict = {}
    for content, teil_col in ((ReadingContent, ReadingContent.teil_id), (ListeningContent, ListeningContent.teil_id)):
        fk = MockQuestion.reading_content_id if content is ReadingContent else MockQuestion.listening_content_id
        for q, teil_id in db.execute(select(MockQuestion, teil_col).join(content, fk == content.id).join(Teil, teil_col == Teil.id)
                                     .where(Teil.kompetenz_id == komp.id).options(selectinload(MockQuestion.options)).order_by(MockQuestion.sort_order)):
            questions.setdefault(teil_id, []).append(q)
    answers = {a.question_id: a for a in db.scalars(select(MockQuestionAnswer).where(MockQuestionAnswer.attempt_id == attempt.id))}
    closed = s.status != SECTION_OPEN
    out = []
    for teil in teile:
        items, earned, maximum = [], 0, 0
        for q in questions.get(teil.id, []):
            options = sorted(q.options, key=lambda o: o.sort_order)
            keyed = any(o.is_correct for o in options)
            names = {str(o.id): o.option_text for o in options}
            a = answers.get(q.id)
            chosen = _choice_ids(a)
            got = (a.points_earned if a is not None else 0) if keyed and closed else None
            if keyed:
                maximum += q.points
                earned += got or 0
            items.append({"id": q.id, "text": q.question_text, "type": q.question_type, "answered": bool(chosen), "student_answer": [names.get(c, c) for c in chosen],
                          "correct_answer": [o.option_text for o in options if o.is_correct] if keyed else None,
                          "is_correct": (bool(a.is_correct) if a is not None else False) if keyed and closed else None,
                          "points": q.points if keyed else None, "points_earned": got})
        out.append({"key": str(teil.id), "title": teil.title, "points": earned if closed and maximum else None, "max": maximum or None,
                    "percentage": _pct(earned, maximum) if closed else None, "questions": items})
    return out


def _writing_teile(db: Session, attempt: MockTestAttempt, s: MockAttemptSection, komp, head: dict) -> list[dict]:
    """Schreiben per Teil: the task, the student's text and — where the AI scored the Teil — its points / max / explanation. A teacher's old
    per-task score (own scale) is shown next to it, never mixed into the Teil points."""
    teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == komp.id).order_by(Teil.sort_order, Teil.title)))
    tasks = {}
    for task in db.scalars(select(WritingTask).where(WritingTask.teil_id.in_([x.id for x in teile]))) if teile else []:
        tasks.setdefault(task.teil_id, []).append(task)
    subs = {w.writing_task_id: w for w in db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == attempt.id))}
    ev = exam.evaluation_of(db, s, "SCHREIBEN", "staff") if s.status != SECTION_OPEN else None
    by_key = {str(x.get("teil")): x for x in (ev or {}).get("teile") or [] if isinstance(x, dict)}
    out = []
    for teil in teile:
        key = scoring.schreiben_teil_key(teil.title)
        mine = tasks.get(teil.id, [])
        texts = [subs[x.id] for x in mine if x.id in subs]
        ai = by_key.get(key) if key else None
        out.append({"key": key or str(teil.id), "title": teil.title, "task": "\n".join(x.task_text for x in mine) or None,
                    "word_limit": mine[0].word_limit if mine else None, "answer": "\n".join(w.answer_text for w in texts) if texts else None,
                    "word_count": sum(w.word_count for w in texts) if texts else None, "answered": any((w.answer_text or "").strip() for w in texts),
                    "score": ai.get("score") if ai else None, "max": ai.get("max") if ai else (scoring.SCHREIBEN_TEIL_MAX.get(key) if key else None),
                    "percentage": _pct(ai.get("score"), ai.get("max")) if ai else None, "explanation": (ai or {}).get("explanation") or None,
                    "criteria": (ai or {}).get("criteria") or [], "mistakes": (ai or {}).get("mistakes") or [],
                    "teacher_score": next((w.teacher_score for w in texts if w.teacher_score is not None), None),
                    "teacher_feedback": next((w.teacher_feedback for w in texts if w.teacher_feedback), None)})
    head["evaluation"] = ev
    return out


def _speaking_detail(db, vis, attempt, s, komp, head, rows, people, is_goethe) -> dict:
    """Sprechen per Teil: the task, the recording (streamed through the scoped endpoint), the transcript, the Teil points with their maximum
    (teacher / Super Admin rows, else the AI's Teil result of the same scheme), the comment, who evaluated. Also the evaluation state."""
    teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == komp.id).order_by(Teil.sort_order, Teil.title)))
    tasks = {}
    for task in db.scalars(select(SpeakingTask).where(SpeakingTask.teil_id.in_([x.id for x in teile]))) if teile else []:
        tasks.setdefault(task.teil_id, []).append(task)
    subs = {r.speaking_task_id: r for r in db.scalars(select(MockSpeakingSubmission).where(MockSpeakingSubmission.attempt_id == attempt.id))}
    closed = s.status != SECTION_OPEN
    ev = exam.evaluation_of(db, s, "SPRECHEN", "staff") if closed else None
    manual = bool(ev and ev.get("score_source") == "MANUAL")
    scheme = scoring.SPRECHEN_SCHEME if manual or (ev and ev.get("scheme") == scoring.SPRECHEN_SCHEME) else None
    by_key = {str(x.get("teil")): x for x in (ev or {}).get("teile") or [] if isinstance(x, dict)} if scheme else {}
    row_of = {r.teil_key: r for r in rows or []}
    out, recorded = [], 0
    for teil in teile:
        key = None if is_goethe else scoring.sprechen_teil_key(teil.title)
        mine = tasks.get(teil.id, [])
        sub = next((subs[x.id] for x in mine if x.id in subs), None)
        recorded += sub is not None
        got = by_key.get(key) if key else None
        out.append({"key": key or str(teil.id), "title": teil.title, "task": "\n".join(x.task_text for x in mine) or None,
                    "recording": {"submission_id": sub.id, "submitted_at": sub.submitted_at} if sub else None,
                    "transcript": (sub.transcript if sub else None) or None,
                    "score": got.get("score") if got else None, "max": got.get("max") if got else (scoring.SPRECHEN_TEIL_MAX.get(key) if key else None),
                    "percentage": _pct(got.get("score"), got.get("max")) if got else None, "feedback": (got or {}).get("explanation") or None,
                    "evaluated_by": ({"kind": "PERSON", "name": people.get(row_of[key].evaluator_id), "role": row_of[key].evaluator_role, "at": row_of[key].evaluated_at}
                                     if got and manual and key in row_of else {"kind": "AI", "name": None, "at": (head["evaluated_by"] or {}).get("at")} if got else None),
                    "answered": sub is not None})
    legacy = (ev or {}).get("teile") if ev and not scheme else None
    blocked = _evaluate_block(db, vis, attempt, s, rows, is_goethe)
    scored_without_scheme = s.score is not None and not is_goethe and scheme is None
    head["evaluation"] = ev
    return {"teile": out, "scheme": scheme, "legacy_teile": legacy, "recordings": recorded,
            "needs_teil_review": bool(scored_without_scheme and recorded), "can_evaluate": blocked is None, "evaluate_blocked": blocked,
            # the official raw → 0–75 table (raw 0, 0.5 … 21): the evaluation form previews the result with it, the server converts again
            "conversion_table": None if is_goethe else list(exam.get_settings(db)["sprechen_table"]),
            "history": exam._history(db, s.id)}


def _evaluate_block(db: Session, vis: Visibility, attempt: MockTestAttempt, s: MockAttemptSection, rows, is_goethe: bool) -> str | None:
    """Why the viewer cannot evaluate this Sprechen section (None = they can): the same rules multilevel_speaking_eval.evaluate enforces."""
    if is_goethe:
        return "GOETHE_A1"
    if s.status == SECTION_OPEN:
        return "NOT_CLOSED"
    if vis.viewer.role != UserRole.SUPER_ADMIN and s.override_score is not None:
        own = s.graded_by == vis.viewer.id and all(r.evaluator_id == vis.viewer.id for r in rows or [])
        if not own:
            return "OTHER_EVALUATOR"
    return None


def _vizu_detail(db: Session, vis: Visibility, v: VizuMultilevelAttempt) -> dict:
    """The level check: section results only (its Aufgaben are graded in the Schreiben / Sprechen pages of the Teacher Panel)."""
    user = db.get(User, v.user_id)
    info = _vizu_sections(v)
    extra = {"LESEN": {"correct": v.lesen_correct, "wrong": v.lesen_wrong, "unanswered": v.lesen_unanswered, "submitted_at": v.lesen_submitted_at},
             "HOEREN": {"correct": v.hoeren_correct, "wrong": v.hoeren_wrong, "unanswered": v.hoeren_unanswered, "submitted_at": v.hoeren_submitted_at},
             "SCHREIBEN": {"feedback": v.schreiben_feedback, "submitted_at": v.schreiben_submitted_at, "review_path": "/teacher/schreiben"},
             "SPRECHEN": {"feedback": v.sprechen_feedback, "submitted_at": v.sprechen_submitted_at, "review_path": "/teacher/sprechen"}}
    sections = [{"type": k, "title": SECTION_TITLES[k], "status": info[k]["status"], "score": info[k]["score"], "max": VIZU_MAX,
                 "percentage": _pct(info[k]["score"], VIZU_MAX), "level": info[k]["level"], "source": "MANUAL" if k in exam.GRADED_SECTIONS else "AUTO",
                 "raw_points": None, "raw_max": None, "feedback": extra[k].get("feedback"), "ai_status": None, "started_at": None,
                 "submitted_at": extra[k]["submitted_at"], "no_key": False, "evaluated_by": None, "teile": [], "details": extra[k]} for k in exam.SECTIONS]
    status = vizu_status(v)
    return {"kind": KIND_VIZU, "exam": {"key": VIZU_KEY, "name": "VIZU-Multilevel · Einstufungstest", "provider": "VIZU", "level": "A1–C1"},
            "attempt": {"id": v.id, "number": v.attempt_number, "test_title": None, "started_at": v.started_at, "submitted_at": v.completed_at,
                        "duration_seconds": None, "attempt_status": v.status, "status": status, "total_score": v.result_score,
                        "max_score": VIZU_MAX, "percentage": _pct(v.result_score, VIZU_MAX), "result_level": v.overall_level,
                        "final_score": None, "final_max": None, "cefr_level": v.overall_level, "passed": None, "pass_points": None},
            "student": _student_profile(db, vis, user), "sections": sections,
            "evaluation": {"status": status, "pending_sections": [x["type"] for x in sections if x["status"] == ST_AWAITING], "evaluators": []}}


# ============================================================
# Evaluate Sprechen / recordings
# ============================================================


def evaluate_speaking(db: Session, viewer: User, attempt_id: UUID, points, feedback, teil_feedback, ip: str | None) -> dict:
    """A teacher (scope) or the Super Admin scores the Sprechen section Teil by Teil (multilevel_speaking_eval.evaluate does the checks and the
    writing); the answer is the stored result and the refreshed profile."""
    vis = Visibility(db, viewer)
    attempt = db.get(MockTestAttempt, attempt_id)
    if attempt is None or not vis.allows(attempt.user_id):
        raise _err(404, "ATTEMPT_NOT_FOUND")
    result = speaking_eval.evaluate(db, viewer, attempt_id, points, feedback, teil_feedback, ip)
    return {"result": result, "attempt": attempt_detail(db, viewer, attempt_id)}


def recording(db: Session, viewer: User, submission_id: UUID):
    """(path, media type) of a Sprechen recording — only of an attempt the viewer may see, otherwise the same 404 as a missing file."""
    vis = Visibility(db, viewer)
    owner = db.scalar(select(MockTestAttempt.user_id).join(MockSpeakingSubmission, MockSpeakingSubmission.attempt_id == MockTestAttempt.id)
                      .where(MockSpeakingSubmission.id == submission_id))
    if owner is None or not vis.allows(owner):
        raise _err(404, "RECORDING_NOT_FOUND")
    return exam.recording_file(db, viewer, submission_id, staff=True)
