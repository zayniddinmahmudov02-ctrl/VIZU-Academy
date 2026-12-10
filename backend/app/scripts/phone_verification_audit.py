"""Read-only audit before mandatory phone verification is switched on (PHONE_VERIFICATION_REQUIRED=true).

    python -m app.scripts.phone_verification_audit plan

Counts only, never a name, e-mail or phone number: how many accounts per role are verified, have no phone number, have a number that
cannot be normalised to E.164, share a number with another account (only ONE of them can ever verify it), or are phone-login accounts.
It changes nothing (no `apply` step exists on purpose: nobody's phone number is created, edited or deleted by a script; accounts without
a usable number enter one on /verify-phone, duplicates are settled by support or an audited admin override). Run it on the server before the
switch is turned on and keep the numbers with the activation notes."""

import argparse
import json
import sys
from collections import Counter

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.user import User
from app.services.verification import enforcement
from app.services.verification.phone import normalize_e164


def plan(db) -> dict:
    per_role: dict[str, Counter] = {}
    claimed: Counter = Counter()
    rows = db.execute(select(User.role, User.phone_number, User.login_phone, User.phone_verified_number, User.phone_verified_at, User.is_active)).all()
    for role, phone_number, login_phone, verified_number, verified_at, is_active in rows:
        key = str(getattr(role, "value", role))
        stats = per_role.setdefault(key, Counter())
        stats["accounts"] += 1
        stats["inactive"] += 0 if is_active else 1
        if verified_number and verified_at:
            stats["verified"] += 1
            continue
        stats["unverified"] += 1
        number = login_phone or phone_number
        if login_phone:
            stats["phone_login_accounts"] += 1
        if not number:
            stats["no_phone"] += 1
        elif normalize_e164(number) is None:
            stats["invalid_phone"] += 1
        else:
            claimed[normalize_e164(number)] += 1
    duplicated_numbers = sum(1 for n in claimed.values() if n > 1)
    accounts_sharing = sum(n for n in claimed.values() if n > 1)
    total = Counter()
    for stats in per_role.values():
        total.update(stats)
    return {
        "enforcement_switch": enforcement.enforcement_enabled(),
        "per_role": {role: dict(stats) for role, stats in sorted(per_role.items())},
        "total": dict(total),
        "unverified_numbers_shared_by_several_accounts": duplicated_numbers,
        "unverified_accounts_sharing_a_number": accounts_sharing,
        "note": "counts only; nothing was changed",
    }


def _mask(number: str) -> str:
    return number[:4] + "*" * max(len(number) - 6, 0) + number[-2:]


def duplicates(db) -> dict:
    """Numbers claimed by several accounts, for the ownership decision: masked number, short account refs (first 8 characters of the id),
    role, whether the number is the phone LOGIN of that account, creation / last login DATE. No names, e-mails or full numbers."""
    groups: dict[str, list] = {}
    for user in db.execute(select(User)).scalars():
        number = user.login_phone or user.phone_number
        e164 = normalize_e164(number) if number else None
        if e164:
            groups.setdefault(e164, []).append(user)
    report = []
    for e164, users in sorted(groups.items()):
        if len(users) < 2:
            continue
        report.append(
            {
                "number": _mask(e164),
                "verified_anywhere": any(u.phone_verified_number == e164 for u in users),
                "accounts": [
                    {
                        "ref": str(u.id)[:8],
                        "role": str(getattr(u.role, "value", u.role)),
                        "active": bool(u.is_active),
                        "is_phone_login": bool(u.login_phone),
                        "created": u.created_at.date().isoformat() if u.created_at else None,
                        "last_login": u.last_login_at.date().isoformat() if getattr(u, "last_login_at", None) else None,
                    }
                    for u in sorted(users, key=lambda x: x.created_at.isoformat() if x.created_at else "")
                ],
            }
        )
    return {"shared_numbers": report, "note": "masked report; nothing was changed, no account is merged or verified by a script"}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["plan", "duplicates"])
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        print(json.dumps(plan(db) if args.command == "plan" else duplicates(db), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
