"""Goethe A2 Modelltest — ONE purchase (default 29 000 UZS) opens Goethe A2 Modelltests 2-10, unlimited. Modelltest 1 stays a free first-attempt preview
(access.has_free_goethe_or_multilevel_attempt).

Same pattern as the Multilevel Premium (multilevel_premium.py), without promo codes:
* Product offers.GA2_*, plan "GA2_MODELLTEST", entitlement product GOETHE_A2_MODELLTEST in `user_entitlements`; the Super Admin may change the price or
  stop the sale (app_settings["goethe_a2_modelltest"], audited). The price is always the server's, never the client's.
* Access = an active entitlement row (revoked_at IS NULL), a staff role, or an owned A2 course: "Wenn du unseren A2-Kurs kaufst, erhältst du diese
  Prüfungsvorbereitung kostenlos" — decided on the server by access.owns_level(user, "A2"); an A2 owner can not (and need not) buy it (409 INCLUDED_WITH_A2).
* It is granted only when the Super Admin approves the student's order (manual card transfer: receipt, or "Chek mavjud emas" with date + time of the
  transfer). A pending, rejected or cancelled order opens nothing; one open request at a time; a refund revokes the entitlement.
* Goethe orders never block or count as a course order (offers.ENTITLEMENT_PLANS)."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.app_setting import AppSetting
from app.models.subscription_order import SubscriptionOrder
from app.models.user import User
from app.models.user_entitlement import PRODUCT_GOETHE_A2, SOURCE_PAYMENT, UserEntitlement

from . import admin_alerts
from . import offers as offer_config
from . import plans as plan_config
from .multilevel_premium import MAX_NOTE, MAX_PRICE, MIN_PRICE, PAYMENT_METHOD, STATUS_ACTIVE, STATUS_DISABLED, _paid_at

PLAN = offer_config.GA2_PLAN
SETTINGS_KEY = "goethe_a2_modelltest"


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------- product + settings
def settings(db: Session) -> dict:
    value = dict(db.scalar(select(AppSetting.value).where(AppSetting.key == SETTINGS_KEY)) or {})
    price, status = value.get("price"), value.get("status")
    return {"price": price if isinstance(price, int) and not isinstance(price, bool) and MIN_PRICE <= price <= MAX_PRICE else offer_config.GA2_PRICE,
            "status": status if status in (STATUS_ACTIVE, STATUS_DISABLED) else STATUS_ACTIVE}


def product(db: Session) -> dict:
    s = settings(db)
    return {"code": PLAN, "product": offer_config.GA2_PRODUCT, "label": offer_config.GA2_LABEL, "price": s["price"], "currency": "UZS", "status": s["status"],
            "purchasable": s["status"] == STATUS_ACTIVE, "unlimited": True, "default_price": offer_config.GA2_PRICE}


def update_settings(db: Session, actor: User, payload: dict, ip: str | None) -> dict:
    """Super Admin: price (MIN_PRICE..MAX_PRICE UZS) and sale status. Existing orders keep the amount they were made with."""
    import json

    current = settings(db)
    clean = dict(current)
    if payload.get("price") is not None:
        price = payload["price"]
        if not isinstance(price, int) or isinstance(price, bool) or not MIN_PRICE <= price <= MAX_PRICE:
            raise _err(422, f"INVALID_PRICE: {MIN_PRICE}–{MAX_PRICE} UZS")
        clean["price"] = price
    if payload.get("status") is not None:
        if payload["status"] not in (STATUS_ACTIVE, STATUS_DISABLED):
            raise _err(422, "INVALID_STATUS")
        clean["status"] = payload["status"]
    row = db.scalar(select(AppSetting).where(AppSetting.key == SETTINGS_KEY))
    if row is None:
        db.add(AppSetting(key=SETTINGS_KEY, value=clean, updated_by=actor.id))
    else:
        row.value = clean
        row.updated_by = actor.id
    db.commit()
    write_audit(db, str(actor.id), "ga2_settings_updated", details=json.dumps({"before": current, "after": clean}), ip_address=ip)
    return product(db)


# ---------------------------------------------------------------- entitlement
def active_entitlement(db: Session, user_id, lock: bool = False) -> UserEntitlement | None:
    query = select(UserEntitlement).where(UserEntitlement.user_id == user_id, UserEntitlement.product == PRODUCT_GOETHE_A2, UserEntitlement.revoked_at.is_(None))
    if lock:
        query = query.with_for_update()
    ent = db.scalar(query)
    return None if ent is not None and ent.expires_at is not None and ent.expires_at <= _now() else ent


def grant_for_order(db: Session, order: SubscriptionOrder, actor: User | None) -> UserEntitlement:
    """Called inside vizu_pay.lifecycle.activate (same transaction, order row locked) by the admin approval or a verified webhook (actor None)."""
    if active_entitlement(db, order.user_id, lock=True) is not None:
        raise _err(409, "ALREADY_ENTITLED: Der Student hat die Goethe A2 Modelltests bereits — Anfrage ablehnen.")
    now = _now()
    order.purchase_date = now
    order.access_start_date = now
    order.access_end_date = None  # unlimited
    ent = UserEntitlement(user_id=order.user_id, product=PRODUCT_GOETHE_A2, source=SOURCE_PAYMENT, order_id=order.id, granted_by_id=actor.id if actor else None,
                          granted_at=now)
    db.add(ent)
    return ent


def revoke_for_order(db: Session, order: SubscriptionOrder, actor: User | None, reason: str | None) -> None:
    for ent in db.scalars(select(UserEntitlement).where(UserEntitlement.order_id == order.id, UserEntitlement.revoked_at.is_(None))):
        ent.revoked_at = _now()
        ent.revoked_by_id = actor.id if actor else None
        ent.revoke_reason = (reason or "refund").strip()[:500]


# ---------------------------------------------------------------- student
def _orders(user_id):
    return select(SubscriptionOrder).where(SubscriptionOrder.user_id == user_id, SubscriptionOrder.plan == PLAN)


def pending_order(db: Session, user_id) -> SubscriptionOrder | None:
    return db.scalar(_orders(user_id).where(SubscriptionOrder.status == plan_config.STATUS_PENDING).order_by(SubscriptionOrder.created_at.desc()))


def tests_overview(db: Session) -> dict:
    from app.models.model_test import STATUS_PUBLISHED, ModelTest
    from app.services.mock_exam import goethe_a2

    ids = goethe_a2.level_ids(db)
    tests = list(db.scalars(select(ModelTest).where(ModelTest.level_id.in_(ids), ModelTest.status != "ARCHIVED").order_by(ModelTest.sort_order))) if ids else []
    return {"total": len(tests), "available": sum(t.status == STATUS_PUBLISHED for t in tests), "free": sum(t.sort_order == 1 for t in tests),
            "locked": sum(t.sort_order != 1 for t in tests)}


def included_with_a2(user: User) -> bool:
    from .access import owns_level

    return owns_level(user, "A2")


def status(db: Session, user: User) -> dict:
    from .access import has_premium_bypass
    from .service import VizuPayService

    pay = VizuPayService(db)
    ent = active_entitlement(db, user.id)
    pending = pending_order(db, user.id)
    last = db.scalar(_orders(user.id).order_by(SubscriptionOrder.created_at.desc()))
    rejected = last if last is not None and last.status == plan_config.STATUS_REJECTED and ent is None and pending is None else None
    a2 = included_with_a2(user)
    return {
        "product": product(db), "cards": plan_config.PAYMENT_CARDS, "entitled": ent is not None, "staff": has_premium_bypass(user),
        "included_with_a2": a2,  # the A2 course owner gets the tests free (decided here, not in the browser)
        "has_access": ent is not None or a2 or has_premium_bypass(user),
        "entitlement": {"source": ent.source, "granted_at": ent.granted_at} if ent is not None else None,
        "pending_order": pay.serialize_order(pending) if pending is not None else None,
        "last_rejected": {"reason": rejected.rejection_reason, "reviewed_at": rejected.reviewed_at} if rejected is not None else None,
        "blocked": pay.is_user_blocked(user.id), "tests": tests_overview(db),
    }


def quote(db: Session, user: User, vc_amount: int | None = None) -> dict:
    """The Goethe A2 checkout price with the VIZU Coin part payment (at most 50 %, read only — create_order computes it again)."""
    from app.services.coin import checkout as coin_checkout

    base = product(db)["price"]
    vc = coin_checkout.preview(db, user, base, vc_amount)
    return {"plan": PLAN, "currency": "UZS", "base_amount": base, "final_amount": base, "vc": vc, "payable_amount": vc["payable_uzs"]}


async def create_order(db: Session, user: User, *, no_receipt: bool, paid_date: str | None, paid_time: str | None, note: str | None, proof: UploadFile | None,
                       ip: str | None, vc_amount: int = 0) -> dict:
    """A PENDING Goethe A2 request: the amount is the server's (price − VIZU Coin part payment of at most 50 %). A receipt (JPG / PNG / PDF, checked by content) is
    required unless the student ticks "Chek mavjud emas" — then date and time of the transfer are required."""
    from app.services.coin import checkout as coin_checkout

    from .service import MAX_PROOF_SIZE_BYTES, VizuPayError, VizuPayService

    pay = VizuPayService(db)
    prod = product(db)
    if not prod["purchasable"]:
        raise _err(409, "PRODUCT_NOT_AVAILABLE")
    if pay.is_user_blocked(user.id):
        raise _err(403, "PAYMENT_REQUEST_BLOCKED")
    if included_with_a2(user):
        raise _err(409, "INCLUDED_WITH_A2: Mit deinem A2-Kurs sind die Goethe A2 Modelltests bereits kostenlos enthalten.")
    paid_at = _paid_at(paid_date, paid_time)
    text_ = (note or "").strip()
    if len(text_) > MAX_NOTE:
        raise _err(422, "NOTE_TOO_LONG")
    has_file = proof is not None and bool(proof.filename)
    if no_receipt:
        if has_file:
            raise _err(422, "RECEIPT_AND_NO_RECEIPT")
        if paid_at is None:
            raise _err(422, "PAID_AT_REQUIRED")
    elif not has_file:
        raise _err(422, "RECEIPT_REQUIRED")
    contents = b""
    if has_file:
        contents = await proof.read()
        if not contents:
            raise VizuPayError("Payment proof file is empty.")
        if len(contents) > MAX_PROOF_SIZE_BYTES:
            raise VizuPayError("Payment proof file is too large (max 10MB).")
        await proof.seek(0)

    # serialize this student's requests (row lock until commit): a double submit cannot pass the checks twice
    db.query(User.id).filter(User.id == user.id).with_for_update().first()
    if active_entitlement(db, user.id) is not None:
        raise _err(409, "ALREADY_ENTITLED")
    if pending_order(db, user.id) is not None:
        raise _err(409, "PAYMENT_REQUEST_ALREADY_PENDING")

    base = prod["price"]
    order_id = uuid4()
    vc_discount = coin_checkout.settle(db, user, order_id, base, vc_amount, PLAN)  # <= 50 % of the price, booked here
    proof_path = proof_type = None
    if has_file:
        proof_path, proof_type = pay._build_proof_path(order_id, proof, contents)
        await pay.proof_storage.upload(proof, proof_path)
    order = SubscriptionOrder(
        id=order_id, user_id=user.id, plan=PLAN, duration_days=0, included_levels=None, base_amount=base, discount_amount=vc_discount, promo_discount_amount=0,
        reward_discount_amount=0, vc_amount=coin_checkout.vc_of(vc_discount), vc_discount_amount=vc_discount, final_amount=base - vc_discount, currency="UZS", payment_method=PAYMENT_METHOD, status=plan_config.STATUS_PENDING, proof_url=proof_path,
        proof_type=proof_type, gateway="manual", expires_at=None, paid_at=paid_at, no_receipt=bool(no_receipt), student_note=text_ or None,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    write_audit(db, actor_id=user.id, action="order_created", target_user_id=user.id,
                details=f"{PLAN}, final={order.final_amount} UZS, receipt={'no' if no_receipt else 'yes'}", ip_address=ip)
    admin_alerts.new_payment(user, plan_config.plan_label(PLAN), order.final_amount)
    return pay.serialize_order(order)
