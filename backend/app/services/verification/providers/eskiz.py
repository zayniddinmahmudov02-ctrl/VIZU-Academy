"""Eskiz.uz SMS adapter (notify.eskiz.uz).

NOT live-tested: no account or credit was available. It is written from the public request shapes used by the community SDKs
(POST /api/auth/login with `email` + `password` -> `data.token`; POST /api/message/sms/send with Bearer token and form fields
`mobile_phone` (digits only), `message`, `from`). The official documentation could not be opened while writing it, so verify the field
names, the sender ("from") and the approved message template with an authorised test account before enabling it
(docs/VIZU_PHONE_VERIFICATION.md). Settings: SMS_BASE_URL (default https://notify.eskiz.uz), SMS_API_LOGIN, SMS_API_SECRET, SMS_SENDER_ID.

Nothing sensitive is logged: not the password, the token, the phone number or the message text."""

import threading

import requests

from app.core.config import settings
from app.core.logging.logger import logger
from app.services.verification.providers.base import SmsDeliveryError, SmsResult

_TIMEOUT = (5, 8)  # connect, read seconds


class EskizProvider:
    name = "eskiz"

    def __init__(self) -> None:
        self._token: str | None = None
        self._lock = threading.Lock()

    def _base(self) -> str:
        return (settings.SMS_BASE_URL or "https://notify.eskiz.uz").rstrip("/")

    def configured(self) -> bool:
        return bool(settings.SMS_API_LOGIN and settings.SMS_API_SECRET and settings.SMS_SENDER_ID)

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

    def _post_sms(self, token: str, phone_e164: str, text: str) -> requests.Response:
        return requests.post(
            f"{self._base()}/api/message/sms/send",
            headers={"Authorization": f"Bearer {token}"},
            data={"mobile_phone": phone_e164.lstrip("+"), "message": text, "from": settings.SMS_SENDER_ID},
            timeout=_TIMEOUT,
        )

    def send(self, phone_e164: str, text: str) -> SmsResult:
        with self._lock:
            token = self._token
        if token is None:
            token = self._login()
            with self._lock:
                self._token = token
        try:
            response = self._post_sms(token, phone_e164, text)
            if response.status_code == 401:  # token expired: log in once more, then retry once
                token = self._login()
                with self._lock:
                    self._token = token
                response = self._post_sms(token, phone_e164, text)
        except requests.Timeout:
            raise SmsDeliveryError("PROVIDER_TIMEOUT")
        except requests.RequestException:
            raise SmsDeliveryError("PROVIDER_ERROR")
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
