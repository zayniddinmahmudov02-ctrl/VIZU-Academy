"""In-app payment messages to the student (confirmation, failure, refund), uz / de like the other notifications. My Teacher courses send their
own approval / rejection messages (teacher_market.enrollments), so only their refund is announced here. Added inside the transaction that
changes the order; the caller commits."""

from sqlalchemy.orm import Session

from app.models.notification import TYPE_COURSE, Notification
from app.models.subscription_order import SubscriptionOrder

from . import offers as offer_config
from . import plans as plan_config

LINK = "/angebote"


def _product(order: SubscriptionOrder) -> str:
    return plan_config.plan_label(order.plan)


def _add(db: Session, order: SubscriptionOrder, title: str, message: str, link: str = LINK) -> None:
    db.add(Notification(user_id=order.user_id, type=TYPE_COURSE, title=title, message=message, link_path=link))


def paid(db: Session, order: SubscriptionOrder) -> None:
    if order.plan == offer_config.TEACHER_COURSE_PLAN:
        return
    link = ("/vorbereitung/multilevel" if order.plan == offer_config.ML_PREMIUM_PLAN
            else "/vorbereitung/goethe-a1" if order.plan == offer_config.GA1_PLAN
            else "/vorbereitung/goethe-a2" if order.plan == offer_config.GA2_PLAN
            else "/vorbereitung/goethe-b1" if order.plan == offer_config.GB1_PLAN else "/kurse")
    until = f" {order.access_end_date:%d.%m.%Y}" if order.access_end_date else ""
    _add(db, order, "To'lov tasdiqlandi / Zahlung bestätigt",
         f"«{_product(order)}» — {order.final_amount} {order.currency}. Kurs ochildi{(' ·' + until + ' gacha') if until else ''}. "
         f"/ Zugang freigeschaltet{(' bis' + until) if until else ''}.", link)


def failed(db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    if order.plan == offer_config.TEACHER_COURSE_PLAN:
        return
    _add(db, order, "To'lov amalga oshmadi / Zahlung nicht bestätigt",
         f"«{_product(order)}»: {reason or '—'}. Qayta urinib ko'ring. / Bitte erneut versuchen.")


def refunded(db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    _add(db, order, "To'lov qaytarildi / Zahlung erstattet", f"«{_product(order)}»: {reason or '—'}. Kurs yopildi. / Zugang beendet.")


def approval_rejected(db: Session, order: SubscriptionOrder, reason: str | None) -> None:
    """An admin rejected a payment that was approved before: access to this product ends (no bank refund is implied)."""
    _add(db, order, "To'lov rad etildi / Zahlung abgelehnt", f"«{_product(order)}»: {reason or '—'}. Kirish yopildi. / Zugang beendet.")


def revoked(db: Session, order: SubscriptionOrder, reason: str) -> None:
    _add(db, order, "Kursga kirish yopildi / Zugang beendet", f"«{_product(order)}»: {reason}")


def granted(db: Session, order: SubscriptionOrder) -> None:
    until = f"{order.access_end_date:%d.%m.%Y}" if order.access_end_date else ""
    _add(db, order, "Sizga kurs ochildi / Kurs freigeschaltet", f"«{_product(order)}» — {until} gacha / bis {until}.", "/kurse")
