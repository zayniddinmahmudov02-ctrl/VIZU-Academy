"""The official VIZU Wallet economy: every reward of the owner's table (exact amounts), the server-side activity trackers, purchase rewards + refund reversal, paying a course
with VC, the cosmetics shop, the closed cash-out and the new admin / student routes. Database tests need VIZU_WB_TEST_DB_URL; no provider is called, nothing is paid for real."""

import unittest
import uuid
from datetime import datetime, timedelta, timezone

from tests.coin_support import CoinDbCase

OFFICIAL = {  # event type -> exact VC of the owner's table
    "lesson_completed": 10, "daily_login": 2, "streak_7": 20, "crossword_room_completed": 5, "dictionary_words": 1, "music_listening": 5, "movie_completed": 20,
    "modelltest_completed": 10, "book_read": 4, "checkers_match_completed": 3, "battle_match_completed": 3, "video_lesson_watched": 3, "course_purchased": 20, "mock_purchased": 20,
}
T0 = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)


def balance(db, user_id) -> int:
    from app.services.coin import ledger

    return sum(ledger.balances(db, user_id).values())


class TestOfficialRewardTable(CoinDbCase):
    def test_the_migration_seeded_the_exact_official_amounts_inactive(self):
        from sqlalchemy import select

        from app.models.coin import CoinRewardRule
        from app.services.coin import config

        with self.Session() as db:
            rules = {r.event_type: r for r in db.scalars(select(CoinRewardRule).where(CoinRewardRule.code == CoinRewardRule.event_type))}
            self.assertEqual(set(config.OFFICIAL_REWARD_ORDER), set(OFFICIAL))
            for event, amount in OFFICIAL.items():
                self.assertIn(event, rules, event)
                self.assertEqual(int(rules[event].amount), amount, event)
            self.assertEqual((rules["movie_completed"].min_score, rules["book_read"].min_score, rules["video_lesson_watched"].min_score), (95, 10, 90))
            self.assertEqual(rules["daily_login"].daily_limit, 1)

    def test_the_fixed_display_rate(self):
        from app.services.coin import config

        self.assertEqual((config.VC_TO_UZS, config.uzs(10), config.vc_for_uzs(49_000), config.vc_for_uzs(49_001)), (100, 1000, 490, 491))

    def test_the_reward_table_comes_from_the_rules_not_the_browser(self):
        from app.services.coin import activity

        with self.Session() as db:
            table = {row["event_type"]: row for row in activity.reward_table(db)}
            self.assertEqual({k: v["amount"] for k, v in table.items()}, OFFICIAL)
            self.assertTrue(all(not v["is_active"] for v in table.values()))  # seeded inactive: nothing pays until an administrator switches them on
            self.assertEqual(table["lesson_completed"]["amount_uzs"], 1000)

    def test_nothing_is_paid_while_the_official_rules_are_inactive(self):
        from app.services.coin import activity, hooks

        with self.Session() as db:
            u = self.user(db)
            hooks.lesson_completed(db, u.id, uuid.uuid4())
            activity.daily_visit(db, u.id, T0)
            db.commit()
            self.assertEqual(balance(db, u.id), 0)

    def test_the_admin_switch_turns_the_official_rules_on_and_off_with_an_audit_entry(self):
        from sqlalchemy import select

        from app.models.coin import CoinAuditLog, CoinRewardRule
        from app.services.coin import admin as svc

        with self.Session() as db:
            admin = self.user(db, "SUPER_ADMIN")
            self.addCleanup(self._switch_off)
            svc.set_official_rules(db, admin, True, "127.0.0.1")
            on = {r.event_type for r in db.scalars(select(CoinRewardRule).where(CoinRewardRule.code == CoinRewardRule.event_type, CoinRewardRule.code != "dialog_completed", CoinRewardRule.is_active.is_(True)))}
            self.assertEqual(on, set(OFFICIAL))
            svc.set_official_rules(db, admin, False, "127.0.0.1")
            self.assertEqual(db.scalar(select(CoinRewardRule).where(CoinRewardRule.code == CoinRewardRule.event_type, CoinRewardRule.code != "dialog_completed", CoinRewardRule.is_active.is_(True))), None)
            self.assertIsNotNone(db.scalar(select(CoinAuditLog).where(CoinAuditLog.actor_id == admin.id)))

    def _switch_off(self):
        from sqlalchemy import update

        from app.models.coin import CoinRewardRule

        with self.Session() as db:
            db.execute(update(CoinRewardRule).where(CoinRewardRule.code == CoinRewardRule.event_type).values(is_active=False))
            db.commit()


