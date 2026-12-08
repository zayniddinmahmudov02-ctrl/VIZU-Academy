"""Paying an Angebote course package (A1 ... C1, bundles) with VIZU Coin.

* ONLY packages an administrator marked (`coin_vc_offers.enabled`) and that the normal sale rules still allow can be paid with VC. Everything else is refused by the SERVER
  (`VC_NOT_ALLOWED`): My Teacher / online lessons, live sessions, private tutoring, teacher payments, Mock Test products (Multilevel Premium, Goethe A1) - none of those is an Angebote
  offer, and the price list below never contains them.
* The price is the sale price in force (`vizu_pay.offers`) in UZS, the VC price is that price / 100 rounded up (1 VC = 100 so'm). The student sees UZS, VC, balance and the
  balance after the purchase, and must confirm.
* ONE database step: the VC are debited (origins allowed by the setting `course_spend_categories`, promotional first) and the course order is created APPROVED with the
  access window; if anything fails the savepoint takes the debit back. The order is gateway `vizu_coin`, 0 UZS: it opens the access like any order but is no revenue and earns
  no purchase reward (no real money came in). A refund of such an order (VizuPay -> lifecycle.refund) reverses the VC debit."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.coin import CoinLedgerTransaction, CoinVcOffer
from app.models.subscription_order import SubscriptionOrder
from app.models.user import User
from app.services.coin import audit, config, fraud, ledger, notify, settings, wallet

GATEWAY = "vizu_coin"
PAYMENT_METHOD = "VIZU_COIN"


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _price(code: str) -> int | None:
    from app.services.vizu_pay import offers

    offer = offers.offer(code)
    price = offer.get("sale_price") if offer else None
    return int(price) if price else None


def _eligible_codes(db: Session) -> set[str]:
    return set(db.scalars(select(CoinVcOffer.offer_code).where(CoinVcOffer.enabled.is_(True))))


def _view(db: Session, code: str, balance: int, owned: set[str]) -> dict | None:
    from app.services.vizu_pay import offers

    price = _price(code)
    if price is None or not offers.is_purchasable(code):
        return None
    vc = config.vc_for_uzs(price)
    return {"code": code, "label": offers.offer_label(code), "levels": offers.offer_levels(code), "duration_days": offers.duration_days(code), "price_uzs": price, "price_vc": vc,
            "balance_after": balance - vc, "can_afford": balance >= vc, "owned": set(offers.offer_levels(code)) <= owned}


def spendable(db: Session, user_id, categories: list[str]) -> int:
    b = ledger.balances(db, user_id)
    return sum(b[c] for c in categories if c in config.CATEGORIES)


def list_offers(db: Session, user: User) -> dict:
    """The packages this student could pay with VC right now (enabled by an administrator + on sale)."""
    from app.services.vizu_pay.access import owned_levels

    cfg = settings.get_all(db)
    cats = [c for c in cfg["course_spend_categories"] if c in config.CATEGORIES]
    balance = spendable(db, user.id, cats)
    owned = owned_levels(user)
    items = [v for v in (_view(db, code, balance, owned) for code in sorted(_eligible_codes(db))) if v] if config.FULL_VC_PAYMENT_ALLOWED else []
    return {"enabled": bool(cfg["course_vc_enabled"]) and config.FULL_VC_PAYMENT_ALLOWED, "balance": balance, "rate_uzs": config.VC_TO_UZS, "items": items}


def _spend_legs(user_id, accounts, price: int, categories: list[str]) -> list[ledger.Leg]:
    legs, left = [], price
    for category in config.SPEND_ORDER:
        if category not in categories:
            continue
        take = min(left, accounts[category].balance)
        if take > 0:
            legs.append(ledger.debit(category, take, user_id))
            left -= take
    if left > 0:
        raise _err(409, "INSUFFICIENT_BALANCE")
    legs.append(ledger.credit("COURSES", price))
    return legs


def purchase(db: Session, user: User, code: str, client_key: str, confirm: bool) -> dict:
    from app.services.vizu_pay import offers
    from app.services.vizu_pay import plans as plan_config
    from app.services.vizu_pay import purchases as pay_purchases
    from app.services.vizu_pay.access import owned_levels
    from app.services.vizu_pay.service import VizuPayService

    fraud.throttle(user.id, "course_vc_purchase", 10, 60)
    client_key = (client_key or "").strip()
    if not 8 <= len(client_key) <= 80:
        raise _err(422, "IDEMPOTENCY_KEY_INVALID")
    key = f"course:{user.id}:{client_key}"
    previous = ledger.get_by_key(db, key)
    if previous is not None:
        order = db.get(SubscriptionOrder, previous.related_id) if previous.related_id else None
        return {"order_id": str(order.id) if order else None, "plan": order.plan if order else None, "price_vc": int(previous.amount), "repeated": True}
    if not config.FULL_VC_PAYMENT_ALLOWED:  # the 50 % rule: a course is never paid completely with VC (part payment: services/coin/checkout.py)
        raise _err(403, "FULL_VC_PAYMENT_NOT_ALLOWED")
    cfg = settings.get_all(db)
    if not cfg["course_vc_enabled"]:
        raise _err(403, "COURSE_VC_DISABLED")
    # the SERVER decides what can be paid with VC: an Angebote package that an administrator enabled, nothing else
    if not offers.is_offer(code) or code not in _eligible_codes(db):
        raise _err(403, "VC_NOT_ALLOWED")
    if not offers.is_purchasable(code):
        raise _err(409, "OFFER_NOT_AVAILABLE")
    if confirm is not True:
        raise _err(422, "CONFIRMATION_REQUIRED")
    price_uzs = _price(code)
    if not price_uzs:
        raise _err(409, "OFFER_NOT_AVAILABLE")
    price_vc = config.vc_for_uzs(price_uzs)
    wallet.require_status(db, user.id, "spend")
    categories = [c for c in cfg["course_spend_categories"] if c in config.CATEGORIES]
    db.query(User.id).filter(User.id == user.id).with_for_update().first()  # serialises this student's checkouts
    if set(offers.offer_levels(code)) <= owned_levels(user):
        raise _err(409, "OFFER_ALREADY_OWNED")
    if VizuPayService(db)._has_open_order(user):
        raise _err(409, "PAYMENT_REQUEST_ALREADY_PENDING")
    order_id = uuid4()
    now = datetime.now(timezone.utc)
    with db.begin_nested():  # any failure below takes the debit back with the savepoint: never VC paid without the course
        accounts = ledger.lock_user_accounts(db, user.id)
        tx, applied = ledger.post(db, tx_type="SPEND", legs=_spend_legs(user.id, accounts, price_vc, categories), idempotency_key=key, user_id=user.id,
                                  related_type="subscription_order", related_id=order_id, description_key="course_purchase", meta={"offer": code, "price_uzs": price_uzs})
        if not applied:
            order = db.get(SubscriptionOrder, tx.related_id) if tx.related_id else None
            return {"order_id": str(order.id) if order else None, "plan": code, "price_vc": int(tx.amount), "repeated": True}
        order = SubscriptionOrder(
            id=order_id, user_id=user.id, plan=code, duration_days=offers.duration_days(code), included_levels=offers.offer_levels(code), base_amount=price_uzs,
            discount_amount=price_uzs, promo_discount_amount=0, reward_discount_amount=0, final_amount=0, currency="UZS", payment_method=PAYMENT_METHOD,
            status=plan_config.STATUS_APPROVED, gateway=GATEWAY, gateway_reference=tx.reference, admin_note=f"Paid with {price_vc} VC ({tx.reference})", paid_at=now,
            reviewed_at=now.replace(tzinfo=None), expires_at=(now + timedelta(days=plan_config.ORDER_REVIEW_WINDOW_DAYS)).replace(tzinfo=None),
        )
        pay_purchases.activate_course_access(order, now)
        db.add(order)
        db.flush()
    for name in ("owned_levels", "order_windows"):  # the access helpers cache per session: the new order must be seen at once
        db.info.pop(f"vizu_pay_access:{name}", None)
    notify.user(db, user.id, "VIZU Coin", f"«{offers.offer_label(code)}» kursi {config.LABELS_UZ['course_purchase'].split(' (')[0].lower()}: −{price_vc} VC.", "/kurse")
    audit.record(db, actor_id=user.id, action="course_paid_with_vc", entity="subscription_order", entity_id=order_id, target_user_id=user.id,
                 after={"offer": code, "price_vc": price_vc, "price_uzs": price_uzs}, ip=None)
    db.commit()
    return {"order_id": str(order_id), "plan": code, "price_vc": price_vc, "price_uzs": price_uzs, "reference": tx.reference, "repeated": False}


def refund_order(db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    """Called by the existing refund flow for a VC-paid order: the VC debit is reversed (REFUND) so the student gets the VC back. Idempotent."""
    tx = db.scalar(select(CoinLedgerTransaction).where(CoinLedgerTransaction.related_type == "subscription_order", CoinLedgerTransaction.related_id == str(order.id),
                                                       CoinLedgerTransaction.type == "SPEND"))
    if tx is None:
        return
    ledger.reverse(db, tx.id, reason=(reason or "Kurs xaridi qaytarildi")[:250], idempotency_key=f"course-refund:{order.id}", description_key="course_refund", tx_type="REFUND")
    notify.user(db, order.user_id, "VIZU Coin", f"Kurs xaridi qaytarildi: +{int(tx.amount)} VC.", "/wallet")


# ---- admin ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def admin_list(db: Session) -> list[dict]:
    from app.services.vizu_pay import offers

    enabled = _eligible_codes(db)
    out = []
    for item in offers.list_offers():
        code = item.get("code") or item.get("plan")
        if not code:
            continue
        price = _price(code)
        out.append({"code": code, "label": offers.offer_label(code), "price_uzs": price, "price_vc": config.vc_for_uzs(price) if price else None, "vc_enabled": code in enabled,
                    "status": item.get("status")})
    return out


def admin_set(db: Session, admin, code: str, enabled: bool, ip: str | None = None) -> dict:
    from app.services.vizu_pay import offers

    if not offers.is_offer(code):
        raise _err(404, "OFFER_NOT_FOUND")
    row = db.scalar(select(CoinVcOffer).where(CoinVcOffer.offer_code == code).with_for_update())
    before = bool(row.enabled) if row else False
    if row is None:
        row = CoinVcOffer(offer_code=code, enabled=bool(enabled), updated_by=admin.id)
        db.add(row)
    else:
        row.enabled, row.updated_by = bool(enabled), admin.id
    audit.record(db, actor_id=admin.id, action="course_vc_flag", entity="vc_offer", entity_id=None, before={"offer": code, "enabled": before}, after={"offer": code, "enabled": bool(enabled)}, ip=ip)
    db.commit()
    return {"code": code, "vc_enabled": bool(enabled)}
