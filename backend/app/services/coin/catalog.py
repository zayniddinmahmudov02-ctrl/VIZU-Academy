"""The educational Shop catalogue and the student's "Olingan" / "Aktiv" lists — built ONLY from the products and entitlements that already exist (no second product table, no second
access system).

* Catalogue: the Angebote course packages (`vizu_pay.offers`), the Multilevel Modelltest Premium and the Goethe A1 / A2 Modelltests, each with the server's UZS price, the VC part payment
  limit (`checkout.max_vc`, at most 50 %) and the student's own status (owned / request pending / available / coming soon). Buying happens in the normal VIZU Pay checkout, where
  the VC are chosen; this module sells nothing.
* Olingan: the student's APPROVED orders (paid, partly paid with VC, or granted) with what was paid. Aktiv: what opens right now, decided by the existing access helpers
  (`access.course_access_is_active`, the Multilevel / Goethe entitlements, the A1 course bonus) — a purchase alone never makes an item active.
* Not in the catalogue (other payment flows, no VC checkout yet): My Teacher / online lessons, Medien books and films, Wortschatz material."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.subscription_order import SubscriptionOrder
from app.services.coin import checkout, config
from app.services.vizu_pay import goethe_a1_product, goethe_a2_product, goethe_b1_product, multilevel_premium
from app.services.vizu_pay import offers as offer_config
from app.services.vizu_pay import plans as plan_config
from app.services.vizu_pay import sale_action
from app.services.vizu_pay.access import owned_levels
from app.services.vizu_pay.purchases import course_access_is_active

HREF_VIDEO = "/purchases/video-courses"
HREF_MOCK = "/purchases/mock-tests"
CATEGORIES = ("VIDEO_COURSES", "GOETHE", "MULTILEVEL")


def _item(key: str, category: str, name: str, level: str | None, price: int | None, status: str, href: str, description: str | None = None, pct: int = 50) -> dict:
    sold = bool(price)
    return {"key": key, "category": category, "name": name, "description": description, "level": level, "price_uzs": price if sold else None, "price_vc": config.vc_for_uzs(price) if sold else None,
            "max_vc": checkout.max_vc(price, pct) if sold else 0, "max_vc_uzs": config.uzs(checkout.max_vc(price, pct)) if sold else 0, "status": status, "href": href}


def _pending_plans(db: Session, user) -> set[str]:
    return set(db.scalars(select(SubscriptionOrder.plan).where(SubscriptionOrder.user_id == user.id, SubscriptionOrder.status == plan_config.STATUS_PENDING)))


def catalog(db: Session, user) -> dict:
    pol = checkout.policy(db)
    pct = pol["percent"] if pol["enabled"] else 0
    owned, pending = owned_levels(user), _pending_plans(db, user)
    items = []
    for offer in offer_config.list_offers():
        code, levels = offer["code"], list(offer["levels"])
        if offer["kind"] == offer_config.KIND_PACKAGE:
            level = f"{levels[0]}–{levels[-1]}" if len(levels) > 1 else (levels[0] if levels else None)
        else:
            level = levels[0] if levels else None
        description = (offer.get("description") or {}).get("uz") or None
        if set(levels) <= owned:
            status = "OWNED"
        elif code in pending:
            status = "PENDING"
        elif not offer["purchasable"]:
            status = "COMING_SOON" if offer["status"] == offer_config.STATUS_COMING_SOON else "UNAVAILABLE"
        else:
            status = "AVAILABLE"
        offer_pct = 0 if sale_action.applies_to(code) else pct  # no VC on an action price
        items.append(_item(f"offer:{code}", "VIDEO_COURSES", offer["label"], level, offer["sale_price"], status, HREF_VIDEO, description, offer_pct))

    ml = multilevel_premium.product(db)
    if multilevel_premium.active_entitlement(db, user.id) is not None:
        status = "OWNED"
    elif offer_config.ML_PREMIUM_PLAN in pending:
        status = "PENDING"
    else:
        status = "AVAILABLE" if ml["purchasable"] else "UNAVAILABLE"
    items.append(_item("product:multilevel", "MULTILEVEL", ml["label"], None, ml["price"], status, HREF_MOCK, None, pct))

    ga = goethe_a1_product.product(db)
    if goethe_a1_product.active_entitlement(db, user.id) is not None or goethe_a1_product.included_with_a1(user):
        status = "OWNED"
    elif offer_config.GA1_PLAN in pending:
        status = "PENDING"
    else:
        status = "AVAILABLE" if ga["purchasable"] else "UNAVAILABLE"
    items.append(_item("product:goethe_a1", "GOETHE", ga["label"], "A1", ga["price"], status, HREF_MOCK, None, pct))

    gb = goethe_a2_product.product(db)
    if goethe_a2_product.active_entitlement(db, user.id) is not None or goethe_a2_product.included_with_a2(user):
        status = "OWNED"
    elif offer_config.GA2_PLAN in pending:
        status = "PENDING"
    else:
        status = "AVAILABLE" if gb["purchasable"] else "UNAVAILABLE"
    items.append(_item("product:goethe_a2", "GOETHE", gb["label"], "A2", gb["price"], status, HREF_MOCK, None, pct))

    g1 = goethe_b1_product.product(db)
    if goethe_b1_product.active_entitlement(db, user.id) is not None or goethe_b1_product.included_with_b1(user):
        status = "OWNED"
    elif offer_config.GB1_PLAN in pending:
        status = "PENDING"
    else:
        status = "AVAILABLE" if g1["purchasable"] else "UNAVAILABLE"
    items.append(_item("product:goethe_b1", "GOETHE", g1["label"], "B1", g1["price"], status, HREF_MOCK, None, pct))

    present = [c for c in CATEGORIES if any(i["category"] == c for i in items)]  # only categories that hold a product
    return {"items": items, "categories": present, "rate_uzs": config.VC_TO_UZS, "vc_percent": pol["percent"], "vc_enabled": pol["enabled"], "full_vc_payment": False}


# ---- Olingan / Aktiv ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def _plan_info(plan: str) -> tuple[str, str, str]:
    """(category, href, label) of an order plan that belongs to the catalogue; ("", "", "") for anything else."""
    if plan == offer_config.ML_PREMIUM_PLAN:
        return "MULTILEVEL", HREF_MOCK, offer_config.ML_PREMIUM_LABEL
    if plan == offer_config.GA1_PLAN:
        return "GOETHE", HREF_MOCK, offer_config.GA1_LABEL
    if plan == offer_config.GA2_PLAN:
        return "GOETHE", HREF_MOCK, offer_config.GA2_LABEL
    if plan == offer_config.GB1_PLAN:
        return "GOETHE", HREF_MOCK, offer_config.GB1_LABEL
    if offer_config.is_offer(plan):
        return "VIDEO_COURSES", "/kurse", plan_config.plan_label(plan)
    return "", "", ""


def _method(order: SubscriptionOrder) -> str:
    if order.gateway == plan_config.GATEWAY_ADMIN_GRANT:
        return "GRANT"
    if order.gateway == "vizu_coin":
        return "VC_ONLY"
    return "VC_PART" if int(order.vc_amount or 0) > 0 else "UZS"


def my_products(db: Session, user) -> dict:
    now = datetime.now(timezone.utc)
    orders = db.scalars(select(SubscriptionOrder).where(SubscriptionOrder.user_id == user.id, SubscriptionOrder.status == plan_config.STATUS_APPROVED)
                        .order_by(SubscriptionOrder.created_at.desc())).all()
    bought = []
    for o in orders:
        category, href, label = _plan_info(o.plan)
        if not category:
            continue
        if category == "VIDEO_COURSES":
            state = "ACTIVE" if course_access_is_active(o, now) else "EXPIRED"
        else:
            state = "ACTIVE" if _entitled(db, user, o.plan) else "INACTIVE"
        bought.append({"order_id": str(o.id), "plan": o.plan, "name": label, "category": category, "href": href, "purchased_at": o.purchase_date or o.reviewed_at or o.created_at,
                       "method": _method(o), "vc_spent": int(o.vc_amount or 0), "uzs_paid": int(o.final_amount), "original_price_uzs": int(o.base_amount), "discount_uzs": int(o.discount_amount),
                       "status": state, "access_start": o.access_start_date, "access_end": o.access_end_date})

    active = []
    owned = owned_levels(user)
    for o in orders:  # one entry per course order that is open now
        category, href, label = _plan_info(o.plan)
        if category == "VIDEO_COURSES" and course_access_is_active(o, now):
            active.append({"key": f"order:{o.id}", "name": label, "category": category, "href": "/kurse", "source": "PURCHASE", "access_start": o.access_start_date, "access_end": o.access_end_date,
                           "levels": sorted(set(o.included_levels or offer_config.offer_levels(o.plan)) & owned)})
    ml = multilevel_premium.active_entitlement(db, user.id)
    if ml is not None:
        active.append({"key": "product:multilevel", "name": offer_config.ML_PREMIUM_LABEL, "category": "MULTILEVEL", "href": "/vorbereitung/multilevel", "source": ml.source, "access_start": ml.granted_at,
                       "access_end": ml.expires_at, "levels": []})
    ga = goethe_a1_product.active_entitlement(db, user.id)
    if ga is not None or goethe_a1_product.included_with_a1(user):
        active.append({"key": "product:goethe_a1", "name": offer_config.GA1_LABEL, "category": "GOETHE", "href": "/vorbereitung/goethe-a1", "source": ga.source if ga is not None else "A1_COURSE",
                       "access_start": ga.granted_at if ga is not None else None, "access_end": ga.expires_at if ga is not None else None, "levels": ["A1"]})
    gb = goethe_a2_product.active_entitlement(db, user.id)
    if gb is not None or goethe_a2_product.included_with_a2(user):
        active.append({"key": "product:goethe_a2", "name": offer_config.GA2_LABEL, "category": "GOETHE", "href": "/vorbereitung/goethe-a2", "source": gb.source if gb is not None else "A2_COURSE",
                       "access_start": gb.granted_at if gb is not None else None, "access_end": gb.expires_at if gb is not None else None, "levels": ["A2"]})
    g1 = goethe_b1_product.active_entitlement(db, user.id)
    if g1 is not None or goethe_b1_product.included_with_b1(user):
        active.append({"key": "product:goethe_b1", "name": offer_config.GB1_LABEL, "category": "GOETHE", "href": "/vorbereitung/goethe-b1", "source": g1.source if g1 is not None else "B1_COURSE",
                       "access_start": g1.granted_at if g1 is not None else None, "access_end": g1.expires_at if g1 is not None else None, "levels": ["B1"]})
    return {"owned": bought, "active": active}


def _entitled(db: Session, user, plan: str) -> bool:
    if plan == offer_config.ML_PREMIUM_PLAN:
        return multilevel_premium.active_entitlement(db, user.id) is not None
    if plan == offer_config.GA2_PLAN:
        return goethe_a2_product.active_entitlement(db, user.id) is not None or goethe_a2_product.included_with_a2(user)
    if plan == offer_config.GB1_PLAN:
        return goethe_b1_product.active_entitlement(db, user.id) is not None or goethe_b1_product.included_with_b1(user)
    return goethe_a1_product.active_entitlement(db, user.id) is not None or goethe_a1_product.included_with_a1(user)
