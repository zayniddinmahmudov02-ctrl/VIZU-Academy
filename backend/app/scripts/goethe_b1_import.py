"""Fill the Goethe B1 Modelltests 1–10 from app/data/goethe_b1/vizu_b1_tests.json (owner 2026-12-26). Rules: app/services/mock_exam/goethe_b1_import.py.
Default is the read-only plan.

    python -m app.scripts.goethe_b1_import plan
    python -m app.scripts.goethe_b1_import apply --confirm <plan id>"""

import argparse
import json
import sys

from app import models  # noqa: F401 — registers every table
from app.db.session import SessionLocal
from app.services.mock_exam import goethe_b1_import


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply"), nargs="?", default="plan")
    parser.add_argument("--confirm", help="plan id of the plan that was reviewed (apply)")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.command == "apply":
            if not args.confirm:
                parser.error("apply needs --confirm <plan id>")
            result = goethe_b1_import.apply(db, args.confirm)
        else:
            result = goethe_b1_import.plan(db)
        print(json.dumps(result, ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
