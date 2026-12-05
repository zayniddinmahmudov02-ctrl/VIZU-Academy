"""Sprechen evaluation by a person — teacher or Super Admin — in the 4-Teil scheme (owner 2026-12-05).

Teil 1.1 0–5, Teil 1.2 0–5, Teil 2 0–5, Teil 3 0–6; the raw score is the server's sum (0–21, steps of 0.5) and becomes the 0–75 section score
with the SAME official Speaking table the AI path uses (multilevel_exam_service.convert_raw) — there is no second scale and no proportional
formula. Nothing the client sends is trusted: every Teil is validated here (multilevel_scoring.validate_teil_points), the total and the
converted score are computed here.

What one evaluation writes (one transaction, attempt locked):
* mock_speaking_teil_scores — the four Teil rows (points, max, Teil comment, evaluator, role, time), updated in place on a re-evaluation;
* mock_attempt_sections — override_score = the converted score (so an AI run can never replace a person's evaluation, it only updates
  auto_score), score_source MANUAL, graded_by / graded_at (evaluator, date), feedback (the overall comment), level;
* ai_evaluations (kind ML_SECTION, source MANUAL_OVERRIDE) — old / new score, raw, Teil points, reason, evaluator: the history;
* the attempt total / level / status (exam._recompute), the audit log.
Who may re-evaluate: a Super Admin always; a teacher only a section that has no person's score yet or one they evaluated themselves — a
colleague's or an admin's evaluation is never replaced silently (409). Goethe A1 keeps its own 0–12 rules and is refused here.

Reading: evaluation_view() builds the same shape the AI explanation has (raw, raw_max, converted, teile …, so the existing result views show it)
with score_source MANUAL, the evaluator's name and the date; the evaluator's user id only goes to staff."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.security.roles import UserRole
from app.models.mock_attempt_section import MockAttemptSection
from app.models.mock_speaking_teil_score import MockSpeakingTeilScore
from app.models.user import User
from app.services.mock_exam import multilevel_exam_service as exam
from app.services.mock_exam import multilevel_scoring as scoring
from app.services.study_groups.access import display_name

MAX_FEEDBACK = 4000
MAX_TEIL_FEEDBACK = 1500
EVALUATOR_ROLES = (UserRole.TEACHER, UserRole.SUPER_ADMIN)
REASON = "Teil-Bewertung (Sprechen: 1.1 / 1.2 / 2 / 3)"


def teil_title(key: str) -> str:
    return f"Teil {key}"


def rows_of(db: Session, section_ids: list) -> dict:
    """{section id: [teil rows in the official order]} for many sections in one query."""
    out: dict = {}
    if not section_ids:
        return out
    order = {k: i for i, (k, _) in enumerate(scoring.SPRECHEN_TEILE)}
    for r in db.scalars(select(MockSpeakingTeilScore).where(MockSpeakingTeilScore.section_id.in_(section_ids))):
        out.setdefault(r.section_id, []).append(r)
    for rows in out.values():
        rows.sort(key=lambda r: order.get(r.teil_key, 99))
    return out


def has_evaluation(db: Session, section_id) -> bool:
    return bool(rows_of(db, [section_id]).get(section_id))


def _percentage(points: float, maximum: float) -> float:
    return round(points * 100 / maximum, 1) if maximum else 0.0


def teile_view(rows: list[MockSpeakingTeilScore]) -> list[dict]:
    return [{"teil": r.teil_key, "title": teil_title(r.teil_key), "score": float(r.points), "max": float(r.max_points),
             "percentage": _percentage(float(r.points), float(r.max_points)), "explanation": r.feedback or "", "criteria": [],
             "strengths": [], "mistakes": [], "recommendations": [], "answered": True} for r in rows]


def evaluation_view(db: Session, s: MockAttemptSection, audience: str = "student", rows: list | None = None) -> dict | None:
    """The person's evaluation of a Sprechen section in the shape of the AI explanation. None when nobody evaluated it per Teil, or when the
    evaluation was taken back (the Super Admin cleared the override: the AI / rule score counts again, the rows are only history).
    The evaluator's name is the teacher's / admin's display name (as in My Teacher / Groups); only audience "staff" also gets the user id.
    `superseded`: the score that counts (the section's override) is not what the Teil points convert to any more — the Super Admin set a
    free score afterwards; the Teil points are shown as they were given and `converted` is the score that counts."""
    rows = rows if rows is not None else rows_of(db, [s.id]).get(s.id)
    if not rows or s.override_score is None:
        return None
    evaluator = db.get(User, rows[0].evaluator_id) if rows[0].evaluator_id else None
    raw = round(sum(float(r.points) for r in rows), 1)
    settings = exam.get_settings(db)
    version = scoring.get_scoring_scale_version(settings)
    converted = s.override_score
    staff = audience == "staff"
    who = {"name": display_name(evaluator) if evaluator else None, "role": rows[0].evaluator_role,
           **({"id": evaluator.id} if staff and evaluator else {})}
    return {"scheme": scoring.SPRECHEN_SCHEME, "raw": raw, "raw_max": scoring.SPRECHEN_RAW_MAX, "converted": converted,
            "teile": teile_view(rows), "summary": s.feedback or "", "strengths": [], "mistakes": [], "recommendations": [], "limitations": [],
            "conversion_missing": False, "scale_version": version, "max_converted": exam.SECTION_MAX,
            "needs_admin": False, "normalization": [], "evaluated_at": max(r.evaluated_at for r in rows), "score_source": "MANUAL",
            "evaluator": who, "feedback": s.feedback, "superseded": exam.convert_raw("SPRECHEN", raw, settings) != converted,
            "raw_score": raw, "max_raw_score": scoring.SPRECHEN_RAW_MAX, "converted_score": converted, "max_converted_score": exam.SECTION_MAX,
            "scoring_scale_version": version}


def _text(value, limit: int, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise exam._err(422, f"{field}_INVALID")
    cleaned = "".join(ch for ch in value if ch in "\n\t" or ord(ch) >= 32).strip()
    if len(cleaned) > limit:
        raise exam._err(422, f"{field}_TOO_LONG: at most {limit} characters")
    return cleaned or None


def _teil_notes(teil_feedback) -> dict[str, str | None]:
    if teil_feedback is None:
        return {}
    if not isinstance(teil_feedback, dict):
        raise exam._err(422, "TEIL_FEEDBACK_INVALID")
    notes = {}
    for key, value in teil_feedback.items():
        if str(key) not in scoring.SPRECHEN_TEIL_MAX:
            raise exam._err(422, f"TEIL_UNKNOWN:{key}")
        notes[str(key)] = _text(value, MAX_TEIL_FEEDBACK, "TEIL_FEEDBACK")
    return notes


def evaluate(db: Session, evaluator: User, attempt_id, points, feedback=None, teil_feedback=None, ip: str | None = None) -> dict:
    """Store a person's Teil-by-Teil evaluation of the Sprechen section of an attempt (see the module docstring). The caller has already
    checked that this evaluator may see the attempt (teacher scope); the role and every number are checked here again.
    Returns {"attempt_id", "section_id", "teile", "raw", "raw_max", "converted", "score", "attempt_status", "total_score"}."""
    from app.models.lesson_skill import EVAL_SOURCE_OVERRIDE, EVAL_SUCCEEDED, AiEvaluation

    if evaluator.role not in EVALUATOR_ROLES:
        raise exam._err(403, "EVALUATOR_ROLE_REQUIRED")
    try:
        teile, raw = scoring.validate_teil_points(points)
    except ValueError as exc:
        code, _, key = str(exc).partition(":")
        maximum = scoring.SPRECHEN_TEIL_MAX.get(key)
        hint = f" — {teil_title(key)} allows 0–{maximum:g} in steps of 0.5" if maximum is not None and code in ("TEIL_ABOVE_MAX", "TEIL_STEP", "TEIL_NEGATIVE") else ""
        raise exam._err(422, f"{code}:{key}{hint}") from None
    overall = _text(feedback, MAX_FEEDBACK, "FEEDBACK")
    notes = _teil_notes(teil_feedback)
    settings = exam.get_settings(db)
    converted = exam.convert_raw("SPRECHEN", raw, settings)
    if converted is None:
        raise exam._err(422, "CONVERSION_MISSING")

    attempt, s = exam._locked_section(db, attempt_id, "SPRECHEN")
    if exam._is_goethe(db, attempt.model_test_id):
        db.commit()
        raise exam._err(422, "SCHEME_NOT_FOR_GOETHE_A1")
    existing = {r.teil_key: r for r in db.scalars(select(MockSpeakingTeilScore).where(MockSpeakingTeilScore.section_id == s.id))}
    if evaluator.role != UserRole.SUPER_ADMIN and s.override_score is not None:
        # a person's score is on the section: a teacher may only replace their OWN evaluation — not a colleague's, not a free score of
        # the Super Admin (which also sets graded_by), not an old manual score without Teil rows
        own = s.graded_by == evaluator.id and all(r.evaluator_id == evaluator.id for r in existing.values())
        if not own:
            db.commit()
            raise exam._err(409, "ALREADY_EVALUATED_BY_OTHER")

    old_score, old_raw = s.score, round(sum(float(r.points) for r in existing.values()), 1) if existing else None
    now = exam._now()
    for key, maximum in scoring.SPRECHEN_TEILE:
        row = existing.get(key)
        if row is None:
            row = MockSpeakingTeilScore(section_id=s.id, teil_key=key)
            db.add(row)
        row.points, row.max_points, row.evaluated_at = teile[key], maximum, now
        row.evaluator_id, row.evaluator_role = evaluator.id, evaluator.role
        row.feedback = notes.get(key) if teil_feedback is not None else row.feedback
    s.override_score = converted
    s.graded_by, s.graded_at = evaluator.id, now
    if feedback is not None:
        s.feedback = overall
    exam._settle(s, exam.scoring_source(s))
    s.level = exam.section_level(s.score, settings)
    version = scoring.get_scoring_scale_version(settings)
    db.add(AiEvaluation(kind=exam.ML_SECTION_KIND, submission_id=s.id, user_id=attempt.user_id, source=EVAL_SOURCE_OVERRIDE, status=EVAL_SUCCEEDED,
                        score=converted, actor_id=evaluator.id,
                        result={"old_score": old_score, "new_score": s.score, "reason": REASON, "auto_score": s.auto_score, "cleared": False,
                                "section_type": "SPRECHEN", "attempt_id": str(attempt.id), "raw": raw, "raw_max": scoring.SPRECHEN_RAW_MAX,
                                "old_raw": old_raw, "max_converted": exam.SECTION_MAX, "scale_version": version, "normalization": None,
                                "score_source": "MANUAL", "scheme": scoring.SPRECHEN_SCHEME, "evaluator_role": evaluator.role,
                                "teile": [{"teil": k, "title": teil_title(k), "score": teile[k], "max": m} for k, m in scoring.SPRECHEN_TEILE]}))
    exam._recompute(db, attempt, settings)
    db.commit()
    write_audit(db, actor_id=str(evaluator.id), action="multilevel_speaking_teil_evaluation", target_user_id=str(attempt.user_id),
                details=f"attempt={attempt.id}; section={s.id}; teile={'/'.join(f'{teile[k]:g}' for k, _ in scoring.SPRECHEN_TEILE)}; raw={raw:g}/21; "
                        f"old={old_score}; new={s.score}; role={evaluator.role}", ip_address=ip)
    return {"attempt_id": attempt.id, "section_id": s.id, "teile": teile, "raw": raw, "raw_max": scoring.SPRECHEN_RAW_MAX, "converted": converted,
            "score": s.score, "attempt_status": attempt.status, "total_score": attempt.total_score}
