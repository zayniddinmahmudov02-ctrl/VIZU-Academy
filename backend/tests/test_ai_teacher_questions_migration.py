"""Migration c4e8f1a6d2b9 (AI Teacher + Ustozga Savol): upgrade -> downgrade -> upgrade on a throwaway database (VIZU_MIGRATION_TEST_DB_URL, at head).
The four tables appear and disappear, one usage row per student and day, known statuses / levels / roles only, replies and questions cascade."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "c4e8f1a6d2b9", "b9d3e6a2f8c4"
TABLES = ("ai_teacher_usage", "ai_teacher_messages", "teacher_questions", "teacher_question_replies")


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestAiTeacherQuestionsMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        self.cfg = Config()
        self.cfg.set_main_option("script_location", str(root / "alembic"))
        self.engine = create_engine(DB_URL)

    def tearDown(self):
        self._alembic("upgrade", "head")
        self.engine.dispose()

    def _alembic(self, action: str, revision: str) -> None:
        from unittest.mock import patch

        from alembic import command
        from sqlalchemy.engine import make_url

        from app.core.config import settings

        url = make_url(DB_URL)
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database,
                            DATABASE_USER=url.username, DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _exists(self, table):
        return bool(self._q("SELECT 1 FROM information_schema.tables WHERE table_name = :t", t=table))

    def test_upgrade_downgrade_upgrade(self):
        from sqlalchemy.orm import Session

        import app.models  # noqa: F401
        from app.models.user import User

        tag = uuid.uuid4().hex[:6]
        with Session(self.engine) as db:
            u = User(email=f"mq-{tag}@test.local", username=f"mq_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                     role="STUDENT", is_banned=False, preferred_language="uz")
            db.add(u)
            db.commit()
            uid = u.id
        try:
            self._alembic("downgrade", PREVIOUS_REV)
            self.assertFalse(any(self._exists(t) for t in TABLES))
            self._alembic("upgrade", REV)
            self.assertTrue(all(self._exists(t) for t in TABLES))

            usage = "INSERT INTO ai_teacher_usage (id, user_id, day, used) VALUES (:i, :u, :d, :n)"
            self._q(usage, i=uuid.uuid4(), u=uid, d="2026-12-06", n=1)
            with self.assertRaises(Exception):  # one row per student and day
                self._q(usage, i=uuid.uuid4(), u=uid, d="2026-12-06", n=1)
            with self.assertRaises(Exception):  # the counter is never negative
                self._q(usage, i=uuid.uuid4(), u=uid, d="2026-12-07", n=-1)

            msg = "INSERT INTO ai_teacher_messages (id, user_id, role, content) VALUES (:i, :u, :r, 'x')"
            self._q(msg, i=uuid.uuid4(), u=uid, r="user")
            with self.assertRaises(Exception):
                self._q(msg, i=uuid.uuid4(), u=uid, r="system")

            qid = uuid.uuid4()
            q = ("INSERT INTO teacher_questions (id, student_id, title, body, level, category, status, content_hash) "
                 "VALUES (:i, :u, 't', 'b', :l, 'GRAMMATIK', :s, 'h')")
            self._q(q, i=qid, u=uid, l="A1", s="PENDING")
            with self.assertRaises(Exception):
                self._q(q, i=uuid.uuid4(), u=uid, l="C2", s="PENDING")
            with self.assertRaises(Exception):
                self._q(q, i=uuid.uuid4(), u=uid, l="A1", s="DONE")
            reply = "INSERT INTO teacher_question_replies (id, question_id, author_id, author_role, body) VALUES (:i, :q, :u, :r, 'b')"
            self._q(reply, i=uuid.uuid4(), q=qid, u=uid, r="TEACHER")
            with self.assertRaises(Exception):
                self._q(reply, i=uuid.uuid4(), q=qid, u=uid, r="ADMIN")
            self._q("DELETE FROM teacher_questions WHERE id = :i", i=qid)  # replies cascade
            self.assertEqual(self._q("SELECT count(*) FROM teacher_question_replies WHERE question_id = :i", i=qid), [(0,)])

            self._alembic("downgrade", PREVIOUS_REV)
            self.assertFalse(any(self._exists(t) for t in TABLES))
            self._alembic("upgrade", REV)
            self.assertTrue(all(self._exists(t) for t in TABLES))
        finally:
            self._alembic("upgrade", "head")
            self._q("DELETE FROM users WHERE id = :u", u=uid)


if __name__ == "__main__":
    unittest.main()
