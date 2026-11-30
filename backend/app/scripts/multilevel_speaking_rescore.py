"""Historical Sprechen rescoring onto the official Speaking scale (owner 2026-11-28 #2: three tasks × 0–7 = raw 0–21 → official table).

    python -m app.scripts.multilevel_speaking_rescore plan  --report <file.json> [--reuse <earlier report.json>] [--pause 20]
    python -m app.scripts.multilevel_speaking_rescore apply --confirm <plan id> --report <file.json> --backup-dir <dir>

`plan` (dry run): finds every closed Sprechen section with a recording whose score is NOT a manual one and that has no evaluation on the new
scale yet (graded by the former 6-criteria scheme, or still waiting). For each it runs the NEW AI evaluation (transcription + 3 tasks) and
computes raw 0–21 → official rating — WITHOUT writing anything to the database (the session is rolled back; the AI results only go into the
report file). The report compares old raw / score / source and the attempt total / level before and after; manual scores are listed as
protected and never evaluated; open sections of running attempts are never closed. Prints counts and short ids only (no names).
Gemini allows only a few calls per minute (each section = one transcription per recording + one grading): a 429 waits 60 / 120 / 240 s and
asks again, and `--pause` seconds pass between two sections (first live run 2026-11-28: 5 of 9 sections failed with 429 back to back).
`--reuse` keeps an earlier report's result for a section whose score fields are still exactly the same (no second AI run, same numbers).
`apply` (only after the owner approved the report): checks the plan id and that every section is still exactly as in the report (else STOP —
plan again), writes a JSON copy of the sections / attempts it touches to --backup-dir, stores the report's results through the same code the
worker uses (multilevel_ai.store_result: official table, ai_evaluations row with raw / max / converted / scale version), audit log entry.
Schreiben needs no rescoring: its raw scale (0–36) and table are unchanged."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.lesson_skill import AiEvaluation
from app.models.mock_attempt_section import SECTION_OPEN, MockAttemptSection
from app.models.mock_test_attempt import MockTestAttempt
from app.models.model_test import ModelTest
from app.services.mock_exam import multilevel_ai as ai
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.mock_exam import multilevel_scoring as scoring

SECTION_KEYS = ("ai_status", "ai_raw", "ai_raw_max", "auto_score", "override_score", "score", "score_source")
RATE_LIMIT_WAITS = (60, 120, 240)


def _same_section(now: dict, old: dict) -> bool:
    return all(json.dumps(now[k], default=str) == json.dumps(old[k], default=str) for k in SECTION_KEYS)


def _evaluate_patiently(db: Session, s: MockAttemptSection, waits=RATE_LIMIT_WAITS, sleep=time.sleep):
    """ai.evaluate; a rate limit (HTTP 429) waits and asks again, any other failure is reported at once."""
    for i in range(len(waits) + 1):
        try:
            return ai.evaluate(db, s)
        except Exception as exc:  # noqa: BLE001 — the caller reports it
            if "429" not in str(exc) or i == len(waits):
                raise
            db.rollback()
            print(f"  rate limit (429) on {str(s.id)[:8]} — waiting {waits[i]} s", flush=True)
            sleep(waits[i])


def _latest_result(db: Session, section_id) -> dict | None:
    row = db.scalar(select(AiEvaluation).where(AiEvaluation.kind == exam.ML_SECTION_KIND, AiEvaluation.submission_id == section_id,
                                               AiEvaluation.source == "AI", AiEvaluation.status == "SUCCEEDED").order_by(AiEvaluation.created_at.desc()).limit(1))
    return row.result if row is not None and isinstance(row.result, dict) else None


def _state(s: MockAttemptSection, a: MockTestAttempt) -> dict:
    return {"ai_status": s.ai_status, "ai_raw": s.ai_raw, "ai_raw_max": s.ai_raw_max, "auto_score": s.auto_score, "override_score": s.override_score,
            "score": s.score, "score_source": s.score_source, "attempt_status": a.status, "attempt_total": a.total_score, "attempt_level": a.result_level}


def _sections(db: Session):
    ids = exam._multilevel_level_ids(db)
    if not ids:
        return []
    return db.execute(select(MockAttemptSection, MockTestAttempt, ModelTest).join(MockTestAttempt, MockAttemptSection.attempt_id == MockTestAttempt.id)
                      .join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
                      .where(ModelTest.level_id.in_(ids), MockAttemptSection.section_type == "SPRECHEN", MockAttemptSection.status != SECTION_OPEN,
                             MockTestAttempt.status != "CANCELLED")
                      .order_by(MockTestAttempt.started_at)).all()


def build_plan(db: Session, report: Path, reuse: Path | None = None, pause: float = 0, waits=RATE_LIMIT_WAITS, sleep=time.sleep) -> dict:
    earlier = {}
    if reuse is not None:
        earlier = {i["section_id"]: i for i in json.loads(reuse.read_text(encoding="utf-8")).get("items", []) if "result" in i}
    items, protected, skipped = [], [], []
    candidates = []
    for s, a, t in _sections(db):
        base = {"section_id": str(s.id), "attempt": str(a.id)[:8], "modelltest": t.sort_order, "attempt_status": a.status}
        if s.override_score is not None or s.score_source == "MANUAL":
            protected.append(base | {"score": s.score, "why": "manual score"})
            continue
        if not exam._has_work(db, a, s):
            skipped.append(base | {"why": "no recording (0, nothing to evaluate)"})
            continue
        latest = _latest_result(db, s.id)
        if latest and latest.get("scale_version") and (s.ai_raw_max or 0) == scoring.SPRECHEN_RAW_MAX:
            skipped.append(base | {"why": "already on the new scale"})
            continue
        if s.ai_status == "NEEDS_ADMIN" and exam._has_teacher_score(db, a, s):
            protected.append(base | {"score": s.score, "why": "teacher scored a submission (Super Admin decides)"})
            continue
        candidates.append((s, a, t, base, _state(s, a)))
    settings = exam.get_settings(db)
    evaluated = 0
    for s, a, t, base, old in candidates:
        scheme = "6 criteria × 0–5 per Teil, linear" if old["ai_raw_max"] else "not graded yet"
        prev = earlier.get(base["section_id"])
        if prev is not None and _same_section(old, prev["old"]):
            items.append(base | {"old": old, "old_scheme": scheme, "new": prev["new"], "result": prev["result"], "model": prev.get("model"), "reused": True})
            continue
        if evaluated and pause:
            sleep(pause)
        evaluated += 1
        try:
            result, model = _evaluate_patiently(db, s, waits, sleep)
            converted = None if result.get("needs_admin") else exam.convert_raw("SPRECHEN", result["raw"], settings)
            items.append(base | {"old": old, "old_scheme": scheme,
                                 "new": {"raw": result["raw"], "raw_max": result["raw_max"], "converted": converted, "needs_admin": result.get("needs_admin"),
                                         "tasks": [{"task": x["teil"], "score": x["score"]} for x in result["teile"]], "normalization": result.get("normalization")},
                                 "result": result, "model": model})
        except Exception as exc:  # noqa: BLE001 — reported, never written
            items.append(base | {"old": old, "error": f"{type(exc).__name__}: {str(exc)[:200]}"})
        finally:
            db.rollback()
    # attempt totals / levels after — simulated in a transaction that is rolled back
    try:
        for item in items:
            if "result" not in item:
                continue
            s = db.get(MockAttemptSection, UUID(item["section_id"]))
            a = db.get(MockTestAttempt, s.attempt_id)
            exam.apply_ai_result(db, s, item["result"]["raw"], item["result"]["raw_max"], settings, needs_admin=bool(item["result"].get("needs_admin")))
            exam._recompute(db, a, settings)
            db.flush()
            item["after"] = {"score": s.score, "attempt_total": a.total_score, "attempt_level": a.result_level, "attempt_status": a.status}
    finally:
        db.rollback()
    fingerprint = json.dumps([[i["section_id"], i.get("old"), i.get("new")] for i in items], sort_keys=True, default=str)
    plan = {"plan_id": hashlib.sha256(fingerprint.encode()).hexdigest()[:12], "scale_version": scoring.get_scoring_scale_version(settings),
            "items": items, "protected": protected, "skipped": skipped, "errors": sum(1 for i in items if "error" in i),
            "reused": sum(1 for i in items if i.get("reused"))}
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(plan, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return plan


def apply_plan(db: Session, confirm: str, report: Path, backup_dir: Path) -> dict:
    plan = json.loads(report.read_text(encoding="utf-8"))
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"wrong plan id: the report is {plan['plan_id']} — nothing was changed")
    todo = [i for i in plan["items"] if "result" in i]
    sections = {i["section_id"]: db.get(MockAttemptSection, UUID(i["section_id"])) for i in todo}
    for i in todo:
        s = sections[i["section_id"]]
        if s is None:
            raise RuntimeError(f"section {i['section_id'][:8]} is gone — nothing was changed")
        # the Sprechen section itself must be untouched (the attempt total may move meanwhile, e.g. Schreiben graded by the worker)
        if not _same_section(_state(s, db.get(MockTestAttempt, s.attempt_id)), i["old"]):
            raise RuntimeError(f"section {i['section_id'][:8]} changed since the plan — run plan again; nothing was changed")
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"speaking-rescore-before-{plan['plan_id']}.json"
    attempt_ids = {sections[i["section_id"]].attempt_id for i in todo}
    snap.write_text(json.dumps({
        "sections": [{c.name: getattr(s, c.key) for c in MockAttemptSection.__table__.columns} for s in sections.values()],
        "attempts": [{c.name: getattr(a, c.key) for c in MockTestAttempt.__table__.columns}
                     for a in db.scalars(select(MockTestAttempt).where(MockTestAttempt.id.in_(attempt_ids)))]}, indent=1, default=str), encoding="utf-8")
    for i in todo:
        s = db.scalar(select(MockAttemptSection).where(MockAttemptSection.id == UUID(i["section_id"])).with_for_update())
        a = db.scalar(select(MockTestAttempt).where(MockTestAttempt.id == s.attempt_id).with_for_update())
        s.ai_runs = (s.ai_runs or 0) + 1
        ai.store_result(db, a, s, i["result"], i.get("model"), source_note=f"historical rescore {plan['plan_id']} (owner approved)")
    db.commit()
    write_audit(db, actor_id=None, action="multilevel_speaking_rescore_script",
                details=f"plan={plan['plan_id']}; sections={len(todo)}; scale={plan['scale_version']}; protected={len(plan['protected'])}")
    return {"plan_id": plan["plan_id"], "changed": len(todo), "not_evaluated_errors": sum(1 for i in plan["items"] if "error" in i), "backup": str(snap)}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--report", required=True)
    p.add_argument("--reuse", help="earlier report: keep its results for sections that did not change")
    p.add_argument("--pause", type=float, default=20, help="seconds between two AI evaluations (Gemini rate limit)")
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--report", required=True)
    a.add_argument("--backup-dir", required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if args.stage == "plan":
                if Path(args.report).exists():
                    raise RuntimeError(f"{args.report} exists — choose a new report file (an earlier report goes to --reuse)")
                plan = build_plan(db, Path(args.report), Path(args.reuse) if args.reuse else None, args.pause)
                print(f"Sprechen rescore (dry run) — plan id {plan['plan_id']}, scale {plan['scale_version']}")
                print(f"{'attempt':9} {'MT':>3} {'status':10} {'old raw':>10} {'old':>4} {'src':5} | {'new raw':>8} {'new':>4} {'tasks':16} | total old→new  level old→new")
                for i in plan["items"]:
                    o = i["old"]
                    if "error" in i:
                        print(f"{i['attempt']:9} {i['modelltest']:>3} {i['attempt_status']:10} ERROR {i['error'][:80]}")
                        continue
                    n, af = i["new"], i.get("after", {})
                    old_raw = f"{o['ai_raw']:g}/{o['ai_raw_max']:g}" if o["ai_raw"] is not None else "—"
                    tasks = "+".join(f"{x['score']:g}" for x in n["tasks"])
                    print(f"{i['attempt']:9} {i['modelltest']:>3} {i['attempt_status']:10} {old_raw:>10} {str(o['score']):>4} {str(o['score_source']):5} | "
                          f"{n['raw']:>5g}/21 {str(n['converted'] if not n['needs_admin'] else 'ADM'):>4} {tasks:16} | "
                          f"{o['attempt_total']}→{af.get('attempt_total')}  {o['attempt_level']}→{af.get('attempt_level')}")
                print(f"evaluated now: {len(plan['items']) - plan['reused'] - plan['errors']}; reused: {plan['reused']}; errors: {plan['errors']}; "
                      f"protected (not evaluated): {len(plan['protected'])}; skipped: {len(plan['skipped'])}")
                for k in plan["skipped"]:
                    print(f"  skipped {k['attempt']} MT{k['modelltest']} {k['attempt_status']}: {k['why']}")
                print(f"report: {args.report}")
                print("DRY RUN: nothing was written to the database.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.report), Path(args.backup_dir)), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
