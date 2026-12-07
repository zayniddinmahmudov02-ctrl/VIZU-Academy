"""Migration b5e1c8a2d7f3 (VIZU Coin): upgrade -> downgrade -> upgrade on a throwaway database. Checks that the economy starts EMPTY (no wallets, no VC for existing users, no exchange
rate, no settings row, only inactive example rules), that the ledger triggers exist, that the downgrade removes only coin objects and that nothing outside the coin tables changes.
Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its own)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "b5e1c8a2d7f3", "a9d4e7c1b3f6"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database")
class TestCoinMigration(unittest.TestCase):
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

    def _coin_tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'coin\\_%'")}

    def _other_tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name NOT LIKE 'coin\\_%'")}

    def test_upgrade_downgrade_upgrade(self):
        import app.models  # noqa: F401
        from app.models import Base

        # tables of the later wallet-economy migration (d4b7f1a9c6e2, own test: test_wallet_economy_migration) are not part of this revision
        expected = {t for t in Base.metadata.tables if t.startswith("coin_")} - {"coin_activity_progress", "coin_vc_offers"}
        self.assertEqual(len(expected), 22)

        self._alembic("upgrade", "head")
        self._alembic("downgrade", REV)
        self.assertEqual(self._coin_tables(), expected)
        # the economy starts empty: nothing is given to anybody
        for table in ("coin_wallets", "coin_ledger_accounts", "coin_ledger_transactions", "coin_ledger_entries", "coin_reward_events", "coin_packages", "coin_shop_products",
                      "coin_purchase_orders", "coin_redemption_requests", "coin_exchange_rates", "coin_feature_settings", "coin_admin_permissions", "coin_payout_accounts"):
            self.assertEqual(self._q(f"SELECT count(*) FROM {table}")[0][0], 0, table)
        rules = self._q("SELECT is_active FROM coin_reward_rules")
        self.assertEqual(len(rules), 7)
        self.assertEqual({r[0] for r in rules}, {False})  # example rules are inactive until an administrator turns them on
        # the ledger is protected inside the database
        triggers = {r[0] for r in self._q("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal AND tgrelid::regclass::text LIKE 'coin\\_%'")}
        self.assertGreaterEqual(len(triggers), 4)
        # money cannot be negative or unbalanced even for raw SQL
        from sqlalchemy.exc import DBAPIError

        with self.assertRaises(DBAPIError):
            self._q("INSERT INTO coin_ledger_accounts (id, kind, code, user_id, balance) VALUES (gen_random_uuid(), 'USER', 'EARNED', gen_random_uuid(), -1)")

        others, users = self._other_tables(), self._q("SELECT count(*) FROM users")[0][0]
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._coin_tables(), set())
        self.assertEqual(self._other_tables(), others)  # no other table was created or dropped
        self.assertEqual(self._q("SELECT count(*) FROM users")[0][0], users)
        self.assertEqual(self._q("SELECT count(*) FROM pg_proc WHERE proname LIKE 'coin\\_%'")[0][0], 0)  # the trigger functions went with it

        self._alembic("upgrade", REV)
        self.assertEqual(self._coin_tables(), expected)
        self.assertEqual(self._q("SELECT count(*) FROM coin_reward_rules")[0][0], 7)


if __name__ == "__main__":
    unittest.main()
