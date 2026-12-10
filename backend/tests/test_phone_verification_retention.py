"""Retention of phone verification challenges (services/verification/retention.py) against the test PostgreSQL database."""

import unittest
from datetime import timedelta
from unittest.mock import patch

from tests.test_phone_verification_flow import PhoneVerificationBase


class TestChallengeRetention(PhoneVerificationBase):
    def purge(self):
        from app.services.verification import retention

        with self.Session() as db:
            return retention.purge(db)

    def test_hashes_of_dead_challenges_are_cleared_but_live_ones_are_kept(self):
        live, done = self.make_user(), self.make_user()
        self.start(live, "sms", self.phone())
        self.start(done, "sms", self.phone())
        self.verify(done, self.otp())  # verified challenge: no longer usable
        self.assertEqual(self.purge()["deleted"], 0)
        self.assertIsNotNone(self.challenges(live)[0].code_hash)  # still pending and unexpired
        self.assertIsNone(self.challenges(done)[0].code_hash)
        self.assertEqual(self.challenges(done)[0].status, "verified")  # the audit row stays

    def test_telegram_token_hash_is_cleared_after_the_link_expired_long_ago(self):
        uid = self.make_user()
        self.tg_start(uid, self.phone())
        self.assertIsNotNone(self.challenges(uid)[0].token_hash)
        self.age(uid, expire=True)  # expired one hour ago: still inside the 24 h grace
        self.purge()
        self.assertIsNotNone(self.challenges(uid)[0].token_hash)
        from sqlalchemy import update

        from app.models.phone_verification_challenge import PhoneVerificationChallenge as C

        with self.Session() as db:
            db.execute(update(C).where(C.user_id == uid).values(expires_at=C.expires_at - timedelta(hours=30)))
            db.commit()
        self.assertGreaterEqual(self.purge()["secrets_cleared"], 1)
        self.assertIsNone(self.challenges(uid)[0].token_hash)

    def test_old_rows_are_deleted_after_the_retention_days_and_the_account_keeps_its_verified_number(self):
        from sqlalchemy import update

        from app.models.phone_verification_challenge import PhoneVerificationChallenge as C

        uid = self.make_user()
        phone = self.phone()
        self.start(uid, "sms", phone)
        self.verify(uid, self.otp())
        with self.Session() as db:
            db.execute(update(C).where(C.user_id == uid).values(created_at=C.created_at - timedelta(days=400)))
            db.commit()
        with patch("app.services.verification.retention.settings.PHONE_VERIFICATION_RETENTION_DAYS", 0):
            self.purge()
        self.assertEqual(len(self.challenges(uid)), 1)  # 0 = keep forever
        self.assertGreaterEqual(self.purge()["deleted"], 1)  # default 365 days
        self.assertEqual(self.challenges(uid), [])
        self.assertEqual(self.user(uid).phone_verified_number, phone)
        self.assertIsNotNone(self.user(uid).phone_verified_at)

    def test_tick_runs_at_most_once_per_interval(self):
        from app.services.verification import retention

        calls = []
        with patch.object(retention, "purge", side_effect=lambda db: calls.append(1) or {"secrets_cleared": 0, "deleted": 0}), patch.object(retention, "_last_run", 0.0):
            retention.tick(None)
            retention.tick(None)
        self.assertEqual(len(calls), 1)


class TestDuplicateReport(PhoneVerificationBase):
    def test_report_lists_shared_numbers_masked_and_changes_nothing(self):
        import json

        from app.scripts import phone_verification_audit as audit

        phone = self.phone()
        a, b = self.make_user(phone), self.make_user(phone, role="TEACHER")
        with self.Session() as db:
            report = audit.duplicates(db)
        text = json.dumps(report)
        self.assertNotIn(phone, text)
        mine = [g for g in report["shared_numbers"] if g["number"] == audit._mask(phone)]
        self.assertTrue(mine)
        refs = {acc["ref"] for g in mine for acc in g["accounts"]}
        self.assertTrue({str(a)[:8], str(b)[:8]} <= refs)
        self.assertFalse(any(g["verified_anywhere"] for g in mine))
        self.assertIsNone(self.user(a).phone_verified_at)


if __name__ == "__main__":
    unittest.main()
