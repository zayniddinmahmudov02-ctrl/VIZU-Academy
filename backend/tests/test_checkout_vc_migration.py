"""Migration a3d8f5b2c7e1 (VIZU Coin part payment at checkout): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "a3d8f5b2c7e1", "f2c9a4e7d1b6"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestCheckoutVcMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        self.cfg = Config()  # no ini file: env.py would run logging.fileConfig()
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

    def _columns(self):
        from sqlalchemy import text

        with self.engine.begin() as c:
            rows = c.execute(text("SELECT column_name, is_nullable, column_default FROM information_schema.columns "
                                  "WHERE table_name = 'subscription_orders' AND column_name IN ('vc_amount', 'vc_discount_amount')")).fetchall()
        return {r[0]: (r[1], r[2]) for r in rows}

    def test_upgrade_downgrade_upgrade_adds_two_not_null_columns_defaulting_to_zero(self):
        self._alembic("upgrade", "head")
        cols = self._columns()
        self.assertEqual(set(cols), {"vc_amount", "vc_discount_amount"})
        self.assertTrue(all(nullable == "NO" and default == "0" for nullable, default in cols.values()))  # every existing order keeps its meaning

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._columns(), {})

        self._alembic("upgrade", REV)
        self.assertEqual(set(self._columns()), {"vc_amount", "vc_discount_amount"})


if __name__ == "__main__":
    unittest.main()
