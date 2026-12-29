"""Book-page Sprechen: the answer limit of the task rows (b1_book_tasks raises the 90 s model default to the recorder's limit), the upload
rules that depend on it, and the recovery of a hand-in whose AI evaluation never finished. Needs VIZU_WB_TEST_DB_URL (+ DATABASE_NAME)."""

import os
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestIsLost(unittest.TestCase):
    def test_only_an_old_pending_hand_in_of_an_ai_task_is_lost(self):
        from types import SimpleNamespace as NS

        from app.services.lesson_skills.ai_evaluation import is_lost

        now = datetime.now(timezone.utc)
        ai, old = NS(ai_evaluation_enabled=True), now - timedelta(minutes=11)
        for status in ("SUBMITTED", "EVALUATING"):
            self.assertTrue(is_lost(NS(status=status, updated_at=old), ai), status)
            self.assertFalse(is_lost(NS(status=status, updated_at=now), ai), status)
            self.assertFalse(is_lost(NS(status=status, updated_at=old), NS(ai_evaluation_enabled=False)), status)  # teacher grading
        for status in ("GRADED", "EVALUATION_FAILED", "NEEDS_REVISION", "DRAFT"):
            self.assertFalse(is_lost(NS(status=status, updated_at=old), ai), status)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestBookSpeakingLimit(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.api.dependencies.auth import get_current_user
        from app.main import app
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.user import User
        from app.scripts import b1_book_tasks
        from app.services.student_speaking.service import storage

        self.app, self.client, self.script = app, TestClient(app), b1_book_tasks
        self.engine = create_engine(DB_URL)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()
        tag = uuid.uuid4().hex[:6]
        self.lang = Language(code=f"l{tag}", locale=f"l-{tag}", name=f"Limit {tag}")
        # staff: may open every lesson
        self.user = User(email=f"lim-{tag}@test.local", username=f"lim_{tag}", password_hash="x", is_active=True, is_verified=True,
                         is_superuser=False, role="ADMIN", is_banned=False, preferred_language="uz", first_name="l", last_name="Tester")
        self.db.add_all([self.lang, self.user])
        self.db.flush()
        course = Course(language_id=self.lang.id, level="B1", title=f"limit {tag}", order_index=1, is_active=True)
        self.db.add(course)
        self.db.flush()
        module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
        self.db.add(module)
        self.db.flush()
        self.lesson = Lesson(module_id=module.id, number=1, title="L1", duration=10, is_published=True)
        self.db.add(self.lesson)
        self.db.commit()
        app.dependency_overrides[get_current_user] = lambda: self.user
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [
            mock.patch.object(storage, "ROOT", Path(self.tmp.name)),
            mock.patch.object(b1_book_tasks, "_lessons", return_value={1: self.lesson}),  # not the shared test DB's own B1 course
            mock.patch("app.api.speaking.router.run_speaking_evaluation"),
            mock.patch("app.api.writing.router.run_writing_evaluation"),
        ]
        _, _, self.evaluation, _ = [p.start() for p in self.patches]

    def tearDown(self):
        from sqlalchemy import delete

        from app.api.dependencies.auth import get_current_user
        from app.models.language import Language
        from app.models.user import User

        for p in self.patches:
            p.stop()
        self.app.dependency_overrides.pop(get_current_user, None)
        self.db.rollback()
        self.db.execute(delete(Language).where(Language.id == self.lang.id))
        self.db.execute(delete(User).where(User.id == self.user.id))
        self.db.commit()
        self.db.close()
        self.engine.dispose()
        self.tmp.cleanup()

    def rows(self):
        from sqlalchemy import select

        from app.models.speaking import Speaking

        self.db.expire_all()
        return {r.content_id: r for r in self.db.scalars(select(Speaking).where(Speaking.lesson_id == self.lesson.id))}

    def upload(self, speaking_id, seconds, content_type="audio/webm;codecs=opus"):
        return self.client.post(f"/api/v1/speakings/{speaking_id}/submissions", data={"duration_seconds": str(seconds)},
                                files={"file": ("recording.webm", b"\x1aE\xdf\xa3voice", content_type)})

    def test_new_rows_carry_the_limit_and_default_rows_are_raised(self):
        plan = self.script.build_plan(self.db, [1])
        self.assertEqual(plan["limits"], [])
        self.script.apply(self.db, plan)
        rows = self.rows()
        self.assertTrue(rows)
        self.assertEqual({r.speaking_time for r in rows.values()}, {300})

        first, second, *_ = sorted(rows)
        rows[first].speaking_time = 90  # as the rows on the site are
        rows[second].speaking_time = 120  # set by hand in the admin panel: stays
        self.db.commit()
        self.assertEqual(self.upload(rows[first].id, 200).json()["message"], "RECORDING_TOO_LONG")

        plan = self.script.build_plan(self.db, [1])
        self.assertEqual([r["content_id"] for r in plan["limits"]], [first])
        self.script.apply(self.db, plan)
        rows = self.rows()
        self.assertEqual((rows[first].speaking_time, rows[second].speaking_time), (300, 120))
        self.assertEqual(self.script.build_plan(self.db, [1])["limits"], [])

        ok = self.upload(rows[first].id, 200)
        self.assertEqual(ok.status_code, 201, ok.text)
        self.evaluation.assert_called_once()
        self.assertEqual(self.upload(rows[second].id, 200).json()["message"], "RECORDING_TOO_LONG")

        state = self.client.get(f"/api/v1/b1-book/{self.lesson.id}/state").json()["tasks"]
        self.assertEqual(sorted(t["max_seconds"] for t in state.values() if t["kind"] == "speaking"), sorted(r.speaking_time for r in rows.values()))

    def test_a_task_may_be_sent_three_times(self):
        from sqlalchemy import select, update

        from app.models.student_speaking import StudentSpeaking
        from app.models.student_writing import StudentWriting
        from app.models.writing import Writing

        self.script.apply(self.db, self.script.build_plan(self.db, [1]))
        spoken = next(iter(self.rows().values()))
        written = self.db.scalar(select(Writing).where(Writing.lesson_id == self.lesson.id, Writing.content_id == "b1b-L01-s1"))

        def graded(model):  # the (mocked) evaluation has finished
            self.db.execute(update(model).where(model.user_id == self.user.id).values(status="GRADED"))
            self.db.commit()

        def write(n):
            return self.client.post(f"/api/v1/writings/{written.id}/submissions", json={"answer_text": f"Hallo Anna, Versuch {n}.", "submit": True})

        for n in (1, 2, 3):
            said, sent = self.upload(spoken.id, 20), write(n)
            self.assertEqual((said.status_code, said.json()["attempt_count"]), (201, n), said.text)
            self.assertEqual((sent.status_code, sent.json()["attempt_count"]), (200, n), sent.text)
            graded(StudentSpeaking)
            graded(StudentWriting)
        for refused in (self.upload(spoken.id, 20), write(4)):
            self.assertEqual((refused.status_code, refused.json()["message"]), (409, "MAX_ATTEMPTS_REACHED"), refused.text)
        state = self.client.get(f"/api/v1/b1-book/{self.lesson.id}/state").json()["tasks"]
        self.assertEqual({t["max_attempts"] for t in state.values()}, {3})

    def test_a_picked_webm_file_that_the_browser_calls_video_is_accepted(self):
        self.script.apply(self.db, self.script.build_plan(self.db, [1]))
        first, second, *_ = sorted(self.rows().values(), key=lambda r: r.content_id)
        ok = self.upload(first.id, 0, "video/webm")
        self.assertEqual((ok.status_code, ok.json()["content_type"]), (201, "audio/webm"), ok.text)
        self.assertEqual(self.upload(second.id, 0, "application/pdf").status_code, 400)

    def test_a_hand_in_whose_evaluation_never_finished_is_evaluated_on_the_next_look(self):
        from sqlalchemy import update

        from app.models.student_speaking import StudentSpeaking

        self.script.apply(self.db, self.script.build_plan(self.db, [1]))
        task = next(iter(self.rows().values()))
        self.assertEqual(self.upload(task.id, 20).status_code, 201)
        self.evaluation.reset_mock()
        url = f"/api/v1/speakings/{task.id}/submissions/me"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.evaluation.assert_not_called()  # just handed in: it is running
        self.db.execute(update(StudentSpeaking).where(StudentSpeaking.user_id == self.user.id)
                        .values(updated_at=datetime.now(timezone.utc) - timedelta(minutes=20)))
        self.db.commit()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.evaluation.assert_called_once()


if __name__ == "__main__":
    unittest.main()
