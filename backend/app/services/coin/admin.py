"""Admin operations of the economy: reward rules, VC packages, shop products, wallet search / detail, promotional credits and ledger corrections.

Every write validates its input, writes ONE audit row (before / after) in the same transaction and never edits a balance directly: money moves only through ledger transactions
(`grant_promo`, `adjust` with the high-risk ECONOMY_WALLET_ADJUST permission, `reverse_transaction`). Rules, packages and products are never deleted - they are deactivated."""

import re
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.coin import (
    REWARD_EVENT_TYPES,
    SHOP_CATEGORIES,
    CoinLedgerTransaction,
    CoinPackage,
    CoinPurchaseOrder,
    CoinRedemptionRequest,
    CoinRewardRule,
    CoinShopProduct,
    CoinWallet,
)
from app.models.user import User
from app.services.coin import audit, config, ledger, notify, purchases, settings, shop, wallet

CODE_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{1,58}$")
MAX_GRANT = 100_000
LEVELS = ("A1", "A2", "B1", "B2", "C1")


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _int(data: dict, key: str, lo: int, hi: int, required: bool = True):
    value = data.get(key)
    if value is None:
        if required:
            raise _err(422, f"FIELD_REQUIRED: {key}")
        return None
    if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
        raise _err(422, f"FIELD_INVALID: {key}")
    return value


def _text(data: dict, key: str, hi: int, required: bool = False) -> str | None:
    value = data.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise _err(422, f"FIELD_REQUIRED: {key}")
        return None
    if not isinstance(value, str) or len(value.strip()) > hi:
        raise _err(422, f"FIELD_INVALID: {key}")
    return value.strip()


def _date(data: dict, key: str):
    value = data.get(key)
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise _err(422, f"FIELD_INVALID: {key}") from None


def _snapshot(row, fields) -> dict:
    return {f: (str(getattr(row, f)) if isinstance(getattr(row, f), (datetime,)) else getattr(row, f)) for f in fields}


# ---- reward rules ---------------------------------------------------------------------------------------------------------------------------------------------------------------

RULE_FIELDS = ("code", "name", "description", "event_type", "amount", "level", "min_score", "required_activity", "daily_limit", "weekly_limit", "monthly_limit", "max_total",
               "repeatable", "starts_at", "ends_at", "is_active", "priority", "campaign")


def rule_view(r: CoinRewardRule) -> dict:
    return {"id": str(r.id), **{f: getattr(r, f) for f in RULE_FIELDS}, "amount": int(r.amount), "max_total": int(r.max_total) if r.max_total is not None else None}


def _rule_values(data: dict, partial: bool) -> dict:
    out: dict = {}
    if not partial or "code" in data:
        code = _text(data, "code", 60, required=True)
        if not CODE_RE.match(code):
            raise _err(422, "FIELD_INVALID: code")
        out["code"] = code
    if not partial or "name" in data:
        out["name"] = _text(data, "name", 160, required=True)
    if not partial or "event_type" in data:
        if data.get("event_type") not in REWARD_EVENT_TYPES:
            raise _err(422, "FIELD_INVALID: event_type")
        out["event_type"] = data["event_type"]
    if not partial or "amount" in data:
        out["amount"] = _int(data, "amount", 1, 1_000_000)
    for key, lo, hi in (("min_score", 0, 100), ("daily_limit", 1, 10_000), ("weekly_limit", 1, 100_000), ("monthly_limit", 1, 1_000_000), ("max_total", 1, 1_000_000_000),
                        ("priority", -1000, 1000)):
        if key in data:
            out[key] = _int(data, key, lo, hi, required=False) if key != "priority" else _int(data, key, lo, hi)
    if "description" in data:
        out["description"] = _text(data, "description", 500)
    if "campaign" in data:
        out["campaign"] = _text(data, "campaign", 60)
    if "level" in data:
        if data["level"] not in (None, *LEVELS):
            raise _err(422, "FIELD_INVALID: level")
        out["level"] = data["level"]
    if "required_activity" in data:
        ra = data["required_activity"]
        if ra is not None and (not isinstance(ra, dict) or len(ra) > 10 or any(not isinstance(k, str) or len(k) > 40 for k in ra)):
            raise _err(422, "FIELD_INVALID: required_activity")
        out["required_activity"] = ra
    for key in ("repeatable", "is_active"):
        if key in data:
            if not isinstance(data[key], bool):
                raise _err(422, f"FIELD_INVALID: {key}")
            out[key] = data[key]
    for key in ("starts_at", "ends_at"):
        if key in data:
            out[key] = _date(data, key)
    if out.get("starts_at") and out.get("ends_at") and out["ends_at"] <= out["starts_at"]:
        raise _err(422, "FIELD_INVALID: ends_at")
    return out


