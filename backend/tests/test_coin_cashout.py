"""VIZU Coin cash-out: CLOSED by default (server lock + admin flag + prerequisites), no reservation while closed, activation only through the guarded endpoints with the high-risk
permission, eligibility by VC origin, fee / rate / limit arithmetic, reserve / release, review, payout attempts, manual reconciliation, provider callbacks (mock), duplicates, audit.
No real payout exists: the only providers are the manual-bank record and a mock registered by the tests."""

import json
import threading
import unittest
import uuid
from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import patch

from fastapi import HTTPException

from tests.coin_support import CoinDbCase


def http_error(testcase, fn, *args, **kwargs):
    with testcase.assertRaises(HTTPException) as cm:
        fn(*args, **kwargs)
    return cm.exception


class TestComputePure(unittest.TestCase):
    S = {"cashout_min_vc": 100, "cashout_max_vc": 5000, "cashout_daily_limit_vc": 6000, "cashout_monthly_limit_vc": 9000, "cashout_fee_percent_bp": 100, "cashout_fee_fixed_vc": 5,
         "cashout_allow_earned": True, "cashout_allow_purchased": False, "cashout_allow_promotional": False}

    def calc(self, vc=200, available=None, used_day=0, used_month=0, **override):
        from app.services.coin import redemption

        return redemption.compute({**self.S, **override}, Decimal("10"), vc, available or {"EARNED": 1000, "PURCHASED": 1000, "PROMO": 1000}, used_day, used_month)

    def test_fee_is_rounded_up_net_converted_and_rounded_down(self):
        out = self.calc(200)
        self.assertEqual((out["vc_fee"], out["vc_net"], out["uzs_net"]), (7, 193, Decimal("1930.00")))
        self.assertEqual(self.calc(150, cashout_fee_fixed_vc=0)["vc_fee"], 2)  # 1.5 -> 2
        self.assertEqual(self.calc(100, cashout_fee_percent_bp=0, cashout_fee_fixed_vc=0)["vc_fee"], 0)
        from app.services.coin import redemption

        odd = redemption.compute({**self.S, "cashout_fee_fixed_vc": 0, "cashout_fee_percent_bp": 0}, Decimal("0.3333"), 101, {"EARNED": 500, "PURCHASED": 0, "PROMO": 0}, 0, 0)
        self.assertEqual(odd["uzs_net"], Decimal("33.66"))  # 101 * 0.3333 = 33.6633 -> rounded DOWN, never up

    def test_only_allowed_origins_are_used_and_in_order(self):
        out = self.calc(300, {"EARNED": 100, "PURCHASED": 500, "PROMO": 500}, cashout_allow_purchased=True)
        self.assertEqual(out["allocation"], {"EARNED": 100, "PURCHASED": 200})
        self.assertEqual(sum(out["fee_allocation"].values()) + sum(out["net_allocation"].values()), 300)
        err = http_error(self, self.calc, 300, {"EARNED": 100, "PURCHASED": 500, "PROMO": 500})  # purchased / promo are not withdrawable
        self.assertEqual(err.detail, "INSUFFICIENT_ELIGIBLE_BALANCE")

    def test_limits_and_invalid_amounts(self):
        for kwargs, code in (({"vc": 99}, "BELOW_MINIMUM"), ({"vc": 5001}, "ABOVE_MAXIMUM"), ({"vc": 200, "used_day": 5900}, "DAILY_LIMIT_REACHED"),
                             ({"vc": 200, "used_month": 8900}, "MONTHLY_LIMIT_REACHED"), ({"vc": 0}, "AMOUNT_INVALID"), ({"vc": -5}, "AMOUNT_INVALID"), ({"vc": True}, "AMOUNT_INVALID"),
                             ({"vc": 100, "cashout_fee_fixed_vc": 100}, "FEE_EXCEEDS_AMOUNT")):
            with self.subTest(code=code):
                self.assertEqual(http_error(self, self.calc, **kwargs).detail, code)


