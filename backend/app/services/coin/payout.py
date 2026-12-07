"""Payout provider abstraction for cash-out. NO real payout provider exists today and none is invented here.

* `ManualBankProvider` ("manual_bank"): the documented manual reconciliation process. Nothing is sent by the platform; once live payouts are enabled an administrator pays the
  student outside the system and records the bank reference + the exact UZS amount; the platform refuses a payout that does not match the request and a reference that was used before.
* `MockPayoutProvider`: for automated tests only (never registered in `PROVIDERS` by the application; tests register it temporarily). It talks to nothing.
* A real provider (bank / payout API) implements `PayoutProvider`, is added to `PROVIDERS` with its secret from settings, and confirms payouts through a signed callback
  (`parse_callback`) or `verify`. Until then every automated path answers PAYOUT_PROVIDER_NOT_CONFIGURED."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

PAYOUT_PAID, PAYOUT_FAILED = "PAID", "FAILED"


class InvalidPayoutCallback(Exception):
    """Bad signature or malformed body: answered with one 401, never with details."""


@dataclass(frozen=True)
class PayoutResult:
    reference: str | None  # the provider's own id (None until a human supplies it for the manual provider)
    status: str  # INITIATED


@dataclass(frozen=True)
class PayoutEvent:
    request_id: str
    reference: str
    status: str  # PAID | FAILED
    amount_uzs: Decimal


class PayoutProvider(ABC):
    name: str
    manual: bool = False

    @abstractmethod
    def initiate(self, request_id: str, amount_uzs: Decimal, method: str, account: str) -> PayoutResult:
        """Start the payout. Must be safe to call once per request (the platform guarantees one open attempt)."""

    def verify(self, reference: str, amount_uzs: Decimal) -> bool:
        """Ask the provider whether `reference` is a completed payout of exactly `amount_uzs`."""
        return False

    def parse_callback(self, headers: Mapping[str, str], body: bytes) -> PayoutEvent:
        raise InvalidPayoutCallback


class ManualBankProvider(PayoutProvider):
    name = "manual_bank"
    manual = True

    def initiate(self, request_id, amount_uzs, method, account) -> PayoutResult:
        return PayoutResult(reference=None, status="INITIATED")


class MockPayoutProvider(PayoutProvider):
    """Tests only. `paid` holds the references the 'provider' reports as completed."""

    name = "mock"

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.paid: dict[str, Decimal] = {}
        self.fail_next = False

    def initiate(self, request_id, amount_uzs, method, account) -> PayoutResult:
        self.calls.append((request_id, amount_uzs, method))
        if self.fail_next:
            self.fail_next = False
            raise RuntimeError("mock provider refused")
        reference = f"mock-{request_id}-{len(self.calls)}"
        self.paid[reference] = amount_uzs
        return PayoutResult(reference=reference, status="INITIATED")

    def verify(self, reference, amount_uzs) -> bool:
        return self.paid.get(reference) == amount_uzs


PROVIDERS: dict[str, PayoutProvider] = {"manual_bank": ManualBankProvider()}
DEFAULT_PROVIDER = "manual_bank"
PROVIDER_FOR_METHOD: dict[str, str] = {}  # payout method -> provider name (a method not listed uses DEFAULT_PROVIDER)


def provider_for(method: str) -> PayoutProvider | None:
    return PROVIDERS.get(PROVIDER_FOR_METHOD.get(method, DEFAULT_PROVIDER))
