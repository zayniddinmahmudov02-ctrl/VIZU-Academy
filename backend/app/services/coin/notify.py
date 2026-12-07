"""Student notifications of the economy. Written in the SAME transaction as the confirmed backend event (never from the browser): the caller only notifies when the ledger
reported `applied=True`, so a replayed request or a repeated provider message never notifies twice. Nothing here commits and a notification problem never blocks money."""

import logging

from sqlalchemy.orm import Session

from app.models.notification import TYPE_SYSTEM, Notification

logger = logging.getLogger(__name__)

WALLET_LINK = "/wallet"


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def user(db: Session, user_id, title: str, message: str, link_path: str | None = WALLET_LINK) -> None:
    try:
        with db.begin_nested():
            db.add(Notification(user_id=user_id, title=title[:255], message=message, type=TYPE_SYSTEM, link_path=link_path))
    except Exception:  # noqa: BLE001
        logger.exception("coin notification failed for user %s", user_id)


def reward(db: Session, user_id, amount: int, label: str) -> None:
    user(db, user_id, "VIZU Coin", f"+{_fmt(amount)} VC: {label}")


def purchased(db: Session, user_id, amount: int, bonus: int) -> None:
    extra = f" (+{_fmt(bonus)} VC bonus)" if bonus else ""
    user(db, user_id, "VIZU Coin xaridi muvaffaqiyatli", f"Hisobingizga {_fmt(amount)} VC qo'shildi{extra}.")


def purchase_failed(db: Session, user_id, package: str, reason: str | None = None) -> None:
    user(db, user_id, "VIZU Coin xaridi amalga oshmadi", f"«{package}» to'lovi tasdiqlanmadi." + (f" Sabab: {reason}" if reason else ""))


def shop_ok(db: Session, user_id, product: str, price: int) -> None:
    user(db, user_id, "VIZU Shop", f"«{product}» xarid qilindi (−{_fmt(price)} VC).", "/coin-shop")


def shop_failed(db: Session, user_id, product: str) -> None:
    user(db, user_id, "VIZU Shop", f"«{product}» yetkazib berilmadi. VC yechilmadi.", "/coin-shop")


def wallet_status(db: Session, user_id, status: str, reason: str | None) -> None:
    text = {"ACTIVE": "Hamyoningiz faol.", "RESTRICTED": "Hamyoningizga cheklov qo'yildi.", "FROZEN": "Hamyoningiz vaqtincha to'xtatildi.",
            "CLOSED": "Hamyoningiz yopildi."}.get(status, "Hamyon holati o'zgardi.")
    user(db, user_id, "VIZU Hamyon", text + (f" Sabab: {reason}" if reason else ""))


def redemption(db: Session, user_id, status: str, reason: str | None = None) -> None:
    text = {
        "PENDING": "Pul yechish so'rovingiz qabul qilindi.", "UNDER_REVIEW": "So'rovingiz ko'rib chiqilmoqda.", "APPROVED": "So'rovingiz tasdiqlandi.",
        "PROCESSING": "To'lov amalga oshirilmoqda.", "PAID": "Pul yechish amalga oshirildi.", "REJECTED": "So'rovingiz rad etildi. VC hisobingizga qaytarildi.",
        "CANCELLED": "So'rovingiz bekor qilindi. VC hisobingizga qaytarildi.", "FAILED": "To'lov amalga oshmadi. VC himoyada saqlanmoqda.",
    }.get(status, "So'rov holati o'zgardi.")
    user(db, user_id, "Pul yechish", text + (f" Sabab: {reason}" if reason else ""), "/wallet/withdraw")
