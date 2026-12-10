"""Migration d5a1f7c3e9b2 (mandatory verification part 2): upgrade -> downgrade -> upgrade on a throwaway database, additive-only checks, the
append-only trigger, and that no verified state of any user is lost by it. Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its
own, at head)."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d5a1f7c3e9b2", "c4e8b2a7d915"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestPhoneVerificationHardeningMigration(unittest.TestCase):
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
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database, DATABASE_USER=url.username,
                            DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _columns(self, table):
        return {r[0] for r in self._q("SELECT column_name FROM information_schema.columns WHERE table_name = :t", t=table)}

    def _table_exists(self, table):
        return bool(self._q("SELECT 1 FROM information_schema.tables WHERE table_name = :t", t=table))

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertTrue({"delivery_status", "delivery_checked_at"} <= self._columns("phone_verification_challenges"))
        self.assertTrue(self._table_exists("phone_verification_overrides"))
        self.assertTrue(self._q("SELECT 1 FROM pg_trigger WHERE tgname = 'trg_pv_overrides_row_immutable'"))
        self.assertTrue(self._q("SELECT 1 FROM pg_trigger WHERE tgname = 'trg_pv_overrides_truncate_immutable'"))

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse({"delivery_status", "delivery_checked_at"} & self._columns("phone_verification_challenges"))
        self.assertFalse(self._table_exists("phone_verification_overrides"))
        self.assertFalse(self._q("SELECT 1 FROM pg_proc WHERE proname = 'phone_verification_overrides_immutable'"))
        # the previous revision's own objects are untouched by this downgrade
        self.assertTrue(self._table_exists("phone_verification_challenges"))
        self.assertTrue({"phone_verified_number", "phone_verified_at"} <= self._columns("users"))

        self._alembic("upgrade", REV)
        self.assertTrue(self._table_exists("phone_verification_overrides"))

    def test_the_override_table_is_append_only(self):
        from sqlalchemy.exc import DBAPIError

        self._alembic("upgrade", "head")
        row = str(uuid.uuid4())
        self._q(
            "INSERT INTO phone_verification_overrides (id, admin_id, user_id, phone_masked, reason) VALUES (:i, :a, :u, '+998*******01', 'migration test reason')",
            i=row, a=str(uuid.uuid4()), u=str(uuid.uuid4()),
        )
        for statement in ("UPDATE phone_verification_overrides SET reason = 'changed'", f"DELETE FROM phone_verification_overrides WHERE id = '{row}'", "TRUNCATE phone_verification_overrides"):
            with self.assertRaises(DBAPIError, msg=statement):
                self._q(statement)
        self.assertEqual(self._q("SELECT reason FROM phone_verification_overrides WHERE id = :i", i=row)[0][0], "migration test reason")
        # a downgrade is the one deliberate way to drop the history (the table, trigger and function go together)
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse(self._table_exists("phone_verification_overrides"))

    def test_user_verification_state_survives_the_round_trip(self):
        self._alembic("upgrade", "head")
        uid = str(uuid.uuid4())
        phone = "+9989" + str(uuid.uuid4().int)[:8]
        self._q(
            "INSERT INTO users (id, email, username, password_hash, role, is_active, is_verified, is_banned, is_superuser, preferred_language, "
            "phone_verified_number, phone_verified_at, phone_verification_method) VALUES (:i, :e, :n, 'x', 'STUDENT', true, true, false, false, 'uz', :p, now(), 'sms')",
            i=uid, e=f"mig-{uid[:8]}@example.org", n=f"mig_{uid[:8]}", p=phone,
        )
        try:
            self._alembic("downgrade", PREVIOUS_REV)
            self._alembic("upgrade", "head")
            self.assertEqual(self._q("SELECT phone_verified_number, phone_verification_method FROM users WHERE id = :i", i=uid)[0], (phone, "sms"))
        finally:
            self._q("DELETE FROM users WHERE id = :i", i=uid)


if __name__ == "__main__":
    unittest.main()
