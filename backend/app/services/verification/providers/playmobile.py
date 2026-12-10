"""Play Mobile SMS adapter (official HTTP API, wiki.playmobile.uz "Интеграция по HTTP"; read 2026-12-11).

Documented and used:
  * POST {PLAYMOBILE_BASE_URL}/broker-api/send, HTTP Basic (`Authorization: Basic base64(login:password)`), `Content-Type: application/json; charset=UTF-8`.
  * Body {"messages": [{"recipient": "998XXXXXXXXX", "message-id": "<unique, max 40>", "sms": {"originator": "<sender, max 11>", "ttl": <seconds>,
    "content": {"text": "<text>"}}}]}, plus an optional "template-id" (PLAYMOBILE_TEMPLATE_ID; only when Play Mobile asks for one).
  * Success: HTTP 200, body text `Request is received`. That means ACCEPTED, never delivered. Failure: HTTP 400 with JSON {"error_code", "error_description"}.
  * Delivery reports are PUSHED by Play Mobile to `<partner base url>/status` (api/auth/sms_callback.py); the wiki documents no polling endpoint.
NOT documented (so not assumed): rate limits, IP lists, the callback's method / authentication, template approval, a balance or credential-check endpoint.
Hence health() checks the configuration only (it cannot prove the credentials without sending) and the callback is protected by a secret in its URL.

Duplicate protection: every submission carries a fresh unguessable message-id, and the adapter NEVER retries after an uncertain outcome. The only retry is
one extra attempt when the connection provably never reached the server (connect timeout / refused / DNS), which cannot have produced a message.
An outcome that may have queued the SMS (read timeout, dropped connection, 5xx, a 200 whose body is not the documented one) is raised with
`ambiguous=True` and the submitted message-id, and the verification service keeps the challenge usable (services/verification/service.py).
Nothing sensitive is logged: not the password, the phone number or the message text; failures become short codes."""

import base64
import json
import re
import uuid

import requests

from app.core.config import settings
from app.core.logging.logger import logger
from app.services.verification.providers.base import SmsDeliveryError, SmsResult

_ORIGINATOR_RE = re.compile(r"^[\x21-\x7e]{1,11}$")  # printable ASCII without spaces, up to 11 characters (Cyrillic is not allowed by the provider)
_RECIPIENT_RE = re.compile(r"^998\d{9}$")
_ACCEPTED = "request is received"
MESSAGE_ID_PREFIX = "vz"  # + 32 hex = 34 characters (the provider allows 40)

# documented 400 error codes -> short codes stored on the challenge (everything else documented is a plain rejection)
_ERROR_CODES = {"100": "PROVIDER_ERROR", "102": "PROVIDER_ACCOUNT_LOCKED", "202": "PROVIDER_INVALID_RECIPIENT"}


def new_message_id() -> str:
    return MESSAGE_ID_PREFIX + uuid.uuid4().hex


def _never_reached(exc: BaseException) -> bool:
    """True when a requests ConnectionError is a failure BEFORE the request could be sent (refused / DNS / TLS handshake): safe to repeat."""
    if isinstance(exc, (requests.ConnectTimeout, requests.exceptions.SSLError)):
        return True
    names = set()
    node: object = exc
    for _ in range(6):
        names.add(type(node).__name__)
        arg = node.args[0] if getattr(node, "args", None) else None
        nxt = getattr(node, "reason", None) or (arg if isinstance(arg, BaseException) else None) or getattr(node, "__context__", None)
        if nxt is None or nxt is node:
            break
        node = nxt
    return bool(names & {"NewConnectionError", "NameResolutionError", "ConnectTimeoutError"})


