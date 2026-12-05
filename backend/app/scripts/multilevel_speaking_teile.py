"""Historical Multilevel Sprechen results under the 4-Teil scheme (owner 2026-12-05): a read-only classification, then a controlled recalculation.

    python -m app.scripts.multilevel_speaking_teile plan
    python -m app.scripts.multilevel_speaking_teile apply --confirm <plan id> --backup-dir <dir>

The scheme changed from "three tasks × 0–7" (AI) and the older six-criteria one to Teil 1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6 = raw 21. The raw maximum
is still 21 and the 0–75 conversion is still the one official Speaking table (multilevel_exam_service.convert_raw) — there is no second scale and no
proportional formula. What can and cannot be carried over:
* NOTHING_RECORDED — no recording: raw 0 / 21, score 0. Nothing to do.
* SCALE_21 — an AI result on the 21 scale (3 tasks × 7): its total raw is already out of 21; the stored 0–75 score is checked against the table. A
  score that does not equal the table's value is recalculated (the only thing `apply` changes). The split into the four new Teile does NOT exist
  for these results (the old Teile were three tasks) and is never invented: the Teil view shows the old tasks.
* MANUAL_SCORE — a 0–75 score a person gave (override); kept as it is.
* OLD_SCALE — an AI result of the former six-criteria scheme (raw maximum other than 21): its points cannot be mapped to the new Teile or the 21
  raw scale → MANUAL REVIEW; the score stays exactly as it is until a Teil-by-Teil evaluation (teacher panel) or the approved re-run
  (multilevel_speaking_rescore, known-issues #39) replaces it.
* WAITING — a section with work but no result yet (AI pending / failed): untouched.
Answers, recordings, feedback and evaluator identity are never changed. `plan` is read-only and prints counts and attempt ids only (no student
data). `apply` checks the plan id, writes a JSON copy of every row it touches to --backup-dir (restore = write those values back), recalculates,
writes one audit log entry. Idempotent: a second plan says "0 to recalculate"."""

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
from app.models.mock_attempt_section import AI_DONE, SOURCE_MANUAL, MockAttemptSection
from app.models.mock_test_attempt import STATUS_CANCELLED, MockTestAttempt
from app.models.model_test import ModelTest
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.mock_exam import multilevel_scoring as scoring

REVIEW = {"OLD_SCALE": "former six-criteria AI scheme: no reliable mapping to Teil 1.1 / 1.2 / 2 / 3 — needs a Teil evaluation or the approved re-run",
          "WAITING": "work submitted, no result yet"}


def classify(s, has_teil_rows: bool, table: list[int]) -> tuple[str, bool]:
    """(kind, needs recalculation) of one Sprechen section — pure, no database."""
    if has_teil_rows:
        return "NEW_SCHEME", False
    if s.ai_raw is not None:
        if float(s.ai_raw_max or 0) != scoring.SPRECHEN_RAW_MAX:
            return "OLD_SCALE", False
        expected = scoring.speaking_raw_to_rating(float(s.ai_raw), table)
        return "SCALE_21", s.ai_status == AI_DONE and s.auto_score != expected
    if s.score_source == SOURCE_MANUAL or s.override_score is not None:
        return "MANUAL_SCORE", False
    if s.score is not None and s.ai_raw is None:
        return "NOTHING_RECORDED", False
    return "WAITING", False


def _sections(db: Session) -> list[tuple[MockAttemptSection, MockTestAttempt]]:
    ids = exam._multilevel_level_ids(db)
    if not ids:
        return []
    return list(db.execute(select(MockAttemptSection, MockTestAttempt).join(MockTestAttempt, MockAttemptSection.attempt_id == MockTestAttempt.id)
                           .join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
                           .where(MockAttemptSection.section_type == "SPRECHEN", ModelTest.level_id.in_(ids), MockTestAttempt.status != STATUS_CANCELLED,
                                  MockAttemptSection.status != "OPEN")
                           .order_by(MockTestAttempt.started_at).with_for_update(of=MockAttemptSection)).all())


def build_plan(db: Session) -> dict:
    from app.services.mock_exam import multilevel_speaking_eval as teil_eval

    settings = exam.get_settings(db)
    rows = _sections(db)
    teil_rows = teil_eval.rows_of(db, [s.id for s, _ in rows])
    counts: Counter = Counter()
    recalc, review = [], []
    for s, a in rows:
        kind, fix = classify(s, bool(teil_rows.get(s.id)), settings["sprechen_table"])
        counts[kind] += 1
        if fix:
            recalc.append(str(s.id))
        if kind in REVIEW:
            review.append({"attempt_id": str(a.id), "section_id": str(s.id), "kind": kind, "reason": REVIEW[kind]})
    fingerprint = json.dumps({"counts": sorted(counts.items()), "recalc": recalc, "review": [r["section_id"] for r in review], "table": settings["sprechen_table"]})
    return {"plan_id": hashlib.sha256(fingerprint.encode()).hexdigest()[:12], "sections": len(rows), "counts": dict(sorted(counts.items())),
            "to_recalculate": recalc, "manual_review": review}


def apply_plan(db: Session, confirm: str, backup_dir: Path) -> dict:
    plan = build_plan(db)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} — nothing was changed")
    out = {"plan_id": plan["plan_id"], "recalculated": 0, "manual_review": len(plan["manual_review"])}
    if not plan["to_recalculate"]:
        return out
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"multilevel-speaking-teile-before-{plan['plan_id']}.json"
    sections = list(db.scalars(select(MockAttemptSection).where(MockAttemptSection.id.in_(plan["to_recalculate"]))))
    attempts = list(db.scalars(select(MockTestAttempt).where(MockTestAttempt.id.in_([s.attempt_id for s in sections])).with_for_update()))
    snap.write_text(json.dumps({"sections": [{c.name: getattr(s, c.key) for c in MockAttemptSection.__table__.columns} for s in sections],
                                "attempts": [{c.name: getattr(a, c.key) for c in MockTestAttempt.__table__.columns} for a in attempts]},
                               indent=1, default=str), encoding="utf-8")
    settings = exam.get_settings(db)
    by_id = {a.id: a for a in attempts}
    for s in sections:
        exam.apply_ai_result(db, s, float(s.ai_raw), float(s.ai_raw_max), settings)
        exam._recompute(db, by_id[s.attempt_id], settings)
        out["recalculated"] += 1
    db.commit()
    write_audit(db, actor_id=None, action="multilevel_speaking_teile_script",
                details=f"plan={plan['plan_id']}; recalculated={out['recalculated']}; manual_review={out['manual_review']}")
    return out | {"backup": str(snap)}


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
                try:
                    plan = build_plan(db)
                finally:
                    db.rollback()
                print(f"Sprechen 4-Teil scheme — plan id {plan['plan_id']}: {plan['sections']} section(s)")
                for k, v in plan["counts"].items():
                    print(f"  {k}: {v}")
                print(f"  to recalculate: {len(plan['to_recalculate'])}; for manual review: {len(plan['manual_review'])}")
                for r in plan["manual_review"]:
                    print(f"  REVIEW attempt {r['attempt_id']} {r['kind']}: {r['reason']}")
                print("READ-ONLY: nothing was changed.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.backup_dir)), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
