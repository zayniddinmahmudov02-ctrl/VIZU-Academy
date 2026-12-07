"""Migration d4b7f1a9c6e2 (VIZU Wallet economy): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d4b7f1a9c6e2", "b5e1c8a2d7f3"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestWalletEconomyMigration(unittest.TestCase):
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

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_name IN ('coin_activity_progress', 'coin_vc_offers')")}

    def _seeded(self):
        rules = self._q("SELECT count(*) FROM coin_reward_rules WHERE code = event_type AND event_type IN ('daily_login', 'dictionary_words', 'music_listening', 'movie_completed', "
                        "'modelltest_completed', 'book_read', 'checkers_match_completed', 'battle_match_completed', 'video_lesson_watched', 'course_purchased', 'mock_purchased')")[0][0]
        products = self._q("SELECT count(*) FROM coin_shop_products WHERE category IN ('BACKGROUND', 'FRAME') AND (code LIKE 'bg\\_%' OR code LIKE 'frame\\_%')")[0][0]
        return rules, products

    def test_upgrade_downgrade_upgrade_is_additive_and_creates_no_balance(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), {"coin_activity_progress", "coin_vc_offers"})
        self.assertEqual(self._seeded(), (11, 15))
        self.assertEqual(self._q("SELECT count(*) FROM coin_reward_rules WHERE is_active AND code = event_type AND event_type = 'daily_login'")[0][0], 0)  # seeded inactive
        wallets, entries = self._q("SELECT count(*) FROM coin_wallets")[0][0], self._q("SELECT count(*) FROM coin_ledger_entries")[0][0]

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        self.assertEqual(self._seeded(), (0, 0))
        self.assertEqual((self._q("SELECT count(*) FROM coin_wallets")[0][0], self._q("SELECT count(*) FROM coin_ledger_entries")[0][0]), (wallets, entries))

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), {"coin_activity_progress", "coin_vc_offers"})
        self.assertEqual(self._seeded(), (11, 15))
        self.assertEqual((self._q("SELECT count(*) FROM coin_wallets")[0][0], self._q("SELECT count(*) FROM coin_ledger_entries")[0][0]), (wallets, entries))  # no starting VC for anybody


if __name__ == "__main__":
    unittest.main()
