"""Migration e1f6b3a9c8d4 (free Mock Modelltest rewards): upgrade -> downgrade -> upgrade on the dedicated migration database
(VIZU_MIGRATION_TEST_DB_URL). The seed is inert (medals inactive, rules disabled); an earned seeded medal survives a downgrade."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "e1f6b3a9c8d4", "d7a3c5e9b1f2"
TABLES = {"mock_reward_rules", "mock_reward_entitlements", "mock_reward_events"}
KEYS = {"level-a1", "level-a2", "level-b1", "level-b2", "level-c1"}


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestMockRewardsMigration(unittest.TestCase):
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
        self._q("DELETE FROM users WHERE email LIKE 'mrmig-%@test.local'")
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

    def _tables(self):
        return {r[0] for r in self._q("SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'mock_reward_%'")}

    def _seed(self):
        medals = self._q("SELECT key, is_active, condition_type, reward_type FROM achievements WHERE key LIKE 'level-%'")
        rules = self._q("SELECT course_level, product, is_enabled, grant_existing, enabled_at FROM mock_reward_rules ORDER BY course_level")
        return medals, rules

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        self.assertEqual(self._tables(), TABLES)
        self.assertEqual(len(self._q("SELECT version_num FROM alembic_version")), 1)
        medals, rules = self._seed()
        self.assertEqual({m[0] for m in medals}, KEYS)
        self.assertTrue(all(not m[1] and m[2] == "LEVEL_COURSE_COMPLETED" and m[3] == "NONE" for m in medals))  # inactive, no discount
        self.assertEqual([(r[0], r[1]) for r in rules], [("A1", "GOETHE_A1"), ("A2", "GOETHE_A2"), ("B1", "MULTILEVEL"), ("B2", "MULTILEVEL"), ("C1", "MULTILEVEL")])
        self.assertTrue(all(not r[2] and not r[3] and r[4] is None for r in rules))  # disabled, nothing granted by deploying
        self.assertEqual(self._q("SELECT count(*) FROM mock_reward_entitlements")[0][0], 0)
        constraints = {r[0] for r in self._q("SELECT conname FROM pg_constraint WHERE conname LIKE '%mock_reward%'")}
        self.assertIn("uq_mock_reward_user_level", constraints)
        self.assertIn("ck_mock_reward_ent_status", constraints)

        starter_before = self._q("SELECT count(*) FROM achievements WHERE key = 'starter'")[0][0]
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._tables(), set())
        self.assertEqual(self._q("SELECT count(*) FROM achievements WHERE key LIKE 'level-%'")[0][0], 0)  # nobody earned them
        self.assertEqual(self._q("SELECT count(*) FROM achievements WHERE key = 'starter'")[0][0], starter_before)  # existing medals untouched

        self._alembic("upgrade", REV)
        self.assertEqual(self._tables(), TABLES)
        self.assertEqual({m[0] for m in self._seed()[0]}, KEYS)

    def test_a_downgrade_keeps_a_medal_somebody_earned(self):
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.user import User

        self._alembic("upgrade", "head")
        tag = uuid.uuid4().hex[:8]
        with sessionmaker(bind=self.engine)() as db:
            db.add(User(email=f"mrmig-{tag}@test.local", username=f"mrmig_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                        role="STUDENT", is_banned=False, preferred_language="uz", premium_until=None))
            db.commit()
        self._q("INSERT INTO user_achievements (id, user_id, achievement_id, awarded_at, reward_type, reward_value, reward_offers, reward_status) "
                "SELECT gen_random_uuid(), u.id, a.id, now(), 'NONE', 0, '[]'::jsonb, 'NONE' FROM users u, achievements a "
                "WHERE u.email = :e AND a.key = 'level-a1'", e=f"mrmig-{tag}@test.local")
        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual({r[0] for r in self._q("SELECT key FROM achievements WHERE key LIKE 'level-%'")}, {"level-a1"})  # earned history is kept
        self._q("DELETE FROM user_achievements WHERE achievement_id IN (SELECT id FROM achievements WHERE key = 'level-a1')")
        self._q("DELETE FROM achievements WHERE key = 'level-a1'")
        self._alembic("upgrade", "head")
        self.assertEqual({m[0] for m in self._seed()[0]}, KEYS)


if __name__ == "__main__":
    unittest.main()
