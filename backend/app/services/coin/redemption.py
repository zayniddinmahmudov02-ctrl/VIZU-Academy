"""Cash-out (VC -> UZS): fully implemented, CLOSED by default (see settings.cashout_status / config.py).

Nothing in this module touches a balance unless `settings.cashout_status()["open"]` is true at the moment of the request - the check is the first thing `request_withdrawal` does and
it is made on the server, never on what the frontend shows. While closed there is no reservation, no row and no debit.

Lifecycle (statuses): PENDING -> UNDER_REVIEW -> APPROVED -> PROCESSING -> PAID, side exits REJECTED / CANCELLED (reserve released by a balanced ledger reversal) and FAILED (the
reserve stays held; retry is audited; a failed request can still be rejected to release it).
* Request: eligibility by VC ORIGIN (only the categories an admin allowed; earned / purchased / promotional are never mixed up), KYC and payout-account checks, min / max /
  daily / monthly limits, fee and exchange-rate snapshot, then the eligible VC is RESERVED atomically (EARNED -> RES_EARNED ...) under the account row locks - two parallel requests
  cannot both reserve the same VC.
* Payout: only an administrator holding ECONOMY_CASHOUT_REVIEW starts it, only while live payouts are enabled, through a payout provider, one open attempt per request (partial unique
  index). PAID is booked only after verified confirmation (provider callback / verify, or - for the manual provider - bank reference + exact amount recorded by an administrator),
  as two balanced ledger transactions (REDEMPTION_FEE, REDEMPTION_PAID) that consume the reserve.
* Every status change writes an audit row (actor, previous and new status, reason) and notifies the student."""

from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.coin import CoinPayoutAccount, CoinRedemptionItem, CoinRedemptionPayout, CoinRedemptionRequest
from app.services.coin import audit, config, fraud, ledger, notify, payout, rewards, settings, wallet

ACTIVE = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "FAILED")  # statuses that still hold reserved VC
COUNTED = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "FAILED", "PAID")  # statuses that count against the daily / monthly limits
TRANSITIONS = {
    "start_review": ({"PENDING"}, "UNDER_REVIEW"),
    "approve": ({"PENDING", "UNDER_REVIEW"}, "APPROVED"),
    "reject": ({"PENDING", "UNDER_REVIEW", "APPROVED", "FAILED"}, "REJECTED"),
}


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _allowed_categories(s: dict) -> list[str]:
    flags = {"EARNED": s["cashout_allow_earned"], "PURCHASED": s["cashout_allow_purchased"], "PROMO": s["cashout_allow_promotional"]}
    return [c for c in config.REDEEM_ORDER if flags[c]]


def mask(account: str) -> str:
    return ("*" * max(0, len(account) - 4)) + account[-4:] if len(account) > 4 else "****"


# ---- quote / eligibility ------------------------------------------------------------------------------------------------------------------------------------------------------


def _used(db: Session, user_id, since: datetime) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(CoinRedemptionRequest.vc_gross), 0)).where(
        CoinRedemptionRequest.user_id == user_id, CoinRedemptionRequest.status.in_(COUNTED), CoinRedemptionRequest.created_at >= since)) or 0)


