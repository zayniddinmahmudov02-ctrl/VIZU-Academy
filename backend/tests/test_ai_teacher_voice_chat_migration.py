"""Migration d1f6a3c9e8b2 (ai_teacher_voice_usage): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL
(a database of its own, at head): it changes the schema, so it must never share the database of the other integration tests."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d1f6a3c9e8b2", "e8c4a1f7b3d6"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestAiTeacherVoiceChatMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        self.cfg = Config()  # no ini file: env.py would run logging.fileConfig() and silence the app's loggers for later tests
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
            return c.execute(text(sql), params).all()

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._q("select to_regclass('public.ai_teacher_voice_usage')")[0][0], "ai_teacher_voice_usage")
        constraints = {r[0] for r in self._q("select conname from pg_constraint where conrelid = 'ai_teacher_voice_usage'::regclass")}
        self.assertIn("uq_ai_teacher_voice_usage_user_day", constraints)
        self.assertIn("ck_ai_teacher_voice_usage_seconds", constraints)
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertIsNone(self._q("select to_regclass('public.ai_teacher_voice_usage')")[0][0])
        self.assertIn(("ai_teacher_usage",), self._q("select tablename from pg_tables where tablename = 'ai_teacher_usage'"))  # nothing else touched
        self._alembic("upgrade", REV)
        self.assertEqual(self._q("select to_regclass('public.ai_teacher_voice_usage')")[0][0], "ai_teacher_voice_usage")
        self.assertEqual(self._q("select version_num from alembic_version")[0][0], REV)


if __name__ == "__main__":
    unittest.main()
