"""Put every finished Goethe A1 Modelltest attempt on the 100-point scale (owner 2026-12-09: every part 25 points, a part is passed from 15).

    python -m app.scripts.goethe_a1_scale_100 plan
    python -m app.scripts.goethe_a1_scale_100 apply --confirm <plan id> --backup-dir <dir>

What changes: `mock_test_attempts.total_score` / `max_score` / `result_level` (and the status when a part is still missing) of every finished Goethe A1
attempt are recomputed from the stored raw scores of its four parts (0-12) with goethe_a1.total / grade / section_passed — the raw scores, answers, texts,
recordings, AI results and overrides are never touched. `plan` is read-only (it computes inside a transaction it rolls back) and prints counts only (no
student data). `apply` checks the plan id again, writes a JSON copy of every attempt row it touches to --backup-dir, applies and writes one audit log
entry. Idempotent: a second plan says "0 to change"."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.mock_test_attempt import STATUS_CANCELLED, STATUS_IN_PROGRESS, MockTestAttempt
from app.models.model_test import ModelTest
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import multilevel_exam_service as exam


def _attempts(db: Session) -> list[MockTestAttempt]:
    ids = goethe.level_ids(db)
    if not ids:
        return []
    return list(db.scalars(select(MockTestAttempt).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
                           .where(ModelTest.level_id.in_(ids), MockTestAttempt.status.not_in((STATUS_IN_PROGRESS, STATUS_CANCELLED)))
                           .order_by(MockTestAttempt.started_at).with_for_update(of=MockTestAttempt)))


def _state(a: MockTestAttempt) -> list:
    return [a.total_score, a.max_score, a.result_level, a.status]


def _simulate(db: Session) -> list[dict]:
    rows = []
    for a in _attempts(db):
        secs = exam._sections(db, a)
        if not secs:
            continue
        before = _state(a)
        exam._recompute_goethe(a, secs)
        db.flush()
        if before != _state(a):
            rows.append({"attempt_id": str(a.id), "before": before, "after": _state(a)})
    return rows


def build_plan(db: Session) -> dict:
    try:
        rows = _simulate(db)
    finally:
        db.rollback()
    counts: Counter = Counter()
    for r in rows:
        counts["total score changed"] += r["before"][0] != r["after"][0]
        counts["max score 60 -> 100"] += r["before"][1] != r["after"][1]
        counts[f"result {r['before'][2]} -> {r['after'][2]}"] += r["before"][2] != r["after"][2]
    counts = Counter({k: v for k, v in counts.items() if v})
    fingerprint = json.dumps(rows, sort_keys=True, default=str)
    return {"plan_id": hashlib.sha256(fingerprint.encode()).hexdigest()[:12], "attempts": len(rows), "counts": dict(sorted(counts.items())),
            "attempt_ids": [r["attempt_id"] for r in rows]}


def apply_plan(db: Session, confirm: str, backup_dir: Path) -> dict:
    plan = build_plan(db)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} - nothing was changed")
    if not plan["attempts"]:
        return {"plan_id": plan["plan_id"], "changed": 0}
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"goethe-a1-scale-100-before-{plan['plan_id']}.json"
    ids = plan["attempt_ids"]
    snap.write_text(json.dumps([{c.name: getattr(a, c.key) for c in MockTestAttempt.__table__.columns}
                                for a in db.scalars(select(MockTestAttempt).where(MockTestAttempt.id.in_(ids)))], indent=1, default=str), encoding="utf-8")
    rows = _simulate(db)
    db.commit()
    write_audit(db, actor_id=None, action="goethe_a1_scale_100_script",
                details=f"plan={plan['plan_id']}; attempts={len(rows)}; " + "; ".join(f"{k}={v}" for k, v in plan["counts"].items()))
    return {"plan_id": plan["plan_id"], "changed": len(rows), "backup": str(snap)}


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
                print(f"Goethe A1 100-point scale - plan id {plan['plan_id']}: {plan['attempts']} attempt(s) to change")
                for k, v in plan["counts"].items():
                    print(f"  {k}: {v}")
                print("READ-ONLY: nothing was changed.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.backup_dir)), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
