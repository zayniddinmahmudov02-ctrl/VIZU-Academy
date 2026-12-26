"""Mein-Weg lesson view: the server-side 100-point result (`GET /lms/lessons/{id}/weg/result`), the student's own feedback
(`PUT .../weg/feedback`) and the teacher notification (`POST .../weg/notify`). Integration test (VIZU_WB_TEST_DB_URL, DATABASE_NAME the same,
migrated to head). The lesson access rule has its own tests, so `require_lesson_access` is replaced by the signed-in student; the endpoints
without that override must answer 401 anonymously."""

import os
import unittest
import uuid
from datetime import datetime, timezone

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestMeinWegResult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.main import app
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.speaking import Speaking
        from app.models.study_group import MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember
        from app.models.user import User
        from app.models.video import Video
        from app.models.vocabulary import Vocabulary
        from app.models.writing import Writing

        cls.app, cls.client = app, TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.sess = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        s = cls.sess
        tag = cls.tag = uuid.uuid4().hex[:6]

        def user(name, role):
            u = User(email=f"weg-{name}-{tag}@test.local", username=f"weg_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                     is_superuser=False, role=role, is_banned=False, preferred_language="uz", first_name=name, last_name="Tester")
            s.add(u)
            return u

        cls.student, cls.other, cls.teacher = user("s", "STUDENT"), user("o", "STUDENT"), user("t", "TEACHER")
        lang = Language(code=f"w{tag}", locale=f"w-{tag}", name=f"Weg {tag}")
        s.add(lang)
        s.flush()
        course = Course(language_id=lang.id, level="C1", title=f"C1 weg {tag}", order_index=1, is_active=True)
        s.add(course)
        s.flush()
        module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
        s.add(module)
        s.flush()
        # number 40: every level has book pages now, this lesson is one without (the content below is all of it)
        cls.lesson = Lesson(module_id=module.id, number=40, title="Meine Familie", duration=10, is_published=True)
        s.add(cls.lesson)
        s.flush()
        lid = cls.lesson.id
        cls.video = Video(lesson_id=lid, title="V", is_published=True, storage_key=f"videos/{tag}.mp4")
        cls.words = [Vocabulary(lesson_id=lid, german_word=f"Wort{i}", translation="x", is_published=True) for i in range(4)]
        cls.writing = Writing(lesson_id=lid, title="W", instruction="Schreiben Sie", is_published=True)
        cls.speaking = Speaking(lesson_id=lid, title="S", topic="T", instruction="Sprechen Sie", is_published=True)
        s.add_all([cls.video, *cls.words, cls.writing, cls.speaking])
        group = StudyGroup(name=f"G{tag}", teacher_id=cls.teacher.id, level="C1")
        s.add(group)
        s.flush()
        s.add(StudyGroupMember(group_id=group.id, user_id=cls.student.id, role=MEMBER_STUDENT, status=MEMBER_ACTIVE, joined_at=datetime.now(timezone.utc)))
        s.commit()
        cls.group_id = group.id

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.api.dependencies.progress import require_lesson_access
        from app.models.audit_log import AuditLog
        from app.models.course import Course
        from app.models.language import Language
        from app.models.notification import Notification
        from app.models.study_group import StudyGroup
        from app.models.user import User

        cls.app.dependency_overrides.pop(require_lesson_access, None)
        s = cls.sess
        s.rollback()
        ids = [cls.student.id, cls.other.id, cls.teacher.id]
        s.execute(delete(Notification).where(Notification.user_id.in_(ids)))
        s.execute(delete(StudyGroup).where(StudyGroup.id == cls.group_id))
        s.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in ids])))
        s.execute(delete(Language).where(Language.code == f"w{cls.tag}"))  # cascades course / module / lesson / their children
        s.execute(delete(User).where(User.id.in_(ids)))
        s.commit()
        s.close()
        cls.engine.dispose()

    def as_(self, user):
        from app.api.dependencies.progress import require_lesson_access

        if user is None:
            self.app.dependency_overrides.pop(require_lesson_access, None)
        else:
            self.app.dependency_overrides[require_lesson_access] = lambda: user

    def url(self, tail):
        return f"/api/v1/lms/lessons/{self.lesson.id}/weg/{tail}"

    def result(self, user=None):
        self.as_(user or self.student)
        r = self.client.get(self.url("result"))
        self.assertEqual(r.status_code, 200, r.text)
        return {x["key"]: x for x in r.json()["sections"]}, r.json()

    # ---------- tests ----------
    def test_01_endpoints_need_a_login(self):
        self.as_(None)
        self.assertEqual(self.client.get(self.url("result")).status_code, 401)
        self.assertEqual(self.client.put(self.url("feedback"), json={"stars": 3}).status_code, 401)
        self.assertEqual(self.client.post(self.url("notify"), json={"kind": "schreiben"}).status_code, 401)

    def test_02_empty_lesson_is_zero_and_weights_are_the_owners(self):
        sec, body = self.result()
        self.assertEqual({k: v["max"] for k, v in sec.items()}, {"video": 5, "wortschatz": 10, "grammatik": 15, "lesen": 15, "hoeren": 15, "schreiben": 20, "sprechen": 20})
        self.assertEqual(sum(v["max"] for v in sec.values()), 100)
        self.assertTrue(sec["video"]["available"] and sec["wortschatz"]["available"] and sec["schreiben"]["available"] and sec["sprechen"]["available"])
        self.assertFalse(sec["lesen"]["available"])  # no questions in this lesson: left out, not counted as 0
        self.assertEqual(body["points"], 0)
        self.assertEqual(body["max_available"], 5 + 10 + 20 + 20)
        self.assertNotIn("is_correct", str(body))

    def test_03_video_and_words_count_only_own_progress(self):
        from app.models.video_progress import VideoProgress
        from app.models.vocabulary import VocabularyUserWord

        s = self.sess
        s.add(VideoProgress(user_id=self.student.id, video_id=self.video.id, lesson_id=self.lesson.id, last_position=10, watch_percent=95, completed=False))
        for w in self.words[:2]:
            s.add(VocabularyUserWord(user_id=self.student.id, vocabulary_id=w.id, learned=True, saved=False))
        s.commit()
        sec, _ = self.result()
        self.assertEqual(sec["video"]["points"], 5)
        self.assertEqual(sec["wortschatz"]["points"], 5)  # 2 of 4 words
        other, body = self.result(self.other)  # IDOR: another student sees nothing of it
        self.assertEqual((other["video"]["points"], other["wortschatz"]["points"]), (0, 0))
        self.assertEqual(body["points"], 0)

    def test_04_schreiben_sprechen_count_only_teacher_grades(self):
        from app.models.student_speaking import StudentSpeaking
        from app.models.student_writing import StudentWriting

        s, now = self.sess, datetime.now(timezone.utc)
        sw = StudentWriting(user_id=self.student.id, writing_id=self.writing.id, answer_text="Hallo", status="GRADED", score=90, submitted_at=now)
        ss = StudentSpeaking(user_id=self.student.id, speaking_id=self.speaking.id, status="SUBMITTED", submitted_at=now)
        s.add_all([sw, ss])
        s.commit()
        sec, _ = self.result()
        # graded by the AI only (reviewed_by_id empty) -> waiting for the teacher, no points
        self.assertEqual((sec["schreiben"]["status"], sec["schreiben"]["points"]), ("pending_teacher", 0))
        self.assertEqual((sec["sprechen"]["status"], sec["sprechen"]["points"]), ("pending_teacher", 0))
        sw.reviewed_by_id = self.teacher.id
        ss.status, ss.score, ss.reviewed_by_id = "GRADED", 50, self.teacher.id
        s.commit()
        sec, body = self.result()
        self.assertEqual((sec["schreiben"]["status"], sec["schreiben"]["points"]), ("completed", 18))
        self.assertEqual((sec["sprechen"]["status"], sec["sprechen"]["points"]), ("completed", 10))
        self.assertEqual(body["points"], 5 + 5 + 18 + 10)
        self.assertEqual(body["total"], round(38 / 55 * 100))
        self.assertEqual(body["status"], "interim")  # the 2 other words are not learned yet
        self.assertIn("wortschatz", body["repeat"])
        self.assertIn("sprechen", body["repeat"])  # 10 / 20 is below the threshold

    def test_05_feedback_is_own_validated_and_notifies_the_teacher(self):
        from sqlalchemy import select

        from app.models.notification import Notification

        self.as_(self.student)
        self.assertEqual(self.client.put(self.url("feedback"), json={"stars": 9}).status_code, 422)
        self.assertEqual(self.client.put(self.url("feedback"), json={"send": True}).status_code, 422)
        r = self.client.put(self.url("feedback"), json={"stars": 4, "comment": "Qiyin edi", "send": True})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["feedback"]["stars"], 4)
        self.assertIsNotNone(r.json()["feedback"]["sent_at"])
        self.assertEqual(r.json()["notified"]["teachers"], 1)
        self.assertEqual(r.json()["notified"]["telegram"], 0)  # no bot token configured in the test
        self.sess.expire_all()
        rows = list(self.sess.scalars(select(Notification).where(Notification.user_id == self.teacher.id)))
        self.assertEqual(len(rows), 1)
        self.assertIn("Natijalar", rows[0].title)
        # the same message is not repeated within minutes
        r = self.client.put(self.url("feedback"), json={"stars": 4, "comment": "Qiyin edi", "send": True})
        self.assertEqual(r.json()["notified"]["teachers"], 0)
        # another student never sees this feedback
        self.as_(self.other)
        self.assertIsNone(self.client.get(self.url("result")).json()["feedback"]["stars"])

    def test_06_notify_needs_a_real_submission(self):
        self.as_(self.other)
        self.assertEqual(self.client.post(self.url("notify"), json={"kind": "schreiben"}).status_code, 409)
        self.assertEqual(self.client.post(self.url("notify"), json={"kind": "bogus"}).status_code, 422)
        self.as_(self.student)
        r = self.client.post(self.url("notify"), json={"kind": "sprechen"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["notified"]["teachers"], 1)


if __name__ == "__main__":
    unittest.main()
