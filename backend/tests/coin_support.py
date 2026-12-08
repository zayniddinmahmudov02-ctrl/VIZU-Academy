"""Shared helpers of the VIZU Coin tests (database tests only: VIZU_WB_TEST_DB_URL). Ledger rows are immutable, so tests use fresh users / random ids and clean up only the
mutable rows they created (users, rules, packages, products, requests, settings)."""

import os
import unittest
import uuid

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


@unittest.skipUnless(DB_URL, "needs a migrated test database (VIZU_WB_TEST_DB_URL)")
class CoinDbCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=10), expire_on_commit=False)
        cls.user_ids, cls.rule_ids, cls.package_ids, cls.product_ids, cls.request_ids = [], [], [], [], []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete, text

        from app.models.coin import CoinFeatureSetting, CoinRewardEvent, CoinRewardRule
        from app.models.user import User

        with cls.Session() as db:
            if cls.rule_ids:
                db.execute(delete(CoinRewardEvent).where(CoinRewardEvent.rule_id.in_(cls.rule_ids)))
                db.execute(delete(CoinRewardRule).where(CoinRewardRule.id.in_(cls.rule_ids)))
            db.execute(delete(CoinFeatureSetting))
            db.commit()
            for table, ids in (("coin_shop_products", cls.product_ids), ("coin_packages", cls.package_ids)):
                for pid in ids:
                    try:
                        db.execute(text(f"DELETE FROM {table} WHERE id = :i"), {"i": pid})
                        db.commit()
                    except Exception:  # noqa: BLE001 - an order references it: keep the row
                        db.rollback()
            try:
                db.execute(delete(User).where(User.id.in_(cls.user_ids)))
                db.commit()
            except Exception:  # noqa: BLE001
                db.rollback()

    def setUp(self):
        from unittest import mock

        from app.services.coin import config, fraud

        fraud.reset_throttles()
        # the Shop no longer sells profile backgrounds / frames by default (test_checkout_vc checks that); the older tests exercise the cosmetics code, so they switch it back on
        patch = mock.patch.object(config, "PROFILE_COSMETICS_IN_SHOP", True)
        patch.start()
        self.addCleanup(patch.stop)
        with self.Session() as db:
            from sqlalchemy import delete

            from app.models.coin import CoinFeatureSetting

            db.execute(delete(CoinFeatureSetting))  # every test starts from the built-in defaults (cash-out closed)
            if self.rule_ids:  # and without the reward rules of earlier tests
                from app.models.coin import CoinRewardEvent, CoinRewardRule

                db.execute(delete(CoinRewardEvent).where(CoinRewardEvent.rule_id.in_(self.rule_ids)))
                db.execute(delete(CoinRewardRule).where(CoinRewardRule.id.in_(self.rule_ids)))
                self.rule_ids.clear()
            db.commit()

    def user(self, db, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"vc-{tag}@test.local", username=f"vc_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False, role=role, is_banned=False,
                 preferred_language="uz")
        db.add(u)
        db.commit()
        self.user_ids.append(u.id)
        return u

    def rule(self, db, event_type="lesson_completed", amount=10, **kwargs):
        from app.models.coin import CoinRewardRule

        row = CoinRewardRule(code=f"t-{uuid.uuid4().hex[:12]}", name="test rule", event_type=event_type, amount=amount, is_active=kwargs.pop("is_active", True), **kwargs)
        db.add(row)
        db.commit()
        self.rule_ids.append(row.id)
        return row

    def credit(self, db, user_id, amount, category="EARNED"):
        from app.services.coin import ledger

        tx, _ = ledger.credit_user(db, user_id=user_id, category=category, amount=amount, tx_type="EARN_REWARD" if category == "EARNED" else "PURCHASE" if category == "PURCHASED" else "PROMOTIONAL_CREDIT", idempotency_key=f"seed:{uuid.uuid4()}")
        db.commit()
        return tx
