"""Grade what is still waiting for a grade — every item by its OWN existing pipeline and criteria (owner 2026-12-07: "baholanmay qolganlarni baholab chiqish").

    python -m app.scripts.regrade_pending plan  --report <file.json>
    python -m app.scripts.regrade_pending apply --confirm <plan id> --report <file.json> --backup-dir <dir> [--pause 15]

Why work piled up: the AI could not run for weeks (invalid Gemini key until 2026-12-06, rate limits), the automatic retries gave up after MAX_AUTO_RUNS.
`plan` (read-only, no AI call) lists what is waiting, per pipeline:
  writing / speaking   lesson Schreiben / Sprechen tasks (student_writings / student_speakings): SUBMITTED or EVALUATION_FAILED -> the admin "evaluate again"
                       path (`skill_admin.request_reevaluation` + `run_*_evaluation`, the task's own rubric)
  mock                 Modelltest Schreiben / Sprechen sections (Multilevel + Goethe A1): ai_status FAILED / PENDING (or never run with work and no score) -> the
                       section is queued again and graded by `multilevel_ai.run_section` (official conversion tables, results notification when the attempt is graded)
  ml_schreiben         VIZU-Multilevel level test Schreiben: submitted, evaluation FAILED / not run -> `schreiben_evaluation_service.run_for_attempt` (never re-scores DONE ones)
  ml_sprechen          VIZU-Multilevel level test Sprechen: FAILED / stuck answers -> `sprechen_evaluation_service.run_pending`
NEVER touched: sections waiting for the Super Admin (NEEDS_ADMIN — the AI never replaces a person), manual / override scores, open or expired work, drafts, attempts in progress.
`apply` checks the plan id, saves a JSON copy of every row it may change into --backup-dir, runs the items one after another (--pause seconds apart, one retry after
60 s when an item fails again, e.g. rate limit), writes an audit entry and prints before / after. Prints counts and short ids only (no names)."""

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.lesson_skill import EVAL_KIND_SPEAKING, EVAL_KIND_WRITING
from app.models.mock_attempt_section import AI_FAILED, AI_PENDING, SECTION_OPEN, MockAttemptSection
from app.models.mock_test_attempt import MockTestAttempt
from app.models.student_speaking import StudentSpeaking
from app.models.student_writing import StudentWriting
from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt
from app.models.vizu_multilevel_speaking import VizuMultilevelSpeakingSubmission
from app.models.vizu_multilevel_writing import VizuMultilevelWritingSubmission
from app.services.lesson_skills import admin as skill_admin
from app.services.lesson_skills import ai_evaluation as lesson_ai
from app.services.mock_exam import multilevel_ai
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.vizu_multilevel import schreiben_evaluation_service as ml_schreiben
from app.services.vizu_multilevel import sprechen_evaluation_service as ml_sprechen

PENDING_STATUSES = ("SUBMITTED", "EVALUATION_FAILED")
CATEGORIES = ("writing", "speaking", "mock", "ml_schreiben", "ml_sprechen")
RETRY_WAIT = 60


def _short(value) -> str:
    return str(value)[:8]


def _age_days(at) -> int | None:
    if at is None:
        return None
    at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - at).days


def collect(db: Session) -> dict:
    """What is waiting (read-only). {category: [{id, age_days, status, ...}]}, plus the protected / skipped numbers."""
    out: dict = {c: [] for c in CATEGORIES}
    protected: dict = {"needs_admin": 0, "manual_score": 0}
    for model, key in ((StudentWriting, "writing"), (StudentSpeaking, "speaking")):
        for row in db.scalars(select(model).where(model.status.in_(PENDING_STATUSES)).order_by(model.created_at)):
            out[key].append({"id": str(row.id), "status": row.status, "age_days": _age_days(row.created_at)})
    for s, a in db.execute(select(MockAttemptSection, MockTestAttempt).join(MockTestAttempt, MockAttemptSection.attempt_id == MockTestAttempt.id)
                           .where(MockAttemptSection.section_type.in_(("SCHREIBEN", "SPRECHEN")), MockAttemptSection.status != SECTION_OPEN,
                                  MockTestAttempt.status != "CANCELLED").order_by(MockAttemptSection.started_at)).all():
        if s.ai_status == "NEEDS_ADMIN":
            protected["needs_admin"] += 1
            continue
        if s.override_score is not None or s.score_source == "MANUAL":
            protected["manual_score"] += 1
            continue
        waiting = s.ai_status in (AI_FAILED, AI_PENDING) or (s.ai_status is None and s.score is None and s.status == "SUBMITTED")
        if waiting and exam._has_work(db, a, s):
            out["mock"].append({"id": str(s.id), "type": s.section_type, "status": s.ai_status, "runs": s.ai_runs, "age_days": _age_days(s.started_at)})
    for att in db.scalars(select(VizuMultilevelAttempt).where(VizuMultilevelAttempt.schreiben_submitted_at.isnot(None))):
        bad = [w for w in db.scalars(select(VizuMultilevelWritingSubmission).where(VizuMultilevelWritingSubmission.attempt_id == att.id,
                                                                                    VizuMultilevelWritingSubmission.status == "SUBMITTED"))
               if w.evaluation_status in (None, ml_schreiben.FAILED, ml_schreiben.PENDING)]
        if bad:
            out["ml_schreiben"].append({"id": str(att.id), "answers": len(bad), "age_days": _age_days(att.schreiben_submitted_at)})
    for att in db.scalars(select(VizuMultilevelAttempt).where(VizuMultilevelAttempt.sprechen_submitted_at.isnot(None))):
        ids = ml_sprechen.pending_submission_ids(db, att.id)
        if ids:
            out["ml_sprechen"].append({"id": str(att.id), "answers": len(ids), "age_days": _age_days(att.sprechen_submitted_at)})
    return {"items": out, "protected": protected}


