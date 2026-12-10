"""Play Mobile adapter (services/verification/providers/playmobile.py) against mocked HTTP: no network, no real SMS, no credentials.
Covers authentication, endpoint, JSON body, recipient / sender handling, every documented answer, timeouts and the duplicate-message rules."""

import base64
import json
import re
import unittest
from unittest.mock import MagicMock, patch

import requests
from urllib3.exceptions import MaxRetryError, NewConnectionError

from app.core.config import settings
from app.services.verification import providers
from app.services.verification.providers.base import SmsDeliveryError
from app.services.verification.providers.eskiz import EskizProvider
from app.services.verification.providers.playmobile import MESSAGE_ID_PREFIX, PlayMobileSMSProvider

POST = "app.services.verification.providers.playmobile.requests.post"
CFG = dict(
    SMS_PROVIDER="playmobile",
    PLAYMOBILE_BASE_URL="https://send.smsxabar.uz",
    PLAYMOBILE_API_LOGIN="vizu-login",
    PLAYMOBILE_API_PASSWORD="pä55 word:1",
    PLAYMOBILE_ORIGINATOR="VIZU",
    PLAYMOBILE_TTL=300,
    PLAYMOBILE_TIMEOUT=15,
    PLAYMOBILE_TEMPLATE_ID="",
    PLAYMOBILE_CALLBACK_SECRET="",
)


def resp(status=200, text="Request is received", body=None):
    r = MagicMock()
    r.status_code = status
    r.text = text
    if body is None:
        r.json.side_effect = ValueError("no json")
    else:
        r.json.return_value = body
    return r


def sent_json(call):
    return json.loads(call.kwargs["data"].decode("utf-8"))


class PlayMobileCase(unittest.TestCase):
    def setUp(self):
        self._patch = patch.multiple(settings, **CFG)
        self._patch.start()
        providers.reset_cache()

    def tearDown(self):
        self._patch.stop()
        providers.reset_cache()

    def send(self, side_effect=None, return_value=None, phone="+998901234567", text="VIZU kod 123456"):
        with patch(POST) as post:
            if side_effect is not None:
                post.side_effect = side_effect
            else:
                post.return_value = return_value if return_value is not None else resp()
            try:
                return PlayMobileSMSProvider().send(phone, text), post
            except SmsDeliveryError as exc:
                exc.post = post
                raise


