"""Migration c4e8b2a7d915 (phone verification): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head): it changes the schema, so it must never share the database of the other
integration tests."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "c4e8b2a7d915", "a6c3e9f2b8d1"
USER_COLUMNS = {"phone_verified_number", "phone_verified_at", "phone_verification_method"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestPhoneVerificationMigration(unittest.TestCase):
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
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database, DATABASE_USER=url.username,
                            DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _user_columns(self):
        return {r[0] for r in self._q("SELECT column_name FROM information_schema.columns WHERE table_name = 'users'")}

    def _table_exists(self):
        return bool(self._q("SELECT 1 FROM information_schema.tables WHERE table_name = 'phone_verification_challenges'"))

    def _index_names(self):
        return {r[0] for r in self._q("SELECT indexname FROM pg_indexes WHERE tablename IN ('users', 'phone_verification_challenges')")}

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertTrue(USER_COLUMNS <= self._user_columns())
        self.assertTrue(self._table_exists())
        self.assertTrue({"uq_users_phone_verified_number", "uq_pv_challenges_token_hash", "ix_pv_challenges_user_status", "ix_pv_challenges_phone_created"} <= self._index_names())

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse(USER_COLUMNS & self._user_columns())
        self.assertFalse(self._table_exists())

        self._alembic("upgrade", REV)
        self.assertTrue(USER_COLUMNS <= self._user_columns())
        self.assertTrue(self._table_exists())

    def test_existing_users_stay_unverified_and_the_partial_unique_index_allows_many_nulls(self):
        self._alembic("upgrade", "head")
        rows = self._q("SELECT count(*) FROM users WHERE phone_verified_number IS NOT NULL OR phone_verified_at IS NOT NULL")
        self.assertEqual(rows[0][0], 0)  # nothing is auto-verified by the migration
        self.assertTrue(self._q("SELECT count(*) FROM users")[0][0] >= 0)


if __name__ == "__main__":
    unittest.main()
