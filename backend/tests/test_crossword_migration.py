"""Migration a9d4e7c1b3f6 (Kreuzwortraetsel tables + the 10 seeded city rooms): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own): it changes the schema, so it must never share the database of the other integration tests."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "a9d4e7c1b3f6", "f2a8c4d6e1b9"
TABLES = {"crossword_audio_tracks", "crossword_rooms", "crossword_words", "crossword_progress", "crossword_attempts", "crossword_settings"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database")
class TestCrosswordMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        self.cfg = Config()  # no ini file: env.py would run logging.fileConfig() and silence the app's loggers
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
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database, DATABASE_USER=url.username,
                            DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'crossword_%'")}

    def test_upgrade_downgrade_upgrade(self):
        from sqlalchemy.exc import IntegrityError

        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), TABLES)
        self.assertEqual(self._q("SELECT count(*) FROM crossword_rooms")[0][0], 10)
        self.assertEqual(self._q("SELECT count(*) FROM crossword_words")[0][0], 60)
        self.assertEqual([r[0] for r in self._q("SELECT city FROM crossword_rooms ORDER BY number")][:3], ["Berlin", "München", "Hamburg"])
        self.assertEqual(self._q("SELECT count(*) FROM crossword_rooms WHERE status = 'published' AND layout IS NULL")[0][0], 10)
        self.assertEqual(set(r[0] for r in self._q("SELECT count(*) FROM crossword_words GROUP BY room_id")), {6})
        # the one-active-attempt rule is a database constraint
        index = self._q("SELECT indexdef FROM pg_indexes WHERE indexname = 'uq_crossword_attempts_one_active'")
        self.assertIn("UNIQUE", index[0][0])
        self.assertIn("active", index[0][0])
        with self.assertRaises(IntegrityError):
            self._q("INSERT INTO crossword_rooms (id, number, slug, city, title, status) VALUES (gen_random_uuid(), 1, 'dup', 'X', 'X', 'draft')")

        users_before = self._q("SELECT count(*) FROM users")[0][0]
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        self.assertEqual(self._q("SELECT count(*) FROM users")[0][0], users_before)  # nothing outside the crossword tables is touched

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), TABLES)
        self.assertEqual(self._q("SELECT count(*) FROM crossword_words")[0][0], 60)


if __name__ == "__main__":
    unittest.main()
