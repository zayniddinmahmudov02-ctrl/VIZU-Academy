"""Migration c9a5e2d7f4b8 (study reminders): upgrade -> downgrade -> upgrade on a throwaway database. Runs only with
VIZU_MIGRATION_TEST_DB_URL (a database of its own, at head): it changes the schema."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "c9a5e2d7f4b8", "b1f7c3a9d2e5"
TABLES = {"push_subscriptions", "reminder_settings", "reminder_sends"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestStudyRemindersMigration(unittest.TestCase):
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
        with patch.multiple(settings, DATABASE_HOST=url.host, DATABASE_PORT=url.port or 5432, DATABASE_NAME=url.database,
                            DATABASE_USER=url.username, DATABASE_PASSWORD=url.password or ""):
            getattr(command, action)(self.cfg, revision)

    def _inspect(self):
        from sqlalchemy import inspect

        return inspect(self.engine)

    def test_upgrade_downgrade_upgrade(self):
        import app.models  # noqa: F401
        from app.models.base import Base

        self._alembic("upgrade", "head")
        self.assertTrue(TABLES <= set(self._inspect().get_table_names()))
        for table in TABLES:  # the model and the migration name the same columns, unique keys and indexes
            inspector = self._inspect()
            model = Base.metadata.tables[table]
            self.assertEqual({c["name"] for c in inspector.get_columns(table)}, {c.name for c in model.columns}, table)
            self.assertEqual({i["name"] for i in inspector.get_indexes(table) if not i.get("duplicates_constraint")},
                             {i.name for i in model.indexes}, table)
            self.assertEqual({u["name"] for u in inspector.get_unique_constraints(table)},
                             {c.name for c in model.constraints if type(c).__name__ == "UniqueConstraint"}, table)
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertFalse(TABLES & set(self._inspect().get_table_names()))
        self._alembic("upgrade", REV)
        self.assertTrue(TABLES <= set(self._inspect().get_table_names()))
