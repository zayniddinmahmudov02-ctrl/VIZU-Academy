"""VIZU Coin security: no user-to-user transfers anywhere, closed-by-default configuration, only the ledger moves balances, own-data-only student API (IDOR), the admin role matrix,
high-risk permissions, validated admin input and sanitised responses."""

import json
import re
import unittest
import uuid
from pathlib import Path

from fastapi import HTTPException

from tests.coin_support import CoinDbCase

APP = Path(__file__).resolve().parents[1] / "app"
COIN_PREFIXES = ("/wallet", "/coin", "/coin-shop", "/admin/economy")


def coin_routes():
    from app.main import app
    from tests.test_route_protection import _walk

    seen = {}
    for route, _ in _walk(app.routes):  # paths relative to the router mount (the bare mount and /api/v1 serve the same routes)
        if any(route.path == p or route.path.startswith(p + "/") for p in COIN_PREFIXES):
            for method in route.methods:
                seen[(method, route.path)] = route
    return [(method, path, route) for (method, path), route in seen.items()]


class TestStaticGuarantees(unittest.TestCase):
    def test_there_is_no_route_to_send_receive_or_gift_vc(self):
        routes = coin_routes()
        self.assertGreater(len(routes), 40)
        for method, path, _ in routes:
            self.assertIsNone(re.search(r"transfer|send|gift|peer|p2p|receive|tip", path, re.I), f"{method} {path}")

    def test_no_request_model_names_another_user_as_a_target_of_vc(self):
        from pydantic import BaseModel

        from app.api.coin import admin, student

        banned = {"recipient", "receiver", "to_user", "to_user_id", "target_user_id", "from_user_id", "sender", "friend_id", "gift_to"}
        for module in (student, admin):
            for name, obj in vars(module).items():
                if isinstance(obj, type) and issubclass(obj, BaseModel) and obj is not BaseModel:
                    self.assertTrue(banned.isdisjoint(obj.model_fields), f"{module.__name__}.{name}")

    def test_student_routes_never_take_a_user_id(self):
        for method, path, route in coin_routes():
            if path.startswith("/admin/"):
                continue
            names = {p.name for p in route.dependant.path_params + route.dependant.query_params}
            self.assertNotIn("user_id", names, f"{method} {path}")
            body = getattr(route.body_field, "field_info", None)
            fields = getattr(getattr(body, "annotation", None), "model_fields", {})
            self.assertNotIn("user_id", fields, f"{method} {path}")

    def test_no_code_outside_the_ledger_writes_a_balance(self):
        offenders = []
        pattern = re.compile(r"\.balance\s*(\+=|-=|=(?!=))")
        for path in list((APP / "services" / "coin").glob("*.py")) + list((APP / "api" / "coin").glob("*.py")):
            if path.name == "ledger.py":
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line) and not line.lstrip().startswith("#"):
                    offenders.append(f"{path.name}:{number}")
        self.assertEqual(offenders, [])

    def test_services_define_no_transfer_function(self):
        for path in (APP / "services" / "coin").glob("*.py"):
            self.assertIsNone(re.search(r"def\s+\w*(transfer|gift|send_vc|p2p)\w*\(", path.read_text(encoding="utf-8"), re.I), path.name)

    def test_cashout_defaults_are_closed(self):
        from app.core.config import Settings
        from app.services.coin import config

        self.assertIs(Settings.model_fields["COIN_CASHOUT_ALLOWED"].default, False)
        self.assertIs(Settings.model_fields["COIN_LIVE_PAYOUT_ALLOWED"].default, False)
        self.assertIs(config.DEFAULTS["cashout_enabled"], False)
        self.assertIs(config.DEFAULTS["cashout_live_payout_enabled"], False)
        self.assertEqual({k: config.DEFAULTS[k] for k in ("cashout_allow_earned", "cashout_allow_purchased", "cashout_allow_promotional")}, dict.fromkeys(
            ("cashout_allow_earned", "cashout_allow_purchased", "cashout_allow_promotional"), False))
        self.assertTrue(all(config.DEFAULTS[f"readiness_{k}"] is False for k, _ in config.READINESS))
        self.assertEqual(config.GUARDED_KEYS, ("cashout_enabled", "cashout_live_payout_enabled"))

    def test_the_only_registered_payout_provider_pays_nobody(self):
        from app.services.coin import payout

        self.assertEqual(set(payout.PROVIDERS), {"manual_bank"})
        self.assertTrue(payout.PROVIDERS["manual_bank"].manual)
        self.assertIsNone(payout.PROVIDERS["manual_bank"].parse_callback.__self__.verify("x", 1) or None)

    def test_the_example_env_documents_nothing_that_opens_cashout(self):
        for name in (".env.example", ".env.production.example"):
            path = APP.parent / name
            if path.exists():
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotRegex(text, r"COIN_(LIVE_PAYOUT|CASHOUT)_ALLOWED\s*=\s*(true|1)", name)

    def test_student_models_carry_no_score_or_price_fields(self):
        from pydantic import BaseModel

        from app.api.coin import student

        forbidden = {"score", "price", "price_uzs", "price_vc", "amount_uzs", "balance", "rate", "fee", "status", "is_correct", "reward"}
        for name, obj in vars(student).items():
            if isinstance(obj, type) and issubclass(obj, BaseModel) and obj is not BaseModel:
                self.assertTrue(forbidden.isdisjoint(obj.model_fields), name)


