"""VIZU Coin Shop: digital products bought with VC.

Purchase = ONE database transaction: lock the product row (stock / limits), debit the student's VC (promotional first, purchased last) into the SHOP account, create the order and
deliver (inventory item or "awaiting fulfillment"). The whole step runs in a savepoint: if the delivery fails, the debit is rolled back with it - the student is never charged for
something they did not receive - and a FAILED order (no debit) is recorded for the admin and the student is told. Idempotency: the client key (+ user id) is unique, a double click or
a retry returns the first order. A paid order that must be undone later is a REFUND (reversal of the spend transaction, stock and inventory restored).

Existing paid products (courses, Goethe A1 / Multilevel Modelltests) are NOT in the shop; they could only be added by an administrator as a product, which needs explicit owner approval."""

import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.coin import SHOP_CATEGORIES, CoinShopOrder, CoinShopProduct, CoinUserItem
from app.models.promo_code import APPROVAL_ACTIVE, APPROVAL_DISABLED, CATEGORY_COURSES, PromoCode
from app.services.coin import audit, config, fraud, ledger, notify, settings, wallet


PROMO_CATEGORY = "PROMO"  # a discount promo code for the video courses: the purchase issues the student a personal, single-use code (promo_codes), nothing goes to the inventory
PROMO_CAMPAIGN = "VIZU Coin Shop"
PROMO_ORDER_NOTE = "coin_shop_order:"  # promo_codes.review_note = this + the order id (ties a code to its order for a refund)
IMAGE_ROOT = Path("app/protected_storage/coin-shop")  # product pictures: decoded + re-encoded WebP with random names (services/battle/media.py), served by GET /coin-shop/image/{name}
IMAGE_MAX_SIDE = 640
COSMETIC_CATEGORIES = ("BACKGROUND", "FRAME", "MENU_BACKGROUND")  # customisation: `delivery_payload.style` carries the CSS-safe style tokens the profile page / menu draws
COSMETIC_SLOTS = {"BACKGROUND": "background", "FRAME": "frame", "MENU_BACKGROUND": "menu"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def valid_style(category: str, style) -> bool:
    """Style tokens, never raw CSS: BACKGROUND {kind: solid|gradient, colors: 1-3 hex, angle 0..360, tone: light|dark, effect?: shine|diamond}; MENU_BACKGROUND the same but always
    dark (the menu writes white and gold on it); FRAME {kind: ring, colors: 2-3 hex, width 2..8, glow: bool, effect?: diamond}."""
    if not isinstance(style, dict):
        return False
    colors = style.get("colors")
    if not isinstance(colors, list) or not 1 <= len(colors) <= 3 or not all(isinstance(c, str) and _HEX.match(c) for c in colors):
        return False
    if category in ("BACKGROUND", "MENU_BACKGROUND"):
        angle = style.get("angle", 135)
        tones = ("dark",) if category == "MENU_BACKGROUND" else ("light", "dark")
        return (style.get("kind") in ("solid", "gradient") and isinstance(angle, int) and not isinstance(angle, bool) and 0 <= angle <= 360
                and style.get("tone", "dark") in tones and style.get("effect", "shine") in ("shine", "diamond") and set(style) <= {"kind", "colors", "angle", "tone", "effect"})
    if category == "FRAME":
        width = style.get("width", 4)
        return (style.get("kind") == "ring" and len(colors) >= 2 and isinstance(width, int) and not isinstance(width, bool) and 2 <= width <= 8
                and isinstance(style.get("glow", False), bool) and style.get("effect", "diamond") == "diamond" and set(style) <= {"kind", "colors", "width", "glow", "effect"})
    return False


def save_image(data: bytes, filename: str | None, content_type: str | None) -> str:
    """An admin uploaded a product picture: extension + declared MIME + real content are checked, the picture is re-encoded (metadata stripped, size capped) under a random name."""
    from app.services.battle import media

    webp, _, _ = media.normalise(data, filename, content_type, IMAGE_MAX_SIDE, min_side=64)
    return f"/api/v1/coin-shop/image/{media.store(IMAGE_ROOT, webp)}"


def image_file(name: str):
    from app.services.battle import media

    return media.serve(media.safe_path(IMAGE_ROOT, name), private=False)


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _visible(p: CoinShopProduct) -> bool:
    """Avatar frames, profile backgrounds and menu backgrounds are sold again (owner 2027-01-02); `config.PROFILE_COSMETICS_IN_SHOP` = False hides them all (rows stay)."""
    return config.PROFILE_COSMETICS_IN_SHOP or p.category not in COSMETIC_CATEGORIES


def _on_sale(p: CoinShopProduct, now: datetime) -> bool:
    return p.is_active and _visible(p) and not (p.starts_at and now < p.starts_at) and not (p.ends_at and now > p.ends_at) and (p.stock is None or p.stock > 0)


def product_view(p: CoinShopProduct, owned: int = 0, admin: bool = False) -> dict:
    item = {"id": str(p.id), "code": p.code, "name": p.name, "description": p.description, "image_url": p.image_url, "category": p.category, "price_vc": int(p.price_vc),
            "price_uzs": config.uzs(int(p.price_vc)), "style": (p.delivery_payload or {}).get("style") if p.category in COSMETIC_CATEGORIES else None, "stock": p.stock, "per_user_limit": p.per_user_limit, "owned": owned, "sold_out": p.stock is not None and p.stock <= 0, "ends_at": p.ends_at}
    if p.category == PROMO_CATEGORY:
        item["discount_percent"] = promo_percent(p)
    if admin:
        item.update(is_active=p.is_active, starts_at=p.starts_at, delivery_method=p.delivery_method, delivery_payload=p.delivery_payload, sort_order=p.sort_order)
    return item


def list_products(db: Session, user=None, category: str | None = None) -> list[dict]:
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(CoinShopProduct).order_by(CoinShopProduct.sort_order, CoinShopProduct.price_vc, CoinShopProduct.name)).all()
    owned = {}
    if user is not None:
        owned = {pid: int(q) for pid, q in db.execute(select(CoinUserItem.product_id, CoinUserItem.quantity).where(CoinUserItem.user_id == user.id))}
    return [product_view(p, owned.get(p.id, 0)) for p in rows if (p.is_active and _visible(p) and not (p.starts_at and now < p.starts_at) and not (p.ends_at and now > p.ends_at))
            and (category is None or p.category == category)]


