"""VIZU Coin hooks inside the learning flows: the wrappers call the reward engine with server-side facts only, a reward problem never breaks the flow (lesson progress, medals, tests),
and with no active rule (the default) the flows pay nothing."""

import uuid
from types import SimpleNamespace
from unittest.mock import patch

from tests.coin_support import CoinDbCase


class TestFlowHooks(CoinDbCase):
    def test_a_medal_award_calls_the_hook_and_survives_a_reward_failure(self):
        from app.services import achievements

        with self.Session() as db:
            u = self.user(db)
            a = SimpleNamespace(key="first-lesson")
            with patch("app.services.coin.hooks.medal_earned") as hook:
                achievements._coin_reward_after_award(db, u.id, a)
            hook.assert_called_once_with(db, u.id, "first-lesson")
            with patch("app.services.coin.hooks.medal_earned", side_effect=RuntimeError("boom")):
                achievements._coin_reward_after_award(db, u.id, a)  # swallowed, the medal stays

    def test_a_medal_reward_is_paid_once_per_medal(self):
        from app.services import achievements
        from app.services.coin import ledger

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, event_type="medal_earned", amount=15)
            for _ in range(3):
                achievements._coin_reward_after_award(db, u.id, SimpleNamespace(key="m-one"))
            achievements._coin_reward_after_award(db, u.id, SimpleNamespace(key="m-two"))
            self.assertEqual(ledger.balances(db, u.id)["EARNED"], 30)

    def test_a_newly_completed_lesson_pays_through_the_hook_and_failures_are_swallowed(self):
        from app.services.lms import progress

        with self.Session() as db:
            u, lesson_id = self.user(db), uuid.uuid4()
            with patch("app.services.coin.hooks.lesson_level", return_value="A1"), patch("app.services.coin.hooks.lesson_completed") as hook:
                progress._coin_lesson_reward(db, u.id, lesson_id)
            hook.assert_called_once_with(db, u.id, lesson_id, "A1")
            with patch("app.services.coin.hooks.lesson_level", side_effect=RuntimeError("boom")):
                progress._coin_lesson_reward(db, u.id, lesson_id)

    def test_with_no_active_rule_the_flows_pay_nothing(self):
        from app.services.coin import hooks, ledger

        with self.Session() as db:
            u = self.user(db)
            hooks.lesson_completed(db, u.id, "L1", "A1")
            hooks.test_completed(db, u.id, "attempt:x", 100, "A1", first_attempt=True)
            hooks.battle_victory(db, u.id, "match-1", "ranked")
            hooks.crossword_room_completed(db, u.id, "att-1", 1, True)
            hooks.medal_earned(db, u.id, "medal")
            hooks.course_completed(db, u.id, "A1")
            db.commit()
            self.assertEqual(sum(ledger.balances(db, u.id).values()), 0)

    def test_a_streak_check_never_raises(self):
        from app.services.coin import hooks

        with self.Session() as db:
            u = self.user(db)
            hooks.learning_streak(db, u.id)  # no activity: nothing happens
            with patch("app.services.learning_activity.summary", side_effect=RuntimeError("boom")):
                hooks.learning_streak(db, u.id)

    def test_the_battle_hook_runs_only_for_a_rewarded_win(self):
        import inspect

        from app.services.battle import scoring

        source = inspect.getsource(scoring.award)
        self.assertIn('result == "win" and total > 0', source)
        self.assertIn("battle_victory", source)

    def test_the_crossword_hook_runs_only_for_a_first_completion(self):
        import inspect

        from app.services.games.crossword import play

        source = inspect.getsource(play._settle)
        before_hook = source.split("coin_hooks.crossword_room_completed")[0]
        self.assertTrue(before_hook.rstrip().splitlines()[-2].strip().startswith("if first:"), "the hook must sit directly under `if first:`")
