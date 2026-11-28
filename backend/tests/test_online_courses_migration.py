"""Migration e1a7c4b9f2d6 (Online Kurslar): upgrade -> downgrade -> upgrade on the dedicated migration database
(VIZU_MIGRATION_TEST_DB_URL, at head). Additive columns / table only; the downgrade keeps the courses and the announcements."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "e1a7c4b9f2d6", "d8f3a2b6c4e1"
COURSE_COLUMNS = {"lesson_count", "sales_closed_at", "archived_at", "teacher_materials_allowed"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestOnlineCoursesMigration(unittest.TestCase):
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

    def _columns(self, table: str) -> set:
        return {r[0] for r in self._q("SELECT column_name FROM information_schema.columns WHERE table_name = :t", t=table)}

    def _check(self):
        self.assertTrue(COURSE_COLUMNS <= self._columns("teacher_courses"))
        self.assertIn("course_id", self._columns("advertisements"))
        self.assertTrue({"course_id", "kind", "file_name", "is_published"} <= self._columns("teacher_course_materials"))
        rule = self._q("SELECT confdeltype FROM pg_constraint WHERE conname = 'fk_advertisements_course_id'")[0][0]
        self.assertEqual(str(rule), "n")  # deleting a course never deletes its announcement

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self._check()
        counts = [self._q(f"SELECT count(*) FROM {t}")[0][0] for t in ("teacher_courses", "advertisements")]
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse(COURSE_COLUMNS & self._columns("teacher_courses"))
        self.assertNotIn("course_id", self._columns("advertisements"))
        self.assertEqual(self._columns("teacher_course_materials"), set())
        self.assertEqual([self._q(f"SELECT count(*) FROM {t}")[0][0] for t in ("teacher_courses", "advertisements")], counts)
        self._alembic("upgrade", REV)
        self._check()


if __name__ == "__main__":
    unittest.main()
