"""Group video-course access (owner 2026-12-09: "guruhlarda belgilangan daraja video kurslari barcha o'quvchilar uchun ochilsin, odatiy muddatga").

* The level a group is set to (`study_groups.level`) opens its video-course lessons for every ACTIVE student member of the group for the level's
  normal access term: `course_packages.duration_days` of the single-level package (Admin -> Angebote; A1 30 days, A2 30, B1 60 ...), counted from the
  day the student joins (or from the first save of the group for members who were already there).
* One row per (group, student, level) in `study_group_level_access`, written once and never extended: re-joining or saving the group again does not renew it.
* The row only records the window. The access itself (`vizu_pay.access.group_levels`) also needs the student's membership to be ACTIVE (a student who
  leaves or is removed loses it), the group to be ACTIVE (paused / archived / blocked closes it, active again reopens the rest of the window) and the group to
  still have that level. A level that is not released yet ("Tez orada") grants nothing, and neither does a Multilevel group (linked to a Modelltest level).
* It creates no order and no payment; it never touches `owned_levels` (purchase rules, "already owned" checks, VC discounts), only the lesson gate and the
  course card (`access_until`, `owned`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.group_level_access import StudyGroupLevelAccess
from app.models.study_group import GROUP_ACTIVE, MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember
from app.services.lms.structure import LEVEL_LESSON_COUNTS
from app.services.vizu_pay import offers
from app.services.vizu_pay.purchases import add_calendar_months


def _now() -> datetime:
    return datetime.now(timezone.utc)


def term_end(level: str, start: datetime) -> datetime | None:
    """End of the usual access term of a level that starts at `start`; None when the level has no configured term."""
    try:
        days = offers.duration_days(level)
        if days > 0:
            return start + timedelta(days=days)
        return add_calendar_months(start, offers.access_duration_months(level))
    except (ValueError, KeyError):
        return None


def grantable(group: StudyGroup) -> bool:
    """Only a plain level group: a Multilevel group (`mock_exam_level_id`, Modelltest preparation B1-C1) keeps a placeholder `level` and its students are not given a video course."""
    return (group.status == GROUP_ACTIVE and group.mock_exam_level_id is None and group.level in LEVEL_LESSON_COUNTS
            and bool(offers.level_available(group.level)))


def grant_member(db: Session, group: StudyGroup, user_id: UUID, at: datetime | None = None) -> bool:
    """Open the group's level for one student unless it was opened before. True when a new window was written. Does not commit."""
    if not grantable(group):
        return False
    start = at or _now()
    end = term_end(group.level, start)
    if end is None:
        return False
    result = db.execute(pg_insert(StudyGroupLevelAccess).values(group_id=group.id, user_id=user_id, level=group.level, starts_at=start, ends_at=end)
                        .on_conflict_do_nothing(constraint="uq_study_group_level_access").returning(StudyGroupLevelAccess.id))
    return result.first() is not None


def grant_group(db: Session, group: StudyGroup, at: datetime | None = None) -> int:
    """Open the group's level for every active student member that has no window yet (a save of the group, a level change). Does not commit."""
    if not grantable(group):
        return 0
    ids = list(db.scalars(select(StudyGroupMember.user_id).where(StudyGroupMember.group_id == group.id, StudyGroupMember.role == MEMBER_STUDENT,
                                                                 StudyGroupMember.status == MEMBER_ACTIVE)))
    return sum(1 for user_id in ids if grant_member(db, group, user_id, at))
