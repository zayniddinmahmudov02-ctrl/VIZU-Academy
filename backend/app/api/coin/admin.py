"""VIZU Economy admin API (/admin/economy).

Authorization (per route, see the dependencies below): read = SUPER_ADMIN / ADMIN / PAYMENT_MANAGER; content (rules, packages, products, promo grants, wallet status) = SUPER_ADMIN / ADMIN;
money approvals (VC purchases, refunds), cash-out, settings, KYC, ledger corrections, reconciliation = SUPER_ADMIN, and the high-risk ones additionally need an explicit
`coin_admin_permissions` row (ECONOMY_CASHOUT_ACTIVATE / _REVIEW, ECONOMY_WALLET_ADJUST, ECONOMY_KYC_VERIFY) that no role carries by itself.
No route edits a balance: wallets change only through ledger transactions; cash-out can only be switched ON through the activation endpoints."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_super_admin
from app.core.client_ip import client_ip
from app.core.security.roles import UserRole
from app.db.session import get_db
from app.models.coin import REWARD_EVENT_TYPES, SHOP_CATEGORIES, CoinAuditLog, CoinExchangeRate, CoinPayoutAccount
from app.models.user import User
from app.services.coin import admin as svc
from app.services.coin import course_vc, fraud, purchases, reconcile, redemption, reports, rewards, settings, shop, wallet

router = APIRouter(prefix="/admin/economy", tags=["Admin · VIZU Economy"])

READ_ROLES = {UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.PAYMENT_MANAGER}
MANAGE_ROLES = {UserRole.SUPER_ADMIN, UserRole.ADMIN}


async def require_economy_read(user: User = Depends(get_current_user)) -> User:
    if user.role not in READ_ROLES:
        raise HTTPException(status_code=403, detail="Economy access required")
    return user


async def require_economy_manager(user: User = Depends(get_current_user)) -> User:
    if user.role not in MANAGE_ROLES:
        raise HTTPException(status_code=403, detail="Economy manager access required")
    return user


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FreeBody(BaseModel):
    """Rule / package / product payloads are validated field by field in services/coin/admin.py (unknown keys are ignored there on purpose: partial updates)."""

    model_config = ConfigDict(extra="allow")


class StatusIn(_In):
    status: str = Field(max_length=12)
    reason: str = Field(min_length=5, max_length=500)


class PromoIn(_In):
    amount: int = Field(ge=1, le=100_000)
    reason: str = Field(min_length=5, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=80)
    campaign: str | None = Field(default=None, max_length=60)


class AdjustIn(_In):
    direction: str = Field(max_length=6)
    category: str = Field(max_length=10)
    amount: int = Field(ge=1, le=1_000_000)
    reason: str = Field(min_length=10, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=80)


class KycIn(_In):
    status: str = Field(max_length=10)
    note: str = Field(min_length=3, max_length=300)


class ReasonIn(_In):
    reason: str = Field(min_length=3, max_length=500)


class ReviewIn(_In):
    action: str = Field(max_length=20)
    reason: str | None = Field(default=None, max_length=500)


class ConfirmPayoutIn(_In):
    bank_reference: str = Field(min_length=6, max_length=120)
    amount_uzs: str = Field(min_length=1, max_length=30)
    reason: str = Field(min_length=5, max_length=500)


class SettingsIn(_In):
    values: dict = Field(max_length=60)


class ActivateIn(_In):
    confirm: str = Field(max_length=40)
    reason: str = Field(min_length=10, max_length=500)


class RateIn(_In):
    uzs_per_vc: str = Field(min_length=1, max_length=20)
    note: str | None = Field(default=None, max_length=300)


class PreviewIn(_In):
    event_type: str = Field(max_length=40)
    score: int | None = Field(default=None, ge=0, le=100)
    level: str | None = Field(default=None, max_length=4)
    context: dict | None = None


class VcCourseIn(_In):
    enabled: bool


class OfficialRulesIn(_In):
    active: bool


class FlagResolveIn(_In):
    status: str = Field(max_length=10)
    note: str = Field(min_length=3, max_length=300)


# ── dashboard / reports ──────────────────────────────────────────────────────


@router.get("/dashboard")
def dashboard(period: str = Query("30d", pattern="^(today|7d|30d|month|custom|all)$"), start: datetime | None = None, end: datetime | None = None,
              db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    s, e = reports.period(period, start, end)
    return {"period": period, **reports.dashboard(db, s, e)}


@router.get("/reports/transactions.csv")
def transactions_csv(start: datetime | None = None, end: datetime | None = None, db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return Response(reports.transactions_csv(db, start, end), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="vc-transactions.csv"'})


@router.get("/reports/rewards.csv")
def rewards_csv(start: datetime | None = None, end: datetime | None = None, db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return Response(reports.rewards_csv(db, start, end), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="vc-rewards.csv"'})


@router.get("/reports/withdrawals.csv")
def withdrawals_csv(start: datetime | None = None, end: datetime | None = None, db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    return Response(reports.withdrawals_csv(db, start, end), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="vc-withdrawals.csv"'})


# ── wallets ──────────────────────────────────────────────────────────────────


@router.get("/wallets")
def wallets(q: str | None = Query(None, max_length=80), status: str | None = Query(None, max_length=12), page: int = Query(1, ge=1, le=100000),
            db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return svc.search_wallets(db, q, status, page)


@router.get("/wallets/{user_id}")
def wallet_detail(user_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return svc.wallet_detail(db, user_id)


@router.post("/wallets/{user_id}/status")
def wallet_status(user_id: UUID, body: StatusIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    w = wallet.set_status(db, admin, user_id, body.status, body.reason, client_ip(request))
    return {"user_id": str(user_id), "status": w.status}


@router.post("/wallets/{user_id}/promo")
def wallet_promo(user_id: UUID, body: PromoIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.grant_promo(db, admin, user_id, body.amount, body.reason, body.idempotency_key, body.campaign, client_ip(request))


@router.post("/wallets/{user_id}/adjust")
def wallet_adjust(user_id: UUID, body: AdjustIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return svc.adjust(db, admin, user_id, body.direction, body.category, body.amount, body.reason, body.idempotency_key, client_ip(request))


@router.post("/wallets/{user_id}/kyc")
def wallet_kyc(user_id: UUID, body: KycIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    w = redemption.set_kyc(db, admin, user_id, body.status, body.note, client_ip(request))
    return {"user_id": str(user_id), "kyc_status": w.kyc_status}


@router.post("/payout-accounts/{account_id}/verify")
def verify_account(account_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    row = redemption.verify_account(db, admin, account_id, client_ip(request))
    return {"id": str(row.id), "verified": row.verified}


@router.get("/wallets/{user_id}/payout-accounts")
def payout_accounts(user_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    rows = db.scalars(select(CoinPayoutAccount).where(CoinPayoutAccount.user_id == user_id).order_by(CoinPayoutAccount.created_at)).all()
    return {"items": [{"id": str(a.id), "method": a.method, "account": redemption.mask(a.account), "holder_name": a.holder_name, "verified": a.verified} for a in rows]}


# ── ledger ───────────────────────────────────────────────────────────────────


@router.get("/transactions")
def transactions(user_id: UUID | None = None, type: str | None = Query(None, max_length=24), page: int = Query(1, ge=1, le=100000),
                 db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return svc.list_transactions(db, user_id, type, page)


@router.post("/transactions/{tx_id}/reverse")
def reverse_transaction(tx_id: UUID, body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return svc.reverse_transaction(db, admin, tx_id, body.reason, client_ip(request))


# ── reward rules ─────────────────────────────────────────────────────────────


@router.get("/reward-rules")
def reward_rules(db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return {"items": svc.list_rules(db), "event_types": list(REWARD_EVENT_TYPES)}


@router.post("/reward-rules")
def create_rule(body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.create_rule(db, admin, body.model_dump(), client_ip(request))


@router.put("/reward-rules/{rule_id}")
def update_rule(rule_id: UUID, body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.update_rule(db, admin, rule_id, body.model_dump(), client_ip(request))


@router.post("/reward-rules/official")
def official_rules(body: OfficialRulesIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    """Switch all rules of the official reward table on or off in one step (audited)."""
    return svc.set_official_rules(db, admin, body.active, client_ip(request))


@router.get("/reward-events")
def reward_events(event_type: str | None = Query(None, max_length=40), page: int = Query(1, ge=1, le=100000), page_size: int = Query(50, ge=1, le=200),
                  db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return svc.reward_events(db, event_type, page, page_size)


@router.get("/vc-courses")
def vc_courses(db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    """Course packages (Angebote) with their UZS / VC price and whether an administrator allows VC payment for them."""
    return {"items": course_vc.admin_list(db)}


@router.put("/vc-courses/{code}")
def set_vc_course(code: str, body: VcCourseIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return course_vc.admin_set(db, admin, code[:40], body.enabled, client_ip(request))


@router.post("/reward-rules/preview")
def preview_rule(body: PreviewIn, db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    if body.event_type not in rewards.config_event_types():
        raise HTTPException(status_code=422, detail="FIELD_INVALID: event_type")
    return rewards.preview(db, body.event_type, score=body.score, level=body.level, context=body.context)


# ── packages / purchases ─────────────────────────────────────────────────────


@router.get("/packages")
def packages(db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return {"items": svc.list_packages(db)}


@router.post("/packages")
def create_package(body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.create_package(db, admin, body.model_dump(), client_ip(request))


@router.put("/packages/{package_id}")
def update_package(package_id: UUID, body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.update_package(db, admin, package_id, body.model_dump(), client_ip(request))


@router.get("/purchases")
def purchase_orders(status: str | None = Query(None, max_length=16), page: int = Query(1, ge=1, le=100000), db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return purchases.admin_orders(db, status, page)


@router.post("/purchases/{order_id}/approve")
def approve_purchase(order_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return purchases.order_view(purchases.approve_manual(db, admin, order_id, client_ip(request)), admin=True)


@router.post("/purchases/{order_id}/reject")
def reject_purchase(order_id: UUID, body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return purchases.order_view(purchases.reject_manual(db, admin, order_id, body.reason, client_ip(request)), admin=True)


@router.post("/purchases/{order_id}/refund")
def refund_purchase(order_id: UUID, body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return purchases.order_view(purchases.refund_order(db, admin, order_id, body.reason, client_ip(request)), admin=True)


# ── shop ─────────────────────────────────────────────────────────────────────


@router.get("/shop")
def shop_products(db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return {"items": svc.list_products(db), "categories": list(SHOP_CATEGORIES)}


@router.post("/shop/image")
async def upload_shop_image(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    """A product picture (jpg / png / webp, max 12 MB, re-encoded as WebP under a random name). Returns the `image_url` to put on the product."""
    url = shop.save_image(await file.read(), file.filename, file.content_type)
    svc.audit.record(db, actor_id=admin.id, action="shop_image_uploaded", entity="shop_product", after={"image_url": url}, ip=client_ip(request))
    db.commit()
    return {"image_url": url}


@router.post("/shop")
def create_product(body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.create_product(db, admin, body.model_dump(), client_ip(request))


@router.put("/shop/{product_id}")
def update_product(product_id: UUID, body: FreeBody, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return svc.update_product(db, admin, product_id, body.model_dump(), client_ip(request))


@router.get("/shop-orders")
def shop_orders(status: str | None = Query(None, max_length=22), page: int = Query(1, ge=1, le=100000), db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return shop.admin_orders(db, status, page)


@router.post("/shop-orders/{order_id}/refund")
def refund_shop_order(order_id: UUID, body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return shop.order_view(shop.refund_order(db, admin, order_id, body.reason, client_ip(request)), admin=True)


@router.post("/shop-orders/{order_id}/fulfill")
def fulfill_shop_order(order_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    return shop.order_view(shop.fulfill(db, admin, order_id, client_ip(request)), admin=True)


# ── cash-out ─────────────────────────────────────────────────────────────────


@router.get("/withdrawals")
def withdrawals(status: str | None = Query(None, max_length=12), user_id: UUID | None = None, category: str | None = Query(None, max_length=10), since: datetime | None = None,
                page: int = Query(1, ge=1, le=100000), db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    return redemption.admin_list(db, status, user_id, category, since, page)


@router.get("/withdrawals/{request_id}")
def withdrawal_detail(request_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    return redemption.admin_detail(db, request_id)


@router.post("/withdrawals/{request_id}/review")
def review_withdrawal(request_id: UUID, body: ReviewIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return redemption.view(redemption.review(db, admin, request_id, body.action, body.reason, client_ip(request)), admin=True)


@router.post("/withdrawals/{request_id}/approve")
def approve_withdrawal(request_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return redemption.view(redemption.review(db, admin, request_id, "approve", None, client_ip(request)), admin=True)


@router.post("/withdrawals/{request_id}/reject")
def reject_withdrawal(request_id: UUID, body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return redemption.view(redemption.review(db, admin, request_id, "reject", body.reason, client_ip(request)), admin=True)


@router.post("/withdrawals/{request_id}/payout/start")
def start_payout(request_id: UUID, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return redemption.view(redemption.start_payout(db, admin, request_id, client_ip(request)), admin=True)


@router.post("/withdrawals/{request_id}/payout/confirm")
def confirm_payout(request_id: UUID, body: ConfirmPayoutIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return redemption.view(redemption.confirm_manual(db, admin, request_id, body.bank_reference, body.amount_uzs, body.reason, client_ip(request)), admin=True)


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    return {"items": settings.describe(db), "cashout": settings.cashout_status(db), "readiness": settings.readiness(db), "rate": str(settings.current_rate(db)) if settings.current_rate(db) else None}


@router.put("/settings")
def put_settings(body: SettingsIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return {"items": settings.update(db, admin, body.values, client_ip(request)), "cashout": settings.cashout_status(db)}


@router.get("/cashout-status")
def cashout_status(db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    return {"cashout": settings.cashout_status(db), "readiness": settings.readiness(db)}


@router.post("/cashout/activate")
def activate_cashout(body: ActivateIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return settings.activate_cashout(db, admin, body.confirm, body.reason, client_ip(request))


@router.post("/cashout/live/activate")
def activate_live(body: ActivateIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return settings.activate_live_payout(db, admin, body.confirm, body.reason, client_ip(request))


@router.post("/cashout/deactivate")
def deactivate_cashout(body: ReasonIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return settings.deactivate_cashout(db, admin, body.reason, client_ip(request))


@router.get("/exchange-rates")
def exchange_rates(db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    rows = db.scalars(select(CoinExchangeRate).order_by(CoinExchangeRate.effective_from.desc()).limit(50)).all()
    return {"items": [{"id": str(r.id), "uzs_per_vc": str(r.uzs_per_vc), "effective_from": r.effective_from, "note": r.note} for r in rows]}


@router.post("/exchange-rates")
def set_exchange_rate(body: RateIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    row = settings.set_exchange_rate(db, admin, body.uzs_per_vc, body.note, client_ip(request))
    return {"id": str(row.id), "uzs_per_vc": str(row.uzs_per_vc)}


# ── fraud / reconciliation / audit ───────────────────────────────────────────


@router.get("/risk-flags")
def risk_flags(status: str | None = Query("OPEN", max_length=10), db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return {"items": fraud.list_flags(db, status)}


@router.post("/risk-flags/scan")
def scan_flags(db: Session = Depends(get_db), _: User = Depends(require_economy_manager)):
    return fraud.scan(db)


@router.post("/risk-flags/{flag_id}/resolve")
def resolve_flag(flag_id: UUID, body: FlagResolveIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_economy_manager)):
    fraud.resolve(db, admin, flag_id, body.status, body.note, client_ip(request))
    return {"ok": True}


@router.get("/reconciliation")
def reconciliation_history(db: Session = Depends(get_db), _: User = Depends(require_economy_read)):
    return {"items": reconcile.history(db)}


@router.post("/reconciliation/run")
def reconciliation_run(db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return reconcile.run(db, admin.id)


@router.get("/audit-logs")
def audit_logs(entity: str | None = Query(None, max_length=40), page: int = Query(1, ge=1, le=100000), db: Session = Depends(get_db), _: User = Depends(require_super_admin)):
    size = 50
    query = select(CoinAuditLog).order_by(CoinAuditLog.created_at.desc())
    if entity:
        query = query.where(CoinAuditLog.entity == entity)
    rows = db.scalars(query.offset((page - 1) * size).limit(size)).all()
    return {"items": [{"id": str(r.id), "created_at": r.created_at, "actor_id": str(r.actor_id) if r.actor_id else None, "action": r.action, "entity": r.entity, "entity_id": r.entity_id,
                       "target_user_id": str(r.target_user_id) if r.target_user_id else None, "before": r.before, "after": r.after, "reason": r.reason} for r in rows],
            "page": page, "page_size": size}
