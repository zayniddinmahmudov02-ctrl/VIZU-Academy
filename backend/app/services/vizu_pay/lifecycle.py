"""The one place an order changes state and access follows it — used by the admin review (admin_service), the student's cancel
(service.cancel_order) and verified provider webhooks (webhooks.py). The caller holds the order row lock and commits.

* activate: PENDING -> APPROVED. Course / package orders open their levels (access.py reads APPROVED + the access window — that approved
  order IS the student's course enrollment), Multilevel Premium grants its entitlement, a My Teacher course activates the enrollment,
  legacy plans extend premium_until. Sends the student a confirmation.
* close: PENDING -> REJECTED / FAILED / CANCELLED: no access, the promo use and medal reward are free again, a teacher-course seat released.
* refund: APPROVED -> REFUNDED: access ends.
* reject_approved: APPROVED -> REJECTED (previous_status APPROVED): the same internal reversal, ends REJECTED. No bank refund."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.subscription_order import SubscriptionOrder
from app.models.user import User
from app.services import achievements

from . import notices
from . import offers as offer_config
from . import plans as plan_config
from . import purchases


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _coin(event: str, db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    """VIZU Coin follows a confirmed order: approved -> purchase reward (once per order), refunded -> the reward is taken back / a VC-paid order returns its VC. Never raises."""
    import logging

    try:
        with db.begin_nested():
            from app.services.coin import course_vc, hooks

            if event == "approved":
                hooks.order_approved(db, order)
            elif order.gateway == course_vc.GATEWAY:
                course_vc.refund_order(db, order, reason)
            else:
                hooks.order_refunded(db, order, reason)
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("coin follow-up of order %s (%s) failed", order.id, event)


def _vc_back(db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    """The VIZU Coin paid on this order return to the student's wallet (once). NOT swallowed like the reward follow-ups: if it fails the whole status change rolls back, so a student
    never loses VC for an order that no longer exists."""
    from app.services.coin import checkout

    checkout.give_back(db, order, reason)


def activate(db: Session, order: SubscriptionOrder, actor: User | None) -> None:
    now = _now()
    user = order.user
    if order.plan == offer_config.ML_PREMIUM_PLAN:
        from . import multilevel_premium

        multilevel_premium.grant_for_order(db, order, actor)  # all 10 Multilevel Modelltests, unlimited
    elif order.plan == offer_config.GA1_PLAN:
        from . import goethe_a1_product

        goethe_a1_product.grant_for_order(db, order, actor)  # Goethe A1 Modelltests 2-10, unlimited
    elif order.plan == offer_config.GA2_PLAN:
        from . import goethe_a2_product

        goethe_a2_product.grant_for_order(db, order, actor)  # Goethe A2 Modelltests 2-10, unlimited
    elif order.plan == offer_config.GB1_PLAN:
        from . import goethe_b1_product

        goethe_b1_product.grant_for_order(db, order, actor)  # Goethe B1 Modelltests 2-10, unlimited
    elif order.plan == offer_config.TEACHER_COURSE_PLAN:
        from app.services.teacher_market import enrollments

        enrollments.activate_for_order(db, order)  # the enrollment becomes ACTIVE, the student joins the course group
    elif offer_config.is_offer(order.plan):
        purchases.activate_course_access(order, now.replace(tzinfo=timezone.utc))
    else:
        base = user.premium_until if (user.premium_until and user.premium_until > now) else now
        user.premium_until = base + timedelta(days=order.duration_days)
    order.status = plan_config.STATUS_APPROVED
    order.reviewed_by_id = actor.id if actor else None
    order.reviewed_at = now
    achievements.on_order_status(db, order)  # a reserved medal reward is now used
    notices.paid(db, order)
    _coin("approved", db, order, None)


def close(db: Session, order: SubscriptionOrder, status: str, reason: str | None, actor: User | None) -> None:
    from .service import VizuPayService

    order.previous_status = order.status
    order.status = status
    order.rejection_reason = reason
    order.reviewed_by_id = actor.id if actor else None
    order.reviewed_at = _now()
    achievements.on_order_status(db, order)  # the medal reward becomes usable again
    if order.plan == offer_config.TEACHER_COURSE_PLAN:
        from app.services.teacher_market import enrollments

        enrollments.release_for_order(db, order, reason, cancelled=status == plan_config.STATUS_CANCELLED)
    if order.promo_code_id:
        VizuPayService(db).release_promo_reservation(order)
    _vc_back(db, order, reason)
    if status != plan_config.STATUS_CANCELLED:
        notices.failed(db, order, reason)


def refund(db: Session, order: SubscriptionOrder, actor: User | None, reason: str | None) -> None:
    _reverse_approval(db, order, actor, reason, plan_config.STATUS_REFUNDED)
    notices.refunded(db, order, reason)
    _coin("refunded", db, order, reason)


def reject_approved(db: Session, order: SubscriptionOrder, actor: User | None, reason: str) -> None:
    """APPROVED -> REJECTED (the admin finds the payment was wrong): the same internal reversal as a refund — only this order's access ends,
    learning progress stays, VIZU Coin paid on it return through the idempotent wallet ledger — but the order ends REJECTED with previous_status
    APPROVED. It does NOT refund any money at the bank / provider; that is a separate, manual step."""
    _reverse_approval(db, order, actor, reason, plan_config.STATUS_REJECTED)
    notices.approval_rejected(db, order, reason)
    _coin("refunded", db, order, reason)


def _reverse_approval(db: Session, order: SubscriptionOrder, actor: User | None, reason: str | None, new_status: str) -> None:
    from .service import VizuPayService

    user = order.user
    # Refunding an Angebote order revokes its levels automatically (the order is no longer APPROVED); the Multilevel Premium revokes its
    # entitlement; only legacy plans touch premium_until.
    if order.plan == offer_config.ML_PREMIUM_PLAN:
        from . import multilevel_premium

        multilevel_premium.revoke_for_order(db, order, actor, reason)
    elif order.plan == offer_config.GA1_PLAN:
        from . import goethe_a1_product

        goethe_a1_product.revoke_for_order(db, order, actor, reason)
    elif order.plan == offer_config.GA2_PLAN:
        from . import goethe_a2_product

        goethe_a2_product.revoke_for_order(db, order, actor, reason)
    elif order.plan == offer_config.GB1_PLAN:
        from . import goethe_b1_product

        goethe_b1_product.revoke_for_order(db, order, actor, reason)
    elif order.plan == offer_config.TEACHER_COURSE_PLAN:
        from app.services.teacher_market import enrollments

        enrollments.revoke_for_order(db, order)  # enrollment REFUNDED, the student leaves the course group
    elif user.premium_until and not offer_config.is_offer(order.plan):
        user.premium_until = max(_now(), user.premium_until - timedelta(days=order.duration_days))
    order.previous_status = order.status
    order.status = new_status
    order.rejection_reason = reason
    order.reviewed_by_id = actor.id if actor else None
    order.reviewed_at = _now()
    achievements.on_order_status(db, order)  # reversed purchase: the reward can be used again
    VizuPayService(db).release_promo_reservation(order)
    _vc_back(db, order, reason)
