"""Eskiz.uz SMS adapter (notify.eskiz.uz).

NOT live-tested: no account or credit was available. Paths and fields were checked 2026-12-11 against the official Eskiz Postman collection
(documenter.getpostman.com/view/663428/RzfmES4z: login/send/status_by_id/get-limit match; tokens live 30 days; PATCH /api/auth/refresh exists
but a 401 re-login does the same job; documented status values NEW, ACCEPTED, PARTDELIVERED, DELIVERED, REJECTED, per part DELIVRD, UNDELIV,
EXPIRED, REJECTD, DELETED, ENROUTE, UNKNOWN; a not yet activated account may send ONLY the texts "This is test from Eskiz" / "Bu Eskiz dan test" /
"Это тест от Eskiz"; error bodies are not documented, so errors stay coarse codes). Still unverified until one authorised test account has
run each call (docs/VIZU_PHONE_VERIFICATION.md, "Activation checklist"):
  * POST /api/auth/login            form `email` + `password`                -> JSON `data.token`
  * POST /api/message/sms/send      Bearer token, form `mobile_phone` (digits only), `message`, `from` -> JSON `id`, `status`
  * GET  /api/message/sms/status_by_id/{id}   Bearer token                    -> JSON `data.status` (documented values unknown: mapped below)
  * GET  /api/user/get-limit        Bearer token (health check only)         -> JSON `data.balance`
Settings: SMS_BASE_URL (default https://notify.eskiz.uz), SMS_API_LOGIN, SMS_API_SECRET, SMS_SENDER_ID. Uzbek operators accept only messages
that match a template approved by Eskiz: SMS_OTP_TEMPLATE must be that text.

Nothing sensitive is logged: not the password, the token, the phone number or the message text. Failures become short codes
(PROVIDER_TIMEOUT / PROVIDER_AUTH / PROVIDER_REJECTED / PROVIDER_ERROR)."""

import threading

import requests

from app.core.config import settings
from app.core.logging.logger import logger
from app.services.verification.providers.base import SmsDeliveryError, SmsResult

_TIMEOUT = (5, 8)  # connect, read seconds


def map_delivery_status(raw: object) -> str:
    """Provider status text -> pending | delivered | failed | unknown. Order matters: "UNDELIV" contains "DELIV"."""
    text = str(raw or "").strip().lower()
    if not text:
        return "unknown"
    if any(w in text for w in ("undeliv", "reject", "expire", "delete", "fail", "error", "block")):
        return "failed"
    if "deliv" in text:
        return "delivered"
    if any(w in text for w in ("wait", "transmtd", "transmit", "accept", "pend", "sent", "process", "queue", "new", "enroute", "stored")):
        return "pending"
    return "unknown"


class EskizProvider:
    name = "eskiz"

    def __init__(self) -> None:
        self._token: str | None = None
        self._lock = threading.Lock()

    def _base(self) -> str:
        return (settings.SMS_BASE_URL or "https://notify.eskiz.uz").rstrip("/")

    def configured(self) -> bool:
        return bool(settings.SMS_API_LOGIN and settings.SMS_API_SECRET and settings.SMS_SENDER_ID)

    def delivery_reports(self) -> str:
        return "query"  # GET /api/message/sms/status_by_id/{id}

    def _login(self) -> str:
        try:
            response = requests.post(
                f"{self._base()}/api/auth/login", data={"email": settings.SMS_API_LOGIN, "password": settings.SMS_API_SECRET}, timeout=_TIMEOUT
            )
        except requests.Timeout:
            raise SmsDeliveryError("PROVIDER_TIMEOUT")
        except requests.RequestException:
            raise SmsDeliveryError("PROVIDER_ERROR")
        if response.status_code in (401, 403):
            raise SmsDeliveryError("PROVIDER_AUTH")
        if response.status_code != 200:
            raise SmsDeliveryError("PROVIDER_ERROR")
        try:
            token = response.json()["data"]["token"]
        except (ValueError, KeyError, TypeError):
            raise SmsDeliveryError("PROVIDER_ERROR")
        if not isinstance(token, str) or not token:
            raise SmsDeliveryError("PROVIDER_ERROR")
        return token

    def _token_value(self) -> str:
        with self._lock:
            token = self._token
        if token is None:
            token = self._login()
            with self._lock:
                self._token = token
        return token

    def _call(self, method: str, path: str, **kwargs) -> requests.Response:
        """Authenticated request; on 401 (token expired) log in once more and retry once. Network problems become SmsDeliveryError."""
        try:
            response = getattr(requests, method.lower())(
                f"{self._base()}{path}", headers={"Authorization": f"Bearer {self._token_value()}"}, timeout=_TIMEOUT, **kwargs
            )
            if response.status_code == 401:
                with self._lock:
                    self._token = None
                response = getattr(requests, method.lower())(
                    f"{self._base()}{path}", headers={"Authorization": f"Bearer {self._token_value()}"}, timeout=_TIMEOUT, **kwargs
                )
        except requests.Timeout:
            raise SmsDeliveryError("PROVIDER_TIMEOUT")
        except requests.RequestException:
            raise SmsDeliveryError("PROVIDER_ERROR")
        return response

    def send(self, phone_e164: str, text: str) -> SmsResult:
        response = self._call(
            "POST", "/api/message/sms/send", data={"mobile_phone": phone_e164.lstrip("+"), "message": text, "from": settings.SMS_SENDER_ID}
        )
        if response.status_code in (400, 422):
            raise SmsDeliveryError("PROVIDER_REJECTED")
        if response.status_code in (401, 403):
            raise SmsDeliveryError("PROVIDER_AUTH")
        if response.status_code != 200:
            logger.warning("eskiz send failed: http %s", response.status_code)
            raise SmsDeliveryError("PROVIDER_ERROR")
        try:
            reference = str(response.json().get("id") or "")[:100] or None
        except (ValueError, AttributeError):
            reference = None
        return SmsResult(reference=reference)

    def delivery_status(self, reference: str) -> str:
        if not reference or not str(reference).replace("-", "").isalnum():
            return "unknown"  # never put an unchecked string into a URL path
        response = self._call("GET", f"/api/message/sms/status_by_id/{reference}")
        if response.status_code in (401, 403):
            raise SmsDeliveryError("PROVIDER_AUTH")
        if response.status_code != 200:
            raise SmsDeliveryError("PROVIDER_ERROR")
        try:
            body = response.json()
            data = body.get("data")
            # official collection shows the fields (id, status, ...) directly; older wrappers nest them under `data`
            raw = data.get("status") if isinstance(data, dict) and data.get("status") else body.get("status")
        except (ValueError, AttributeError):
            return "unknown"
        return map_delivery_status(raw)

    def health(self) -> dict:
        """Login + account limit; sends nothing."""
        try:
            with self._lock:
                self._token = None  # a real login every time: the check must prove the credentials, not a cached token
            response = self._call("GET", "/api/user/get-limit")
        except SmsDeliveryError as exc:
            return {"ok": False, "error": exc.code, "balance": None}
        if response.status_code in (401, 403):
            return {"ok": False, "error": "PROVIDER_AUTH", "balance": None}
        if response.status_code != 200:
            return {"ok": False, "error": "PROVIDER_ERROR", "balance": None}
        balance = None
        try:
            data = response.json().get("data")
            raw = data.get("balance") if isinstance(data, dict) else None
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                balance = raw
        except (ValueError, AttributeError):
            pass
        return {"ok": True, "error": None, "balance": balance}
