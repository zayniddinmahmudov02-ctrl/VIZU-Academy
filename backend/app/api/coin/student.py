"""VIZU Coin student API: /wallet, /coin (VC packages + purchase orders), /coin-shop.

Authorization: every route needs `get_current_user`; the wallet is always the token's user (no route takes a user id), a foreign order / request answers 404. Bodies reject unknown
fields and never carry an amount of VC that the server does not re-derive (purchase price, rewards, balances come from the server). There is NO route for sending or receiving VC
between users. Cash-out routes answer 403 CASHOUT_DISABLED while cash-out is closed (the default); the only public routes are the signed provider callbacks."""

from datetime import date, datetime, time, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.client_ip import client_ip
from app.db.session import get_db
from app.models.user import User
from app.services.coin import activity, catalog, config, course_vc, fraud, purchases, redemption, settings, shop, wallet

wallet_router = APIRouter(prefix="/wallet", tags=["VIZU Coin · Wallet"])
coin_router = APIRouter(prefix="/coin", tags=["VIZU Coin · Purchases"])
shop_router = APIRouter(prefix="/coin-shop", tags=["VIZU Coin · Shop"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuoteIn(_In):
    vc_amount: int = Field(ge=1, le=1_000_000_000)


class AccountIn(_In):
    method: str = Field(min_length=1, max_length=30)
    account: str = Field(min_length=1, max_length=60)
    holder_name: str | None = Field(default=None, max_length=120)


class WithdrawIn(_In):
    vc_amount: int = Field(ge=1, le=1_000_000_000)
    payout_method: str = Field(min_length=1, max_length=30)
    payout_account_id: UUID
    idempotency_key: str = Field(min_length=8, max_length=80)
    accepted_terms: bool


class OrderIn(_In):
    package_id: UUID
    gateway: str = Field(default="manual", max_length=30)


class PaymentIn(_In):
    note: str = Field(min_length=5, max_length=300)


class ShopBuyIn(_In):
    product_id: UUID
    idempotency_key: str = Field(min_length=8, max_length=80)
    quantity: int = Field(default=1, ge=1, le=20)


class EquipIn(_In):
    equipped: bool


class CourseBuyIn(_In):
    idempotency_key: str = Field(min_length=8, max_length=80)
    confirm: bool


def _enabled(db: Session) -> None:
    if not settings.get_all(db)["wallet_enabled"]:
        raise HTTPException(status_code=403, detail="WALLET_DISABLED")


# ── wallet ───────────────────────────────────────────────────────────────────


@wallet_router.get("")
def wallet_home(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _enabled(db)
    summary = wallet.summary(db, user.id)
    db.commit()  # the wallet row is created on first use
    return {"wallet": summary, "recent": wallet.transactions(db, user.id, 1, 5)["items"], "cashout_available": settings.cashout_status(db)["open"],
            "purchases_enabled": settings.get_all(db)["purchases_enabled"], "shop_enabled": settings.get_all(db)["shop_enabled"]}


@wallet_router.get("/summary")
def wallet_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _enabled(db)
    result = wallet.summary(db, user.id)
    db.commit()
    return result


@wallet_router.get("/transactions")
def wallet_transactions(page: int = Query(1, ge=1, le=100000), page_size: int = Query(20, ge=1, le=100), kind: str | None = Query(None, max_length=20),
                        date_from: date | None = Query(None), date_to: date | None = Query(None), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """History of the token's user; `date_from` / `date_to` are Tashkent calendar days (inclusive)."""
    _enabled(db)
    start = datetime.combine(date_from, time.min, tzinfo=activity.TASHKENT) if date_from else None
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=activity.TASHKENT) if date_to else None
    return wallet.transactions(db, user.id, page, page_size, kind, start, end)


@wallet_router.post("/daily-visit")
def wallet_daily_visit(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The student's first visit of the Tashkent day (called by the header once a day). The day, the streak and the reward are decided by the server; a repeat changes nothing."""
    if not settings.get_all(db)["wallet_enabled"]:
        return {"enabled": False}
    fraud.throttle(user.id, "daily_visit", 30, 3600)
    result = activity.guard(db, "daily_visit", activity.daily_visit, user.id) or {"new_day": False}
    db.commit()
    return {"enabled": True, **result}


@wallet_router.get("/progress")
def wallet_progress(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _enabled(db)
    return activity.progress_summary(db, user.id)


@wallet_router.get("/withdrawal-eligibility")
def withdrawal_eligibility(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.eligibility(db, user)


@wallet_router.post("/withdrawal-quote")
def withdrawal_quote(body: QuoteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.quote(db, user, body.vc_amount)


@wallet_router.post("/payout-accounts")
def add_payout_account(body: AccountIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = redemption.add_account(db, user, body.method, body.account, body.holder_name)
    return {"id": str(row.id), "method": row.method, "account": redemption.mask(row.account), "verified": row.verified}


@wallet_router.post("/withdrawals")
def create_withdrawal(body: WithdrawIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.view(redemption.request_withdrawal(db, user, body.vc_amount, body.payout_method, body.payout_account_id, body.idempotency_key, body.accepted_terms))


@wallet_router.get("/withdrawals")
def list_withdrawals(page: int = Query(1, ge=1, le=100000), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.my_requests(db, user, page, page_size)


@wallet_router.get("/withdrawals/{request_id}")
def get_withdrawal(request_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.view(redemption.own_request(db, user, request_id))


@wallet_router.post("/withdrawals/{request_id}/cancel")
def cancel_withdrawal(request_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return redemption.view(redemption.cancel(db, user, request_id))


# ── VC packages and purchase orders ──────────────────────────────────────────


@coin_router.get("/packages")
def packages(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _enabled(db)
    s = settings.get_all(db)
    return {"items": purchases.list_packages(db), "gateways": purchases.available_gateways(), "enabled": s["purchases_enabled"], "instructions": s["purchase_instructions"]}


@coin_router.post("/purchase-orders")
def create_purchase_order(body: OrderIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _enabled(db)
    return purchases.order_view(purchases.create_order(db, user, body.package_id, body.gateway))


@coin_router.get("/purchase-orders")
def list_purchase_orders(page: int = Query(1, ge=1, le=100000), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return purchases.list_orders(db, user, page, page_size)


@coin_router.get("/purchase-orders/{order_id}")
def get_purchase_order(order_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return purchases.order_view(purchases.own_order(db, user, order_id))


@coin_router.post("/purchase-orders/{order_id}/payment")
def submit_payment(order_id: UUID, body: PaymentIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return purchases.order_view(purchases.submit_payment(db, user, order_id, body.note))


@coin_router.post("/purchase-orders/{order_id}/cancel")
def cancel_purchase_order(order_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return purchases.order_view(purchases.cancel_order(db, user, order_id))


@coin_router.get("/rewards")
def rewards_table(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The reward table from the admin-managed rules (nothing hard-coded in the browser) + the fixed display rate."""
    _enabled(db)
    return {"rate_uzs": config.VC_TO_UZS, "items": activity.reward_table(db)}


@coin_router.get("/vc-courses")
def vc_courses(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Course packages the student could pay with VC (enabled by an administrator): UZS price, VC price, the balance and the balance after the purchase."""
    _enabled(db)
    return course_vc.list_offers(db, user)


@coin_router.post("/vc-courses/{code}/purchase")
def vc_course_purchase(code: str, body: CourseBuyIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Pays a VC-enabled course package with VC in one step (debit + course access). The server decides what is allowed; the price is never sent by the browser."""
    _enabled(db)
    return course_vc.purchase(db, user, code[:40], body.idempotency_key, body.confirm)


@coin_router.post("/webhooks/{provider}")
async def purchase_webhook(provider: str, request: Request, db: Session = Depends(get_db)):
    """Signed server callback of an automated payment provider (public by design: the signature is the authorization). 404 until a provider is registered."""
    body = await request.body()
    if len(body) > 64_000:
        raise HTTPException(status_code=413, detail="PAYLOAD_TOO_LARGE")
    return purchases.process_webhook(db, provider, request.headers, body, client_ip(request))


@coin_router.post("/payout-webhooks/{provider}")
async def payout_webhook(provider: str, request: Request, db: Session = Depends(get_db)):
    """Signed callback of an automated payout provider (public by design, signature-checked). 404 until a provider is registered; nothing is paid by it unless live payouts are on."""
    body = await request.body()
    if len(body) > 64_000:
        raise HTTPException(status_code=413, detail="PAYLOAD_TOO_LARGE")
    if not settings.cashout_status(db)["live_payout"]:
        raise HTTPException(status_code=404, detail="PAYOUT_PROVIDER_NOT_CONFIGURED")
    return redemption.process_payout_event(db, provider, request.headers, body, client_ip(request))


# ── shop ─────────────────────────────────────────────────────────────────────


def _shop_enabled(db: Session) -> None:
    _enabled(db)
    if not settings.get_all(db)["shop_enabled"]:
        raise HTTPException(status_code=403, detail="SHOP_DISABLED")


@shop_router.get("/image/{name}")
def shop_image(name: str = Path(max_length=80, pattern=r"^[0-9a-f]{32}\.webp$")):
    """A product picture (public like the Medien covers: random 32-hex name, re-encoded WebP, nothing personal)."""
    return shop.image_file(name)


@shop_router.get("")
def shop_list(category: str | None = Query(None, max_length=20), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _shop_enabled(db)
    hidden = () if config.PROFILE_COSMETICS_IN_SHOP else shop.COSMETIC_CATEGORIES  # no profile frames / backgrounds tabs while they are not sold
    return {"items": shop.list_products(db, user, category), "categories": [c for c in shop.SHOP_CATEGORIES if c not in hidden]}


@shop_router.get("/catalog")
def shop_catalog(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The educational Shop: the existing paid products (course packages, Multilevel Premium, Goethe A1) with the server's UZS price, the VC part-payment limit (at most 50 %) and the caller's own status."""
    _shop_enabled(db)
    return catalog.catalog(db, user)


@shop_router.get("/my/products")
def shop_my_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Olingan (what the caller bought or was given, with the amounts paid) and Aktiv (what opens right now, from the existing access rules). Only the caller's own data."""
    return catalog.my_products(db, user)


@shop_router.get("/my/orders")
def shop_my_orders(page: int = Query(1, ge=1, le=100000), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return shop.my_orders(db, user, page, page_size)


@shop_router.get("/my/promo-codes")
def shop_my_promo_codes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The student's own discount codes bought with VC (used at the checkout of a course level)."""
    return {"items": shop.my_promo_codes(db, user)}


@shop_router.get("/my/inventory")
def shop_inventory(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"items": shop.inventory(db, user)}


@shop_router.get("/my/equipped")
def shop_equipped(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The profile background and frame the student switched on (empty when the shop is off or nothing is equipped)."""
    return shop.equipped_cosmetics(db, user.id)


@shop_router.post("/my/inventory/{product_id}/equip")
def shop_equip(product_id: UUID, body: EquipIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return shop.set_equipped(db, user, product_id, body.equipped)


@shop_router.post("/purchase")
def shop_purchase(body: ShopBuyIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = shop.purchase(db, user, body.product_id, body.idempotency_key, body.quantity)
    return {"order": shop.order_view(order), "wallet": wallet.summary(db, user.id)}


@shop_router.get("/{product_id}")
def shop_detail(product_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _shop_enabled(db)
    return shop.get_product(db, product_id, user)
