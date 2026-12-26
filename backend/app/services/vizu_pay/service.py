from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.exceptions import DomainError
from app.core.pagination import clamp_page_params, paginated_response
from app.core.security.roles import UserRole
from app.core.storage.protected_local import ProtectedPaymentProofStorage
from app.models.promo_code import (APPROVAL_ACTIVE, CATEGORY_COURSES, CATEGORY_MULTILEVEL, CATEGORY_PACKAGES, PromoCode)
from app.models.promo_code_redemption import PromoCodeRedemption
from app.models.promo_code_request import (KIND_CODE_APPROVAL, KIND_COURSE_REQUEST, REQUEST_APPROVED, REQUEST_PENDING, REQUEST_REJECTED,
                                           REQUEST_USED, PromoCodeRequest)
from app.models.course import Course
from app.models.subscription_order import SubscriptionOrder
from app.models.user import User

from app.services import achievements

from . import offers as offer_config
from . import plans as plan_config
from .access import owned_levels
from . import purchases
from .purchases import course_access_is_active

DISCOUNT_TYPES_AT_CHECKOUT = {"PERCENT", "FIXED", "SPECIAL_PRICE"}
DISCOUNT_TYPE_FREE_DAYS = "FREE_DAYS"
DISCOUNT_TYPE_FREE_ACCESS = "FREE_ACCESS"  # free course/package access, redeemed directly (no payment)
DIRECT_REDEEM_TYPES = {DISCOUNT_TYPE_FREE_DAYS, DISCOUNT_TYPE_FREE_ACCESS}
ALL_DISCOUNT_TYPES = DISCOUNT_TYPES_AT_CHECKOUT | DIRECT_REDEEM_TYPES

_PROOF_CONTENT_TYPE = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

ALLOWED_PROOF_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
MAX_PROOF_SIZE_BYTES = 10 * 1024 * 1024

MAX_OPEN_COURSE_REQUESTS = 3
MAX_REQUEST_MESSAGE = 1000

# Extension is client-supplied and trivially spoofable (rename a .exe to
# .png) — sniff the real file signature and cross-check it against the
# claimed extension before trusting either.
_EXTENSION_KIND = {
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".png": "png",
    ".webp": "webp",
    ".pdf": "pdf",
}


def _sniff_file_kind(contents: bytes) -> str | None:
    if contents.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if contents.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if contents[:4] == b"RIFF" and contents[8:12] == b"WEBP":
        return "webp"
    if contents.startswith(b"%PDF"):
        return "pdf"
    return None


class VizuPayError(DomainError):
    pass


