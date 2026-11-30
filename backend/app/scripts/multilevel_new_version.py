"""Multilevel Modelltest 2-10 as NEW versions from the owner's PDF "Multilevel Mock Test 2026 - Modelltest 1-10.pdf" (owner, 2026-11-30:
all ten Modelltests entered, Hören on 35 questions, old results kept, running attempts cancelled, the owner uploads the Hören audio).
Default is the read-only plan.

    python -m app.scripts.multilevel_new_version plan [--pdf-dir DIR]
    python -m app.scripts.multilevel_new_version apply --confirm <plan id> --pdf-dir DIR --report <file.json>

What apply does, in ONE transaction, for every Modelltest 2-10 whose content differs from app/data/multilevel/modelltest-NN.json:
- creates a new ModelTest "Modelltest N" (DRAFT: the owner uploads the audio, enters the Hören keys and publishes it). 2-6: Lesen, Schreiben
  and Sprechen are copied from the current test in the database (unchanged in the PDF; admin edits, keys and images stay), Hören is new.
  7-10: all four sections are new, the Lesen keys come from lesen-keys.json;
- renames the current test to "Modelltest N (alte Version)" and archives it. NOTHING is deleted: its questions, keys, audio, attempts, answers,
  texts, recordings and results stay, so every old result keeps showing the paper it was taken on;
- cancels the attempts of that old version that are still IN_PROGRESS (status CANCELLED: no result, not counted; open sections are closed
  without grading, saved answers stay). An attempt whose sections have all run out of time is finished and graded first, not cancelled.
Modelltest 1 (identical in the PDF), other levels and finished attempts are never touched. Running it again changes nothing (an attempt that was
started on an archived version in the same second is cancelled by the next run). The report holds the previous values of every changed row.
Take a DB backup before apply."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.kompetenz import Kompetenz
from app.models.listening_content import ListeningContent
from app.models.mock_attempt_section import AI_PENDING, AI_RUNNING, SECTION_EXPIRED, SECTION_OPEN
from app.models.mock_exam_level import MockExamLevel
from app.models.mock_question import MockQuestion
from app.models.mock_question_option import MockQuestionOption
from app.models.mock_test_attempt import STATUS_CANCELLED, STATUS_IN_PROGRESS, MockTestAttempt
from app.models.model_test import OLD_VERSION_SUFFIX, STATUS_ARCHIVED, STATUS_DRAFT, ModelTest
from app.models.reading_content import ReadingContent
from app.models.speaking_task import SpeakingTask
from app.models.teil import Teil
from app.models.writing_task import WritingTask
from app.scripts import multilevel_lesen_keys as lesen_keys
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.mock_exam import multilevel_keys as keys
from app.services.mock_exam import multilevel_service as ml

NUMBERS = range(2, 11)
# sections that are the same in the new PDF: copied from the current test instead of the data file
KEPT = {n: ("LESEN", "SCHREIBEN", "SPRECHEN") for n in range(2, 7)}
# the level description written by the earlier import (changed only while it still reads like this)
PREVIOUS_LEVEL_DESCRIPTION = "Multilevel Modelltests 1–10: 1–6 aus den PDF-Vorlagen, 7–10 von VIZU erstellt (Übungstests)."


def _tests(db: Session) -> list[ModelTest]:
    ids = exam._multilevel_level_ids(db)
    return list(db.scalars(select(ModelTest).where(ModelTest.level_id.in_(ids)).order_by(ModelTest.sort_order, ModelTest.title))) if ids else []


def _hoeren_texts(db: Session, test: ModelTest) -> list[str]:
    return [q.question_text for q, _teil in keys._questions(db, test.id, "HOEREN")]


def _up_to_date(db: Session, test: ModelTest, doc: dict) -> bool:
    """Already the new version: imported from the new PDF (its private meta file) or it has exactly the new Hören questions."""
    meta = ml._src(f"{test.id}.json")
    if meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("source_pdf") == doc["source_pdf"]:
        return True
    wanted = [ml._question_text(q) for k in doc["kompetenzen"] if k["type"] == "HOEREN" for t in k["teile"] for q in t["questions"]]
    return _hoeren_texts(db, test) == wanted


def _running(db: Session, test: ModelTest, lock: bool = False) -> list[MockTestAttempt]:
    query = (select(MockTestAttempt).where(MockTestAttempt.model_test_id == test.id, MockTestAttempt.status == STATUS_IN_PROGRESS)
             .order_by(MockTestAttempt.started_at, MockTestAttempt.id))
    if lock:
        query = query.with_for_update()
    return list(db.scalars(query))


def _times_out(db: Session, attempt: MockTestAttempt) -> bool:
    """All four sections were started and every open one is past its deadline: the attempt is finished, it only was not closed yet."""
    secs = exam._sections(db, attempt)
    limit = datetime.now(timezone.utc) - timedelta(seconds=exam.GRACE_SECONDS)
    return all(t in secs for t in exam.SECTIONS) and all(s.status != SECTION_OPEN or s.deadline_at < limit for s in secs.values())


def _check_doc(doc: dict, lesen_data: dict) -> list[str]:
    errors = []
    counts = ml._doc_counts(doc)
    for section in ("LESEN", "HOEREN"):
        if counts.get(section, {}).get("questions") != 35:
            errors.append(f"data file: {section} has {counts.get(section, {}).get('questions')} questions, not 35")
    if set(counts) != set(exam.SECTIONS):
        errors.append(f"data file: sections {sorted(counts)}")
    if doc["number"] not in KEPT:
        lines = lesen_data["tests"].get(str(doc["number"]))
        errors += ["lesen-keys.json: no keys"] if lines is None else lesen_keys.entries_of(lines)[1]
    return errors


def build_plan(db: Session, pdf_dir: Path | None = None, data_dir: Path = ml.DATA_DIR) -> dict:
    docs = {d["number"]: d for d in ml.load_docs(data_dir)}
    lesen_data = json.loads((data_dir / "lesen-keys.json").read_text(encoding="utf-8"))
    tests = _tests(db)
    items = []
    for number in NUMBERS:
        doc = docs.get(number)
        current = [t for t in tests if t.sort_order == number and t.status != STATUS_ARCHIVED]
        old = [t for t in tests if t.sort_order == number and t.status == STATUS_ARCHIVED and t.title.endswith(OLD_VERSION_SUFFIX)]
        leftover = sum(len(_running(db, t)) for t in old)
        item = {"number": number, "model_test_id": str(current[0].id) if len(current) == 1 else None, "leftover_running": leftover,
                "errors": []}
        if doc is None or len(current) != 1:
            item["action"] = "invalid"
            item["errors"] = ["no data file"] if doc is None else [f"{len(current)} current Modelltests with number {number}, expected 1"]
            items.append(item)
            continue
        test = current[0]
        item["doc_sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        item["status"] = test.status
        if _up_to_date(db, test, doc):
            item["action"] = "cancel-leftover" if leftover else "skip"
            items.append(item)
            continue
        item["errors"] = _check_doc(doc, lesen_data)
        komps = exam._kompetenzen(db, test.id)
        item["errors"] += [f"current test has no {k} to copy" for k in KEPT.get(number, ()) if k not in komps]
        running = _running(db, test)
        item["running"] = len(running)
        item["running_finished_by_time"] = sum(_times_out(db, a) for a in running)
        item["finished_attempts"] = len(list(db.scalars(select(MockTestAttempt.id).where(
            MockTestAttempt.model_test_id == test.id, MockTestAttempt.status.not_in((STATUS_IN_PROGRESS, STATUS_CANCELLED))))))
        item["copied"] = list(KEPT.get(number, ()))
        item["source_pdf_found"] = bool(pdf_dir and (pdf_dir / doc["source_pdf"]).is_file())
        item["action"] = "invalid" if item["errors"] else "new-version"
        items.append(item)
    state = [{k: i.get(k) for k in ("number", "action", "model_test_id", "doc_sha256")} for i in items]
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "items": items}


def _copy_row(db: Session, row, **changes):
    values = {c.key: getattr(row, c.key) for c in inspect(type(row)).column_attrs if c.key not in ("id", "created_at", "updated_at")}
    new = type(row)(**{**values, **changes})
    db.add(new)
    db.flush()
    return new


def _copy_kompetenz(db: Session, komp: Kompetenz, test: ModelTest, sort_order: int) -> None:
    new_komp = _copy_row(db, komp, model_test_id=test.id, sort_order=sort_order)
    for teil in db.scalars(select(Teil).where(Teil.kompetenz_id == komp.id).order_by(Teil.sort_order)).all():
        new_teil = _copy_row(db, teil, kompetenz_id=new_komp.id)
        for model, link in ((ReadingContent, "reading_content_id"), (ListeningContent, "listening_content_id")):
            for content in db.scalars(select(model).where(model.teil_id == teil.id)).all():
                new_content = _copy_row(db, content, teil_id=new_teil.id)
                for q in db.scalars(select(MockQuestion).where(getattr(MockQuestion, link) == content.id).order_by(MockQuestion.sort_order)).all():
                    new_q = _copy_row(db, q, **{link: new_content.id})
                    for o in db.scalars(select(MockQuestionOption).where(MockQuestionOption.question_id == q.id)
                                        .order_by(MockQuestionOption.sort_order)).all():
                        _copy_row(db, o, question_id=new_q.id)
        for model in (WritingTask, SpeakingTask):
            for task in db.scalars(select(model).where(model.teil_id == teil.id)).all():
                _copy_row(db, task, teil_id=new_teil.id)


def _new_version(db: Session, old: ModelTest, doc: dict, lesen_data: dict, data_dir: Path) -> ModelTest:
    new = ModelTest(level_id=old.level_id, title=doc["title"], description=doc["description"], status=STATUS_DRAFT, sort_order=old.sort_order)
    db.add(new)
    db.flush()
    kept = KEPT.get(doc["number"], ())
    old_komps = exam._kompetenzen(db, old.id)
    for sort_order, k in enumerate(doc["kompetenzen"], start=1):
        if k["type"] in kept:
            _copy_kompetenz(db, old_komps[k["type"]], new, sort_order)
        else:
            ml._add_kompetenz(db, new, sort_order, k, data_dir)
    db.flush()
    db.expire_all()  # questions load their options from the database
    if "LESEN" not in kept:
        entries, _errors = lesen_keys.entries_of(lesen_data["tests"][str(doc["number"])])
        check = keys.validate(keys._questions(db, new.id, "LESEN"), entries, require_complete=True)
        if check["errors"]:
            raise RuntimeError(f"STOP — MT{doc['number']} Lesen keys: {check['errors'][:3]} — nothing was changed")
        keys.write_keys(check)
        db.flush()
    return new


def _cancel_running(db: Session, test: ModelTest, report: dict) -> None:
    for attempt in _running(db, test, lock=True):
        before = {"attempt": str(attempt.id), "model_test_id": str(test.id), "status": attempt.status,
                  "sections": [{"id": str(s.id), "type": s.section_type, "status": s.status, "ai_status": s.ai_status}
                               for s in exam._sections(db, attempt).values()]}
        if _times_out(db, attempt):
            exam._expire_overdue(db, attempt)  # finished by time: graded as usual, the result stays
            db.flush()
        if attempt.status != STATUS_IN_PROGRESS:
            report["finished_by_time"].append(before)
            continue
        now = datetime.now(timezone.utc)
        for s in exam._sections(db, attempt).values():
            if s.status == SECTION_OPEN:
                s.status, s.submitted_at = SECTION_EXPIRED, min(now, s.deadline_at)  # closed without grading
            if s.ai_status in (AI_PENDING, AI_RUNNING):
                s.ai_status, s.ai_claimed_at = None, None
        attempt.status = STATUS_CANCELLED
        report["cancelled"].append(before)
    db.flush()


def apply_plan(db: Session, confirm: str, pdf_dir: Path | None = None, data_dir: Path = ml.DATA_DIR) -> dict:
    plan = build_plan(db, pdf_dir, data_dir)
    if confirm != plan["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {plan['plan_id']} — nothing was changed")
    bad = [i for i in plan["items"] if i["action"] == "invalid"]
    if bad:
        raise RuntimeError("STOP — " + "; ".join(f"MT{i['number']}: {i['errors'][:2]}" for i in bad) + " — nothing was changed")
    docs = {d["number"]: d for d in ml.load_docs(data_dir)}
    lesen_data = json.loads((data_dir / "lesen-keys.json").read_text(encoding="utf-8"))
    report = {"plan_id": plan["plan_id"], "at": datetime.now(timezone.utc).isoformat(), "versions": [], "cancelled": [], "finished_by_time": []}
    created: list[tuple[ModelTest, dict]] = []
    try:
        for item in plan["items"]:
            number = item["number"]
            if item["action"] == "new-version":
                old = db.scalar(select(ModelTest).where(ModelTest.id == item["model_test_id"]).with_for_update())
                before = {"title": old.title, "status": old.status}
                _cancel_running(db, old, report)
                old = db.get(ModelTest, old.id)
                old.title, old.status = f"Modelltest {number}{OLD_VERSION_SUFFIX}", STATUS_ARCHIVED
                db.flush()
                new = _new_version(db, old, docs[number], lesen_data, data_dir)
                report["versions"].append({"number": number, "old": str(item["model_test_id"]), "old_before": before, "new": str(new.id)})
                created.append((new, docs[number]))
            for old in [t for t in _tests(db) if t.sort_order == number and t.status == STATUS_ARCHIVED and t.title.endswith(OLD_VERSION_SUFFIX)]:
                _cancel_running(db, old, report)
        level_ids = exam._multilevel_level_ids(db)
        for level in db.scalars(select(MockExamLevel).where(MockExamLevel.id.in_(level_ids))):
            if created and level.description == PREVIOUS_LEVEL_DESCRIPTION:
                report["level_before"] = level.description
                level.description = ml.LEVEL_DESCRIPTION
        db.flush()
        for test, doc in created:  # source PDF + check list into private storage
            ml._store_sources(test, doc, pdf_dir)
        db.commit()
    except Exception:
        db.rollback()
        raise
    write_audit(db, actor_id=None, action="multilevel_new_version",
                details=f"plan={plan['plan_id']}; new versions: " + (", ".join(f"MT{v['number']}" for v in report["versions"]) or "none")
                        + f"; attempts cancelled: {len(report['cancelled'])}; finished by time: {len(report['finished_by_time'])}")
    return report


def _print_plan(plan: dict) -> None:
    print(f"Multilevel Modelltest 2-10 new versions — plan id {plan['plan_id']}")
    for i in plan["items"]:
        line = f"  {i['action'].upper():16} MT{i['number']}"
        if i["action"] == "new-version":
            line += (f": current {i['status']}, finished attempts {i['finished_attempts']} (kept), running {i['running']} to cancel"
                     f" ({i['running_finished_by_time']} finished by time), copies {'+'.join(i['copied']) or 'nothing'}"
                     f", source PDF {'found' if i['source_pdf_found'] else 'NOT FOUND'}")
        if i.get("leftover_running"):
            line += f", running on an old version: {i['leftover_running']}"
        if i["errors"]:
            line += " — " + "; ".join(i["errors"][:3])
        print(line)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="stage")
    p = sub.add_parser("plan")
    p.add_argument("--pdf-dir", type=Path)
    a = sub.add_parser("apply")
    a.add_argument("--confirm", required=True)
    a.add_argument("--pdf-dir", type=Path, required=True)
    a.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            if (args.stage or "plan") == "plan":
                _print_plan(build_plan(db, getattr(args, "pdf_dir", None)))
                print("READ-ONLY: nothing was changed.")
            else:
                if args.report.exists():
                    raise RuntimeError(f"{args.report} already exists — nothing was changed")
                args.report.parent.mkdir(parents=True, exist_ok=True)
                report = apply_plan(db, args.confirm, args.pdf_dir)
                args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"new versions: {[v['number'] for v in report['versions']]}; cancelled {len(report['cancelled'])}; "
                      f"finished by time {len(report['finished_by_time'])}; report {args.report}")
    except RuntimeError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
