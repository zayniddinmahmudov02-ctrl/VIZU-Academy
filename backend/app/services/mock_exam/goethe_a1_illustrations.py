"""Goethe A1 Modelltest illustrations (pilot 2026-12-11). The NEW pictures live in app/data/goethe_a1/images_v2 (mapping.json lists each one with the
exact Modelltest / Teil / question id it replaces); the live exam pictures in images/ and every Modelltest row stay untouched.

An administrator approves or rejects each new picture here. A decision is only recorded (app_settings key `goethe_a1_illustrations`, audit log); it
never changes a Modelltest. Putting approved pictures into the exam is a separate, later step (plan / apply --confirm script) that does not exist yet.
The files are streamed only to staff, `Cache-Control: private, no-store` (router); asset ids come from the mapping, never from a client path."""

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.app_setting import AppSetting

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "goethe_a1" / "images_v2"
KEY = "goethe_a1_illustrations"
STATUSES = ("PENDING", "APPROVED", "REJECTED")
NOTE_MAX = 300
OLD_IMAGE_URL = "/uploads/images/mock-exams/goethe-a1/"


@lru_cache(maxsize=1)
def _mapping() -> dict:
    return json.loads((DATA_DIR / "mapping.json").read_text(encoding="utf-8"))


def _decisions(db: Session) -> dict:
    row = db.scalar(select(AppSetting).where(AppSetting.key == KEY))
    data = row.value.get("items") if row is not None and isinstance(row.value, dict) else None
    return data if isinstance(data, dict) else {}


def _item(raw: dict, decisions: dict) -> dict:
    d = decisions.get(raw["asset_id"]) or {}
    return {k: raw[k] for k in ("asset_id", "model_test_number", "model_test_id", "section", "teil", "question_no", "question_id", "question_text",
                                 "option", "option_text", "old_image", "old_position", "concept", "method")} | {
        "old_image_url": OLD_IMAGE_URL + raw["old_image"],
        "status": d.get("status", "PENDING"), "decided_at": d.get("at"), "note": d.get("note"),
    }


def overview(db: Session) -> dict:
    decisions, mapping = _decisions(db), _mapping()
    rows = [_item(i, decisions) for i in mapping["items"]]
    return {
        "items": rows,
        "composites": [{"name": c["name"], "covers": c["covers"], "note": c.get("note")} for c in mapping.get("composites", [])],
        "summary": {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES} | {"total": len(rows)},
        "live_exam_changed": False,
    }


def _asset(asset_id: str) -> dict:
    found = next((i for i in _mapping()["items"] if i["asset_id"] == asset_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="ILLUSTRATION_NOT_FOUND")
    return found


def image_path(asset_id: str) -> Path:
    path = DATA_DIR / _asset(asset_id)["new_image"]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="ILLUSTRATION_FILE_MISSING")
    return path


def composite_path(name: str) -> Path:
    found = next((c for c in _mapping().get("composites", []) if c["name"] == name), None)
    path = DATA_DIR / "pilot" / name if found else None
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="ILLUSTRATION_NOT_FOUND")
    return path


def decide(db: Session, admin_id, asset_id: str, status: str, note: str | None, ip: str | None = None) -> dict:
    """Record the administrator's decision for one new picture (APPROVED / REJECTED / back to PENDING)."""
    if status not in STATUSES:
        raise HTTPException(status_code=422, detail="INVALID_STATUS")
    raw = _asset(asset_id)
    note = (note or "").strip()[:NOTE_MAX] or None
    row = db.scalar(select(AppSetting).where(AppSetting.key == KEY))
    value = dict(row.value) if row is not None and isinstance(row.value, dict) else {}
    items = dict(value.get("items") or {})
    items[asset_id] = {"status": status, "by": str(admin_id), "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "note": note}
    value["items"] = items
    if row is None:
        db.add(AppSetting(key=KEY, value=value, updated_by=admin_id))
    else:
        row.value, row.updated_by = value, admin_id
    db.commit()
    write_audit(db, actor_id=str(admin_id), action="goethe_a1_illustration_decision", details=f"{asset_id} -> {status}", ip_address=ip)
    return _item(raw, items)