class TestDailyLoginAndStreak(CoinDbCase):
    def test_first_visit_of_the_day_pays_two_vc_once(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "daily_login", 2, daily_limit=1)
            self.assertTrue(activity.daily_visit(db, u.id, T0)["new_day"])
            self.assertFalse(activity.daily_visit(db, u.id, T0 + timedelta(hours=3))["new_day"])  # a refresh / second login the same day
            db.commit()
            self.assertEqual(balance(db, u.id), 2)

    def test_seven_consecutive_days_add_the_twenty_vc_bonus(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "daily_login", 2)
            self.rule(db, "streak_7", 20)
            for day in range(7):
                state = activity.daily_visit(db, u.id, T0 + timedelta(days=day))
                if day < 6:
                    self.assertEqual(balance(db, u.id), 2 * (day + 1), day)
            db.commit()
            self.assertEqual(state["streak"], 7)
            self.assertEqual(balance(db, u.id), 7 * 2 + 20)

    def test_a_missed_day_resets_the_streak(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "daily_login", 2)
            activity.daily_visit(db, u.id, T0)
            activity.daily_visit(db, u.id, T0 + timedelta(days=1))
            self.assertEqual(activity.daily_visit(db, u.id, T0 + timedelta(days=3))["streak"], 1)
            self.assertEqual(activity.streak_state(db, u.id, T0 + timedelta(days=9))["streak"], 0)

    def test_the_day_is_the_tashkent_calendar_day(self):
        from app.services.coin import activity

        late_utc = datetime(2026, 3, 2, 20, 30, tzinfo=timezone.utc)  # 01:30 on 3 March in Tashkent
        self.assertEqual(activity.tashkent_day(late_utc).isoformat(), "2026-03-03")


class TestDictionary(CoinDbCase):
    def test_ten_distinct_words_pay_one_vc_and_repeats_never_count(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "dictionary_words", 1)
            for i in range(9):
                activity.dictionary_word(db, u.id, f"w:{i}")
            self.assertEqual(balance(db, u.id), 0)
            activity.dictionary_word(db, u.id, "w:9")
            for i in range(10):  # the same ten words again
                activity.dictionary_word(db, u.id, f"w:{i}")
            activity.dictionary_word(db, u.id, "   ")
            db.commit()
            self.assertEqual(balance(db, u.id), 1)
            self.assertEqual(activity.progress_summary(db, u.id)["dictionary"], {"words": 10, "next_in": 10})

    def test_a_burst_of_lookups_is_throttled(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "dictionary_words", 1)
            for i in range(30):
                activity.dictionary_word(db, u.id, f"burst:{i}")
            db.commit()
            self.assertEqual(activity.progress_summary(db, u.id)["dictionary"]["words"], 20)  # setting dictionary_words_per_minute
            self.assertEqual(balance(db, u.id), 2)


class TestTrustedPlayback(unittest.TestCase):
    def test_pure_rules(self):
        from app.services.coin.activity import trusted_seconds

        t = T0
        self.assertEqual(trusted_seconds(None, 30, None, t, 45), 0)  # first report
        self.assertEqual(trusted_seconds(0, 30, t, t + timedelta(seconds=30), 45), 30)
        self.assertEqual(trusted_seconds(0, 5000, t, t + timedelta(seconds=30), 45), 30)  # a jump is worth at most the real time
        self.assertEqual(trusted_seconds(100, 40, t, t + timedelta(seconds=30), 45), 0)  # backwards
        self.assertEqual(trusted_seconds(0, 30, t, t + timedelta(seconds=300), 45), 0)  # paused / closed tab
        self.assertEqual(trusted_seconds(0, 30, t, t, 45), 0)  # no time passed


class TestMusic(CoinDbCase):
    def test_every_ten_minutes_of_real_listening_pay_five_vc(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "music_listening", 5)
            song = uuid.uuid4()
            for i in range(0, 601, 30):  # 21 reports, 30 s apart
                activity.listen_beat(db, u.id, song, i, T0 + timedelta(seconds=i))
            self.assertEqual(balance(db, u.id), 5)
            for i in range(630, 1201, 30):
                activity.listen_beat(db, u.id, song, i, T0 + timedelta(seconds=i))
            db.commit()
            self.assertEqual(balance(db, u.id), 10)

    def test_seeking_pausing_and_a_second_song_earn_nothing(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "music_listening", 5)
            a, b = uuid.uuid4(), uuid.uuid4()
            activity.listen_beat(db, u.id, a, 0, T0)
            self.assertEqual(activity.listen_beat(db, u.id, a, 3000, T0 + timedelta(seconds=30))["credited_seconds"], 30)  # skipped ahead: only the 30 real seconds
            self.assertEqual(activity.listen_beat(db, u.id, a, 3030, T0 + timedelta(seconds=600))["credited_seconds"], 30)  # long pause: nothing
            self.assertEqual(activity.listen_beat(db, u.id, b, 10, T0 + timedelta(seconds=620))["credited_seconds"], 30)  # a new song starts a new chain
            self.assertEqual(activity.listen_beat(db, u.id, b, 40, T0 + timedelta(seconds=650))["credited_seconds"], 60)
            self.assertEqual(balance(db, u.id), 0)

    def test_two_streams_at_once_never_add_up(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "music_listening", 5)
            a, b = uuid.uuid4(), uuid.uuid4()
            for i in range(0, 301, 30):  # two tabs alternate songs every 30 s: the single stream row never credits a switch
                activity.listen_beat(db, u.id, a, i, T0 + timedelta(seconds=i))
                activity.listen_beat(db, u.id, b, i, T0 + timedelta(seconds=i + 1))
            self.assertEqual(activity.listen_beat(db, u.id, a, 400, T0 + timedelta(seconds=400))["credited_seconds"], 0)


