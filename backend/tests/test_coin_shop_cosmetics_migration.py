"""Migration c7e1a4b9f2d6 (4 frames, 4 backgrounds, 4 menu backgrounds): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL
(a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "c7e1a4b9f2d6", "f3a9c1d7e2b4"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestShopCosmeticsMigration(unittest.TestCase):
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

    def _on_sale(self):
        from sqlalchemy import text

        with self.engine.begin() as c:
            rows = c.execute(text("SELECT category, count(*) FROM coin_shop_products WHERE is_active AND category IN ('FRAME','BACKGROUND','MENU_BACKGROUND') GROUP BY category"))
            return dict(rows.fetchall())

    def test_upgrade_downgrade_upgrade_swaps_the_looks_on_sale(self):
        new, old = {"FRAME": 4, "BACKGROUND": 4, "MENU_BACKGROUND": 4}, {"FRAME": 8, "BACKGROUND": 7}
        self._alembic("upgrade", "head")
        self.assertEqual(self._on_sale(), new)
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._on_sale(), old)
        self._alembic("upgrade", REV)
        self.assertEqual(self._on_sale(), new)


if __name__ == "__main__":
    unittest.main()
