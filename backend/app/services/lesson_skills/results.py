"""Per-lesson skill results: Frage des Themas, Grammatik, Lesen, Hören,
Schreiben, Sprechen, Wortschatz and the Yakuniy Test.

Every skill is a 0-100 score. Overall = weighted average of the REQUIRED
skills the lesson actually has (a skill without content is left out).
Default (course.result_config NULL): Lesen 15, Hören 15, Schreiben 15,
Sprechen 15, Grammatik 10, Wortschatz 10, Yakuniy Test 20 — the weights of
the skills a lesson has are rescaled proportionally. Frage des Themas is a
voice answer without a fixed rubric: its status is reported, it is not
required by default. Admins can change weights and required skills per
course (level). The overall result is FINAL only when every required skill
is graded; until then an INTERIM value is reported with the exact method —
a skill that is not done yet is never counted as 0."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.lesson_skill import (
    SKILL_GRAMMATIK,
    SKILL_HOEREN,
    SKILL_LESEN,
    SKILL_SCHREIBEN,
    SKILL_UEBUNGEN,
    SKILL_WORTSCHATZ,
    SKILL_YAKUNIY,
    TASK_KIND_FRAGE,
    TASK_KIND_SPRECHEN,
)
from app.models.speaking import Speaking
from app.models.student_speaking import StudentSpeaking
from app.models.student_writing import StudentWriting
from app.models.writing import WRITING_COMPETENCY_SCHREIBEN, Writing, writing_competency_filter
from app.services.lesson_skills import skill_tests as tests
from app.services.lms import lesson_batch

NOT_AVAILABLE = "not_available"
NOT_STARTED = "not_started"
IN_PROGRESS = "in_progress"
PENDING_EVALUATION = "pending_evaluation"
EVALUATION_FAILED = "evaluation_failed"
COMPLETED = "completed"

SUBMISSION_STATUS = {
    None: NOT_STARTED,
    "DRAFT": IN_PROGRESS,
    "NEEDS_REVISION": IN_PROGRESS,
    "SUBMITTED": PENDING_EVALUATION,
    "EVALUATING": PENDING_EVALUATION,
    "EVALUATION_FAILED": EVALUATION_FAILED,
    "GRADED": COMPLETED,
}


# lesson order
# "uebungen" (VIZU LMS Übungen) only counts in lessons that have such sets —
# a skill without content is always left out of the overall result.
SKILL_KEYS = ("frage", "grammatik", "lesen", "hoeren", "schreiben", "sprechen", "wortschatz", "uebungen", "yakuniy")
DEFAULT_WEIGHTS = {"frage": 0, "grammatik": 10, "lesen": 15, "hoeren": 15, "schreiben": 15, "sprechen": 15, "wortschatz": 10, "uebungen": 10, "yakuniy": 20}
DEFAULT_REQUIRED = [k for k in SKILL_KEYS if k != "frage"]
DEFAULT_RESULT_CONFIG = {"weights": dict(DEFAULT_WEIGHTS), "required": list(DEFAULT_REQUIRED)}


def _mean(values: list[int]) -> int | None:
    return tests.round_half_up(sum(values) / len(values)) if values else None


def validate_result_config(config) -> dict:
    """{"weights": {skill: 0-100}, "required": [skill, ...]}; raises ValueError."""
    if config is None:
        return {"weights": dict(DEFAULT_WEIGHTS), "required": list(DEFAULT_REQUIRED)}
    if not isinstance(config, dict):
        raise ValueError("result_config must be an object")
    weights = config.get("weights") or {}
    required = config.get("required")
    if not isinstance(weights, dict) or not isinstance(required, list):
        raise ValueError("result_config needs 'weights' and 'required'")
    clean_w = {}
    for k in SKILL_KEYS:
        try:
            w = int(weights.get(k, DEFAULT_WEIGHTS[k]))
        except (TypeError, ValueError):
            raise ValueError(f"weight of {k} must be a number") from None
        if not 0 <= w <= 100:
            raise ValueError(f"weight of {k} must be 0-100")
        clean_w[k] = w
    clean_r = [k for k in SKILL_KEYS if k in required]
    if not clean_r:
        raise ValueError("at least one skill must be required")
    if any(clean_w[k] == 0 for k in clean_r):
        raise ValueError("a required skill needs a weight above 0")
    return {"weights": clean_w, "required": clean_r}


def lesson_result_config(db: Session, lesson_id: UUID) -> dict:
    from app.models.course import Course
    from app.models.lesson import Lesson
    from app.models.module import Module

    lesson = db.get(Lesson, lesson_id)
    module = db.get(Module, lesson.module_id) if lesson else None
    course = db.get(Course, module.course_id) if module else None
    try:
        return validate_result_config(course.result_config if course else None)
    except ValueError:
        return validate_result_config(None)


def _lesen(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    if not tests.lesen_questions(db, lesson_id):
        return {"available": False, "status": NOT_AVAILABLE, "score": None}
    s = tests.summary(tests.attempts(db, user_id, lesson_id, SKILL_LESEN))
    status = COMPLETED if s["best_score"] is not None else (IN_PROGRESS if s["in_progress_attempt_id"] else NOT_STARTED)
    return {
        "available": True,
        "status": status,
        "score": s["best_score"],
        "attempts": s["attempts_count"],
        "last_score": s["last_score"],
        "submitted_at": s["last_submitted_at"],
        "can_retry": True,
    }


def _hoeren(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    listenings = [lst for lst in tests.lesson_listenings(db, lesson_id) if lst.questions and tests.has_audio(lst)]
    if not listenings:
        return {"available": False, "status": NOT_AVAILABLE, "score": None}
    tasks, bests, attempts_total, last = [], [], 0, None
    for lst in listenings:
        s = tests.summary(tests.attempts(db, user_id, lesson_id, SKILL_HOEREN, lst.id))
        attempts_total += s["attempts_count"]
        if s["best_score"] is not None:
            bests.append(s["best_score"])
        if s["last_submitted_at"] and (last is None or s["last_submitted_at"] > last):
            last = s["last_submitted_at"]
        tasks.append({"id": lst.id, "title": lst.title, "best_score": s["best_score"], "attempts": s["attempts_count"]})
    done = len(bests) == len(listenings)
    return {
        "available": True,
        "status": COMPLETED if done else (IN_PROGRESS if bests or attempts_total else NOT_STARTED),
        "score": _mean(bests),
        "interim": not done and bool(bests),
        "attempts": attempts_total,
        "submitted_at": last,
        "tasks": tasks,
        "can_retry": True,
    }


def _graded_tasks(task_rows, subs_by_task: dict) -> dict:
    if not task_rows:
        return {"available": False, "status": NOT_AVAILABLE, "score": None}
    tasks, scores, statuses = [], [], []
    submitted_at = evaluated_at = None
    for task in task_rows:
        sub = subs_by_task.get(str(task.id))
        state = SUBMISSION_STATUS.get(sub.status if sub else None, IN_PROGRESS)
        statuses.append(state)
        if state == COMPLETED and sub.score is not None:
            scores.append(max(0, min(100, sub.score)))
        if sub and sub.submitted_at and (submitted_at is None or sub.submitted_at > submitted_at):
            submitted_at = sub.submitted_at
        if sub and sub.evaluated_at and (evaluated_at is None or sub.evaluated_at > evaluated_at):
            evaluated_at = sub.evaluated_at
        attempts_used = (sub.attempt_count or (1 if sub and sub.submitted_at else 0)) if sub else 0
        tasks.append(
            {
                "id": task.id,
                "title": task.title,
                "status": state,
                "score": sub.score if (sub and state == COMPLETED) else None,
                "attempts": attempts_used,
                "max_attempts": task.max_attempts,
                "ai_evaluation": task.ai_evaluation_enabled,
                "can_resubmit": bool(task.ai_evaluation_enabled and state in (COMPLETED, EVALUATION_FAILED, IN_PROGRESS, NOT_STARTED) and attempts_used < task.max_attempts),
            }
        )
    if all(s == COMPLETED for s in statuses):
        status = COMPLETED
    elif any(s == PENDING_EVALUATION for s in statuses):
        status = PENDING_EVALUATION
    elif any(s == EVALUATION_FAILED for s in statuses):
        status = EVALUATION_FAILED
    elif all(s == NOT_STARTED for s in statuses):
        status = NOT_STARTED
    else:
        status = IN_PROGRESS
    return {
        "available": True,
        "status": status,
        "score": _mean(scores),
        "interim": status != COMPLETED and bool(scores),
        "attempts": sum(t["attempts"] for t in tasks),
        "submitted_at": submitted_at,
        "evaluated_at": evaluated_at,
        "tasks": tasks,
        "can_retry": any(t["can_resubmit"] for t in tasks),
    }


def _submissions(db: Session, model, task_column, user_id: UUID, lesson_id: UUID, task_ids: list):
    """The student's submissions for these tasks (a level page reads all of the student's submissions once)."""
    every = lesson_batch.shared(db, ("submissions", model.__tablename__, user_id), lesson_id, lambda: list(db.scalars(select(model).where(model.user_id == user_id))))
    if every is None:
        return db.scalars(select(model).where(model.user_id == user_id, task_column.in_(task_ids)))
    return every


def _writing_tasks(db: Session, user_id: UUID, lesson_id: UUID, competency: str) -> dict:
    statement = select(Writing).where(Writing.is_published.is_(True), writing_competency_filter(competency)).order_by(Writing.order_index)
    rows = lesson_batch.rows(db, ("writings", competency), statement, Writing.lesson_id, lesson_id)
    subs = {str(s.writing_id): s for s in _submissions(db, StudentWriting, StudentWriting.writing_id, user_id, lesson_id, [w.id for w in rows])} if rows else {}
    return _graded_tasks(rows, subs)


def _schreiben(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    """Free writing tasks of the Schreiben competency (teacher / AI graded)
    plus the auto-graded Schreiben practice sets (word bank, gap texts). With
    both, Schreiben is completed when both parts are, and its score is the
    mean of the two parts. Written tasks of Grammatik / Wortschatz / Lesen
    (writings.competency) count there, never here."""
    return _merge_parts(_writing_tasks(db, user_id, lesson_id, WRITING_COMPETENCY_SCHREIBEN), _exercise_skill(db, user_id, lesson_id, SKILL_SCHREIBEN))


def _merge_parts(a: dict, b: dict) -> dict:
    if not b["available"]:
        return a
    if not a["available"]:
        return b
    statuses = (a["status"], b["status"])
    if all(s == COMPLETED for s in statuses):
        status = COMPLETED
    elif PENDING_EVALUATION in statuses:
        status = PENDING_EVALUATION
    elif EVALUATION_FAILED in statuses:
        status = EVALUATION_FAILED
    elif all(s == NOT_STARTED for s in statuses):
        status = NOT_STARTED
    else:
        status = IN_PROGRESS
    scores = [p["score"] for p in (a, b) if p["score"] is not None]
    times = [t for t in (a.get("submitted_at"), b.get("submitted_at")) if t]
    return {
        "available": True,
        "status": status,
        "score": _mean(scores),
        "interim": status != COMPLETED and bool(scores),
        "attempts": (a.get("attempts") or 0) + (b.get("attempts") or 0),
        "submitted_at": max(times) if times else None,
        "evaluated_at": a.get("evaluated_at") or b.get("evaluated_at"),
        "tasks": [*a.get("tasks", []), *b.get("tasks", [])],
        "can_retry": bool(a.get("can_retry") or b.get("can_retry")),
    }


def _sprechen(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    return _speaking_kind(db, user_id, lesson_id, TASK_KIND_SPRECHEN)


def _speaking_kind(db: Session, user_id: UUID, lesson_id: UUID, kind: str) -> dict:
    statement = select(Speaking).where(Speaking.is_published.is_(True), Speaking.task_kind == kind).order_by(Speaking.order_index)
    rows = lesson_batch.rows(db, ("speakings", kind), statement, Speaking.lesson_id, lesson_id)
    subs = {str(s.speaking_id): s for s in _submissions(db, StudentSpeaking, StudentSpeaking.speaking_id, user_id, lesson_id, [s.id for s in rows])} if rows else {}
    return _graded_tasks(rows, subs)


def _frage(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    """Frage des Themas: a voice answer. Scored only if the task has an AI
    rubric or a teacher grades it — never an invented score."""
    out = _speaking_kind(db, user_id, lesson_id, TASK_KIND_FRAGE)
    if out["available"]:
        out["submitted"] = out["status"] in (PENDING_EVALUATION, COMPLETED, EVALUATION_FAILED)
    return out


def _exercise_skill(db: Session, user_id: UUID, lesson_id: UUID, skill: str) -> dict:
    """Grammatik / Wortschatz practice, Yakuniy Test: mean of the best score of
    every published exercise set; COMPLETED once each set has been done."""
    from app.services.lesson_skills import exercises

    sets = [ex for ex in exercises.published_exercises(db, lesson_id, skill) if exercises.gradable_questions(ex)]
    if not sets:
        return {"available": False, "status": NOT_AVAILABLE, "score": None}
    tasks, bests, attempts_total, last = [], [], 0, None
    for ex in sets:
        s = tests.summary(tests.attempts(db, user_id, lesson_id, skill, exercise_id=ex.id))
        attempts_total += s["attempts_count"]
        if s["best_score"] is not None:
            bests.append(s["best_score"])
        if s["last_submitted_at"] and (last is None or s["last_submitted_at"] > last):
            last = s["last_submitted_at"]
        tasks.append({"id": ex.id, "title": ex.title, "best_score": s["best_score"], "attempts": s["attempts_count"]})
    done = len(bests) == len(sets)
    return {
        "available": True,
        "status": COMPLETED if done else (IN_PROGRESS if bests or attempts_total else NOT_STARTED),
        "score": _mean(bests),
        "interim": not done and bool(bests),
        "attempts": attempts_total,
        "submitted_at": last,
        "tasks": tasks,
        "can_retry": True,
    }


SKILL_NAMES = {
    "frage": "Frage des Themas",
    "grammatik": "Grammatik",
    "lesen": "Lesen",
    "hoeren": "Hören",
    "schreiben": "Schreiben",
    "sprechen": "Sprechen",
    "wortschatz": "Wortschatz",
    "uebungen": "Übungen",
    "yakuniy": "Abschlusstest",
}


def overall(skills: dict, config: dict | None = None) -> dict:
    config = config or validate_result_config(None)
    weights, required_keys = config["weights"], config["required"]
    required = {k: v for k, v in skills.items() if v["available"] and k in required_keys}
    base = {"weights": {k: weights[k] for k in required}, "required": list(required)}
    if not required:
        return {"status": NOT_AVAILABLE, "score": None, "method": None, "graded_skills": 0, "required_skills": 0, **base}
    graded = {k: v for k, v in required.items() if v["status"] == COMPLETED and v["score"] is not None}
    n, m = len(graded), len(required)
    equal = len({weights[k] for k in required}) == 1

    def weighted(items: dict) -> int:
        total = sum(weights[k] for k in items)
        return tests.round_half_up(sum(v["score"] * weights[k] for k, v in items.items()) / total)

    def formula(items) -> str:
        names = [SKILL_NAMES.get(k, k) for k in items]
        if equal:
            return f"({' + '.join(names)}) / {len(names)}"
        total = sum(weights[k] for k in items)
        return f"({' + '.join(f'{SKILL_NAMES.get(k, k)}×{weights[k]}' for k in items)}) / {total}"

    if n == m:
        return {"status": "final", "score": weighted(graded), "method": formula(required), "graded_skills": n, "required_skills": m, **base}
    if n == 0:
        return {"status": NOT_STARTED, "score": None, "method": None, "graded_skills": 0, "required_skills": m, **base}
    return {
        "status": "interim",
        "score": weighted(graded),
        "method": f"interim: {formula(graded)} — {n} of {m} required skills graded",
        "graded_skills": n,
        "required_skills": m,
        **base,
    }


def lesson_skill_results(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    # each competency counts its own written tasks (writings.competency) next to its graded sets
    skills = {
        "frage": _frage(db, user_id, lesson_id),
        "grammatik": _merge_parts(_exercise_skill(db, user_id, lesson_id, SKILL_GRAMMATIK), _writing_tasks(db, user_id, lesson_id, "GRAMMATIK")),
        "lesen": _merge_parts(_lesen(db, user_id, lesson_id), _writing_tasks(db, user_id, lesson_id, "LESEN")),
        "hoeren": _hoeren(db, user_id, lesson_id),
        "schreiben": _schreiben(db, user_id, lesson_id),
        "sprechen": _sprechen(db, user_id, lesson_id),
        "wortschatz": _merge_parts(_exercise_skill(db, user_id, lesson_id, SKILL_WORTSCHATZ), _writing_tasks(db, user_id, lesson_id, "WORTSCHATZ")),
        "uebungen": _exercise_skill(db, user_id, lesson_id, SKILL_UEBUNGEN),
        "yakuniy": _exercise_skill(db, user_id, lesson_id, SKILL_YAKUNIY),
    }
    return {"lesson_id": lesson_id, "skills": skills, "overall": overall(skills, lesson_result_config(db, lesson_id))}
