"""Backfill of the free Mock Modelltest rewards for students who finished a course before the rule existed (services/mock_rewards.py).

    python -m app.scripts.mock_rewards_backfill plan
    python -m app.scripts.mock_rewards_backfill apply --confirm <plan id> --reason "<why>"

`plan` is read-only: per ENABLED rule it counts the medal holders, those who already have the reward and those who are eligible (medal owned AND
the whole course completed), and prints the plan id. `apply` recomputes the plan, refuses when the id differs, then creates the missing rewards
idempotently (source BACKFILL, one event + audit entry each). Payments, orders and paid access are never touched. Production: only after the
owner approved the plan; take a backup first."""

import argparse
import json
import sys

from app.db.session import SessionLocal
from app.models.user import User
from app.services import mock_rewards


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan")
    apply = sub.add_parser("apply")
    apply.add_argument("--confirm", required=True, help="the plan id printed by `plan`")
    apply.add_argument("--reason", required=True)
    apply.add_argument("--actor-email", default=None, help="Super Admin recorded as the actor (default: no actor)")
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        if args.command == "plan":
            plan = mock_rewards.backfill_plan(db)
            print(json.dumps({k: v for k, v in plan.items() if k != "pairs"}, indent=2, default=str))
            return 0
        actor = db.query(User).filter(User.email == args.actor_email, User.role == "SUPER_ADMIN").first() if args.actor_email else None
        if args.actor_email and actor is None:
            print("actor not found / not a Super Admin", file=sys.stderr)
            return 2
        result = mock_rewards.backfill_apply(db, args.confirm, actor or _SystemActor(), args.reason)
        print(json.dumps(result, indent=2))
        return 0


class _SystemActor:
    """No acting user: the rows keep NULL as the actor (the audit entry says so)."""
    id = None


if __name__ == "__main__":
    raise SystemExit(main())
