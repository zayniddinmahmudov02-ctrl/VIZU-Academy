"""Replaces the file of one lesson video and keeps the video row (id, title, order, publish state, progress rows).

    python -m app.scripts.lesson_video_replace plan  --level B1 --lesson 6 --file /var/tmp/x/6-dars.mp4
    python -m app.scripts.lesson_video_replace apply --level B1 --lesson 6 --file /var/tmp/x/6-dars.mp4 --backup-dir <dir> --confirm <plan id>

The new file is copied into protected video storage under a new random name (checked by sha256, same owner and mode as the old file), the row
is pointed at it, and the old file is MOVED into --backup-dir: nothing is deleted. Refused: the lesson has no video or more than one, the new
file is identical to the current one or to another video's file (a copy of another lesson is a mistake). `plan` is read-only; `apply` writes
one audit log entry. Rollback: move the file from --backup-dir back to the storage key printed by `plan` and set videos.storage_key and
duration_seconds back to the printed values."""

import argparse
import hashlib
import os
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select

from app.core.audit import write_audit
from app.core.storage.protected_local import ProtectedVideoStorage
from app.db.session import SessionLocal
from app.models.video import Video
from app.services.lms import structure

AUDIT_ACTION = "lesson_video_replace"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _duration(path: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, timeout=120)
    return round(float(out.stdout.strip()))


def _lesson(db, level: str, number: int):
    course = structure.level_course(db, level)
    module = structure.main_module(db, course) if course else None
    return next((x for x in structure.level_lessons(db, module) if x.number == number), None) if module else None


def build_plan(db, level: str, number: int, source: Path) -> dict:
    root = ProtectedVideoStorage.ROOT
    lesson = _lesson(db, level, number)
    if lesson is None:
        raise SystemExit(f"no {level} lesson {number}")
    videos = db.scalars(select(Video).where(Video.lesson_id == lesson.id)).all()
    if len(videos) != 1:
        raise SystemExit(f"{level} lesson {number} has {len(videos)} videos, expected exactly one - nothing to do")
    video = videos[0]
    if not source.is_file() or source.stat().st_size == 0:
        raise SystemExit(f"no new file at {source}")
    current = root / video.storage_key
    size, sha = source.stat().st_size, _sha256(source)
    # only a file of the same size can be identical, so only those are hashed
    for other in db.scalars(select(Video).where(Video.storage_key.is_not(None))).all():
        path = root / other.storage_key
        if path.is_file() and path.stat().st_size == size and _sha256(path) == sha:
            what = "the file this video already has" if other.id == video.id else f"identical to the video '{other.title}' of another lesson"
            raise SystemExit(f"refused: the new file is {what}")
    duration = _duration(source)
    key = f"{video.id}|{video.storage_key}|{size}|{sha}"
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "video": video, "lesson": lesson, "source": source, "size": size, "sha256": sha,
            "duration": duration, "old_key": video.storage_key, "old_duration": video.duration_seconds,
            "old_size": current.stat().st_size if current.is_file() else None}


def print_plan(plan: dict) -> None:
    v = plan["video"]
    print(f"plan {plan['id']}: video {v.id} '{v.title}' of lesson '{plan['lesson'].title}'")
    print(f"  now: {plan['old_key']}  {plan['old_size']} bytes  {plan['old_duration']}s")
    print(f"  new: {plan['source'].name}  {plan['size']} bytes  {plan['duration']}s  sha {plan['sha256'][:12]}")


def apply(db, plan: dict, backup_dir: Path) -> str:
    root = ProtectedVideoStorage.ROOT
    video = plan["video"]
    old = root / plan["old_key"]
    key = f"videos/{video.lesson_id}/{uuid4().hex}.mp4"
    dest = root / key
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(plan["source"], dest)
    if dest.stat().st_size != plan["size"] or _sha256(dest) != plan["sha256"]:
        dest.unlink(missing_ok=True)
        raise SystemExit("the copy does not match the source - nothing changed")
    if old.is_file():  # the service must be able to read the new file exactly like the old one
        stat = old.stat()
        os.chmod(dest, stat.st_mode & 0o777)
        if hasattr(os, "chown"):
            os.chown(dest, stat.st_uid, stat.st_gid)
    video.storage_key = key
    video.duration_seconds = plan["duration"]
    db.commit()
    if old.is_file():
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(backup_dir / f"{video.id}-{old.name}"))
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: video {video.id} file replaced, {plan['old_key']} ({plan['old_duration']}s) -> {key} ({plan['duration']}s)")
    return key


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--level", required=True)
    ap.add_argument("--lesson", type=int, required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--backup-dir")
    ap.add_argument("--confirm")
    args = ap.parse_args()
    db = SessionLocal()
    try:
        plan = build_plan(db, args.level.upper(), args.lesson, Path(args.file))
        print_plan(plan)
        if args.stage == "apply":
            if args.confirm != plan["id"] or not args.backup_dir:
                raise SystemExit("apply needs --backup-dir and --confirm <the plan id printed by `plan`> - nothing written")
            print(f"applied: {apply(db, plan, Path(args.backup_dir))}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
