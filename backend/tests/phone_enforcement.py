"""Test helper: switch mandatory phone verification on for one test (conftest.py turns it off for the session)."""

from contextlib import contextmanager

from app.core.config import settings


@contextmanager
def enforced(value: bool = True):
    previous = settings.PHONE_VERIFICATION_REQUIRED
    settings.PHONE_VERIFICATION_REQUIRED = value
    try:
        yield
    finally:
        settings.PHONE_VERIFICATION_REQUIRED = previous
