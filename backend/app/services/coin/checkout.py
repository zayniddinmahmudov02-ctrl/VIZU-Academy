"""Paying PART of an order with VIZU Coin — one shared service for every VIZU Pay checkout (course / package orders, Multilevel Premium, Goethe A1).

* The 50 % rule (owner 2026-12-08, Shop): a student may cover at most half of the price that is still due (after promo and medal reward) with VC; at least the other half is paid
  in UZS through the normal manual payment (receipt, Super Admin approval). A full VC payment is impossible here: the ceiling `config.CHECKOUT_VC_MAX_PERCENT` is a constant, the
  admin setting `checkout_vc_max_percent` can only lower it, and the server REFUSES (it does not clamp) a larger amount, whatever the browser sent.
* While a time-limited action runs, no VC at all on its package (vizu_pay/sale_action.py, owner 2026-12-29); afterwards the 50 % rule applies again.
* The SERVER decides everything: the due amount comes from the order computation, the VC amount is only a request. 1 VC = `config.VC_TO_UZS` so'm, integers only (no floats):
  the VC limit rounds DOWN (the student never pays more than half in VC).
* One transaction: the VC are debited (origins from `shop_spend_categories`, promotional first) in the same database transaction that creates the order; the order carries
  `vc_amount` / `vc_discount_amount` and its `final_amount` is the UZS still to pay. Row-locked accounts + the idempotency key `order-vc:<order id>` make a double debit impossible.
* VC come back (REFUND reversal, once, idempotent) when the order is rejected, failed, cancelled, expired or refunded: `give_back`. The order's purchase reward is the existing
  one (20 VC for a confirmed, really paid order) and is taken back by the existing refund hook."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.coin import CoinLedgerTransaction
from app.services.coin import config, fraud, ledger, notify, settings, wallet


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _key(order_id) -> str:
    return f"order-vc:{order_id}"


def policy(db: Session) -> dict:
    cfg = settings.get_all(db)
    percent = max(0, min(int(cfg["checkout_vc_max_percent"]), config.CHECKOUT_VC_MAX_PERCENT))
    categories = [c for c in cfg["shop_spend_categories"] if c in config.CATEGORIES]
    return {"enabled": bool(cfg["wallet_enabled"] and cfg["checkout_vc_enabled"]) and percent > 0, "percent": percent, "categories": categories}


def max_vc(due_uzs: int, percent: int) -> int:
    """Most VC allowed on a price still due (percent of it, rounded down to whole VC)."""
    due = int(due_uzs)
    return 0 if due <= 0 else (due * int(percent) // 100) // config.VC_TO_UZS


def vc_of(discount_uzs: int) -> int:
    """The VC behind a UZS discount that `settle` returned (exact: it is always a whole number of VC)."""
    return int(discount_uzs) // config.VC_TO_UZS


def preview(db: Session, user, due_uzs: int, requested_vc: int | None = None, plan: str | None = None) -> dict:
    """What the student sees at checkout (read only): balance, the 50 % limit, the chosen amount (shown clamped to what is possible) and the UZS still to pay."""
    from app.services.coin.course_vc import spendable
    from app.services.vizu_pay import sale_action

    pol = policy(db)
    if sale_action.applies_to(plan):  # the action price is paid in UZS only
        pol = {**pol, "enabled": False, "percent": 0}
    balance = spendable(db, user.id, pol["categories"])
    limit = max_vc(due_uzs, pol["percent"]) if pol["enabled"] else 0
    usable = min(limit, balance)
    want = max(0, int(requested_vc or 0))
    selected = min(want, usable)
    discount = config.uzs(selected)
    return {
        "enabled": pol["enabled"], "rate_uzs": config.VC_TO_UZS, "percent": pol["percent"], "balance": balance, "balance_uzs": config.uzs(balance), "due_uzs": int(due_uzs),
        "max_vc": usable, "max_vc_uzs": config.uzs(usable), "limit_vc": limit, "min_cash_uzs": int(due_uzs) - config.uzs(limit), "selected_vc": selected, "discount_uzs": discount,
        "payable_uzs": int(due_uzs) - discount, "full_payment_allowed": False, "error": None if want == selected else "VC_LIMIT_EXCEEDED",
    }


def settle(db: Session, user, order_id, due_uzs: int, vc_amount, plan: str) -> int:
    """Validates the requested VC amount against the server's rules and books the debit; returns the UZS discount (0 = no VC used). Raises 4xx and books nothing otherwise.
    Call it inside the transaction that creates the order, before any file is stored."""
    try:
        vc = int(vc_amount or 0)
    except (TypeError, ValueError):
        raise _err(422, "VC_AMOUNT_INVALID") from None
    if vc == 0:
        return 0
    if vc < 0:
        raise _err(422, "VC_AMOUNT_INVALID")
    from app.services.vizu_pay import sale_action

    if sale_action.applies_to(plan):
        raise _err(409, "VC_NOT_ALLOWED_IN_ACTION")
    fraud.throttle(user.id, "checkout_vc", 10, 60)
    pol = policy(db)
    if not pol["enabled"]:
        raise _err(403, "CHECKOUT_VC_DISABLED")
    if int(due_uzs) <= 0:
        raise _err(422, "VC_NOT_APPLICABLE")
    limit = max_vc(due_uzs, pol["percent"])
    if vc > limit:
        raise _err(422, f"VC_LIMIT_EXCEEDED: at most {limit} VC ({pol['percent']} % of the price) can be paid with VC")
    wallet.require_status(db, user.id, "spend")
    from app.services.coin import course_vc

    with db.begin_nested():  # a failure takes the debit back with the savepoint: never VC paid without the order
        accounts = ledger.lock_user_accounts(db, user.id)
        tx, applied = ledger.post(db, tx_type="SPEND", legs=course_vc._spend_legs(user.id, accounts, vc, pol["categories"]), idempotency_key=_key(order_id), user_id=user.id,
                                  related_type="subscription_order", related_id=order_id, description_key="order_vc_payment",
                                  meta={"plan": plan, "due_uzs": int(due_uzs), "vc": vc})
        if not applied:
            raise _err(409, "VC_ALREADY_BOOKED")
    return config.uzs(vc)


def give_back(db: Session, order, reason: str | None) -> int:
    """The VC an order used return to the student (the debit is mirrored once, idempotent). Returns the VC given back (0 when nothing was paid with VC)."""
    if not int(order.vc_amount or 0):
        return 0
    tx = db.scalar(select(CoinLedgerTransaction).where(CoinLedgerTransaction.idempotency_key == _key(order.id)))
    if tx is None:
        return 0
    _, applied = ledger.reverse(db, tx.id, reason=(reason or "Buyurtma bekor bo'ldi")[:250], idempotency_key=f"order-vc-back:{order.id}", description_key="order_vc_release", tx_type="REFUND")
    if applied:
        notify.user(db, order.user_id, "VIZU Coin", f"Buyurtma yopildi: +{int(tx.amount)} VC hamyoningizga qaytarildi.", "/wallet")
    return int(tx.amount) if applied else 0
