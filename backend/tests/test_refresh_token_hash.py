"""Refresh tokens are stored as SHA-256 digests (a leaked table is not a set of working logins); rows issued before
this change hold the raw token and keep working. Mocked Session, no database."""

import unittest
import uuid
from datetime import datetime, timedelta
from unittest.mock import MagicMock

from app.repositories.refresh_token.repository import RefreshTokenRepository, token_digest


def _lookup_values(db) -> set[str]:
    stmt = db.execute.call_args.args[0]
    compiled = stmt.compile()
    return {v for v in compiled.params.values() if isinstance(v, (list, tuple, set)) for v in v} | {
        v for v in compiled.params.values() if isinstance(v, str)
    }


class TestRefreshTokenHash(unittest.TestCase):
    def test_issue_stores_only_the_digest(self):
        db = MagicMock()
        RefreshTokenRepository(db).issue(str(uuid.uuid4()), "raw-token-value", datetime.utcnow() + timedelta(days=1))
        stored = db.add.call_args.args[0].token
        self.assertEqual(stored, token_digest("raw-token-value"))
        self.assertNotIn("raw-token-value", stored)
        self.assertTrue(stored.startswith("sha256:"))

    def test_lookup_accepts_digest_of_the_token_and_legacy_raw_rows(self):
        db = MagicMock()
        RefreshTokenRepository(db).get_by_token("raw-token-value")
        self.assertEqual(_lookup_values(db), {token_digest("raw-token-value"), "raw-token-value"})

    def test_a_presented_digest_never_matches_a_stored_digest(self):
        db = MagicMock()
        leaked = token_digest("raw-token-value")  # what a database leak would show
        RefreshTokenRepository(db).get_by_token(leaked)
        values = _lookup_values(db)
        self.assertNotIn(leaked, values)
        self.assertEqual(values, {token_digest(leaked)})


if __name__ == "__main__":
    unittest.main()
