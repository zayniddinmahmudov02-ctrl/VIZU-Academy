"""Migration d8f3a2b6c4e1 (payment events + video invitations): upgrade -> downgrade -> upgrade on a throwaway database
(VIZU_MIGRATION_TEST_DB_URL, a database of its own at head). Three new tables appear and go; orders and rooms are untouched."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "d8f3a2b6c4e1", "c7f4a1e9d3b2"
TABLES = ("payment_transactions", "video_room_invitations", "video_room_invitees")


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestPaymentInvitationsMigration(unittest.TestCase):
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

    def _q(self, sql, **params):
        from sqlalchemy import text

        with self.engine.begin() as c:
            result = c.execute(text(sql), params)
            return result.fetchall() if result.returns_rows else []

    def _tables(self) -> set:
        return {r[0] for r in self._q("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename = ANY(:t)", t=list(TABLES))}

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), set(TABLES))
        orders = self._q("SELECT count(*) FROM subscription_orders")[0][0]
        self.assertEqual(self._q("SELECT count(*) FROM pg_constraint WHERE conname IN ('uq_payment_transactions_event', "
                                 "'uq_video_room_invitations_token', 'uq_video_room_invitee', 'ck_video_room_invitations_max')")[0][0], 4)

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        self.assertEqual(self._q("SELECT count(*) FROM subscription_orders")[0][0], orders)

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), set(TABLES))


if __name__ == "__main__":
    unittest.main()