class TestSecurityDb(CoinDbCase):
    def test_a_student_only_ever_sees_their_own_transactions(self):
        from app.services.coin import wallet

        with self.Session() as db:
            a, b = self.user(db), self.user(db)
            ta, tb = self.credit(db, a.id, 11), self.credit(db, b.id, 22)
            refs_a = {t["reference"] for t in wallet.transactions(db, a.id)["items"]}
            self.assertIn(ta.reference, refs_a)
            self.assertNotIn(tb.reference, refs_a)

    def test_the_wallet_api_is_scoped_to_the_token_user_and_hides_internals(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        with self.Session() as db:
            a, b = self.user(db), self.user(db)
            self.credit(db, a.id, 11)
            self.credit(db, b.id, 22)
        app.dependency_overrides[get_current_user] = lambda: a
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        client = TestClient(app)
        summary = client.get("/api/v1/wallet/summary")
        self.assertEqual((summary.status_code, summary.json()["total"], summary.json()["earned"]), (200, 11, 11))
        history = client.get("/api/v1/wallet/transactions")
        self.assertEqual({t["amount"] for t in history.json()["items"]}, {11})
        text = json.dumps(history.json())
        for leak in ("idempotency", "ISSUE_", "account_id", "user_id", str(b.id), "meta"):
            self.assertNotIn(leak, text, leak)
        self.assertEqual(client.get(f"/api/v1/wallet/withdrawals/{uuid.uuid4()}").status_code, 404)
        self.assertEqual(client.get("/api/v1/wallet?user_id=" + str(b.id)).json()["wallet"]["total"], 11)  # a query parameter changes nothing

    def test_the_role_matrix_of_the_admin_economy_api(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        with self.Session() as db:
            users = {role: self.user(db, role) for role in ("STUDENT", "TEACHER", "SUPPORT", "CONTENT_MANAGER", "PAYMENT_MANAGER", "ADMIN", "SUPER_ADMIN")}
        client = TestClient(app)
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        rid = uuid.uuid4()
        # (method, path, body, roles that may pass the role check; the others get 403)
        matrix = [
            ("GET", "/dashboard", None, {"PAYMENT_MANAGER", "ADMIN", "SUPER_ADMIN"}),
            ("GET", "/wallets", None, {"PAYMENT_MANAGER", "ADMIN", "SUPER_ADMIN"}),
            ("GET", "/reward-rules", None, {"PAYMENT_MANAGER", "ADMIN", "SUPER_ADMIN"}),
            ("POST", "/reward-rules", {}, {"ADMIN", "SUPER_ADMIN"}),
            ("POST", f"/wallets/{rid}/promo", {"amount": 5, "reason": "campaign", "idempotency_key": "abcdefgh12"}, {"ADMIN", "SUPER_ADMIN"}),
            ("POST", f"/wallets/{rid}/adjust", {"direction": "credit", "category": "EARNED", "amount": 5, "reason": "correction ok", "idempotency_key": "abcdefgh12"}, {"SUPER_ADMIN"}),
            ("POST", f"/purchases/{rid}/approve", None, {"SUPER_ADMIN"}),
            ("POST", f"/transactions/{rid}/reverse", {"reason": "correction ok"}, {"SUPER_ADMIN"}),
            ("GET", "/withdrawals", None, {"SUPER_ADMIN"}),
            ("GET", "/settings", None, {"SUPER_ADMIN"}),
            ("POST", f"/wallets/{rid}/kyc", {"status": "VERIFIED", "note": "seen"}, {"SUPER_ADMIN"}),
        ]
        for method, path, body, allowed in matrix:
            for role, user in users.items():
                app.dependency_overrides[get_current_user] = lambda u=user: u
                response = client.request(method, "/api/v1/admin/economy" + path, json=body)
                if role in allowed:
                    # the role may pass; the high-risk routes still ask for the explicit permission row (tested separately)
                    self.assertTrue(response.status_code != 403 or response.json().get("message") == "ECONOMY_PERMISSION_REQUIRED", f"{role} {method} {path}")
                else:
                    self.assertEqual(response.status_code, 403, f"{role} {method} {path}")

    def test_high_risk_actions_need_the_permission_row_even_for_super_admins(self):
        from app.services.coin import admin as svc

        with self.Session() as db:
            admin = self.user(db, "SUPER_ADMIN")
            target = self.user(db)
            self.assertEqual(self._code(svc.adjust, db, admin, target.id, "credit", "EARNED", 10, "manual correction", "abcdefgh12"), "ECONOMY_PERMISSION_REQUIRED")
            self.assertEqual(self._code(svc.reverse_transaction, db, admin, uuid.uuid4(), "manual correction"), "ECONOMY_PERMISSION_REQUIRED")
            from app.models.coin import CoinAdminPermission

            db.add(CoinAdminPermission(user_id=admin.id, permission="ECONOMY_WALLET_ADJUST"))
            db.commit()
            out = svc.adjust(db, admin, target.id, "credit", "EARNED", 10, "manual correction", "abcdefgh12")
            self.assertEqual(out["wallet"]["earned"], 10)
            again = svc.adjust(db, admin, target.id, "credit", "EARNED", 10, "manual correction", "abcdefgh12")
            self.assertFalse(again["applied"])
            self.assertEqual(again["wallet"]["earned"], 10)
            debit = svc.adjust(db, admin, target.id, "debit", "EARNED", 4, "manual correction", "abcdefgh13")
            self.assertEqual(debit["wallet"]["earned"], 6)
            self.assertEqual(self._code(svc.adjust, db, admin, target.id, "debit", "EARNED", 500, "too much to take", "abcdefgh14"), "INSUFFICIENT_BALANCE")

    def _code(self, fn, db, *args):
        with self.assertRaises(HTTPException) as cm:
            fn(db, *args)
        db.rollback()
        return cm.exception.detail

    def test_promotional_grants_are_bounded_reasoned_and_idempotent(self):
        from app.services.coin import admin as svc

        with self.Session() as db:
            admin, target = self.user(db, "ADMIN"), self.user(db)
            self.assertEqual(self._code(svc.grant_promo, db, admin, target.id, 100_001, "campaign bonus", "abcdefgh12"), "AMOUNT_INVALID")
            self.assertEqual(self._code(svc.grant_promo, db, admin, target.id, 0, "campaign bonus", "abcdefgh12"), "AMOUNT_INVALID")
            self.assertEqual(self._code(svc.grant_promo, db, admin, target.id, 5, "x", "abcdefgh12"), "REASON_REQUIRED")
            self.assertEqual(self._code(svc.grant_promo, db, admin, uuid.uuid4(), 5, "campaign bonus", "abcdefgh12"), "USER_NOT_FOUND")
            first = svc.grant_promo(db, admin, target.id, 50, "campaign bonus", "promo-key-1")
            second = svc.grant_promo(db, admin, target.id, 50, "campaign bonus", "promo-key-1")
            self.assertEqual((first["applied"], second["applied"], second["wallet"]["promotional"]), (True, False, 50))

    def test_admin_rule_input_is_validated_and_new_rules_start_inactive(self):
        from app.services.coin import admin as svc

        with self.Session() as db:
            admin = self.user(db, "ADMIN")
            base = {"code": f"t-{uuid.uuid4().hex[:8]}", "name": "Test", "event_type": "lesson_completed", "amount": 5}
            bad = [{**base, "amount": 0}, {**base, "amount": 10_000_000}, {**base, "amount": "5"}, {**base, "amount": True}, {**base, "event_type": "free_money"}, {**base, "code": "BAD CODE"},
                   {**base, "min_score": 101}, {**base, "level": "Z9"}, {**base, "daily_limit": 0}, {**base, "starts_at": "2026-02-01T00:00:00Z", "ends_at": "2026-01-01T00:00:00Z"}]
            for data in bad:
                with self.subTest(data=data), self.assertRaises(HTTPException) as cm:
                    svc.create_rule(db, admin, data)
                self.assertEqual(cm.exception.status_code, 422)
            created = svc.create_rule(db, admin, base)
            self.rule_ids.append(uuid.UUID(created["id"]))
            self.assertFalse(created["is_active"])  # a rule pays nothing until an administrator switches it on
            self.assertEqual(self._code(svc.create_rule, db, admin, base), "RULE_CODE_TAKEN")

    def test_creating_a_reward_rule_pays_nobody_retroactively(self):
        from sqlalchemy import func, select

        from app.models.coin import CoinLedgerTransaction
        from app.services.coin import admin as svc

        with self.Session() as db:
            admin = self.user(db, "ADMIN")
            before = db.scalar(select(func.count()).select_from(CoinLedgerTransaction))
            created = svc.create_rule(db, admin, {"code": f"t-{uuid.uuid4().hex[:8]}", "name": "Bonus", "event_type": "campaign", "amount": 9, "is_active": True})
            self.rule_ids.append(uuid.UUID(created["id"]))
            self.assertEqual(db.scalar(select(func.count()).select_from(CoinLedgerTransaction)), before)  # no backfill, no automatic grant to existing users

    def test_permissions_are_granted_only_from_the_console_with_plan_confirm_and_reason(self):
        from sqlalchemy import select

        from app.models.coin import CoinAdminPermission
        from app.scripts import coin_permissions as cli

        with self.Session() as db:
            admin, plain = self.user(db, "SUPER_ADMIN"), self.user(db, "ADMIN")
            email, plain_email = admin.email, plain.email
            pid = cli.plan_id("grant", admin.id, "ECONOMY_CASHOUT_REVIEW")
        args = ["--email", email, "--permission", "ECONOMY_CASHOUT_REVIEW"]
        self.assertEqual(cli.main(["plan", "grant", *args]), 0)  # read-only
        with self.Session() as db:
            self.assertIsNone(db.scalar(select(CoinAdminPermission.id).where(CoinAdminPermission.user_id == admin.id)))
        for bad in (["apply", "grant", *args, "--confirm", "wrongplanid1", "--reason", "owner approved the review role"], ["apply", "grant", *args, "--confirm", pid, "--reason", "short"],
                    ["plan", "grant", "--email", plain_email, "--permission", "ECONOMY_CASHOUT_REVIEW"], ["plan", "grant", "--email", email, "--permission", "ECONOMY_ANYTHING"]):
            with self.assertRaises(SystemExit):
                cli.main(bad)
        self.assertEqual(cli.main(["apply", "grant", *args, "--confirm", pid, "--reason", "owner approved the review role"]), 0)
        with self.Session() as db:
            from app.services.coin import settings

            self.assertTrue(settings.has_permission(db, admin, "ECONOMY_CASHOUT_REVIEW"))
        with self.assertRaises(SystemExit):
            cli.main(["apply", "grant", *args, "--confirm", pid, "--reason", "owner approved the review role"])  # already granted
        rid = cli.plan_id("revoke", admin.id, "ECONOMY_CASHOUT_REVIEW")
        self.assertEqual(cli.main(["apply", "revoke", *args, "--confirm", rid, "--reason", "role change of the reviewer"]), 0)
        with self.Session() as db:
            self.assertFalse(settings.has_permission(db, admin, "ECONOMY_CASHOUT_REVIEW"))

    def test_the_settings_response_exposes_no_secret_setting(self):
        from app.services.coin import settings

        with self.Session() as db:
            text = json.dumps(settings.describe(db)) + json.dumps(settings.readiness(db))
        for secret in ("SECRET_KEY", "PASSWORD", "TOKEN", "API_KEY", "R2_"):
            self.assertNotIn(secret, text)


if __name__ == "__main__":
    unittest.main()
