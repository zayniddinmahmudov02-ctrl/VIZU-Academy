"""Ustozga Savol (services/teacher_questions/service.py): 5 new questions per student and Tashkent day (also under parallel submissions), duplicate
guard, stored while unanswered, ownership / visibility (404 outside the scope), teacher answer + notification, follow-up and closing, assignment only
by the Super Admin, attachment validation, statistics. Against PostgreSQL (VIZU_WB_TEST_DB_URL)."""

import io
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


class TestRoutes(unittest.TestCase):
    def test_every_route_needs_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.main import app

        c = TestClient(app)
        qid = uuid.uuid4()
        for method, path in (("get", "/api/v1/teacher-questions/usage"), ("get", "/api/v1/teacher-questions/my-questions"),
                             ("get", f"/api/v1/teacher-questions/{qid}"), ("get", f"/api/v1/teacher-questions/{qid}/attachment"),
                             ("post", f"/api/v1/teacher-questions/{qid}/follow-up"), ("get", "/api/v1/teacher/questions"),
                             ("get", "/api/v1/teacher/questions/statistics"), ("get", f"/api/v1/teacher/questions/{qid}"),
                             ("post", f"/api/v1/teacher/questions/{qid}/reply"), ("post", f"/api/v1/teacher/questions/{qid}/assign")):
            self.assertEqual(getattr(c, method)(path).status_code, 401, path)
        self.assertEqual(c.post("/api/v1/teacher-questions", data={"title": "t"}).status_code, 401)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestTeacherQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=20), expire_on_commit=False)  # like app.db.session: a stale `replies` list must not be served
        cls.ids = []
        cls.files = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.notification import Notification
        from app.models.user import User
        from app.services.lesson_skills.admin import listening_storage

        with cls.Session() as db:
            db.execute(delete(Notification).where(Notification.user_id.in_(cls.ids)))
            db.execute(delete(User).where(User.id.in_(cls.ids)))  # questions + replies cascade
            db.commit()
        for name in cls.files:
            (listening_storage.ROOT / name).unlink(missing_ok=True)

    def _user(self, db, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"tq-{tag}@test.local", username=f"tq_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                 role=role, is_banned=False, preferred_language="uz")
        db.add(u)
        db.commit()
        self.ids.append(u.id)
        return u

    def _ask(self, db, student, n=0, **kw):
        from app.services.teacher_questions import service

        args = dict(title=f"Frage {n} zum Dativ", body=f"Wann benutze ich den Dativ in Satz {n}? Bitte erklären.", level="A2", category="GRAMMATIK")
        args.update(kw)
        return service.create(db, student, args["title"], args["body"], args["level"], args["category"], args.get("upload"))

    def _upload(self, name, content, ctype):
        from starlette.datastructures import Headers, UploadFile

        return UploadFile(file=io.BytesIO(content), filename=name, headers=Headers({"content-type": ctype}))

    def test_five_per_day_then_the_limit_and_nothing_is_lost(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)
            self.assertEqual(service.usage(db, s), {**service.usage(db, s), "limit": 5, "used": 0, "remaining": 5})
            for i in range(5):
                out = self._ask(db, s, i)
                self.assertEqual(out["status"], "PENDING")  # stored although no teacher answered
            self.assertEqual(out["usage"]["used"], 5)
            self.assertEqual(out["usage"]["remaining"], 0)
            with self.assertRaises(HTTPException) as cm:
                self._ask(db, s, 6)
            self.assertEqual(cm.exception.status_code, 429)
            self.assertIn("TEACHER_QUESTION_LIMIT", cm.exception.detail)
            self.assertEqual(service.list_mine(db, s)["total"], 5)

    def test_old_questions_do_not_count_today(self):
        from sqlalchemy import update

        from app.models.teacher_question import TeacherQuestion
        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)
            for i in range(5):
                q = self._ask(db, s, i)
            db.execute(update(TeacherQuestion).where(TeacherQuestion.student_id == s.id).values(created_at=datetime.now(timezone.utc) - timedelta(days=2)))
            db.commit()
            self.assertEqual(service.usage(db, s)["used"], 0)
            self._ask(db, s, 99)
            self.assertEqual(service.usage(db, s)["used"], 1)

    def test_parallel_submissions_cannot_pass_the_limit(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)

        def go(i):
            with self.Session() as db:
                try:
                    self._ask(db, s, i)
                    return True
                except HTTPException:
                    return False

        with ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(go, range(10)))
        self.assertEqual(sum(results), 5)

    def test_duplicate_is_refused_and_does_not_count(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)
            self._ask(db, s, 1)
            with self.assertRaises(HTTPException) as cm:
                self._ask(db, s, 1)
            self.assertEqual(cm.exception.status_code, 409)
            self.assertEqual(service.usage(db, s)["used"], 1)

    def test_validation(self):
        from fastapi import HTTPException

        with self.Session() as db:
            s = self._user(db)
            for kw in ({"title": "ab"}, {"title": "x" * 161}, {"body": "kurz"}, {"body": "y" * 4001}, {"level": "C2"}, {"category": "MATHE"}):
                with self.assertRaises(HTTPException) as cm:
                    self._ask(db, s, 7, **kw)
                self.assertEqual(cm.exception.status_code, 422, kw)

    def test_students_only_see_their_own_questions(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            a, b = self._user(db), self._user(db)
            qa = self._ask(db, a, 1)
            self.assertEqual(service.list_mine(db, b)["total"], 0)
            for call in (lambda: service.get_mine(db, b, uuid.UUID(qa["id"])), lambda: service.follow_up(db, b, uuid.UUID(qa["id"]), "hallo"),
                         lambda: service.my_attachment(db, b, uuid.UUID(qa["id"]))):
                with self.assertRaises(HTTPException) as cm:
                    call()
                self.assertEqual(cm.exception.status_code, 404)
            self.assertEqual(service.get_mine(db, a, uuid.UUID(qa["id"]))["title"], qa["title"])

    def test_teacher_visibility_assignment_and_answer(self):
        from fastapi import HTTPException

        from app.models.notification import Notification
        from sqlalchemy import select
        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)
            t1, t2, admin = self._user(db, "TEACHER"), self._user(db, "TEACHER"), self._user(db, "SUPER_ADMIN")
            qid = uuid.UUID(self._ask(db, s, 1)["id"])
            self.assertIn(str(qid), [q["id"] for q in service.list_for_staff(db, t1)["items"]])  # unassigned: every teacher sees it
            with self.assertRaises(HTTPException) as cm:  # a teacher can not assign
                service.assign(db, t1, qid, t1.id)
            self.assertEqual(cm.exception.status_code, 403)
            out = service.assign(db, admin, qid, t1.id)
            self.assertEqual(out["status"], "IN_REVIEW")
            self.assertEqual(out["assigned_teacher_id"], str(t1.id))
            with self.assertRaises(HTTPException) as cm:  # t2 no longer sees it: 404, not 403
                service.get_for_staff(db, t2, qid)
            self.assertEqual(cm.exception.status_code, 404)
            self.assertNotIn(str(qid), [q["id"] for q in service.list_for_staff(db, t2)["items"]])
            self.assertIn(str(qid), [q["id"] for q in service.list_for_staff(db, admin)["items"]])
            with self.assertRaises(HTTPException):  # assigning to a student account is refused
                service.assign(db, admin, qid, s.id)

            res = service.reply(db, t1, qid, "Nach «mit» steht immer der Dativ.")
            self.assertEqual(res["status"], "ANSWERED")
            self.assertEqual(res["replies"][0]["author_role"], "TEACHER")
            note = db.scalar(select(Notification).where(Notification.user_id == s.id).order_by(Notification.created_at.desc()))
            self.assertIsNotNone(note)
            self.assertEqual(note.link_path, f"/ustozga-savol/{qid}")
            mine = service.get_mine(db, s, qid)
            self.assertEqual(mine["status"], "ANSWERED")
            self.assertEqual(mine["replies"][0]["body"], "Nach «mit» steht immer der Dativ.")
            self.assertIsNotNone(mine["first_answered_at"])

    def test_teacher_who_answers_takes_an_unassigned_question(self):
        from app.services.teacher_questions import service

        with self.Session() as db:
            s, t = self._user(db), self._user(db, "TEACHER")
            qid = uuid.UUID(self._ask(db, s, 1)["id"])
            out = service.reply(db, t, qid, "Antwort")
            self.assertEqual(out["assigned_teacher_id"], str(t.id))

    def test_follow_up_reopens_and_closed_stops(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            s, t = self._user(db), self._user(db, "TEACHER")
            qid = uuid.UUID(self._ask(db, s, 1)["id"])
            service.reply(db, t, qid, "Erste Antwort")
            out = service.follow_up(db, s, qid, "Und was ist mit dem Akkusativ?")
            self.assertEqual(out["status"], "IN_REVIEW")
            self.assertEqual([r["author_role"] for r in out["replies"]], ["TEACHER", "STUDENT"])
            self.assertEqual(service.usage(db, s)["used"], 1)  # follow-ups are not new questions
            closed = service.reply(db, t, qid, "Fertig.", "CLOSED")
            self.assertEqual(closed["status"], "CLOSED")
            with self.assertRaises(HTTPException) as cm:
                service.follow_up(db, s, qid, "Noch eine Frage")
            self.assertEqual(cm.exception.status_code, 409)
            with self.assertRaises(HTTPException) as cm:
                service.reply(db, t, qid, "nachträglich")
            self.assertEqual(cm.exception.status_code, 409)
            self.assertEqual(service.set_status(db, t, qid, "IN_REVIEW")["status"], "IN_REVIEW")  # a teacher may reopen
            with self.assertRaises(HTTPException):
                service.set_status(db, t, qid, "PENDING")

    def test_a_thread_is_capped(self):
        from fastapi import HTTPException

        from app.models.teacher_question import TeacherQuestion
        from app.services.teacher_questions import service

        with self.Session() as db:
            s = self._user(db)
            qid = uuid.UUID(self._ask(db, s, 1)["id"])
            db.get(TeacherQuestion, qid).reply_count = service.THREAD_MAX - 1
            db.commit()
            service.follow_up(db, s, qid, "Die letzte Nachricht")
            with self.assertRaises(HTTPException) as cm:
                service.follow_up(db, s, qid, "Eine zu viel")
            self.assertEqual(cm.exception.status_code, 409)
            self.assertTrue(str(cm.exception.detail).startswith("THREAD_FULL"))

    def test_filters(self):
        from app.services.teacher_questions import service

        with self.Session() as db:
            s, admin = self._user(db), self._user(db, "SUPER_ADMIN")
            self._ask(db, s, 1, level="A1")
            self._ask(db, s, 2, level="B2")
            res = service.list_for_staff(db, admin, level="B2", student=s.username)
            self.assertEqual([q["level"] for q in res["items"]], ["B2"])
            self.assertEqual(service.list_for_staff(db, admin, status="ANSWERED", student=s.username)["total"], 0)

    def test_attachment_is_checked_and_never_exposed_as_a_path(self):
        from fastapi import HTTPException

        from app.services.lesson_skills.admin import listening_storage
        from app.services.teacher_questions import service

        with self.Session() as db:
            s, other, admin = self._user(db), self._user(db), self._user(db, "SUPER_ADMIN")
            for up in (self._upload("a.exe", PNG, "image/png"), self._upload("a.png", b"not a png at all", "image/png"),
                       self._upload("a.png", PNG, "text/plain"), self._upload("a.pdf", PNG, "application/pdf"), self._upload("a.png", b"", "image/png"),
                       self._upload("a.png", PNG + b"0" * (5 * 1024 * 1024), "image/png")):
                with self.assertRaises(HTTPException, msg=up.filename):
                    self._ask(db, s, 3, upload=up)
            self.assertEqual(service.usage(db, s)["used"], 0)  # a refused file costs no question
            out = self._ask(db, s, 4, upload=self._upload("../../etc/Scan 1.png", PNG, "image/png"))
            self.assertTrue(out["has_attachment"])
            self.assertEqual(out["attachment_name"], "Scan 1.png")
            self.assertNotIn("attachment_path", out)
            path, name, mime = service.my_attachment(db, s, uuid.UUID(out["id"]))
            self.files.append(path.relative_to(listening_storage.ROOT.resolve()).as_posix())
            self.assertTrue(path.is_file())
            self.assertEqual(mime, "image/png")
            self.assertNotIn("Scan", path.name)  # random storage name
            with self.assertRaises(HTTPException) as cm:
                service.my_attachment(db, other, uuid.UUID(out["id"]))
            self.assertEqual(cm.exception.status_code, 404)
            self.assertTrue(service.staff_attachment(db, admin, uuid.UUID(out["id"]))[0].is_file())

    def test_statistics_only_for_the_super_admin(self):
        from fastapi import HTTPException

        from app.services.teacher_questions import service

        with self.Session() as db:
            s, t, admin = self._user(db), self._user(db, "TEACHER"), self._user(db, "SUPER_ADMIN")
            before = service.statistics(db, admin)
            qid = uuid.UUID(self._ask(db, s, 1)["id"])
            service.reply(db, t, qid, "Antwort")
            after = service.statistics(db, admin)
            self.assertEqual(after["by_status"]["ANSWERED"], before["by_status"]["ANSWERED"] + 1)
            self.assertIsNotNone(after["avg_first_response_hours"])
            self.assertIn(str(t.id), [x["teacher_id"] for x in after["answered_by_teacher"]])
            self.assertGreaterEqual(after["active_students_7d"], 1)
            with self.assertRaises(HTTPException) as cm:
                service.statistics(db, t)
            self.assertEqual(cm.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
