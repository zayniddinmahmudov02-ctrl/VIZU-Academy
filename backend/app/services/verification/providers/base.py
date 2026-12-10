"""The interface every SMS adapter implements."""

from dataclasses import dataclass
from typing import Protocol


class SmsDeliveryError(Exception):
    """The provider did not accept the message. `code` is a short UPPER_SNAKE reason (PROVIDER_TIMEOUT, PROVIDER_AUTH, PROVIDER_REJECTED,
    PROVIDER_ERROR, ...) that is stored on the challenge; it never contains the message text, the phone number or a credential."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SmsResult:
    reference: str | None = None  # provider message id, for delivery questions with the provider


class SmsProvider(Protocol):
    name: str

    def configured(self) -> bool: ...

    def send(self, phone_e164: str, text: str) -> SmsResult:
        """Send `text` to a "+<digits>" number or raise SmsDeliveryError. Must time out by itself (a few seconds)."""
        ...
