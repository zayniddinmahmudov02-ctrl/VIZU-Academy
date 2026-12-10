"""Static guarantee behind "no role, module or future endpoint bypasses mandatory phone verification" (no database, no network).

Every route that resolves the signed-in user must do it through `get_current_user` (which enforces the verified phone) - directly or through a
`require_*` dependency - except the explicitly reviewed endpoints an unverified account needs. A new endpoint that resolves the user in some
other way, or a new use of `get_current_user_unverified_ok`, fails here until it is reviewed and listed."""

import unittest

from fastapi.routing import APIRoute

from app.api.dependencies import auth as auth_deps
from app.main import app

# Reviewed 2026-12-10: the only endpoints an unverified account may call (verification itself, reading its own profile, language).
UNVERIFIED_ALLOWLIST = {
    ("GET", "/users/me"),
    ("PUT", "/users/me/language"),
    ("POST", "/auth/phone-verification/start"),
    ("POST", "/auth/phone-verification/telegram/start"),
    ("POST", "/auth/phone-verification/sms/start"),
    ("POST", "/auth/phone-verification/verify"),
    ("POST", "/auth/phone-verification/resend"),
    ("GET", "/auth/phone-verification/status"),
}


def _calls(dependant):
    for dep in dependant.dependencies:
        yield dep.call
        yield from _calls(dep)


def _router_calls(router):
    return [getattr(d, "dependency", None) for d in (getattr(router, "dependencies", None) or [])]


def _walk(routes, inherited=()):
    for route in routes:
        if isinstance(route, APIRoute):
            yield route, inherited
        elif type(route).__name__ == "_IncludedRouter":  # FastAPI >= 0.120
            yield from _walk(route.original_router.routes, tuple(inherited) + tuple(_router_calls(route.original_router)))
        else:
            sub = getattr(route, "routes", None)
            if sub:
                yield from _walk(sub, inherited)


def _resolves_user(call) -> bool:
    """True for a dependency that returns the signed-in user (get_current_user*, the role gates)."""
    name = getattr(call, "__name__", "")
    return name.startswith("get_current_user") or name.startswith("require_")


class TestMandatoryVerificationCoversEveryRoute(unittest.TestCase):
    def test_every_user_resolving_route_is_gated_or_explicitly_allowed(self):
        unverified_ok, ungated = set(), []
        for route, inherited in _walk(app.routes):
            calls = list(_calls(route.dependant)) + list(inherited)
            if auth_deps.get_current_user_unverified_ok in calls:
                unverified_ok.update((m, route.path) for m in route.methods)
                continue
            user_deps = [c for c in calls if _resolves_user(c)]
            if not user_deps:
                continue  # public route (route_protection test covers the allowlist)
            # require_* gates are all built on get_current_user; get_current_user_optional is a public route that treats failures as anonymous
            if auth_deps.get_current_user in calls or auth_deps.get_current_user_optional in calls:
                continue
            if any(getattr(c, "__name__", "").startswith("require_") for c in user_deps):
                ungated.append((sorted(route.methods), route.path, [c.__name__ for c in user_deps]))
        self.assertEqual(unverified_ok - UNVERIFIED_ALLOWLIST, set(), "a route skips the phone verification gate without review")
        self.assertEqual(UNVERIFIED_ALLOWLIST - unverified_ok, set(), "stale allowlist entry")
        self.assertEqual(ungated, [], "a user-resolving dependency that does not go through get_current_user")

    def test_require_gates_are_built_on_the_enforcing_dependency(self):
        for name in ("require_super_admin", "require_admin_panel_access", "require_content_editor", "require_teacher_panel_access", "require_student_control"):
            gate = getattr(auth_deps, name)
            from fastapi.dependencies.utils import get_dependant

            dependant = get_dependant(path="/x", call=gate)
            self.assertIn(auth_deps.get_current_user, list(_calls(dependant)), name)
            self.assertNotIn(auth_deps.get_current_user_unverified_ok, list(_calls(dependant)), name)

    def test_no_application_code_resolves_users_behind_the_gates_back(self):
        """The gate lives in get_current_user; other modules must not call the private resolver or decode access tokens into users."""
        import pathlib
        import re

        root = pathlib.Path(__file__).resolve().parents[1] / "app"
        offenders = []
        for path in root.rglob("*.py"):
            text = path.read_text(encoding="utf-8-sig")
            if path.name == "auth.py" and path.parent.name == "dependencies":
                continue
            if re.search(r"\b_resolve_current_user\b", text) or ("Depends(get_current_user_unverified_ok)" in text and path.name not in ("phone_verification.py", "router.py")):
                offenders.append(str(path.relative_to(root)))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
