"""Every API endpoint needs an auth dependency unless it is on the explicit,
reviewed allowlist below — a new endpoint without authentication fails
this test instead of silently shipping as public."""

import unittest

from fastapi.routing import APIRoute

from app.api.dependencies import auth as auth_deps
from app.main import app

AUTH_FUNCS = {
    getattr(auth_deps, name)
    for name in dir(auth_deps)
    if callable(getattr(auth_deps, name)) and (name.startswith("get_current") or name.startswith("require_"))
}

# Public by design (reviewed 2026-10-08). Paths relative to the router mount.
PUBLIC_ALLOWLIST = {
    ("GET", "/"),
    ("GET", "/health"),
    # Google Play data-deletion form of /delete-account (no login by design): rate limited per IP, stores a request only, never reveals whether an
    # account exists (tests/test_account_deletion.py, 2026-12-24)
    ("POST", "/account/deletion-request"),
    # authentication itself
    ("POST", "/auth/login"),
    ("POST", "/auth/register"),
    ("POST", "/auth/refresh"),
    ("POST", "/auth/logout"),
    ("POST", "/auth/telegram"),
    # sign-in through the bot: /link needs the shared secret header (none configured -> 404, wrong -> 403), /preview and /exchange need a
    # one-time code that only that Telegram user received (tests/test_telegram_bot_login.py, 2026-12-30)
    ("POST", "/auth/telegram-bot/link"),
    ("POST", "/auth/telegram-bot/preview"),
    ("POST", "/auth/telegram-bot/exchange"),
    # Telegram calls this itself: guarded by the shared webhook secret header (no secret configured -> 404, wrong -> 403)
    ("POST", "/telegram/verification-webhook"),
    # Play Mobile calls this itself (no documented authentication on their side): a secret path segment we chose decides, no secret configured or a wrong
    # one -> 404; only our own message ids are accepted (tests/test_playmobile_callback.py, 2026-12-11)
    ("POST", "/sms/playmobile/{secret}/status"),
    ("PUT", "/sms/playmobile/{secret}/status"),
    # public certificate verification (QR / link on the certificate)
    ("GET", "/certificates/verify/{verification_code}"),
    # tracking redirect opened by the browser (no Authorization header possible)
    ("GET", "/advertisements/{advertisement_id}/click"),
    # authorised by its own short-lived signed stream token
    ("GET", "/videos/{video_id}/stream"),
    # admin player in Media Management: its own admin-only preview token
    ("GET", "/admin/media-management/videos/{video_id}/stream"),
    # same signed stream token (a <track> element can't send a Bearer header)
    ("GET", "/videos/{video_id}/subtitles"),
    # VIZU LMS resource files: short-lived signed resource token issued by
    # GET /lms/lessons/{id} after the lesson access check
    ("GET", "/lms/resources/{resource_id}/file"),
    # Multilevel exam Hören audio: short-lived signed token issued with the exam paper, bound to one slot and user
    ("GET", "/multilevel-exam/audio/{content_id}"),
    ("GET", "/multilevel-exam/audio-shared/{kompetenz_id}"),
    # Medienwelt: cover / poster images (the only public files) and token-authorized streams (signed token from an
    # access-checked call, access rechecked per request: PAID files need a purchase)
    ("GET", "/medien/cover/{kind}/{item_id}"),
    ("GET", "/medien/stream/{kind}/{item_id}"),
    ("GET", "/medien/subtitles/{subtitle_id}"),
    ("GET", "/medien/subtitles/{subtitle_id}/cues"),
    ("GET", "/medien/rendition/{rendition_id}"),
    ("GET", "/medien/download/book/{book_id}"),
    # Battle: picture of the running round via an HMAC-signed, 90-second token (an <img> can't send a
    # Bearer header; the URL names no word), and admin-uploaded arena backgrounds (not secret)
    ("GET", "/battle/media/{token}"),
    ("GET", "/battle/themes/assets/{name}"),
    # Kreuzwortraetsel: admin-uploaded city backgrounds, background music and word audio (an <img>/<audio> can't send a Bearer header;
    # random 32-hex names looked up in the database, never a path; no answer or user data in them; reviewed 2026-12-07)
    ("GET", "/games/crossword/assets/background/{name}"),
    ("GET", "/games/crossword/assets/music/{name}"),
    ("GET", "/games/crossword/assets/word/{name}"),
    # Mobile app download page (public by design, no user data): latest Android release metadata,
    # the APK itself and the QR code of /download (reviewed 2026-11-05)
    ("GET", "/app/releases/latest"),
    ("GET", "/app/android/latest.apk"),
    ("GET", "/app/download-qr.svg"),
    # LiveKit server -> backend webhook: no user, accepted only with a valid LiveKit signature (body sha256 in a JWT signed with
    # LIVEKIT_API_SECRET), otherwise 401 (tests/test_video_rooms.py)
    ("POST", "/video-rooms/webhooks/livekit"),
    # payment provider -> backend callback: no user, accepted only with that provider's valid signature; no provider is configured today so
    # it answers 404 (tests/test_payment_webhooks.py, 2026-11-29)
    ("POST", "/vizu-pay/webhooks/{provider}"),
    # VIZU Coin: the same kind of signed server callbacks (VC purchase confirmation / payout confirmation). No provider is registered today, so both
    # answer 404; with one they accept only a valid signature (tests/test_coin_purchases.py, tests/test_coin_cashout.py, 2026-12-07)
    ("POST", "/coin/webhooks/{provider}"),
    ("POST", "/coin/payout-webhooks/{provider}"),
    # VIZU Coin Shop product pictures: random 32-hex names, re-encoded WebP, nothing personal (like the Medien covers; tests/test_wallet_economy.py)
    ("GET", "/coin-shop/image/{name}"),
    # catalogue metadata (titles / levels / covers) — content itself is gated
    ("GET", "/courses/"),
    ("GET", "/courses/{course_id}"),
    ("GET", "/modules"),
    ("GET", "/modules/{module_id}"),
    ("GET", "/books"),
    ("GET", "/languages/"),
    ("GET", "/languages/{language_id}"),
    ("GET", "/exam-providers"),
    ("GET", "/mock-exam/public/levels"),
    ("GET", "/mock-exam/public/providers"),
    ("GET", "/public/model-tests/{model_test_id}/assessment"),
    ("GET", "/public/statistics/about"),  # aggregate counts only, no personal data (services/about_statistics.py)
    ("GET", "/vizu-pay/offers"),
    ("GET", "/vizu-pay/plans"),
    ("GET", "/vizu-pay/action"),  # the price banner of a time-limited offer: price, deadline and server time only (tests/test_sale_action.py)
    ("GET", "/vizu-pay/payment-cards"),
}