def order_category(plan: str) -> str:
    """MULTILEVEL (Modelltest Premium), PACKAGES / COURSES (Angebote packages / single levels) or LEGACY (time-based Premium, promo days)."""
    if plan == offer_config.ML_PREMIUM_PLAN:
        return CATEGORY_MULTILEVEL
    if plan == offer_config.GA1_PLAN:
        return "GOETHE_A1"
    if plan == offer_config.GA2_PLAN:
        return "GOETHE_A2"
    if plan == offer_config.GB1_PLAN:
        return "GOETHE_B1"
    if plan == offer_config.TEACHER_COURSE_PLAN:
        return "TEACHER_COURSES"
    if offer_config.is_offer(plan):
        kind = (offer_config.offer(plan) or offer_config.OFFERS.get(plan) or {}).get("kind")
        return CATEGORY_PACKAGES if kind == offer_config.KIND_PACKAGE else CATEGORY_COURSES
    return "LEGACY"


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class VizuPayService:
    def __init__(self, db: Session):
        self.db = db
        # Receipts are never publicly reachable — a dedicated, isolated
        # storage root served only via the authenticated
        # GET /vizu-pay/orders/{id}/proof endpoint, same pattern as
        # protected Hören audio.
        self.proof_storage = ProtectedPaymentProofStorage()

    # ------------------------------------------------------------------
    # Plans
    # ------------------------------------------------------------------

    def list_plans(self) -> list[dict]:
        """Legacy shape kept for compatibility — now the purchasable
        Angebote offers (time-based plans are no longer sold)."""
        return [
            {
                "plan": offer["code"],
                "label": offer["label"],
                "days": 0,
                "price": offer["sale_price"],
                "currency": offer["currency"],
            }
            for offer in offer_config.list_offers()
            if offer_config.is_purchasable(offer["code"])
        ]

    def list_offers(self) -> list[dict]:
        return offer_config.list_offers()

    def list_payment_cards(self) -> list[dict]:
        return plan_config.PAYMENT_CARDS

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def _sweep_expired(self, user_id: UUID) -> None:
        now = _now()
        expired = (
            self.db.query(SubscriptionOrder)
            .filter(
                SubscriptionOrder.user_id == user_id,
                SubscriptionOrder.status == plan_config.STATUS_PENDING,
                SubscriptionOrder.expires_at.isnot(None),
                SubscriptionOrder.expires_at <= now,
            )
            .all()
        )
        for order in expired:
            order.status = plan_config.STATUS_EXPIRED
            achievements.on_order_status(self.db, order)  # a reserved medal reward becomes usable again
            self.release_promo_reservation(order)
            from app.services.coin import checkout as coin_checkout

            coin_checkout.give_back(self.db, order, "Buyurtma muddati tugadi")  # the VC paid on it return to the wallet
        if expired:
            self.db.commit()

    @staticmethod
    def counts_as_rejection():
        """A rejected request counts toward the MAX_REJECTIONS block — an approval an admin reversed later (previous_status APPROVED) does not:
        the student did nothing wrong, the admin corrected a payment."""
        return or_(SubscriptionOrder.previous_status.is_(None), SubscriptionOrder.previous_status != plan_config.STATUS_APPROVED)

    def get_rejection_count(self, user_id) -> int:
        return (
            self.db.query(SubscriptionOrder)
            .filter(SubscriptionOrder.user_id == user_id, SubscriptionOrder.status == plan_config.STATUS_REJECTED, self.counts_as_rejection())
            .count()
        )

    def is_user_blocked(self, user_id) -> bool:
        return self.get_rejection_count(user_id) >= plan_config.MAX_REJECTIONS

    def get_my_status(self, user: User) -> dict:
        self._sweep_expired(user.id)

        now = _now()
        is_premium = bool(user.premium_until and user.premium_until > now)

        # course checkout state only: a Multilevel Premium request has its own status (GET /vizu-pay/multilevel)
        has_pending_order = self._has_open_order(user)

        rejection_count = self.get_rejection_count(user.id)

        latest_rejected = (
            self.db.query(SubscriptionOrder)
            .filter(SubscriptionOrder.user_id == user.id, SubscriptionOrder.status == plan_config.STATUS_REJECTED,
                    SubscriptionOrder.plan.notin_(offer_config.ENTITLEMENT_PLANS))
            .order_by(SubscriptionOrder.reviewed_at.desc())
            .first()
        )

        return {
            "is_premium": is_premium,
            "premium_until": user.premium_until,
            "owned_levels": sorted(owned_levels(user)),
            "course_accesses": self._course_accesses(user, now),
            "has_pending_order": has_pending_order,
            "rejection_count": rejection_count,
            "is_blocked": rejection_count >= plan_config.MAX_REJECTIONS,
            "latest_rejection_reason": (
                latest_rejected.rejection_reason if latest_rejected and not has_pending_order else None
            ),
        }

    def _course_accesses(self, user: User, now: datetime) -> list[dict]:
        orders = (
            self.db.query(SubscriptionOrder)
            .filter(
                SubscriptionOrder.user_id == user.id,
                SubscriptionOrder.status == plan_config.STATUS_APPROVED,
                SubscriptionOrder.plan.in_(list(offer_config.offer_codes())),
            )
            .order_by(SubscriptionOrder.access_start_date.desc().nullslast())
            .all()
        )
        accesses = []
        for order in orders:
            active = course_access_is_active(order, now.replace(tzinfo=timezone.utc))
            end = order.access_end_date
            remaining = max(0, int((end - now.replace(tzinfo=timezone.utc)).total_seconds())) if active and end else 0
            accesses.append(
                {
                    "order_id": order.id,
                    "plan": order.plan,
                    "plan_label": plan_config.plan_label(order.plan),
                    "levels": order.included_levels or offer_config.offer_levels(order.plan),
                    "purchase_date": order.purchase_date,
                    "access_start_date": order.access_start_date,
                    "access_end_date": end,
                    "status": "ACTIVE" if active else "EXPIRED",
                    "remaining_seconds": remaining,
                }
            )
        return accesses

    # ------------------------------------------------------------------
    # Promo validation
    # ------------------------------------------------------------------

    def _find_promo(self, code: str) -> PromoCode | None:
        return (
            self.db.query(PromoCode)
            .filter(PromoCode.code == code.strip().upper())
            .first()
        )

    def _check_promo(self, promo: PromoCode | None, user: User, plan: str | None = None) -> str | None:
        """Returns an error message if the promo can't be applied, else None.
        Shared by checkout-discount validation and direct FREE_DAYS
        redemption. A code works only when a Super Admin approved it and it is
        ACTIVE (creating a code never activates it), only for its product
        category (a course code never opens the Multilevel Premium and vice
        versa), and a personal code only for its student."""
        if promo is None:
            return "Promo code not found."
        if promo.assigned_user_id is not None and str(promo.assigned_user_id) != str(user.id):
            return "Promo code not found."  # someone else's personal code looks like a missing one
        if not promo.is_active or promo.approval_status != APPROVAL_ACTIVE or promo.approved_at is None:
            return "PROMO_NOT_ACTIVE"
        if plan and not self.promo_category_fits(promo, plan):
            return "PROMO_WRONG_PRODUCT"
        now = _now()
        if promo.starts_at and promo.starts_at > now:
            return "Promo code is not active yet."
        if promo.expires_at and promo.expires_at <= now:
            return "Promo code has expired."
        if promo.max_uses is not None and promo.used_count >= promo.max_uses:
            return "Promo code usage limit reached."
        user_uses = (
            self.db.query(PromoCodeRedemption)
            .filter(PromoCodeRedemption.promo_code_id == promo.id, PromoCodeRedemption.user_id == user.id)
            .count()
        )
        if user_uses >= promo.max_uses_per_user:
            return "You have reached this promo code's per-user usage limit."
        if plan and plan != offer_config.ML_PREMIUM_PLAN and (promo.applicable_course_ids or promo.applicable_package_codes):
            if not self._promo_applies_to_plan(promo, plan):
                return "This promo code does not apply to the selected course or package."
        if plan and plan != offer_config.ML_PREMIUM_PLAN and promo.discount_type == "SPECIAL_PRICE":
            sale_price = offer_config.offer(plan)["sale_price"]
            if sale_price is None or promo.discount_value > sale_price:
                return "The promo's special price exceeds the current offer price."
        return None

    @staticmethod
    def promo_category_fits(promo: PromoCode, plan: str) -> bool:
        """MULTILEVEL codes only for the Multilevel Premium; COURSES codes only for single course levels; PACKAGES codes only for
        course packages."""
        category = promo.product_category or CATEGORY_COURSES
        if plan == offer_config.ML_PREMIUM_PLAN:
            return category == CATEGORY_MULTILEVEL
        if category == CATEGORY_MULTILEVEL or not offer_config.is_offer(plan):
            return False
        kind = (offer_config.offer(plan) or offer_config.OFFERS.get(plan) or {}).get("kind")
        return (category == CATEGORY_PACKAGES) == (kind == offer_config.KIND_PACKAGE)

    def _promo_applies_to_plan(self, promo: PromoCode, plan: str) -> bool:
        if not offer_config.is_offer(plan):
            return False
        offer = offer_config.offer(plan)
        if offer["kind"] == offer_config.KIND_PACKAGE:
            return plan in (promo.applicable_package_codes or [])
        level = offer_config.offer_levels(plan)[0]
        level_course_ids = {
            str(course_id)
            for (course_id,) in self.db.query(Course.id)
            .filter(
                Course.level == level,
                Course.is_active.is_(True),
            )
            .all()
        }
        selected_course_ids = set(promo.applicable_course_ids or [])
        return bool(level_course_ids) and level_course_ids.issubset(selected_course_ids)

    def validate_promo(self, code: str, user: User, plan: str | None = None) -> dict:
        """Checkout-time preview only — for FREE_DAYS codes (which grant
        Premium directly and never apply to a paid order) this always
        reports invalid with a message pointing at the redeem flow."""
        promo = self._find_promo(code)
        error = self._check_promo(promo, user, plan)
        if error:
            return {"valid": False, "discount_type": None, "discount_value": None, "message": error}
        if promo.discount_type in DIRECT_REDEEM_TYPES:
            return {
                "valid": False,
                "discount_type": promo.discount_type,
                "discount_value": promo.discount_value,
                "message": "This code grants access directly — use 'Enter promo code', not checkout.",
            }
        approval = self.approval_error(promo, user, plan)
        if approval:
            # needs (or waits for) an admin's approval: no discount yet
            return {"valid": False, "discount_type": promo.discount_type, "discount_value": promo.discount_value, "message": approval,
                    "requires_approval": True, "approval_status": approval}
        discount_amount = None
        final_amount = None
        if plan == offer_config.ML_PREMIUM_PLAN:
            from . import multilevel_premium

            base_amount = multilevel_premium.product(self.db)["price"]
            discount_amount = self._apply_discount(base_amount, promo)
            final_amount = max(base_amount - discount_amount, 0)
        elif plan and offer_config.is_offer(plan) and offer_config.is_purchasable(plan):
            base_amount = offer_config.offer(plan)["sale_price"]
            discount_amount = self._apply_discount(base_amount, promo)
            final_amount = max(base_amount - discount_amount, 0)
        return {
            "valid": True,
            "discount_type": promo.discount_type,
            "discount_value": promo.discount_value,
            "message": None,
            "discount_amount": discount_amount,
            "final_amount": final_amount,
            "requires_approval": bool(getattr(promo, "requires_approval", False)),
            "approval_status": "APPROVED" if getattr(promo, "requires_approval", False) else None,
        }

    def _apply_discount(self, base_amount: int, promo: PromoCode) -> int:
        if promo.discount_type == "PERCENT":
            return min(base_amount * promo.discount_value // 100, base_amount)
        if promo.discount_type == "SPECIAL_PRICE":
            if promo.discount_value > base_amount:
                raise VizuPayError("The promo's special price exceeds the current offer price.")
            return base_amount - promo.discount_value
        return min(promo.discount_value, base_amount)

    # ------------------------------------------------------------------
    # Promo codes that need an admin's approval (promo_codes.requires_approval)
    # ------------------------------------------------------------------

    def _approval_request(self, promo: PromoCode, user: User, plan: str, lock: bool = False) -> PromoCodeRequest | None:
        """The student's latest request for this code + package (open ones first)."""
        query = (self.db.query(PromoCodeRequest)
                 .filter(PromoCodeRequest.promo_code_id == promo.id, PromoCodeRequest.user_id == user.id, PromoCodeRequest.plan == plan)
                 .order_by(PromoCodeRequest.created_at.desc()))
        if lock:
            query = query.with_for_update()
        rows = query.all()
        return next((r for r in rows if r.status in (REQUEST_PENDING, REQUEST_APPROVED)), rows[0] if rows else None)

    def approval_error(self, promo: PromoCode, user: User, plan: str | None) -> str | None:
        """None when the discount may be applied; else PROMO_APPROVAL_REQUIRED / _PENDING / PROMO_REJECTED."""
        if not getattr(promo, "requires_approval", False):
            return None
        if not plan:
            return "PROMO_APPROVAL_REQUIRED"
        req = self._approval_request(promo, user, plan)
        if req is None or req.status == REQUEST_USED:
            return "PROMO_APPROVAL_REQUIRED"
        return {REQUEST_PENDING: "PROMO_APPROVAL_PENDING", REQUEST_REJECTED: "PROMO_REJECTED"}.get(req.status)

    def _serialize_request(self, req: PromoCodeRequest) -> dict:
        promo = req.promo_code
        now = _now()
        status = req.status
        if status in (REQUEST_PENDING, REQUEST_APPROVED) and promo is not None:
            if not promo.is_active:
                status = "DISABLED"
            elif promo.expires_at and promo.expires_at <= now:
                status = "EXPIRED"
        kind = req.kind or KIND_CODE_APPROVAL
        # a course request shows its code only once an admin approved it (the code was made for / attached to this student)
        code = promo.code if promo is not None and (kind == KIND_CODE_APPROVAL or req.status == REQUEST_APPROVED) else ""
        discount = None
        if promo is not None and kind == KIND_COURSE_REQUEST and req.status == REQUEST_APPROVED:
            discount = {"type": promo.discount_type, "value": promo.discount_value, "expires_at": promo.expires_at,
                        "used": promo.max_uses is not None and promo.used_count >= promo.max_uses}
        return {"id": str(req.id), "kind": kind, "code": code, "plan": req.plan, "plan_label": plan_config.plan_label(req.plan),
                "status": status, "reason": req.reason, "message": req.message, "discount": discount, "created_at": req.created_at,
                "reviewed_at": req.reviewed_at, "order_id": str(req.order_id) if req.order_id else None}

    def request_promo(self, user: User, code: str, plan: str, ip: str | None) -> dict:
        """Checkout: the student entered a code that needs approval -> a PENDING_APPROVAL request for this package
        (idempotent: an open request is returned as is). Codes without approval answer NOT_REQUIRED."""
        if not offer_config.is_offer(plan) or not offer_config.is_purchasable(plan):
            raise HTTPException(status_code=409, detail="OFFER_NOT_AVAILABLE")
        # serialize this student's requests (row lock until commit) — two clicks never make two requests
        self.db.query(User.id).filter(User.id == user.id).with_for_update().first()
        promo = self._find_promo(code)
        error = self._check_promo(promo, user, plan)
        if error:
            raise VizuPayError(error)
        if promo.discount_type in DIRECT_REDEEM_TYPES:
            raise VizuPayError("This code grants access directly — use 'Enter promo code', not checkout.")
        if not promo.requires_approval:
            return {"status": "NOT_REQUIRED", "code": promo.code, "plan": plan}
        req = self._approval_request(promo, user, plan)
        if req is not None and req.status in (REQUEST_PENDING, REQUEST_APPROVED, REQUEST_REJECTED):
            return self._serialize_request(req)
        req = PromoCodeRequest(promo_code_id=promo.id, user_id=user.id, plan=plan, status=REQUEST_PENDING)
        self.db.add(req)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            req = self._approval_request(promo, user, plan)
            return self._serialize_request(req)
        self.db.refresh(req)
        write_audit(self.db, actor_id=user.id, action="promo_approval_requested", target_user_id=user.id,
                    details=f"{promo.code} -> {plan}", ip_address=ip)
        return self._serialize_request(req)

    def create_course_request(self, user: User, plan: str, message: str | None, ip: str | None) -> dict:
        """"Promo so'rovi": the student asks for a promo for one course / package (one open request per package, at most
        MAX_OPEN_COURSE_REQUESTS open at a time). It only goes to the admin — nothing is bought, opened or discounted by it."""
        if not offer_config.is_offer(plan) or not offer_config.is_purchasable(plan):
            raise HTTPException(status_code=409, detail="OFFER_NOT_AVAILABLE")
        if set(offer_config.offer_levels(plan)) <= owned_levels(user):
            raise HTTPException(status_code=409, detail="OFFER_ALREADY_OWNED")
        text_ = (message or "").strip()
        if len(text_) > MAX_REQUEST_MESSAGE:
            raise HTTPException(status_code=422, detail="MESSAGE_TOO_LONG")
        self.db.query(User.id).filter(User.id == user.id).with_for_update().first()  # two clicks never make two requests
        open_rows = (self.db.query(PromoCodeRequest)
                     .filter(PromoCodeRequest.user_id == user.id, PromoCodeRequest.kind == KIND_COURSE_REQUEST,
                             PromoCodeRequest.status == REQUEST_PENDING).all())
        same = next((r for r in open_rows if r.plan == plan), None)
        if same is not None:
            self.db.commit()
            return self._serialize_request(same)
        if len(open_rows) >= MAX_OPEN_COURSE_REQUESTS:
            raise HTTPException(status_code=429, detail="PROMO_REQUEST_LIMIT")
        req = PromoCodeRequest(user_id=user.id, plan=plan, kind=KIND_COURSE_REQUEST, status=REQUEST_PENDING, message=text_ or None)
        self.db.add(req)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="PROMO_REQUEST_ALREADY_OPEN") from None
        self.db.refresh(req)
        write_audit(self.db, actor_id=user.id, action="promo_course_requested", target_user_id=user.id, details=plan, ip_address=ip)
        return self._serialize_request(req)

    def my_promo_requests(self, user: User) -> list[dict]:
        rows = (self.db.query(PromoCodeRequest).filter(PromoCodeRequest.user_id == user.id)
                .order_by(PromoCodeRequest.created_at.desc()).limit(50).all())
        return [self._serialize_request(r) for r in rows]

    def release_promo_reservation(self, order: SubscriptionOrder) -> None:
        # an approved request spent on this order becomes usable again (order rejected / expired / refunded)
        for req in self.db.query(PromoCodeRequest).filter(PromoCodeRequest.order_id == order.id, PromoCodeRequest.status == REQUEST_USED):
            req.status, req.order_id = REQUEST_APPROVED, None
        if not order.promo_code_id:
            return
        redemption = (
            self.db.query(PromoCodeRedemption)
            .filter(PromoCodeRedemption.order_id == order.id)
            .first()
        )
        if redemption is None:
            return
        promo = (
            self.db.query(PromoCode)
            .filter(PromoCode.id == order.promo_code_id)
            .with_for_update()
            .first()
        )
        self.db.delete(redemption)
        if promo and promo.used_count > 0:
            promo.used_count -= 1

    # ------------------------------------------------------------------
    # Promo — direct redemption (grants Premium, no payment)
    # ------------------------------------------------------------------

    def redeem_promo(self, code: str, user: User, ip: str | None) -> dict:
        """FREE_DAYS codes only. The promo row serializes limit checks."""
        promo = (
            self.db.query(PromoCode)
            .filter(PromoCode.code == code.strip().upper())
            .with_for_update()
            .first()
        )

        error = self._check_promo(promo, user)
        if error:
            raise VizuPayError(error)

        if promo.product_category == CATEGORY_MULTILEVEL:
            # a 100 % Multilevel code opens all Modelltests; a smaller discount belongs to the Multilevel checkout
            from . import multilevel_premium

            self.db.rollback()  # release the promo row lock: redeem() takes its own locks in a fixed order
            return multilevel_premium.redeem(self.db, user, code, ip)

        if promo.discount_type not in DIRECT_REDEEM_TYPES:
            raise VizuPayError("This code is a checkout discount — apply it at checkout instead.")

        if promo.discount_type == DISCOUNT_TYPE_FREE_ACCESS:
            return self._redeem_free_access(promo, user, ip)

        days = promo.discount_value
        now = _now()
        base = user.premium_until if (user.premium_until and user.premium_until > now) else now
        user.premium_until = base + timedelta(days=days)

        order_id = uuid4()
        order = SubscriptionOrder(
            id=order_id,
            user_id=user.id,
            plan=plan_config.PLAN_PROMO,
            duration_days=days,
            base_amount=0,
            discount_amount=0,
            final_amount=0,
            currency="UZS",
            payment_method=plan_config.PAYMENT_METHOD_PROMO,
            status=plan_config.STATUS_APPROVED,
            promo_code_id=promo.id,
            promo_code_snapshot=promo.code,
            gateway="promo",
            reviewed_at=now,
        )
        self.db.add(order)
        self.db.flush()

        promo.used_count += 1
        self.db.add(PromoCodeRedemption(promo_code_id=promo.id, user_id=user.id, order_id=order_id))

        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise VizuPayError("You have already used this promo code.")

        write_audit(
            self.db,
            actor_id=user.id,
            action="promo_redeemed",
            target_user_id=user.id,
            details=f"{promo.code} (+{days}d)",
            ip_address=ip,
        )

        return {"premium_until": user.premium_until, "days_granted": days}

    def _free_access_targets(self, promo: PromoCode, user: User) -> list[str]:
        """Offer codes this FREE_ACCESS promo unlocks for the user, resolved
        on the server from the promo's own scope (never from the client)."""
        plans = [code for code in (promo.applicable_package_codes or []) if offer_config.is_offer(code)]
        course_ids = list(promo.applicable_course_ids or [])
        levels = (
            {level for (level,) in self.db.query(Course.level).filter(Course.id.in_(course_ids), Course.is_active.is_(True)).all()}
            if course_ids
            else set()
        )
        level_offer = {
            cfg["levels"][0]: code
            for code, cfg in offer_config.effective()["offers"].items()
            if cfg["kind"] == offer_config.KIND_LEVEL
        }
        covered = {lv for code in plans for lv in offer_config.offer_levels(code)}
        plans += [level_offer[lv] for lv in sorted(levels) if lv in level_offer and lv not in covered]
        owned = owned_levels(user)
        return [code for code in plans if not set(offer_config.offer_levels(code)) <= owned]

    def _redeem_free_access(self, promo: PromoCode, user: User, ip: str | None) -> dict:
        """Grants course/package access through the normal order mechanism: an
        APPROVED zero-amount order (method PROMO, gateway "promo") whose access
        window comes from activate_course_access - the same fields lesson
        access reads. No payment record is faked; the order shows the base
        price, the full promo discount and final_amount 0."""
        if not (promo.applicable_course_ids or promo.applicable_package_codes):
            raise VizuPayError("This promo code has no course or package assigned.")
        targets = self._free_access_targets(promo, user)
        if not targets:
            raise VizuPayError("You already have access to everything this code unlocks.")
        for code in targets:
            if not all(offer_config.level_available(lv) for lv in offer_config.offer_levels(code)):
                raise VizuPayError("This course is not available yet.")

        now = _now()
        first_order_id = None
        for code in targets:
            cfg = offer_config.offer(code)
            base = cfg["sale_price"] or cfg["original_price"] or 0
            order = SubscriptionOrder(
                id=uuid4(),
                user_id=user.id,
                plan=code,
                duration_days=offer_config.duration_days(code),
                included_levels=offer_config.offer_levels(code),
                base_amount=base,
                discount_amount=base,
                promo_discount_amount=base,
                final_amount=0,
                currency="UZS",
                payment_method=plan_config.PAYMENT_METHOD_PROMO,
                status=plan_config.STATUS_APPROVED,
                promo_code_id=promo.id,
                promo_code_snapshot=promo.code,
                gateway="promo",
                reviewed_at=now,
            )
            purchases.activate_course_access(order, now.replace(tzinfo=timezone.utc))
            self.db.add(order)
            self.db.flush()
            first_order_id = first_order_id or order.id

        promo.used_count += 1
        # one redemption row per use of the code (unique on order_id): tied to the first order
        self.db.add(PromoCodeRedemption(promo_code_id=promo.id, user_id=user.id, order_id=first_order_id))
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise VizuPayError("You have already used this promo code.")

        write_audit(
            self.db,
            actor_id=user.id,
            action="promo_free_access_redeemed",
            target_user_id=user.id,
            details=f"{promo.code} -> {', '.join(targets)}",
            ip_address=ip,
        )
        return {"premium_until": user.premium_until, "days_granted": 0, "granted_offers": targets}

    # ------------------------------------------------------------------
    # Orders
    # ------------------------------------------------------------------

    def _build_proof_path(self, order_id: UUID, file: UploadFile, contents: bytes) -> tuple[str, str]:
        extension = Path(file.filename or "").suffix.lower()
        if extension not in ALLOWED_PROOF_EXTENSIONS:
            raise VizuPayError(f"Unsupported proof file type: {extension or 'unknown'}")

        claimed_kind = _EXTENSION_KIND[extension]
        actual_kind = _sniff_file_kind(contents)

        if actual_kind is None or actual_kind != claimed_kind:
            raise VizuPayError(
                "File content doesn't match its extension — upload a real screenshot or PDF."
            )

        proof_type = "pdf" if extension == ".pdf" else "image"
        filename = f"{order_id}_{uuid4().hex[:8]}{extension}"

        # No "payment-proofs/" prefix here — self.proof_storage's ROOT
        # (ProtectedPaymentProofStorage) already isolates this tree, so
        # the stored path is just the filename to avoid a redundant
        # payment-proofs/payment-proofs/ nesting on disk.
        return filename, proof_type

    def quote(self, user: User, plan: str, promo_code: str | None, vc_amount: int | None = None) -> dict:
        """What the checkout will charge — the SAME computation create_order
        uses (sale price in force, promo, medal reward). Read only; the
        order itself recomputes everything, nothing here is trusted later."""
        if not offer_config.is_offer(plan) or not offer_config.is_purchasable(plan):
            raise HTTPException(status_code=409, detail="OFFER_NOT_AVAILABLE")
        base_amount = offer_config.offer(plan)["sale_price"]
        promo_discount, promo_error = 0, None
        if promo_code:
            promo = self._find_promo(promo_code)
            promo_error = self._check_promo(promo, user, plan)
            if promo_error is None and promo.discount_type in DIRECT_REDEEM_TYPES:
                promo_error = "This code grants access directly — use 'Enter promo code', not checkout."
            if promo_error is None:
                promo_error = self.approval_error(promo, user, plan)  # not approved yet: no discount
            if promo_error is None:
                promo_discount = self._apply_discount(base_amount, promo)
        priced = achievements.quote(self.db, user.id, plan, base_amount, promo_discount)
        from app.services.coin import checkout as coin_checkout

        vc = coin_checkout.preview(self.db, user, priced["final_amount"], vc_amount)
        return {
            "plan": plan, "currency": "UZS", "original_price": offer_config.offer(plan)["original_price"],
            "base_amount": base_amount, "promo_discount": promo_discount, "promo_error": promo_error,
            "reward_discount": priced["reward_discount"], "reward_name": priced["reward_name"], "final_amount": priced["final_amount"],
            "vc": vc, "payable_amount": vc["payable_uzs"],
        }

    def _has_open_order(self, user: User) -> bool:
        """An open COURSE order (one at a time). A pending Multilevel Premium request does not block a course purchase and vice
        versa (multilevel_premium.pending_order)."""
        return (
            self.db.query(SubscriptionOrder)
            .filter(SubscriptionOrder.user_id == user.id, SubscriptionOrder.status == plan_config.STATUS_PENDING,
                    SubscriptionOrder.plan.notin_(offer_config.ENTITLEMENT_PLANS))
            .first()
            is not None
        )

    async def create_order(
        self,
        user: User,
        plan: str,
        payment_method: str,
        promo_code: str | None,
        proof_file: UploadFile,
        ip: str | None,
        vc_amount: int = 0,
    ) -> dict:
        if not offer_config.is_offer(plan):
            raise VizuPayError("Invalid plan.")
        if not offer_config.is_purchasable(plan):
            raise HTTPException(status_code=409, detail="OFFER_NOT_AVAILABLE")
        if payment_method not in plan_config.PAYMENT_METHODS:
            raise VizuPayError("Invalid payment method.")

        self._sweep_expired(user.id)

        if self.is_user_blocked(user.id):
            raise HTTPException(
                status_code=403,
                detail="PAYMENT_REQUEST_BLOCKED",
            )

        # serialize this user's checkouts (row lock until commit): a double
        # submit must not pass the open-order check twice -> two orders
        self.db.query(User.id).filter(User.id == user.id).with_for_update().first()

        if self._has_open_order(user):
            raise HTTPException(
                status_code=409,
                detail="PAYMENT_REQUEST_ALREADY_PENDING",
            )

        if set(offer_config.offer_levels(plan)) <= owned_levels(user):
            raise HTTPException(status_code=409, detail="OFFER_ALREADY_OWNED")

        contents = await proof_file.read()
        if len(contents) == 0:
            raise VizuPayError("Payment proof file is empty.")
        if len(contents) > MAX_PROOF_SIZE_BYTES:
            raise VizuPayError("Payment proof file is too large (max 10MB).")
        await proof_file.seek(0)

        # the price in force (admin settings over the code defaults) — never from the client
        base_amount = offer_config.offer(plan)["sale_price"]
        discount_amount = 0
        promo: PromoCode | None = None

        if promo_code:
            promo = (
                self.db.query(PromoCode)
                .filter(PromoCode.code == promo_code.strip().upper())
                .with_for_update()
                .first()
            )
            error = self._check_promo(promo, user, plan)
            if error:
                raise VizuPayError(error)
            if promo.discount_type in DIRECT_REDEEM_TYPES:
                raise VizuPayError("This code grants access directly — use 'Enter promo code', not checkout.")
            needs_approval = bool(getattr(promo, "requires_approval", False))
            if needs_approval:
                approved_request = self._approval_request(promo, user, plan, lock=True)
                if approved_request is None or approved_request.status != REQUEST_APPROVED:
                    raise HTTPException(status_code=409, detail=self.approval_error(promo, user, plan) or "PROMO_APPROVAL_REQUIRED")
            discount_amount = self._apply_discount(base_amount, promo)

        # medal reward (e.g. Starter: -5 000 on A1) — row-locked, one per order, only for its offers
        priced = achievements.quote(self.db, user.id, plan, base_amount, discount_amount, lock=True)
        reward, reward_discount = priced["reward"], priced["reward_discount"]
        final_amount = priced["final_amount"]

        order_id = uuid4()
        # VIZU Coin part payment: at most 50 % of what is due, validated and booked by the server (the browser only sends the wanted VC amount)
        from app.services.coin import checkout as coin_checkout

        vc_discount = coin_checkout.settle(self.db, user, order_id, final_amount, vc_amount, plan)
        final_amount -= vc_discount
        proof_path, proof_type = self._build_proof_path(order_id, proof_file, contents)

        await self.proof_storage.upload(proof_file, proof_path)

        order = SubscriptionOrder(
            id=order_id,
            user_id=user.id,
            plan=plan,
            # term and levels fixed now: later package edits never change what this order opens
            duration_days=offer_config.duration_days(plan),
            included_levels=offer_config.offer_levels(plan),
            base_amount=base_amount,
            discount_amount=discount_amount + reward_discount + vc_discount,
            promo_discount_amount=discount_amount,
            reward_discount_amount=reward_discount,
            vc_amount=coin_checkout.vc_of(vc_discount),
            vc_discount_amount=vc_discount,
            final_amount=final_amount,
            currency="UZS",
            payment_method=payment_method,
            status=plan_config.STATUS_PENDING,
            proof_url=proof_path,
            proof_type=proof_type,
            promo_code_id=promo.id if promo else None,
            promo_code_snapshot=promo.code if promo else None,
            gateway="manual",
            expires_at=_now() + timedelta(days=plan_config.ORDER_REVIEW_WINDOW_DAYS),
        )
        self.db.add(order)
        self.db.flush()

        if promo:
            promo.used_count += 1
            self.db.add(PromoCodeRedemption(promo_code_id=promo.id, user_id=user.id, order_id=order_id))
            if needs_approval:
                approved_request.status, approved_request.order_id = REQUEST_USED, order_id
        if reward is not None and reward_discount > 0:
            achievements.reserve(reward, order_id)

        self.db.commit()
        self.db.refresh(order)

        write_audit(
            self.db,
            actor_id=user.id,
            action="order_created",
            target_user_id=user.id,
            details=f"{plan} via {payment_method}, final={final_amount} UZS" + (f", VC {coin_checkout.vc_of(vc_discount)}" if vc_discount else "")
                    + (f", medal reward -{reward_discount} ({reward.achievement.key})" if reward is not None and reward_discount else ""),
            ip_address=ip,
        )

        return self.serialize_order(order)

    def cancel_order(self, user: User, order_id: str, ip: str | None) -> dict:
        """The student withdraws their own PENDING request (row-locked: an approval at the same moment wins or loses cleanly). Another
        student's order looks like a missing one."""
        from . import lifecycle

        try:
            oid = UUID(order_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="ORDER_NOT_FOUND") from None
        order = self.db.query(SubscriptionOrder).filter(SubscriptionOrder.id == oid).with_for_update().first()
        if order is None or order.user_id != user.id:
            raise HTTPException(status_code=404, detail="ORDER_NOT_FOUND")
        if order.status != plan_config.STATUS_PENDING:
            raise HTTPException(status_code=409, detail="ORDER_NOT_CANCELLABLE")
        lifecycle.close(self.db, order, plan_config.STATUS_CANCELLED, "Cancelled by the student", None)
        self.db.commit()
        write_audit(self.db, actor_id=user.id, action="order_cancelled", target_user_id=user.id, details=f"order={order.id}, plan={order.plan}",
                    ip_address=ip)
        self.db.refresh(order)
        return self.serialize_order(order)

    def serialize_order(self, order: SubscriptionOrder) -> dict:
        course = None
        if order.teacher_course_id:
            from app.models.teacher_market import TeacherCourse

            row = self.db.get(TeacherCourse, order.teacher_course_id)
            if row is not None:
                course = {"id": str(row.id), "title": row.title, "teacher_id": str(row.teacher_id)}
        return {
            "id": str(order.id),
            "plan": order.plan,
            "plan_label": plan_config.plan_label(order.plan) if course is None else f"{plan_config.plan_label(order.plan)}: {course['title']}",
            "teacher_course": course,
            "product_category": order_category(order.plan),
            "paid_at": order.paid_at,
            "no_receipt": bool(order.no_receipt),
            "student_note": order.student_note,
            "duration_days": order.duration_days,
            "base_amount": order.base_amount,
            "discount_amount": order.discount_amount,
            "reward_discount_amount": order.reward_discount_amount or 0,
            "vc_amount": order.vc_amount or 0,
            "vc_discount_amount": order.vc_discount_amount or 0,
            "final_amount": order.final_amount,
            "currency": order.currency,
            "payment_method": order.payment_method,
            "status": order.status,
            "has_proof": order.proof_url is not None,
            "proof_download_url": f"/api/v1/vizu-pay/orders/{order.id}/proof" if order.proof_url else None,
            "promo_code": order.promo_code_snapshot or (order.promo_code.code if order.promo_code else None),
            "rejection_reason": order.rejection_reason,
            "expires_at": order.expires_at,
            "reviewed_at": order.reviewed_at,
            "purchase_date": order.purchase_date,
            "access_start_date": order.access_start_date,
            "access_end_date": order.access_end_date,
            "created_at": order.created_at,
        }

    def get_order_proof(self, order_id: str, user: User) -> tuple[Path, str, str]:
        """Authorization: the order's own user, or staff. Returns
        (absolute file path, content type, download filename) for
        FileResponse — never a public URL."""
        order = self.db.get(SubscriptionOrder, UUID(order_id))
        if order is None or not order.proof_url:
            raise VizuPayError("No receipt for this order.")

        is_owner = order.user_id == user.id
        is_staff = user.role in UserRole.ADMIN_PANEL_ROLES
        if not is_owner and not is_staff:
            raise HTTPException(status_code=403, detail="Not authorized to view this receipt.")

        path = self.proof_storage.ROOT / order.proof_url
        extension = Path(order.proof_url).suffix.lower()
        content_type = _PROOF_CONTENT_TYPE.get(extension, "application/octet-stream")
        filename = f"receipt-{order.id}{extension}"

        return path, content_type, filename

    def get_my_orders(self, user: User, page: int = 1, page_size: int = 20) -> dict:
        self._sweep_expired(user.id)

        query = (
            self.db.query(SubscriptionOrder)
            .filter(SubscriptionOrder.user_id == user.id)
            .order_by(SubscriptionOrder.created_at.desc())
        )

        total = query.count()
        page, page_size = clamp_page_params(page, page_size)

        rows = query.offset((page - 1) * page_size).limit(page_size).all()

        return paginated_response([self.serialize_order(o) for o in rows], total, page, page_size)
