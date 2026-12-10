"""SMS provider registry. SMS_PROVIDER selects the adapter ("" = SMS off); nothing is hard-coded to one vendor: add an adapter module with a
class following `base.SmsProvider` and one line in `_BUILDERS`. "mock" exists for automated tests and local work only and is refused
when APP_ENV=production, so a misconfigured server can never silently "send" OTPs into a list."""

from app.core.config import settings
from app.services.verification.providers.base import SmsDeliveryError, SmsProvider, SmsResult  # noqa: F401
from app.services.verification.providers.eskiz import EskizProvider
from app.services.verification.providers.mock import MockSmsProvider
from app.services.verification.providers.playmobile import PlayMobileSMSProvider

_BUILDERS = {
    "playmobile": PlayMobileSMSProvider,
    "eskiz": EskizProvider,
    "mock": MockSmsProvider,
}

_cache: dict[str, SmsProvider] = {}


def selected() -> SmsProvider | None:
    """The adapter SMS_PROVIDER names, configured or not (the admin page uses it to say WHY a provider is not ready)."""
    name = (settings.SMS_PROVIDER or "").strip().lower()
    if not name or name not in _BUILDERS:
        return None
    if name == "mock" and settings.APP_ENV == "production":
        return None
    provider = _cache.get(name)
    if provider is None:
        provider = _BUILDERS[name]()
        _cache[name] = provider
    return provider


def get_provider() -> SmsProvider | None:
    provider = selected()
    return provider if provider is not None and provider.configured() else None


def reset_cache() -> None:
    _cache.clear()