class TestRequestShape(PlayMobileCase):
    def test_basic_auth_header_is_utf8_login_colon_password(self):
        _, post = self.send()
        header = post.call_args.kwargs["headers"]["Authorization"]
        self.assertTrue(header.startswith("Basic "))
        self.assertEqual(base64.b64decode(header[6:]).decode("utf-8"), "vizu-login:pä55 word:1")
        self.assertNotIn("auth", post.call_args.kwargs)  # one mechanism only: the explicit header

    def test_endpoint_is_https_broker_api_send_and_never_follows_redirects(self):
        _, post = self.send()
        self.assertEqual(post.call_args.args[0], "https://send.smsxabar.uz/broker-api/send")
        self.assertIs(post.call_args.kwargs["allow_redirects"], False)
        self.assertEqual(post.call_args.kwargs["timeout"], (5, 15))

    def test_content_type_is_json_utf8_and_the_body_is_real_utf8(self):
        _, post = self.send(text="VIZU: Tasdiqlash kodingiz 654321. Oʻzbek")
        self.assertEqual(post.call_args.kwargs["headers"]["Content-Type"], "application/json; charset=UTF-8")
        raw = post.call_args.kwargs["data"]
        self.assertIsInstance(raw, bytes)
        self.assertIn("Oʻzbek".encode("utf-8"), raw)  # not \u escapes

    def test_json_structure_follows_the_documented_fields(self):
        result, post = self.send()
        body = sent_json(post.call_args)
        self.assertEqual(list(body), ["messages"])
        (message,) = body["messages"]
        self.assertEqual(set(message), {"recipient", "message-id", "sms"})
        self.assertEqual(message["sms"], {"originator": "VIZU", "ttl": 300, "content": {"text": "VIZU kod 123456"}})
        self.assertEqual(message["message-id"], result.reference)

    def test_recipient_has_no_plus_spaces_or_formatting(self):
        _, post = self.send(phone="+998 90-123 45 67".replace(" ", "").replace("-", ""))
        self.assertEqual(sent_json(post.call_args)["messages"][0]["recipient"], "998901234567")

    def test_originator_ttl_and_template_id_come_from_configuration(self):
        with patch.multiple(settings, PLAYMOBILE_ORIGINATOR="3700", PLAYMOBILE_TTL=120, PLAYMOBILE_TEMPLATE_ID="111"):
            _, post = self.send()
        message = sent_json(post.call_args)["messages"][0]
        self.assertEqual((message["sms"]["originator"], message["sms"]["ttl"], message["template-id"]), ("3700", 120, "111"))

    def test_no_template_id_is_sent_unless_configured(self):
        _, post = self.send()
        self.assertNotIn("template-id", sent_json(post.call_args)["messages"][0])

    def test_message_ids_are_unique_unguessable_and_within_40_characters(self):
        ids = set()
        for _ in range(50):
            result, _post = self.send()
            ids.add(result.reference)
            self.assertTrue(result.reference.startswith(MESSAGE_ID_PREFIX))
            self.assertLessEqual(len(result.reference), 40)
            self.assertRegex(result.reference, r"^[0-9a-z]+$")
        self.assertEqual(len(ids), 50)

    def test_timeout_setting_is_used(self):
        with patch.multiple(settings, PLAYMOBILE_TIMEOUT=3):
            _, post = self.send()
        self.assertEqual(post.call_args.kwargs["timeout"], (3, 3))


