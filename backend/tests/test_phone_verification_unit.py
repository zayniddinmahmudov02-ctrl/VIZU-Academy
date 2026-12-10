"""Phone verification: pure units (no database, no network): E.164 normalisation, masking, OTP / token hashing, the SMS provider registry,
the mock provider and the Eskiz adapter against a mocked `requests`."""

import unittest
import uuid
from unittest.mock import MagicMock, patch

import requests

from app.core.config import settings
from app.services.verification import otp, providers
from app.services.verification.phone import mask_phone, normalize_e164
from app.services.verification.providers.base import SmsDeliveryError
from app.services.verification.providers.eskiz import EskizProvider
from app.services.verification.providers.mock import MockSmsProvider


class TestPhone(unittest.TestCase):
    def test_normalisation_to_e164(self):
        for raw in ("90 123 45 67", "+998 90 123-45-67", "998901234567", "(90) 123.45.67", "00998901234567", " +998901234567 "):
            self.assertEqual(normalize_e164(raw), "+998901234567", raw)

    def test_other_countries_keep_their_country_code(self):
        self.assertEqual(normalize_e164("+49 151 2345 6789"), "+4915123456789")

    def test_rejects_invalid_numbers(self):
        for raw in ("", None, "12", "abc", "+0123456789", "+998", "99890123456789012345", "+998 90 12x 45 67"):
            self.assertIsNone(normalize_e164(raw), raw)

    def test_masking_hides_the_middle(self):
        self.assertEqual(mask_phone("+998901234567"), "+998*******67")
        self.assertNotIn("0123", mask_phone("+998901234567"))
        self.assertEqual(mask_phone(None), "")


class TestOtp(unittest.TestCase):
    def test_otp_is_six_digits_and_varies(self):
        codes = {otp.generate_otp() for _ in range(200)}
        self.assertTrue(all(len(c) == 6 and c.isdigit() for c in codes))
        self.assertGreater(len(codes), 100)

    def test_hash_is_keyed_and_bound_to_challenge_and_phone(self):
        cid = uuid.uuid4()
        h = otp.hash_code(cid, "+998901234567", "123456")
        self.assertEqual(len(h), 64)
        self.assertNotIn("123456", h)
        self.assertTrue(otp.code_matches(h, cid, "+998901234567", "123456"))
        self.assertFalse(otp.code_matches(h, cid, "+998901234567", "123457"))
        self.assertFalse(otp.code_matches(h, uuid.uuid4(), "+998901234567", "123456"))  # not replayable on another challenge
        self.assertFalse(otp.code_matches(h, cid, "+998901234568", "123456"))  # nor for another number

    def test_malformed_codes_never_match(self):
        cid = uuid.uuid4()
        h = otp.hash_code(cid, "+998901234567", "123456")
        for bad in ("", "12345", "1234567", "12345a", "１２３４５６", None):
            self.assertFalse(otp.code_matches(h, cid, "+998901234567", bad), repr(bad))
        self.assertFalse(otp.code_matches(None, cid, "+998901234567", "123456"))

    def test_telegram_token_is_url_safe_and_fits_the_start_parameter(self):
        token = otp.new_telegram_token()
        self.assertLessEqual(len(otp.TOKEN_PREFIX + token), 64)
        self.assertRegex(token, r"^[A-Za-z0-9_-]+$")
        self.assertNotEqual(otp.hash_token(token), token)
        self.assertNotEqual(token, otp.new_telegram_token())


class TestProviderRegistry(unittest.TestCase):
    def tearDown(self):
        providers.reset_cache()
        MockSmsProvider.reset()

    def test_off_by_default(self):
        with patch.multiple(settings, SMS_PROVIDER=""):
            self.assertIsNone(providers.get_provider())

    def test_unknown_provider_is_off(self):
        with patch.multiple(settings, SMS_PROVIDER="nope"):
            self.assertIsNone(providers.get_provider())

    def test_mock_works_outside_production_only(self):
        with patch.multiple(settings, SMS_PROVIDER="mock", APP_ENV="test"):
            self.assertIsInstance(providers.get_provider(), MockSmsProvider)
        with patch.multiple(settings, SMS_PROVIDER="mock", APP_ENV="production"):
            self.assertIsNone(providers.get_provider())

    def test_eskiz_needs_credentials(self):
        with patch.multiple(settings, SMS_PROVIDER="eskiz", SMS_API_LOGIN="", SMS_API_SECRET="", SMS_SENDER_ID=""):
            self.assertIsNone(providers.get_provider())

    def test_mock_failure_modes(self):
        provider = MockSmsProvider()
        for mode, code in (("fail", "PROVIDER_REJECTED"), ("timeout", "PROVIDER_TIMEOUT"), ("auth", "PROVIDER_AUTH")):
            MockSmsProvider.mode = mode
            with self.assertRaises(SmsDeliveryError) as ctx:
                provider.send("+998901234567", "x")
            self.assertEqual(ctx.exception.code, code)
        MockSmsProvider.mode = "ok"
        self.assertEqual(provider.send("+998901234567", "hi").reference, "mock-1")
        self.assertEqual(MockSmsProvider.outbox, [("+998901234567", "hi")])


