"""Migration f2c9a4e7d1b6 (Coin Shop promo codes): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "f2c9a4e7d1b6", "e7c2a5d9b1f4"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestShopPromoMigration(unittest.TestCase):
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

    def _q(self, sql):
        from sqlalchemy import text

        with self.engine.begin() as c:
            return c.execute(text(sql)).fetchall()

    def _products(self):
        return {r[0]: (r[1], r[2], r[3]) for r in self._q("SELECT (delivery_payload->>'discount_percent')::int, price_vc, category, is_active FROM coin_shop_products WHERE code LIKE 'promo\\_%'")}

    def test_upgrade_downgrade_upgrade_seeds_and_removes_only_the_five_products(self):
        expected = {10: (250, "PROMO", True), 20: (500, "PROMO", True), 30: (650, "PROMO", True), 40: (800, "PROMO", True), 50: (1000, "PROMO", True)}
        self._alembic("upgrade", "head")
        self.assertEqual(self._products(), expected)
        older = "SELECT count(*) FROM coin_shop_products WHERE code LIKE 'bg\\_%' OR code LIKE 'frame\\_%'"  # rows seeded before this migration (later ones leave with the downgrade)
        others = self._q(older)[0][0]
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._products(), {})
        self.assertEqual(self._q(older)[0][0], others)
        self._alembic("upgrade", REV)
        self.assertEqual(self._products(), expected)


if __name__ == "__main__":
    unittest.main()
