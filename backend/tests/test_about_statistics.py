"""Public results (services/about_statistics.py + /public/statistics/about + /admin/public-statistics).

Counting rules are tested against PostgreSQL (VIZU_WB_TEST_DB_URL): numbers are compared with the values before the fixture rows (other data in the
shared test database does not matter), the video-course rule is isolated by patching the lesson ids to fixture lessons."""

import os
import unittest
import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


def _naive_utc(delta: timedelta = timedelta()):
    return (datetime.now(timezone.utc) + delta).replace(tzinfo=None)


class TestStaticRules(unittest.TestCase):
    def test_every_metric_has_a_definition_with_tables(self):
        from app.services import about_statistics as stats

        for key in stats.HEADLINE_KEYS + stats.OPTIONAL_KEYS:
            self.assertIn(key, stats.DEFINITIONS)
            self.assertTrue(stats.DEFINITIONS[key]["rule"] and stats.DEFINITIONS[key]["tables"] and stats.DEFINITIONS[key]["label"])

    def test_period_validation(self):
        from app.services import about_statistics as stats

        self.assertEqual(stats._clean_period(30), 30)
        for bad in (0, -1, 366, "30", True, None, 1.5):
            with self.assertRaises(ValueError):
                stats._clean_period(bad)

    def test_freshness(self):
        from app.services import about_statistics as stats

        now = datetime.now(timezone.utc)
        fresh = {"generated_at": (now - timedelta(seconds=10)).isoformat(), "activity_period_days": 30}
        self.assertTrue(stats._fresh(fresh, now, 30))
        self.assertFalse(stats._fresh(fresh, now, 14))  # another period: recompute
        stale = {"generated_at": (now - timedelta(hours=1)).isoformat(), "activity_period_days": 30}
        self.assertFalse(stats._fresh(stale, now, 30))
        self.assertFalse(stats._fresh({}, now, 30))
        self.assertFalse(stats._fresh({"generated_at": "garbage"}, now, 30))
        future = {"generated_at": (now + timedelta(hours=1)).isoformat(), "activity_period_days": 30}
        self.assertFalse(stats._fresh(future, now, 30))


