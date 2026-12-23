"""Migration e5b7c9d1f3a2 (media_books.access_type 'COURSE' = VIZU-Books Javoni): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "e5b7c9d1f3a2", "d1f6a3c9e8b2"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestEbooksMigration(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from alembic.config import Config
        from sqlalchemy import create_engine

        root = Path(__file__).resolve().parents[1]
        self.cfg = Config()
        self.cfg.set_main_option("script_location", str(root / "alembic"))
        self.engine = create_engine(DB_URL)

    def tearDown(self):
        self._q("DELETE FROM media_books WHERE title LIKE 'MIG-EB-%'")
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

    def _book(self, access: str, level: str | None, price: int | None = None, title: str = "MIG-EB-1"):
        self._q("INSERT INTO media_books (id, title, language, level, access_type, price, is_special_offer, is_featured, status, view_count, preview_pages_count, created_at, updated_at) "
                "VALUES (:id, :t, 'de', :lv, :a, :p, false, false, 'DRAFT', 0, 10, now(), now())", id=uuid.uuid4(), t=title, lv=level, a=access, p=price)

    def test_upgrade_downgrade_upgrade(self):
        from sqlalchemy.exc import IntegrityError

        self._alembic("upgrade", "head")
        self._book("COURSE", "A1")  # no price, a level
        with self.assertRaises(IntegrityError):  # one book per level
            self._book("COURSE", "A1", title="MIG-EB-2")
        with self.assertRaises(IntegrityError):  # a COURSE book needs a level
            self._book("COURSE", None, title="MIG-EB-3")
        with self.assertRaises(IntegrityError):  # PAID still needs a price
            self._book("PAID", None, title="MIG-EB-4")
        self._book("FREE", "A1", title="MIG-EB-5")  # other books may carry the same level tag

        with self.assertRaises(RuntimeError):  # the downgrade refuses while a COURSE book exists
            self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._q("SELECT version_num FROM alembic_version")[0][0], REV)
        self._q("DELETE FROM media_books WHERE access_type = 'COURSE'")
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._q("SELECT version_num FROM alembic_version")[0][0], PREVIOUS_REV)
        with self.assertRaises(IntegrityError):
            self._book("COURSE", "B1", title="MIG-EB-6")
        self._alembic("upgrade", "head")
        self._book("COURSE", "B1", title="MIG-EB-7")


if __name__ == "__main__":
    unittest.main()
