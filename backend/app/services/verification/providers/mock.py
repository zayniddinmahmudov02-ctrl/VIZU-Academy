"""Mock SMS provider for automated tests and local development. Messages go to the in-process `outbox` (never to a network); `mode` simulates
provider failures. No real SMS credit is ever used. Refused in production by providers.get_provider()."""

from app.services.verification.providers.base import SmsDeliveryError, SmsResult


class MockSmsProvider:
    name = "mock"
    outbox: list[tuple[str, str]] = []  # (phone, text), class level so tests can read what "was sent"
    mode = "ok"  # "ok" | "fail" | "timeout" | "auth"

    def configured(self) -> bool:
        return True

    def send(self, phone_e164: str, text: str) -> SmsResult:
        if self.mode == "timeout":
            raise SmsDeliveryError("PROVIDER_TIMEOUT")
        if self.mode == "auth":
            raise SmsDeliveryError("PROVIDER_AUTH")
        if self.mode == "fail":
            raise SmsDeliveryError("PROVIDER_REJECTED")
        MockSmsProvider.outbox.append((phone_e164, text))
        return SmsResult(reference=f"mock-{len(MockSmsProvider.outbox)}")

    @classmethod
    def reset(cls) -> None:
        cls.outbox = []
        cls.mode = "ok"