class TestFilmsVideosBooks(CoinDbCase):
    def test_a_film_pays_twenty_vc_only_at_95_percent_of_real_playback(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "movie_completed", 20, min_score=95)
            film = uuid.uuid4()
            for step in range(0, 901, 50):  # 90 % of a 1000 s film
                activity.film_report(db, u.id, film, step, 1000, T0 + timedelta(seconds=step))
            self.assertEqual(balance(db, u.id), 0)
            self.assertEqual(activity.film_report(db, u.id, film, 950, 1000, T0 + timedelta(seconds=950)), 95)
            activity.film_report(db, u.id, film, 1000, 1000, T0 + timedelta(seconds=1000))
            activity.film_report(db, u.id, film, 1000, 1000, T0 + timedelta(seconds=1050))
            db.commit()
            self.assertEqual(balance(db, u.id), 20)  # once per film

    def test_seeking_to_the_end_of_a_film_pays_nothing(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "movie_completed", 20, min_score=95)
            film = uuid.uuid4()
            activity.film_report(db, u.id, film, 0, 1000, T0)
            for i in range(1, 6):
                activity.film_report(db, u.id, film, 1000, 1000, T0 + timedelta(seconds=i * 5))
            db.commit()
            self.assertEqual(balance(db, u.id), 0)

    def test_a_video_lesson_pays_three_vc_at_90_percent(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "video_lesson_watched", 3, min_score=90)
            video = uuid.uuid4()
            for step in range(0, 81, 10):
                activity.video_lesson_report(db, u.id, video, step, 100, T0 + timedelta(seconds=step))
            self.assertEqual(balance(db, u.id), 0)
            for step in (90, 100):
                activity.video_lesson_report(db, u.id, video, step, 100, T0 + timedelta(seconds=step))
            db.commit()
            self.assertEqual(balance(db, u.id), 3)

    def test_a_book_pays_four_vc_after_ten_pages_that_were_really_read(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "book_read", 4, min_score=10)
            book = uuid.uuid4()
            now = T0
            for page in range(1, 11):  # pages 1..9 read for 10 s each, then the reader is on page 10
                activity.book_report(db, u.id, book, page, 200, now)
                now += timedelta(seconds=10)
            self.assertEqual(balance(db, u.id), 0)  # nine finished pages
            self.assertEqual(activity.book_report(db, u.id, book, 11, 200, now), 10)
            db.commit()
            self.assertEqual(balance(db, u.id), 4)

    def test_flipping_through_pages_quickly_counts_nothing(self):
        from app.services.coin import activity

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "book_read", 4, min_score=10)
            book = uuid.uuid4()
            now = T0
            for page in range(1, 40):
                activity.book_report(db, u.id, book, page, 200, now)
                now += timedelta(seconds=1)
            db.commit()
            self.assertEqual(balance(db, u.id), 0)


class TestGamesAndModelltest(CoinDbCase):
    def test_three_vc_for_each_rated_game_and_ten_for_a_modelltest_once(self):
        from app.services.coin import hooks

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "checkers_match_completed", 3)
            self.rule(db, "battle_match_completed", 3)
            self.rule(db, "modelltest_completed", 10)
            m1, m2 = uuid.uuid4(), uuid.uuid4()
            hooks.checkers_match(db, u.id, m1)
            hooks.checkers_match(db, u.id, m1)  # the same match twice
            hooks.battle_match(db, u.id, m2, "ranked")
            hooks.battle_match(db, u.id, m2, "ranked")
            self.assertEqual(balance(db, u.id), 6)
            hooks.modelltest_completed(db, u.id, "modelltest:1")
            hooks.modelltest_completed(db, u.id, "modelltest:1")
            db.commit()
            self.assertEqual(balance(db, u.id), 16)

    def test_only_rated_normal_matches_are_wired_to_the_hooks(self):
        from pathlib import Path

        app = Path(__file__).resolve().parents[1] / "app"
        checkers = (app / "services" / "games" / "checkers" / "matches.py").read_text(encoding="utf-8")
        battle = (app / "services" / "battle" / "scoring.py").read_text(encoding="utf-8")
        self.assertRegex(checkers, r"m\.rated and m\.finish_reason != \"abandon\"")
        self.assertIn("coin_hooks.checkers_match", checkers)
        self.assertRegex(battle, r"m\.mode == \"ranked\" and m\.finish_reason == \"normal\"")
        self.assertIn("battle_match", battle)


