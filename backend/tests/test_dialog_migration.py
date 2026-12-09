"""Migration c4f2a8d6e913 (VIZU Dialog tables): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head):
it changes the schema, so it must never share the database of the other integration tests. The migration is additive: the downgrade drops only the seven dialog_* tables."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "c4f2a8d6e913", "a3d8f5b2c7e1"
TABLES = {"dialog_topics", "dialog_turns", "dialog_sessions", "dialog_attempts", "dialog_pronunciation_assessments", "dialog_progress", "dialog_settings"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestDialogMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        # no ini file: env.py would run logging.fileConfig() and silence the app's loggers for later tests
        self.cfg = Config()
        self.cfg.set_main_option("script_location", str(root / "alembic"))
        self.engine = create_engine(DB_URL)

    def tearDown(self):
        self._alembic("upgrade", "head")
        self.engine.dispose()

    def _alembic(self, action: str, revision: str) -> None:
        """env.py builds its URL from settings: point it at THIS database, never the shared test DB."""
        from unittest.mock import patch

        from alembic import command
        from sqlalchemy.engine import make_url

        from app.core.config import settings

        url = make_url(DB_URL)
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database, DATABASE_USER=url.username, DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _tables(self) -> set[str]:
        from sqlalchemy import text

        with self.engine.begin() as c:
            return {r[0] for r in c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'dialog\\_%'"))}

    def test_up_down_up_is_additive(self):
        from sqlalchemy import text

        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), TABLES)

        with self.engine.begin() as c:
            before = c.execute(text("SELECT count(*) FROM users")).scalar_one()
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        with self.engine.begin() as c:  # nothing outside the dialog tables was touched
            self.assertEqual(c.execute(text("SELECT count(*) FROM users")).scalar_one(), before)

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), TABLES)

    def test_unique_constraints_survive(self):
        from sqlalchemy import text

        self._alembic("upgrade", "head")
        with self.engine.begin() as c:
            names = {r[0] for r in c.execute(text("SELECT indexname FROM pg_indexes WHERE tablename LIKE 'dialog\\_%'"))}
        self.assertTrue(any("one_active" in n or "active" in n for n in names), names)
        self.assertTrue(any("request" in n for n in names), names)


if __name__ == "__main__":
    unittest.main()
