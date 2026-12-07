"""VIZU Coin reward engine: one reward per real event, rule matching (level / score / activity / window), limits, inactive seeds, the safe hooks, admin preview."""

import unittest
from datetime import datetime, timedelta, timezone

from tests.coin_support import CoinDbCase


class TestRewardPeriods(unittest.TestCase):
    def test_periods_follow_the_tashkent_calendar(self):
        from app.services.coin import rewards

        now = datetime(2026, 12, 9, 20, 30, tzinfo=timezone.utc)  # 01:30 on 10 Dec in Tashkent (a Thursday)
        self.assertEqual(rewards.period_start(now, "day"), datetime(2026, 12, 9, 19, 0, tzinfo=timezone.utc))
        self.assertEqual(rewards.period_start(now, "week"), datetime(2026, 12, 6, 19, 0, tzinfo=timezone.utc))  # Monday 7 Dec 00:00 Tashkent
        self.assertEqual(rewards.period_start(now, "month"), datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc))

    def test_activity_filter(self):
        from app.services.coin import rewards

        self.assertTrue(rewards._activity_matches(None, {"a": 1}))
        self.assertTrue(rewards._activity_matches({"mode": ["ranked", "friendly"]}, {"mode": "ranked"}))
        self.assertFalse(rewards._activity_matches({"mode": "ranked"}, {"mode": "bot"}))
        self.assertFalse(rewards._activity_matches({"mode": "ranked"}, None))