def compute(s: dict, rate: Decimal, vc: int, available: dict[str, int], used_day: int, used_month: int) -> dict:
    """Pure calculation of one withdrawal: allocation by VC origin, fee, net VC and the UZS amount. Raises HTTPException on any violated rule."""
    if not isinstance(vc, int) or isinstance(vc, bool) or vc <= 0:
        raise _err(422, "AMOUNT_INVALID")
    if vc < s["cashout_min_vc"]:
        raise _err(422, "BELOW_MINIMUM")
    if vc > s["cashout_max_vc"]:
        raise _err(422, "ABOVE_MAXIMUM")
    if used_day + vc > s["cashout_daily_limit_vc"]:
        raise _err(409, "DAILY_LIMIT_REACHED")
    if used_month + vc > s["cashout_monthly_limit_vc"]:
        raise _err(409, "MONTHLY_LIMIT_REACHED")
    categories = _allowed_categories(s)
    eligible = sum(available[c] for c in categories)
    if vc > eligible:
        raise _err(409, "INSUFFICIENT_ELIGIBLE_BALANCE")
    allocation, left = {}, vc
    for c in categories:
        take = min(left, available[c])
        if take > 0:
            allocation[c] = take
            left -= take
    fee = (vc * s["cashout_fee_percent_bp"] + 9999) // 10000 + s["cashout_fee_fixed_vc"]
    net = vc - fee
    if net <= 0:
        raise _err(422, "FEE_EXCEEDS_AMOUNT")
    fee_alloc, net_alloc, fee_left = {}, {}, fee
    for c, amount in allocation.items():
        f = min(fee_left, amount)
        fee_left -= f
        if f:
            fee_alloc[c] = f
        if amount - f:
            net_alloc[c] = amount - f
    uzs_net = (Decimal(net) * rate).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return {"vc_gross": vc, "vc_fee": fee, "vc_net": net, "rate_uzs_per_vc": rate, "uzs_net": uzs_net, "allocation": allocation, "fee_allocation": fee_alloc,
            "net_allocation": net_alloc}


def eligibility(db: Session, user) -> dict:
    """What the student sees. While closed: only the generic message (no configuration, no reasons, nothing to submit)."""
    status = settings.cashout_status(db)
    if not status["open"]:
        return {"available": False, "reason": "CASHOUT_DISABLED"}
    s = settings.get_all(db)
    w = wallet.get_or_create(db, user.id)
    b = ledger.balances(db, user.id)
    categories = _allowed_categories(s)
    now = datetime.now(timezone.utc)
    accounts = db.scalars(select(CoinPayoutAccount).where(CoinPayoutAccount.user_id == user.id).order_by(CoinPayoutAccount.created_at)).all()
    return {
        "available": True, "reason": None, "eligible_vc": sum(b[c] for c in categories), "ineligible_vc": sum(b[c] for c in config.CATEGORIES if c not in categories),
        "eligible_categories": categories, "rate_uzs_per_vc": str(settings.current_rate(db)), "min_vc": s["cashout_min_vc"], "max_vc": s["cashout_max_vc"],
        "daily_remaining_vc": max(0, s["cashout_daily_limit_vc"] - _used(db, user.id, rewards.period_start(now, "day"))),
        "monthly_remaining_vc": max(0, s["cashout_monthly_limit_vc"] - _used(db, user.id, rewards.period_start(now, "month"))),
        "fee_percent_bp": s["cashout_fee_percent_bp"], "fee_fixed_vc": s["cashout_fee_fixed_vc"], "payout_methods": s["cashout_payout_methods"],
        "processing_time": s["cashout_processing_time"], "terms": s["cashout_terms"], "kyc_required": s["cashout_require_kyc"], "kyc_status": w.kyc_status,
        "account_verification_required": s["cashout_require_payout_account_verification"], "wallet_status": w.status,
        "payout_accounts": [{"id": str(a.id), "method": a.method, "account": mask(a.account), "verified": a.verified} for a in accounts],
    }


def quote(db: Session, user, vc: int) -> dict:
    """The complete calculation shown on the confirmation screen (no reservation)."""
    if not settings.cashout_status(db)["open"]:
        raise _err(403, "CASHOUT_DISABLED")
    s = settings.get_all(db)
    now = datetime.now(timezone.utc)
    b = ledger.balances(db, user.id)
    out = compute(s, settings.current_rate(db), vc, b, _used(db, user.id, rewards.period_start(now, "day")), _used(db, user.id, rewards.period_start(now, "month")))
    return {k: (str(v) if isinstance(v, Decimal) else v) for k, v in out.items()}


# ---- payout accounts / KYC ------------------------------------------------------------------------------------------------------------------------------------------------------


