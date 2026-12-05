"""Migration a8c2d5f1e7b3 (Sprechen per-Teil points): upgrade -> downgrade -> upgrade on a throwaway database (VIZU_MIGRATION_TEST_DB_URL, a
database of its own at head). The new table, its unique key, its two checks and the evaluator index exist after the upgrade, are gone after the
downgrade, and no section row is touched either way."""

import os
import unittest

DB_URL = os.environ.get("VIZU_MIGRATION_TEST_DB_URL")
REV, PREVIOUS_REV = "a8c2d5f1e7b3", "f1d2e8a7c9b4"
TABLE = "mock_speaking_teil_scores"


@unittest.skipUnless(DB_URL, "migration test: set VIZU_MIGRATION_TEST_DB_URL to a dedicated database at head")
class TestSpeakingTeilScoresMigration(unittest.TestCase):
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

    def _state(self):
        exists = bool(self._q("SELECT 1 FROM information_schema.tables WHERE table_name = :t", t=TABLE))
        constraints = {r[0] for r in self._q("SELECT conname FROM pg_constraint WHERE conrelid = to_regclass(:t)", t=TABLE)} if exists else set()
        index = bool(self._q("SELECT 1 FROM pg_indexes WHERE indexname = 'ix_mock_speaking_teil_scores_evaluator_id'"))
        return exists, constraints, index

    def test_upgrade_downgrade_upgrade(self):
        self._alembic("upgrade", "head")
        exists, constraints, index = self._state()
        self.assertTrue(exists and index)
        self.assertTrue({"uq_mock_speaking_teil_scores_section_teil", "ck_mock_speaking_teil_scores_key", "ck_mock_speaking_teil_scores_range"} <= constraints)
        self.assertEqual(self._q("SELECT count(*) FROM " + TABLE)[0][0], 0)  # the upgrade writes no rows — historical sections are left alone
        sections = self._q("SELECT count(*) FROM mock_attempt_sections")[0][0]

        self._alembic("downgrade", PREVIOUS_REV)
        self.assertEqual(self._state(), (False, set(), False))
        self.assertEqual(self._q("SELECT count(*) FROM mock_attempt_sections")[0][0], sections)
        self.assertEqual(self._q("SELECT version_num FROM alembic_version")[0][0], PREVIOUS_REV)

        self._alembic("upgrade", REV)
        exists, constraints, index = self._state()
        self.assertTrue(exists and index)
        self.assertEqual(self._q("SELECT version_num FROM alembic_version")[0][0], REV)

    def test_checks_and_the_foreign_key(self):
        """The CHECKs fire before the foreign key: a bad Teil key / points are CheckViolations, a clean row for a section that does not exist is
        a ForeignKeyViolation — so both the constraints and the key are really there."""
        from sqlalchemy import text
        from sqlalchemy.exc import IntegrityError

        self._alembic("upgrade", "head")
        insert = text(f"INSERT INTO {TABLE} (id, section_id, teil_key, points, max_points, evaluated_at) "
                      "VALUES (gen_random_uuid(), gen_random_uuid(), :k, :p, :m, now())")

        def attempt(key, points, maximum):
            with self.assertRaises(IntegrityError) as c:
                with self.engine.begin() as conn:
                    conn.execute(insert, {"k": key, "p": points, "m": maximum})
            return type(c.exception.orig).__name__

        self.assertEqual(attempt("9", 1, 5), "CheckViolation")  # not a Sprechen Teil
        self.assertEqual(attempt("1.1", 6, 5), "CheckViolation")  # above its maximum
        self.assertEqual(attempt("1.1", -1, 5), "CheckViolation")  # negative
        self.assertEqual(attempt("3", 1, 0), "CheckViolation")  # no maximum
        self.assertEqual(attempt("3", 6, 6), "ForeignKeyViolation")  # valid values, but the section does not exist


if __name__ == "__main__":
    unittest.main()
