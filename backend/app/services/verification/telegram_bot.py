"""Telegram side of phone verification: Bot API client + the handler for webhook updates (api/telegram/verification_webhook.py).

Flow: the site gives the user a one-time deep link `https://t.me/<bot>?start=v_<token>`. The bot receives `/start v_<token>`, binds the
challenge to THAT Telegram account (once; a second account opening the same link is refused), and asks for the native "share contact"
button. The shared contact is accepted only if
  1. the message comes from a private chat with the sender (`chat.id == from.id`, not a bot),
  2. `contact.user_id == from.id` (Telegram sets it to the owner of the shared number; a forwarded / hand-picked contact of someone else
     has another id or none),
  3. the challenge is pending, unexpired and bound to this very Telegram account,
  4. the normalised contact number equals the number the user typed on the site.
A Telegram username or id alone proves nothing and is never used as proof. Wrong contacts count as failed attempts (5 per challenge).

This module never registers a webhook (no setWebhook call): the owner does that once, only for a bot that has no other consumer
(docs/VIZU_PHONE_VERIFICATION.md). The bot token is read from settings and never logged (a failed HTTP call logs only the exception class)."""

from typing import Protocol

import requests
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings as env
from app.core.logging.logger import logger
from app.models.user import User
from app.services.verification import challenges, otp
from app.services.verification import settings as vsettings
from app.services.verification import service as flows
from app.services.verification.phone import normalize_e164

BUTTON = "📱 Raqamni ulashish"
T_WELCOME = "Salom! Bu VIZU-DEUTSCH telefon tasdiqlash boti. Saytdagi «Telegram orqali tasdiqlash» tugmasi orqali keling."
T_ASK_CONTACT = "Telefon raqamingizni tasdiqlash uchun pastdagi tugma orqali o'z kontaktingizni ulashing."
T_BAD_LINK = "Havola yaroqsiz yoki muddati tugagan. Saytda qaytadan boshlang."
T_NO_CHALLENGE = "Avval saytdagi «Telegram orqali tasdiqlash» tugmasini bosing."
T_FOREIGN = "Faqat o'zingizning kontaktingizni ulashing (pastdagi tugma orqali)."
T_MISMATCH = "Bu raqam saytda kiritilgan raqamga mos kelmadi. Saytda kiritgan raqamingiz bilan bir xil bo'lishi kerak."
T_TOO_MANY = "Urinishlar soni tugadi. Saytda qaytadan boshlang."
T_TAKEN = "Bu raqam boshqa akkauntda allaqachon tasdiqlangan."
T_DONE = "Telefon raqami muvaffaqiyatli tasdiqlandi. Saytga qaytishingiz mumkin."


class TelegramApi(Protocol):
    def send_message(self, chat_id: int, text: str, reply_markup: dict | None = None) -> None: ...


class BotApi:
    """Minimal Bot API client (sendMessage only). Failures are swallowed: the verification state is already saved, and Telegram must get a
    200 for the webhook call regardless."""

    def send_message(self, chat_id: int, text: str, reply_markup: dict | None = None) -> None:
        token = vsettings.telegram_token()  # the dedicated verification bot when TELEGRAM_VERIFICATION_BOT_TOKEN is set
        if not token:
            return
        payload: dict = {"chat_id": chat_id, "text": text}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=(3, 5))
        except Exception as exc:  # the exception text can contain the URL, i.e. the token: log the class only
            logger.warning("telegram sendMessage failed: %s", type(exc).__name__)


def _contact_keyboard() -> dict:
    return {"keyboard": [[{"text": BUTTON, "request_contact": True}]], "resize_keyboard": True, "one_time_keyboard": True}


def _remove_keyboard() -> dict:
    return {"remove_keyboard": True}