class TestCashout(CoinDbCase):
    def setUp(self):
        super().setUp()
        from sqlalchemy import delete

        from app.models.coin import CoinExchangeRate

        with self.Session() as db:
            db.execute(delete(CoinExchangeRate))
            db.commit()

    # ---- fixtures ----------------------------------------------------------------------------------------------------------------------------------------------------------

    OPEN = {"cashout_min_vc": 100, "cashout_max_vc": 5000, "cashout_daily_limit_vc": 6000, "cashout_monthly_limit_vc": 9000, "cashout_fee_percent_bp": 100, "cashout_fee_fixed_vc": 5,
            "cashout_allow_earned": True, "cashout_payout_methods": ["bank_transfer"], "cashout_processing_time": "1-3 kun", "cashout_terms": "Shartlar",
            "readiness_legal_classification": True, "readiness_legal_redemption_rules": True, "readiness_payout_partner": True, "readiness_kyc_provider": True,
            "readiness_aml_policy": True, "readiness_tax_treatment": True, "readiness_terms_published": True, "readiness_operational_runbook": True}

    def configure(self, db, actor, enabled=True, live=False, **extra):
        from app.models.coin import CoinExchangeRate
        from app.services.coin import settings

        values = {**self.OPEN, **extra}
        if enabled:
            values["cashout_enabled"] = True
        if live:
            values["cashout_live_payout_enabled"] = True
        settings._write(db, actor.id, values)  # the tests bypass the guard on purpose: the guard has its own tests below
        db.add(CoinExchangeRate(uzs_per_vc=Decimal("10"), created_by=actor.id))
        db.commit()

    @contextmanager
    def locks(self, server=True, live=False):
        from app.core.config import settings as app_settings

        with patch.object(app_settings, "COIN_CASHOUT_ALLOWED", server), patch.object(app_settings, "COIN_LIVE_PAYOUT_ALLOWED", live):
            yield

    def grant(self, db, user, *permissions):
        from app.models.coin import CoinAdminPermission

        for p in permissions:
            db.add(CoinAdminPermission(user_id=user.id, permission=p))
        db.commit()

    def admin(self, db, *permissions):
        a = self.user(db, "SUPER_ADMIN")
        self.grant(db, a, *permissions)
        return a

    def student(self, db, earned=1000, purchased=0, promo=0, kyc=True, verified_account=True):
        from app.models.coin import CoinPayoutAccount
        from app.services.coin import wallet

        u = self.user(db)
        for amount, category in ((earned, "EARNED"), (purchased, "PURCHASED"), (promo, "PROMO")):
            if amount:
                self.credit(db, u.id, amount, category)
        w = wallet.get_or_create(db, u.id)
        w.kyc_status = "VERIFIED" if kyc else "NONE"
        account = CoinPayoutAccount(user_id=u.id, method="bank_transfer", account="8600123412341234", holder_name="Test", verified=verified_account)
        db.add(account)
        db.commit()
        return u, account

    def balances(self, db, uid):
        from app.services.coin import ledger

        return ledger.balances(db, uid)

    def ask(self, db, u, account, vc=200, key=None, **kw):
        from app.services.coin import redemption

        return redemption.request_withdrawal(db, u, vc, kw.get("method", "bank_transfer"), kw.get("account_id", account.id), key or f"key-{uuid.uuid4().hex[:12]}", kw.get("terms", True))

    # ---- closed by default -------------------------------------------------------------------------------------------------------------------------------------------

    def test_cashout_is_closed_by_default_and_nothing_is_reserved(self):
        from sqlalchemy import func, select

        from app.models.coin import CoinRedemptionRequest
        from app.services.coin import redemption, settings

        with self.Session() as db:
            u, account = self.student(db, earned=500)
            status = settings.cashout_status(db)
            self.assertFalse(status["open"])
            self.assertFalse(status["live_payout"])
            self.assertEqual(http_error(self, self.ask, db, u, account).detail, "CASHOUT_DISABLED")
            self.assertEqual(http_error(self, redemption.quote, db, u, 200).status_code, 403)
            self.assertEqual(http_error(self, redemption.add_account, db, u, "bank_transfer", "8600000011112222", "X").status_code, 403)
            self.assertEqual(redemption.eligibility(db, u), {"available": False, "reason": "CASHOUT_DISABLED"})
            b = self.balances(db, u.id)
            self.assertEqual((b["EARNED"], b["RES_EARNED"]), (500, 0))
            self.assertEqual(db.scalar(select(func.count()).select_from(CoinRedemptionRequest).where(CoinRedemptionRequest.user_id == u.id)), 0)

    def test_both_locks_are_needed_server_lock_and_admin_flag(self):
        from app.services.coin import settings

        with self.Session() as db:
            admin = self.admin(db)
            self.configure(db, admin, enabled=True)
            with self.locks(server=False):
                status = settings.cashout_status(db)
                self.assertFalse(status["open"])
                self.assertIn("server_lock", status["reasons"])
            with self.locks(server=True):
                self.assertTrue(settings.cashout_status(db)["open"])
            settings._write(db, admin.id, {"cashout_enabled": False})
            db.commit()
            with self.locks(server=True):
                self.assertIn("flag_off", settings.cashout_status(db)["reasons"])

    def test_maintenance_window_and_missing_pieces_close_it(self):
        from app.services.coin import settings

        with self.Session() as db:
            admin = self.admin(db)
            self.configure(db, admin)
            with self.locks():
                self.assertTrue(settings.cashout_status(db)["open"])
                for key, value, reason in (("cashout_maintenance", True, "maintenance"), ("cashout_ends_at", "2020-01-01T00:00:00Z", "outside_window"),
                                           ("cashout_starts_at", "2999-01-01T00:00:00Z", "outside_window"), ("cashout_payout_methods", [], "missing:payout_methods"),
                                           ("readiness_aml_policy", False, "missing:readiness_aml_policy")):
                    original = settings.get_all(db)[key]
                    settings._write(db, admin.id, {key: value})
                    db.commit()
                    status = settings.cashout_status(db)
                    self.assertFalse(status["open"], key)
                    self.assertIn(reason, status["reasons"], key)
                    settings._write(db, admin.id, {key: original})
                    db.commit()
                self.assertTrue(settings.cashout_status(db)["open"])

    def test_the_guarded_flags_cannot_be_switched_on_through_the_settings_endpoint(self):
        from app.services.coin import settings

        with self.Session() as db:
            admin = self.admin(db, "ECONOMY_CASHOUT_ACTIVATE")
            for key in ("cashout_enabled", "cashout_live_payout_enabled"):
                err = http_error(self, settings.update, db, admin, {key: True})
                self.assertEqual((err.status_code, err.detail), (403, "USE_ACTIVATION_ENDPOINT"))
            self.assertEqual(http_error(self, settings.update, db, admin, {"nonsense": 1}).status_code, 422)
            self.assertEqual(http_error(self, settings.update, db, admin, {"cashout_min_vc": -5}).status_code, 422)
            settings.update(db, admin, {"cashout_enabled": False})  # closing is always fine
            self.assertFalse(settings.get_all(db)["cashout_enabled"])

    # ---- activation ------------------------------------------------------------------------------------------------------------------------------------------------------

    def _ready(self, db):
        admin = self.admin(db, "ECONOMY_CASHOUT_ACTIVATE")
        self.configure(db, admin, enabled=False)
        return admin

    def test_activation_needs_the_explicit_permission_not_just_a_role(self):
        from app.services.coin import settings

        with self.Session() as db, self.locks():
            ready = self._ready(db)
            plain_super = self.user(db, "SUPER_ADMIN")
            plain_admin = self.user(db, "ADMIN")
            self.grant(db, plain_admin, "ECONOMY_CASHOUT_ACTIVATE")  # the row without the SUPER_ADMIN role is worth nothing
            for who in (plain_super, plain_admin):
                err = http_error(self, settings.activate_cashout, db, who, "ENABLE CASHOUT", "owner approved the launch")
                self.assertEqual((err.status_code, err.detail), (403, "ECONOMY_PERMISSION_REQUIRED"))
            self.assertFalse(settings.get_all(db)["cashout_enabled"])
            self.assertTrue(settings.has_permission(db, ready, "ECONOMY_CASHOUT_ACTIVATE"))

    def test_activation_needs_phrase_reason_server_lock_and_complete_prerequisites(self):
        from app.services.coin import settings

        with self.Session() as db:
            admin = self._ready(db)
            with self.locks():
                self.assertEqual(http_error(self, settings.activate_cashout, db, admin, "enable cashout", "a long enough reason").detail, "CONFIRMATION_PHRASE_MISMATCH")
                self.assertEqual(http_error(self, settings.activate_cashout, db, admin, "ENABLE CASHOUT", "short").detail, "REASON_REQUIRED")
            with self.locks(server=False):
                self.assertEqual(http_error(self, settings.activate_cashout, db, admin, "ENABLE CASHOUT", "a long enough reason").detail, "CASHOUT_SERVER_LOCK_CLOSED")
            settings._write(db, admin.id, {"readiness_aml_policy": False})
            db.commit()
            with self.locks():
                err = http_error(self, settings.activate_cashout, db, admin, "ENABLE CASHOUT", "a long enough reason")
                self.assertEqual(err.status_code, 409)
                self.assertIn("readiness_aml_policy", err.detail)
                self.assertFalse(settings.get_all(db)["cashout_enabled"])

    def test_a_complete_activation_opens_it_is_audited_and_can_be_closed_by_any_super_admin(self):
        from sqlalchemy import select

        from app.models.coin import CoinAuditLog
        from app.services.coin import settings

        with self.Session() as db:
            admin = self._ready(db)
            other = self.user(db, "SUPER_ADMIN")
            with self.locks():
                self.assertFalse(settings.cashout_status(db)["open"])
                self.assertTrue(settings.activate_cashout(db, admin, "ENABLE CASHOUT", "owner approved the launch")["open"])
                self.assertFalse(settings.deactivate_cashout(db, other, "emergency stop")["open"])
            actions = set(db.scalars(select(CoinAuditLog.action).where(CoinAuditLog.actor_id.in_([admin.id, other.id]))))
            self.assertTrue({"cashout_activated", "cashout_deactivated"} <= actions)

    def test_live_payout_needs_its_own_lock_phrase_and_an_open_cashout(self):
        from app.services.coin import settings

        with self.Session() as db:
            admin = self._ready(db)
            with self.locks(live=False):
                settings.activate_cashout(db, admin, "ENABLE CASHOUT", "owner approved the launch")
                self.assertEqual(http_error(self, settings.activate_live_payout, db, admin, "ENABLE LIVE PAYOUT", "bank contract signed ok").detail, "LIVE_PAYOUT_SERVER_LOCK_CLOSED")
                self.assertFalse(settings.cashout_status(db)["live_payout"])
            with self.locks(live=True):
                self.assertEqual(http_error(self, settings.activate_live_payout, db, admin, "ENABLE CASHOUT", "bank contract signed ok").detail, "CONFIRMATION_PHRASE_MISMATCH")
                self.assertTrue(settings.activate_live_payout(db, admin, "ENABLE LIVE PAYOUT", "bank contract signed ok")["live_payout"])
            with self.locks(live=False):
                self.assertFalse(settings.cashout_status(db)["live_payout"])  # the server lock closes it again at once

    def test_confirming_a_readiness_item_is_itself_a_high_risk_action(self):
        from app.services.coin import settings

        with self.Session() as db:
            nobody = self.user(db, "SUPER_ADMIN")
            self.assertEqual(http_error(self, settings.update, db, nobody, {"readiness_aml_policy": True}).detail, "ECONOMY_PERMISSION_REQUIRED")
            allowed = self.admin(db, "ECONOMY_CASHOUT_ACTIVATE")
            settings.update(db, allowed, {"readiness_aml_policy": True})
            self.assertTrue(settings.get_all(db)["readiness_aml_policy"])
            settings.update(db, allowed, {"readiness_aml_policy": False})

    # ---- requests ----------------------------------------------------------------------------------------------------------------------------------------------------------

    def test_a_request_reserves_only_withdrawable_vc_by_origin(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks():
            admin = self.admin(db)
            self.configure(db, admin)
            u, account = self.student(db, earned=300, purchased=1000, promo=500)
            self.assertEqual(http_error(self, self.ask, db, u, account, 400).detail, "INSUFFICIENT_ELIGIBLE_BALANCE")  # purchased / promo VC are not withdrawable
            db.rollback()
            r = self.ask(db, u, account, 200)
            b = self.balances(db, u.id)
            self.assertEqual((r.status, int(r.vc_fee), int(r.vc_net), r.uzs_net), ("APPROVED", 7, 193, Decimal("1930.00")))
            self.assertEqual((b["EARNED"], b["RES_EARNED"], b["PURCHASED"], b["PROMO"], b["RES_PURCHASED"], b["RES_PROMO"]), (100, 200, 1000, 500, 0, 0))
            view = redemption.view(r)
            self.assertNotIn("8600123412341234", json.dumps(view, default=str))  # the full account number never appears in the student's view
            self.assertTrue(view["payout_account"].endswith("1234"))

    def test_the_same_request_key_never_reserves_twice(self):
        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            u, account = self.student(db)
            first = self.ask(db, u, account, 200, key="repeat-key-1")
            second = self.ask(db, u, account, 200, key="repeat-key-1")
            self.assertEqual(first.id, second.id)
            self.assertEqual(self.balances(db, u.id)["RES_EARNED"], 200)

    def test_kyc_account_terms_and_method_are_enforced(self):
        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            no_kyc, a1 = self.student(db, kyc=False)
            self.assertEqual(http_error(self, self.ask, db, no_kyc, a1).detail, "KYC_REQUIRED")
            unverified, a2 = self.student(db, verified_account=False)
            self.assertEqual(http_error(self, self.ask, db, unverified, a2).detail, "PAYOUT_ACCOUNT_NOT_VERIFIED")
            ok, a3 = self.student(db)
            other, a4 = self.student(db)
            self.assertEqual(http_error(self, self.ask, db, ok, a4).detail, "PAYOUT_ACCOUNT_INVALID")  # somebody else's account (IDOR)
            from app.services.coin import fraud

            fraud.reset_throttles()  # 3 requests per 10 minutes per student: the rule itself is tested below
            self.assertEqual(http_error(self, self.ask, db, ok, a3, terms=False).detail, "TERMS_NOT_ACCEPTED")
            self.assertEqual(http_error(self, self.ask, db, ok, a3, method="crypto").detail, "PAYOUT_METHOD_NOT_OFFERED")
            self.assertEqual(http_error(self, self.ask, db, ok, a3, key="short").detail, "IDEMPOTENCY_KEY_INVALID")
            self.assertEqual(sum(self.balances(db, ok.id)[c] for c in ("RES_EARNED", "RES_PURCHASED", "RES_PROMO")), 0)

    def test_a_frozen_wallet_cannot_withdraw(self):
        from app.services.coin import wallet

        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            u, account = self.student(db)
            wallet.get_or_create(db, u.id).status = "FROZEN"
            db.commit()
            self.assertEqual(http_error(self, self.ask, db, u, account).status_code, 403)

    def test_withdrawal_requests_are_rate_limited_per_student(self):
        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db), cashout_daily_limit_vc=100_000, cashout_monthly_limit_vc=100_000)
            u, account = self.student(db, earned=5000)
            for _ in range(3):
                self.ask(db, u, account, 100)
            err = http_error(self, self.ask, db, u, account, 100)
            self.assertEqual((err.status_code, err.detail), (429, "RATE_LIMITED"))

    def test_daily_limit_counts_earlier_requests(self):
        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db), cashout_daily_limit_vc=300)
            u, account = self.student(db, earned=2000)
            self.ask(db, u, account, 200)
            self.assertEqual(http_error(self, self.ask, db, u, account, 150).detail, "DAILY_LIMIT_REACHED")

    def test_parallel_requests_cannot_reserve_the_same_vc(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            u, account = self.student(db, earned=250)
        results = []

        def go():
            with self.Session() as s:
                try:
                    redemption.request_withdrawal(s, u, 200, "bank_transfer", account.id, f"race-{uuid.uuid4().hex[:10]}", True)
                    results.append("ok")
                except HTTPException as exc:
                    s.rollback()
                    results.append(exc.detail)

        with self.locks():
            threads = [threading.Thread(target=go) for _ in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(sorted(results), ["INSUFFICIENT_ELIGIBLE_BALANCE", "ok"])
        with self.Session() as db:
            b = self.balances(db, u.id)
            self.assertEqual((b["EARNED"], b["RES_EARNED"]), (50, 200))

    def test_student_cancel_releases_the_reserve_once_and_only_for_the_owner(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            u, account = self.student(db)
            other, _ = self.student(db)
            r = self.ask(db, u, account, 300)
            self.assertEqual(http_error(self, redemption.cancel, db, other, r.id).detail, "REQUEST_NOT_FOUND")
            self.assertEqual(redemption.cancel(db, u, r.id).status, "CANCELLED")
            b = self.balances(db, u.id)
            self.assertEqual((b["EARNED"], b["RES_EARNED"]), (1000, 0))
            self.assertEqual(http_error(self, redemption.cancel, db, u, r.id).detail, "REQUEST_NOT_CANCELLABLE")
            self.assertEqual(http_error(self, redemption.own_request, db, other, r.id).status_code, 404)

    def test_review_needs_the_review_permission_a_reason_to_reject_and_releases_on_reject(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db), cashout_manual_review_enabled=True)
            u, account = self.student(db)
            r = self.ask(db, u, account, 200)
            self.assertEqual(r.status, "UNDER_REVIEW")
            nobody = self.user(db, "SUPER_ADMIN")
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            self.assertEqual(http_error(self, redemption.review, db, nobody, r.id, "approve", None).detail, "ECONOMY_PERMISSION_REQUIRED")
            self.assertEqual(http_error(self, redemption.review, db, reviewer, r.id, "reject", "no").detail, "REASON_REQUIRED")
            self.assertEqual(http_error(self, redemption.review, db, reviewer, r.id, "teleport", None).detail, "ACTION_INVALID")
            rejected = redemption.review(db, reviewer, r.id, "reject", "documents do not match")
            self.assertEqual(rejected.status, "REJECTED")
            self.assertEqual(self.balances(db, u.id)["EARNED"], 1000)
            self.assertEqual(http_error(self, redemption.review, db, reviewer, r.id, "approve", None).detail, "INVALID_TRANSITION")

    # ---- payout --------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _approved(self, db, vc=200, live=True, **extra):
        self.configure(db, self.admin(db), live=live, **extra)
        u, account = self.student(db)
        return u, self.ask(db, u, account, vc)

    def test_a_payout_cannot_start_while_live_payouts_are_off(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks(live=False):
            u, r = self._approved(db, live=False)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            self.assertEqual(http_error(self, redemption.start_payout, db, reviewer, r.id).detail, "LIVE_PAYOUT_DISABLED")
            self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, "BANK-REF-001", "1930.00", "paid at the bank").detail, "LIVE_PAYOUT_DISABLED")

    def test_manual_payout_full_cycle_books_fee_and_payment_and_cannot_repeat(self):
        from sqlalchemy import select

        from app.models.coin import CoinAuditLog
        from app.services.coin import reconcile, redemption

        with self.Session() as db, self.locks(live=True):
            u, r = self._approved(db, 200)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            self.assertEqual(redemption.start_payout(db, reviewer, r.id).status, "PROCESSING")
            self.assertEqual(http_error(self, redemption.start_payout, db, reviewer, r.id).detail, "INVALID_TRANSITION")  # one open payout per request
            self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, "BANK-REF-001", "1930.01", "paid at the bank").detail, "AMOUNT_MISMATCH")
            self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, "x", "1930.00", "paid at the bank").detail, "CONFIRMATION_INPUT_INVALID")
            paid = redemption.confirm_manual(db, reviewer, r.id, f"BANK-{uuid.uuid4().hex[:10]}", "1930.00", "paid at the bank")
            self.assertEqual(paid.status, "PAID")
            b = self.balances(db, u.id)
            self.assertEqual((b["EARNED"], b["RES_EARNED"]), (800, 0))  # the reserve is consumed: fee -> FEES, net -> REDEEMED
            self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, "BANK-REF-002", "1930.00", "again").detail, "INVALID_TRANSITION")
            self.assertEqual(http_error(self, redemption.cancel, db, u, r.id).detail, "REQUEST_NOT_CANCELLABLE")
            result = reconcile.run(db)
            db.commit()
            self.assertEqual(result["mismatch_count"], 0, result["mismatches"])
            statuses = [a.after["status"] for a in db.scalars(select(CoinAuditLog).where(CoinAuditLog.entity == "redemption", CoinAuditLog.entity_id == str(r.id)).order_by(CoinAuditLog.created_at)) if a.after]
            self.assertIn("PAID", statuses)

    def test_a_bank_reference_can_be_used_once(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks(live=True):
            self.configure(db, self.admin(db), live=True)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            ref = f"BANK-{uuid.uuid4().hex[:10]}"
            for i in range(2):
                u, account = self.student(db)
                r = self.ask(db, u, account, 200)
                redemption.start_payout(db, reviewer, r.id)
                if i == 0:
                    redemption.confirm_manual(db, reviewer, r.id, ref, "1930.00", "paid at the bank")
                else:
                    self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, ref, "1930.00", "paid at the bank").detail, "REFERENCE_ALREADY_USED")
                    db.rollback()

    def test_mock_provider_payout_failure_keeps_the_reserve_and_a_retry_is_possible(self):
        from app.services.coin import payout, redemption

        mock = payout.MockPayoutProvider()
        with self.Session() as db, self.locks(live=True), patch.dict(payout.PROVIDERS, {"mock": mock}), patch.dict(payout.PROVIDER_FOR_METHOD, {"bank_transfer": "mock"}):
            u, r = self._approved(db, 200)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            mock.fail_next = True
            failed = redemption.start_payout(db, reviewer, r.id)
            self.assertEqual(failed.status, "FAILED")
            self.assertEqual(self.balances(db, u.id)["RES_EARNED"], 200)  # the money is still held, not released, not paid
            retry = redemption.start_payout(db, reviewer, r.id)
            self.assertEqual(retry.status, "PROCESSING")
            self.assertEqual(len(mock.calls), 2)
            self.assertEqual(http_error(self, redemption.confirm_manual, db, reviewer, r.id, "BANK-REF-123", "1930.00", "no manual payout").detail, "NOT_A_MANUAL_PAYOUT")

    def test_signed_provider_callbacks_pay_once_and_duplicates_change_nothing(self):
        from app.services.coin import payout, redemption

        class Callbacks(payout.MockPayoutProvider):
            def parse_callback(self, headers, body):
                if headers.get("x-sig") != "valid":
                    raise payout.InvalidPayoutCallback
                data = json.loads(body)
                return payout.PayoutEvent(request_id=data["request_id"], reference=data["reference"], status=data["status"], amount_uzs=Decimal(data["amount"]))

        mock = Callbacks()
        with self.Session() as db, self.locks(live=True), patch.dict(payout.PROVIDERS, {"mock": mock}), patch.dict(payout.PROVIDER_FOR_METHOD, {"bank_transfer": "mock"}):
            u, r = self._approved(db, 200)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            redemption.start_payout(db, reviewer, r.id)
            reference = next(iter(mock.paid))

            def callback(sig="valid", amount="1930.00", status="PAID", ref=None):
                body = json.dumps({"request_id": str(r.id), "reference": ref or reference, "status": status, "amount": amount}).encode()
                return redemption.process_payout_event(db, "mock", {"x-sig": sig}, body)

            self.assertEqual(http_error(self, callback, sig="forged").status_code, 401)
            self.assertEqual(callback(amount="1.00")["result"], "MISMATCH")
            self.assertEqual(callback(ref="made-up-ref")["result"], "MISMATCH")  # the provider does not know that reference
            self.assertEqual(self.balances(db, u.id)["RES_EARNED"], 200)
            self.assertEqual(callback()["result"], "PAID")
            self.assertEqual(callback()["result"], "DUPLICATE")
            b = self.balances(db, u.id)
            self.assertEqual((b["EARNED"], b["RES_EARNED"]), (800, 0))
            self.assertEqual(http_error(self, redemption.process_payout_event, db, "manual_bank", {}, b"{}").status_code, 404)
            self.assertEqual(http_error(self, redemption.process_payout_event, db, "unknown", {}, b"{}").status_code, 404)

    def test_a_failed_callback_marks_failed_and_keeps_the_reserve(self):
        from app.services.coin import payout, redemption

        class Callbacks(payout.MockPayoutProvider):
            def parse_callback(self, headers, body):
                data = json.loads(body)
                return payout.PayoutEvent(request_id=data["request_id"], reference="x", status="FAILED", amount_uzs=Decimal("0"))

        with self.Session() as db, self.locks(live=True), patch.dict(payout.PROVIDERS, {"mock": Callbacks()}), patch.dict(payout.PROVIDER_FOR_METHOD, {"bank_transfer": "mock"}):
            u, r = self._approved(db, 200)
            redemption.start_payout(db, self.admin(db, "ECONOMY_CASHOUT_REVIEW"), r.id)
            self.assertEqual(redemption.process_payout_event(db, "mock", {}, json.dumps({"request_id": str(r.id)}).encode())["result"], "FAILED")
            self.assertEqual(self.balances(db, u.id)["RES_EARNED"], 200)
            reviewer = self.admin(db, "ECONOMY_CASHOUT_REVIEW")
            redemption.review(db, reviewer, r.id, "reject", "provider could not pay")  # a failed request can still be rejected: the reserve returns
            self.assertEqual(self.balances(db, u.id)["EARNED"], 1000)

    # ---- KYC / accounts -------------------------------------------------------------------------------------------------------------------------------------------------

    def test_kyc_and_account_verification_need_the_kyc_permission(self):
        from app.services.coin import redemption

        with self.Session() as db, self.locks():
            self.configure(db, self.admin(db))
            u, account = self.student(db, kyc=False, verified_account=False)
            plain = self.user(db, "SUPER_ADMIN")
            self.assertEqual(http_error(self, redemption.set_kyc, db, plain, u.id, "VERIFIED", "documents seen").detail, "ECONOMY_PERMISSION_REQUIRED")
            self.assertEqual(http_error(self, redemption.verify_account, db, plain, account.id).detail, "ECONOMY_PERMISSION_REQUIRED")
            kyc_admin = self.admin(db, "ECONOMY_KYC_VERIFY")
            self.assertEqual(redemption.set_kyc(db, kyc_admin, u.id, "VERIFIED", "documents seen").kyc_status, "VERIFIED")
            self.assertTrue(redemption.verify_account(db, kyc_admin, account.id).verified)
            self.assertEqual(http_error(self, redemption.set_kyc, db, kyc_admin, u.id, "MAYBE", "x").status_code, 422)

    # ---- API ------------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _client(self, user):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        app.dependency_overrides[get_current_user] = lambda: user
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        return TestClient(app)

    def test_the_student_api_answers_cashout_disabled_and_exposes_no_configuration(self):
        with self.Session() as db:
            u, account = self.student(db, earned=500)
        client = self._client(u)
        for prefix in ("", "/api/v1"):
            eligibility = client.get(prefix + "/wallet/withdrawal-eligibility")
            self.assertEqual((eligibility.status_code, eligibility.json()), (200, {"available": False, "reason": "CASHOUT_DISABLED"}))
            body = {"vc_amount": 200, "payout_method": "bank_transfer", "payout_account_id": str(account.id), "idempotency_key": "api-key-123456", "accepted_terms": True}
            denied = client.post(prefix + "/wallet/withdrawals", json=body)
            self.assertEqual(denied.status_code, 403)
            self.assertEqual(denied.json()["message"], "CASHOUT_DISABLED")
            self.assertEqual(client.post(prefix + "/wallet/withdrawal-quote", json={"vc_amount": 200}).status_code, 403)
            self.assertEqual(client.post(prefix + "/wallet/payout-accounts", json={"method": "bank_transfer", "account": "8600111122223333"}).status_code, 403)
            self.assertEqual(client.post(prefix + "/coin/payout-webhooks/mock", content=b"{}").status_code, 404)
        with self.Session() as db:
            self.assertEqual(self.balances(db, u.id)["RES_EARNED"], 0)

    def test_the_withdrawal_body_rejects_unknown_fields(self):
        from pydantic import ValidationError

        from app.api.coin.student import WithdrawIn

        good = {"vc_amount": 200, "payout_method": "bank_transfer", "payout_account_id": str(uuid.uuid4()), "idempotency_key": "api-key-123456", "accepted_terms": True}
        WithdrawIn(**good)
        for extra in ({"uzs_amount": 1}, {"fee": 0}, {"user_id": str(uuid.uuid4())}, {"status": "PAID"}):
            with self.assertRaises(ValidationError):
                WithdrawIn(**good, **extra)

    def test_admin_cashout_routes_reject_students_and_plain_admins(self):
        with self.Session() as db:
            student = self.user(db)
            plain_admin = self.user(db, "ADMIN")
            payment = self.user(db, "PAYMENT_MANAGER")
        rid = uuid.uuid4()
        gets = ["/admin/economy/withdrawals", f"/admin/economy/withdrawals/{rid}", "/admin/economy/settings", "/admin/economy/cashout-status", "/admin/economy/exchange-rates",
                "/admin/economy/audit-logs", "/admin/economy/reports/withdrawals.csv"]
        posts = [f"/admin/economy/withdrawals/{rid}/approve", f"/admin/economy/withdrawals/{rid}/payout/start", "/admin/economy/cashout/activate", "/admin/economy/cashout/live/activate",
                 "/admin/economy/cashout/deactivate", "/admin/economy/reconciliation/run", f"/admin/economy/purchases/{rid}/approve"]
        for who in (student, plain_admin, payment):
            client = self._client(who)
            for path in gets:
                self.assertEqual(client.get("/api/v1" + path).status_code, 403, (who.role, path))
            for path in posts:
                self.assertEqual(client.post("/api/v1" + path, json={}).status_code, 403, (who.role, path))
            self.assertEqual(client.put("/api/v1/admin/economy/settings", json={"values": {}}).status_code, 403)

    def test_a_super_admin_without_the_permission_cannot_activate_through_the_api(self):
        with self.Session() as db:
            admin = self.user(db, "SUPER_ADMIN")
        client = self._client(admin)
        response = client.post("/api/v1/admin/economy/cashout/activate", json={"confirm": "ENABLE CASHOUT", "reason": "owner approved the launch"})
        self.assertEqual((response.status_code, response.json()["message"]), (403, "ECONOMY_PERMISSION_REQUIRED"))
        flag = client.put("/api/v1/admin/economy/settings", json={"values": {"cashout_enabled": True}})
        self.assertEqual((flag.status_code, flag.json()["message"]), (403, "USE_ACTIVATION_ENDPOINT"))

    def test_the_audit_log_is_append_only(self):
        from sqlalchemy import select, text
        from sqlalchemy.exc import DBAPIError

        from app.models.coin import CoinAuditLog

        with self.Session() as db:
            admin = self.admin(db, "ECONOMY_CASHOUT_ACTIVATE")
            from app.services.coin import settings

            settings.update(db, admin, {"cashout_min_vc": 100})
            row = db.scalar(select(CoinAuditLog).where(CoinAuditLog.actor_id == admin.id))
            self.assertIsNotNone(row)
            for sql in ("UPDATE coin_audit_logs SET reason = 'x' WHERE id = :i", "DELETE FROM coin_audit_logs WHERE id = :i"):
                with self.assertRaises(DBAPIError):
                    db.execute(text(sql), {"i": row.id})
                db.rollback()


if __name__ == "__main__":
    unittest.main()
