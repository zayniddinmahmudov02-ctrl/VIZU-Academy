"""Process account deletion requests (Google Play data-deletion requirement).

    python -m app.scripts.account_deletion plan [--json FILE]                       READ-ONLY: pending requests and what would happen
    python -m app.scripts.account_deletion apply --backup-dir DIR --confirm PLAN_ID  anonymise the accounts of the plan (backup first!)

Run `plan`, take and verify a database backup (DIR), then `apply --confirm <plan id>`. Rules: app/services/account/anonymize.py."""

import argparse
import json
import sys
from pathlib import Path

from app.db.session import SessionLocal
from app.services.account import anonymize


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage")
    p = sub.add_parser("plan")
    p.add_argument("--json")
    a = sub.add_parser("apply")
    a.add_argument("--backup-dir", required=True)
    a.add_argument("--confirm", required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if (args.stage or "plan") == "plan":
                result = anonymize.plan(db)
                if getattr(args, "json", None):
                    Path(args.json).write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
                print(f"plan id {result['plan_id']} - {len(result['requests'])} pending request(s)")
                for i in result["requests"]:
                    print(f"  {i['request_id']} [{i['source']}] {i['action']} {i['counts'] or ''}")
                print("READ-ONLY: nothing was changed.")
            else:
                print(json.dumps(anonymize.apply(db, Path(args.backup_dir), args.confirm), indent=2, default=str))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
