"""Delete the blocked study groups (owner, 2026-12-26: "bloklangan guruhlar o`chirilsin").

    python -m app.scripts.blocked_groups_delete plan
    python -m app.scripts.blocked_groups_delete apply --confirm <plan id> --backup-dir <dir>

`plan` is read-only and prints group names and counts only (no student data). `apply` checks the plan id again, writes every row
that goes with the groups to a JSON file in --backup-dir, then removes each group the way the Teacher Panel does
(services/study_groups/groups.remove: cascade, one audit log entry per group). The classroom of an online course that still has
students is left alone. Idempotent: a second plan says "nothing to do"."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.db.session import SessionLocal
from app.models.group_level_access import StudyGroupLevelAccess
from app.models.study_group import (GROUP_BLOCKED, MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupAnnouncement, StudyGroupAuditLog,
                                    StudyGroupCourse, StudyGroupJoinCode, StudyGroupMember, StudyGroupMessage, StudyGroupTask)
from app.models.teacher_market import TeacherCourse
from app.models.video_invitation import VideoRoomInvitation, VideoRoomInvitee
from app.models.video_room import VideoRoom, VideoRoomEvent, VideoRoomParticipant
from app.services.study_groups import groups

GROUP_TABLES = (StudyGroupCourse, StudyGroupMember, StudyGroupJoinCode, StudyGroupMessage, StudyGroupAnnouncement, StudyGroupTask,
                StudyGroupLevelAccess, StudyGroupAuditLog, VideoRoom)
ROOM_TABLES = (VideoRoomParticipant, VideoRoomEvent, VideoRoomInvitation)


def build_plan(db: Session) -> dict:
    items = []
    for group in db.scalars(select(StudyGroup).where(StudyGroup.status == GROUP_BLOCKED).order_by(StudyGroup.name, StudyGroup.id)):
        def count(model, *where):
            return db.scalar(select(func.count()).select_from(model).where(model.group_id == group.id, *where))

        items.append({"group_id": str(group.id), "name": group.name.strip(), "level": group.level,
                      "students": count(StudyGroupMember, StudyGroupMember.role == MEMBER_STUDENT, StudyGroupMember.status == MEMBER_ACTIVE),
                      "messages": count(StudyGroupMessage), "video_rooms": count(VideoRoom),
                      "skip": "online course with students" if groups.has_course_students(db, group.id) else None})
    todo = [[i["group_id"], i["students"], i["messages"], i["video_rooms"]] for i in items if not i["skip"]]
    plan_id = hashlib.sha256(json.dumps(todo).encode()).hexdigest()[:12]
    return {"plan_id": plan_id, "groups": items, "to_delete": len(todo)}


def _rows(db: Session, model, *where) -> list[dict]:
    return [dict(r) for r in db.execute(select(model.__table__).where(*where)).mappings()]


def snapshot(db: Session, group_ids: list[UUID]) -> dict:
    data = {StudyGroup.__tablename__: _rows(db, StudyGroup, StudyGroup.id.in_(group_ids))}
    for model in GROUP_TABLES:
        data[model.__tablename__] = _rows(db, model, model.group_id.in_(group_ids))
    room_ids = [r["id"] for r in data[VideoRoom.__tablename__]] or [None]
    for model in ROOM_TABLES:
        data[model.__tablename__] = _rows(db, model, model.room_id.in_(room_ids))
    invitation_ids = [r["id"] for r in data[VideoRoomInvitation.__tablename__]] or [None]
    data[VideoRoomInvitee.__tablename__] = _rows(db, VideoRoomInvitee, VideoRoomInvitee.invitation_id.in_(invitation_ids))
    # courses whose classroom link becomes empty
    data["teacher_courses.group_id"] = [{"id": i, "group_id": g} for i, g in
                                        db.execute(select(TeacherCourse.id, TeacherCourse.group_id).where(TeacherCourse.group_id.in_(group_ids)))]
    return data


def apply_plan(db: Session, confirm: str, backup_dir: Path) -> dict:
    plan = build_plan(db)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} — nothing was changed")
    ids = [UUID(i["group_id"]) for i in plan["groups"] if not i["skip"]]
    if not ids:
        return {"plan_id": plan["plan_id"], "deleted": 0}
    backup_dir.mkdir(parents=True, exist_ok=True)
    path = backup_dir / f"blocked-groups-{plan['plan_id']}-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(snapshot(db, ids), ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for group_id in ids:
        groups.remove(db, db.get(StudyGroup, group_id), None)
    return {"plan_id": plan["plan_id"], "deleted": len(ids), "backup": str(path)}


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
                print(f"Blocked groups — plan id {plan['plan_id']} ({plan['to_delete']} to delete)")
                for i in plan["groups"]:
                    note = f" SKIP: {i['skip']}" if i["skip"] else ""
                    print(f"  {i['name']!r} [level {i['level']}] students {i['students']}, messages {i['messages']}, video rooms {i['video_rooms']}{note}")
                print("READ-ONLY: nothing was changed." if plan["to_delete"] else "Nothing to do.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.backup_dir)), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
