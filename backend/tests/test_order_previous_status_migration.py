"""Migration e7b3d1a94c25 (subscription_orders.previous_status): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head): it changes the schema, so it must never share the database of the other integration tests."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "e7b3d1a94c25", "c4f2a8d6e913"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestOrderPreviousStatusMigration(unittest.TestCase):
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

    def _q(self, sql):
        from sqlalchemy import text

        with self.engine.begin() as c:
            return c.execute(text(sql)).fetchall()

    def _column(self):
        return self._q("SELECT is_nullable, character_maximum_length FROM information_schema.columns "
                       "WHERE table_name = 'subscription_orders' AND column_name = 'previous_status'")

    def test_upgrade_downgrade_upgrade_keeps_orders(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._column(), [("YES", 20)])  # additive: nullable, nothing backfilled
        before = self._q("SELECT count(*) FROM subscription_orders")[0][0]

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._column(), [])
        self.assertEqual(self._q("SELECT count(*) FROM subscription_orders")[0][0], before)  # the orders stay

        self._alembic("upgrade", REV)
        self.assertEqual(self._column(), [("YES", 20)])
        self.assertEqual(self._q("SELECT count(*) FROM subscription_orders WHERE previous_status IS NOT NULL")[0][0], 0)


if __name__ == "__main__":
    unittest.main()
