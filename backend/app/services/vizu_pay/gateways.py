"""Payment gateway abstraction for VIZU Pay.

Today only ManualGateway exists: the student uploads a payment screenshot
or PDF and a SUPER_ADMIN reviews it by hand. `SubscriptionOrder.gateway`
and `.gateway_reference` exist so a future automated gateway (Click, Payme,
Stripe) can slot in by implementing PaymentGateway below and registering
itself in GATEWAYS — no other part of the order flow needs to change.

An automated gateway is confirmed ONLY through its signed server callback:
POST /vizu-pay/webhooks/{name} -> parse_webhook (verifies the signature, then
returns a PaymentEvent) -> webhooks.process (amount / currency / order check,
idempotent, recorded in payment_transactions). The browser never reports a
payment as successful.

Do not add real Click/Payme/Stripe calls here until credentials and a real
merchant account exist; a stub that pretends to call an external API would
be worse than no integration at all.
"""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass

# what a verified provider callback can report
EVENT_PAID, EVENT_FAILED, EVENT_CANCELLED, EVENT_REFUNDED = "PAID", "FAILED", "CANCELLED", "REFUNDED"
EVENTS = (EVENT_PAID, EVENT_FAILED, EVENT_CANCELLED, EVENT_REFUNDED)


class InvalidWebhook(Exception):
    """Bad or missing signature, or a body the provider's format does not allow. Answered with one 401, never with details."""


@dataclass(frozen=True)
class PaymentEvent:
    """One verified provider message. `order_id` = our order id as the provider echoes it back; `amount` / `currency` = what the provider
    says it charged (compared with the order, never trusted on their own)."""

    order_id: str
    transaction_id: str
    status: str  # one of EVENTS
    amount: int
    currency: str


class PaymentGateway(ABC):
    """Contract a future automated gateway integration must satisfy."""

    name: str

    @abstractmethod
    def requires_manual_proof(self) -> bool:
        """Whether the student must upload proof for admin review (manual
        flow) vs. the gateway confirming payment itself (automated flow)."""

    @abstractmethod
    def verify(self, order) -> bool:
        """Return True if the order's payment is confirmed by this gateway.
        Manual gateway always defers to admin review (returns False here —
        confirmation happens via the admin approve action, not this call)."""

    def parse_webhook(self, headers: Mapping[str, str], body: bytes) -> PaymentEvent:
        """Automated gateways: check the signature with the provider's secret
        (from settings), then return the event; raise InvalidWebhook otherwise."""
        raise InvalidWebhook


class ManualGateway(PaymentGateway):
    name = "manual"

    def requires_manual_proof(self) -> bool:
        return True

    def verify(self, order) -> bool:
        return False


GATEWAYS: dict[str, PaymentGateway] = {
    "manual": ManualGateway(),
}


def get_gateway(name: str) -> PaymentGateway:
    return GATEWAYS.get(name, GATEWAYS["manual"])