def get_product(db: Session, product_id, user=None) -> dict:
    p = db.get(CoinShopProduct, product_id)
    now = datetime.now(timezone.utc)
    if p is None or not p.is_active or not _visible(p) or (p.starts_at and now < p.starts_at) or (p.ends_at and now > p.ends_at):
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


def _spend_legs(user_id, accounts, price: int, categories: list[str] | None = None) -> list[ledger.Leg]:
    legs, left = [], price
    for category in config.SPEND_ORDER:
        if categories is not None and category not in categories:
            continue
        take = min(left, accounts[category].balance)
        if take > 0:
            legs.append(ledger.debit(category, take, user_id))
            left -= take
    if left > 0:
        raise _err(409, "INSUFFICIENT_BALANCE")
    legs.append(ledger.credit("SHOP", price))
    return legs


def promo_percent(product: CoinShopProduct) -> int | None:
    """The percentage a PROMO product gives (delivery_payload.discount_percent, 1..90) or None when the payload is not valid."""
    value = (product.delivery_payload or {}).get("discount_percent")
    return value if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 90 else None


def _issue_promo_codes(db: Session, user_id, product: CoinShopProduct, order: CoinShopOrder) -> None:
    """One personal code per unit bought: PERCENT, used once, only by this student, for the single course levels (COURSES, no level list = every level). Approved and active at once -
    the VC payment is the approval. Codes are never reused by another account (assigned_user_id). The percentage is applied by the checkout to the price that is already reduced."""
    percent = promo_percent(product)
    if percent is None:
        raise ValueError("promo product without a valid discount_percent")
    now = datetime.now(timezone.utc)
    for _ in range(order.quantity):
        code = None
        for _attempt in range(8):
            candidate = f"VC{percent}-" + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
            if db.scalar(select(PromoCode.id).where(PromoCode.code == candidate)) is None:
                code = candidate
                break
        if code is None:
            raise ValueError("could not generate a unique promo code")
        db.add(PromoCode(code=code, campaign=f"{PROMO_CAMPAIGN} -{percent}%", discount_type="PERCENT", discount_value=percent, max_uses=1, max_uses_per_user=1,
                         product_category=CATEGORY_COURSES, applicable_course_ids=[], applicable_package_codes=[], assigned_user_id=user_id, approval_status=APPROVAL_ACTIVE,
                         is_active=True, approved_at=now, review_note=f"{PROMO_ORDER_NOTE}{order.id}"))
    order.status, order.delivered_at = "COMPLETED", now


