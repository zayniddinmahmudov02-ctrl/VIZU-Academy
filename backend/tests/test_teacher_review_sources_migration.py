"""Migration b9d3e6a2f8c4 (teacher reviews from groups and colleagues): upgrade -> downgrade -> upgrade on a throwaway database
(VIZU_MIGRATION_TEST_DB_URL, at head). Existing reviews stay COURSE reviews (column default), a course-free review is one per reviewer and
teacher, a COURSE review always has a course, nobody reviews themselves, ratings stay 1–5, and the downgrade refuses to delete course-free reviews."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "b9d3e6a2f8c4", "a8c2d5f1e7b3"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestTeacherReviewSourcesMigration(unittest.TestCase):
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

    def _column(self, name):
        rows = self._q("SELECT is_nullable, column_default FROM information_schema.columns WHERE table_name = 'teacher_reviews' AND column_name = :c", c=name)
        return rows[0] if rows else None

    def test_upgrade_downgrade_upgrade(self):
        from sqlalchemy.orm import Session

        import app.models  # noqa: F401
        from app.models.user import User

        tag = uuid.uuid4().hex[:6]
        ids = []
        with Session(self.engine) as db:
            for name, role in (("t1", "TEACHER"), ("t2", "TEACHER"), ("s", "STUDENT")):
                u = User(email=f"rv-{name}-{tag}@test.local", username=f"rv_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                         is_superuser=False, role=role, is_banned=False, preferred_language="uz")
                db.add(u)
                db.flush()
                ids.append(u.id)
            db.commit()
        t1, t2, s = ids
        ins = ("INSERT INTO teacher_reviews (id, teacher_id, student_id, course_id, source, rating, status, created_at, updated_at)"
               " VALUES (:i, :t, :s, NULL, :src, :r, 'visible', now(), now())")
        try:
            self._alembic("downgrade", PREVIOUS_REV)
            self.assertIsNone(self._column("source"))
            self.assertEqual(self._column("course_id")[0], "NO")
            self._alembic("upgrade", REV)
            self.assertEqual(self._column("course_id")[0], "YES")
            self.assertIn("COURSE", self._column("source")[1])  # existing rows become COURSE reviews
            self._q(ins, i=uuid.uuid4(), t=t1, s=s, src="GROUP", r=4)
            with self.assertRaises(Exception):  # one course-free review per reviewer and teacher
                self._q(ins, i=uuid.uuid4(), t=t1, s=s, src="GROUP", r=5)
            self._q(ins, i=uuid.uuid4(), t=t2, s=s, src="GROUP", r=5)  # another teacher is fine
            with self.assertRaises(Exception):  # nobody reviews themselves
                self._q(ins, i=uuid.uuid4(), t=t1, s=t1, src="PEER", r=5)
            with self.assertRaises(Exception):  # a COURSE review needs its course
                self._q(ins, i=uuid.uuid4(), t=t2, s=t1, src="COURSE", r=5)
            with self.assertRaises(Exception):  # a course-free review has a known kind
                self._q(ins, i=uuid.uuid4(), t=t2, s=t1, src="OTHER", r=5)
            with self.assertRaises(Exception):  # 1–5 stars
                self._q(ins, i=uuid.uuid4(), t=t2, s=t1, src="PEER", r=6)
            with self.assertRaises(Exception):  # the downgrade would have to delete these: it refuses
                self._alembic("downgrade", PREVIOUS_REV)
            self.assertEqual(self._q("SELECT count(*) FROM teacher_reviews WHERE student_id = :s", s=s), [(2,)])
            self._q("DELETE FROM teacher_reviews WHERE student_id = :s", s=s)
            self._alembic("downgrade", PREVIOUS_REV)
            self.assertIsNone(self._column("source"))
            self._alembic("upgrade", REV)
        finally:
            self._alembic("upgrade", "head")
            self._q("DELETE FROM teacher_reviews WHERE student_id = ANY(:i) OR teacher_id = ANY(:i)", i=ids)
            self._q("DELETE FROM users WHERE id = ANY(:i)", i=ids)


if __name__ == "__main__":
    unittest.main()
