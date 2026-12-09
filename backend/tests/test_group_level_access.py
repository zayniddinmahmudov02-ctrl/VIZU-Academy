"""Group video-course access (services/study_groups/level_access.py, vizu_pay.access.group_levels, scripts/group_level_access.py).

The level a group is set to opens for its ACTIVE student members for the level's usual term; leaving, pausing, expiry or a level change closes it; nothing
is extended or paid. Against PostgreSQL (VIZU_WB_TEST_DB_URL, migrated to a6c3e9f2b8d1)."""

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
LEVEL = "B1"  # released, term 60 days, the first lesson of a course is the free one


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestGroupLevelAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module

        cls.Session = sessionmaker(bind=create_engine(DB_URL), expire_on_commit=False)
        cls.tag = uuid.uuid4().hex[:6]
        cls.user_ids: list = []
        cls.group_ids: list = []
        with cls.Session() as db:
            lang = Language(code="gl", locale=f"gl-{cls.tag}", name=f"gltest-{cls.tag}", is_active=True)
            db.add(lang)
            db.flush()
            course = Course(language_id=lang.id, level=LEVEL, title=f"GL {cls.tag}", order_index=0, is_active=True)
            db.add(course)
            db.flush()
            module = Module(course_id=course.id, number=1, title="m", order_index=0, is_active=True)
            db.add(module)
            db.flush()
            lessons = [Lesson(module_id=module.id, number=n, title=f"L{n}", duration=1, is_free=False, is_published=True) for n in (1, 2)]
            db.add_all(lessons)
            db.commit()
            cls.language_id, cls.course_id, cls.module_id = lang.id, course.id, module.id
            cls.lesson_ids = [lesson.id for lesson in lessons]
            cls.paid_lesson_id = lessons[1].id  # the first lesson is free, the second needs access
        with cls.Session() as db:
            cls.teacher_id = cls._make_user(db, "TEACHER")
            db.commit()

    @classmethod
    def _make_user(cls, db, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        user = User(email=f"gl-{tag}@vizu-statistics.org.uz", username=f"gl_{tag}", password_hash="x", is_active=True, is_verified=True,
                    is_superuser=False, role=role, is_banned=False, preferred_language="uz")
        db.add(user)
        db.flush()
        cls.user_ids.append(user.id)
        return user.id

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.study_group import StudyGroup
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(StudyGroup).where(StudyGroup.id.in_(cls.group_ids)))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in cls.user_ids])))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.execute(delete(Lesson).where(Lesson.id.in_(cls.lesson_ids)))
            db.execute(delete(Module).where(Module.id == cls.module_id))
            db.execute(delete(Course).where(Course.id == cls.course_id))
            db.execute(delete(Language).where(Language.id == cls.language_id))
            db.commit()

    def setUp(self):
        self.db = self.Session()

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    # ------------------------------------------------------------ helpers
    def _student(self):
        from app.models.user import User

        user_id = self._make_user(self.db)
        self.db.commit()
        return self.db.get(User, user_id)

    def _group(self, level=LEVEL):
        from app.models.user import User
        from app.services.study_groups import groups

        teacher = self.db.get(User, self.teacher_id)
        summary, code = groups.create(self.db, teacher, {"name": f"GL {uuid.uuid4().hex[:5]}", "level": level, "course_ids": []})
        self.group_ids.append(summary["id"])
        return summary["id"], code

    def _join(self, user, code):
        from app.services.study_groups import groups

        groups.join(self.db, user, code, "10.1.1.1")
        self.db.commit()

    def _lesson(self):
        from app.models.lesson import Lesson

        return self.db.get(Lesson, self.paid_lesson_id)

    def _can_open(self, user) -> bool:
        from app.services.vizu_pay.access import can_access_lesson

        self.db.expire_all()
        self.db.info.clear()  # the access helpers cache per session
        return bool(can_access_lesson(user, self._lesson()))

    def _window(self, group_id, user_id):
        from sqlalchemy import select

        from app.models.group_level_access import StudyGroupLevelAccess

        return self.db.scalar(select(StudyGroupLevelAccess).where(StudyGroupLevelAccess.group_id == group_id, StudyGroupLevelAccess.user_id == user_id))

    def _set(self, model, pk, **values):
        row = self.db.get(model, pk)
        for key, value in values.items():
            setattr(row, key, value)
        self.db.commit()

    # ------------------------------------------------------------ tests
    def test_joining_opens_the_groups_level_for_the_usual_term(self):
        from app.services.vizu_pay import offers

        student, outsider = self._student(), self._student()
        group_id, code = self._group()
        self.assertFalse(self._can_open(student), "no access before joining")
        self._join(student, code)
        self.assertTrue(self._can_open(student))
        self.assertFalse(self._can_open(outsider), "a student outside the group gets nothing")
        window = self._window(group_id, student.id)
        self.assertEqual(window.level, LEVEL)
        self.assertEqual(window.ends_at - window.starts_at, timedelta(days=offers.duration_days(LEVEL)))
        self.assertLess(abs((window.starts_at - datetime.now(timezone.utc)).total_seconds()), 120)

    def test_other_levels_stay_closed(self):
        from app.services.vizu_pay.access import group_level_windows

        student = self._student()
        _, code = self._group()
        self._join(student, code)
        self.db.info.clear()
        self.assertEqual(set(group_level_windows(student)), {LEVEL})

    def test_leaving_or_removal_closes_and_rejoining_does_not_renew(self):
        from app.models.study_group import MEMBER_REMOVED, StudyGroupMember
        from app.services.study_groups import groups

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        first = self._window(group_id, student.id)
        ends = first.ends_at
        groups.leave(self.db, student, group_id)
        self.db.commit()
        self.assertFalse(self._can_open(student))
        self._join(student, code)  # back in: the same window, not a new term
        self.assertTrue(self._can_open(student))
        self.assertEqual(self._window(group_id, student.id).ends_at, ends)
        from sqlalchemy import select

        member = self.db.scalar(select(StudyGroupMember).where(StudyGroupMember.group_id == group_id, StudyGroupMember.user_id == student.id))
        self._set(StudyGroupMember, member.id, status=MEMBER_REMOVED)
        self.assertFalse(self._can_open(student))

    def test_pausing_closes_and_activating_reopens_the_rest_of_the_window(self):
        from app.models.study_group import GROUP_ACTIVE, GROUP_ARCHIVED, GROUP_BLOCKED, GROUP_PAUSED, StudyGroup

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        for status in (GROUP_PAUSED, GROUP_ARCHIVED, GROUP_BLOCKED):
            self._set(StudyGroup, group_id, status=status)
            self.assertFalse(self._can_open(student), status)
        self._set(StudyGroup, group_id, status=GROUP_ACTIVE)
        self.assertTrue(self._can_open(student))

    def _drop_level(self, provider_id):
        from sqlalchemy import delete

        from app.models.certification_provider import CertificationProvider
        from app.models.study_group import StudyGroup

        with self.Session() as db:  # groups first (their link is ON DELETE SET NULL, but the test groups are removed at the end anyway)
            db.execute(delete(StudyGroup).where(StudyGroup.id.in_(self.group_ids)))
            db.execute(delete(CertificationProvider).where(CertificationProvider.id == provider_id))
            db.commit()
        self.group_ids.clear()
    def test_a_multilevel_group_grants_no_video_course(self):
        """A group linked to a Modelltest level (`mock_exam_level_id`) keeps a placeholder level: its students get no video course, and linking a group closes it."""
        from sqlalchemy import func, select

        from app.models.group_level_access import StudyGroupLevelAccess
        from app.models.mock_exam_level import MockExamLevel
        from app.models.study_group import StudyGroup

        from app.models.certification_provider import CertificationProvider

        provider = CertificationProvider(name=f"GL {self.tag}", code=f"GL{uuid.uuid4().hex[:6]}", is_active=True)
        self.db.add(provider)
        self.db.flush()
        level_row = MockExamLevel(provider_id=provider.id, level="B1–C1", title=f"GL level {uuid.uuid4().hex[:6]}", is_active=True)
        self.db.add(level_row)
        self.db.commit()
        self.addCleanup(self._drop_level, provider.id)
        plain_student, linked_student = self._student(), self._student()
        group_id, code = self._group()
        self._join(plain_student, code)
        self.assertTrue(self._can_open(plain_student))
        self._set(StudyGroup, group_id, mock_exam_level_id=level_row.id)  # linked later: the open window closes
        self.assertFalse(self._can_open(plain_student))
        other_id, other_code = self._group()
        self._set(StudyGroup, other_id, mock_exam_level_id=level_row.id)
        self._join(linked_student, other_code)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(StudyGroupLevelAccess).where(StudyGroupLevelAccess.group_id == other_id)), 0)
        self.assertFalse(self._can_open(linked_student))

    def test_an_expired_window_closes_and_is_not_renewed_by_saving_the_group(self):
        from app.models.group_level_access import StudyGroupLevelAccess
        from app.models.user import User
        from app.services.study_groups import groups

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        window = self._window(group_id, student.id)
        now = datetime.now(timezone.utc)
        self._set(StudyGroupLevelAccess, window.id, starts_at=now - timedelta(days=70), ends_at=now - timedelta(days=10))
        self.assertFalse(self._can_open(student))
        groups.update(self.db, self.db.get(User, self.teacher_id), group_id, {"description": "saved again"})  # a save grants only members WITHOUT a window
        self.assertFalse(self._can_open(student))
        self.assertEqual(self._window(group_id, student.id).ends_at, now - timedelta(days=10))

    def test_a_level_change_moves_the_access_to_the_new_level(self):
        from app.models.user import User
        from app.services.study_groups import groups
        from app.services.vizu_pay.access import group_level_windows

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        groups.update(self.db, self.db.get(User, self.teacher_id), group_id, {"level": "A2"})
        self.db.info.clear()
        self.assertFalse(self._can_open(student), "the old level (B1) closes")
        self.db.info.clear()
        self.assertEqual(set(group_level_windows(student)), {"A2"}, "the new level opens for the members of the group")

    def test_a_level_that_is_not_released_grants_nothing(self):
        from sqlalchemy import func, select

        from app.models.group_level_access import StudyGroupLevelAccess

        student = self._student()
        group_id, code = self._group(level="C1")  # "Tez orada"
        self._join(student, code)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(StudyGroupLevelAccess).where(StudyGroupLevelAccess.group_id == group_id)), 0)

    def test_the_teacher_gets_no_student_window_and_purchase_rules_are_untouched(self):
        from sqlalchemy import func, select

        from app.models.group_level_access import StudyGroupLevelAccess
        from app.services.lms import progress
        from app.services.vizu_pay.access import owned_levels

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        windows = self.db.scalar(select(func.count()).select_from(StudyGroupLevelAccess).where(StudyGroupLevelAccess.group_id == group_id))
        self.assertEqual(windows, 1, "only the student, never the teacher")
        self.db.info.clear()
        self.assertNotIn(LEVEL, owned_levels(student), "no order is created: checkout / VC rules still see the level as not owned")
        self.db.info.clear()
        sale = progress.level_sale(student, LEVEL)
        self.assertTrue(sale["owned"])
        self.assertEqual(sale["access_until"], self._window(group_id, student.id).ends_at)

    def test_the_grant_is_idempotent(self):
        from app.models.study_group import StudyGroup
        from app.services.study_groups import level_access

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        group = self.db.get(StudyGroup, group_id)
        before = self._window(group_id, student.id).ends_at
        self.assertFalse(level_access.grant_member(self.db, group, student.id, datetime.now(timezone.utc) + timedelta(days=30)))
        self.assertEqual(level_access.grant_group(self.db, group), 0)
        self.db.commit()
        self.assertEqual(self._window(group_id, student.id).ends_at, before)

    def test_backfill_script_plans_applies_once_and_checks_the_plan_id(self):
        import tempfile
        from pathlib import Path

        from sqlalchemy import delete

        from app.models.group_level_access import StudyGroupLevelAccess
        from app.scripts import group_level_access as script

        student = self._student()
        group_id, code = self._group()
        self._join(student, code)
        self.db.execute(delete(StudyGroupLevelAccess).where(StudyGroupLevelAccess.group_id == group_id))  # a member from before the feature
        self.db.commit()
        plan = script.build_plan(self.db)
        mine = next(g for g in plan["groups"] if g["group_id"] == str(group_id))
        self.assertEqual((mine["students"], mine["to_open"]), (1, 1))
        self.assertEqual(mine["user_ids"], [str(student.id)])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                script.apply_plan(self.db, "not-the-id", Path(tmp))
            self.assertIsNone(self._window(group_id, student.id))
            before_other_groups = plan["rows"] - 1
            result = script.apply_plan(self.db, plan["plan_id"], Path(tmp))
            self.assertEqual(result["opened"], plan["rows"])
            self.assertTrue(Path(result["backup"]).exists())
            self.assertGreaterEqual(before_other_groups, 0)
        self.assertTrue(self._can_open(student))
        again = script.build_plan(self.db)
        self.assertNotIn(str(group_id), [g["group_id"] for g in again["groups"] if g["to_open"]])


class TestStaticRules(unittest.TestCase):
    def test_term_end_uses_the_package_term(self):
        from datetime import datetime, timezone

        from app.services.study_groups import level_access

        start = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
        end = level_access.term_end("A1", start)
        self.assertIsNotNone(end)
        self.assertGreater(end, start)

    def test_unknown_level_has_no_term(self):
        from datetime import datetime, timezone

        from app.services.study_groups import level_access

        self.assertIsNone(level_access.term_end("Z9", datetime.now(timezone.utc)))


if __name__ == "__main__":
    unittest.main()