def set_official_rules(db: Session, admin, active: bool, ip: str | None = None) -> dict:
    """One switch for the 14 rules of the owner's official reward table (their codes equal their event types). One audit entry; per-rule limits and amounts stay as they are."""
    rows = db.scalars(select(CoinRewardRule).where(CoinRewardRule.code.in_(config.OFFICIAL_REWARD_ORDER)).with_for_update()).all()
    changed = [r.code for r in rows if r.is_active != bool(active)]
    for r in rows:
        r.is_active, r.updated_by = bool(active), admin.id
    audit.record(db, actor_id=admin.id, action="official_rules_switched", entity="reward_rule", after={"active": bool(active), "changed": changed}, ip=ip)
    db.commit()
    return {"active": bool(active), "rules": len(rows), "changed": changed}


def reward_events(db: Session, event_type: str | None = None, page: int = 1, page_size: int = 50) -> dict:
    """Reward history (who got what for which event), newest first."""
    from app.models.coin import CoinRewardEvent

    page, page_size = max(1, page), min(max(1, page_size), 200)
    where = [CoinRewardEvent.event_type == event_type] if event_type else []
    total = db.scalar(select(func.count()).select_from(CoinRewardEvent).where(*where)) or 0
    rows = db.execute(select(CoinRewardEvent, CoinRewardRule.code).join(CoinRewardRule, CoinRewardRule.id == CoinRewardEvent.rule_id).where(*where).order_by(
        CoinRewardEvent.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [{"id": str(ev.id), "created_at": ev.created_at, "event_type": ev.event_type, "rule": code, "user_id": str(ev.user_id), "amount": int(ev.amount),
                       "amount_uzs": config.uzs(int(ev.amount)), "event_ref": ev.event_ref} for ev, code in rows], "page": page, "page_size": page_size, "total": int(total)}


def list_rules(db: Session) -> list[dict]:
    return [rule_view(r) for r in db.scalars(select(CoinRewardRule).order_by(CoinRewardRule.event_type, CoinRewardRule.priority.desc(), CoinRewardRule.code))]


def create_rule(db: Session, admin, data: dict, ip: str | None = None) -> dict:
    values = _rule_values(data, partial=False)
    if db.scalar(select(CoinRewardRule.id).where(CoinRewardRule.code == values["code"])):
        raise _err(409, "RULE_CODE_TAKEN")
    row = CoinRewardRule(**values, updated_by=admin.id)
    db.add(row)
    db.flush()
    audit.record(db, actor_id=admin.id, action="reward_rule_created", entity="reward_rule", entity_id=row.id, after=_snapshot(row, RULE_FIELDS), ip=ip)
    db.commit()
    return rule_view(row)


def update_rule(db: Session, admin, rule_id, data: dict, ip: str | None = None) -> dict:
    row = db.scalar(select(CoinRewardRule).where(CoinRewardRule.id == rule_id).with_for_update())
    if row is None:
        raise _err(404, "RULE_NOT_FOUND")
    values = _rule_values(data, partial=True)
    if "code" in values and values["code"] != row.code:
        raise _err(422, "RULE_CODE_IMMUTABLE")
    before = _snapshot(row, RULE_FIELDS)
    for key, value in values.items():
        setattr(row, key, value)
    row.updated_by = admin.id
    db.flush()
    audit.record(db, actor_id=admin.id, action="reward_rule_updated", entity="reward_rule", entity_id=row.id, before=before, after=_snapshot(row, RULE_FIELDS), ip=ip)
    db.commit()
    return rule_view(row)


# ---- packages -----------------------------------------------------------------------------------------------------------------------------------------------------------------

PACKAGE_FIELDS = ("code", "name", "description", "vc_amount", "bonus_vc", "price_uzs", "image_url", "sort_order", "is_active", "per_user_limit", "starts_at", "ends_at", "promo_label")


def _package_values(data: dict, partial: bool) -> dict:
    out: dict = {}
    if not partial or "code" in data:
        code = _text(data, "code", 40, required=True)
        if not CODE_RE.match(code):
            raise _err(422, "FIELD_INVALID: code")
        out["code"] = code
    if not partial or "name" in data:
        out["name"] = _text(data, "name", 120, required=True)
    if not partial or "vc_amount" in data:
        out["vc_amount"] = _int(data, "vc_amount", 1, 100_000_000)
    if not partial or "price_uzs" in data:
        out["price_uzs"] = _int(data, "price_uzs", 1, 10_000_000_000)
    if "bonus_vc" in data:
        out["bonus_vc"] = _int(data, "bonus_vc", 0, 100_000_000)
    for key, hi in (("description", 500), ("image_url", 300), ("promo_label", 40)):
        if key in data:
            out[key] = _text(data, key, hi)
    if "sort_order" in data:
        out["sort_order"] = _int(data, "sort_order", -1000, 1000)
    if "per_user_limit" in data:
        out["per_user_limit"] = _int(data, "per_user_limit", 1, 1000, required=False)
    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            raise _err(422, "FIELD_INVALID: is_active")
        out["is_active"] = data["is_active"]
    for key in ("starts_at", "ends_at"):
        if key in data:
            out[key] = _date(data, key)
    return out


def list_packages(db: Session) -> list[dict]:
    return [purchases.package_view(p, admin=True) for p in db.scalars(select(CoinPackage).order_by(CoinPackage.sort_order, CoinPackage.price_uzs))]


def create_package(db: Session, admin, data: dict, ip: str | None = None) -> dict:
    values = _package_values(data, partial=False)
    if db.scalar(select(CoinPackage.id).where(CoinPackage.code == values["code"])):
        raise _err(409, "PACKAGE_CODE_TAKEN")
    row = CoinPackage(**values)
    db.add(row)
    db.flush()
    audit.record(db, actor_id=admin.id, action="package_created", entity="package", entity_id=row.id, after=_snapshot(row, PACKAGE_FIELDS), ip=ip)
    db.commit()
    return purchases.package_view(row, admin=True)


def update_package(db: Session, admin, package_id, data: dict, ip: str | None = None) -> dict:
    row = db.scalar(select(CoinPackage).where(CoinPackage.id == package_id).with_for_update())
    if row is None:
        raise _err(404, "PACKAGE_NOT_FOUND")
    values = _package_values(data, partial=True)
    if "code" in values and values["code"] != row.code:
        raise _err(422, "PACKAGE_CODE_IMMUTABLE")
    before = _snapshot(row, PACKAGE_FIELDS)
    for key, value in values.items():
        setattr(row, key, value)
    db.flush()
    audit.record(db, actor_id=admin.id, action="package_updated", entity="package", entity_id=row.id, before=before, after=_snapshot(row, PACKAGE_FIELDS), ip=ip)
    db.commit()
    return purchases.package_view(row, admin=True)


# ---- shop products ---------------------------------------------------------------------------------------------------------------------------------------------------------------

PRODUCT_FIELDS = ("code", "name", "description", "image_url", "category", "price_vc", "stock", "per_user_limit", "is_active", "starts_at", "ends_at", "delivery_method", "sort_order")


def _product_values(data: dict, partial: bool) -> dict:
    out: dict = {}
    if not partial or "code" in data:
        code = _text(data, "code", 60, required=True)
        if not CODE_RE.match(code):
            raise _err(422, "FIELD_INVALID: code")
        out["code"] = code
    if not partial or "name" in data:
        out["name"] = _text(data, "name", 120, required=True)
    if not partial or "category" in data:
        if data.get("category") not in SHOP_CATEGORIES:
            raise _err(422, "FIELD_INVALID: category")
        out["category"] = data["category"]
    if not partial or "price_vc" in data:
        out["price_vc"] = _int(data, "price_vc", 1, 100_000_000)
    for key, hi in (("description", 500), ("image_url", 300)):
        if key in data:
            out[key] = _text(data, key, hi)
    if "stock" in data:
        out["stock"] = _int(data, "stock", 0, 100_000_000, required=False)
    if "per_user_limit" in data:
        out["per_user_limit"] = _int(data, "per_user_limit", 1, 1000, required=False)
    if "sort_order" in data:
        out["sort_order"] = _int(data, "sort_order", -1000, 1000)
    if "delivery_method" in data:
        if data["delivery_method"] not in ("INVENTORY", "MANUAL"):
            raise _err(422, "FIELD_INVALID: delivery_method")
        out["delivery_method"] = data["delivery_method"]
    if "delivery_payload" in data:
        payload = data["delivery_payload"]
        if payload is not None and (not isinstance(payload, dict) or len(str(payload)) > 2000):
            raise _err(422, "FIELD_INVALID: delivery_payload")
        out["delivery_payload"] = payload
    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            raise _err(422, "FIELD_INVALID: is_active")
        out["is_active"] = data["is_active"]
    for key in ("starts_at", "ends_at"):
        if key in data:
            out[key] = _date(data, key)
    category = out.get("category") or data.get("category")
    if category in shop.COSMETIC_CATEGORIES and ("delivery_payload" in data or not partial):  # profile backgrounds / frames carry validated style tokens, never raw CSS
        payload = out.get("delivery_payload") or {}
        if not shop.valid_style(category, payload.get("style")):
            raise _err(422, "FIELD_INVALID: delivery_payload.style")
    if category == shop.PROMO_CATEGORY and ("delivery_payload" in data or not partial):  # discount promo codes: the percentage is validated, never free text
        percent = (out.get("delivery_payload") or {}).get("discount_percent")
        if not isinstance(percent, int) or isinstance(percent, bool) or not 1 <= percent <= 90 or out.get("delivery_method", data.get("delivery_method", "INVENTORY")) != "INVENTORY":
            raise _err(422, "FIELD_INVALID: delivery_payload.discount_percent")
    return out


def list_products(db: Session) -> list[dict]:
    return [shop.product_view(p, admin=True) for p in db.scalars(select(CoinShopProduct).order_by(CoinShopProduct.sort_order, CoinShopProduct.name))]


def create_product(db: Session, admin, data: dict, ip: str | None = None) -> dict:
    values = _product_values(data, partial=False)
    if db.scalar(select(CoinShopProduct.id).where(CoinShopProduct.code == values["code"])):
        raise _err(409, "PRODUCT_CODE_TAKEN")
    row = CoinShopProduct(**values)
    db.add(row)
    db.flush()
    audit.record(db, actor_id=admin.id, action="product_created", entity="shop_product", entity_id=row.id, after=_snapshot(row, PRODUCT_FIELDS), ip=ip)
    db.commit()
    return shop.product_view(row, admin=True)


def update_product(db: Session, admin, product_id, data: dict, ip: str | None = None) -> dict:
    row = db.scalar(select(CoinShopProduct).where(CoinShopProduct.id == product_id).with_for_update())
    if row is None:
        raise _err(404, "PRODUCT_NOT_FOUND")
    values = _product_values(data, partial=True)
    if "code" in values and values["code"] != row.code:
        raise _err(422, "PRODUCT_CODE_IMMUTABLE")
    before = _snapshot(row, PRODUCT_FIELDS)
    for key, value in values.items():
        setattr(row, key, value)
    db.flush()
    audit.record(db, actor_id=admin.id, action="product_updated", entity="shop_product", entity_id=row.id, before=before, after=_snapshot(row, PRODUCT_FIELDS), ip=ip)
    db.commit()
    return shop.product_view(row, admin=True)


# ---- wallets ---------------------------------------------------------------------------------------------------------------------------------------------------------------------


def search_wallets(db: Session, q: str | None = None, status: str | None = None, page: int = 1, page_size: int = 30) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 100)
    query = select(CoinWallet, User.email, User.username).outerjoin(User, User.id == CoinWallet.user_id)
    if status:
        query = query.where(CoinWallet.status == status)
    if q and q.strip():
        like = f"%{q.strip()[:80]}%"
        query = query.where(or_(User.email.ilike(like), User.username.ilike(like)))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(CoinWallet.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = []
    for w, email, username in rows:
        s = wallet.summary(db, w.user_id)
        items.append({"user_id": str(w.user_id), "email": email, "username": username, "status": w.status, "kyc_status": w.kyc_status, "total": s["total"], "earned": s["earned"],
                      "purchased": s["purchased"], "promotional": s["promotional"], "reserved": s["reserved"]})
    return {"items": items, "page": page, "page_size": page_size, "total": int(total)}


def wallet_detail(db: Session, user_id) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise _err(404, "USER_NOT_FOUND")
    txs = db.scalars(select(CoinLedgerTransaction).where(CoinLedgerTransaction.user_id == user_id).order_by(CoinLedgerTransaction.created_at.desc()).limit(50)).all()
    effects = wallet._effects(db, user_id, [t.id for t in txs])
    items = [wallet.serialize(t, effects[t.id], admin=True) for t in txs]
    orders = db.scalars(select(CoinPurchaseOrder).where(CoinPurchaseOrder.user_id == user_id).order_by(CoinPurchaseOrder.created_at.desc()).limit(20)).all()
    reds = db.scalars(select(CoinRedemptionRequest).where(CoinRedemptionRequest.user_id == user_id).order_by(CoinRedemptionRequest.created_at.desc()).limit(20)).all()
    from app.services.coin import redemption

    return {"user": {"id": str(user.id), "email": user.email, "username": user.username}, "wallet": wallet.summary(db, user_id), "transactions": items,
            "purchases": [purchases.order_view(o, admin=True) for o in orders], "withdrawals": [redemption.view(r, admin=True) for r in reds]}


def list_transactions(db: Session, user_id=None, tx_type: str | None = None, page: int = 1, page_size: int = 50) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 200)
    where = []
    if user_id:
        where.append(CoinLedgerTransaction.user_id == user_id)
    if tx_type:
        where.append(CoinLedgerTransaction.type == tx_type)
    total = db.scalar(select(func.count()).select_from(CoinLedgerTransaction).where(*where)) or 0
    rows = db.scalars(select(CoinLedgerTransaction).where(*where).order_by(CoinLedgerTransaction.created_at.desc(), CoinLedgerTransaction.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [wallet.serialize(t, [0, 0], admin=True) for t in rows], "page": page, "page_size": page_size, "total": int(total)}


def grant_promo(db: Session, admin, user_id, amount: int, reason: str, client_key: str, campaign: str | None = None, ip: str | None = None) -> dict:
    """Promotional VC with a reason (Super Admin / Admin). Bounded per grant; the idempotency key makes a double click harmless."""
    if not isinstance(amount, int) or isinstance(amount, bool) or not 1 <= amount <= MAX_GRANT:
        raise _err(422, "AMOUNT_INVALID")
    if not reason or len(reason.strip()) < 5:
        raise _err(422, "REASON_REQUIRED")
    if not client_key or not 8 <= len(client_key) <= 80:
        raise _err(422, "IDEMPOTENCY_KEY_INVALID")
    if db.get(User, user_id) is None:
        raise _err(404, "USER_NOT_FOUND")
    wallet.require_status(db, user_id, "credit")
    tx, applied = ledger.credit_user(db, user_id=user_id, category="PROMO", amount=amount, tx_type="PROMOTIONAL_CREDIT", idempotency_key=f"promo:{admin.id}:{client_key}",
                                     related_type="admin", related_id=admin.id, description_key="promo_credit", description=reason.strip(), meta={"campaign": campaign})
    if applied:
        audit.record(db, actor_id=admin.id, action="promo_credit", entity="wallet", target_user_id=user_id, after={"amount": amount, "campaign": campaign}, reason=reason, ip=ip)
        notify.reward(db, user_id, amount, config.LABELS_UZ["promo_credit"])
    db.commit()
    return {"reference": tx.reference, "applied": applied, "wallet": wallet.summary(db, user_id)}


def adjust(db: Session, admin, user_id, direction: str, category: str, amount: int, reason: str, client_key: str, ip: str | None = None) -> dict:
    """Manual correction as a ledger transaction (ADMIN_CREDIT / ADMIN_DEBIT): needs the high-risk ECONOMY_WALLET_ADJUST permission and a written reason."""
    settings.require_permission(db, admin, config.PERM_WALLET_ADJUST)
    if direction not in ("credit", "debit") or category not in config.CATEGORIES:
        raise _err(422, "ADJUSTMENT_INVALID")
    if not isinstance(amount, int) or isinstance(amount, bool) or not 1 <= amount <= 10 * MAX_GRANT:
        raise _err(422, "AMOUNT_INVALID")
    if not reason or len(reason.strip()) < 10:
        raise _err(422, "REASON_REQUIRED")
    if not client_key or not 8 <= len(client_key) <= 80:
        raise _err(422, "IDEMPOTENCY_KEY_INVALID")
    if db.get(User, user_id) is None:
        raise _err(404, "USER_NOT_FOUND")
    wallet.get_or_create(db, user_id)
    key = f"adjust:{admin.id}:{client_key}"
    if direction == "credit":
        tx, applied = ledger.credit_user(db, user_id=user_id, category=category, amount=amount, tx_type="ADMIN_CREDIT", idempotency_key=key, related_type="admin", related_id=admin.id,
                                         description_key="admin_credit", description=reason.strip())
    else:
        tx, applied = ledger.post(db, tx_type="ADMIN_DEBIT", legs=[ledger.debit(category, amount, user_id), ledger.credit(config.ISSUE[category], amount)], idempotency_key=key,
                                  user_id=user_id, source_category=category, related_type="admin", related_id=admin.id, description_key="admin_debit", description=reason.strip())
    if applied:
        audit.record(db, actor_id=admin.id, action=f"wallet_adjust_{direction}", entity="wallet", target_user_id=user_id, after={"amount": amount, "category": category},
                     reason=reason, ip=ip)
    db.commit()
    return {"reference": tx.reference, "applied": applied, "wallet": wallet.summary(db, user_id)}


def reverse_transaction(db: Session, admin, tx_id, reason: str, ip: str | None = None) -> dict:
    """The correction path for any ledger transaction: an explicit REVERSAL that mirrors it (one per transaction). High-risk permission + written reason."""
    settings.require_permission(db, admin, config.PERM_WALLET_ADJUST)
    if not reason or len(reason.strip()) < 10:
        raise _err(422, "REASON_REQUIRED")
    original = db.get(CoinLedgerTransaction, tx_id)
    if original is None:
        raise _err(404, "TRANSACTION_NOT_FOUND")
    if original.user_id is not None:
        ledger.lock_user_accounts(db, original.user_id)
    tx, applied = ledger.reverse(db, tx_id, reason=reason.strip())
    if applied:
        audit.record(db, actor_id=admin.id, action="ledger_reversal", entity="ledger_transaction", entity_id=tx_id, target_user_id=original.user_id,
                     after={"reversal": tx.reference, "amount": int(tx.amount)}, reason=reason, ip=ip)
    db.commit()
    return {"reference": tx.reference, "applied": applied}