def add_account(db: Session, user, method: str, account: str, holder_name: str | None) -> CoinPayoutAccount:
    if not settings.cashout_status(db)["open"]:
        raise _err(403, "CASHOUT_DISABLED")
    s = settings.get_all(db)
    account = (account or "").strip().replace(" ", "")
    if method not in s["cashout_payout_methods"]:
        raise _err(422, "PAYOUT_METHOD_NOT_OFFERED")
    if not 6 <= len(account) <= 40 or not account.isalnum():
        raise _err(422, "PAYOUT_ACCOUNT_INVALID")
    existing = db.scalar(select(CoinPayoutAccount).where(CoinPayoutAccount.user_id == user.id, CoinPayoutAccount.method == method, CoinPayoutAccount.account == account))
    if existing is not None:
        return existing
    row = CoinPayoutAccount(user_id=user.id, method=method, account=account, holder_name=(holder_name or "").strip()[:120] or None)
    db.add(row)
    db.commit()
    return row


def verify_account(db: Session, admin, account_id, ip: str | None = None) -> CoinPayoutAccount:
    settings.require_permission(db, admin, config.PERM_KYC_VERIFY)
    row = db.get(CoinPayoutAccount, account_id)
    if row is None:
        raise _err(404, "ACCOUNT_NOT_FOUND")
    row.verified, row.verified_by, row.verified_at = True, admin.id, datetime.now(timezone.utc)
    audit.record(db, actor_id=admin.id, action="payout_account_verified", entity="payout_account", entity_id=row.id, target_user_id=row.user_id, after={"method": row.method}, ip=ip)
    db.commit()
    return row


def set_kyc(db: Session, admin, user_id, status: str, note: str, ip: str | None = None):
    settings.require_permission(db, admin, config.PERM_KYC_VERIFY)
    if status not in ("PENDING", "VERIFIED", "REJECTED", "NONE") or not note or len(note.strip()) < 3:
        raise _err(422, "KYC_INPUT_INVALID")
    w = wallet.get_or_create(db, user_id)
    previous = w.kyc_status
    w.kyc_status = status
    w.kyc_verified_by, w.kyc_verified_at = (admin.id, datetime.now(timezone.utc)) if status == "VERIFIED" else (None, None)
    audit.record(db, actor_id=admin.id, action="kyc_status", entity="wallet", entity_id=w.id, target_user_id=user_id, before={"kyc_status": previous}, after={"kyc_status": status},
                 reason=note, ip=ip)
    db.commit()
    return w


# ---- request ------------------------------------------------------------------------------------------------------------------------------------------------------------------


def view(r: CoinRedemptionRequest, admin: bool = False) -> dict:
    item = {"id": str(r.id), "status": r.status, "vc_gross": int(r.vc_gross), "vc_fee": int(r.vc_fee), "vc_net": int(r.vc_net), "rate_uzs_per_vc": str(r.rate_uzs_per_vc),
            "uzs_net": str(r.uzs_net), "payout_method": r.payout_method, "payout_account": r.payout_account_masked, "status_reason": r.status_reason,
            "created_at": r.created_at, "paid_at": r.paid_at}
    if admin:
        item.update(user_id=str(r.user_id), payout_reference=r.payout_reference, reviewed_by=str(r.reviewed_by) if r.reviewed_by else None, reviewed_at=r.reviewed_at,
                    settings_snapshot=r.settings_snapshot)
    return item