class TestPurchaseRewards(CoinDbCase):
    def order(self, db, user, plan="A1", gateway="manual", amount=49_000, status="PENDING"):
        from app.models.subscription_order import SubscriptionOrder

        o = SubscriptionOrder(user_id=user.id, plan=plan, duration_days=30, base_amount=amount, final_amount=amount, payment_method="UZCARD", status=status,
                              included_levels=["A1"], gateway=gateway)
        db.add(o)
        db.commit()
        db.refresh(o)
        return o

    def test_a_course_purchase_pays_twenty_vc_once_per_order(self):
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "course_purchased", 20)
            o = self.order(db, u)
            self.assertEqual(balance(db, u.id), 0)  # pending: nothing yet
            lifecycle.activate(db, o, None)
            db.commit()
            self.assertEqual(balance(db, u.id), 20)
            lifecycle.activate(db, o, None)  # a repeated approval cannot pay again
            db.commit()
            self.assertEqual(balance(db, u.id), 20)

    def test_a_mock_test_purchase_pays_twenty_vc(self):
        from app.services.coin import hooks
        from app.services.vizu_pay import offers

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "mock_purchased", 20)
            self.rule(db, "course_purchased", 7)
            o = self.order(db, u, plan=offers.ML_PREMIUM_PLAN, amount=99_000)
            self.assertEqual(hooks.order_reward_event(o), "mock_purchased")
            hooks.order_approved(db, o)
            db.commit()
            self.assertEqual(balance(db, u.id), 20)

    def test_admin_grants_vc_paid_and_free_orders_earn_nothing(self):
        from app.services.coin import hooks

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "course_purchased", 20)
            for gateway, amount in (("admin_grant", 49_000), ("vizu_coin", 49_000), ("manual", 0)):
                self.assertIsNone(hooks.order_reward_event(self.order(db, u, gateway=gateway, amount=amount)), gateway)
            self.assertIsNone(hooks.order_reward_event(self.order(db, u, plan="PREMIUM_LEGACY")))

    def test_a_refund_reverses_the_reward_by_a_ledger_reversal(self):
        from sqlalchemy import select

        from app.models.coin import CoinLedgerTransaction
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "course_purchased", 20)
            o = self.order(db, u)
            lifecycle.activate(db, o, None)
            db.commit()
            lifecycle.refund(db, o, None, "test refund")
            db.commit()
            lifecycle.refund(db, o, None, "test refund")  # a second refund call changes nothing
            db.commit()
            self.assertEqual(balance(db, u.id), 0)
            reversals = db.scalars(select(CoinLedgerTransaction).where(CoinLedgerTransaction.user_id == u.id, CoinLedgerTransaction.type == "REVERSAL")).all()
            self.assertEqual(len(reversals), 1)  # history stays: the reward row is not deleted

    def test_a_refund_after_the_vc_were_spent_never_makes_the_balance_negative(self):
        from sqlalchemy import select

        from app.models.coin import CoinShopProduct
        from app.services.coin import shop
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "course_purchased", 20)
            o = self.order(db, u)
            lifecycle.activate(db, o, None)
            self.credit(db, u.id, 10)
            db.commit()
            product = db.scalar(select(CoinShopProduct).where(CoinShopProduct.code == "fon_burgundy"))
            shop.purchase(db, u, product.id, f"k-{uuid.uuid4().hex[:12]}")  # 30 VC: all of it is spent
            lifecycle.refund(db, o, None, "test refund")  # must not raise
            db.commit()
            self.assertEqual(balance(db, u.id), 0)
            self.assertEqual(o.status, "REFUNDED")