def _resp(status, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body if body is not None else {}
    return r


class TestEskizAdapter(unittest.TestCase):
    CFG = dict(SMS_PROVIDER="eskiz", SMS_API_LOGIN="login@example.org", SMS_API_SECRET="s3cret", SMS_SENDER_ID="4546", SMS_BASE_URL="https://sms.invalid")

    def _provider(self):
        return EskizProvider()

    def test_login_then_send_uses_digits_only_phone_and_bearer_token(self):
        with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post") as post:
            post.side_effect = [_resp(200, {"data": {"token": "T0KEN"}}), _resp(200, {"id": "m-1", "status": "waiting"})]
            result = self._provider().send("+998901234567", "kod 123456")
        self.assertEqual(result.reference, "m-1")
        login, send = post.call_args_list
        self.assertTrue(login.args[0].endswith("/api/auth/login"))
        self.assertTrue(send.args[0].endswith("/api/message/sms/send"))
        self.assertEqual(send.kwargs["headers"]["Authorization"], "Bearer T0KEN")
        self.assertEqual(send.kwargs["data"]["mobile_phone"], "998901234567")
        self.assertEqual(send.kwargs["data"]["from"], "4546")
        self.assertIn("timeout", send.kwargs)

    def test_expired_token_is_refreshed_once(self):
        with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post") as post:
            post.side_effect = [_resp(200, {"data": {"token": "A"}}), _resp(401), _resp(200, {"data": {"token": "B"}}), _resp(200, {"id": 7})]
            result = self._provider().send("+998901234567", "x")
        self.assertEqual(result.reference, "7")
        self.assertEqual(post.call_args_list[-1].kwargs["headers"]["Authorization"], "Bearer B")

    def test_timeout_maps_to_provider_timeout(self):
        with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post", side_effect=requests.Timeout()):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self._provider().send("+998901234567", "x")
        self.assertEqual(ctx.exception.code, "PROVIDER_TIMEOUT")

    def test_wrong_credentials_map_to_provider_auth(self):
        with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post", return_value=_resp(401)):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self._provider().send("+998901234567", "x")
        self.assertEqual(ctx.exception.code, "PROVIDER_AUTH")

    def test_rejected_and_server_errors(self):
        for status, code in ((422, "PROVIDER_REJECTED"), (500, "PROVIDER_ERROR")):
            with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post") as post:
                post.side_effect = [_resp(200, {"data": {"token": "T"}}), _resp(status)]
                with self.assertRaises(SmsDeliveryError) as ctx:
                    self._provider().send("+998901234567", "x")
            self.assertEqual(ctx.exception.code, code)

    def test_delivery_status_reads_top_level_and_nested_status(self):
        get_path = "app.services.verification.providers.eskiz.requests.get"
        for body, expected in (
            ({"id": 7, "status": "DELIVERED"}, "delivered"),
            ({"status": "success", "data": {"status": "UNDELIV"}}, "failed"),
            ({"status": "ENROUTE"}, "pending"),
            ({"status": "REJECTD"}, "failed"),
            ({"status": "DELIVRD"}, "delivered"),
            ({"status": "UNKNOWN"}, "unknown"),
        ):
            with patch.multiple(settings, **self.CFG), patch("app.services.verification.providers.eskiz.requests.post", return_value=_resp(200, {"data": {"token": "T"}})), patch(
                get_path, return_value=_resp(200, body)
            ):
                self.assertEqual(self._provider().delivery_status("abc-123"), expected, body)

    def test_provider_error_never_contains_the_phone_text_or_credentials(self):
        with patch.multiple(settings, **self.CFG), patch(
            "app.services.verification.providers.eskiz.requests.post", side_effect=requests.ConnectionError("boom +998901234567 s3cret")
        ):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self._provider().send("+998901234567", "kod 123456")
        self.assertEqual(str(ctx.exception), "PROVIDER_ERROR")


if __name__ == "__main__":
    unittest.main()
