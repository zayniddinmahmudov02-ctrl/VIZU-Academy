"""VIZU Dialog: small flaws count as correct (`allowed_errors`) and a finished topic pays 10 VC once (coin rule `dialog_completed`, services/coin/hooks.py:dialog_completed).
Pure decision tests need nothing; the reward tests need the migrated test database (VIZU_WB_TEST_DB_URL, head d9a3f6b1c8e2). Providers are mocked, no network call."""

import unittest

from app.services.dialog import answers, config, evaluate, settings_store

from tests.test_dialog_engine import DialogDbCase

TH = {"accept_accuracy": 75, "min_pronunciation": 60, "min_confidence": 30, "max_retries": 3, "allowed_errors": 1}


def rep(heard, target, th=None, conf=0.9):
    return evaluate.judge_repeat(heard, conf, [target], None, None, th or TH)[0]


class TestSmallFlaws(unittest.TestCase):
    def test_one_wrong_or_missing_word_in_a_sentence_of_three_or_more_is_accepted_with_a_hint(self):
        for heard, target in (("wir gehen in park", "Wir gehen in den Park."), ("tom ist beruhigend", "Tom ist berühmt."), ("ich komme usbekistan", "Ich komme aus Usbekistan.")):
            verdict = rep(heard, target)
            self.assertEqual(verdict.outcome, config.ACCEPT, (heard, target))
        self.assertIn("Fast perfekt", rep("wir gehen in park", "Wir gehen in den Park.").de)
        self.assertEqual(rep("ich heiße anna", "Ich heiße Anna.").de, "Das ist richtig!", "a perfect sentence gets no hint")

    def test_strict_mode_and_real_mistakes_still_retry(self):
        self.assertEqual(rep("wir gehen in park", "Wir gehen in den Park.", {**TH, "allowed_errors": 0}).outcome, config.RETRY_PRONUNCIATION)
        self.assertNotEqual(rep("schwere ab", "Schwirr ab!").outcome, config.ACCEPT, "two words: one flaw is half of the sentence")
        self.assertNotEqual(rep("ich komme", "Ich komme aus Usbekistan.").outcome, config.ACCEPT, "two missing words")
        self.assertEqual(rep("usbekistan aus komme ich", "Ich komme aus Usbekistan.").outcome, config.RETRY_ANSWER, "wrong order is still wrong")
        self.assertEqual(rep("", "Ich komme aus Usbekistan.").outcome, config.RETRY_AUDIO)
        self.assertEqual(rep("das ist ein ganz anderer satz", "Ich komme aus Usbekistan.").outcome, config.RETRY_ANSWER)

    def test_lenient_answer_templates_forgive_one_literal_word_but_never_swallow_the_meaning(self):
        self.assertEqual(answers.match_lenient("Ich komme Usbekistan", ["Ich komme aus {country}"]), {"country": "Usbekistan"})
        self.assertEqual(answers.match_lenient("Ich fahre aus Usbekistan", ["Ich komme aus {country}"]), {"country": "Usbekistan"})
        self.assertIsNone(answers.match_lenient("Ich mag Pizza", ["Ich heiße {name}"]), "templates with fewer than 3 literal words are never loosened")
        self.assertIsNone(answers.match_lenient("Ich war nie aus Berlin", ["Ich komme aus {country}"]), "the replaced word is exactly one word")
        self.assertIsNone(answers.match_lenient("", ["Ich komme aus {country}"]))

    def test_judge_answer_uses_the_lenient_match_only_when_allowed(self):
        turn = type("T", (), {"accepted": ["Ich komme aus {country}"], "intent": "origin", "hint_de": "", "hint_uz": "", "slot": "country", "text_de": "Ich komme aus {country}."})()
        loose = evaluate.judge_answer("Ich komme Usbekistan", 0.9, turn, "Woher kommst du?", None, None, TH)[0]
        self.assertEqual((loose.outcome, loose.slots), (config.ACCEPT, {"country": "Usbekistan"}))
        self.assertIn("Fast perfekt", loose.de)
        strict = evaluate.judge_answer("Ich komme Usbekistan", 0.9, turn, "Woher kommst du?", None, None, {**TH, "allowed_errors": 0})[0]
        self.assertEqual(strict.outcome, config.RETRY_ANSWER)

    def test_allowed_errors_is_an_admin_setting_with_a_default_of_one(self):
        self.assertEqual(config.DEFAULTS["allowed_errors"], 1)
        self.assertIn("allowed_errors", config.PRON_KEYS)


