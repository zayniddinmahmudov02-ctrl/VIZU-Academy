"""The time-limited A1–C1 action (services/vizu_pay/sale_action.py, owner 2026-12-29): until 2027-01-10 23:59:59 Asia/Tashkent only A1–C1 is sold, at
200 000 (struck 1 000 000, -80 %), with no further discount (promo code, medal, VIZU Coin), and everything comes back by itself afterwards. The server clock and
the configured packages are patched; the database tests (VIZU_WB_TEST_DB_URL) make real orders with a receipt in a temporary folder - no real payment anywhere."""

import asyncio
import io
import tempfile
import unittest
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.core.config import Settings, settings
from app.services.vizu_pay import offers, sale_action
from tests.coin_support import CoinDbCase

TASHKENT = timezone(timedelta(hours=5))
DURING = datetime(2027, 1, 5, 12, 0, tzinfo=TASHKENT)
LAST_SECOND = datetime(2027, 1, 10, 23, 59, 59, tzinfo=TASHKENT)
AFTER = datetime(2027, 1, 11, 0, 0, tzinfo=TASHKENT)
END = Settings.model_fields["SALE_ACTION_ENDS_AT"].default  # the deadline production runs with
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
LEVELS = ["A1", "A2", "B1", "B2", "C1"]

# production's packages on 2026-12-29: code -> (price, struck price, percent, days)
LIVE = {"A1": (49_000, 100_000, 51, 30), "A2": (99_000, 200_000, 50, 45), "B1": (100_000, 200_000, 50, 60), "B2": (200_000, 400_000, 50, 90),
        "C1": (200_000, 400_000, 50, 90), "A1_B1": (200_000, 400_000, 50, 180), "A1_C1": (500_000, 1_000_000, 50, 365), "B2_C1": (300_000, 600_000, 50, 180)}


def live_packages() -> dict:
    return {code: dict(offers.OFFERS[code], sale_price=price, original_price=original, discount_percent=percent, duration_days=days, status="ACTIVE", active=True)
            for code, (price, original, percent, days) in LIVE.items()}


@contextmanager
def at(now: datetime, packages: dict | None = None, ends_at: str = END):
    """The server clock at `now`, the action configured with `ends_at`, the packages as on production."""
    with patch.object(settings, "SALE_ACTION_ENDS_AT", ends_at), patch.object(sale_action, "_now", lambda: now), \
            patch.multiple(offers, _read_overrides=MagicMock(return_value={"levels": {"B2": True, "C1": True}}),
                           _read_packages=MagicMock(return_value=packages or live_packages())):
        yield


def sold() -> dict:
    return {o["code"]: (o["sale_price"], o["original_price"], o["discount_percent"]) for o in offers.list_offers() if o["purchasable"]}


class TestSaleActionOffers(unittest.TestCase):
    def test_the_last_second_is_10_january_23_59_59_in_tashkent(self):
        self.assertEqual(datetime.fromisoformat(END), AFTER)
        with at(LAST_SECOND):
            self.assertTrue(sale_action.active())
        with at(AFTER):
            self.assertFalse(sale_action.active())

    def test_only_a1_c1_is_sold_at_200_000_while_it_runs(self):
        with at(DURING):
            self.assertEqual(sold(), {"A1_C1": (200_000, 1_000_000, 80)})
            self.assertEqual([o["code"] for o in offers.list_offers()], ["A1_C1"])  # the others are not even listed
            for code in LIVE:
                self.assertEqual(offers.is_purchasable(code), code == "A1_C1", code)
            for level in LEVELS:  # every level can still be bought (inside A1–C1): the lesson paywall stays a paywall
                self.assertTrue(offers.level_purchasable(level), level)
            self.assertEqual(offers.offer_levels("A1"), ["A1"])  # existing orders still resolve their package

    def test_the_previous_offers_come_back_by_themselves(self):
        with at(AFTER):
            self.assertEqual(sold(), {code: row[:3] for code, row in LIVE.items()})

    def test_switched_off_a_time_without_offset_or_no_a1_c1_changes_nothing(self):
        for ends_at in ("", "2027-01-02T00:00:00", "bald"):
            with at(DURING, ends_at=ends_at):
                self.assertEqual(sold(), {code: row[:3] for code, row in LIVE.items()}, ends_at)
        without = {code: cfg for code, cfg in live_packages().items() if code != "A1_C1"}
        with at(DURING, packages=without):
            self.assertEqual(set(sold()), set(without))  # never "nothing on sale"

    def test_a_medal_reward_is_not_used_on_the_action_price(self):
        from app.services import achievements

        with patch.object(achievements, "_usable_reward", return_value=None) as usable:
            with at(DURING):
                self.assertEqual(achievements.quote(None, uuid.uuid4(), "A1_C1", 200_000, 0)["final_amount"], 200_000)
                usable.assert_not_called()
            with at(AFTER):
                achievements.quote(None, uuid.uuid4(), "A1_C1", 500_000, 0)
                usable.assert_called_once()