def _deliver(db: Session, user_id, product: CoinShopProduct, order: CoinShopOrder) -> None:
    if product.delivery_method == "MANUAL":
        order.status = "AWAITING_FULFILLMENT"
        return
    if product.category == PROMO_CATEGORY:
        _issue_promo_codes(db, user_id, product, order)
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
    categories = [c for c in settings.get_all(db)["shop_spend_categories"] if c in config.CATEGORIES]  # which VC origins may pay here (owner setting)
    try:
        with db.begin_nested():
            accounts = ledger.lock_user_accounts(db, user.id)
            tx, _ = ledger.post(db, tx_type="SPEND", legs=_spend_legs(user.id, accounts, price, categories), idempotency_key=f"shop:{key}", user_id=user.id, related_type="coin_shop_product",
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
    return [{"product_id": str(p.id), "name": p.name, "category": p.category, "image_url": p.image_url, "quantity": it.quantity, "equipped": it.equipped,
             "style": (p.delivery_payload or {}).get("style") if p.category in COSMETIC_CATEGORIES else None} for it, p in rows]


def my_promo_codes(db: Session, user) -> list[dict]:
    """The student's own promo codes bought in the shop, newest first (never someone else's: assigned_user_id). status: available / used / disabled (refunded)."""
    rows = db.scalars(select(PromoCode).where(PromoCode.assigned_user_id == user.id, PromoCode.campaign.like(f"{PROMO_CAMPAIGN}%"))
                      .order_by(PromoCode.created_at.desc()).limit(200)).all()
    return [{"code": p.code, "discount_percent": p.discount_value, "created_at": p.created_at,
             "status": "used" if p.used_count >= 1 else "available" if p.is_active and p.approval_status == APPROVAL_ACTIVE else "disabled"} for p in rows]


def set_equipped(db: Session, user, product_id, equipped: bool) -> dict:
    item = db.scalar(select(CoinUserItem).where(CoinUserItem.user_id == user.id, CoinUserItem.product_id == product_id).with_for_update())
    if item is None or item.quantity <= 0:
        raise _err(404, "ITEM_NOT_OWNED")
    product = db.get(CoinShopProduct, product_id)
    if equipped and product is not None and product.category in ("AVATAR", "THEME", "BADGE", *COSMETIC_CATEGORIES):  # one equipped item per category
        for other in db.scalars(select(CoinUserItem).join(CoinShopProduct, CoinShopProduct.id == CoinUserItem.product_id).where(
                CoinUserItem.user_id == user.id, CoinUserItem.equipped.is_(True), CoinShopProduct.category == product.category)):
            other.equipped = False
    item.equipped = bool(equipped)
    db.commit()
    return {"product_id": str(product_id), "equipped": item.equipped}


def equipped_cosmetics(db: Session, user_id) -> dict:
    """The profile background, frame and menu background the student has switched on. Only items the student still owns; styles come from the product row."""
    rows = db.execute(select(CoinShopProduct, CoinUserItem).join(CoinUserItem, CoinUserItem.product_id == CoinShopProduct.id).where(
        CoinUserItem.user_id == user_id, CoinUserItem.equipped.is_(True), CoinUserItem.quantity > 0, CoinShopProduct.category.in_(COSMETIC_CATEGORIES))).all()
    out: dict = dict.fromkeys(COSMETIC_SLOTS.values())
    for product, _ in rows:
        out[COSMETIC_SLOTS[product.category]] = {"product_id": str(product.id), "name": product.name, "style": (product.delivery_payload or {}).get("style")}
    return out


def refund_order(db: Session, admin, order_id, reason: str, ip: str | None = None) -> CoinShopOrder:
    if not reason or len(reason.strip()) < 5:
        raise _err(422, "REASON_REQUIRED")
    order = db.scalar(select(CoinShopOrder).where(CoinShopOrder.id == order_id).with_for_update())
    if order is None:
        raise _err(404, "ORDER_NOT_FOUND")
    if order.status not in ("COMPLETED", "AWAITING_FULFILLMENT") or order.spend_tx_id is None:
        raise _err(409, "ORDER_NOT_REFUNDABLE")
    codes = list(db.scalars(select(PromoCode).where(PromoCode.review_note == f"{PROMO_ORDER_NOTE}{order.id}").with_for_update()))
    if any(c.used_count >= 1 for c in codes):  # a code that already paid for a course cannot be taken back
        raise _err(409, "PROMO_ALREADY_USED")
    with db.begin_nested():
        for c in codes:
            c.is_active, c.approval_status = False, APPROVAL_DISABLED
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
