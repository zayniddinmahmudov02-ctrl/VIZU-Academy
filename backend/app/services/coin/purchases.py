"""VC packages and VC purchase orders.

Flow: the student picks an ACTIVE package -> the server creates a PENDING order with a snapshot of VC amount, bonus and price (the price is never taken from the browser) -> payment:
* manual gateway (the only one that exists today, same idea as VIZU Pay): the student pays by card transfer and sends a payment note -> AWAITING_REVIEW -> an administrator checks the
  transfer and approves (or rejects with a reason);
* automated gateway: only the provider's signed server callback (`process_webhook`) can confirm; it reuses the VIZU Pay gateway registry / `PaymentGateway.parse_webhook`, so a
  provider added there (with its secret) works for VC too. No provider is registered today -> 404 PAYMENT_PROVIDER_NOT_CONFIGURED. The browser never reports a payment as successful.
* Crediting is the ledger only: `vc_amount` as PURCHASED VC (type PURCHASE) and the bonus as PROMO VC (type PURCHASE_BONUS: a bonus is a promotion, not a purchase), both with
  idempotency keys derived from the order id, so approving twice / a repeated callback can never credit twice.
* A refund reverses the credit transactions (REFUND); it is refused when the student already spent that VC (no negative balance)."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.coin import CoinPackage, CoinPaymentEvent, CoinPurchaseOrder
from app.services.coin import audit, fraud, ledger, notify, settings, wallet
from app.services.vizu_pay import admin_alerts, gateways

PAID_LIKE = ("PAID",)
OPEN_STATUSES = ("PENDING", "AWAITING_REVIEW")


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def available_gateways() -> list[str]:
    return ["manual"] + sorted(name for name, gw in gateways.GATEWAYS.items() if not gw.requires_manual_proof())


def package_view(p: CoinPackage, admin: bool = False) -> dict:
    item = {"id": str(p.id), "code": p.code, "name": p.name, "description": p.description, "vc_amount": int(p.vc_amount), "bonus_vc": int(p.bonus_vc),
            "total_vc": int(p.vc_amount) + int(p.bonus_vc), "price_uzs": int(p.price_uzs), "image_url": p.image_url, "promo_label": p.promo_label, "sort_order": p.sort_order}
    if admin:
        item.update(is_active=p.is_active, per_user_limit=p.per_user_limit, starts_at=p.starts_at, ends_at=p.ends_at)
    return item


def _on_sale(p: CoinPackage, now: datetime) -> bool:
    return p.is_active and not (p.starts_at and now < p.starts_at) and not (p.ends_at and now > p.ends_at)


def list_packages(db: Session, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    rows = db.scalars(select(CoinPackage).order_by(CoinPackage.sort_order, CoinPackage.price_uzs)).all()
    return [package_view(p) for p in rows if _on_sale(p, now)]


def order_view(o: CoinPurchaseOrder, admin: bool = False) -> dict:
    item = {"id": str(o.id), "package_name": o.package_name, "vc_amount": int(o.vc_amount), "bonus_vc": int(o.bonus_vc), "price_uzs": int(o.price_uzs), "currency": o.currency,
            "gateway": o.gateway, "status": o.status, "status_reason": o.status_reason, "payer_note": o.payer_note, "created_at": o.created_at, "paid_at": o.paid_at}
    if admin:
        item.update(user_id=str(o.user_id), gateway_reference=o.gateway_reference, reviewed_by=str(o.reviewed_by) if o.reviewed_by else None)
    return item


def create_order(db: Session, user, package_id, gateway: str = "manual") -> CoinPurchaseOrder:
    fraud.throttle(user.id, "purchase_order", 10, 600)
    if not settings.get_all(db)["purchases_enabled"]:
        raise _err(403, "PURCHASES_DISABLED")
    wallet.require_status(db, user.id, "purchase_order")
    if gateway not in available_gateways():
        raise _err(404, "PAYMENT_PROVIDER_NOT_CONFIGURED")
    package = db.get(CoinPackage, package_id)
    now = datetime.now(timezone.utc)
    if package is None or not _on_sale(package, now):
        raise _err(404, "PACKAGE_NOT_AVAILABLE")
    if package.per_user_limit is not None:
        bought = db.scalar(select(func.count()).select_from(CoinPurchaseOrder).where(
            CoinPurchaseOrder.user_id == user.id, CoinPurchaseOrder.package_id == package.id, CoinPurchaseOrder.status.in_(("PENDING", "AWAITING_REVIEW", "PAID")))) or 0
        if bought >= package.per_user_limit:
            raise _err(409, "PACKAGE_LIMIT_REACHED")
    open_orders = db.scalar(select(func.count()).select_from(CoinPurchaseOrder).where(CoinPurchaseOrder.user_id == user.id, CoinPurchaseOrder.status.in_(OPEN_STATUSES))) or 0
    if open_orders >= 5:
        raise _err(409, "TOO_MANY_OPEN_ORDERS")
    order = CoinPurchaseOrder(user_id=user.id, package_id=package.id, package_name=package.name, vc_amount=package.vc_amount, bonus_vc=package.bonus_vc,
                              price_uzs=package.price_uzs, currency="UZS", gateway=gateway, status="PENDING")
    db.add(order)
    db.commit()
    return order


def own_order(db: Session, user, order_id, lock: bool = False) -> CoinPurchaseOrder:
    query = select(CoinPurchaseOrder).where(CoinPurchaseOrder.id == order_id, CoinPurchaseOrder.user_id == user.id)  # a foreign order is "not found", never "forbidden"
    order = db.scalar(query.with_for_update() if lock else query)
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    return order


def submit_payment(db: Session, user, order_id, note: str) -> CoinPurchaseOrder:
    """Manual gateway: the student says how / when they paid; the order waits for an administrator."""
    fraud.throttle(user.id, "purchase_note", 10, 600)
    note = (note or "").strip()
    if len(note) < 5 or len(note) > 300:
        raise _err(422, "PAYMENT_NOTE_INVALID")
    order = own_order(db, user, order_id, lock=True)
    if order.gateway != "manual":
        raise _err(409, "ORDER_NOT_MANUAL")
    if order.status not in OPEN_STATUSES:
        raise _err(409, "ORDER_NOT_OPEN")
    first = order.status == "PENDING"  # a corrected note is not a new payment
    order.payer_note, order.status = note, "AWAITING_REVIEW"
    db.commit()
    if first:
        admin_alerts.new_payment(user, f"VIZU Coin: {order.package_name}", order.price_uzs, admin_alerts.COINS_LINK)
    return order


def cancel_order(db: Session, user, order_id) -> CoinPurchaseOrder:
    order = own_order(db, user, order_id, lock=True)
    if order.status not in OPEN_STATUSES:
        raise _err(409, "ORDER_NOT_OPEN")
    order.status, order.status_reason = "CANCELLED", "Cancelled by the student"
    db.commit()
    return order


def list_orders(db: Session, user, page: int = 1, page_size: int = 20) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 100)
    where = CoinPurchaseOrder.user_id == user.id
    total = db.scalar(select(func.count()).select_from(CoinPurchaseOrder).where(where)) or 0
    rows = db.scalars(select(CoinPurchaseOrder).where(where).order_by(CoinPurchaseOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [order_view(o) for o in rows], "page": page, "page_size": page_size, "total": int(total)}


# ---- crediting -------------------------------------------------------------------------------------------------------------------------------------------------------------


def _credit(db: Session, order: CoinPurchaseOrder, actor_id) -> None:
    """Credits a verified payment (the caller holds the order's row lock and has checked amount / currency / gateway)."""
    if order.status == "PAID":
        return
    wallet.require_status(db, order.user_id, "credit")
    tx, applied = ledger.credit_user(db, user_id=order.user_id, category="PURCHASED", amount=int(order.vc_amount), tx_type="PURCHASE", idempotency_key=f"purchase:{order.id}",
                                     related_type="coin_purchase_order", related_id=order.id, description_key="purchase", meta={"price_uzs": int(order.price_uzs), "gateway": order.gateway})
    if int(order.bonus_vc) > 0:
        ledger.credit_user(db, user_id=order.user_id, category="PROMO", amount=int(order.bonus_vc), tx_type="PURCHASE_BONUS", idempotency_key=f"purchase-bonus:{order.id}",
                           related_type="coin_purchase_order", related_id=order.id, description_key="purchase_bonus")
    order.status, order.paid_at, order.credit_tx_id, order.reviewed_by = "PAID", datetime.now(timezone.utc), tx.id, actor_id
    if applied:
        notify.purchased(db, order.user_id, int(order.vc_amount), int(order.bonus_vc))


def approve_manual(db: Session, admin, order_id, ip: str | None = None) -> CoinPurchaseOrder:
    order = db.scalar(select(CoinPurchaseOrder).where(CoinPurchaseOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.gateway != "manual":
        raise _err(409, "ORDER_NOT_MANUAL")  # an automated order is confirmed by its provider only
    if order.status == "PAID":
        return order  # idempotent
    if order.status not in OPEN_STATUSES:
        raise _err(409, "ORDER_NOT_OPEN")
    _credit(db, order, admin.id)
    audit.record(db, actor_id=admin.id, action="purchase_approved", entity="purchase_order", entity_id=order.id, target_user_id=order.user_id,
                 before={"status": "AWAITING_REVIEW"}, after={"status": "PAID", "vc": int(order.vc_amount), "bonus": int(order.bonus_vc), "price_uzs": int(order.price_uzs)}, ip=ip)
    db.commit()
    return order


def reject_manual(db: Session, admin, order_id, reason: str, ip: str | None = None) -> CoinPurchaseOrder:
    if not reason or len(reason.strip()) < 3:
        raise _err(422, "REASON_REQUIRED")
    order = db.scalar(select(CoinPurchaseOrder).where(CoinPurchaseOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.status not in OPEN_STATUSES:
        raise _err(409, "ORDER_NOT_OPEN")
    previous = order.status
    order.status, order.status_reason, order.reviewed_by = "FAILED", reason.strip()[:300], admin.id
    audit.record(db, actor_id=admin.id, action="purchase_rejected", entity="purchase_order", entity_id=order.id, target_user_id=order.user_id, before={"status": previous},
                 after={"status": "FAILED"}, reason=reason, ip=ip)
    notify.purchase_failed(db, order.user_id, order.package_name, reason.strip())
    db.commit()
    return order


def refund_order(db: Session, admin, order_id, reason: str, ip: str | None = None) -> CoinPurchaseOrder:
    if not reason or len(reason.strip()) < 5:
        raise _err(422, "REASON_REQUIRED")
    order = db.scalar(select(CoinPurchaseOrder).where(CoinPurchaseOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.status != "PAID" or order.credit_tx_id is None:
        raise _err(409, "ORDER_NOT_REFUNDABLE")
    _refund(db, order, reason.strip(), admin.id)
    audit.record(db, actor_id=admin.id, action="purchase_refunded", entity="purchase_order", entity_id=order.id, target_user_id=order.user_id, before={"status": "PAID"},
                 after={"status": "REFUNDED"}, reason=reason, ip=ip)
    db.commit()
    return order


def _refund(db: Session, order: CoinPurchaseOrder, reason: str, actor_id) -> None:
    wallet.get_or_create(db, order.user_id)
    ledger.lock_user_accounts(db, order.user_id)
    with db.begin_nested():  # both reversals or none: a half refund must never remain
        tx, _ = ledger.reverse(db, order.credit_tx_id, reason=reason, idempotency_key=f"refund:{order.id}", description_key="purchase_refund", tx_type="REFUND")
        bonus = ledger.get_by_key(db, f"purchase-bonus:{order.id}")
        if bonus is not None:
            ledger.reverse(db, bonus.id, reason=reason, idempotency_key=f"refund-bonus:{order.id}", description_key="purchase_refund", tx_type="REFUND")
    order.status, order.status_reason, order.refund_tx_id, order.reviewed_by = "REFUNDED", reason[:300], tx.id, actor_id


# ---- automated gateway callbacks --------------------------------------------------------------------------------------------------------------------------------------


def process_webhook(db: Session, provider: str, headers, body: bytes, ip: str | None) -> dict:
    gateway = gateways.GATEWAYS.get(provider)
    if gateway is None or gateway.requires_manual_proof():
        raise _err(404, "PAYMENT_PROVIDER_NOT_CONFIGURED")
    try:
        event = gateway.parse_webhook(headers, body)
    except gateways.InvalidWebhook:
        raise _err(401, "INVALID_WEBHOOK") from None
    if event.status not in gateways.EVENTS or not event.transaction_id or len(event.transaction_id) > 255:
        raise _err(422, "INVALID_PAYMENT_EVENT")
    order = None
    try:
        order = db.scalar(select(CoinPurchaseOrder).where(CoinPurchaseOrder.id == UUID(str(event.order_id))).with_for_update())
    except (ValueError, TypeError):
        order = None
    seen = db.scalar(select(CoinPaymentEvent).where(CoinPaymentEvent.provider == provider, CoinPaymentEvent.transaction_id == event.transaction_id,
                                                    CoinPaymentEvent.event_status == event.status))
    if seen is not None:
        db.rollback()
        return {"ok": True, "duplicate": True, "result": seen.result}
    result, detail = _apply_event(db, order, provider, event)
    db.add(CoinPaymentEvent(order_id=order.id if order else None, provider=provider, transaction_id=event.transaction_id, event_status=event.status, amount=event.amount,
                            currency=event.currency[:10], result=result, detail=detail))
    try:
        db.commit()
    except IntegrityError:  # the same message arrived twice at once
        db.rollback()
        return {"ok": True, "duplicate": True, "result": "IGNORED"}
    return {"ok": True, "duplicate": False, "result": result}


def _apply_event(db: Session, order: CoinPurchaseOrder | None, provider: str, event) -> tuple[str, str | None]:
    if order is None:
        return "UNKNOWN_ORDER", None
    if order.gateway != provider:
        return "MISMATCH", f"order belongs to gateway '{order.gateway}'"
    if int(event.amount) != int(order.price_uzs) or event.currency.upper() != order.currency.upper():
        return "MISMATCH", f"expected {order.price_uzs} {order.currency}, provider reported {event.amount} {event.currency}"
    pending = order.status in OPEN_STATUSES
    if event.status == gateways.EVENT_PAID and pending:
        order.gateway_reference = event.transaction_id
        try:
            with db.begin_nested():
                _credit(db, order, None)
        except HTTPException as exc:  # e.g. a frozen wallet: recorded, the administrator decides
            return "IGNORED", str(exc.detail)
        return "APPLIED", None
    if event.status in (gateways.EVENT_FAILED, gateways.EVENT_CANCELLED) and pending:
        order.status, order.status_reason = ("FAILED", "Payment failed") if event.status == gateways.EVENT_FAILED else ("CANCELLED", "Payment cancelled")
        if event.status == gateways.EVENT_FAILED:
            notify.purchase_failed(db, order.user_id, order.package_name)
        return "APPLIED", None
    if event.status == gateways.EVENT_REFUNDED and order.status == "PAID":
        try:
            with db.begin_nested():
                _refund(db, order, "Refunded by the payment provider", None)
        except HTTPException as exc:  # the VC was spent already: the administrator decides
            fraud.flag(db, order.user_id, "REFUND_BLOCKED", "HIGH", {"order": str(order.id), "reason": str(exc.detail)})
            return "IGNORED", str(exc.detail)
        return "APPLIED", None
    return "IGNORED", f"order is {order.status}"


def admin_orders(db: Session, status: str | None = None, page: int = 1, page_size: int = 30) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 200)
    where = [CoinPurchaseOrder.status == status] if status else []
    total = db.scalar(select(func.count()).select_from(CoinPurchaseOrder).where(*where)) or 0
    rows = db.scalars(select(CoinPurchaseOrder).where(*where).order_by(CoinPurchaseOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [order_view(o, admin=True) for o in rows], "page": page, "page_size": page_size, "total": int(total)}