def plan_id(items: dict) -> str:
    return hashlib.sha256(json.dumps({k: sorted(i["id"] for i in v) for k, v in items.items()}, sort_keys=True).encode()).hexdigest()[:12]


def _rows(db: Session, items: dict) -> dict:
    """Rows that may change, for the backup file."""
    def dump(obj):
        return {c.name: getattr(obj, c.key) for c in obj.__table__.columns}
    out = {"student_writings": [dump(db.get(StudentWriting, UUID(i["id"]))) for i in items["writing"]],
           "student_speakings": [dump(db.get(StudentSpeaking, UUID(i["id"]))) for i in items["speaking"]]}
    sections = [db.get(MockAttemptSection, UUID(i["id"])) for i in items["mock"]]
    out["mock_attempt_sections"] = [dump(s) for s in sections]
    out["mock_test_attempts"] = [dump(a) for a in db.scalars(select(MockTestAttempt).where(MockTestAttempt.id.in_({s.attempt_id for s in sections})))] if sections else []
    out["vizu_mock_writing_submissions"] = [dump(w) for i in items["ml_schreiben"] for w in db.scalars(
        select(VizuMultilevelWritingSubmission).where(VizuMultilevelWritingSubmission.attempt_id == UUID(i["id"])))]
    out["vizu_multilevel_speaking_submissions"] = [dump(w) for i in items["ml_sprechen"] for w in db.scalars(
        select(VizuMultilevelSpeakingSubmission).where(VizuMultilevelSpeakingSubmission.attempt_id == UUID(i["id"])))]
    out["vizu_mock_attempts"] = [dump(a) for a in db.scalars(select(VizuMultilevelAttempt).where(VizuMultilevelAttempt.id.in_(
        {UUID(i["id"]) for i in items["ml_schreiben"] + items["ml_sprechen"]})))] if items["ml_schreiben"] or items["ml_sprechen"] else []
    return out


# ---------------- one item per pipeline: returns (ok, note) ----------------

def _fresh(db: Session, model, ident):
    db.expire_all()
    return db.get(model, ident)


def do_lesson(db: Session, kind: str, model, ident: UUID) -> tuple[bool, str]:
    from fastapi import HTTPException

    try:
        skill_admin.request_reevaluation(db, EVAL_KIND_WRITING if kind == "writing" else EVAL_KIND_SPEAKING, ident)
    except HTTPException as exc:
        db.rollback()
        return False, f"not eligible: {exc.detail}"
    (lesson_ai.run_writing_evaluation if kind == "writing" else lesson_ai.run_speaking_evaluation)(ident)
    row = _fresh(db, model, ident)
    return row.status == "GRADED", row.status


def do_mock(db: Session, ident: UUID) -> tuple[bool, str]:
    s = db.get(MockAttemptSection, ident)
    s.ai_status, s.ai_claimed_at = AI_PENDING, None
    db.commit()
    multilevel_ai.run_section(ident)
    s = _fresh(db, MockAttemptSection, ident)
    return s.ai_status in ("DONE", "NEEDS_ADMIN"), f"{s.ai_status} score={s.score}"


def do_ml_schreiben(db: Session, ident: UUID) -> tuple[bool, str]:
    ml_schreiben.run_for_attempt(ident)
    db.expire_all()
    subs = list(db.scalars(select(VizuMultilevelWritingSubmission).where(VizuMultilevelWritingSubmission.attempt_id == ident,
                                                                         VizuMultilevelWritingSubmission.status == "SUBMITTED")))
    state = ml_schreiben.evaluation_status(subs)
    return state == ml_schreiben.DONE, state