def request_withdrawal(db: Session, user, vc_amount: int, payout_method: str, payout_account_id, client_key: str, accepted_terms: bool) -> CoinRedemptionRequest:
    # 1. the gate: first, on the server, before anything else is read or reserved
    if not settings.cashout_status(db)["open"]:
        raise _err(403, "CASHOUT_DISABLED")
    fraud.throttle(user.id, "withdrawal", 3, 600)
    client_key = (client_key or "").strip()
    if not 8 <= len(client_key) <= 80:
        raise _err(422, "IDEMPOTENCY_KEY_INVALID")
    if not accepted_terms:
        raise _err(422, "TERMS_NOT_ACCEPTED")
    key = f"{user.id}:{client_key}"
    previous = db.scalar(select(CoinRedemptionRequest).where(CoinRedemptionRequest.idempotency_key == key))
    if previous is not None:
        return previous
    s = settings.get_all(db)
    w = wallet.require_status(db, user.id, "redeem")
    if s["cashout_require_kyc"] and w.kyc_status != "VERIFIED":
        raise _err(403, "KYC_REQUIRED")
    if payout_method not in s["cashout_payout_methods"] or payout.provider_for(payout_method) is None:
        raise _err(422, "PAYOUT_METHOD_NOT_OFFERED")
    account = db.scalar(select(CoinPayoutAccount).where(CoinPayoutAccount.id == payout_account_id, CoinPayoutAccount.user_id == user.id))
    if account is None or account.method != payout_method:
        raise _err(422, "PAYOUT_ACCOUNT_INVALID")
    if s["cashout_require_payout_account_verification"] and not account.verified:
        raise _err(403, "PAYOUT_ACCOUNT_NOT_VERIFIED")
    rate = settings.current_rate(db)
    now = datetime.now(timezone.utc)
    accounts = ledger.lock_user_accounts(db, user.id)  # serialises this student's requests: the same VC cannot be reserved twice
    available = {c: accounts[c].balance for c in config.CATEGORIES}
    calc = compute(s, rate, vc_amount, available, _used(db, user.id, rewards.period_start(now, "day")), _used(db, user.id, rewards.period_start(now, "month")))
    request_id = uuid4()
    legs = []
    for category, amount in calc["allocation"].items():
        legs += [ledger.debit(category, amount, user.id), ledger.credit(config.RESERVED[category], amount, user.id)]
    tx, _ = ledger.post(db, tx_type="REDEMPTION_RESERVE", legs=legs, idempotency_key=f"redeem-reserve:{request_id}", user_id=user.id, related_type="redemption_request",
                        related_id=request_id, description_key="redemption_request", meta={"allocation": calc["allocation"]})
    status = "UNDER_REVIEW" if s["cashout_manual_review_enabled"] else "APPROVED"
    snapshot = {"fee_percent_bp": s["cashout_fee_percent_bp"], "fee_fixed_vc": s["cashout_fee_fixed_vc"], "rate": str(rate), "manual_review": s["cashout_manual_review_enabled"],
                "allocation": calc["allocation"], "fee_allocation": calc["fee_allocation"], "net_allocation": calc["net_allocation"]}
    request = CoinRedemptionRequest(
        id=request_id, user_id=user.id, status=status, vc_gross=calc["vc_gross"], vc_fee=calc["vc_fee"], vc_net=calc["vc_net"], rate_uzs_per_vc=rate, uzs_net=calc["uzs_net"],
        payout_method=payout_method, payout_account_id=account.id, payout_account_masked=mask(account.account), settings_snapshot=snapshot, idempotency_key=key, reserve_tx_id=tx.id)
    db.add(request)
    db.flush()
    for category, amount in calc["allocation"].items():
        db.add(CoinRedemptionItem(request_id=request_id, category=category, vc_amount=amount))
    audit.record(db, actor_id=user.id, action="withdrawal_requested", entity="redemption", entity_id=request_id, target_user_id=user.id, after={"vc": calc["vc_gross"], "status": status})
    notify.redemption(db, user.id, "PENDING")
    db.commit()
    return request


