"""Migration d7a3c5e9b1f2 (VIZU Dame tables + Battle ledger index): upgrade -> downgrade -> upgrade on the dedicated migration database
(VIZU_MIGRATION_TEST_DB_URL). Existing Battle data must survive both directions."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d7a3c5e9b1f2", "c4e8f1a6d2b9"
TABLES = {"checkers_players", "checkers_words", "checkers_matches", "checkers_moves", "checkers_rating_history", "checkers_queue",
          "checkers_reports", "checkers_settings"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestCheckersMigration(unittest.TestCase):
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

    def _tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'checkers_%'")}

    def test_upgrade_downgrade_upgrade_keeps_battle_data(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), TABLES)
        heads = self._q("SELECT version_num FROM alembic_version")
        self.assertEqual(len(heads), 1)
        uniques = {r[0] for r in self._q("SELECT conname FROM pg_constraint WHERE conname LIKE 'uq_checkers_%'")}
        self.assertTrue({"uq_checkers_moves_match_ply", "uq_checkers_rating_history_user_match", "uq_checkers_queue_user_id", "uq_checkers_matches_room_code"} <= uniques)
        battle_before = self._q("SELECT count(*) FROM battle_points_ledger")[0][0]

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        self.assertEqual(self._q("SELECT count(*) FROM battle_points_ledger")[0][0], battle_before)
        self.assertEqual(self._q("SELECT count(*) FROM pg_indexes WHERE indexname = 'ix_battle_points_ledger_created_at'")[0][0], 0)

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), TABLES)
        self.assertEqual(self._q("SELECT count(*) FROM pg_indexes WHERE indexname = 'ix_battle_points_ledger_created_at'")[0][0], 1)


if __name__ == "__main__":
    unittest.main()
