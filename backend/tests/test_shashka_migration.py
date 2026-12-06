"""Migration f2a8c4d6e1b9 (Shashka: game length, bot matches): upgrade -> downgrade -> upgrade on the dedicated migration database
(VIZU_MIGRATION_TEST_DB_URL). Existing games keep their rows; the downgrade removes only bot matches."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "f2a8c4d6e1b9", "e1f6b3a9c8d4"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestShashkaMigration(unittest.TestCase):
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
        self._q("DELETE FROM checkers_matches WHERE white_id IN (SELECT id FROM users WHERE email LIKE 'shmig-%@test.local')")
        self._q("DELETE FROM users WHERE email LIKE 'shmig-%@test.local'")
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

    def _columns(self, table):
        return {r[0] for r in self._q("SELECT column_name FROM information_schema.columns WHERE table_name = :t", t=table)}

    def _user(self):
        tag = uuid.uuid4().hex[:8]
        self._q("INSERT INTO users (id, email, username, password_hash, is_active, is_verified, is_superuser, role, is_banned, preferred_language) "
                "VALUES (gen_random_uuid(), :e, :u, 'x', true, true, false, 'STUDENT', false, 'uz')", e=f"shmig-{tag}@test.local", u=f"shmig_{tag}")
        return self._q("SELECT id FROM users WHERE email = :e", e=f"shmig-{tag}@test.local")[0][0]

    def _insert_match(self, mode, white, board, bot_level=None):
        self._q("INSERT INTO checkers_matches (id, mode, status, white_id, board, bot_level, positions) VALUES (gen_random_uuid(), :m, 'finished', :w, :b, :l, '{}'::jsonb)",
                m=mode, w=white, b=board, l=bot_level)

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertLessEqual({"time_minutes", "bot_level"}, self._columns("checkers_matches"))
        self.assertIn("minutes", self._columns("checkers_queue"))
        user = self._user()
        self._insert_match("bot", user, "." * 32, 2)
        self._insert_match("friendly", user, "b" * 20 + "." * 10 + "w" * 20)  # a game of the first edition
        with self.assertRaises(Exception):
            self._insert_match("bot", user, "." * 32, 9)  # bot_level 1..3 only
        with self.assertRaises(Exception):
            self._insert_match("tournament", user, "." * 32)

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse({"time_minutes", "bot_level"} & self._columns("checkers_matches"))
        self.assertNotIn("minutes", self._columns("checkers_queue"))
        modes = [r[0] for r in self._q("SELECT mode FROM checkers_matches WHERE white_id = :w", w=user)]
        self.assertEqual(modes, ["friendly"])  # the bot match is gone, the first edition game stays
        with self.assertRaises(Exception):
            self._insert_match("bot", user, "." * 32)  # the old constraint is back

        self._alembic("upgrade", REV)
        self.assertLessEqual({"time_minutes", "bot_level"}, self._columns("checkers_matches"))
        self.assertEqual(len(self._q("SELECT version_num FROM alembic_version")), 1)


if __name__ == "__main__":
    unittest.main()
