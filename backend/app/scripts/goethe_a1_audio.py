"""Upload the Hören audio of the book "Arena A1" (owner's folder, 2026-11-30) into Goethe A1 Modelltest 1–10 and publish them.

The folder holds one file per Teil, named "… Test<n>, Teil<1|2>.mp3" (the intro is ignored). Each file goes through the same upload as the admin
page (audio_files service: content check, private storage) and is attached to its Hören Teil; a Teil that already has audio is left alone. A
Modelltest is published only through the normal publish rule (all keys + all audio, hierarchy_service). Default is the read-only plan.

    python -m app.scripts.goethe_a1_audio plan --dir <folder>
    python -m app.scripts.goethe_a1_audio apply --dir <folder> --confirm <plan id> [--publish]"""

import argparse
import asyncio
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session
from starlette.datastructures import Headers, UploadFile

from app import models  # noqa: F401 — registers every table
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.model_test import STATUS_PUBLISHED
from app.schemas.mock_exam import ModelTestUpdate
from app.services.audio_files import service as audio_service
from app.services.mock_exam import goethe_a1_import, hierarchy_service, multilevel_audio

NAME = re.compile(r"Test\s*(\d{1,2})\s*,\s*Teil\s*(\d)\.mp3$", re.IGNORECASE)


def find_files(folder: Path) -> dict[tuple[int, int], Path]:
    """{(Modelltest, Teil): file} — exactly one file for each of the 20 Teile, else nothing happens."""
    found: dict[tuple[int, int], Path] = {}
    for path in sorted(folder.glob("*.mp3")):
        match = NAME.search(unicodedata.normalize("NFC", path.name))
        if not match:
            continue
        key = (int(match.group(1)), int(match.group(2)))
        if key in found:
            raise RuntimeError(f"two files for Modelltest {key[0]} Teil {key[1]} — nothing was changed")
        found[key] = path
    wanted = {(n, t) for n in goethe_a1_import.NUMBERS for t in (1, 2)}
    if set(found) != wanted:
        raise RuntimeError(f"expected 20 files (Test 1–10, Teil 1–2); missing {sorted(wanted - set(found))}, extra {sorted(set(found) - wanted)}")
    return found


def _slots(db: Session) -> dict[tuple[int, int], dict]:
    overview = multilevel_audio.overview(db, "goethe-a1")
    return {(t["sort_order"], s["aufgabe_number"]): s | {"test_status": t["status"]} for t in overview["tests"] for s in t["slots"]}


def plan(db: Session, folder: Path) -> dict:
    files, slots = find_files(folder), _slots(db)
    items = []
    for key in sorted(files):
        slot = slots.get(key)
        if slot is None:
            raise RuntimeError(f"Modelltest {key[0]} has no Hören Teil {key[1]} — nothing was changed")
        path = files[key]
        items.append({"number": key[0], "teil": key[1], "file": path.name, "bytes": path.stat().st_size,
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "content_id": str(slot["content_id"]),
                      "action": "upload" if slot["status"] == "missing" else "keep", "test_status": slot["test_status"]})
    if len({i["sha256"] for i in items}) != len(items):
        raise RuntimeError("two Teile got identical files — nothing was changed")
    state = [{k: i[k] for k in ("number", "teil", "sha256", "content_id", "action")} for i in items]
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "items": items}


async def apply(db: Session, folder: Path, confirm: str, publish: bool = False) -> dict:
    current = plan(db, folder)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    files = find_files(folder)
    uploaded = 0
    for item in current["items"]:
        if item["action"] != "upload":
            continue
        path = files[(item["number"], item["teil"])]
        with path.open("rb") as handle:
            upload = UploadFile(handle, filename=f"GoetheA1_MT{item['number']}_Teil{item['teil']}.mp3",
                                headers=Headers({"content-type": "audio/mpeg"}))
            audio = await audio_service.store_original(db, upload, None)
        await multilevel_audio.attach(db, UUID(item["content_id"]), audio.id, None)
        uploaded += 1
    published = []
    if publish:
        tests = goethe_a1_import._tests(db)
        for n in goethe_a1_import.NUMBERS:
            if tests[n].status != STATUS_PUBLISHED:
                hierarchy_service.update_model_test(db, tests[n].id, ModelTestUpdate(status=STATUS_PUBLISHED))  # refuses an incomplete test
                published.append(n)
    write_audit(db, actor_id=None, action="mock_exam_goethe_a1_audio",
                details=f"plan={current['plan_id']}; uploaded={uploaded}; published=" + (",".join(f"MT{n}" for n in published) or "nothing"))
    return {"plan_id": current["plan_id"], "uploaded": uploaded, "published": published}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply"), nargs="?", default="plan")
    parser.add_argument("--dir", required=True, type=Path, help="folder with the 20 mp3 files")
    parser.add_argument("--confirm", help="plan id of the plan that was reviewed (apply)")
    parser.add_argument("--publish", action="store_true", help="publish every complete Modelltest after the upload")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.command == "apply":
            if not args.confirm:
                parser.error("apply needs --confirm <plan id>")
            print(json.dumps(asyncio.run(apply(db, args.dir, args.confirm, args.publish)), ensure_ascii=False))
        else:
            print(json.dumps(plan(db, args.dir), ensure_ascii=False))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
