"""Publish (or roll back) the new Goethe A1 Modelltest picture pages (owner 2026-12-11). Rules: app/services/mock_exam/goethe_a1_illustrations_publish.py.
Default is the read-only plan; take a verified database backup before apply.

    python -m app.scripts.goethe_a1_illustrations plan
    python -m app.scripts.goethe_a1_illustrations apply --confirm <plan id>
    python -m app.scripts.goethe_a1_illustrations rollback-plan
    python -m app.scripts.goethe_a1_illustrations rollback --confirm <plan id>"""

import argparse
import json
import sys

from app import models  # noqa: F401 — registers every table
from app.db.session import SessionLocal
from app.services.mock_exam import goethe_a1_illustrations_publish as publish


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply", "rollback-plan", "rollback"), nargs="?", default="plan")
    parser.add_argument("--confirm", help="plan id of the plan that was reviewed (apply / rollback)")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        undo = args.command.startswith("rollback")
        if args.command in ("apply", "rollback"):
            if not args.confirm:
                parser.error(f"{args.command} needs --confirm <plan id>")
            result = publish.apply(db, args.confirm, rollback=undo)
        else:
            result = publish.plan(db, rollback=undo)
        print(json.dumps(result, ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
