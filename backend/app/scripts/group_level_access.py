"""Open the video course of each group's level for the students who are already in the groups (owner, 2026-12-09: "guruhlarda belgilangan daraja video
kurslari barcha o'quvchilar uchun ochilsin, odatiy muddatga").

    python -m app.scripts.group_level_access plan
    python -m app.scripts.group_level_access apply --confirm <plan id> --backup-dir <dir>

New members are opened automatically when they join (services/study_groups/level_access.py); this script covers the members who were there before the
feature. Targets = ACTIVE groups whose level is released, every ACTIVE student member without a window for the group's level. Each gets one row in
`study_group_level_access` starting now and lasting the level's usual term (`course_packages.duration_days`). No order, no payment, no change to the groups
or members. `plan` is read-only and prints group names + counts only (no student data). `apply` checks the plan id again, writes the list of rows it adds
(group + user ids, the way back is deleting exactly these) to --backup-dir, a group audit entry per group and one audit log entry. Idempotent: a second
plan says "nothing to do"."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.group_level_access import StudyGroupLevelAccess
from app.models.study_group import MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember
from app.services.study_groups import level_access
from app.services.study_groups.access import audit as group_audit


def build_plan(db: Session, at: datetime | None = None) -> dict:
    at = at or datetime.now(timezone.utc)
    items, pairs = [], []
    for group in db.scalars(select(StudyGroup).order_by(StudyGroup.name, StudyGroup.id)):
        if not level_access.grantable(group):
            continue
        member_ids = list(db.scalars(select(StudyGroupMember.user_id).where(
            StudyGroupMember.group_id == group.id, StudyGroupMember.role == MEMBER_STUDENT, StudyGroupMember.status == MEMBER_ACTIVE)))
        have = set(db.scalars(select(StudyGroupLevelAccess.user_id).where(StudyGroupLevelAccess.group_id == group.id, StudyGroupLevelAccess.level == group.level)))
        todo = sorted(str(u) for u in member_ids if u not in have)
        end = level_access.term_end(group.level, at)
        items.append({"group_id": str(group.id), "name": group.name.strip(), "level": group.level, "students": len(member_ids), "to_open": len(todo),
                      "term_days": (end - at).days if end else None, "user_ids": todo})
        pairs += [[str(group.id), u, group.level] for u in todo]
    plan_id = hashlib.sha256(json.dumps(sorted(pairs), sort_keys=True).encode()).hexdigest()[:12]
    return {"plan_id": plan_id, "groups": items, "rows": len(pairs)}


def apply_plan(db: Session, confirm: str, backup_dir: Path) -> dict:
    now = datetime.now(timezone.utc)
    plan = build_plan(db, now)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} — nothing was changed")
    if not plan["rows"]:
        return {"plan_id": plan["plan_id"], "opened": 0}
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"group-level-access-added-{plan['plan_id']}.json"
    snap.write_text(json.dumps({"added": [[i["group_id"], u, i["level"]] for i in plan["groups"] for u in i["user_ids"]], "starts_at": now.isoformat()}, indent=1),
                    encoding="utf-8")
    opened = 0
    for i in plan["groups"]:
        if not i["to_open"]:
            continue
        group = db.get(StudyGroup, UUID(i["group_id"]))
        done = sum(1 for u in i["user_ids"] if level_access.grant_member(db, group, UUID(u), now))
        group_audit(db, group.id, None, "group.level_access", "group", group.id, {"plan": plan["plan_id"], "level": group.level, "opened": done})
        opened += done
    db.commit()
    write_audit(db, actor_id=None, action="group_level_access_script",
                details=f"plan={plan['plan_id']}; opened={opened}; groups={sum(1 for i in plan['groups'] if i['to_open'])} (owner request 2026-12-09)")
    return {"plan_id": plan["plan_id"], "opened": opened, "backup": str(snap)}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage")
    sub.add_parser("plan")
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--backup-dir", required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if (args.stage or "plan") == "plan":
                plan = build_plan(db)
                print(f"Group level access — plan id {plan['plan_id']} ({plan['rows']} student window(s) to open)")
                for i in plan["groups"]:
                    print(f"  {i['name']!r} [level {i['level']}, {i['students']} students, term {i['term_days']} days] -> open for {i['to_open']}")
                print("READ-ONLY: nothing was changed." if plan["rows"] else "Nothing to do.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.backup_dir)), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