class TestAnswers(PlayMobileCase):
    def test_accepted_response_returns_the_submitted_message_id(self):
        result, post = self.send(return_value=resp(200, " Request is received \n"))
        self.assertEqual(result.reference, sent_json(post.call_args)["messages"][0]["message-id"])
        self.assertEqual(post.call_count, 1)

    def test_http_400_documented_error_codes(self):
        for code, expected in (("202", "PROVIDER_INVALID_RECIPIENT"), ("102", "PROVIDER_ACCOUNT_LOCKED"), ("100", "PROVIDER_ERROR"), ("401", "PROVIDER_REJECTED"),
                               ("407", "PROVIDER_REJECTED"), ("405", "PROVIDER_REJECTED"), (205, "PROVIDER_REJECTED")):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self.send(return_value=resp(400, '{"error_code":"x"}', {"error_code": code, "error_description": "irrelevant text"}))
            self.assertEqual(ctx.exception.code, expected, code)
            self.assertFalse(ctx.exception.ambiguous)  # a documented rejection is a known failure
            self.assertEqual(ctx.exception.post.call_count, 1)  # and is never retried

    def test_authentication_failure(self):
        for status in (401, 403):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self.send(return_value=resp(status))
            self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_AUTH", False))

    def test_account_lock_is_reported_without_provider_text(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(return_value=resp(400, "", {"error_code": "102", "error_description": "Account lock +998901234567"}))
        self.assertEqual(ctx.exception.code, "PROVIDER_ACCOUNT_LOCKED")
        self.assertNotIn("998901234567", str(ctx.exception))

    def test_invalid_recipient_is_refused_before_any_request(self):
        for bad in ("+79991234567", "+99890123456", "+9989012345678", "998901234567x", "", "+"):
            with patch(POST) as post:
                with self.assertRaises(SmsDeliveryError) as ctx:
                    PlayMobileSMSProvider().send(bad, "x")
            self.assertEqual(ctx.exception.code, "PROVIDER_INVALID_RECIPIENT", bad)
            post.assert_not_called()

    def test_malformed_error_body_is_a_plain_known_failure(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(return_value=resp(400, "<html>oops</html>"))  # json() raises
        self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_ERROR", False))
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(return_value=resp(400, "[]", ["not", "an", "object"]))
        self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_ERROR", False))

    def test_http_429_and_other_4xx_and_redirects(self):
        for status, code in ((429, "PROVIDER_RATE_LIMITED"), (404, "PROVIDER_REJECTED"), (302, "PROVIDER_REJECTED")):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self.send(return_value=resp(status))
            self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), (code, False), status)

    def test_server_error_is_ambiguous_and_not_retried(self):
        for status in (500, 502, 503, 504):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self.send(return_value=resp(status))
            self.assertTrue(ctx.exception.ambiguous, status)
            self.assertTrue(ctx.exception.reference.startswith(MESSAGE_ID_PREFIX))
            self.assertEqual(ctx.exception.post.call_count, 1)

    def test_http_200_with_an_unexpected_body_is_ambiguous(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(return_value=resp(200, "<html>maintenance</html>"))
        self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_UNEXPECTED_RESPONSE", True))


class TestNetworkOutcomes(PlayMobileCase):
    def test_read_timeout_is_ambiguous_carries_the_message_id_and_is_never_retried(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(side_effect=requests.ReadTimeout("slow"))
        exc = ctx.exception
        self.assertEqual((exc.code, exc.ambiguous), ("PROVIDER_TIMEOUT", True))
        self.assertEqual(exc.post.call_count, 1)  # the first SMS might already be queued: no second one
        self.assertEqual(exc.reference, sent_json(exc.post.call_args)["messages"][0]["message-id"])

    def test_dropped_connection_after_sending_is_ambiguous(self):
        for error in (requests.ConnectionError("Connection aborted.", ConnectionResetError()), requests.exceptions.ChunkedEncodingError("cut")):
            with self.assertRaises(SmsDeliveryError) as ctx:
                self.send(side_effect=error)
            self.assertTrue(ctx.exception.ambiguous)
            self.assertEqual(ctx.exception.post.call_count, 1)

    def test_connect_timeout_is_retried_once_with_a_new_message_id_then_fails_known(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(side_effect=requests.ConnectTimeout("no route"))
        self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_TIMEOUT", False))
        calls = ctx.exception.post.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertNotEqual(sent_json(calls[0])["messages"][0]["message-id"], sent_json(calls[1])["messages"][0]["message-id"])

    def test_connection_refused_is_retried_once_and_a_second_attempt_can_succeed(self):
        refused = requests.ConnectionError(MaxRetryError(None, "/broker-api/send", reason=NewConnectionError(None, "refused")))
        result, post = self.send(side_effect=[refused, resp()])
        self.assertEqual(post.call_count, 2)
        self.assertEqual(result.reference, sent_json(post.call_args)["messages"][0]["message-id"])

    def test_persistent_refusal_is_a_known_failure(self):
        refused = requests.ConnectionError(MaxRetryError(None, "/x", reason=NewConnectionError(None, "refused")))
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(side_effect=refused)
        self.assertEqual((ctx.exception.code, ctx.exception.ambiguous), ("PROVIDER_UNREACHABLE", False))
        self.assertEqual(ctx.exception.post.call_count, 2)

    def test_tls_failure_is_a_known_failure(self):
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(side_effect=requests.exceptions.SSLError("bad certificate"))
        self.assertFalse(ctx.exception.ambiguous)

    def test_errors_never_contain_the_phone_the_text_or_the_credentials(self):
        secret_error = requests.ConnectionError("failed for vizu-login:pä55 word:1 +998901234567 VIZU kod 123456")
        with self.assertRaises(SmsDeliveryError) as ctx:
            self.send(side_effect=secret_error)
        text = str(ctx.exception) + repr(ctx.exception.code) + str(ctx.exception.reference)
        for leak in ("vizu-login", "pä55", "998901234567", "123456"):
            self.assertNotIn(leak, text)


class TestReadiness(PlayMobileCase):
    def test_health_sends_nothing_and_exposes_no_secret(self):
        with patch(POST) as post, patch("requests.get") as get:
            health = PlayMobileSMSProvider().health()
        post.assert_not_called()
        get.assert_not_called()
        self.assertTrue(health["ok"])
        self.assertIs(health["credentials_checked"], False)
        self.assertTrue(health["credentials_configured"] and health["originator_configured"])
        text = json.dumps(health)
        for leak in ("vizu-login", "pä55", "VIZU\""):
            self.assertNotIn(leak, text)

    def test_every_missing_piece_is_named(self):
        cases = (
            (dict(PLAYMOBILE_API_LOGIN=""), "NOT_CONFIGURED"),
            (dict(PLAYMOBILE_API_PASSWORD=""), "NOT_CONFIGURED"),
            (dict(PLAYMOBILE_ORIGINATOR=""), "ORIGINATOR_MISSING"),
            (dict(PLAYMOBILE_ORIGINATOR="TOO-LONG-SENDER"), "ORIGINATOR_INVALID"),
            (dict(PLAYMOBILE_ORIGINATOR="Визу"), "ORIGINATOR_INVALID"),
            (dict(PLAYMOBILE_ORIGINATOR="has space"), "ORIGINATOR_INVALID"),
            (dict(PLAYMOBILE_BASE_URL="http://send.smsxabar.uz"), "INSECURE_BASE_URL"),
            (dict(SMS_OTP_TEMPLATE="no placeholder here"), "TEMPLATE_WITHOUT_CODE"),
        )
        for override, expected in cases:
            with patch.multiple(settings, **override):
                provider = PlayMobileSMSProvider()
                self.assertEqual(provider.readiness_error(), expected, override)
                self.assertFalse(provider.configured())
                self.assertEqual(provider.health()["error"], expected)
                self.assertIsNone(providers.get_provider())  # provider unavailable: the SMS channel is off
                with self.assertRaises(SmsDeliveryError) as ctx:
                    provider.send("+998901234567", "x")
                self.assertEqual(ctx.exception.code, "PROVIDER_NOT_CONFIGURED")

    def test_registry_selects_playmobile_and_keeps_eskiz(self):
        self.assertIsInstance(providers.get_provider(), PlayMobileSMSProvider)
        with patch.multiple(settings, SMS_PROVIDER="eskiz", SMS_API_LOGIN="a@b.c", SMS_API_SECRET="s", SMS_SENDER_ID="4546"):
            providers.reset_cache()
            self.assertIsInstance(providers.get_provider(), EskizProvider)

    def test_selected_returns_the_unready_adapter_so_the_admin_can_say_why(self):
        with patch.multiple(settings, PLAYMOBILE_API_PASSWORD=""):
            providers.reset_cache()
            self.assertIsNone(providers.get_provider())
            self.assertIsInstance(providers.selected(), PlayMobileSMSProvider)

    def test_delivery_report_capability(self):
        self.assertEqual(PlayMobileSMSProvider().delivery_reports(), "unavailable")  # no callback secret: status unavailable
        with patch.multiple(settings, PLAYMOBILE_CALLBACK_SECRET="s3"):
            self.assertEqual(PlayMobileSMSProvider().delivery_reports(), "callback")
        with self.assertRaises(SmsDeliveryError):
            PlayMobileSMSProvider().delivery_status("vz" + "0" * 32)  # no documented query endpoint

    def test_default_otp_template_fits_one_7bit_sms(self):
        template = settings.SMS_OTP_TEMPLATE
        self.assertIn("{code}", template)
        text = template.replace("{code}", "123456")
        self.assertTrue(text.isascii())
        self.assertRegex(text, r"^[A-Za-z0-9 .:,]+$")  # plain GSM-7 characters only: no Cyrillic, no quotes, no special letters
        self.assertLessEqual(len(text), 160)
        self.assertIn("VIZU Academy", text)
        self.assertIn("5 daqiqa", text)
        self.assertEqual(len(re.findall(r"\d{6}", text)), 1)


if __name__ == "__main__":
    unittest.main()