def _guarded(dependant) -> bool:
    return any(d.call in AUTH_FUNCS or _guarded(d) for d in dependant.dependencies)


def _router_guarded(router) -> bool:
    return any(getattr(d, "dependency", None) in AUTH_FUNCS for d in (getattr(router, "dependencies", None) or []))


def _walk(routes, inherited=False):
    for route in routes:
        if isinstance(route, APIRoute):
            yield route, inherited
        elif type(route).__name__ == "_IncludedRouter":  # FastAPI >= 0.120
            yield from _walk(route.original_router.routes, inherited or _router_guarded(route.original_router))
        else:
            sub = getattr(route, "routes", None)
            if sub:
                yield from _walk(sub, inherited)


class TestRouteProtection(unittest.TestCase):
    def test_only_allowlisted_endpoints_are_public(self):
        public = set()
        for route, inherited in _walk(app.routes):
            if inherited or _guarded(route.dependant):
                continue
            for method in route.methods:
                public.add((method, route.path))
        self.assertEqual(public - PUBLIC_ALLOWLIST, set(), "endpoints without authentication")

    def test_unscoped_homework_and_quiz_reads_are_admin_only(self):
        targets = {("GET", "/homeworks"), ("GET", "/homeworks/{item_id}"), ("GET", "/quizzes"), ("GET", "/quizzes/{quiz_id}")}
        found = {}
        for route, _ in _walk(app.routes):
            for method in route.methods:
                if (method, route.path) in targets:
                    found[(method, route.path)] = any(d.call is auth_deps.require_admin_panel_access for d in route.dependant.dependencies)
        self.assertEqual(set(found), targets)
        self.assertTrue(all(found.values()), found)


if __name__ == "__main__":
    unittest.main()