class PlayMobileSMSProvider:
    name = "playmobile"
    delivery_state_note = "reports are pushed by Play Mobile (no query endpoint)"

    # ------------------------------------------------------------ configuration
    def _base(self) -> str:
        return (settings.PLAYMOBILE_BASE_URL or "").strip().rstrip("/")

    def readiness_error(self) -> str | None:
        """Why the adapter cannot be used (None = ready). Configuration only: nothing is sent."""
        if not settings.PLAYMOBILE_API_LOGIN or not settings.PLAYMOBILE_API_PASSWORD:
            return "NOT_CONFIGURED"
        originator = settings.PLAYMOBILE_ORIGINATOR or ""
        if not originator:
            return "ORIGINATOR_MISSING"
        if not _ORIGINATOR_RE.match(originator):
            return "ORIGINATOR_INVALID"
        if not self._base().lower().startswith("https://"):
            return "INSECURE_BASE_URL"
        if "{code}" not in (settings.SMS_OTP_TEMPLATE or ""):
            return "TEMPLATE_WITHOUT_CODE"
        return None

    def configured(self) -> bool:
        return self.readiness_error() is None

    def delivery_reports(self) -> str:
        return "callback" if settings.PLAYMOBILE_CALLBACK_SECRET else "unavailable"

    def delivery_status(self, reference: str) -> str:
        raise SmsDeliveryError("DELIVERY_QUERY_UNSUPPORTED")  # no documented status endpoint: results arrive through the callback only

    def health(self) -> dict:
        """Configuration readiness. Never sends a message and never calls the provider: the API has no credential-check or balance endpoint, and a
        trial request with wrong credentials could lock the account (error 102), so the first real send is the first real proof."""
        error = self.readiness_error()
        return {
            "ok": error is None,
            "error": error,
            "balance": None,
            "credentials_checked": False,
            "originator_configured": bool(settings.PLAYMOBILE_ORIGINATOR) and _ORIGINATOR_RE.match(settings.PLAYMOBILE_ORIGINATOR or "") is not None,
            "credentials_configured": bool(settings.PLAYMOBILE_API_LOGIN and settings.PLAYMOBILE_API_PASSWORD),
            "template_id_configured": bool(settings.PLAYMOBILE_TEMPLATE_ID),
            "delivery_reports": self.delivery_reports(),
        }

    # ------------------------------------------------------------ sending
    def _headers(self) -> dict:
        raw = f"{settings.PLAYMOBILE_API_LOGIN}:{settings.PLAYMOBILE_API_PASSWORD}".encode("utf-8")
        return {"Authorization": "Basic " + base64.b64encode(raw).decode("ascii"), "Content-Type": "application/json; charset=UTF-8", "Accept": "*/*"}

    def _body(self, recipient: str, text: str, message_id: str) -> bytes:
        message: dict = {
            "recipient": recipient,
            "message-id": message_id,
            "sms": {"originator": settings.PLAYMOBILE_ORIGINATOR, "ttl": int(settings.PLAYMOBILE_TTL), "content": {"text": text}},
        }
        if settings.PLAYMOBILE_TEMPLATE_ID:
            message["template-id"] = settings.PLAYMOBILE_TEMPLATE_ID
        return json.dumps({"messages": [message]}, ensure_ascii=False).encode("utf-8")

    def send(self, phone_e164: str, text: str) -> SmsResult:
        error = self.readiness_error()
        if error is not None:
            raise SmsDeliveryError("PROVIDER_NOT_CONFIGURED")
        recipient = (phone_e164 or "").lstrip("+")
        if not _RECIPIENT_RE.match(recipient):
            raise SmsDeliveryError("PROVIDER_INVALID_RECIPIENT")  # only Uzbek numbers (998 + 9 digits); nothing is sent
        timeout = max(int(settings.PLAYMOBILE_TIMEOUT or 15), 1)
        url = f"{self._base()}/broker-api/send"
        for attempt in (1, 2):
            message_id = new_message_id()  # a re-send needs a new id (the provider requires one per sent or re-sent message)
            try:
                response = requests.post(
                    url,
                    data=self._body(recipient, text, message_id),
                    headers=self._headers(),
                    timeout=(min(5, timeout), timeout),
                    allow_redirects=False,  # a redirect must never carry the Basic credentials elsewhere
                )
            except requests.ConnectTimeout:
                if attempt == 1:
                    continue
                raise SmsDeliveryError("PROVIDER_TIMEOUT")
            except requests.ReadTimeout:
                raise SmsDeliveryError("PROVIDER_TIMEOUT", ambiguous=True, reference=message_id)
            except requests.ConnectionError as exc:
                if _never_reached(exc):
                    if attempt == 1:
                        continue
                    raise SmsDeliveryError("PROVIDER_UNREACHABLE")
                raise SmsDeliveryError("PROVIDER_ERROR", ambiguous=True, reference=message_id)
            except requests.RequestException:
                raise SmsDeliveryError("PROVIDER_ERROR", ambiguous=True, reference=message_id)
            return self._result(response, message_id)
        raise SmsDeliveryError("PROVIDER_UNREACHABLE")  # unreachable: the loop returns or raises

    def _result(self, response: requests.Response, message_id: str) -> SmsResult:
        status = response.status_code
        if status == 200:
            body = (response.text or "").strip().lower()
            if _ACCEPTED in body:
                return SmsResult(reference=message_id)
            logger.warning("playmobile send: http 200 with an unexpected body")
            raise SmsDeliveryError("PROVIDER_UNEXPECTED_RESPONSE", ambiguous=True, reference=message_id)
        if status in (401, 403):
            raise SmsDeliveryError("PROVIDER_AUTH")
        if status == 429:
            raise SmsDeliveryError("PROVIDER_RATE_LIMITED")
        if status == 400:
            try:
                error_code = str(response.json().get("error_code") or "")[:10]
            except (ValueError, AttributeError):
                logger.warning("playmobile send: http 400 without a readable error body")
                raise SmsDeliveryError("PROVIDER_ERROR")
            logger.warning("playmobile send rejected: error_code=%s", error_code or "-")
            raise SmsDeliveryError(_ERROR_CODES.get(error_code, "PROVIDER_REJECTED"))
        if 500 <= status < 600:
            logger.warning("playmobile send: http %s", status)
            raise SmsDeliveryError("PROVIDER_ERROR", ambiguous=True, reference=message_id)
        logger.warning("playmobile send: http %s", status)
        raise SmsDeliveryError("PROVIDER_REJECTED")
