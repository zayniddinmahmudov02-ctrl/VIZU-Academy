"""The interface every SMS adapter implements."""

from dataclasses import dataclass
from typing import Protocol

# Normalised delivery states an adapter may report for a sent message (anything the provider says that is not clear maps to "unknown").
DELIVERY_STATES = ("pending", "delivered", "failed", "unknown")


class SmsDeliveryError(Exception):
    """The provider did not accept the message. `code` is a short UPPER_SNAKE reason (PROVIDER_TIMEOUT, PROVIDER_AUTH, PROVIDER_REJECTED,
    PROVIDER_ERROR, ...) that is stored on the challenge; it never contains the message text, the phone number or a credential."""

    def __init__(self, code: str, ambiguous: bool = False, reference: str | None = None):
        super().__init__(code)
        self.code = code
        # ambiguous=True: the provider MAY already have accepted the message (read timeout, 5xx, dropped connection). The caller must then keep the
        # challenge usable and must not send again by itself; `reference` is the message id that was submitted (for delivery reports).
        self.ambiguous = ambiguous
        self.reference = reference


@dataclass(frozen=True)
class SmsResult:
    reference: str | None = None  # provider message id, for delivery questions with the provider


class SmsProvider(Protocol):
    name: str

    def configured(self) -> bool: ...

    def send(self, phone_e164: str, text: str) -> SmsResult:
        """Send `text` to a "+<digits>" number or raise SmsDeliveryError. Must time out by itself (a few seconds)."""
        ...

    def delivery_status(self, reference: str) -> str:
        """One of DELIVERY_STATES for a message id returned by send(); raises SmsDeliveryError when the provider cannot be asked.
        Only adapters whose `delivery_reports()` is "query" are asked; "callback" providers push their reports to api/auth/sms_callback.py."""
        ...

    def delivery_reports(self) -> str:
        """How delivery results reach us: "query" (we ask the provider), "callback" (the provider pushes, and it is set up) or "unavailable"."""
        ...

    def health(self) -> dict:
        """Read-only provider check that sends NO message: {"ok": bool, "error": code | None, "balance": number | None}. Never raises."""
        ...
