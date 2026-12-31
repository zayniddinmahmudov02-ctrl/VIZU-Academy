"""Remove EVERY promo code (owner, 2026-12-31). Orders keep their amounts and `promo_code_snapshot`, access granted with a code stays
(both links are SET NULL by the database); the codes' redemption and request rows go with them (CASCADE). The removed rows and links are
written to the backup file before anything is deleted.

    python -m app.scripts.promo_codes_remove plan
    python -m app.scripts.promo_codes_remove apply --confirm <plan id> --backup <new file>.json
"""
import argparse
import hashlib
import json
import os

from sqlalchemy import delete, func, select

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.promo_code import PromoCode
from app.models.promo_code_redemption import PromoCodeRedemption
from app.models.promo_code_request import PromoCodeRequest
from app.models.subscription_order import SubscriptionOrder
from app.models.user_entitlement import UserEntitlement


def snapshot(db, lock: bool = False) -> dict:
    codes = select(PromoCode.__table__).order_by(PromoCode.id)
    if lock:
        codes = codes.with_for_update()

    def rows(query):
        return [dict(row) for row in db.execute(query).mappings()]

    def links(model):
        return rows(select(model.id, model.promo_code_id).where(model.promo_code_id.isnot(None)).order_by(model.id))

    return {
        "promo_codes": rows(codes),
        "promo_code_redemptions": rows(select(PromoCodeRedemption.__table__)),
        "promo_code_requests": rows(select(PromoCodeRequest.__table__).where(PromoCodeRequest.promo_code_id.isnot(None))),
        "order_links": links(SubscriptionOrder),
        "entitlement_links": links(UserEntitlement),
    }


def plan_id(data: dict) -> str:
    key = ",".join(f"{c['id']}:{c['used_count']}" for c in data["promo_codes"])
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def totals(db) -> tuple:
    """What must not change: orders, their promo snapshots and discounts, entitlements."""
    orders = db.execute(select(func.count(SubscriptionOrder.id), func.count(SubscriptionOrder.promo_code_snapshot),
                               func.coalesce(func.sum(SubscriptionOrder.promo_discount_amount), 0),
                               func.coalesce(func.sum(SubscriptionOrder.final_amount), 0))).one()
    return (*orders, db.scalar(select(func.count(UserEntitlement.id))))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "apply"))
    parser.add_argument("--confirm")
    parser.add_argument("--backup")
    args = parser.parse_args()
    with SessionLocal() as db:
        data = snapshot(db, lock=args.mode == "apply")
        print({name: len(found) for name, found in data.items()}, "plan id:", plan_id(data))
        if args.mode == "plan":
            return
        if args.confirm != plan_id(data):
            raise SystemExit("STOP: --confirm does not match the current plan id")
        if not args.backup:
            raise SystemExit("STOP: --backup <file> is required")
        # "x": never overwrite an earlier backup
        with open(os.open(args.backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
            json.dump(data, handle, default=str, ensure_ascii=False, indent=1)
        before = totals(db)
        db.execute(delete(PromoCode))
        if totals(db) != before or db.scalar(select(func.count(PromoCode.id))):
            db.rollback()
            raise SystemExit("STOP: orders / entitlements would change or codes remain — rolled back")
        write_audit(db, actor_id=None, action="promo_codes_removed_all",
                    details=f"{len(data['promo_codes'])} codes, plan {args.confirm}: " + ", ".join(c["code"] for c in data["promo_codes"]))
        print("removed:", len(data["promo_codes"]), "· orders/entitlements unchanged:", before, "· backup:", args.backup)


if __name__ == "__main__":
    main()
