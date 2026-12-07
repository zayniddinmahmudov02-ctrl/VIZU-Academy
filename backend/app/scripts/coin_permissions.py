"""High-risk VIZU Economy permissions (server console only - there is deliberately no HTTP endpoint that grants them).

    python -m app.scripts.coin_permissions list
    python -m app.scripts.coin_permissions plan  grant  --email <super admin e-mail> --permission ECONOMY_CASHOUT_ACTIVATE
    python -m app.scripts.coin_permissions apply grant  --email <...> --permission <...> --confirm <plan id> --reason "<why>"
    (the same with `revoke`)

Read-only by default: `plan` prints what would change and a plan id, `apply` needs that id and a written reason and writes one economy audit row. A permission can only be granted to an
active SUPER_ADMIN (the role alone never carries it). Permissions: ECONOMY_CASHOUT_ACTIVATE (turn cash-out / live payouts on, confirm readiness), ECONOMY_CASHOUT_REVIEW (review and pay
withdrawals), ECONOMY_WALLET_ADJUST (manual ledger corrections), ECONOMY_KYC_VERIFY (KYC and payout-account verification)."""

import argparse
import hashlib
import sys

from sqlalchemy import select

from app.core.security.roles import UserRole
from app.db.session import SessionLocal
from app.models.coin import CoinAdminPermission
from app.models.user import User
from app.services.coin import audit, config


def plan_id(action: str, user_id, permission: str) -> str:
    return hashlib.sha256(f"coin-permission:{action}:{user_id}:{permission}".encode()).hexdigest()[:12]


def _user(db, email: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise SystemExit("no such user")
    return user


def _check(db, action: str, email: str, permission: str):
    if permission not in config.PERMISSIONS:
        raise SystemExit(f"unknown permission; valid: {', '.join(config.PERMISSIONS)}")
    user = _user(db, email)
    if action == "grant" and (user.role != UserRole.SUPER_ADMIN or not user.is_active):
        raise SystemExit("only an active SUPER_ADMIN can hold an economy permission")
    row = db.scalar(select(CoinAdminPermission).where(CoinAdminPermission.user_id == user.id, CoinAdminPermission.permission == permission))
    if action == "grant" and row is not None:
        raise SystemExit("already granted")
    if action == "revoke" and row is None:
        raise SystemExit("not granted")
    return user, row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    for name in ("plan", "apply"):
        p = sub.add_parser(name)
        p.add_argument("action", choices=("grant", "revoke"))
        p.add_argument("--email", required=True)
        p.add_argument("--permission", required=True)
        if name == "apply":
            p.add_argument("--confirm", required=True)
            p.add_argument("--reason", required=True)
    args = parser.parse_args(argv)

    with SessionLocal() as db:
        if args.command == "list":
            rows = db.execute(select(CoinAdminPermission.permission, User.email).join(User, User.id == CoinAdminPermission.user_id).order_by(CoinAdminPermission.permission)).all()
            for permission, email in rows:
                print(f"{permission}\t{email}")
            print(f"{len(rows)} grant(s)")
            return 0
        user, row = _check(db, args.action, args.email, args.permission)
        pid = plan_id(args.action, user.id, args.permission)
        if args.command == "plan":
            print(f"PLAN {pid}: {args.action} {args.permission} for the user with e-mail {args.email} (nothing written)")
            return 0
        if args.confirm != pid:
            raise SystemExit("plan id does not match: run `plan` first")
        if len(args.reason.strip()) < 10:
            raise SystemExit("a written reason (10+ characters) is required")
        if args.action == "grant":
            db.add(CoinAdminPermission(user_id=user.id, permission=args.permission))
        else:
            db.delete(row)
        audit.record(db, actor_id=None, action=f"permission_{args.action}", entity="admin_permission", target_user_id=user.id, after={"permission": args.permission},
                     reason=args.reason.strip())
        db.commit()
        print(f"DONE {args.action} {args.permission} (audited)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
