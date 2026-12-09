"""Migration d9a3f6b1c8e2 (coin rule `dialog_completed`, 10 VC, active): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d9a3f6b1c8e2", "e7b3d1a94c25"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestDialogRewardMigration(unittest.TestCase):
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

    def _rule(self):
        from sqlalchemy import text

        with self.engine.begin() as c:
            return c.execute(text("SELECT amount, is_active, repeatable, event_type FROM coin_reward_rules WHERE code = 'dialog_completed'")).fetchall()

    def test_upgrade_downgrade_upgrade_keeps_other_rules(self):
        from sqlalchemy import text

        self._alembic("upgrade", "head")
        self.assertEqual(self._rule(), [(10, True, True, "dialog_completed")])
        with self.engine.begin() as c:
            others = c.execute(text("SELECT count(*) FROM coin_reward_rules WHERE code <> 'dialog_completed'")).scalar()
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._rule(), [])
        with self.engine.begin() as c:
            self.assertEqual(c.execute(text("SELECT count(*) FROM coin_reward_rules")).scalar(), others)
        self._alembic("upgrade", REV)
        self.assertEqual(self._rule(), [(10, True, True, "dialog_completed")])
        self._alembic("upgrade", "head")  # idempotent insert: running the step again changes nothing
        self.assertEqual(len(self._rule()), 1)


if __name__ == "__main__":
    unittest.main()
