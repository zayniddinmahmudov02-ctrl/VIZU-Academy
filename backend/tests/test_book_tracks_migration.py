"""Migration f3a9c1d7e2b4 (media_book_tracks): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with VIZU_MIGRATION_TEST_DB_URL
(a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "f3a9c1d7e2b4", "e4b7a1c9d3f5"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestBookTracksMigration(unittest.TestCase):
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

    def _columns(self) -> set:
        from sqlalchemy import inspect

        inspector = inspect(self.engine)
        return {c["name"] for c in inspector.get_columns("media_book_tracks")} if inspector.has_table("media_book_tracks") else set()

    def test_upgrade_downgrade_upgrade(self):
        from app.models.medien import MediaBookTrack

        self._alembic("upgrade", "head")
        self.assertEqual(self._columns(), {c.name for c in MediaBookTrack.__table__.columns})
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._columns(), set())
        self._alembic("upgrade", "head")
        self.assertEqual(self._columns(), {c.name for c in MediaBookTrack.__table__.columns})


if __name__ == "__main__":
    unittest.main()
