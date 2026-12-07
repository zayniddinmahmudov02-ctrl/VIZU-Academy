"""VIZU Coin Shop: digital products bought with VC.

Purchase = ONE database transaction: lock the product row (stock / limits), debit the student's VC (promotional first, purchased last) into the SHOP account, create the order and
deliver (inventory item or "awaiting fulfillment"). The whole step runs in a savepoint: if the delivery fails, the debit is rolled back with it - the student is never charged for
something they did not receive - and a FAILED order (no debit) is recorded for the admin and the student is told. Idempotency: the client key (+ user id) is unique, a double click or
a retry returns the first order. A paid order that must be undone later is a REFUND (reversal of the spend transaction, stock and inventory restored).

Existing paid products (courses, Goethe A1 / Multilevel Modelltests) are NOT in the shop; they could only be added by an administrator as a product, which needs explicit owner approval."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.coin import SHOP_CATEGORIES, CoinShopOrder, CoinShopProduct, CoinUserItem
from app.services.coin import audit, config, fraud, ledger, notify, settings, wallet


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _on_sale(p: CoinShopProduct, now: datetime) -> bool:
    return p.is_active and not (p.starts_at and now < p.starts_at) and not (p.ends_at and now > p.ends_at) and (p.stock is None or p.stock > 0)


def product_view(p: CoinShopProduct, owned: int = 0, admin: bool = False) -> dict:
    item = {"id": str(p.id), "code": p.code, "name": p.name, "description": p.description, "image_url": p.image_url, "category": p.category, "price_vc": int(p.price_vc),
            "stock": p.stock, "per_user_limit": p.per_user_limit, "owned": owned, "sold_out": p.stock is not None and p.stock <= 0, "ends_at": p.ends_at}
    if admin:
        item.update(is_active=p.is_active, starts_at=p.starts_at, delivery_method=p.delivery_method, delivery_payload=p.delivery_payload, sort_order=p.sort_order)
    return item


def list_products(db: Session, user=None, category: str | None = None) -> list[dict]:
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(CoinShopProduct).order_by(CoinShopProduct.sort_order, CoinShopProduct.price_vc, CoinShopProduct.name)).all()
    owned = {}
    if user is not None:
        owned = {pid: int(q) for pid, q in db.execute(select(CoinUserItem.product_id, CoinUserItem.quantity).where(CoinUserItem.user_id == user.id))}
    return [product_view(p, owned.get(p.id, 0)) for p in rows if (p.is_active and not (p.starts_at and now < p.starts_at) and not (p.ends_at and now > p.ends_at))
            and (category is None or p.category == category)]


def get_product(db: Session, product_id, user=None) -> dict:
    p = db.get(CoinShopProduct, product_id)
    now = datetime.now(timezone.utc)
    if p is None or not p.is_active or (p.starts_at and now < p.starts_at) or (p.ends_at and now > p.ends_at):
        raise _err(404, "PRODUCT_NOT_FOUND")
    owned = 0
    if user is not None:
        owned = int(db.scalar(select(CoinUserItem.quantity).where(CoinUserItem.user_id == user.id, CoinUserItem.product_id == p.id)) or 0)
    return product_view(p, owned)


def order_view(o: CoinShopOrder, admin: bool = False) -> dict:
    item = {"id": str(o.id), "product_name": o.product_name, "quantity": o.quantity, "price_vc": int(o.price_vc), "status": o.status, "created_at": o.created_at, "delivered_at": o.delivered_at,
            "failure_reason": o.failure_reason}
    if admin:
        item["user_id"] = str(o.user_id)
    return item


def _spend_legs(user_id, accounts, price: int) -> list[ledger.Leg]:
    legs, left = [], price
    for category in config.SPEND_ORDER:
        take = min(left, accounts[category].balance)
        if take > 0:
            legs.append(ledger.debit(category, take, user_id))
            left -= take
    if left > 0:
        raise _err(409, "INSUFFICIENT_BALANCE")
    legs.append(ledger.credit("SHOP", price))
    return legs


def _deliver(db: Session, user_id, product: CoinShopProduct, order: CoinShopOrder) -> None:
    if product.delivery_method == "MANUAL":
        order.status = "AWAITING_FULFILLMENT"
        return
    item = db.scalar(select(CoinUserItem).where(CoinUserItem.user_id == user_id, CoinUserItem.product_id == product.id).with_for_update())
    if item is None:
        db.add(CoinUserItem(user_id=user_id, product_id=product.id, quantity=order.quantity))
    else:
        item.quantity += order.quantity
    order.status, order.delivered_at = "COMPLETED", datetime.now(timezone.utc)


def purchase(db: Session, user, product_id, client_key: str, quantity: int = 1) -> CoinShopOrder:
    fraud.throttle(user.id, "shop_purchase", 20, 60)
    client_key = (client_key or "").strip()
    if not 8 <= len(client_key) <= 80:
        raise _err(422, "IDEMPOTENCY_KEY_INVALID")
    if not isinstance(quantity, int) or not 1 <= quantity <= 20:
        raise _err(422, "QUANTITY_INVALID")
    key = f"{user.id}:{client_key}"
    previous = db.scalar(select(CoinShopOrder).where(CoinShopOrder.idempotency_key == key))
    if previous is not None:
        return previous
    if not settings.get_all(db)["shop_enabled"]:
        raise _err(403, "SHOP_DISABLED")
    wallet.require_status(db, user.id, "spend")
    product = db.scalar(select(CoinShopProduct).where(CoinShopProduct.id == product_id).with_for_update())
    now = datetime.now(timezone.utc)
    if product is None or not _on_sale(product, now):
        raise _err(404, "PRODUCT_NOT_AVAILABLE")
    if product.stock is not None and product.stock < quantity:
        raise _err(409, "OUT_OF_STOCK")
    if product.per_user_limit is not None:
        bought = int(db.scalar(select(func.coalesce(func.sum(CoinShopOrder.quantity), 0)).where(
            CoinShopOrder.user_id == user.id, CoinShopOrder.product_id == product.id, CoinShopOrder.status.in_(("COMPLETED", "AWAITING_FULFILLMENT")))) or 0)
        if bought + quantity > product.per_user_limit:
            raise _err(409, "PURCHASE_LIMIT_REACHED")
    price = int(product.price_vc) * quantity
    try:
        with db.begin_nested():
            accounts = ledger.lock_user_accounts(db, user.id)
            tx, _ = ledger.post(db, tx_type="SPEND", legs=_spend_legs(user.id, accounts, price), idempotency_key=f"shop:{key}", user_id=user.id, related_type="coin_shop_product",
                                related_id=product.id, description_key="shop_purchase", meta={"product": product.code, "quantity": quantity})
            order = CoinShopOrder(user_id=user.id, product_id=product.id, product_name=product.name, quantity=quantity, price_vc=price, status="COMPLETED", idempotency_key=key,
                                  spend_tx_id=tx.id)
            db.add(order)
            if product.stock is not None:
                product.stock -= quantity
            db.flush()
            _deliver(db, user.id, product, order)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001  delivery failed: the savepoint took the debit back
        failed = CoinShopOrder(user_id=user.id, product_id=product.id, product_name=product.name, quantity=quantity, price_vc=price, status="FAILED",
                               idempotency_key=f"{key}:failed:{uuid4().hex[:8]}", failure_reason=type(exc).__name__)
        db.add(failed)
        notify.shop_failed(db, user.id, product.name)
        db.commit()
        raise _err(502, "DELIVERY_FAILED") from None
    notify.shop_ok(db, user.id, product.name, price)
    db.commit()
    return order


def my_orders(db: Session, user, page: int = 1, page_size: int = 20) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 100)
    where = CoinShopOrder.user_id == user.id
    total = db.scalar(select(func.count()).select_from(CoinShopOrder).where(where)) or 0
    rows = db.scalars(select(CoinShopOrder).where(where).order_by(CoinShopOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [order_view(o) for o in rows], "page": page, "page_size": page_size, "total": int(total)}


def inventory(db: Session, user) -> list[dict]:
    rows = db.execute(select(CoinUserItem, CoinShopProduct).join(CoinShopProduct, CoinShopProduct.id == CoinUserItem.product_id)
                      .where(CoinUserItem.user_id == user.id, CoinUserItem.quantity > 0).order_by(CoinShopProduct.category, CoinShopProduct.name)).all()
    return [{"product_id": str(p.id), "name": p.name, "category": p.category, "image_url": p.image_url, "quantity": it.quantity, "equipped": it.equipped} for it, p in rows]


def set_equipped(db: Session, user, product_id, equipped: bool) -> dict:
    item = db.scalar(select(CoinUserItem).where(CoinUserItem.user_id == user.id, CoinUserItem.product_id == product_id).with_for_update())
    if item is None or item.quantity <= 0:
        raise _err(404, "ITEM_NOT_OWNED")
    product = db.get(CoinShopProduct, product_id)
    if equipped and product is not None and product.category in ("AVATAR", "FRAME", "THEME", "BADGE"):  # one equipped item per category
        for other in db.scalars(select(CoinUserItem).join(CoinShopProduct, CoinShopProduct.id == CoinUserItem.product_id).where(
                CoinUserItem.user_id == user.id, CoinUserItem.equipped.is_(True), CoinShopProduct.category == product.category)):
            other.equipped = False
    item.equipped = bool(equipped)
    db.commit()
    return {"product_id": str(product_id), "equipped": item.equipped}


def refund_order(db: Session, admin, order_id, reason: str, ip: str | None = None) -> CoinShopOrder:
    if not reason or len(reason.strip()) < 5:
        raise _err(422, "REASON_REQUIRED")
    order = db.scalar(select(CoinShopOrder).where(CoinShopOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.status not in ("COMPLETED", "AWAITING_FULFILLMENT") or order.spend_tx_id is None:
        raise _err(409, "ORDER_NOT_REFUNDABLE")
    with db.begin_nested():
        tx, _ = ledger.reverse(db, order.spend_tx_id, reason=reason.strip(), idempotency_key=f"shop-refund:{order.id}", description_key="shop_refund", tx_type="REFUND")
        if order.product_id is not None:
            product = db.scalar(select(CoinShopProduct).where(CoinShopProduct.id == order.product_id).with_for_update())
            if product is not None and product.stock is not None:
                product.stock += order.quantity
            item = db.scalar(select(CoinUserItem).where(CoinUserItem.user_id == order.user_id, CoinUserItem.product_id == order.product_id).with_for_update())
            if item is not None:
                item.quantity = max(0, item.quantity - order.quantity)
                if item.quantity == 0:
                    item.equipped = False
    order.status, order.refund_tx_id = "REFUNDED", tx.id
    audit.record(db, actor_id=admin.id, action="shop_order_refunded", entity="shop_order", entity_id=order.id, target_user_id=order.user_id, before={"status": "COMPLETED"},
                 after={"status": "REFUNDED"}, reason=reason, ip=ip)
    db.commit()
    return order


def fulfill(db: Session, admin, order_id, ip: str | None = None) -> CoinShopOrder:
    order = db.scalar(select(CoinShopOrder).where(CoinShopOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.status != "AWAITING_FULFILLMENT":
        raise _err(409, "ORDER_NOT_AWAITING")
    order.status, order.delivered_at = "COMPLETED", datetime.now(timezone.utc)
    audit.record(db, actor_id=admin.id, action="shop_order_fulfilled", entity="shop_order", entity_id=order.id, target_user_id=order.user_id,
                 before={"status": "AWAITING_FULFILLMENT"}, after={"status": "COMPLETED"}, ip=ip)
    db.commit()
    return order


def admin_orders(db: Session, status: str | None = None, page: int = 1, page_size: int = 30) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 200)
    where = [CoinShopOrder.status == status] if status else []
    total = db.scalar(select(func.count()).select_from(CoinShopOrder).where(*where)) or 0
    rows = db.scalars(select(CoinShopOrder).where(*where).order_by(CoinShopOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [order_view(o, admin=True) for o in rows], "page": page, "page_size": page_size, "total": int(total)}


def valid_category(value: str) -> bool:
    return value in SHOP_CATEGORIES
