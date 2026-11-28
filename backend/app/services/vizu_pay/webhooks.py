"""Verified payment-provider callbacks (provider-independent; no provider is registered today, so every call answers 404
PAYMENT_PROVIDER_NOT_CONFIGURED until one is added to gateways.GATEWAYS with its secret).

Only the provider's signed server message changes an order. The order must belong to that gateway and the reported amount and currency must
equal the order's own (the server's price, fixed at checkout). Every verified message is written to payment_transactions; the same
(provider, transaction id, status) is applied once (row lock on the order + unique key). A payment for an order that is no longer pending
is recorded as IGNORED for the admin to look at — access is never opened by it."""

from collections.abc import Mapping
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.payment_transaction import PaymentTransaction
from app.models.subscription_order import SubscriptionOrder

from . import gateways, lifecycle
from . import plans as plan_config

APPLIED, IGNORED, MISMATCH, UNKNOWN_ORDER = "APPLIED", "IGNORED", "MISMATCH", "UNKNOWN_ORDER"


def _existing(db: Session, provider: str, event: gateways.PaymentEvent) -> PaymentTransaction | None:
    return db.scalar(select(PaymentTransaction).where(
        PaymentTransaction.provider == provider, PaymentTransaction.transaction_id == event.transaction_id,
        PaymentTransaction.event_status == event.status))


def _lock_order(db: Session, order_id: str) -> SubscriptionOrder | None:
    try:
        oid = UUID(order_id)
    except (ValueError, TypeError):
        return None
    return db.scalar(select(SubscriptionOrder).where(SubscriptionOrder.id == oid).with_for_update())


def _apply(db: Session, order: SubscriptionOrder | None, provider: str, event: gateways.PaymentEvent) -> tuple[str, str | None]:
    if order is None:
        return UNKNOWN_ORDER, None
    if order.gateway != provider:
        return MISMATCH, f"order belongs to gateway '{order.gateway}'"
    if event.amount != order.final_amount or event.currency.upper() != order.currency.upper():
        return MISMATCH, f"expected {order.final_amount} {order.currency}, provider reported {event.amount} {event.currency}"
    pending = order.status == plan_config.STATUS_PENDING
    if event.status == gateways.EVENT_PAID and pending:
        order.gateway_reference = event.transaction_id
        lifecycle.activate(db, order, None)
    elif event.status == gateways.EVENT_FAILED and pending:
        lifecycle.close(db, order, plan_config.STATUS_FAILED, "Payment failed", None)
    elif event.status == gateways.EVENT_CANCELLED and pending:
        lifecycle.close(db, order, plan_config.STATUS_CANCELLED, "Payment cancelled", None)
    elif event.status == gateways.EVENT_REFUNDED and order.status == plan_config.STATUS_APPROVED:
        lifecycle.refund(db, order, None, "Refunded by the payment provider")
    else:
        return IGNORED, f"order is {order.status}"
    return APPLIED, None


def process(db: Session, provider: str, headers: Mapping[str, str], body: bytes, ip: str | None) -> dict:
    gateway = gateways.GATEWAYS.get(provider)
    if gateway is None or gateway.requires_manual_proof():
        raise HTTPException(status_code=404, detail="PAYMENT_PROVIDER_NOT_CONFIGURED")
    try:
        event = gateway.parse_webhook(headers, body)
    except gateways.InvalidWebhook:
        raise HTTPException(status_code=401, detail="INVALID_WEBHOOK") from None
    if event.status not in gateways.EVENTS or not event.transaction_id or len(event.transaction_id) > 255:
        raise HTTPException(status_code=422, detail="INVALID_PAYMENT_EVENT")

    order = _lock_order(db, event.order_id)
    seen = _existing(db, provider, event)
    if seen is not None:
        db.rollback()
        return {"ok": True, "duplicate": True, "result": seen.result}
    try:
        result, detail = _apply(db, order, provider, event)
    except HTTPException as exc:  # e.g. the Multilevel Premium is already held: record it, the admin decides
        db.rollback()
        order = _lock_order(db, event.order_id)
        result, detail = IGNORED, str(exc.detail)
    db.add(PaymentTransaction(order_id=order.id if order else None, provider=provider, transaction_id=event.transaction_id,
                              event_status=event.status, amount=event.amount, currency=event.currency[:10], result=result, detail=detail))
    try:
        db.commit()
    except IntegrityError:  # the same message arrived twice at once
        db.rollback()
        return {"ok": True, "duplicate": True, "result": IGNORED}
    write_audit(db, actor_id=None, action="order_provider_event", target_user_id=order.user_id if order else None,
                details=f"provider={provider}, tx={event.transaction_id}, event={event.status}, result={result}", ip_address=ip)
    return {"ok": True, "duplicate": False, "result": result}


def transactions_for_order(db: Session, order_id: str) -> list[dict]:
    try:
        oid = UUID(order_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Order not found") from None
    rows = db.scalars(select(PaymentTransaction).where(PaymentTransaction.order_id == oid).order_by(PaymentTransaction.created_at.asc()))
    return [{"id": str(t.id), "provider": t.provider, "transaction_id": t.transaction_id, "event_status": t.event_status, "amount": t.amount,
             "currency": t.currency, "result": t.result, "detail": t.detail, "created_at": t.created_at} for t in rows]