def handle_update(db: Session, update: dict, api: TelegramApi) -> None:
    """Processes one webhook update. Never raises for bad input (a malformed update is ignored); the caller always answers 200."""
    message = update.get("message") if isinstance(update, dict) else None
    if not isinstance(message, dict):
        return
    sender, chat = message.get("from"), message.get("chat")
    if not isinstance(sender, dict) or not isinstance(chat, dict):
        return
    sender_id = sender.get("id")
    if not isinstance(sender_id, int) or sender.get("is_bot") or chat.get("type") != "private" or chat.get("id") != sender_id:
        return  # groups, channels, bots, forwarded service messages: never part of verification
    if isinstance(message.get("contact"), dict):
        _on_contact(db, sender_id, message["contact"], api)
        return
    text = message.get("text")
    if isinstance(text, str) and text.startswith("/start"):
        parts = text.split()
        param = parts[1] if len(parts) > 1 else ""
        if param.startswith(otp.TOKEN_PREFIX) and len(param) <= 64:
            _on_start(db, sender_id, param[len(otp.TOKEN_PREFIX):], api)
        else:
            api.send_message(sender_id, T_WELCOME)
        return
    api.send_message(sender_id, T_NO_CHALLENGE)


def _on_start(db: Session, sender_id: int, token: str, api: TelegramApi) -> None:
    challenge = challenges.by_token_hash(db, otp.hash_token(token), for_update=True)
    if challenge is None or challenge.status != "pending":
        db.rollback()
        api.send_message(sender_id, T_BAD_LINK)
        return
    if challenges.is_expired(challenge):
        challenge.status = "expired"
        db.commit()
        api.send_message(sender_id, T_BAD_LINK)
        return
    if challenge.telegram_user_id is not None and challenge.telegram_user_id != sender_id:
        db.rollback()  # the link was already opened by another Telegram account: no takeover by forwarding it
        api.send_message(sender_id, T_BAD_LINK)
        return
    challenge.telegram_user_id = sender_id
    db.commit()
    api.send_message(sender_id, T_ASK_CONTACT, _contact_keyboard())


def _fail_attempt(db: Session, challenge, reason: str) -> bool:
    """Counts a wrong contact; True when the challenge is used up."""
    challenge.attempts += 1
    exhausted = challenge.attempts >= flows.max_attempts(db)
    if exhausted:
        challenge.status = "failed"
        challenge.failure_reason = reason
    db.commit()
    return exhausted


def _on_contact(db: Session, sender_id: int, contact: dict, api: TelegramApi) -> None:
    challenge = challenges.pending_for_telegram_user(db, sender_id, for_update=True)
    if challenge is None:
        db.rollback()
        api.send_message(sender_id, T_NO_CHALLENGE, _remove_keyboard())
        return
    if challenges.is_expired(challenge):
        challenge.status = "expired"
        db.commit()
        api.send_message(sender_id, T_BAD_LINK, _remove_keyboard())
        return
    if contact.get("user_id") != sender_id:
        # somebody else's contact (forwarded, picked from the address book, or a bare vCard): never accepted
        exhausted = _fail_attempt(db, challenge, "FOREIGN_CONTACT")
        api.send_message(sender_id, T_TOO_MANY if exhausted else T_FOREIGN, _contact_keyboard() if not exhausted else _remove_keyboard())
        return
    if normalize_e164(str(contact.get("phone_number") or "")) != challenge.phone:
        exhausted = _fail_attempt(db, challenge, "PHONE_MISMATCH")
        api.send_message(sender_id, T_TOO_MANY if exhausted else T_MISMATCH, _contact_keyboard() if not exhausted else _remove_keyboard())
        return
    user = db.get(User, challenge.user_id)
    if user is None:
        db.rollback()
        return
    try:
        flows.complete(db, user, challenge, "telegram")
    except HTTPException:  # PHONE_ALREADY_VERIFIED: this proves possession, so telling the owner of the number is safe
        api.send_message(sender_id, T_TAKEN, _remove_keyboard())
        return
    api.send_message(sender_id, T_DONE, _remove_keyboard())

