"""Publishing the new Goethe A1 Modelltest picture pages (owner order 2026-12-11: Modelltests 1-5).

Source: app/data/goethe_a1/images_v2 (mapping.json: every new picture with its question / task id, the complete replacement pages under pages/).
A page replaces the ONE picture a Teil has in the database (`listening_contents.image_url` for Hören Teil 1, `speaking_tasks.image_url` for Sprechen Teil 3).
Nothing else is touched: questions, options, answers, audio, points, times, attempts and the original files stay as they are; the new page is a NEW
file (`mtNN-h1-page.png` / `mtNN-s3-sheet.png`) next to the original `gaNN-*.jpg`, so a rollback only points the URL back.

Rules: plan (read-only) -> apply with the plan id; a page is published only when every picture it covers is APPROVED (a decision stored in app_settings wins
over the approval recorded in mapping.json), the Teil / Modelltest ids in the mapping match the database, the page file matches its recorded sha256 and the
database still holds the ORIGINAL picture. rollback (plan / --confirm) points the pages back to the originals. Each change writes an audit entry
(`goethe_a1_illustrations_publish` / `goethe_a1_illustrations_rollback`) with the old and the new URL."""

import hashlib
import json
import shutil
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.storage.local import LocalStorage
from app.models.kompetenz import Kompetenz
from app.models.listening_content import ListeningContent
from app.models.model_test import ModelTest
from app.models.speaking_task import SpeakingTask
from app.models.teil import Teil
from app.services.mock_exam import goethe_a1_illustrations as illustrations

DATA_DIR = illustrations.DATA_DIR.parent
IMAGE_DIR = "images/mock-exams/goethe-a1"
URL_PREFIX = f"/uploads/{IMAGE_DIR}/"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(data_dir: Path) -> dict:
    return json.loads((data_dir / "images_v2" / "mapping.json").read_text(encoding="utf-8"))


def _target(db: Session, covered: dict):
    """The ORM row that carries the picture of this page + the checks that the mapping ids belong together; returns (row, problem)."""
    teil = db.get(Teil, covered["teil_id"])
    komp = db.get(Kompetenz, teil.kompetenz_id) if teil is not None else None
    test = db.get(ModelTest, komp.model_test_id) if komp is not None else None
    if test is None or str(test.id) != covered["model_test_id"] or test.sort_order != covered["model_test_number"]:
        return None, "Modelltest / Teil ids of the mapping do not match the database"
    if covered["section"] == "HOEREN":
        row = db.get(ListeningContent, covered["listening_content_id"])
        ok = row is not None and str(row.teil_id) == covered["teil_id"] and komp.type == "HOEREN"
    else:
        row = db.get(SpeakingTask, covered["speaking_task_id"])
        ok = row is not None and str(row.teil_id) == covered["teil_id"] and komp.type == "SPRECHEN"
    return (row, None) if ok else (None, "picture row of the mapping does not belong to this Teil")


def plan(db: Session, data_dir: Path = DATA_DIR, rollback: bool = False) -> dict:
    mapping, decisions = _load(data_dir), illustrations._decisions(db)
    status = {i["asset_id"]: illustrations._item(i, decisions)["status"] for i in mapping["items"]}
    by_asset = {i["asset_id"]: i for i in mapping["items"]}
    pages = []
    for page in mapping["composites"]:
        covered = by_asset[page["covers"][0]]
        file = data_dir / "images_v2" / "pages" / page["name"]
        entry = {"page": page["name"], "model_test_number": covered["model_test_number"], "section": covered["section"], "teil": covered["teil"],
                 "teil_id": covered["teil_id"], "old_url": URL_PREFIX + page["replaces"], "new_url": URL_PREFIX + page["name"], "pictures": len(page["covers"])}
        row, problem = _target(db, covered)
        not_approved = [a for a in page["covers"] if status[a] != "APPROVED"]
        if problem:
            entry |= {"action": "skip", "reason": problem}
        elif not file.is_file() or _sha(file) != page.get("sha256"):
            entry |= {"action": "skip", "reason": "page file missing or its sha256 differs from mapping.json"}
        elif rollback:
            entry |= {"action": "rollback" if row.image_url == entry["new_url"] else "skip", "reason": None if row.image_url == entry["new_url"] else "not published"}
        elif row.image_url == entry["new_url"]:
            entry |= {"action": "skip", "reason": "already published"}
        elif not_approved:
            entry |= {"action": "skip", "reason": f"{len(not_approved)} picture(s) not approved"}
        elif row.image_url != entry["old_url"]:
            entry |= {"action": "skip", "reason": f"unexpected current picture {row.image_url}"}
        else:
            entry |= {"action": "publish", "reason": None}
        entry["current_url"] = row.image_url if row is not None else None
        pages.append(entry)
    state = [{k: p.get(k) for k in ("page", "action", "current_url", "new_url")} for p in pages]
    return {"mode": "rollback" if rollback else "publish", "plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "pages": pages}


def apply(db: Session, confirm: str, data_dir: Path = DATA_DIR, rollback: bool = False) -> dict:
    current = plan(db, data_dir, rollback)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    mapping = _load(data_dir)
    by_asset = {i["asset_id"]: i for i in mapping["items"]}
    pages = {p["name"]: p for p in mapping["composites"]}
    done = []
    try:
        for entry in current["pages"]:
            if entry["action"] not in ("publish", "rollback"):
                continue
            row, _ = _target(db, by_asset[pages[entry["page"]]["covers"][0]])
            url = entry["new_url"] if entry["action"] == "publish" else entry["old_url"]
            if entry["action"] == "publish":
                target = LocalStorage.ROOT / IMAGE_DIR / entry["page"]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(data_dir / "images_v2" / "pages" / entry["page"], target)
                if _sha(target) != pages[entry["page"]]["sha256"]:
                    raise RuntimeError(f"copy of {entry['page']} does not match its sha256 — nothing was changed")
            row.image_url = url
            done.append((entry, url))
        db.commit()
    except Exception:
        db.rollback()
        raise
    action = "goethe_a1_illustrations_rollback" if rollback else "goethe_a1_illustrations_publish"
    for entry, url in done:
        write_audit(db, actor_id=None, action=action, details=f"MT{entry['model_test_number']} {entry['section']} teil={entry['teil_id']} {entry['current_url']} -> {url}")
    return {"plan_id": current["plan_id"], "mode": current["mode"], "changed": [e["page"] for e, _ in done]}
