"""VIZU Coin Shop discount promo codes (10 / 20 / 30 / 40 / 50 %): buying one issues a personal, single-use code of the existing promo system that the checkout applies on top of the
price that is already reduced; only its owner can use it; a refund disables an unused code and is refused for a used one; the catalogue (owner's prices) is seeded by the migration."""

import uuid
from unittest.mock import patch

from fastapi import HTTPException

from tests.coin_support import CoinDbCase

TIERS = {10: 250, 20: 500, 30: 650, 40: 800, 50: 1000}


class TestShopPromoCodes(CoinDbCase):
    def product(self, db, percent=10, price=250, **kw):
        from app.models.coin import CoinShopProduct

        p = CoinShopProduct(code=f"t-{uuid.uuid4().hex[:10]}", name=f"Promo -{percent}%", category="PROMO", price_vc=price, is_active=True,
                            delivery_payload=kw.pop("payload", {"discount_percent": percent}), **kw)
        db.add(p)
        db.commit()
        self.product_ids.append(p.id)
        return p

    def buy(self, db, u, p, quantity=1):
        from app.services.coin import shop

        return shop.purchase(db, u, p.id, f"key-{uuid.uuid4().hex[:12]}", quantity)

    def codes(self, db, user_id):
        from sqlalchemy import select

        from app.models.promo_code import PromoCode

        return list(db.scalars(select(PromoCode).where(PromoCode.assigned_user_id == user_id).order_by(PromoCode.created_at)))

    def test_a_purchase_issues_one_personal_single_use_code_and_debits_the_vc(self):
        from app.services.coin import ledger, shop

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 400)
            order = self.buy(db, u, self.product(db, 20, 300))
            self.assertEqual((order.status, ledger.balances(db, u.id)["EARNED"]), ("COMPLETED", 100))
            (code,) = self.codes(db, u.id)
            self.assertEqual((code.discount_type, code.discount_value, code.max_uses, code.max_uses_per_user, code.product_category, code.approval_status, code.is_active),
                             ("PERCENT", 20, 1, 1, "COURSES", "ACTIVE", True))
            self.assertTrue(code.code.startswith("VC20-") and code.approved_at is not None and code.expires_at is None)
            self.assertEqual(shop.inventory(db, u), [])  # nothing lands in the inventory
            self.assertEqual([(c["code"], c["discount_percent"], c["status"]) for c in shop.my_promo_codes(db, u)], [(code.code, 20, "available")])

    def test_quantity_issues_that_many_different_codes_and_other_students_never_see_them(self):
        from app.services.coin import shop

        with self.Session() as db:
            u, other = self.user(db), self.user(db)
            self.credit(db, u.id, 1000)
            self.buy(db, u, self.product(db, 10, 100), quantity=3)
            codes = self.codes(db, u.id)
            self.assertEqual((len(codes), len({c.code for c in codes})), (3, 3))
            self.assertEqual(shop.my_promo_codes(db, other), [])

    def test_the_code_stacks_on_the_reduced_price_works_for_its_owner_once_and_only_for_courses(self):
        from app.services.vizu_pay import offers as offer_config
        from app.services.vizu_pay.service import VizuPayService

        with self.Session() as db:
            u, other = self.user(db), self.user(db)
            self.credit(db, u.id, 500)
            self.buy(db, u, self.product(db, 30, 200))
            (code,) = self.codes(db, u.id)
            plan = offer_config.OFFER_A1
            if not offer_config.is_purchasable(plan):
                self.skipTest("A1 is not purchasable in this database")
            sale = offer_config.offer(plan)["sale_price"]  # the price the student pays now = already after the normal discount
            pay = VizuPayService(db)
            result = pay.validate_promo(code.code, u, plan)
            self.assertTrue(result["valid"], result)
            self.assertEqual((result["discount_amount"], result["final_amount"]), (sale * 30 // 100, sale - sale * 30 // 100))
            self.assertFalse(pay.validate_promo(code.code, other, plan)["valid"])  # someone else's personal code looks like a missing one
            self.assertEqual(pay.validate_promo(code.code, u, offer_config.OFFER_A1_B1)["valid"], False)  # a package is not a single course level
            self.assertEqual(pay.validate_promo(code.code, u, offer_config.ML_PREMIUM_PLAN)["valid"], False)
            code.used_count = 1
            db.commit()
            self.assertFalse(pay.validate_promo(code.code, u, plan)["valid"])  # single use

    def test_refund_disables_an_unused_code_and_is_refused_for_a_used_one(self):
        from app.services.coin import ledger, shop

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            self.credit(db, u.id, 500)
            p = self.product(db, 10, 250)
            first, second = self.buy(db, u, p), self.buy(db, u, p)
            a, b = self.codes(db, u.id)
            used = a if a.review_note.endswith(str(first.id)) else b
            used.used_count = 1
            db.commit()
            with self.assertRaises(HTTPException) as cm:
                shop.refund_order(db, admin, first.id, "student asked for it")
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (409, "PROMO_ALREADY_USED"))
            db.rollback()
            self.assertEqual(ledger.balances(db, u.id)["EARNED"], 0)  # nothing was given back
            refunded = shop.refund_order(db, admin, second.id, "bought by mistake")
            self.assertEqual((refunded.status, ledger.balances(db, u.id)["EARNED"]), ("REFUNDED", 250))
            statuses = {c["code"]: c["status"] for c in shop.my_promo_codes(db, u)}
            self.assertEqual(sorted(statuses.values()), ["disabled", "used"])

    def test_a_product_without_a_valid_percentage_fails_and_gives_the_vc_back(self):
        from app.services.coin import ledger

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 300)
            p = self.product(db, 10, 100, payload={"discount_percent": 95})
            with self.assertRaises(HTTPException) as cm:
                self.buy(db, u, p)
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (502, "DELIVERY_FAILED"))
            self.assertEqual((ledger.balances(db, u.id)["EARNED"], self.codes(db, u.id)), (300, []))

    def test_a_failed_issue_leaves_no_code_and_no_debit(self):
        from app.services.coin import ledger

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 300)
            p = self.product(db, 10, 100)
            with patch("app.services.coin.shop.secrets.choice", side_effect=RuntimeError("boom")):
                with self.assertRaises(HTTPException):
                    self.buy(db, u, p)
            self.assertEqual((ledger.balances(db, u.id)["EARNED"], self.codes(db, u.id)), (300, []))

    def test_admin_products_of_this_category_need_a_valid_percentage(self):
        from app.services.coin import admin as coin_admin

        base = {"code": "promo_x", "name": "Promo", "category": "PROMO", "price_vc": 100}
        for payload in (None, {}, {"discount_percent": 0}, {"discount_percent": 91}, {"discount_percent": "10"}, {"discount_percent": True}):
            data = dict(base, **({"delivery_payload": payload} if payload is not None else {}))
            with self.assertRaises(HTTPException, msg=str(payload)) as cm:
                coin_admin._product_values(data, partial=False)
            self.assertEqual(cm.exception.detail, "FIELD_INVALID: delivery_payload.discount_percent")
        ok = coin_admin._product_values(dict(base, delivery_payload={"discount_percent": 40}), partial=False)
        self.assertEqual(ok["delivery_payload"], {"discount_percent": 40})

    def test_the_migration_seeds_the_five_owner_priced_products(self):
        from sqlalchemy import select

        from app.models.coin import CoinShopProduct

        with self.Session() as db:
            rows = {p.delivery_payload["discount_percent"]: p for p in db.scalars(select(CoinShopProduct).where(CoinShopProduct.code.like("promo\\_%")))}
            if not rows:
                self.skipTest("the test database is not migrated to the promo products")
            self.assertEqual({k: int(v.price_vc) for k, v in rows.items()}, TIERS)
            self.assertTrue(all(v.category == "PROMO" and v.is_active and v.per_user_limit is None and v.stock is None for v in rows.values()))

    def test_promo_routes_need_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        client = TestClient(app)
        for prefix in ("", "/api/v1"):
            self.assertEqual(client.get(prefix + "/coin-shop/my/promo-codes").status_code, 401, prefix)


if __name__ == "__main__":
    import unittest

    unittest.main()