def my_requests(db: Session, user, page: int = 1, page_size: int = 20) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 100)
    where = CoinRedemptionRequest.user_id == user.id
    total = db.scalar(select(func.count()).select_from(CoinRedemptionRequest).where(where)) or 0
    rows = db.scalars(select(CoinRedemptionRequest).where(where).order_by(CoinRedemptionRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [view(r) for r in rows], "page": page, "page_size": page_size, "total": int(total)}


def own_request(db: Session, user, request_id) -> CoinRedemptionRequest:
    r = db.scalar(select(CoinRedemptionRequest).where(CoinRedemptionRequest.id == request_id, CoinRedemptionRequest.user_id == user.id))
    if r is None:
        raise _err(404, "REQUEST_NOT_FOUND")
    return r


# ---- status changes ------------------------------------------------------------------------------------------------------------------------------------------------------------


def _lock(db: Session, request_id) -> CoinRedemptionRequest:
    r = db.scalar(select(CoinRedemptionRequest).where(CoinRedemptionRequest.id == request_id).with_for_update())
    if r is None:
        raise _err(404, "REQUEST_NOT_FOUND")
    return r


def _set(db: Session, r: CoinRedemptionRequest, new: str, actor_id, reason: str | None, ip: str | None = None) -> None:
    previous = r.status
    r.status, r.status_reason = new, (reason or r.status_reason)
    if actor_id is not None and new != "PENDING":
        r.reviewed_by, r.reviewed_at = actor_id, datetime.now(timezone.utc)
    audit.record(db, actor_id=actor_id, action="withdrawal_status", entity="redemption", entity_id=r.id, target_user_id=r.user_id, before={"status": previous}, after={"status": new},
                 reason=reason, ip=ip)
    notify.redemption(db, r.user_id, new, reason if new in ("REJECTED", "CANCELLED") else None)


def _release(db: Session, r: CoinRedemptionRequest) -> None:
    ledger.lock_user_accounts(db, r.user_id)
    tx, _ = ledger.reverse(db, r.reserve_tx_id, reason="Cash-out request closed", idempotency_key=f"redeem-release:{r.id}", description_key="redemption_release", tx_type="REDEMPTION_RELEASE")
    r.release_tx_id = tx.id


def cancel(db: Session, user, request_id) -> CoinRedemptionRequest:
    own_request(db, user, request_id)
    r = _lock(db, request_id)
    if r.status not in ("PENDING", "UNDER_REVIEW", "APPROVED"):
        raise _err(409, "REQUEST_NOT_CANCELLABLE")
    _release(db, r)
    _set(db, r, "CANCELLED", user.id, "Cancelled by the student")
    db.commit()
    return r


def review(db: Session, admin, request_id, action: str, reason: str | None, ip: str | None = None) -> CoinRedemptionRequest:
    """start_review / approve / reject: super admin + the review permission. Rejecting needs a reason and releases the reserve."""
    settings.require_permission(db, admin, config.PERM_CASHOUT_REVIEW)
    if action not in TRANSITIONS:
        raise _err(422, "ACTION_INVALID")
    allowed_from, new = TRANSITIONS[action]
    if action == "reject" and (not reason or len(reason.strip()) < 5):
        raise _err(422, "REASON_REQUIRED")
    r = _lock(db, request_id)
    if r.status not in allowed_from:
        raise _err(409, "INVALID_TRANSITION")
    if action == "reject":
        _release(db, r)
    _set(db, r, new, admin.id, reason.strip() if reason else None, ip)
    db.commit()
    return r


def start_payout(db: Session, admin, request_id, ip: str | None = None) -> CoinRedemptionRequest:
    """APPROVED / FAILED -> PROCESSING. Needs open cash-out AND live payouts; one open attempt per request; the retry of a FAILED request is audited."""
    settings.require_permission(db, admin, config.PERM_CASHOUT_REVIEW)
    status = settings.cashout_status(db)
    if not status["open"]:
        raise _err(403, "CASHOUT_DISABLED")
    if not status["live_payout"]:
        raise _err(403, "LIVE_PAYOUT_DISABLED")
    r = _lock(db, request_id)
    if r.status not in ("APPROVED", "FAILED"):
        raise _err(409, "INVALID_TRANSITION")
    provider = payout.provider_for(r.payout_method)
    if provider is None:
        raise _err(409, "PAYOUT_PROVIDER_NOT_CONFIGURED")
    account = db.get(CoinPayoutAccount, r.payout_account_id) if r.payout_account_id else None
    if account is None:
        raise _err(409, "PAYOUT_ACCOUNT_INVALID")
    attempts = int(db.scalar(select(func.count()).select_from(CoinRedemptionPayout).where(CoinRedemptionPayout.request_id == r.id)) or 0)
    try:
        with db.begin_nested():
            attempt = CoinRedemptionPayout(request_id=r.id, attempt_no=attempts + 1, provider=provider.name, status="INITIATED", amount_uzs=r.uzs_net, initiated_by=admin.id)
            db.add(attempt)
            db.flush()
    except IntegrityError:
        raise _err(409, "PAYOUT_ALREADY_OPEN") from None
    try:
        result = provider.initiate(str(r.id), r.uzs_net, r.payout_method, account.account)
    except Exception as exc:  # noqa: BLE001  the reserve stays held, the attempt is closed as FAILED and can be retried
        attempt.status, attempt.detail = "FAILED", f"initiate failed: {type(exc).__name__}"
        _set(db, r, "FAILED", admin.id, "Payout could not be started", ip)
        db.commit()
        return r
    attempt.provider_reference = result.reference
    _set(db, r, "PROCESSING", admin.id, "Retry of a failed payout" if r.status == "FAILED" else None, ip)
    db.commit()
    return r


def _book_paid(db: Session, r: CoinRedemptionRequest) -> None:
    """Consume the reserve: REDEMPTION_FEE (fee VC -> FEES), REDEMPTION_PAID (net VC -> REDEEMED). Both balanced, both idempotent."""
    ledger.lock_user_accounts(db, r.user_id)
    snap = r.settings_snapshot or {}
    fee_alloc, net_alloc = snap.get("fee_allocation", {}), snap.get("net_allocation", {})
    if fee_alloc:
        ledger.post(db, tx_type="REDEMPTION_FEE", legs=[ledger.debit(config.RESERVED[c], a, r.user_id) for c, a in fee_alloc.items()] + [ledger.credit("FEES", sum(fee_alloc.values()))],
                    idempotency_key=f"redeem-fee:{r.id}", user_id=r.user_id, related_type="redemption_request", related_id=r.id, description_key="redemption_paid")
    tx, _ = ledger.post(db, tx_type="REDEMPTION_PAID", legs=[ledger.debit(config.RESERVED[c], a, r.user_id) for c, a in net_alloc.items()] + [ledger.credit("REDEEMED", sum(net_alloc.values()))],
                        idempotency_key=f"redeem-paid:{r.id}", user_id=r.user_id, related_type="redemption_request", related_id=r.id, description_key="redemption_paid",
                        meta={"uzs_net": str(r.uzs_net)})
    r.paid_tx_id, r.paid_at = tx.id, datetime.now(timezone.utc)


def confirm_manual(db: Session, admin, request_id, bank_reference: str, amount_uzs: str, reason: str, ip: str | None = None) -> CoinRedemptionRequest:
    """Manual reconciliation (manual provider only): the administrator paid outside the platform and records the bank reference and the EXACT amount. A mismatch, a reference used
    before or an unknown request is refused; this is not a 'mark as paid' button."""
    settings.require_permission(db, admin, config.PERM_CASHOUT_REVIEW)
    if not settings.cashout_status(db)["live_payout"]:
        raise _err(403, "LIVE_PAYOUT_DISABLED")
    bank_reference = (bank_reference or "").strip()
    if not 6 <= len(bank_reference) <= 120 or not reason or len(reason.strip()) < 5:
        raise _err(422, "CONFIRMATION_INPUT_INVALID")
    try:
        amount = Decimal(str(amount_uzs))
    except Exception:  # noqa: BLE001
        raise _err(422, "CONFIRMATION_INPUT_INVALID") from None
    r = _lock(db, request_id)
    if r.status != "PROCESSING":
        raise _err(409, "INVALID_TRANSITION")
    attempt = db.scalar(select(CoinRedemptionPayout).where(CoinRedemptionPayout.request_id == r.id, CoinRedemptionPayout.status == "INITIATED").with_for_update())
    provider = payout.PROVIDERS.get(attempt.provider) if attempt else None
    if attempt is None or provider is None or not provider.manual:
        raise _err(409, "NOT_A_MANUAL_PAYOUT")
    if amount != r.uzs_net:
        raise _err(422, "AMOUNT_MISMATCH")
    try:
        with db.begin_nested():
            attempt.provider_reference, attempt.status = bank_reference, "CONFIRMED"
            db.flush()
    except IntegrityError:
        raise _err(409, "REFERENCE_ALREADY_USED") from None
    _book_paid(db, r)
    r.payout_reference = bank_reference
    _set(db, r, "PAID", admin.id, reason.strip(), ip)
    db.commit()
    return r


def process_payout_event(db: Session, provider_name: str, headers, body: bytes, ip: str | None = None) -> dict:
    """Signed callback of an automated payout provider. Verified, matched to the open attempt, amount-checked, idempotent (a repeated callback changes nothing)."""
    provider = payout.PROVIDERS.get(provider_name)
    if provider is None or provider.manual:
        raise _err(404, "PAYOUT_PROVIDER_NOT_CONFIGURED")
    try:
        event = provider.parse_callback(headers, body)
    except payout.InvalidPayoutCallback:
        raise _err(401, "INVALID_CALLBACK") from None
    try:
        request_id = UUID(str(event.request_id))
    except ValueError:
        return {"ok": True, "result": "UNKNOWN_REQUEST"}
    r = db.scalar(select(CoinRedemptionRequest).where(CoinRedemptionRequest.id == request_id).with_for_update())
    if r is None:
        return {"ok": True, "result": "UNKNOWN_REQUEST"}
    if r.status in ("PAID", "REJECTED", "CANCELLED"):
        return {"ok": True, "result": "DUPLICATE"}
    attempt = db.scalar(select(CoinRedemptionPayout).where(CoinRedemptionPayout.request_id == r.id, CoinRedemptionPayout.provider == provider.name,
                                                           CoinRedemptionPayout.status == "INITIATED").with_for_update())
    if r.status != "PROCESSING" or attempt is None:
        return {"ok": True, "result": "IGNORED"}
    if event.status == payout.PAYOUT_PAID:
        if event.amount_uzs != r.uzs_net or not provider.verify(event.reference, r.uzs_net):
            return {"ok": True, "result": "MISMATCH"}
        attempt.provider_reference, attempt.status = event.reference, "CONFIRMED"
        _book_paid(db, r)
        r.payout_reference = event.reference
        _set(db, r, "PAID", None, "Confirmed by the payout provider", ip)
        db.commit()
        return {"ok": True, "result": "PAID"}
    attempt.status, attempt.detail = "FAILED", "provider reported failure"
    _set(db, r, "FAILED", None, "Payout failed at the provider", ip)
    db.commit()
    return {"ok": True, "result": "FAILED"}


def admin_list(db: Session, status: str | None = None, user_id=None, category: str | None = None, since: datetime | None = None, page: int = 1, page_size: int = 30) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 200)
    query = select(CoinRedemptionRequest)
    if status:
        query = query.where(CoinRedemptionRequest.status == status)
    if user_id:
        query = query.where(CoinRedemptionRequest.user_id == user_id)
    if since:
        query = query.where(CoinRedemptionRequest.created_at >= since)
    if category:
        query = query.where(CoinRedemptionRequest.id.in_(select(CoinRedemptionItem.request_id).where(CoinRedemptionItem.category == category)))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(CoinRedemptionRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [view(r, admin=True) for r in rows], "page": page, "page_size": page_size, "total": int(total)}


def admin_detail(db: Session, request_id) -> dict:
    r = db.get(CoinRedemptionRequest, request_id)
    if r is None:
        raise _err(404, "REQUEST_NOT_FOUND")
    items = db.scalars(select(CoinRedemptionItem).where(CoinRedemptionItem.request_id == r.id)).all()
    attempts = db.scalars(select(CoinRedemptionPayout).where(CoinRedemptionPayout.request_id == r.id).order_by(CoinRedemptionPayout.attempt_no)).all()
    wallet_row = wallet.get_or_create(db, r.user_id)
    account = db.get(CoinPayoutAccount, r.payout_account_id) if r.payout_account_id else None
    return {**view(r, admin=True), "items": [{"category": i.category, "vc_amount": int(i.vc_amount)} for i in items],
            "payouts": [{"attempt_no": a.attempt_no, "provider": a.provider, "reference": a.provider_reference, "status": a.status, "detail": a.detail,
                         "created_at": a.created_at} for a in attempts],
            "kyc_status": wallet_row.kyc_status, "account_verified": bool(account and account.verified), "account_holder": account.holder_name if account else None,
            "account_number": account.account if account else None}  # full number: super admin only (the router's dependency), never in lists or logs