class TestDialogReward(DialogDbCase):
    def rule(self, db, active=True):
        from sqlalchemy import select

        from app.models.coin import CoinRewardRule

        rule = db.scalar(select(CoinRewardRule).where(CoinRewardRule.code == "dialog_completed"))
        if rule is None:
            rule = CoinRewardRule(code="dialog_completed", name="VIZU-Dialog yakunlandi (10 VC)", event_type="dialog_completed", amount=10, repeatable=True, priority=0, is_active=active)
            db.add(rule)
        rule.amount, rule.is_active = 10, active
        db.commit()
        return rule

    def balance(self, db, user):
        from app.services.coin import ledger

        return sum(ledger.balances(db, user.id).values())

    def play(self, db, user, topic):
        from app.services.dialog import engine

        view = engine.start(db, user, topic["slug"])
        out = None
        while view.get("student_turn"):
            settings_store.reset_throttles()
            out = self.say(db, user, view, self.perfect(topic, view["student_turn"]))
            view = {"session": view["session"], "student_turn": out["next"]["student_turn"]}
        return out

    def test_a_finished_topic_pays_ten_vc_once_per_topic(self):
        with self.Session() as db:
            self.rule(db)
            user, first, second = self.user(db), self.topic(db, 0), self.topic(db, 1)
            done = self.play(db, user, first)
            self.assertEqual((done["completed"], done["reward_vc"]), (True, 10))
            self.assertEqual(self.balance(db, user), 10)
            again = self.play(db, user, first)  # the same topic again: practice, no second payment
            self.assertTrue(again["completed"])
            self.assertNotIn("reward_vc", again)
            self.assertEqual(self.balance(db, user), 10)
            other = self.play(db, user, second)  # another topic pays again
            self.assertEqual(other["reward_vc"], 10)
            self.assertEqual(self.balance(db, user), 20)

    def test_nothing_is_paid_before_the_last_turn_or_while_the_rule_is_off(self):
        with self.Session() as db:
            self.rule(db, active=False)
            user, topic = self.user(db), self.topic(db, 0)
            done = self.play(db, user, topic)
            self.assertTrue(done["completed"])
            self.assertNotIn("reward_vc", done)
            self.assertEqual(self.balance(db, user), 0)
            self.rule(db, active=True)
            user2, topic2 = self.user(db), self.topic(db, 0)
            from app.services.dialog import engine

            view = engine.start(db, user2, topic2["slug"])
            first = self.say(db, user2, view, self.perfect(topic2, view["student_turn"]))
            self.assertFalse(first["completed"])
            self.assertEqual(self.balance(db, user2), 0)

    def test_a_failing_reward_never_breaks_the_dialogue(self):
        from unittest import mock

        with self.Session() as db:
            self.rule(db)
            user, topic = self.user(db), self.topic(db, 2)
            with mock.patch("app.services.coin.rewards.grant", side_effect=RuntimeError("boom")):
                done = self.play(db, user, topic)
            self.assertTrue(done["completed"])
            self.assertNotIn("reward_vc", done)
            self.assertEqual(self.balance(db, user), 0)

    def test_the_event_type_is_known_and_labelled(self):
        from app.models.coin import REWARD_EVENT_TYPES
        from app.services.coin import config as coin_config

        self.assertIn("dialog_completed", REWARD_EVENT_TYPES)
        self.assertEqual(coin_config.LABELS_UZ["reward.dialog_completed"], "VIZU-Dialog yakunlandi")
        self.assertNotIn("dialog_completed", coin_config.OFFICIAL_REWARD_ORDER, "not switched by the official-rules switch")


if __name__ == "__main__":
    unittest.main()
