"""Create the five A1 VIZU Dialog topics (services/dialog/content) in the database.

    python -m app.scripts.dialog_seed plan
    python -m app.scripts.dialog_seed apply --confirm <plan id> [--draft]

CREATE-ONLY and idempotent: a topic whose slug already exists is never changed (an admin may have edited it), so a second `plan` says "nothing to create". `plan` is read-only.
`apply` re-checks the plan id, creates the missing topics (published unless --draft) with all their turns and writes one audit log entry. No student data is touched."""

import argparse
import json
import sys

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.services.dialog import seed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    run = sub.add_parser("apply")
    run.add_argument("--confirm", required=True)
    run.add_argument("--draft", action="store_true", help="create the topics unpublished")
    args = parser.parse_args(argv)
    db = SessionLocal()
    try:
        plan = seed.plan(db)
        if args.cmd == "plan":
            print(f"VIZU Dialog seed - plan id {plan['plan_id']}: {len(plan['topics'])} topic(s) to create")
            for t in plan["topics"]:
                print(f"  {t['slug']}: {t['turns']} turns")
            print("READ-ONLY: nothing was changed." if plan["topics"] else "Nothing to create.")
            return 0
        if args.confirm != plan["plan_id"]:
            print(f"ABORT: plan id {args.confirm} does not match the current plan {plan['plan_id']}")
            return 1
        created = seed.apply(db, publish=not args.draft)
        write_audit(db, None, "dialog_seed_script", details=json.dumps({"plan_id": plan["plan_id"], "created": created, "published": not args.draft}))
        db.commit()
        print(f"Created {len(created)} topic(s): {', '.join(created) or '-'}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