class TestRoutes(unittest.TestCase):
    def setUp(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from app.main import app

        self.client = TestClient(app)

    def test_admin_endpoints_need_a_login(self):
        self.assertEqual(self.client.get("/api/v1/admin/public-statistics").status_code, 401)
        self.assertEqual(self.client.put("/api/v1/admin/public-statistics/settings", json={"activity_period_days": 7}).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/admin/public-statistics/refresh").status_code, 401)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestAboutStatistics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        cls.tag = uuid.uuid4().hex[:8]
        cls.user_ids: list = []
        cls.lesson_ids: list = []
        cls.word_ids: list = []
        cls.lesson_number = 0
        from app.models.course import Course
        from app.models.language import Language
        from app.models.module import Module

        with cls.Session() as db:  # one real course chain (committed) for the fixture lessons
            lang = Language(code="as", locale=f"as-{cls.tag}", name=f"astest-{cls.tag}", is_active=True)
            db.add(lang)
            db.flush()
            course = Course(language_id=lang.id, level="A1", title=f"AS {cls.tag}", order_index=0, is_active=True)
            db.add(course)
            db.flush()
            module = Module(course_id=course.id, number=1, title="m", order_index=0, is_active=True)
            db.add(module)
            db.commit()
            cls.language_id, cls.course_id, cls.module_id = lang.id, course.id, module.id

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.user import User
        from app.models.vocabulary import Vocabulary

        with cls.Session() as db:
            # users first: their enrollments, courses, certificates, attempts, progress and word rows cascade
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in cls.user_ids])))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.execute(delete(Vocabulary).where(Vocabulary.id.in_(cls.word_ids)))
            db.execute(delete(Lesson).where(Lesson.id.in_(cls.lesson_ids)))
            db.execute(delete(Module).where(Module.id == cls.module_id))
            db.execute(delete(Course).where(Course.id == cls.course_id))
            db.execute(delete(Language).where(Language.id == cls.language_id))
            db.commit()
        cls.engine.dispose()

    def setUp(self):
        self.db = self.Session()

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def _user(self, role="STUDENT", domain="vizu-statistics.org.uz", **extra):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"as-{tag}@{domain}", username=f"as_{tag}", password_hash="x", is_active=extra.pop("is_active", True), is_verified=True,
                 is_superuser=False, role=role, is_banned=extra.pop("is_banned", False), preferred_language="uz", **extra)
        self.db.add(u)
        self.db.flush()
        self.user_ids.append(u.id)
        return u


    # ------------------------------------------------------------ active students
    def test_active_students(self):
        from app.models.student_progress import StudentProgress
        from app.services import about_statistics as stats

        now = datetime.now(timezone.utc)
        before30, before90 = stats.active_students(self.db, now, 30), stats.active_students(self.db, now, 90)
        self._user(last_login=_naive_utc(timedelta(days=-5)))
        by_progress = self._user()  # never logged in, but studied (updated_at = now)
        lesson = self._lesson()
        progress = StudentProgress(user_id=by_progress.id, lesson_id=lesson.id)
        self.db.add(progress)
        both = self._user(last_login=_naive_utc(timedelta(days=-1)))  # login AND progress: still ONE student
        both_progress = StudentProgress(user_id=both.id, lesson_id=lesson.id)
        self.db.add(both_progress)
        self._user(last_login=_naive_utc(timedelta(days=-60)))
        self._user()  # never active
        self._user(last_login=_naive_utc(timedelta(days=-2)), is_banned=True)
        self._user(last_login=_naive_utc(timedelta(days=-2)), is_active=False)  # deactivated = deleted / blocked
        self._user(last_login=_naive_utc(timedelta(days=-2)), suspended_until=_naive_utc(timedelta(days=3)))
        self._user(last_login=_naive_utc(timedelta(days=-2)), role="TEACHER")
        self._user(last_login=_naive_utc(timedelta(days=-2)), role="SUPER_ADMIN")
        self._user(last_login=_naive_utc(timedelta(days=-2)), domain="example.com")  # test account
        self._user(last_login=_naive_utc(timedelta(days=-2)), suspended_until=_naive_utc(timedelta(days=-1)))  # suspension is over
        self.db.commit()
        self.assertEqual(stats.active_students(self.db, now, 30), before30 + 4)  # recent, by_progress, both, over
        self.assertEqual(stats.active_students(self.db, now, 90), before90 + 5)  # + old

    # ------------------------------------------------------------ video courses
    def _lesson(self, published=True):
        from app.models.lesson import Lesson

        self.__class__.lesson_number += 1
        lesson = Lesson(module_id=self.module_id, number=self.lesson_number, title="L", duration=1, is_free=False, is_published=published)
        self.db.add(lesson)
        self.db.flush()
        self.lesson_ids.append(lesson.id)
        return lesson
    def _complete(self, user, lessons, done=True):
        from app.models.student_progress import StudentProgress

        rows = [StudentProgress(user_id=user.id, lesson_id=lesson.id, lesson_completed=done) for lesson in lessons]
        self.db.add_all(rows)
        self.db.flush()

    def test_video_course_completers_are_unique_students(self):
        from app.services import about_statistics as stats

        a1 = [self._lesson(), self._lesson()]
        a2 = [self._lesson()]
        both_levels = self._user()
        self._complete(both_levels, a1 + a2)  # finished two courses: ONE student
        only_a2 = self._user()
        self._complete(only_a2, a2)
        partial = self._user()
        self._complete(partial, a1[:1])  # one of two lessons
        not_done = self._user()
        self._complete(not_done, a1, done=False)  # rows exist, nothing completed
        teacher = self._user(role="TEACHER")
        self._complete(teacher, a1)
        test_account = self._user(domain="example.org")
        self._complete(test_account, a1)
        self.db.commit()
        self.assertEqual(stats.video_course_completers(self.db, {"A1": [x.id for x in a1], "A2": [x.id for x in a2]}), 2)
        self.assertEqual(stats.video_course_completers(self.db, {}), 0)  # no course with published lessons: zero, not an error

    def test_unpublished_lessons_do_not_make_a_course_incomplete(self):
        """The completion rule only looks at the PUBLISHED lessons of a course (`_level_lesson_ids` is built from them)."""
        from app.services import about_statistics as stats

        lessons = [self._lesson(), self._lesson(published=False)]
        student = self._user()
        self._complete(student, lessons[:1])
        self.db.commit()
        self.assertEqual(stats.video_course_completers(self.db, {"A1": [lessons[0].id]}), 1)
        self.assertEqual(stats.video_course_completers(self.db, {"A1": [x.id for x in lessons]}), 0)

    # ------------------------------------------------------------ online courses
    def _course(self, teacher, approval="APPROVED", status="LAUFEND", end_date=None, archived=False):
        from app.models.teacher_market import COURSE_FREE, TeacherCourse

        course = TeacherCourse(teacher_id=teacher.id, title=f"as-{self.tag}", level="A1", course_type=COURSE_FREE, price=0, status=status,
                               approval_status=approval, end_date=end_date, archived_at=datetime.now(timezone.utc) if archived else None)
        self.db.add(course)
        self.db.flush()
        return course

    def _enroll(self, course, student, status="ACTIVE", activated=timedelta(days=-1), ended=None):
        from app.models.teacher_market import TeacherCourseEnrollment

        now = datetime.now(timezone.utc)
        row = TeacherCourseEnrollment(course_id=course.id, student_id=student.id, status=status, source="free",
                                      activated_at=now + activated if activated is not None else None, ended_at=now + ended if ended is not None else None)
        self.db.add(row)
        self.db.flush()
        return row

    def test_active_online_students(self):
        from app.services import about_statistics as stats

        now = datetime.now(timezone.utc)
        before = stats.active_online_students(self.db, now)
        teacher = self._user(role="TEACHER")
        live = self._course(teacher)
        second = self._course(teacher)
        # counted: 1 student in two courses = one student; a second student in one course
        twice = self._user()
        self._enroll(live, twice)
        self._enroll(second, twice)
        self._enroll(live, self._user())
        # not counted
        for status in ("PENDING_PAYMENT", "CANCELLED", "REJECTED", "REFUNDED", "COMPLETED"):
            self._enroll(live, self._user(), status=status, ended=timedelta(hours=-1) if status != "PENDING_PAYMENT" else None, activated=None if status == "PENDING_PAYMENT" else timedelta(days=-1))
        self._enroll(live, self._user(), ended=timedelta(hours=-1))  # ACTIVE but already ended
        self._enroll(live, self._user(), activated=timedelta(days=2))  # not activated yet
        self._enroll(live, self._user(), activated=None)  # no activation date
        self._enroll(self._course(teacher, approval="PENDING"), self._user())
        self._enroll(self._course(teacher, approval="REJECTED"), self._user())
        self._enroll(self._course(teacher, status="ABGESCHLOSSEN"), self._user())
        self._enroll(self._course(teacher, status="ABGESAGT"), self._user())
        self._enroll(self._course(teacher, archived=True), self._user())
        self._enroll(self._course(teacher, end_date=date.today() - timedelta(days=3)), self._user())  # the course is over
        self._enroll(live, self._user(is_banned=True))
        self._enroll(live, self._user(is_active=False))
        self._enroll(live, self._user(suspended_until=_naive_utc(timedelta(days=2))))
        self._enroll(live, self._user(domain="example.net"))
        self._enroll(live, self._user(role="TEACHER"))
        self.db.commit()
        self.assertEqual(stats.active_online_students(self.db, now), before + 2)

    # ------------------------------------------------------------ certificates
    def _certificate(self, user, source="COURSE", valid=True):
        from app.models.certificate import Certificate

        tag = uuid.uuid4().hex[:12].upper()
        row = Certificate(user_id=user.id, source=source, certificate_number=f"AS-{tag}", verification_code=tag * 2, level="A1", is_valid=valid,
                          issued_at=datetime.now(timezone.utc))
        self.db.add(row)
        self.db.flush()
        return row

    def _multilevel(self, user, number, number_issued=True):
        from app.models.vizu_multilevel_attempt import STATUS_COMPLETED, VizuMultilevelAttempt

        row = VizuMultilevelAttempt(user_id=user.id, attempt_number=1, status=STATUS_COMPLETED, overall_level="A2", result_score=55,
                                    completed_at=datetime.now(timezone.utc), certificate_number=number if number_issued else None)
        self.db.add(row)
        self.db.flush()
        return row

    def test_certificates(self):
        from app.services import about_statistics as stats

        before = stats.certificates(self.db)
        student, other = self._user(), self._user()
        self._certificate(student)  # counted
        self._certificate(student)  # a second certificate of the same student is a second certificate
        self._certificate(other, source="VORBEREITUNG")
        self._certificate(other, source="VIZU_MULTILEVEL")
        self._certificate(student, valid=False)  # revoked
        self._certificate(self._user(domain="example.com"))  # test account
        self._certificate(self._user(role="TEACHER"))
        self._certificate(self._user(role="SUPER_ADMIN"))
        self._multilevel(student, f"VIZU-ML-{self.tag}-1")  # issued
        self._multilevel(other, None, number_issued=False)  # result available, certificate never issued
        self._multilevel(self._user(domain="example.org"), f"VIZU-ML-{self.tag}-2")  # test account
        self.db.commit()
        after = stats.certificates(self.db)
        self.assertEqual(after["total"], before["total"] + 5)
        self.assertEqual(after["by_category"]["COURSE"], before["by_category"]["COURSE"] + 2)
        self.assertEqual(after["by_category"]["VORBEREITUNG"], before["by_category"]["VORBEREITUNG"] + 1)
        self.assertEqual(after["by_category"]["VIZU_MULTILEVEL"], before["by_category"]["VIZU_MULTILEVEL"] + 2)
        self.assertEqual(sum(after["by_category"].values()), after["total"])

    def test_derived_certificates_are_counted_once_and_skip_test_accounts(self):
        from app.services import about_statistics as stats

        student, tester, teacher = self._user(), self._user(domain="example.com"), self._user(role="TEACHER")
        self.db.commit()
        attempts = [SimpleNamespace(id=uuid.uuid4(), user_id=u.id) for u in (student, student, tester, teacher)]
        modelltests = [{"attempt": attempts[0]}, {"attempt": attempts[2]}]
        goethe = [{"attempt": attempts[1]}, {"attempt": attempts[1]}, {"attempt": attempts[3]}]  # the same attempt twice must count once
        before = stats.certificates(self.db)["by_category"]["VORBEREITUNG"]
        with patch.object(stats.certificate_registry.modelltest_certificates, "collect", lambda db, user_id=None: modelltests), \
                patch.object(stats.certificate_registry.goethe_certificates, "collect", lambda db, user_id=None: goethe):
            self.assertEqual(stats.certificates(self.db)["by_category"]["VORBEREITUNG"], before + 2)

    # ------------------------------------------------------------ optional metrics
    def test_optional_metrics(self):
        from app.models.vocabulary import Vocabulary, VocabularyUserWord
        from app.services import about_statistics as stats

        now = datetime.now(timezone.utc)
        levels: dict = {}
        before = {k: stats._optional(self.db, k, now, levels) for k in ("total_registered_users", "completed_lessons", "total_teachers", "learned_words", "total_online_courses")}
        student, tester = self._user(), self._user(domain="example.com")
        self._user(role="TEACHER", is_banned=True)
        self._user(role="TEACHER")
        lessons = [self._lesson(), self._lesson()]
        self._complete(student, lessons)
        self._complete(student, [self._lesson()], done=False)
        self._complete(tester, lessons[:1])
        word = Vocabulary(lesson_id=lessons[0].id, german_word=f"as{self.tag}", translation="x", order_index=1, is_published=True)
        self.db.add(word)
        self.db.flush()
        self.word_ids.append(word.id)
        learned = VocabularyUserWord(user_id=student.id, vocabulary_id=word.id, learned=True)
        saved_only = VocabularyUserWord(user_id=tester.id, vocabulary_id=word.id, saved=True, learned=False)
        self.db.add_all([learned, saved_only])
        self.db.flush()
        teacher = self._user(role="TEACHER")
        self._course(teacher)
        self._course(teacher, approval="DRAFT")
        self._course(teacher, status="ABGESAGT")
        self._course(teacher, archived=True)
        self.db.commit()
        after = {k: stats._optional(self.db, k, now, levels) for k in before}
        self.assertEqual(after["total_registered_users"], before["total_registered_users"] + 1)  # student only; the test account is not a user
        self.assertEqual(after["completed_lessons"], before["completed_lessons"] + 2)
        self.assertEqual(after["total_teachers"], before["total_teachers"] + 2)  # banned teacher not counted
        self.assertEqual(after["learned_words"], before["learned_words"] + 1)
        self.assertEqual(after["total_online_courses"], before["total_online_courses"] + 1)
        self.assertEqual(stats._optional(self.db, "total_video_courses", now, {"A1": [1], "B1": [2]}), 2)

    # ------------------------------------------------------------ compute / cache / settings
    def _clear_settings(self):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting

        stats = stats_module()
        self.db.execute(delete(AppSetting).where(AppSetting.key.in_((stats.SETTINGS_KEY, stats.SNAPSHOT_KEY))))
        self.db.commit()
    def test_compute_shape_never_negative_and_disabled_optional_is_none(self):
        stats = stats_module()
        self._clear_settings()
        config = stats.default_settings()
        config["optional"]["learned_words"] = False
        value = stats.compute(self.db, config=config)
        for key in stats.HEADLINE_KEYS:
            self.assertIsInstance(value[key], int)
            self.assertGreaterEqual(value[key], 0)
        self.assertIsNone(value["learned_words"])
        self.assertNotIn("learned_words", value["enabled_optional"])
        for key in stats.OPTIONAL_KEYS:
            if key != "learned_words":
                self.assertGreaterEqual(value[key], 0)
        self.assertEqual(set(value["certificates_by_category"]), set(stats.CERTIFICATE_CATEGORIES))
        self.assertEqual(value["activity_period_days"], 30)
        datetime.fromisoformat(value["generated_at"])

    def test_snapshot_is_cached_then_refreshed(self):
        stats = stats_module()
        self._clear_settings()
        first = stats.snapshot(self.db)
        with patch.object(stats, "compute", side_effect=AssertionError("must come from the stored snapshot")):
            self.assertEqual(stats.snapshot(self.db), first)  # served from the stored row
        with patch.object(stats.app_config, "ABOUT_STATISTICS_CACHE_SECONDS", 0):  # TTL over: recompute automatically
            with patch.object(stats, "compute", return_value={**first, "generated_at": datetime.now(timezone.utc).isoformat(), "active_students": 12345}):
                self.assertEqual(stats.snapshot(self.db)["active_students"], 12345)
        self._clear_settings()

    def test_public_payload_has_no_personal_data_and_only_enabled_definitions(self):
        stats = stats_module()
        self._clear_settings()
        admin = self._user(role="SUPER_ADMIN")
        self.db.commit()
        stats.update_settings(self.db, admin, optional={"total_teachers": False})
        payload = stats.public_payload(self.db)
        self.assertIsNone(payload["total_teachers"])
        self.assertNotIn("total_teachers", payload["definitions"])
        self.assertIn("active_students", payload["definitions"])
        text = str(payload).lower()
        for forbidden in ("@", "email", "username", "password"):
            self.assertNotIn(forbidden, text)
        self._clear_settings()

    def test_settings_update_is_validated_audited_and_resets_the_snapshot(self):
        from fastapi import HTTPException
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        stats = stats_module()
        self._clear_settings()
        admin = self._user(role="SUPER_ADMIN")
        self.db.commit()
        stats.snapshot(self.db)
        self.assertTrue(stats._read_row(self.db, stats.SNAPSHOT_KEY))
        result = stats.update_settings(self.db, admin, activity_period_days=14, optional={"learned_words": False})
        self.assertEqual(result["activity_period_days"], 14)
        self.assertFalse(result["optional"]["learned_words"])
        self.assertTrue(result["optional"]["total_teachers"])
        self.assertEqual(stats.get_settings(self.db), result)
        self.assertEqual(stats._read_row(self.db, stats.SNAPSHOT_KEY), {})  # the old snapshot (another period) is gone
        self.assertEqual(stats.snapshot(self.db)["activity_period_days"], 14)
        entries = list(self.db.scalars(select(AuditLog).where(AuditLog.actor_id == str(admin.id), AuditLog.action == "PUBLIC_STATISTICS_SETTINGS_UPDATED")))
        self.assertEqual(len(entries), 1)
        self.assertIn('"activity_period_days": 14', entries[0].details)
        self.assertIn('"activity_period_days": 30', entries[0].details)  # old value is in the audit entry too
        for bad in ({"activity_period_days": 0}, {"activity_period_days": 400}, {"optional": {"nope": True}}, {"optional": {"learned_words": "yes"}}):
            with self.assertRaises(HTTPException) as ctx:
                stats.update_settings(self.db, admin, **bad)
            self.assertEqual(ctx.exception.status_code, 422)
        stats.update_settings(self.db, admin, activity_period_days=14)  # no change: no second audit entry
        self.assertEqual(len(list(self.db.scalars(select(AuditLog).where(AuditLog.actor_id == str(admin.id), AuditLog.action == "PUBLIC_STATISTICS_SETTINGS_UPDATED")))), 1)
        self._clear_settings()

    def test_refresh_writes_an_audit_entry(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        stats = stats_module()
        self._clear_settings()
        admin = self._user(role="SUPER_ADMIN")
        self.db.commit()
        value = stats.refresh(self.db, admin)
        self.assertEqual(stats._read_row(self.db, stats.SNAPSHOT_KEY)["generated_at"], value["generated_at"])
        self.assertEqual(len(list(self.db.scalars(select(AuditLog).where(AuditLog.actor_id == str(admin.id), AuditLog.action == "PUBLIC_STATISTICS_REFRESHED")))), 1)
        self._clear_settings()

    def test_a_broken_stored_setting_falls_back_to_the_defaults(self):
        stats = stats_module()
        self._clear_settings()
        stats._upsert(self.db, stats.SETTINGS_KEY, {"activity_period_days": "soon", "optional": {"learned_words": "no", "total_teachers": False, "bogus": True}})
        self.db.commit()
        config = stats.get_settings(self.db)
        self.assertEqual(config["activity_period_days"], 30)
        self.assertTrue(config["optional"]["learned_words"])
        self.assertFalse(config["optional"]["total_teachers"])
        self.assertNotIn("bogus", config["optional"])
        self._clear_settings()


def stats_module():
    from app.services import about_statistics

    return about_statistics


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            raise unittest.SkipTest("httpx not installed")
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.security.jwt import create_user_token
        from app.main import app
        from app.models.user import User

        cls.client = TestClient(app)
        cls.Session = sessionmaker(bind=create_engine(DB_URL), expire_on_commit=False)
        cls.ids = []
        cls.tokens = {}
        with cls.Session() as db:
            for role in ("STUDENT", "ADMIN", "SUPER_ADMIN"):
                tag = uuid.uuid4().hex[:10]
                user = User(email=f"ah-{tag}@vizu-statistics.org.uz", username=f"ah_{tag}", password_hash="x", is_active=True, is_verified=True,
                            is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="de")
                db.add(user)
                db.flush()
                cls.ids.append(user.id)
                cls.tokens[role] = create_user_token(user)
            db.commit()
        cls.cleanup_settings()

    @classmethod
    def cleanup_settings(cls):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting

        with cls.Session() as db:
            db.execute(delete(AppSetting).where(AppSetting.key.in_(("about_statistics", "about_statistics_snapshot"))))
            db.commit()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.user import User

        cls.cleanup_settings()
        with cls.Session() as db:
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in cls.ids])))
            db.execute(delete(User).where(User.id.in_(cls.ids)))
            db.commit()

    def _auth(self, role):
        return {"Authorization": f"Bearer {self.tokens[role]}"}

    def test_public_endpoint_needs_no_login_and_returns_numbers(self):
        for prefix in ("/api/v1", ""):
            response = self.client.get(f"{prefix}/public/statistics/about")
            self.assertEqual(response.status_code, 200)
            body = response.json()
            for key in ("active_students", "certificates_issued", "video_course_completers", "active_online_students", "generated_at", "activity_period_days",
                        "definitions", "certificates_by_category", "enabled_optional"):
                self.assertIn(key, body)
            self.assertGreaterEqual(body["active_students"], 0)
            self.assertIn("max-age", response.headers["cache-control"])

    def test_admin_read_needs_staff_and_writes_need_super_admin(self):
        url = "/api/v1/admin/public-statistics"
        self.assertEqual(self.client.get(url, headers=self._auth("STUDENT")).status_code, 403)
        self.assertEqual(self.client.get(url, headers=self._auth("ADMIN")).status_code, 200)
        body = self.client.get(url, headers=self._auth("SUPER_ADMIN")).json()
        self.assertEqual(set(body["definitions"]), set(body["headline_keys"]) | set(body["optional_keys"]))
        for role in ("STUDENT", "ADMIN"):
            self.assertEqual(self.client.put(f"{url}/settings", json={"activity_period_days": 7}, headers=self._auth(role)).status_code, 403)
            self.assertEqual(self.client.post(f"{url}/refresh", headers=self._auth(role)).status_code, 403)

    def test_super_admin_can_change_the_period_and_refresh_but_never_set_a_number(self):
        url = "/api/v1/admin/public-statistics"
        headers = self._auth("SUPER_ADMIN")
        response = self.client.put(f"{url}/settings", json={"activity_period_days": 7, "optional": {"total_teachers": False}}, headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["settings"]["activity_period_days"], 7)
        self.assertEqual(self.client.get("/api/v1/public/statistics/about").json()["activity_period_days"], 7)
        self.assertIsNone(self.client.get("/api/v1/public/statistics/about").json()["total_teachers"])
        self.assertEqual(self.client.put(f"{url}/settings", json={"activity_period_days": 0}, headers=headers).status_code, 422)
        self.assertEqual(self.client.put(f"{url}/settings", json={"active_students": 99999}, headers=headers).status_code, 422)  # no way to type a number
        refreshed = self.client.post(f"{url}/refresh", headers=headers)
        self.assertEqual(refreshed.status_code, 200)
        self.assertTrue(refreshed.json()["last_refresh"])
        self.client.put(f"{url}/settings", json={"activity_period_days": 30, "optional": {"total_teachers": True}}, headers=headers)


if __name__ == "__main__":
    unittest.main()