class TestSaleActionOrders(CoinDbCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from app.core.storage.protected_local import ProtectedPaymentProofStorage

        cls.tmp = tempfile.TemporaryDirectory()
        cls.storage = patch.object(ProtectedPaymentProofStorage, "ROOT", Path(cls.tmp.name))
        cls.storage.start()

    @classmethod
    def tearDownClass(cls):
        cls.storage.stop()
        cls.tmp.cleanup()
        super().tearDownClass()

    def order(self, db, user, plan="A1_C1", promo=None, **kwargs):
        from starlette.datastructures import Headers, UploadFile

        from app.services.vizu_pay.service import VizuPayService

        db.info.clear()
        proof = UploadFile(file=io.BytesIO(PNG), filename="chek.png", headers=Headers({"content-type": "image/png"}))
        return asyncio.run(VizuPayService(db).create_order(user, plan=plan, payment_method="UZCARD", promo_code=promo, proof_file=proof, ip=None, **kwargs))

    def quote(self, db, user, plan="A1_C1", promo=None, vc=None):
        from app.services.vizu_pay.service import VizuPayService

        db.info.clear()
        return VizuPayService(db).quote(user, plan, promo, vc)

    def balance(self, db, user) -> int:
        from app.services.coin import ledger

        return sum(ledger.balances(db, user.id)[c] for c in ("EARNED", "PURCHASED", "PROMO"))

    def package_promo(self, db):
        from app.models.promo_code import APPROVAL_ACTIVE, CATEGORY_PACKAGES, PromoCode

        promo = PromoCode(code=f"ACT{uuid.uuid4().hex[:8].upper()}", discount_type="PERCENT", discount_value=10, product_category=CATEGORY_PACKAGES,
                          approval_status=APPROVAL_ACTIVE, approved_at=datetime.now(timezone.utc), is_active=True)
        db.add(promo)
        db.commit()
        return promo

    def assert_refused(self, status, code, call):
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as ctx:
            call()
        self.assertEqual(ctx.exception.status_code, status)
        self.assertIn(code, str(ctx.exception.detail))

    def test_closed_packages_cannot_be_ordered_by_any_link(self):
        with self.Session() as db, at(DURING):
            user = self.user(db)
            for plan in ("A1", "A1_B1", "A2", "B1", "B2", "C1", "B2_C1"):
                self.assert_refused(409, "OFFER_NOT_AVAILABLE", lambda: self.order(db, user, plan))
                self.assert_refused(409, "OFFER_NOT_AVAILABLE", lambda: self.quote(db, user, plan))

    def test_the_price_is_exactly_200_000_whatever_the_student_has(self):
        from app.services.vizu_pay.service import VizuPayError

        with self.Session() as db, at(DURING):
            user = self.user(db)
            self.credit(db, user.id, 5000)
            promo = self.package_promo(db)

            q = self.quote(db, user, promo=promo.code, vc=1000)
            self.assertEqual((q["action"], q["base_amount"], q["original_price"], q["final_amount"], q["payable_amount"]), (True, 200_000, 1_000_000, 200_000, 200_000))
            self.assertEqual((q["promo_error"], q["promo_discount"]), ("PROMO_NOT_IN_ACTION", 0))
            self.assertEqual((q["vc"]["enabled"], q["vc"]["max_vc"], q["vc"]["selected_vc"]), (False, 0, 0))

            self.assert_refused(409, "VC_NOT_ALLOWED_IN_ACTION", lambda: self.order(db, user, vc_amount=10))
            db.rollback()
            with self.assertRaises(VizuPayError):
                self.order(db, user, promo=promo.code)
            db.rollback()

            out = self.order(db, user, expected_price=200_000)
            self.assertEqual((out["base_amount"], out["final_amount"], out["vc_amount"], out["discount_amount"], out["status"]), (200_000, 200_000, 0, 0, "PENDING"))
            self.assertEqual(self.balance(db, user), 5000)
            db.refresh(promo)
            self.assertEqual(promo.used_count, 0)

    def test_a_course_code_cannot_be_redeemed_while_it_runs(self):
        from app.models.promo_code import APPROVAL_ACTIVE, CATEGORY_PACKAGES, PromoCode
        from app.services.vizu_pay.service import VizuPayError, VizuPayService

        with self.Session() as db:
            user = self.user(db)
            promo = PromoCode(code=f"FREE{uuid.uuid4().hex[:8].upper()}", discount_type="FREE_DAYS", discount_value=5, product_category=CATEGORY_PACKAGES,
                              approval_status=APPROVAL_ACTIVE, approved_at=datetime.now(timezone.utc), is_active=True)
            db.add(promo)
            db.commit()
            with at(DURING):
                db.info.clear()
                with self.assertRaises(VizuPayError) as ctx:
                    VizuPayService(db).redeem_promo(promo.code, user, None)
                self.assertIn("PROMO_NOT_IN_ACTION", str(ctx.exception))
                db.rollback()
            db.refresh(promo)
            self.assertEqual(promo.used_count, 0)
            with at(AFTER):
                db.info.clear()
                self.assertEqual(VizuPayService(db).redeem_promo(promo.code, user, None)["days_granted"], 5)

    def test_an_amount_the_student_did_not_see_is_never_recorded(self):
        with self.Session() as db:
            user = self.user(db)
            with at(DURING):
                self.assert_refused(409, "PRICE_CHANGED", lambda: self.order(db, user, expected_price=500_000))
                db.rollback()
            with at(AFTER):  # opened before the deadline, sent after it
                self.assert_refused(409, "PRICE_CHANGED", lambda: self.order(db, user, expected_price=200_000))
                db.rollback()
                self.assertEqual(self.order(db, user, expected_price=500_000)["final_amount"], 500_000)

    def test_after_the_deadline_vc_pay_at_most_half_again(self):
        with self.Session() as db, at(AFTER):
            user = self.user(db)
            self.credit(db, user.id, 6000)
            q = self.quote(db, user, vc=5000)
            self.assertEqual((q["action"], q["base_amount"], q["vc"]["enabled"], q["vc"]["max_vc"], q["payable_amount"]), (False, 500_000, True, 2500, 250_000))
            self.assert_refused(422, "VC_LIMIT_EXCEEDED", lambda: self.order(db, user, vc_amount=2501))
            db.rollback()
            out = self.order(db, user, vc_amount=2500)
            self.assertEqual((out["vc_amount"], out["final_amount"]), (2500, 250_000))

    def test_an_order_keeps_its_price_and_earlier_purchases_keep_their_access(self):
        from app.models.subscription_order import SubscriptionOrder
        from app.services.vizu_pay import purchases
        from app.services.vizu_pay.access import owned_levels

        with self.Session() as db:
            user = self.user(db)
            old = SubscriptionOrder(id=uuid.uuid4(), user_id=user.id, plan="A1", duration_days=30, included_levels=["A1"], base_amount=49_000, discount_amount=0,
                                    final_amount=49_000, currency="UZS", payment_method="UZCARD", status="APPROVED", gateway="manual")
            purchases.activate_course_access(old, datetime.now(timezone.utc))
            db.add(old)
            db.commit()
            with at(DURING):
                db.info.clear()
                self.assertEqual(set(owned_levels(user)), {"A1"})  # A1 is closed for sale, not for its buyer
                order_id = uuid.UUID(self.order(db, user)["id"])  # and the buyer may still move up to A1–C1
            with at(AFTER):
                db.info.clear()
                order = db.get(SubscriptionOrder, order_id)
                self.assertEqual((order.final_amount, order.base_amount, list(order.included_levels), order.status), (200_000, 200_000, LEVELS, "PENDING"))

    def test_the_shop_catalogue_offers_no_vc_on_the_action_price(self):
        from app.services.coin import catalog

        with self.Session() as db:
            user = self.user(db)
            with at(DURING):
                db.info.clear()
                items = {i["key"]: i for i in catalog.catalog(db, user)["items"]}
                self.assertNotIn("offer:A1", items)
                self.assertEqual((items["offer:A1_C1"]["price_uzs"], items["offer:A1_C1"]["max_vc"]), (200_000, 0))
            with at(AFTER):
                db.info.clear()
                items = {i["key"]: i for i in catalog.catalog(db, user)["items"]}
                self.assertEqual((items["offer:A1_C1"]["price_uzs"], items["offer:A1_C1"]["max_vc"]), (500_000, 2500))


if __name__ == "__main__":
    unittest.main()
