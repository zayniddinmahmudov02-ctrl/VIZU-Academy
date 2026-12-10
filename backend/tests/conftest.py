"""pytest-wide setup.

Mandatory phone verification (services/verification/enforcement.py) is ON by default in the application, which makes every account without a
verified phone get 403 PHONE_VERIFICATION_REQUIRED. The ~2000 older tests create plain accounts and are not about verification, so the
switch is turned OFF for the whole test session; tests that check the enforcement turn it on with `tests.phone_enforcement.enforced()`."""

from app.core.config import settings

settings.PHONE_VERIFICATION_REQUIRED = False