def do_ml_sprechen(db: Session, ident: UUID) -> tuple[bool, str]:
    ml_sprechen.run_pending(ident)
    db.expire_all()
    left = ml_sprechen.pending_submission_ids(db, ident)
    return not left, f"{len(left)} answers still open"


def run_item(db: Session, category: str, ident: str, sleep=time.sleep) -> dict:
    uid = UUID(ident)
    call = {"writing": lambda: do_lesson(db, "writing", StudentWriting, uid), "speaking": lambda: do_lesson(db, "speaking", StudentSpeaking, uid),
            "mock": lambda: do_mock(db, uid), "ml_schreiben": lambda: do_ml_schreiben(db, uid), "ml_sprechen": lambda: do_ml_sprechen(db, uid)}[category]
    for attempt in (1, 2):
        try:
            ok, note = call()
        except Exception as exc:  # noqa: BLE001 — reported, the next item still runs
            db.rollback()
            ok, note = False, f"{type(exc).__name__}: {str(exc)[:160]}"
        if ok or note.startswith("not eligible") or attempt == 2:
            break
        print(f"  {category} {_short(ident)}: {note} — one more try in {RETRY_WAIT} s", flush=True)
        sleep(RETRY_WAIT)
    return {"category": category, "id": ident, "ok": ok, "note": note}


def apply_plan(db: Session, confirm: str, report: Path, backup_dir: Path, pause: float = 15, sleep=time.sleep) -> dict:
    plan = json.loads(report.read_text(encoding="utf-8"))
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"wrong plan id: the report is {plan['plan_id']} — nothing was changed")
    now = collect(db)
    if plan_id(now["items"]) != plan["plan_id"]:
        raise RuntimeError("the waiting items changed since the plan (something was graded or arrived meanwhile) — run plan again; nothing was changed")
    items = now["items"]
    backup_dir.mkdir(parents=True, exist_ok=True)
    snap = backup_dir / f"regrade-before-{plan['plan_id']}.json"
    snap.write_text(json.dumps(_rows(db, items), indent=1, default=str), encoding="utf-8")
    results, first = [], True
    for category in CATEGORIES:
        for item in items[category]:
            if not first and pause:
                sleep(pause)
            first = False
            r = run_item(db, category, item["id"], sleep)
            print(f"{category:13} {_short(r['id'])}  {'OK  ' if r['ok'] else 'OPEN'} {r['note']}", flush=True)
            results.append(r)
    after = collect(db)
    done = sum(1 for r in results if r["ok"])
    write_audit(db, actor_id=None, action="regrade_pending_script",
                details=f"plan={plan['plan_id']}; items={len(results)}; graded={done}; open_after={sum(len(v) for v in after['items'].values())}")
    summary = {"plan_id": plan["plan_id"], "items": len(results), "graded": done, "still_open": [r for r in results if not r["ok"]],
               "waiting_after": {k: len(v) for k, v in after["items"].items()}, "protected": after["protected"], "backup": str(snap)}
    report.with_suffix(".result.json").write_text(json.dumps({"summary": summary, "results": results}, indent=1, default=str), encoding="utf-8")
    return summary


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--report", required=True)
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--report", required=True)
    a.add_argument("--backup-dir", required=True)
    a.add_argument("--pause", type=float, default=15)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if args.stage == "plan":
                if Path(args.report).exists():
                    raise RuntimeError(f"{args.report} exists — choose a new report file")
                found = collect(db)
                plan = {"plan_id": plan_id(found["items"]), **found}
                Path(args.report).parent.mkdir(parents=True, exist_ok=True)
                Path(args.report).write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
                print(f"Waiting for a grade — plan id {plan['plan_id']}")
                for cat in CATEGORIES:
                    rows = found["items"][cat]
                    ages = sorted((r["age_days"] for r in rows if r["age_days"] is not None), reverse=True)
                    print(f"  {cat:13} {len(rows):3}   oldest/newest days: {ages[0] if ages else '-'} / {ages[-1] if ages else '-'}")
                print(f"  protected (never touched): waiting for the Super Admin {found['protected']['needs_admin']}, manual / override {found['protected']['manual_score']}")
                print(f"report: {args.report}\nDRY RUN: nothing was written to the database, no AI call was made.")
            else:
                print(json.dumps(apply_plan(db, args.confirm, Path(args.report), Path(args.backup_dir), args.pause), ensure_ascii=False, indent=1, default=str))
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
