"""Add the owner's lesson videos ("<n>-dars.mp4") to the B1 lessons that have no video yet (the first eight exist on the site).

    python -m app.scripts.b1_videos_add plan  --dir /var/tmp/b1_videos
    python -m app.scripts.b1_videos_add apply --dir /var/tmp/b1_videos --confirm <plan id>

Nothing existing is changed or deleted: a lesson that already has a video is skipped; the new Video row is exactly like the existing ones
(title "<n>-dars", published, no preview, Einführung slot = competency NULL, file in protected video storage "videos/<lesson id>/<random>.mp4",
stream URL as VideoService builds it). Two files with identical content are refused (a copy of another lesson's video is a mistake).
Duration comes from ffprobe. An audit log entry is written."""

import argparse
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import text

from app.core.audit import write_audit
from app.core.storage.protected_local import ProtectedVideoStorage
from app.db.session import SessionLocal
from app.services.video.service import VideoService

AUDIT_ACTION = "b1_videos_add"
LEVEL = "B1"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _duration(path: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, timeout=120)
    return round(float(out.stdout.strip()))


def build_plan(db, folder: Path) -> dict:
    files = {}
    for p in sorted(folder.iterdir()):
        m = re.fullmatch(r"(\d+)-dars\.mp4", p.name, flags=re.I)
        if m and p.is_file():
            files[int(m.group(1))] = p
    lessons = {n: (lid, title) for n, lid, title in db.execute(text(
        "select le.number, le.id, le.title from lessons le join modules m on m.id=le.module_id join courses c on c.id=m.course_id where c.level=:lv and m.number=1"), {"lv": LEVEL})}
    have = {lid for (lid,) in db.execute(text("select distinct lesson_id from videos"))}
    rows, skipped, problems = [], [], []
    for n, path in files.items():
        if n not in lessons:
            problems.append(f"{path.name}: no B1 lesson {n}")
        elif lessons[n][0] in have:
            skipped.append(f"lesson {n}: already has a video")
        else:
            rows.append({"lesson_no": n, "lesson_id": str(lessons[n][0]), "title": lessons[n][1], "path": path, "size": path.stat().st_size, "sha256": _sha256(path)})
    seen = {}
    for r in rows:
        if r["sha256"] in seen:
            problems.append(f"{r['path'].name} is identical to {seen[r['sha256']]} — refused")
        seen[r["sha256"]] = r["path"].name
    missing = [n for n in sorted(lessons) if n not in files and lessons[n][0] not in have]
    key = "|".join(f"{r['lesson_id']}:{r['path'].name}:{r['size']}:{r['sha256'][:16]}" for r in rows)
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "rows": rows, "skipped": skipped, "problems": problems, "no_file": missing}


def print_plan(plan: dict) -> None:
    print(f"plan {plan['id']}: {len(plan['rows'])} video(s) to add")
    for r in plan["rows"]:
        print(f"  lesson {r['lesson_no']:>2} '{r['title']}': {r['path'].name} {r['size'] / 1e6:.0f} MB sha {r['sha256'][:12]}")
    for s in plan["skipped"]:
        print(f"  skip   {s}")
    if plan["no_file"]:
        print(f"  lessons without video and without file: {plan['no_file']}")
    for p in plan["problems"]:
        print(f"  PROBLEM {p}")


def apply(db, folder: Path, plan_id: str) -> None:
    plan = build_plan(db, folder)
    if plan["id"] != plan_id:
        raise SystemExit(f"plan changed (now {plan['id']}): run plan again — nothing written")
    if plan["problems"]:
        raise SystemExit("plan has problems — nothing written")
    service = VideoService(db)
    root = ProtectedVideoStorage.ROOT
    added = []
    for r in plan["rows"]:
        key = f"videos/{r['lesson_id']}/{uuid4().hex}.mp4"
        dest = root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(r["path"], dest)
        if dest.stat().st_size != r["size"] or _sha256(dest) != r["sha256"]:
            dest.unlink(missing_ok=True)
            raise SystemExit(f"copy of {r['path'].name} does not match the source — stopped (already added: {added})")
        video = service._finalize_new_video(lesson_id=UUID(r["lesson_id"]), storage_key=key, title=f"{r['lesson_no']}-dars", description=None, duration_seconds=_duration(dest),
                                            order_index=1, is_preview=False, is_published=True)
        added.append(f"{r['lesson_no']}:{video.id}")
        print(f"added lesson {r['lesson_no']}: video {video.id} {video.duration_seconds}s")
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan_id}: videos added for B1 lessons {', '.join(a.split(':')[0] for a in added)}")
    print(f"applied plan {plan_id}: {len(added)} video(s)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan").add_argument("--dir", required=True)
    a = sub.add_parser("apply")
    a.add_argument("--dir", required=True)
    a.add_argument("--confirm", required=True)
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.cmd == "plan":
            print_plan(build_plan(db, Path(args.dir)))
        else:
            apply(db, Path(args.dir), args.confirm)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