class TestRewards(CoinDbCase):
    def _grant(self, db, uid, ref, event="lesson_completed", **kw):
        from app.services.coin import rewards

        out = rewards.grant(db, uid, event, ref, **kw)
        db.commit()
        return out

    def _earned(self, db, uid):
        from app.services.coin import ledger

        return ledger.balances(db, uid)["EARNED"]

    def test_seeded_example_rules_are_inactive_and_pay_nothing(self):
        from sqlalchemy import func, select

        from app.models.coin import CoinRewardRule

        with self.Session() as db:
            seeded = db.scalar(select(func.count()).select_from(CoinRewardRule).where(CoinRewardRule.code.notlike("t-%"), CoinRewardRule.is_active.is_(True)))
            self.assertEqual(seeded, 0)
            u = self.user(db)
            self.assertIsNone(self._grant(db, u.id, "lesson:seed-check"))
            self.assertEqual(self._earned(db, u.id), 0)

    def test_an_event_pays_once_even_when_repeated(self):
        with self.Session() as db:
            u = self.user(db)
            self.rule(db, amount=12)
            first = self._grant(db, u.id, "lesson:one")
            again = self._grant(db, u.id, "lesson:one")
            other = self._grant(db, u.id, "lesson:two")
            self.assertEqual(first["amount"], 12)
            self.assertIsNone(again)
            self.assertEqual(other["amount"], 12)
            self.assertEqual(self._earned(db, u.id), 24)

    def test_rewards_are_earned_category_and_the_wallet_starts_empty(self):
        from app.services.coin import wallet

        with self.Session() as db:
            u = self.user(db)
            self.assertEqual(wallet.summary(db, u.id)["total"], 0)  # no automatic balance for existing users
            self.rule(db, amount=5)
            self._grant(db, u.id, "lesson:cat")
            s = wallet.summary(db, u.id)
            db.commit()
            self.assertEqual((s["earned"], s["purchased"], s["promotional"]), (5, 0, 0))

    def test_level_score_and_activity_conditions(self):
        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="test_completed", amount=30, min_score=80, level="A1")
            self.assertIsNone(self._grant(db, u.id, "attempt:low", "test_completed", score=79, level="A1"))
            self.assertIsNone(self._grant(db, u.id, "attempt:nolevel", "test_completed", score=95, level="B1"))
            self.assertIsNone(self._grant(db, u.id, "attempt:noscore", "test_completed", score=None, level="A1"))
            self.assertEqual(self._grant(db, u.id, "attempt:ok", "test_completed", score=80, level="A1")["amount"], 30)
            self.rule(db, event_type="battle_victory", amount=7, required_activity={"mode": "ranked"})
            self.assertIsNone(self._grant(db, u.id, "battle:bot", "battle_victory", context={"mode": "bot"}))
            self.assertEqual(self._grant(db, u.id, "battle:rk", "battle_victory", context={"mode": "ranked"})["amount"], 7)

    def test_date_window_and_inactive_rules(self):
        now = datetime.now(timezone.utc)
        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="campaign", amount=9, starts_at=now + timedelta(days=1))
            self.rule(db, event_type="campaign", amount=9, ends_at=now - timedelta(days=1))
            self.rule(db, event_type="campaign", amount=9, is_active=False)
            self.assertIsNone(self._grant(db, u.id, "campaign:x", "campaign"))
            self.rule(db, event_type="campaign", amount=4, starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1))
            self.assertEqual(self._grant(db, u.id, "campaign:y", "campaign")["amount"], 4)

    def test_only_the_best_matching_rule_pays_not_a_sum(self):
        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="medal_earned", amount=5)
            self.rule(db, event_type="medal_earned", amount=25)
            self.assertEqual(self._grant(db, u.id, "medal:a", "medal_earned")["amount"], 25)
            self.assertEqual(self._earned(db, u.id), 25)

    def test_daily_limit_and_max_total_and_once_only_rules(self):
        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="lesson_completed", amount=10, daily_limit=2)
            self.assertIsNotNone(self._grant(db, u.id, "lesson:d1"))
            self.assertIsNotNone(self._grant(db, u.id, "lesson:d2"))
            self.assertIsNone(self._grant(db, u.id, "lesson:d3"))  # the daily limit is used up
            v = self.user(db)
            self.rule(db, event_type="module_completed", amount=10, max_total=25)
            self.assertIsNotNone(self._grant(db, v.id, "module:1", "module_completed"))
            self.assertIsNotNone(self._grant(db, v.id, "module:2", "module_completed"))
            self.assertIsNone(self._grant(db, v.id, "module:3", "module_completed"))  # 30 > 25
            w = self.user(db)
            self.rule(db, event_type="course_completed", amount=50, repeatable=False)
            self.assertIsNotNone(self._grant(db, w.id, "course:A1", "course_completed"))
            self.assertIsNone(self._grant(db, w.id, "course:A2", "course_completed"))

    def test_a_blocked_wallet_earns_nothing(self):
        from app.services.coin import wallet

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, amount=10)
            wallet.get_or_create(db, u.id).status = "FROZEN"
            db.commit()
            self.assertIsNone(self._grant(db, u.id, "lesson:frozen"))
            self.assertEqual(self._earned(db, u.id), 0)

    def test_unknown_event_types_are_a_programming_error(self):
        from app.services.coin import rewards

        with self.Session() as db, self.assertRaises(ValueError):
            rewards.grant(db, self.user(db).id, "made_up", "x")

    def test_hooks_never_break_the_caller_and_never_trust_the_client(self):
        from unittest.mock import patch

        from app.services.coin import hooks

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="test_completed", amount=10, min_score=50)
            self.rule(db, event_type="test_perfect", amount=20)
            with patch("app.services.coin.rewards.grant", side_effect=RuntimeError("boom")):
                hooks.lesson_completed(db, u.id, "L1", "A1")  # swallowed
            hooks.test_completed(db, u.id, "attempt:h1", 100, "A1")
            db.commit()
            self.assertEqual(self._earned(db, u.id), 30)  # test_completed + test_perfect
            hooks.test_completed(db, u.id, "attempt:h1", 100, "A1")  # same attempt again
            db.commit()
            self.assertEqual(self._earned(db, u.id), 30)

    def test_streak_reference_changes_with_a_new_streak(self):
        from datetime import date

        from app.services.coin import hooks

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="streak_7", amount=15)
            hooks.streak(db, u.id, 7, date(2026, 12, 10))
            hooks.streak(db, u.id, 7, date(2026, 12, 10))  # same streak, same day: once
            hooks.streak(db, u.id, 6, date(2026, 12, 11))  # not a multiple of 7
            hooks.streak(db, u.id, 7, date(2026, 12, 25))  # a new streak after a break
            db.commit()
            self.assertEqual(self._earned(db, u.id), 30)

    def test_preview_ignores_limits_and_changes_nothing(self):
        from app.services.coin import rewards

        with self.Session() as db:
            u = self.user(db)
            r = self.rule(db, event_type="challenge_completed", amount=11, daily_limit=1)
            out = rewards.preview(db, "challenge_completed")
            self.assertEqual((out["would_pay"], out["rule"]), (11, r.code))
            self.assertEqual(self._earned(db, u.id), 0)


if __name__ == "__main__":
    unittest.main()
