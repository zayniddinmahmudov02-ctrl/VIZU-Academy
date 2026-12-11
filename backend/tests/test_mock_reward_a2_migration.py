"""Migration e8c4a1f7b3d6 (reward product GOETHE_A2): upgrade -> downgrade -> upgrade on the dedicated migration database (VIZU_MIGRATION_TEST_DB_URL).
The A2 rule points at GOETHE_A2 after the upgrade and stays disabled; the downgrade restores the old constraints and sets the product back to NULL."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "e8c4a1f7b3d6", "d5a1f7c3e9b2"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestMockRewardA2Migration(unittest.TestCase):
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

    def _a2_rule(self):
        return self._q("SELECT product, is_enabled, grant_existing, enabled_at FROM mock_reward_rules WHERE course_level = 'A2'")[0]

    def _accepts(self, product: str) -> bool:
        from sqlalchemy.exc import IntegrityError

        try:
            with self.engine.begin() as c:
                from sqlalchemy import text

                c.execute(text("UPDATE mock_reward_rules SET product = :p WHERE course_level = 'A2'"), {"p": product})
                raise _Rollback()
        except _Rollback:
            return True
        except IntegrityError:
            return False

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._a2_rule(), ("GOETHE_A2", False, False, None))  # mapped, still disabled: nothing is granted by deploying
        self.assertEqual(len(self._q("SELECT version_num FROM alembic_version")), 1)
        self.assertTrue(self._accepts("GOETHE_A2"))
        self.assertFalse(self._accepts("NOT_A_PRODUCT"))

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._a2_rule()[0], None)
        self.assertFalse(self._accepts("GOETHE_A2"))  # the old constraint is back
        self.assertTrue(self._accepts("GOETHE_A1"))

        self._alembic("upgrade", REV)
        self.assertEqual(self._a2_rule(), ("GOETHE_A2", False, False, None))
        self.assertTrue(self._accepts("GOETHE_A2"))


class _Rollback(Exception):
    pass


if __name__ == "__main__":
    unittest.main()