class TestCourseWithVc(CoinDbCase):
    def setUp(self):
        super().setUp()
        self.addCleanup(self._cleanup_flags)
        from unittest import mock

        from app.services.coin import config

        patch = mock.patch.object(config, "FULL_VC_PAYMENT_ALLOWED", True)  # the code path stays tested; by default the 50 % rule keeps it closed (test_checkout_vc)
        patch.start()
        self.addCleanup(patch.stop)

    def _cleanup_flags(self):
        from sqlalchemy import delete

        from app.models.coin import CoinVcOffer

        with self.Session() as db:
            db.execute(delete(CoinVcOffer))
            db.commit()

    def enable(self, db, code="A1"):
        from app.services.coin import course_vc

        course_vc.admin_set(db, self.user(db, "SUPER_ADMIN"), code, True)

    def buy(self, db, user, code="A1", confirm=True, key=None):
        from app.services.coin import course_vc

        return course_vc.purchase(db, user, code, key or f"key-{uuid.uuid4().hex[:12]}", confirm)

    def test_an_enabled_course_is_paid_with_vc_in_one_atomic_step(self):
        from app.models.subscription_order import SubscriptionOrder
        from app.services.coin import course_vc

        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 500)
            item = course_vc.list_offers(db, u)["items"][0]
            self.assertEqual((item["code"], item["price_uzs"], item["price_vc"], item["balance_after"]), ("A1", 49_000, 490, 10))
            result = self.buy(db, u)
            self.assertEqual((result["price_vc"], result["repeated"]), (490, False))
            self.assertEqual(balance(db, u.id), 10)
            order = db.get(SubscriptionOrder, uuid.UUID(result["order_id"]))
            self.assertEqual((order.status, order.gateway, order.final_amount), ("APPROVED", "vizu_coin", 0))
            self.assertTrue(course_vc.list_offers(db, u)["items"][0]["owned"])

    def test_the_same_request_twice_pays_once(self):
        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 1000)
            first = self.buy(db, u, key="same-key-12345")
            again = self.buy(db, u, key="same-key-12345")
            self.assertTrue(again["repeated"])
            self.assertEqual(again["order_id"], first["order_id"])
            self.assertEqual(balance(db, u.id), 510)

    def test_insufficient_balance_confirmation_and_ownership_are_enforced(self):
        from fastapi import HTTPException

        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 100)
            for kwargs, code in (({}, "INSUFFICIENT_BALANCE"), ({"confirm": False}, "CONFIRMATION_REQUIRED"), ({"key": "x"}, "IDEMPOTENCY_KEY_INVALID")):
                with self.assertRaises(HTTPException) as ctx:
                    self.buy(db, u, **kwargs)
                self.assertEqual(ctx.exception.detail, code)
                db.rollback()
            self.assertEqual(balance(db, u.id), 100)
            self.credit(db, u.id, 1000)
            self.buy(db, u)
            with self.assertRaises(HTTPException) as ctx:
                self.buy(db, u)
            self.assertEqual(ctx.exception.detail, "OFFER_ALREADY_OWNED")

    def test_only_admin_enabled_course_packages_can_be_bought_everything_else_is_refused(self):
        from fastapi import HTTPException

        from app.services.vizu_pay import offers

        with self.Session() as db:
            u = self.user(db)
            self.enable(db, "A1")
            self.credit(db, u.id, 5000)
            for code in ("A2", "B1", offers.ML_PREMIUM_PLAN, offers.GA1_PLAN, offers.TEACHER_COURSE_PLAN, "ONLINE_LESSON", "PRIVATE_TUTORING", "../x"):
                with self.assertRaises(HTTPException, msg=code) as ctx:
                    self.buy(db, u, code)
                self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (403, "VC_NOT_ALLOWED"), code)
                db.rollback()
            self.assertEqual(balance(db, u.id), 5000)

    def test_the_global_switch_closes_course_payment_with_vc(self):
        from fastapi import HTTPException

        from app.services.coin import settings

        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 1000)
            settings.update(db, self.user(db, "SUPER_ADMIN"), {"course_vc_enabled": False})
            with self.assertRaises(HTTPException) as ctx:
                self.buy(db, u)
            self.assertEqual(ctx.exception.detail, "COURSE_VC_DISABLED")

    def test_the_owner_can_exclude_a_vc_origin_from_course_spending(self):
        from fastapi import HTTPException

        from app.services.coin import settings

        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 600, "PROMO")
            settings.update(db, self.user(db, "SUPER_ADMIN"), {"course_spend_categories": ["EARNED", "PURCHASED"]})
            with self.assertRaises(HTTPException) as ctx:
                self.buy(db, u)
            self.assertEqual(ctx.exception.detail, "INSUFFICIENT_BALANCE")

    def test_a_failure_while_opening_the_course_takes_the_debit_back(self):
        from unittest.mock import patch

        with self.Session() as db:
            u = self.user(db)
            self.enable(db)
            self.credit(db, u.id, 600)
            with patch("app.services.vizu_pay.purchases.activate_course_access", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    self.buy(db, u)
            db.rollback()
            self.assertEqual(balance(db, u.id), 600)

    def test_refunding_a_vc_paid_course_returns_the_vc_and_pays_no_reward(self):
        from app.models.subscription_order import SubscriptionOrder
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.user(db)
            self.rule(db, "course_purchased", 20)
            self.enable(db)
            self.credit(db, u.id, 500)
            order = db.get(SubscriptionOrder, uuid.UUID(self.buy(db, u)["order_id"]))
            self.assertEqual(balance(db, u.id), 10)  # no purchase reward for a VC payment
            lifecycle.refund(db, order, None, "test refund")
            db.commit()
            lifecycle.refund(db, order, None, "test refund")
            db.commit()
            self.assertEqual(balance(db, u.id), 500)


class TestCosmeticsShop(CoinDbCase):
    def product(self, db, code):
        from sqlalchemy import select

        from app.models.coin import CoinShopProduct

        return db.scalar(select(CoinShopProduct).where(CoinShopProduct.code == code))

    def test_the_catalogue_has_the_requested_backgrounds_and_frames_at_the_requested_prices(self):
        from sqlalchemy import select

        from app.models.coin import CoinShopProduct
        from app.services.coin import shop

        with self.Session() as db:
            rows = db.scalars(select(CoinShopProduct).where(CoinShopProduct.category.in_(("BACKGROUND", "FRAME")), CoinShopProduct.code.like("bg\\_%", escape="\\") | CoinShopProduct.code.like("frame\\_%", escape="\\"))).all()
            backgrounds = [p for p in rows if p.category == "BACKGROUND"]
            frames = [p for p in rows if p.category == "FRAME"]
            self.assertEqual((len(backgrounds), len(frames)), (7, 8))
            self.assertEqual({int(p.price_vc) for p in backgrounds}, {30})
            self.assertEqual({int(p.price_vc) for p in frames}, {10})
            for p in rows:
                self.assertTrue(shop.valid_style(p.category, p.delivery_payload["style"]), p.code)
                self.assertEqual(p.per_user_limit, 1)

    def test_four_frames_backgrounds_and_menu_backgrounds_are_on_sale_and_the_old_ones_are_off(self):
        from app.services.coin import shop

        with self.Session() as db:
            for prefix, category in (("avatar", "FRAME"), ("fon", "BACKGROUND"), ("menu", "MENU_BACKGROUND")):
                for colour in ("burgundy", "green", "grau", "diamond"):
                    p = self.product(db, f"{prefix}_{colour}")
                    self.assertEqual((p.category, p.is_active, p.per_user_limit), (category, True, 1), p.code)
                    self.assertTrue(shop.valid_style(category, p.delivery_payload["style"]), p.code)
            for code in ("bg_navy", "bg_emerald", "frame_gold", "frame_seasonal"):
                self.assertFalse(self.product(db, code).is_active, code)  # switched off, not deleted

    def test_a_menu_background_is_bought_equipped_and_reported_beside_the_frame(self):
        from app.services.coin import shop

        with self.Session() as db:
            u = self.user(db)
            menu, frame = self.product(db, "menu_green"), self.product(db, "avatar_diamond")
            self.credit(db, u.id, 40)
            for p in (menu, frame):
                shop.purchase(db, u, p.id, f"k-{uuid.uuid4().hex[:12]}")
                shop.set_equipped(db, u, p.id, True)
            worn = shop.equipped_cosmetics(db, u.id)
            self.assertEqual((worn["menu"]["name"], worn["frame"]["name"], worn["background"]), (menu.name, frame.name, None))
            self.assertEqual(balance(db, u.id), 0)

    def test_style_tokens_are_validated_no_raw_css(self):
        from app.services.coin import shop

        self.assertTrue(shop.valid_style("BACKGROUND", {"kind": "solid", "colors": ["#0b1f4d"], "angle": 0, "tone": "dark"}))
        for bad in ({"kind": "solid", "colors": ["red; background:url(x)"], "angle": 0, "tone": "dark"}, {"kind": "gradient", "colors": ["#000"] * 5, "angle": 0, "tone": "dark"},
                    {"kind": "solid", "colors": ["#0b1f4d"], "angle": 999, "tone": "dark"}, {"kind": "solid", "colors": ["#0b1f4d"], "angle": 0, "tone": "x"}, None, "x"):
            self.assertFalse(shop.valid_style("BACKGROUND", bad), bad)
        self.assertFalse(shop.valid_style("FRAME", {"kind": "ring", "colors": ["#fff", "#000"], "width": 40, "glow": True}))
        dark = {"kind": "solid", "colors": ["#0b1f4d"], "angle": 0, "tone": "dark"}
        self.assertTrue(shop.valid_style("MENU_BACKGROUND", {**dark, "effect": "diamond"}))
        self.assertFalse(shop.valid_style("MENU_BACKGROUND", {**dark, "tone": "light"}))  # the menu writes white and gold on it
        self.assertFalse(shop.valid_style("BACKGROUND", {**dark, "effect": "url(x)"}))

    def test_buy_preview_free_switch_and_no_second_purchase(self):
        from fastapi import HTTPException

        from app.services.coin import shop

        with self.Session() as db:
            u = self.user(db)
            navy, gold = self.product(db, "fon_burgundy"), self.product(db, "fon_green")
            with self.assertRaises(HTTPException) as ctx:  # no VC yet
                shop.purchase(db, u, navy.id, f"k-{uuid.uuid4().hex[:12]}")
            self.assertEqual(ctx.exception.detail, "INSUFFICIENT_BALANCE")
            db.rollback()
            self.credit(db, u.id, 70)
            shop.purchase(db, u, navy.id, f"k-{uuid.uuid4().hex[:12]}")
            shop.purchase(db, u, gold.id, f"k-{uuid.uuid4().hex[:12]}")
            self.assertEqual(balance(db, u.id), 10)
            with self.assertRaises(HTTPException) as ctx:  # one per student
                shop.purchase(db, u, navy.id, f"k-{uuid.uuid4().hex[:12]}")
            self.assertEqual(ctx.exception.detail, "PURCHASE_LIMIT_REACHED")
            db.rollback()
            shop.set_equipped(db, u, navy.id, True)
            self.assertEqual(shop.equipped_cosmetics(db, u.id)["background"]["name"], navy.name)
            shop.set_equipped(db, u, gold.id, True)  # switching costs nothing and keeps one background on
            self.assertEqual(shop.equipped_cosmetics(db, u.id)["background"]["name"], gold.name)
            self.assertEqual(balance(db, u.id), 10)
            self.assertEqual(sum(1 for i in shop.inventory(db, u) if i["equipped"]), 1)
            with self.assertRaises(HTTPException) as ctx:  # an item the student does not own cannot be switched on
                shop.set_equipped(db, u, self.product(db, "fon_grau").id, True)
            self.assertEqual(ctx.exception.detail, "ITEM_NOT_OWNED")

    def test_the_owner_can_restrict_which_vc_origin_pays_in_the_shop(self):
        from fastapi import HTTPException

        from app.services.coin import settings, shop

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 100, "PROMO")
            settings.update(db, self.user(db, "SUPER_ADMIN"), {"shop_spend_categories": ["EARNED"]})
            with self.assertRaises(HTTPException) as ctx:
                shop.purchase(db, u, self.product(db, "avatar_burgundy").id, f"k-{uuid.uuid4().hex[:12]}")
            self.assertEqual(ctx.exception.detail, "INSUFFICIENT_BALANCE")

    def test_product_pictures_are_validated_reencoded_and_served_by_random_name(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        import io

        from PIL import Image

        from app.api.dependencies.auth import get_current_user
        from app.main import app

        with self.Session() as db:
            admin, student = self.user(db, "SUPER_ADMIN"), self.user(db)
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        client = TestClient(app)
        buf = io.BytesIO()
        Image.new("RGB", (200, 120), (30, 60, 120)).save(buf, "PNG")
        png = buf.getvalue()

        app.dependency_overrides[get_current_user] = lambda: student
        self.assertEqual(client.post("/api/v1/admin/economy/shop/image", files={"file": ("a.png", png, "image/png")}).status_code, 403)
        app.dependency_overrides[get_current_user] = lambda: admin
        ok = client.post("/api/v1/admin/economy/shop/image", files={"file": ("../../evil name.png", png, "image/png")})
        self.assertEqual(ok.status_code, 200, ok.text)
        url = ok.json()["image_url"]
        self.assertRegex(url, r"^/api/v1/coin-shop/image/[0-9a-f]{32}\.webp$")
        self.assertNotIn("evil", url)
        for name, data, mime in (("x.svg", b"<svg onload=alert(1)/>", "image/svg+xml"), ("x.png", b"not an image at all", "image/png"), ("x.png", png, "text/html"), ("x.png", b"", "image/png")):
            self.assertEqual(client.post("/api/v1/admin/economy/shop/image", files={"file": (name, data, mime)}).status_code, 422, name + mime)
        app.dependency_overrides.pop(get_current_user, None)
        served = client.get(url)  # public like the Medien covers
        self.assertEqual((served.status_code, served.headers["content-type"], served.headers.get("x-content-type-options")), (200, "image/webp", "nosniff"))
        self.assertEqual(Image.open(io.BytesIO(served.content)).format, "WEBP")
        for bad in ("/api/v1/coin-shop/image/..%2f..%2fmain.py", "/api/v1/coin-shop/image/" + "0" * 32 + ".webp", "/api/v1/coin-shop/image/x.png"):
            self.assertIn(client.get(bad).status_code, (404, 422), bad)

    def test_a_cosmetic_product_without_a_valid_style_cannot_be_created(self):
        from fastapi import HTTPException

        from app.services.coin import admin as svc

        with self.Session() as db:
            admin = self.user(db, "SUPER_ADMIN")
            with self.assertRaises(HTTPException):
                svc.create_product(db, admin, {"code": f"x-{uuid.uuid4().hex[:8]}", "name": "x", "category": "BACKGROUND", "price_vc": 5, "delivery_method": "INVENTORY",
                                               "delivery_payload": {"style": {"kind": "solid", "colors": ["url(x)"]}}}, "127.0.0.1")


class TestClosedCashoutAndRoutes(CoinDbCase):
    def test_cashout_stays_closed_and_has_no_withdrawal_start(self):
        from app.services.coin import config, settings

        with self.Session() as db:
            cfg = settings.get_all(db)
            self.assertIs(cfg["cashout_enabled"], False)
            self.assertIs(cfg["cashout_live_payout_enabled"], False)
            self.assertIs(config.DEFAULTS["cashout_enabled"], False)

    def test_new_routes_need_a_login_and_the_admin_ones_a_role(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        app.dependency_overrides.pop(get_current_user, None)
        for method, path in (("POST", "/wallet/daily-visit"), ("GET", "/wallet/progress"), ("GET", "/coin/rewards"), ("GET", "/coin/vc-courses"),
                             ("POST", "/coin/vc-courses/A1/purchase"), ("GET", "/coin-shop/my/equipped"), ("GET", "/admin/economy/reward-events"),
                             ("GET", "/admin/economy/vc-courses"), ("PUT", "/admin/economy/vc-courses/A1"), ("POST", "/admin/economy/reward-rules/official"),
                             ("GET", "/admin/economy/reports/rewards.csv")):
            self.assertIn(client.request(method, "/api/v1" + path, json={}).status_code, (401, 403), path)
        with self.Session() as db:
            student = self.user(db)
        app.dependency_overrides[get_current_user] = lambda: student
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        for method, path in (("GET", "/admin/economy/reward-events"), ("GET", "/admin/economy/vc-courses"), ("PUT", "/admin/economy/vc-courses/A1"),
                             ("POST", "/admin/economy/reward-rules/official"), ("GET", "/admin/economy/reports/rewards.csv")):
            self.assertEqual(client.request(method, "/api/v1" + path, json={"enabled": True, "active": True}).status_code, 403, path)

    def test_a_student_reads_the_reward_table_and_pays_with_vc_over_http(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from unittest import mock

        from app.main import app
        from app.services.coin import config, course_vc

        patch = mock.patch.object(config, "FULL_VC_PAYMENT_ALLOWED", True)
        patch.start()
        self.addCleanup(patch.stop)
        with self.Session() as db:
            u = self.user(db)
            course_vc.admin_set(db, self.user(db, "SUPER_ADMIN"), "A1", True)
            self.credit(db, u.id, 600)
        self.addCleanup(lambda: self._clear_flag())
        app.dependency_overrides[get_current_user] = lambda: u
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        client = TestClient(app)
        table = client.get("/api/v1/coin/rewards").json()
        self.assertEqual({r["event_type"]: r["amount"] for r in table["items"]}, OFFICIAL)
        self.assertEqual(client.post("/api/v1/coin/vc-courses/A1/purchase", json={"idempotency_key": "http-key-12345", "confirm": False}).status_code, 422)
        self.assertEqual(client.post("/api/v1/coin/vc-courses/A1/purchase", json={"idempotency_key": "http-key-12345", "confirm": True, "price": 1}).status_code, 422)  # extra field
        ok = client.post("/api/v1/coin/vc-courses/A1/purchase", json={"idempotency_key": "http-key-12345", "confirm": True})
        self.assertEqual((ok.status_code, ok.json()["price_vc"]), (200, 490))
        self.assertEqual(client.get("/api/v1/wallet/summary").json()["total"], 110)
        self.assertEqual(client.post("/api/v1/wallet/daily-visit").status_code, 200)

    def _clear_flag(self):
        from sqlalchemy import delete

        from app.models.coin import CoinVcOffer

        with self.Session() as db:
            db.execute(delete(CoinVcOffer))
            db.commit()

    def test_history_filters_by_date_and_type_and_paginates(self):
        from app.services.coin import wallet

        with self.Session() as db:
            u = self.user(db)
            for _ in range(5):
                self.credit(db, u.id, 3)
            page = wallet.transactions(db, u.id, 1, 2)
            self.assertEqual((page["total"], len(page["items"])), (5, 2))
            future = datetime.now(timezone.utc) + timedelta(days=1)
            self.assertEqual(wallet.transactions(db, u.id, date_from=future)["total"], 0)
            self.assertEqual(wallet.transactions(db, u.id, date_to=future)["total"], 5)
            self.assertEqual(wallet.summary(db, u.id)["total_uzs"], 1500)


if __name__ == "__main__":
    unittest.main()
