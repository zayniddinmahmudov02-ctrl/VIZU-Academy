"""B1 Lesen: marks every key as checked against its text, corrects the few keys that need it and publishes the tasks.

Owner order of 2026-11-30 ("confirm all Lesen answers, mark them according to the text"). All 88 tasks / questions were compared with their
texts; FIXES lists the only changes. Everything else keeps its key and is only marked as verified (Admin → Lösung).

    python -m app.scripts.b1_lesen_keys plan
    python -m app.scripts.b1_lesen_keys apply --confirm <plan id>

`plan` only reads. The plan id covers every key as it is now and as it will be: if anything changed in between, `apply` refuses.
Student attempts are never changed or deleted.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.answer_key_review import REVIEW_VERIFIED, AnswerKeyReview
from app.models.lesson_skill import LessonSkillAttempt
from app.models.reading import Reading
from app.scripts import import_vizu_deutsch_a1 as importer
from app.services.lesson_skills import loesung
from app.services.lesson_skills.admin import admin_question, validate_questions

NOTE = "Am Text geprüft (Claude, Auftrag des Inhabers 2026-11-30)."

_WEIL = ["weil", "da"]
_DESHALB = ["deshalb", "deswegen", "aus diesem Grund"]


def _gaps(**gaps) -> dict:
    """{"g<id>": {...}} -> {"gaps": {"<id>": {...}}}"""
    return {"gaps": {k[1:]: v for k, v in gaps.items()}}


def _accept(*words: str) -> dict:
    return {"accepted": list(words)}


def _choice(answer: list[str], *others: str) -> dict:
    return {"accepted": answer, "options": sorted([answer[0], *others])}


def _konnektor(accepted: list[str], note: str | None = None) -> dict:
    explanation = " / ".join(accepted) + (f" — {note}" if note else "")
    return {**_gaps(g1=_accept(*accepted)), "explanation": explanation}


_WRONG_IN_BOOK = "das Verb steht am Satzende. Die im Buch gedruckte Lösung „{}“ passt grammatisch nicht."

# content_id -> question number -> change. "gaps" merges into the gap config, "text" replaces the gap text, "accepted" the short answers.
FIXES: dict[str, dict[int, dict]] = {
    # book p.13: two printed answers are ungrammatical (2 and 7); the other gaps also take the equivalent connectors
    "vizu-b1-l01-lesen-02#1": {
        1: _konnektor(_WEIL),
        2: _konnektor(_WEIL, _WRONG_IN_BOOK.format("denn")),
        3: _konnektor(_DESHALB),
        5: _konnektor(["da", "weil"]),
        6: _konnektor(["deswegen", "deshalb", "aus diesem Grund"]),
        7: _konnektor(_WEIL, _WRONG_IN_BOOK.format("aus diesem Grund")),
        8: _konnektor(_WEIL),
        10: _konnektor(_DESHALB),
    },
    # free text: more ways to write the same answer
    "vizu-b1-l03-lesen-01#1": {2: {"accepted": [
        "die nächsten Tage", "in den nächsten Tagen", "nächste Tage", "die nächsten Tage mal", "in den nächsten Tagen mal",
        "bis in den nächsten Tagen", "innerhalb der nächsten Tage", "in den nächsten paar Tagen"]}},
    "vizu-b1-l04-lesen-01#1": {6: _gaps(g18=_accept("wiedergesehen", "wieder gesehen"), g23=_accept("kennengelernt", "kennen gelernt"))},
    # the book's crossword (letter boxes) cannot be shown: a choice per sentence instead of guessing the word
    "vizu-b1-l05-lesen-02#1": {
        1: _gaps(g1=_choice(["Studium"], "Gastland", "Religion", "Höflichkeit")),
        2: _gaps(g1=_choice(["Herausforderungen"], "Religion", "Gastland", "Begrüßung")),
        3: _gaps(g1=_choice(["Gastland"], "Begrüßung", "Unterschiede", "Leistungen")),
        4: _gaps(g1=_choice(["Unterschiede"], "Religion", "Studium", "Gastland")),
        5: _gaps(g1=_choice(["Pünktlichkeit"], "Gastland", "Unterschiede", "Studium")),
        6: _gaps(g1=_choice(["Höflichkeit"], "Gastland", "Studium", "Unterschiede")),
        7: _gaps(g1=_choice(["Leistungen"], "Gastland", "Höflichkeit", "Studium")),
        8: _gaps(g1=_choice(["Religion"], "Gastland", "Pünktlichkeit", "Höflichkeit")),
        9: _gaps(g1=_choice(["Begrüßung"], "Religion", "Pünktlichkeit", "Leistungen")),
    },
    "vizu-b1-l06-lesen-02#1": {1: _gaps(g10=_accept("geflogen", "gefahren"))},
    "vizu-b1-l07-lesen-02#1": {1: _gaps(g2=_accept("liegt", "lag"), g8=_accept("verzeichnet", "verzeichnete"))},
    # the printed letter fragments stood inside the sentence and hid what to type
    "vizu-b1-l10-lesen-03#1": {
        1: {"text": "sich auf den Weg [[1]] (M A C H …)"},
        2: {"text": "von Räubern [[1]] werden (… F A L L E N)"},
        3: {"text": "einen Fluss [[1]] (Ü … Q U …)"},
        4: {"text": "andere Länder [[1]] (K E N N …)"},
        6: {"text": "den Urlaub an der Küste [[1]] (V …)"},
        7: {"text": "auf einer Forschungsreise alles [[1]] (D O K …)"},
        8: {"text": "auf Berge [[1]] (K L …)"},
        9: {"text": "sich im Urlaub [[1]] (E …)"},
    },
}


def changed_config(config: dict | None, fix: dict) -> dict | None:
    if not any(k in fix for k in ("gaps", "text", "accepted")):
        return config
    out = copy.deepcopy(config or {})
    for gap_id, change in fix.get("gaps", {}).items():
        if gap_id not in out.get("gaps", {}):
            raise ValueError(f"gap {gap_id} does not exist")
        out["gaps"][gap_id] = {**out["gaps"][gap_id], **change}
    if "text" in fix:
        out["text"] = fix["text"]
    if "accepted" in fix:
        out["accepted"] = fix["accepted"]
    return out


def lesen_tasks(db) -> list[tuple[int, Reading]]:
    importer.set_level("B1")
    out = []
    for n in range(1, 21):
        lesson = importer.lesson_of(db, n)
        if lesson is None:
            continue
        rows = db.scalars(select(Reading).where(Reading.lesson_id == lesson.id, Reading.content_id.like("vizu-b1-%")))
        out.extend((n, r) for r in sorted(rows, key=lambda r: (r.order_index, r.content_id)))
    return out


def build_plan(db) -> dict:
    tasks, problems, seen = [], [], set()
    for n, task in lesen_tasks(db):
        seen.add(task.content_id)
        fixes = FIXES.get(task.content_id, {})
        questions = loesung._sorted_questions(task)
        if not questions:
            problems.append(f"{task.content_id}: no questions")
        unknown = set(fixes) - set(range(1, len(questions) + 1))
        if unknown:
            problems.append(f"{task.content_id}: no question {sorted(unknown)}")
        rows = []
        for number, q in enumerate(questions, start=1):
            fix = fixes.get(number, {})
            try:
                config = changed_config(q.config, fix)
                explanation = fix.get("explanation", q.explanation)
                clean = validate_questions([{**admin_question(q), "config": config, "explanation": explanation}])[0]
            except (ValueError, HTTPException) as exc:
                problems.append(f"{task.content_id} question {number}: {getattr(exc, 'detail', exc)}")
                continue
            if fix:
                config, explanation = clean["config"], clean["explanation"]
            changed = config != q.config or explanation != q.explanation
            rows.append({"question": q, "number": number, "config": config, "explanation": explanation, "changed": changed,
                         "before": loesung.fingerprint(q)})
        tasks.append({"lesson": n, "task": task, "questions": rows})
    problems += [f"{cid}: task is missing" for cid in sorted(set(FIXES) - seen)]
    digest = [[t["task"].content_id, t["task"].is_published,
               [[r["number"], r["before"], r["config"] if r["changed"] else None, r["explanation"] if r["changed"] else None]
                for r in t["questions"]]] for t in tasks]
    plan_id = hashlib.sha256(json.dumps(digest, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:12]
    return {"id": plan_id, "tasks": tasks, "problems": problems}


def attempts_of(db, task: Reading) -> int:
    ids = {str(q.id) for q in task.questions}
    rows = db.scalars(select(LessonSkillAttempt.answers).where(
        LessonSkillAttempt.lesson_id == task.lesson_id, func.lower(LessonSkillAttempt.skill) == "lesen"))
    return sum(1 for answers in rows if ids & set(answers or {}))


def report(db, plan: dict) -> None:
    for t in plan["tasks"]:
        changed = [r for r in t["questions"] if r["changed"]]
        state = "already published" if t["task"].is_published else "publish"
        print(f"L{t['lesson']:<2} {t['task'].content_id:<26} {len(t['questions']):>2} questions  {state}"
              + (f"  | {len(changed)} changed: {', '.join(str(r['number']) for r in changed)}" if changed else ""))
        if changed:
            print(f"      attempts of students on this task: {attempts_of(db, t['task'])}")
    total = sum(len(t["questions"]) for t in plan["tasks"])
    changed = sum(r["changed"] for t in plan["tasks"] for r in t["questions"])
    to_publish = sum(not t["task"].is_published for t in plan["tasks"])
    print(f"{len(plan['tasks'])} tasks, {total} questions: {changed} changed, all marked verified, {to_publish} to publish")
    for p in plan["problems"]:
        print(f"  PROBLEM {p}")
    print(f"plan id: {plan['id']}")


def apply(db, plan: dict) -> dict:
    now = datetime.now(timezone.utc)
    changes, published = [], []
    for t in plan["tasks"]:
        task = t["task"]
        reviews = loesung._reviews(db, "lesen", [r["question"].id for r in t["questions"]])
        states = []
        for r in t["questions"]:
            q = r["question"]
            if r["changed"]:
                before = {"config": q.config, "explanation": q.explanation}
                q.config, q.explanation = r["config"], r["explanation"]
                flag_modified(q, "config")
                changes.append({"content_id": task.content_id, "question": r["number"], "before": before})
                db.flush()
            review = reviews.get(q.id)
            if review is None:
                review = AnswerKeyReview(reading_question_id=q.id, status=REVIEW_VERIFIED)
                db.add(review)
            review.status = REVIEW_VERIFIED
            review.key_fingerprint = loesung.fingerprint(q)
            review.note = NOTE
            review.reviewed_by = None  # system: the note says who checked
            review.reviewed_at = now
            states.append(loesung.question_state(q, review))
        check = loesung.validation("lesen", task, states)
        if not check["ready"]:
            raise SystemExit(f"{task.content_id} is not ready: {check['problems']} — nothing written")
        if not task.is_published:
            task.is_published = True
            published.append(task.content_id)
    db.commit()
    write_audit(db, None, "b1_lesen_keys_verified", details=json.dumps(
        {"plan": plan["id"], "tasks": len(plan["tasks"]), "published": len(published),
         "changed": [f"{c['content_id']}:{c['question']}" for c in changes]}, ensure_ascii=False)[:8000])
    return {"changes": changes, "published": published}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("plan", "apply"))
    parser.add_argument("--confirm", help="plan id from `plan`")
    parser.add_argument("--report", help="apply: write the replaced keys and the published ids to this JSON file")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        plan = build_plan(db)
        report(db, plan)
        if args.mode == "plan":
            return 1 if plan["problems"] else 0
        if plan["problems"] or args.confirm != plan["id"]:
            print("Nothing written: fix the problems / pass the current plan id with --confirm.")
            return 1
        result = apply(db, plan)
        if args.report:
            with open(args.report, "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=1)
        print(f"APPLIED: {len(result['changes'])} keys changed, {len(result['published'])} tasks published")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
