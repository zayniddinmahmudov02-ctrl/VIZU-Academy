"""Put every finished VIZU-Multilevel level-test attempt on the owner's score bands (2026-12-09): 1-20 A1, 21-40 A2, 41-60 B1, 61-80 B2, 81-100 C1.

    python -m app.scripts.vizu_multilevel_level_bands plan
    python -m app.scripts.vizu_multilevel_level_bands apply --confirm <plan id> --backup-dir <dir>

What changes: `overall_level` (and `discarded_reason` BELOW_A1 <-> none) of a finished attempt with a final result follows its stored Gesamtergebnis
through `service.level_for_total` — before, the weakest competency capped the level and A1 started at 20 points. Scores, answers, texts, recordings,
certificate numbers and the anonymous below-A1 tally rows are never touched. `plan` is read-only (it runs inside a transaction it rolls back) and prints
counts only (no student data). `apply` checks the plan id again, writes a JSON copy of the attempt rows it touches to --backup-dir, applies, writes one
audit log entry. Idempotent: a second plan says "0 to change"."""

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
from app.models.vizu_multilevel_attempt import STATUS_COMPLETED, VizuMultilevelAttempt
from app.models.vizu_multilevel_discarded import REASON_BELOW_A1
from app.services.vizu_multilevel import service


def _stored(a: VizuMultilevelAttempt) -> str | None:
    return a.overall_level or (service.LEVEL_BELOW_A1 if a.discarded_reason == REASON_BELOW_A1 else None)


def _changes(db: Session) -> list[dict]:
    """The attempts whose stored level differs from the level of their Gesamtergebnis (final results only)."""
    rows = []
    attempts = db.scalars(select(VizuMultilevelAttempt).where(VizuMultilevelAttempt.status == STATUS_COMPLETED,
                                                              VizuMultilevelAttempt.result_score.is_not(None)).order_by(VizuMultilevelAttempt.completed_at))
    for a in attempts:
        if a.discarded_reason == service.REASON_NO_CONTENT:
            continue
        result = service.build_result(db, a)
        if not service.is_result_final(result):
            continue
        level = result["overall"]["level"]  # None = below A1
        new = level or service.LEVEL_BELOW_A1
        if _stored(a) != new:
            rows.append({"attempt_id": str(a.id), "before": _stored(a), "after": new, "score": a.result_score})
    return rows


def build_plan(db: Session) -> dict:
    rows = _changes(db)
    counts = Counter(f"{r['before'] or 'none'} -> {r['after']}" for r in rows)
    fingerprint = json.dumps(rows, sort_keys=True, default=str)
    return {"plan_id": hashlib.sha256(fingerprint.encode()).hexdigest()[:12], "attempts": len(rows), "counts": dict(sorted(counts.items())),
            "rows": rows}


def apply_plan(db: Session, confirm: str, backup_dir: Path) -> dict:
    plan = build_plan(db)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} - nothing was changed")
    if not plan["attempts"]:
        return {"plan_id": plan["plan_id"], "changed": 0}
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"vizu-multilevel-level-bands-before-{plan['plan_id']}.json"
    ids = [r["attempt_id"] for r in plan["rows"]]
    attempts = list(db.scalars(select(VizuMultilevelAttempt).where(VizuMultilevelAttempt.id.in_(ids)).with_for_update()))
    snap.write_text(json.dumps([{c.name: getattr(a, c.key) for c in VizuMultilevelAttempt.__table__.columns} for a in attempts], indent=1, default=str),
                    encoding="utf-8")
    after = {r["attempt_id"]: r["after"] for r in plan["rows"]}
    for a in attempts:
        new = after[str(a.id)]
        if new == service.LEVEL_BELOW_A1:
            a.overall_level, a.discarded_reason = None, REASON_BELOW_A1
        else:
            a.overall_level = new
            if a.discarded_reason == REASON_BELOW_A1:
                a.discarded_reason = None
    db.commit()
    write_audit(db, actor_id=None, action="vizu_multilevel_level_bands_script",
                details=f"plan={plan['plan_id']}; attempts={len(attempts)}; " + "; ".join(f"{k}={v}" for k, v in plan["counts"].items()))
    return {"plan_id": plan["plan_id"], "changed": len(attempts), "backup": str(snap)}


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
                db.rollback()
                print(f"VIZU-Multilevel level bands - plan id {plan['plan_id']}: {plan['attempts']} attempt(s) to change")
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
