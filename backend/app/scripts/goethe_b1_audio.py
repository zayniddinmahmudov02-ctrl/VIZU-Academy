"""Upload the ten Hören audio files of "VIZU-Academy Vorbereitung zum Goethe B1" (owner's zip, 2026-12-26) into Goethe B1 Modelltest 1–10.

One file per Modelltest, named like the JSON says ("VIZU-Academy_B1_Modelltest_NN_Hoeren.mp3"); the original file name is kept as the audio's name. Each file goes through
the same upload as the admin page (audio_files service: content check, private storage — never a static folder) and becomes the ONE shared audio of the Hören section
(multilevel_audio.attach_shared, which also sets the Hören time to the audio length + 5 minutes). A Modelltest that already has audio is left alone. Publishing only
through the normal publish rule (all keys + audio, hierarchy_service). Default is the read-only plan.

    python -m app.scripts.goethe_b1_audio plan --dir <folder>
    python -m app.scripts.goethe_b1_audio apply --dir <folder> --confirm <plan id> [--publish]"""

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.datastructures import Headers, UploadFile

from app import models  # noqa: F401 — registers every table
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.kompetenz import Kompetenz
from app.models.model_test import STATUS_PUBLISHED
from app.schemas.mock_exam import ModelTestUpdate
from app.services.audio_files import service as audio_service
from app.services.mock_exam import goethe_b1_import, hierarchy_service, multilevel_audio


def find_files(folder: Path) -> dict[int, Path]:
    """{Modelltest: file} — exactly the ten files the JSON names, else nothing happens."""
    names = {int(t["number"]): t["audio"] for t in goethe_b1_import.load_doc()["tests"]}
    found = {n: folder / name for n, name in names.items() if (folder / name).is_file()}
    if len(found) != len(names):
        raise RuntimeError(f"expected {len(names)} files; missing {sorted(set(names) - set(found))} — nothing was changed")
    return found


def plan(db: Session, folder: Path) -> dict:
    files = find_files(folder)
    level = goethe_b1_import._level(db)
    tests = goethe_b1_import._tests(db, level)
    items = []
    for n in sorted(files):
        test = tests.get(n)
        komp = db.scalar(select(Kompetenz).where(Kompetenz.model_test_id == test.id, Kompetenz.type == "HOEREN")) if test is not None else None
        if komp is None:
            raise RuntimeError(f"Modelltest {n} has no Hören section — run goethe_b1_import first; nothing was changed")
        path = files[n]
        items.append({"number": n, "file": path.name, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "model_test_id": str(test.id), "action": "upload" if komp.audio_file_id is None else "keep", "test_status": test.status})
    if len({i["sha256"] for i in items}) != len(items):
        raise RuntimeError("two Modelltests got identical files — nothing was changed")
    state = [{k: i[k] for k in ("number", "sha256", "model_test_id", "action")} for i in items]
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
        with files[item["number"]].open("rb") as handle:
            upload = UploadFile(handle, filename=item["file"], headers=Headers({"content-type": "audio/mpeg"}))
            audio = await audio_service.store_original(db, upload, None)
        await multilevel_audio.attach_shared(db, UUID(item["model_test_id"]), audio.id, None)
        uploaded += 1
    published = []
    if publish:
        tests = goethe_b1_import._tests(db, goethe_b1_import._level(db))
        for n in goethe_b1_import.NUMBERS:
            if tests[n].status != STATUS_PUBLISHED:
                hierarchy_service.update_model_test(db, tests[n].id, ModelTestUpdate(status=STATUS_PUBLISHED))  # refuses an incomplete test
                published.append(n)
    write_audit(db, actor_id=None, action="mock_exam_goethe_b1_audio",
                details=f"plan={current['plan_id']}; uploaded={uploaded}; published=" + (",".join(f"MT{n}" for n in published) or "nothing"))
    return {"plan_id": current["plan_id"], "uploaded": uploaded, "published": published}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply"), nargs="?", default="plan")
    parser.add_argument("--dir", required=True, type=Path, help="folder with the 10 mp3 files")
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
