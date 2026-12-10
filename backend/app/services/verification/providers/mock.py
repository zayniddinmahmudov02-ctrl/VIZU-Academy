"""Mock SMS provider for automated tests and local development. Messages go to the in-process `outbox` (never to a network); `mode` simulates
provider failures. No real SMS credit is ever used. Refused in production by providers.get_provider()."""

from app.services.verification.providers.base import SmsDeliveryError, SmsResult


class MockSmsProvider:
    name = "mock"
    outbox: list[tuple[str, str]] = []  # (phone, text), class level so tests can read what "was sent"
    mode = "ok"  # "ok" | "fail" | "timeout" | "auth" | "ambiguous" (the message IS queued but the answer is lost, like a read timeout)
    delivery = "delivered"  # what delivery_status() reports: "pending" | "delivered" | "failed" | "unknown"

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
        if self.mode == "ambiguous":
            raise SmsDeliveryError("PROVIDER_TIMEOUT", ambiguous=True, reference=f"mock-{len(MockSmsProvider.outbox)}")
        return SmsResult(reference=f"mock-{len(MockSmsProvider.outbox)}")

    def delivery_reports(self) -> str:
        return "query"

    def delivery_status(self, reference: str) -> str:
        if self.mode in ("timeout", "auth"):
            raise SmsDeliveryError("PROVIDER_TIMEOUT" if self.mode == "timeout" else "PROVIDER_AUTH")
        return MockSmsProvider.delivery

    def health(self) -> dict:
        if self.mode in ("timeout", "auth", "fail"):
            return {"ok": False, "error": {"timeout": "PROVIDER_TIMEOUT", "auth": "PROVIDER_AUTH", "fail": "PROVIDER_ERROR"}[self.mode], "balance": None}
        return {"ok": True, "error": None, "balance": None}

    @classmethod
    def reset(cls) -> None:
        cls.outbox = []
        cls.mode = "ok"
        cls.delivery = "delivered"
