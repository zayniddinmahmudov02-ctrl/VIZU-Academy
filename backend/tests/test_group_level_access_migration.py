"""Migration a6c3e9f2b8d1 (table `study_group_level_access`): upgrade -> downgrade -> upgrade on a throwaway database, constraints included. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head)."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "a6c3e9f2b8d1", "d9a3f6b1c8e2"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestGroupLevelAccessMigration(unittest.TestCase):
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

    def _exists(self) -> bool:
        from sqlalchemy import inspect

        return "study_group_level_access" in inspect(self.engine).get_table_names()

    def test_upgrade_downgrade_upgrade(self):
        from sqlalchemy import inspect

        self._alembic("upgrade", "head")
        self.assertTrue(self._exists())
        inspector = inspect(self.engine)
        self.assertEqual({c["name"] for c in inspector.get_columns("study_group_level_access")},
                         {"id", "group_id", "user_id", "level", "starts_at", "ends_at", "created_at", "updated_at"})
        self.assertIn("uq_study_group_level_access", {u["name"] for u in inspector.get_unique_constraints("study_group_level_access")})
        self.assertIn("ix_study_group_level_access_user", {i["name"] for i in inspector.get_indexes("study_group_level_access")})
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse(self._exists())
        self._alembic("upgrade", REV)
        self.assertTrue(self._exists())

    def test_model_matches_the_migration(self):
        from app.models.group_level_access import StudyGroupLevelAccess

        self.assertEqual(StudyGroupLevelAccess.__tablename__, "study_group_level_access")
        names = {c.name for c in StudyGroupLevelAccess.__table__.constraints} | {i.name for i in StudyGroupLevelAccess.__table__.indexes}
        self.assertTrue({"uq_study_group_level_access", "ck_study_group_level_access_window", "ix_study_group_level_access_user"} <= names)


if __name__ == "__main__":
    unittest.main()
