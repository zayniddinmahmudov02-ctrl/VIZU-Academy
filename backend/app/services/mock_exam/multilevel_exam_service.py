"""Multilevel exam mode (Vorbereitung → Multilevel, level "Multilevel B1–C1"): timed attempts, server-side scoring and
the automatic B1 / B2 / C1 result. The student never picks a level.

Flow: start an attempt (one open attempt per test and student; a finished one can be retaken, every attempt is kept)
→ open a section (Lesen, Hören, Schreiben, Sprechen; any order, one at a time) — the server sets the deadline from
Kompetenz.duration_minutes → save / change answers until the section is handed in or the deadline (+ GRACE_SECONDS)
passes → closing a section grades it on the server (Lesen / Hören: from the stored answers and keys; the client never
sends points). Schreiben / Sprechen get their 0–75 score from a teacher. Results and keys are shown only after all four
sections are closed.

Scoring (owner, 2026-11-28 — tables in multilevel_scoring.py): every section 0–75, total 0–300.
* Lesen / Hören: correct answers on the 35-question scale (Hören 30 → × 35 / 30, rounded half up) → the Lesen table (bands C1 28–35 → 65–75,
  B2 18–27 → 51–64, B1 10–17 → 38–50, below 0–9 → 0–37; admin-configurable).
* Schreiben / Sprechen: graded by the AI after the section is closed (multilevel_ai.py: Schreiben Teil 1.1 / 1.2 / 2 = 5 + 7 + 24 → the official
  36 → 75 table; Sprechen three tasks × 0–7 = raw 0–21 → the official Speaking table). Conversion only in convert_raw (multilevel_scoring
  speaking_raw_to_rating / writing_raw_to_rating); a raw score the Schreiben table does not cover waits for the Super Admin.
* The Super Admin may override any of the four section scores (reason required; old / new / reason / admin / time kept in ai_evaluations,
  kind ML_SECTION). An override wins and survives an AI re-run; it can be cleared again.
* Section level: admin-configurable bands (default below B1 0–37, B1 38–50, B2 51–64, C1 65–75). Overall level: admin setting `overall_rule` —
  AVERAGE (default since 2026-11-28 #3 = the owner's official rule, production had it already), UNCONFIRMED (UNGEKLAERT) or LOWEST; teachers
  also see the estimated level (average in the bands).
* Final result (owner 2026-11-28 #3, final_result): Final Score = (Listening + Reading + Writing + Speaking) / 4 → 0–75, half up
  (multilevel_scoring.final_score), CEFR level C1 65–75 / B2 51–64 / B1 38–50 / below B1 0–37, only when all four skills have a score (never
  0 for a missing one); B1 / B2 / C1 → an automatic certificate (multilevel_certificate, derived from the attempt), below B1 → none.
Settings live in app_settings["multilevel_scoring"]; changing them recomputes the stored results (audit log). `score_50` is no longer used
(the bands decide 50).

Goethe A1 Modelltests (goethe_a1, 2026-11-30) run on the same engine (same attempts, sections, timers, saving, AI worker, overrides). Only the
scoring differs there: a section score is the raw 0–12, the total 0–60 with Hören / Sprechen × 1.5, passed from 30 → certificate
(goethe_a1_certificate / goethe_a2_certificate / goethe_b1_certificate). Goethe B1 (goethe_b1, 2026-12-26) is the same engine. The Multilevel settings never apply to them."""

import json
import re
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.core.storage.protected_local import ProtectedMockExamSpeakingStorage
from app.core.utils.safe_html import sanitize_rich_if_html as _safe
from app.models.app_setting import AppSetting
from app.models.kompetenz import Kompetenz
from app.models.listening_content import ListeningContent
from app.models.mock_attempt_section import (
    AI_DONE,
    AI_NEEDS_ADMIN,
    AI_PENDING,
    SECTION_EXPIRED,
    SECTION_OPEN,
    SECTION_SUBMITTED,
    SOURCE_AI,
    SOURCE_AUTO,
    SOURCE_MANUAL,
    MockAttemptSection,
)
from app.models.mock_exam_level import MockExamLevel
from app.models.mock_question import TYPE_MULTIPLE_CHOICE, MockQuestion
from app.models.mock_question_answer import MockQuestionAnswer
from app.models.mock_speaking_submission import MockSpeakingSubmission
from app.models.mock_test_attempt import STATUS_CANCELLED, STATUS_GRADED, STATUS_IN_PROGRESS, STATUS_SUBMITTED, MockTestAttempt
from app.models.mock_writing_submission import MockWritingSubmission
from app.models.model_test import STATUS_PUBLISHED, ModelTest
from app.models.reading_content import ReadingContent
from app.models.speaking_task import SpeakingTask
from app.models.teil import Teil
from app.models.user import User
from app.models.writing_task import WritingTask
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import goethe_a1_certificate
from app.services.mock_exam import goethe_a2, goethe_a2_certificate
from app.services.mock_exam import goethe_b1, goethe_b1_certificate
from app.services.mock_exam import multilevel_certificate
from app.services.mock_exam import multilevel_scoring as scoring
from app.services.mock_exam.multilevel_service import LEVEL_TITLE
from app.services.vizu_pay.access import can_access_model_test, has_mock_reward_access

SECTIONS = ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"]
AUTO_SECTIONS = {"LESEN", "HOEREN"}
GRADED_SECTIONS = {"SCHREIBEN", "SPRECHEN"}
SECTION_MAX = 75
TOTAL_MAX = SECTION_MAX * len(SECTIONS)
GRACE_SECONDS = 30
# the exam time of every Multilevel Modelltest (owner, 2026-11-16): Lesen 60, Hören 60, Schreiben 60, Sprechen 15 = 195 minutes.
# Kompetenz.duration_minutes carries it per Modelltest (set by `app.scripts.multilevel_hoeren_keys`); this is the fallback for a Kompetenz without one.
DEFAULT_MINUTES = {"LESEN": 60, "HOEREN": 60, "SCHREIBEN": 60, "SPRECHEN": 15}
TOTAL_MINUTES = sum(DEFAULT_MINUTES.values())
MAX_TEXT = 20000

NICHT_BESTANDEN, UNGEKLAERT, PENDING = "NICHT_BESTANDEN", "UNGEKLAERT", "PENDING"
SCORE_50_CHOICES = (UNGEKLAERT, "B1", "B2")
OVERALL_RULES = ("UNCONFIRMED", "AVERAGE", "LOWEST")
SETTINGS_KEY = "multilevel_scoring"
DEFAULT_SETTINGS = {"score_50": UNGEKLAERT, "overall_rule": "AVERAGE", "bands": dict(scoring.DEFAULT_BANDS),
                    "lesen_table": scoring.default_lesen_table(), "schreiben_table": [list(r) for r in scoring.DEFAULT_SCHREIBEN_TABLE],
                    "sprechen_table": list(scoring.DEFAULT_SPRECHEN_TABLE)}
ML_SECTION_KIND = "ML_SECTION"  # ai_evaluations.kind of a Multilevel attempt section (AI runs + Super Admin overrides)
RANK = {NICHT_BESTANDEN: 0, "B1": 1, UNGEKLAERT: 1.5, "B2": 2, "C1": 3}

AUDIO_MAX_BYTES = 25 * 1024 * 1024
AUDIO_MIN_BYTES = 1024
AUDIO_TYPES = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/x-m4a": "m4a", "audio/m4a": "m4a",
               "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav"}
AUDIO_MEDIA = {"webm": "audio/webm", "ogg": "audio/ogg", "m4a": "audio/mp4", "mp3": "audio/mpeg", "wav": "audio/wav"}
speaking_storage = ProtectedMockExamSpeakingStorage()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


# ============================================================
# Settings, scaling, levels (pure)
# ============================================================


def get_settings(db: Session) -> dict:
    """The stored settings over the defaults; a stored table / band set that no longer validates falls back to the default."""
    row = db.scalar(select(AppSetting).where(AppSetting.key == SETTINGS_KEY))
    value = {k: (v.copy() if isinstance(v, (dict, list)) else v) for k, v in DEFAULT_SETTINGS.items()}
    if row is not None:
        value.update({k: v for k, v in (row.value or {}).items() if k in DEFAULT_SETTINGS})
    if value["score_50"] not in SCORE_50_CHOICES:
        value["score_50"] = UNGEKLAERT
    if value["overall_rule"] not in OVERALL_RULES:
        value["overall_rule"] = DEFAULT_SETTINGS["overall_rule"]
    for key, check in (("bands", scoring.validate_bands), ("lesen_table", scoring.validate_lesen_table),
                       ("schreiben_table", scoring.validate_schreiben_table), ("sprechen_table", scoring.validate_sprechen_table)):
        try:
            value[key] = check(value[key])
        except ValueError:
            value[key] = check(DEFAULT_SETTINGS[key])
    return value


def scale(raw: int, raw_max: int) -> int | None:
    """Legacy linear rule (correct / questions × 75) — no longer used for grading (the Lesen table is, see multilevel_scoring); kept for the
    old regrade script and its tests."""
    if raw_max <= 0:
        return None
    raw = max(0, min(raw, raw_max))
    return min(SECTION_MAX, (raw * SECTION_MAX * 2 + raw_max) // (2 * raw_max))


def section_level(score: int | None, settings: dict | str | None = None) -> str | None:
    """Level of a 0–75 score in the configured bands (default below B1 0–37, B1 38–50, B2 51–64, C1 65–75). A plain string (the old
    `score_50` argument) means the default bands."""
    bands = settings["bands"] if isinstance(settings, dict) and "bands" in settings else scoring.DEFAULT_BANDS
    return scoring.band_level(score, bands)


def overall_level(scores: list[int | None], settings: dict, expected: int = len(SECTIONS)) -> str:
    """PENDING until all counted scores exist (normally the four; a section without any answer key is not counted); then the configured
    rule (UNCONFIRMED → UNGEKLAERT)."""
    if not scores or len(scores) != expected or any(s is None for s in scores):
        return PENDING
    rule = settings.get("overall_rule", DEFAULT_SETTINGS["overall_rule"])
    if rule == "AVERAGE":  # the owner's rule: the average (half up) in the bands — the same number as final_result's final score
        return section_level(scoring.average_score(scores), settings)
    if rule == "LOWEST":
        return min((section_level(s, settings) for s in scores), key=lambda lv: RANK[lv])
    return UNGEKLAERT


def estimated_level(scores: list[int | None], settings: dict) -> str | None:
    """"Taxminiy daraja" for teachers (Multilevel groups, 2026-11-28): the average of the counted section scores in the section bands (the AVERAGE
    rule), also while the official overall rule is UNCONFIRMED. None until every counted section has a score."""
    if not scores or any(s is None for s in scores):
        return None
    return section_level(scoring.average_score(scores), settings)


# ============================================================
# Test structure
# ============================================================


def _multilevel_level_ids(db: Session) -> list[UUID]:
    return list(db.scalars(select(MockExamLevel.id).where(MockExamLevel.title == LEVEL_TITLE)))


def is_multilevel_test(db: Session, model_test: ModelTest) -> bool:
    return model_test.level_id in _multilevel_level_ids(db)


def _exam_level_ids(db: Session) -> list[UUID]:
    """Every level whose Modelltests run in exam mode: Multilevel and Goethe A1 / A2 / B1."""
    return _multilevel_level_ids(db) + goethe.level_ids(db) + goethe_a2.level_ids(db) + goethe_b1.level_ids(db)


def is_exam_mode_test(db: Session, model_test: ModelTest) -> bool:
    return model_test.level_id in _exam_level_ids(db)


def goethe_module(db: Session, model_test_id: UUID):
    """The scoring module of a Goethe Modelltest (goethe_a1 / goethe_a2 / goethe_b1, same interface), None for every other exam."""
    test = db.get(ModelTest, model_test_id)
    if goethe.is_goethe_test(db, test):
        return goethe
    return next((g for g in (goethe_a2, goethe_b1) if g.is_goethe_test(db, test)), None)


def _is_goethe(db: Session, model_test_id: UUID) -> bool:
    return goethe_module(db, model_test_id) is not None


def _goethe_section(db: Session, s: MockAttemptSection) -> bool:
    return _is_goethe(db, db.get(Kompetenz, s.kompetenz_id).model_test_id)


def _kompetenzen(db: Session, model_test_id: UUID) -> dict[str, Kompetenz]:
    rows = db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == model_test_id).order_by(Kompetenz.sort_order))
    out: dict[str, Kompetenz] = {}
    for k in rows:
        out.setdefault(k.type, k)
    return out


def _questions(db: Session, kompetenz_id: UUID) -> list[MockQuestion]:
    reading = (select(MockQuestion).join(ReadingContent, MockQuestion.reading_content_id == ReadingContent.id)
               .join(Teil, ReadingContent.teil_id == Teil.id).where(Teil.kompetenz_id == kompetenz_id)
               .order_by(Teil.sort_order, MockQuestion.sort_order))
    listening = (select(MockQuestion).join(ListeningContent, MockQuestion.listening_content_id == ListeningContent.id)
                 .join(Teil, ListeningContent.teil_id == Teil.id).where(Teil.kompetenz_id == kompetenz_id)
                 .order_by(Teil.sort_order, MockQuestion.sort_order))
    return list(db.scalars(reading)) + list(db.scalars(listening))


def exam_gaps(db: Session, model_test_id: UUID) -> list[str]:
    """What keeps a Multilevel test from being a complete exam (used by the publish guard)."""
    komps = _kompetenzen(db, model_test_id)
    gaps = []
    for t in SECTIONS:
        k = komps.get(t)
        if k is None:
            gaps.append(f"{t}: fehlt")
            continue
        teile = db.scalar(select(func.count()).select_from(Teil).where(Teil.kompetenz_id == k.id))
        if not teile:
            gaps.append(f"{t}: keine Teile")
        elif t in AUTO_SECTIONS and not _questions(db, k.id):
            gaps.append(f"{t}: keine Fragen")
    return gaps


def _duration(k: Kompetenz) -> int:
    return k.duration_minutes if k.duration_minutes and k.duration_minutes > 0 else DEFAULT_MINUTES[k.type]


# ============================================================
# Attempts
# ============================================================


def _published_tests(db: Session) -> list[ModelTest]:
    ids = _multilevel_level_ids(db)
    if not ids:
        return []
    return list(db.scalars(select(ModelTest).where(ModelTest.level_id.in_(ids), ModelTest.status == STATUS_PUBLISHED)
                           .order_by(ModelTest.sort_order)))


def _own_attempt(db: Session, user: User, attempt_id: UUID, lock: bool = False) -> MockTestAttempt:
    query = select(MockTestAttempt).where(MockTestAttempt.id == attempt_id)
    if lock:
        query = query.with_for_update()
    attempt = db.scalar(query)
    if attempt is None or attempt.user_id != user.id:
        raise _err(404, "ATTEMPT_NOT_FOUND")  # someone else's attempt looks like a missing one
    return attempt


def _all_tests(db: Session, level_ids: list[UUID] | None = None) -> list[ModelTest]:
    ids = _multilevel_level_ids(db) if level_ids is None else level_ids
    if not ids:
        return []
    return list(db.scalars(select(ModelTest).where(ModelTest.level_id.in_(ids), ModelTest.status != "ARCHIVED").order_by(ModelTest.sort_order)))


def list_exams(db: Session, user: User, level_ids: list[UUID] | None = None) -> list[dict]:
    """Every Modelltest of one exam (default Multilevel; Goethe A1 passes its level) as a card. Multilevel Modelltest (1–10): `is_locked` = no Multilevel Premium (all 10 are locked until the purchase / promo is
    approved); `available` = PUBLISHED (a DRAFT test is "Tayyorlanmoqda": shown, never startable, none of its content is sent)."""
    out = []
    for t in _all_tests(db, level_ids):
        if t.status != STATUS_PUBLISHED:
            komps = _kompetenzen(db, t.id)
            sections = [{"type": s, "title": komps[s].title, "duration_minutes": _duration(komps[s])} for s in SECTIONS if s in komps]
            out.append({"model_test_id": t.id, "title": t.title, "number": t.sort_order, "description": t.description,
                        "is_locked": not can_access_model_test(t, user), "reward_unlocked": has_mock_reward_access(t, user), "available": False, "attempts": 0, "open_attempt_id": None,
                        "sections": sections, "total_minutes": sum(s["duration_minutes"] for s in sections), "state": "PREPARING",
                        "last_result": None})
            continue
        attempts = list(db.scalars(select(MockTestAttempt).where(MockTestAttempt.model_test_id == t.id, MockTestAttempt.user_id == user.id,
                                                                 MockTestAttempt.status != STATUS_CANCELLED)
                                   .order_by(MockTestAttempt.started_at.desc())))
        open_attempt = next((a for a in attempts if a.status == STATUS_IN_PROGRESS), None)
        last = next((a for a in attempts if a.status != STATUS_IN_PROGRESS), None)
        komps = _kompetenzen(db, t.id)
        sections = [{"type": s, "title": komps[s].title, "duration_minutes": _duration(komps[s])} for s in SECTIONS if s in komps]
        out.append({"model_test_id": t.id, "title": t.title, "number": t.sort_order, "description": t.description,
                    "is_locked": not can_access_model_test(t, user), "reward_unlocked": has_mock_reward_access(t, user), "available": True, "attempts": len(attempts),
                    "open_attempt_id": open_attempt.id if open_attempt else None,
                    "sections": sections, "total_minutes": sum(s["duration_minutes"] for s in sections),
                    "state": "IN_PROGRESS" if open_attempt else "DONE" if attempts else "NEW",
                    "last_result": _summary(db, last) if last else None})
    return out


def start_attempt(db: Session, user: User, model_test_id: UUID) -> MockTestAttempt:
    test = db.get(ModelTest, model_test_id)
    if test is None or test.status != STATUS_PUBLISHED or not is_exam_mode_test(db, test):
        raise _err(404, "EXAM_NOT_FOUND")
    # Serialize repeated starts before counting the first free attempt.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"ml-attempt:{user.id}:{test.id}"})
    existing = db.scalar(select(MockTestAttempt).where(MockTestAttempt.model_test_id == test.id, MockTestAttempt.user_id == user.id,
                                                       MockTestAttempt.status == STATUS_IN_PROGRESS))
    if existing is not None:
        db.commit()
        return existing
    if not can_access_model_test(test, user):
        raise _err(403, "PREMIUM_REQUIRED")
    if exam_gaps(db, test.id):
        raise _err(409, "EXAM_NOT_READY")
    g = goethe_module(db, test.id)
    attempt = MockTestAttempt(model_test_id=test.id, user_id=user.id, status=STATUS_IN_PROGRESS, max_score=g.TOTAL_MAX if g else TOTAL_MAX)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


def _sections(db: Session, attempt: MockTestAttempt) -> dict[str, MockAttemptSection]:
    return {s.section_type: s for s in db.scalars(select(MockAttemptSection).where(MockAttemptSection.attempt_id == attempt.id))}


def _expire_overdue(db: Session, attempt: MockTestAttempt) -> None:
    """Closes (and grades) every open section whose deadline + grace has passed."""
    now = _now()
    for s in _sections(db, attempt).values():
        if s.status == SECTION_OPEN and now > s.deadline_at + timedelta(seconds=GRACE_SECONDS):
            _close_section(db, attempt, s, SECTION_EXPIRED)


def _remaining(s: MockAttemptSection) -> int:
    return max(0, int((s.deadline_at - _now()).total_seconds()))


def attempt_view(db: Session, user: User, attempt_id: UUID) -> dict:
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    db.commit()
    komps = _kompetenzen(db, attempt.model_test_id)
    secs = _sections(db, attempt)
    test = db.get(ModelTest, attempt.model_test_id)
    any_open = any(s.status == SECTION_OPEN for s in secs.values())
    sections = []
    for t in SECTIONS:
        k, s = komps.get(t), secs.get(t)
        granted = s.duration_seconds if s and s.duration_seconds is not None else (_duration(k) * 60 if k else 0)
        sections.append({"type": t, "title": k.title if k else t, "duration_minutes": _duration(k) if k else 0, "duration_seconds": granted,
                         "status": s.status if s else "NOT_STARTED", "remaining_seconds": _remaining(s) if s and s.status == SECTION_OPEN else None,
                         "started_at": s.started_at if s else None, "ended_at": s.submitted_at if s and s.status != SECTION_OPEN else None,
                         "can_start": attempt.status == STATUS_IN_PROGRESS and s is None and not any_open and k is not None})
    return {"attempt_id": attempt.id, "model_test_id": attempt.model_test_id, "title": test.title if test else "",
            "number": test.sort_order if test else None, "status": attempt.status, "started_at": attempt.started_at,
            "finished": attempt.status != STATUS_IN_PROGRESS, "total_minutes": sum(x["duration_minutes"] for x in sections), "sections": sections}


def start_section(db: Session, user: User, attempt_id: UUID, section_type: str) -> MockAttemptSection:
    if section_type not in SECTIONS:
        raise _err(422, "UNKNOWN_SECTION")
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    if attempt.status != STATUS_IN_PROGRESS:
        db.commit()
        raise _err(409, "ATTEMPT_CANCELLED" if attempt.status == STATUS_CANCELLED else "ATTEMPT_FINISHED")
    secs = _sections(db, attempt)
    if section_type in secs:
        db.commit()
        if secs[section_type].status != SECTION_OPEN:
            raise _err(409, "SECTION_CLOSED")
        return secs[section_type]
    if any(s.status == SECTION_OPEN for s in secs.values()):
        db.commit()
        raise _err(409, "OTHER_SECTION_OPEN")
    test = db.get(ModelTest, attempt.model_test_id)
    if test is None or not can_access_model_test(test, user):
        db.commit()
        raise _err(403, "PREMIUM_REQUIRED")  # e.g. the Premium was refunded: a new section does not open any more
    k = _kompetenzen(db, attempt.model_test_id).get(section_type)
    if k is None:
        raise _err(404, "SECTION_NOT_FOUND")
    now = _now()
    s = MockAttemptSection(attempt_id=attempt.id, kompetenz_id=k.id, section_type=section_type, status=SECTION_OPEN,
                           started_at=now, deadline_at=now + timedelta(minutes=_duration(k)), duration_seconds=_duration(k) * 60)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def _open_section(db: Session, user: User, attempt_id: UUID, section_type: str) -> tuple[MockTestAttempt, MockAttemptSection]:
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    s = _sections(db, attempt).get(section_type)
    if s is None:
        db.commit()
        raise _err(409, "SECTION_NOT_STARTED")
    if s.status != SECTION_OPEN:
        db.commit()
        raise _err(409, "SECTION_CLOSED")
    return attempt, s


# ============================================================
# Paper (what the student sees) — never keys
# ============================================================


def _audio_src(lc: ListeningContent | None, user_id: UUID | None) -> str | None:
    """The player URL: a Multilevel Audio file gets a short-lived signed stream URL (private storage, rechecked per
    request); a legacy `audio_url` is returned as before; no audio -> None (the paper says so, nothing breaks)."""
    if lc is None:
        return None
    if lc.audio_file_id:
        from app.services.mock_exam import multilevel_audio

        return multilevel_audio.signed_url(lc, user_id)
    return (lc.audio_url or None)


def _shared_hoeren(db: Session, kompetenz: Kompetenz) -> bool:
    """The Hören section of a Modelltest in shared-audio mode (Modelltest 1): its Teile play no audio of their own, the section plays one."""
    from app.services.mock_exam import multilevel_audio

    return multilevel_audio.is_shared(db, kompetenz)


def _section_audio(db: Session, kompetenz: Kompetenz, user_id: UUID | None, attempt_id: UUID | None = None) -> dict | None:
    """The ONE audio of a shared-audio Hören section (signed URL + length), else None. `attempt_id`: a Goethe A2 token is bound to the attempt."""
    if not _shared_hoeren(db, kompetenz):
        return None
    from app.services.mock_exam import multilevel_audio

    return multilevel_audio.shared_for_paper(db, kompetenz, user_id, attempt_id)


def _paper(db: Session, kompetenz: Kompetenz, with_keys: bool = False, user_id: UUID | None = None) -> list[dict]:
    teile = db.scalars(select(Teil).where(Teil.kompetenz_id == kompetenz.id).order_by(Teil.sort_order))
    shared = _shared_hoeren(db, kompetenz)
    out = []
    for teil in teile:
        rc, lc, wt, st = teil.reading_content, teil.listening_content, teil.writing_task, teil.speaking_task
        content = rc or lc
        questions = []
        for q in (content.questions if content else []):
            questions.append({"id": q.id, "question_type": q.question_type, "question_text": q.question_text, "points": q.points,
                              "options": [{"id": o.id, "option_text": o.option_text, **({"is_correct": o.is_correct} if with_keys else {})}
                                          for o in q.options]})
        kind = "reading" if rc else "listening" if lc else "writing" if wt else "speaking" if st else "empty"
        out.append({"id": teil.id, "kind": kind, "title": teil.title, "instructions": teil.instructions, "description": _safe(teil.description),
                    "text": _safe(rc.text) if rc else None,"image_url": (rc.image_url if rc else None) or (lc.image_url if lc else None),
                    "audio_url": None if shared else _audio_src(lc, user_id), "audio_shared": bool(shared and lc),
                    "writing_task": {"id": wt.id, "task_text": _safe(wt.task_text), "word_limit": wt.word_limit, "image_url": wt.image_url,
                                     **({"evaluation_rubric": wt.evaluation_rubric} if with_keys else {})} if wt else None,
                    "speaking_task": {"id": st.id, "task_text": _safe(st.task_text), "image_url": st.image_url,
                                      "preparation_time_seconds": st.preparation_time_seconds, "speaking_time_seconds": st.speaking_time_seconds,
                                      "max_recording_duration_seconds": st.max_recording_duration_seconds} if st else None,
                    "questions": questions})
    return out


def section_paper(db: Session, user: User, attempt_id: UUID, section_type: str) -> dict:
    attempt, s = _open_section(db, user, attempt_id, section_type)
    db.commit()
    k = db.get(Kompetenz, s.kompetenz_id)
    answers = {a.question_id: json.loads(a.answer_data or "[]") for a in
               db.scalars(select(MockQuestionAnswer).where(MockQuestionAnswer.attempt_id == attempt.id))}
    writings = {w.writing_task_id: w.answer_text for w in
                db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == attempt.id))}
    recordings = {r.speaking_task_id: r.submitted_at for r in
                  db.scalars(select(MockSpeakingSubmission).where(MockSpeakingSubmission.attempt_id == attempt.id))}
    return {"attempt_id": attempt.id, "section_type": section_type, "title": k.title, "remaining_seconds": _remaining(s),
            "deadline_at": s.deadline_at, "started_at": s.started_at, "teile": _paper(db, k, user_id=user.id),
            "format": _paper_format(goethe_module(db, attempt.model_test_id)),  # the page shows the Goethe A2 / B1 paper (letters, one-time audio)
            "shared_audio": _section_audio(db, k, user.id, attempt.id),
            "answers": {str(q): [str(v) for v in ids] for q, ids in answers.items()},
            "writings": {str(t): v for t, v in writings.items()},
            "recordings": {str(t): v for t, v in recordings.items()}}


def _paper_format(g) -> str | None:
    return g.EXAM_CODE if g in (goethe_a2, goethe_b1) else None


def admin_preview(db: Session, model_test_id: UUID, user_id: UUID | None = None) -> dict:
    test = db.get(ModelTest, model_test_id)
    if test is None:
        raise _err(404, "MODEL_TEST_NOT_FOUND")
    komps = _kompetenzen(db, test.id)
    return {"model_test_id": test.id, "title": test.title, "status": test.status, "gaps": exam_gaps(db, test.id),
            "sections": [{"type": t, "title": komps[t].title, "duration_minutes": _duration(komps[t]), "teile": _paper(db, komps[t], with_keys=True, user_id=user_id),
                          "shared_audio": _section_audio(db, komps[t], user_id)}
                         if t in komps else {"type": t, "title": t, "duration_minutes": 0, "teile": [], "shared_audio": None} for t in SECTIONS]}


# ============================================================
# Answers (saved, changeable until the section closes)
# ============================================================


def _section_question(db: Session, s: MockAttemptSection, question_id: UUID) -> MockQuestion:
    q = next((q for q in _questions(db, s.kompetenz_id) if q.id == question_id), None)
    if q is None:
        raise _err(404, "QUESTION_NOT_IN_SECTION")
    return q


def save_answer(db: Session, user: User, attempt_id: UUID, section_type: str, question_id: UUID, option_ids: list[UUID]) -> dict:
    attempt, s = _open_section(db, user, attempt_id, section_type)
    q = _section_question(db, s, question_id)
    own = {o.id for o in q.options}
    if not set(option_ids) <= own:
        raise _err(422, "OPTION_NOT_IN_QUESTION")
    if len(set(option_ids)) > 1 and q.question_type != TYPE_MULTIPLE_CHOICE:
        raise _err(422, "ONLY_ONE_OPTION")
    data = json.dumps(sorted({str(o) for o in option_ids}))
    stmt = pg_insert(MockQuestionAnswer).values(id=uuid4(), attempt_id=attempt.id, question_id=q.id, answer_data=data,
                                                is_correct=None, points_earned=0)
    db.execute(stmt.on_conflict_do_update(constraint="uq_mock_question_answers_attempt_question",
                                          set_={"answer_data": data, "is_correct": None, "points_earned": 0, "updated_at": func.now()}))
    db.commit()
    return {"question_id": q.id, "option_ids": json.loads(data), "remaining_seconds": _remaining(s)}


def save_writing(db: Session, user: User, attempt_id: UUID, writing_task_id: UUID, answer_text: str) -> dict:
    attempt, s = _open_section(db, user, attempt_id, "SCHREIBEN")
    task = db.get(WritingTask, writing_task_id)
    teil = db.get(Teil, task.teil_id) if task else None
    if task is None or teil is None or teil.kompetenz_id != s.kompetenz_id:
        raise _err(404, "TASK_NOT_IN_SECTION")
    answer_text = (answer_text or "")[:MAX_TEXT]
    words = len(re.findall(r"\S+", answer_text))
    stmt = pg_insert(MockWritingSubmission).values(id=uuid4(), attempt_id=attempt.id, writing_task_id=task.id, answer_text=answer_text,
                                                   word_count=words, time_spent_seconds=0)
    db.execute(stmt.on_conflict_do_update(constraint="uq_mock_writing_submissions_attempt_task",
                                          set_={"answer_text": answer_text, "word_count": words, "updated_at": func.now(), "submitted_at": func.now()}))
    db.commit()
    return {"writing_task_id": task.id, "word_count": words, "remaining_seconds": _remaining(s)}


def _audio_kind(head: bytes) -> str | None:
    if head[:4] == b"\x1aE\xdf\xa3":
        return "webm"
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[4:8] == b"ftyp":
        return "m4a"
    if head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
        return "mp3"
    return None


async def upload_recording(db: Session, user: User, attempt_id: UUID, speaking_task_id: UUID, file: UploadFile) -> dict:
    attempt, s = _open_section(db, user, attempt_id, "SPRECHEN")
    task = db.get(SpeakingTask, speaking_task_id)
    teil = db.get(Teil, task.teil_id) if task else None
    if task is None or teil is None or teil.kompetenz_id != s.kompetenz_id:
        raise _err(404, "TASK_NOT_IN_SECTION")
    declared = AUDIO_TYPES.get((file.content_type or "").split(";")[0].strip().lower())
    data = await file.read(AUDIO_MAX_BYTES + 1)
    if len(data) > AUDIO_MAX_BYTES:
        raise _err(413, "AUDIO_TOO_LARGE")
    if len(data) < AUDIO_MIN_BYTES:
        raise _err(422, "EMPTY_RECORDING")
    kind = _audio_kind(data[:16])
    if declared is None or kind is None or declared != kind:  # declared MIME and file content must agree
        raise _err(415, "UNSUPPORTED_AUDIO")
    name = f"{attempt.id}/{uuid4().hex}.{kind}"
    target = speaking_storage._inside_root(name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    old = db.scalar(select(MockSpeakingSubmission).where(MockSpeakingSubmission.attempt_id == attempt.id,
                                                         MockSpeakingSubmission.speaking_task_id == task.id))
    old_name = old.audio_url if old else None
    if old is None:
        db.add(MockSpeakingSubmission(attempt_id=attempt.id, speaking_task_id=task.id, audio_url=name))
    else:
        old.audio_url = name
        old.submitted_at = _now()
    db.commit()
    if old_name and old_name != name:
        try:
            speaking_storage._inside_root(old_name).unlink(missing_ok=True)
        except (OSError, ValueError):
            pass
    return {"speaking_task_id": task.id, "saved": True, "remaining_seconds": _remaining(s)}


def recording_file(db: Session, viewer: User, submission_id: UUID, staff: bool):
    sub = db.get(MockSpeakingSubmission, submission_id)
    if sub is None:
        raise _err(404, "RECORDING_NOT_FOUND")
    attempt = db.get(MockTestAttempt, sub.attempt_id)
    if not staff and (attempt is None or attempt.user_id != viewer.id):
        raise _err(404, "RECORDING_NOT_FOUND")
    try:
        path = speaking_storage._inside_root(sub.audio_url)
    except ValueError:
        raise _err(404, "RECORDING_NOT_FOUND")
    if not path.is_file():
        raise _err(404, "RECORDING_NOT_FOUND")
    return path, AUDIO_MEDIA.get(path.suffix.lstrip("."), "application/octet-stream")


# ============================================================
# Closing sections, grading, results
# ============================================================


def _has_key(q: MockQuestion) -> bool:
    return any(o.is_correct for o in q.options)


def _grade_auto(db: Session, attempt: MockTestAttempt, s: MockAttemptSection, settings: dict) -> None:
    """Scores only questions that have a key (a question without one — Modelltest 1–6 may be published like that — is neither right nor
    wrong and is not in raw_max). A section without any key cannot be scored: score / level stay empty (raw_max 0) and the section is left
    out of the total (see _recompute)."""
    questions = _questions(db, s.kompetenz_id)
    answers = {a.question_id: a for a in db.scalars(select(MockQuestionAnswer).where(MockQuestionAnswer.attempt_id == attempt.id))}
    raw = raw_max = 0
    for q in questions:
        a = answers.get(q.id)
        if not _has_key(q):
            if a is not None:
                a.is_correct, a.points_earned = None, 0
            continue
        raw_max += q.points
        if a is None:
            continue
        try:
            chosen = {str(v) for v in json.loads(a.answer_data or "[]")}
        except ValueError:
            chosen = set()
        correct = {str(o.id) for o in q.options if o.is_correct}
        a.is_correct = bool(chosen) and chosen == correct
        a.points_earned = q.points if a.is_correct else 0
        raw += a.points_earned
    s.raw_points, s.raw_max = raw, raw_max
    g = goethe_module(db, attempt.model_test_id)
    if g is not None:  # Goethe: A1 / A2 keep the raw count (0–12 / 0–20), B1 its Punkte (0–100)
        s.auto_score = g.auto_score(raw, raw_max) if raw_max else None
        _settle(s, SOURCE_AUTO)
        s.level = None
    else:
        _apply_auto(s, settings)


def _apply_auto(s: MockAttemptSection, settings: dict) -> None:
    """Lesen / Hören: raw → the Lesen table (35 scale; Hören 30 → × 35 / 30). None when nothing has a key. A Super Admin override wins."""
    s.auto_score = scoring.auto_score(s.raw_points or 0, s.raw_max or 0, settings["lesen_table"])
    _settle(s, scoring_source(s))
    s.level = section_level(s.score, settings)


def scoring_source(s: MockAttemptSection) -> str:
    return SOURCE_AUTO if s.section_type in AUTO_SECTIONS else SOURCE_AI


def _settle(s: MockAttemptSection, auto_source: str) -> None:
    """score = the override if a Super Admin set one, else the rule / AI score."""
    if s.override_score is not None:
        s.score, s.score_source = s.override_score, SOURCE_MANUAL
    else:
        s.score = s.auto_score
        s.score_source = auto_source if s.auto_score is not None else None


def _unscorable(s: MockAttemptSection | None) -> bool:
    """A closed Lesen / Hören section without any answer key (raw_max 0): it has no score and does not count."""
    return s is not None and s.section_type in AUTO_SECTIONS and s.status != SECTION_OPEN and s.score is None and not s.raw_max


def _has_work(db: Session, attempt: MockTestAttempt, s: MockAttemptSection) -> bool:
    teil_ids = select(Teil.id).where(Teil.kompetenz_id == s.kompetenz_id)
    if s.section_type == "SCHREIBEN":
        return bool(db.scalar(select(func.count()).select_from(MockWritingSubmission)
                              .join(WritingTask, MockWritingSubmission.writing_task_id == WritingTask.id)
                              .where(MockWritingSubmission.attempt_id == attempt.id, WritingTask.teil_id.in_(teil_ids),
                                     func.length(func.trim(MockWritingSubmission.answer_text)) > 0)))
    return bool(db.scalar(select(func.count()).select_from(MockSpeakingSubmission)
                          .join(SpeakingTask, MockSpeakingSubmission.speaking_task_id == SpeakingTask.id)
                          .where(MockSpeakingSubmission.attempt_id == attempt.id, SpeakingTask.teil_id.in_(teil_ids))))


def _has_teacher_score(db: Session, attempt: MockTestAttempt, s: MockAttemptSection) -> bool:
    """A submission of this section carries a teacher_score from the old per-task review (attempt_router review endpoints)."""
    teil_ids = select(Teil.id).where(Teil.kompetenz_id == s.kompetenz_id)
    if s.section_type == "SCHREIBEN":
        return bool(db.scalar(select(func.count()).select_from(MockWritingSubmission)
                              .join(WritingTask, MockWritingSubmission.writing_task_id == WritingTask.id)
                              .where(MockWritingSubmission.attempt_id == attempt.id, WritingTask.teil_id.in_(teil_ids),
                                     MockWritingSubmission.teacher_score.is_not(None))))
    return bool(db.scalar(select(func.count()).select_from(MockSpeakingSubmission)
                          .join(SpeakingTask, MockSpeakingSubmission.speaking_task_id == SpeakingTask.id)
                          .where(MockSpeakingSubmission.attempt_id == attempt.id, SpeakingTask.teil_id.in_(teil_ids),
                                 MockSpeakingSubmission.teacher_score.is_not(None))))


def finish_attempt(db: Session, user: User, attempt_id: UUID) -> dict:
    """"Prüfung beenden": closes the open section and marks every section never started as closed with nothing
    answered (0 points). Idempotent."""
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    if attempt.status == STATUS_IN_PROGRESS:
        secs = _sections(db, attempt)
        for s in secs.values():
            if s.status == SECTION_OPEN:
                _close_section(db, attempt, s, SECTION_SUBMITTED)
        komps = _kompetenzen(db, attempt.model_test_id)
        now = _now()
        for t in SECTIONS:
            if t not in _sections(db, attempt) and t in komps:
                s = MockAttemptSection(attempt_id=attempt.id, kompetenz_id=komps[t].id, section_type=t, status=SECTION_OPEN,
                                       started_at=now, deadline_at=now, duration_seconds=0)
                db.add(s)
                db.flush()
                _close_section(db, attempt, s, SECTION_EXPIRED)
    db.commit()
    return {"attempt_id": attempt.id, "status": attempt.status}


def _close_section(db: Session, attempt: MockTestAttempt, s: MockAttemptSection, status: str) -> None:
    if s.status != SECTION_OPEN:
        return
    s.status = status
    s.submitted_at = min(_now(), s.deadline_at)
    settings = get_settings(db)
    if s.section_type in AUTO_SECTIONS:
        _grade_auto(db, attempt, s, settings)
    elif not _has_work(db, attempt, s):
        # nothing written / recorded: there is nothing to grade — 0 points, no AI, no teacher needed
        s.raw_points, s.raw_max, s.auto_score = 0, None, 0
        _settle(s, SOURCE_AUTO)
        s.level = None if _is_goethe(db, attempt.model_test_id) else section_level(s.score, settings)
    else:
        # Schreiben / Sprechen: the AI grades it in the background (multilevel_ai); until then "baholanmoqda"
        s.ai_status, s.ai_claimed_at = AI_PENDING, None
    db.flush()
    secs = _sections(db, attempt)
    if all(t in secs and secs[t].status != SECTION_OPEN for t in SECTIONS) and attempt.status == STATUS_IN_PROGRESS:
        attempt.status = STATUS_SUBMITTED
        attempt.submitted_at = _now()
        attempt.time_spent_seconds = int(sum((x.submitted_at - x.started_at).total_seconds() for x in secs.values()))
        if all(_taken(x) for x in secs.values()):  # VIZU Coin: a Modelltest counts only when every section was really opened (not closed with "Prüfung beenden"); once per attempt
            from app.services.coin import hooks as coin_hooks

            coin_hooks.modelltest_completed(db, attempt.user_id, f"modelltest:{attempt.id}")
    _recompute(db, attempt, settings, secs)


def _recompute(db: Session, attempt: MockTestAttempt, settings: dict, secs: dict | None = None) -> None:
    secs = secs if secs is not None else _sections(db, attempt)
    if attempt.status in (STATUS_IN_PROGRESS, STATUS_CANCELLED):
        return
    g = goethe_module(db, attempt.model_test_id)
    if g is not None:
        _recompute_goethe(attempt, secs, g)
        return
    for s in secs.values():
        s.level = section_level(s.score, settings) if s.score is not None else None
    # a section that cannot be scored (no answer key at all) is left out: the total and the overall level use the others
    counted = [t for t in SECTIONS if not _unscorable(secs.get(t))]
    scores = [secs[t].score if t in secs else None for t in counted]
    attempt.result_level = overall_level(scores, settings, expected=len(counted))
    attempt.result_rule = settings["overall_rule"]
    attempt.max_score = SECTION_MAX * len(counted)
    if attempt.result_level == PENDING:
        attempt.total_score = None
        attempt.status = STATUS_SUBMITTED
    else:
        attempt.total_score = sum(scores)
        attempt.status = STATUS_GRADED


def _taken(s: MockAttemptSection) -> bool:
    return s.duration_seconds != 0  # 0: never opened, closed by "Prüfung beenden"


def _recompute_goethe(attempt: MockTestAttempt, secs: dict[str, MockAttemptSection], g=goethe) -> None:
    for s in secs.values():
        s.level = None
    attempt.result_rule, attempt.max_score = g.RULE, g.TOTAL_MAX
    scores = {t: secs[t].score if t in secs else None for t in SECTIONS}
    if any(v is None for v in scores.values()):
        attempt.total_score, attempt.result_level, attempt.status = None, PENDING, STATUS_SUBMITTED
        return
    attempt.total_score = g.total(scores)
    # A1: every part taken AND passed (15 of 25). A2: total ≥ 60, written ≥ 45, Sprechen ≥ 15.
    attempt.result_level = g.grade(attempt.total_score, g.exam_ok(scores, {t: _taken(secs[t]) for t in SECTIONS}))
    attempt.status = STATUS_GRADED


_CERTIFICATES = {"GOETHE_A1": goethe_a1_certificate, "GOETHE_A2": goethe_a2_certificate, "GOETHE_B1": goethe_b1_certificate}


def _goethe_summary(attempt: MockTestAttempt, secs: dict[str, MockAttemptSection], g=goethe) -> dict:
    graded = attempt.status == STATUS_GRADED
    out = {"attempt_id": attempt.id, "status": attempt.status, "started_at": attempt.started_at, "submitted_at": attempt.submitted_at,
           "total_score": attempt.total_score, "max_score": g.TOTAL_MAX, "result_level": attempt.result_level, "exam": g.EXAM_CODE,
           "pass_points": g.PASS_POINTS, "passed": graded and attempt.result_level not in (g.NICHT_BESTANDEN, PENDING, None),
           "sections": {t: ({"score": secs[t].score, "level": None, "status": secs[t].status, "no_key": _unscorable(secs[t]),
                             "points": g.points(t, secs[t].score), "points_max": g.POINTS_MAX[t], "taken": _taken(secs[t]),
                             "passed": _taken(secs[t]) and g.section_passed(t, secs[t].score)}
                            if t in secs else None) for t in SECTIONS},
           "final_score": attempt.total_score if graded else None, "final_max": g.TOTAL_MAX, "cefr_level": None,
           "certificate": _CERTIFICATES[g.EXAM_CODE].view(attempt, secs)}
    if g is goethe_a2:  # the three pass conditions with the exact (decimal) points, computed on the server
        raws = {t: secs[t].score if t in secs and secs[t].score is not None else None for t in SECTIONS}
        done = graded and all(v is not None for v in raws.values())
        out["a2"] = {"rule": g.pass_rule(), "total_points": g.total_exact(raws) if done else None,
                     "written_points": g.written_points(raws) if done else None, "speaking_points": g.points("SPRECHEN", raws["SPRECHEN"]) if done else None,
                     "total_ok": done and sum(raws.values()) >= g.PASS_RAW, "written_ok": done and raws["LESEN"] + raws["HOEREN"] + raws["SCHREIBEN"] >= g.WRITTEN_PASS_RAW,
                     "speaking_ok": done and raws["SPRECHEN"] >= g.SPEAKING_PASS_RAW}
    return out


def submit_section(db: Session, user: User, attempt_id: UUID, section_type: str) -> dict:
    """Idempotent: a second submit of a closed section changes nothing."""
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    s = _sections(db, attempt).get(section_type)
    if s is None:
        db.commit()
        raise _err(409, "SECTION_NOT_STARTED")
    _close_section(db, attempt, s, SECTION_SUBMITTED)
    db.commit()
    return {"section_type": section_type, "status": s.status, "attempt_status": attempt.status}


def final_result(attempt: MockTestAttempt, secs: dict[str, MockAttemptSection]) -> dict:
    """Final Score = (Listening + Reading + Writing + Speaking) / 4 (owner 2026-11-28 #3; multilevel_scoring.final_score, half up), its CEFR
    level and the certificate state — computed here only, the frontend shows it. Only a GRADED attempt whose four skills ALL have a score has a
    final score: a skill without one (not graded yet, or a Lesen / Hören without any answer key) is never counted as 0. The CEFR level is the
    stored overall level (the AVERAGE rule = the same average in the same bands)."""
    scores = [secs[t].score if t in secs and not _unscorable(secs[t]) else None for t in SECTIONS]
    final = scoring.final_score(scores) if attempt.status == STATUS_GRADED else None
    level = attempt.result_level if final is not None else None
    return {"final_score": final, "final_max": SECTION_MAX, "cefr_level": level,
            "certificate": multilevel_certificate.view(attempt, final, level)}


def _summary(db: Session, attempt: MockTestAttempt) -> dict:
    secs = _sections(db, attempt)
    g = goethe_module(db, attempt.model_test_id)
    if g is not None:
        return _goethe_summary(attempt, secs, g)
    return {"attempt_id": attempt.id, "status": attempt.status, "started_at": attempt.started_at, "submitted_at": attempt.submitted_at,
            # 300, or less when a section could not be scored (no answer key)
            "total_score": attempt.total_score, "max_score": attempt.max_score or TOTAL_MAX, "result_level": attempt.result_level,
            "sections": {t: ({"score": secs[t].score, "level": secs[t].level, "status": secs[t].status, "no_key": _unscorable(secs[t])}
                             if t in secs else None) for t in SECTIONS}} | final_result(attempt, secs)


def results(db: Session, user: User, attempt_id: UUID) -> dict:
    attempt = _own_attempt(db, user, attempt_id, lock=True)
    _expire_overdue(db, attempt)
    db.commit()
    if attempt.status == STATUS_IN_PROGRESS:
        raise _err(409, "EXAM_NOT_FINISHED")
    if attempt.status == STATUS_CANCELLED:
        raise _err(409, "ATTEMPT_CANCELLED")  # no result: the Modelltest was replaced while the attempt was running
    return _result_detail(db, attempt, include_review=True)


def _result_detail(db: Session, attempt: MockTestAttempt, include_review: bool, audience: str = "student") -> dict:
    secs = _sections(db, attempt)
    test = db.get(ModelTest, attempt.model_test_id)
    komps = _kompetenzen(db, attempt.model_test_id)
    out = _summary(db, attempt) | {"title": test.title if test else "", "duration_seconds": attempt.time_spent_seconds,
                                   "result_rule": attempt.result_rule}
    g = goethe_module(db, attempt.model_test_id)
    is_goethe = g is not None
    sections = []
    for t in SECTIONS:
        s = secs.get(t)
        item = {"type": t, "section_id": s.id if s else None, "title": komps[t].title if t in komps else t, "score": s.score if s else None,
                "max": g.RAW_MAX if is_goethe else SECTION_MAX,
                "points": g.points(t, s.score) if is_goethe and s else None, "points_max": g.POINTS_MAX[t] if is_goethe else None,
                "passed": g.section_passed(t, s.score) if is_goethe and s else None,  # Goethe A1: 15 of 25 points; A2: no per-part mark
                "level": s.level if s else None, "status": s.status if s else "NOT_STARTED",
                "raw_points": s.raw_points if s else None, "raw_max": s.raw_max if s else None,
                "no_key": _unscorable(s),  # Lesen / Hören without any answer key: not scored, not in the total
                "awaiting_grading": bool(s and t in GRADED_SECTIONS and s.score is None), "feedback": s.feedback if s else None,
                # where the score comes from (AUTO table / AI / MANUAL Super Admin) and the AI's state + its explanation (Schreiben / Sprechen)
                "score_source": s.score_source if s else None, "ai_status": s.ai_status if s else None,
                "ai_raw": s.ai_raw if s else None, "ai_raw_max": s.ai_raw_max if s else None,
                "evaluation": evaluation_of(db, s, t, audience) if s and t in GRADED_SECTIONS else None}
        if include_review and s and t in AUTO_SECTIONS and t in komps:
            answers = {a.question_id: a for a in db.scalars(select(MockQuestionAnswer).where(MockQuestionAnswer.attempt_id == attempt.id))}
            item["review"] = [{"question_id": q.id, "question_text": q.question_text,
                               "chosen": [str(v) for v in json.loads(answers[q.id].answer_data or "[]")] if q.id in answers else [],
                               "correct": [str(o.id) for o in q.options if o.is_correct],
                               "has_key": _has_key(q),  # False: not graded (no answer key yet)
                               "options": [{"id": o.id, "option_text": o.option_text} for o in q.options],
                               "is_correct": bool(answers[q.id].is_correct) if q.id in answers else False,
                               # Goethe A2: the transcript of the question's audio part (only after the exam is finished — this is the results view)
                               "explanation": q.explanation if g is goethe_a2 else None}
                              for q in _questions(db, komps[t].id)]
            if g in (goethe_a2, goethe_b1) and t == "HOEREN":
                item["transcripts"] = [{"teil": teil.title, "text": teil.listening_content.transcript} for teil in
                                       db.scalars(select(Teil).where(Teil.kompetenz_id == komps[t].id).order_by(Teil.sort_order))
                                       if teil.listening_content is not None and (teil.listening_content.transcript or "").strip()]
        sections.append(item)
    out["sections"] = sections
    return out


def history(db: Session, user: User, level_ids: list[UUID] | None = None) -> list[dict]:
    ids = _multilevel_level_ids(db) if level_ids is None else level_ids
    if not ids:
        return []
    rows = db.execute(select(MockTestAttempt, ModelTest.title).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
                      .where(MockTestAttempt.user_id == user.id, ModelTest.level_id.in_(ids), MockTestAttempt.status != STATUS_CANCELLED)
                      .order_by(MockTestAttempt.started_at.desc())).all()
    return [_summary(db, a) | {"title": title, "duration_seconds": a.time_spent_seconds} for a, title in rows]


# ============================================================
# Staff: attempts, grading Schreiben / Sprechen, statistics, settings
# ============================================================


def admin_attempts(db: Session, model_test_id: UUID | None = None, status: str | None = None, limit: int = 200,
                   level_ids: list[UUID] | None = None) -> list[dict]:
    ids = _multilevel_level_ids(db) if level_ids is None else level_ids
    if not ids:
        return []
    query = (select(MockTestAttempt, ModelTest.title, User.username, User.email).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
             .join(User, MockTestAttempt.user_id == User.id).where(ModelTest.level_id.in_(ids)))
    if model_test_id:
        query = query.where(MockTestAttempt.model_test_id == model_test_id)
    if status:
        query = query.where(MockTestAttempt.status == status)
    rows = db.execute(query.order_by(MockTestAttempt.started_at.desc()).limit(min(max(limit, 1), 500))).all()
    return [_summary(db, a) | {"title": title, "username": username, "email": email, "duration_seconds": a.time_spent_seconds}
            for a, title, username, email in rows]


def admin_tests(db: Session, level_ids: list[UUID]) -> list[dict]:
    """Every Modelltest of the levels with what still blocks publishing (admin overview)."""
    from app.services.mock_exam.multilevel_service import readiness

    out = []
    for t in _all_tests(db, level_ids):
        attempts = db.scalar(select(func.count()).select_from(MockTestAttempt).where(MockTestAttempt.model_test_id == t.id)) or 0
        out.append({"model_test_id": t.id, "title": t.title, "number": t.sort_order, "status": t.status, "level_id": t.level_id,
                    "provider_id": t.level.provider_id, "attempts": attempts, "readiness": readiness(db, t.id)})
    return out


def admin_attempt_detail(db: Session, attempt_id: UUID) -> dict:
    attempt = db.get(MockTestAttempt, attempt_id)
    if attempt is None or db.get(ModelTest, attempt.model_test_id).level_id not in _exam_level_ids(db):
        raise _err(404, "ATTEMPT_NOT_FOUND")
    _expire_overdue(db, attempt)
    db.commit()
    detail = _result_detail(db, attempt, include_review=True, audience="staff")
    user = db.get(User, attempt.user_id)
    detail["username"] = user.username if user else None
    detail["email"] = user.email if user else None
    tasks = {}
    for w in db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == attempt.id)):
        task = db.get(WritingTask, w.writing_task_id)
        teil = db.get(Teil, task.teil_id) if task else None
        tasks.setdefault("writings", []).append({"teil": teil.title if teil else "", "task_text": task.task_text if task else "",
                                                 "word_limit": task.word_limit if task else None, "rubric": task.evaluation_rubric if task else None,
                                                 "answer_text": w.answer_text, "word_count": w.word_count,
                                                 # old per-task review by a teacher (its own scale) — shown so the Super Admin can carry it over
                                                 "teacher_score": w.teacher_score, "teacher_feedback": w.teacher_feedback})
    for r in db.scalars(select(MockSpeakingSubmission).where(MockSpeakingSubmission.attempt_id == attempt.id)):
        task = db.get(SpeakingTask, r.speaking_task_id)
        teil = db.get(Teil, task.teil_id) if task else None
        tasks.setdefault("recordings", []).append({"submission_id": r.id, "teil": teil.title if teil else "",
                                                   "task_text": task.task_text if task else "", "submitted_at": r.submitted_at,
                                                   "teacher_score": r.teacher_score, "teacher_feedback": r.teacher_feedback})
    detail["writings"] = sorted(tasks.get("writings", []), key=lambda x: x["teil"])
    detail["recordings"] = sorted(tasks.get("recordings", []), key=lambda x: x["teil"])
    # the scoring trail per section for the Super Admin: rule / AI score, override, every AI run and every override (old → new, reason, who, when)
    settings = get_settings(db)
    secs = _sections(db, attempt)
    for item in detail["sections"]:
        s = secs.get(item["type"])
        item["auto_score"] = s.auto_score if s else None
        item["override_score"] = s.override_score if s else None
        item["ai_runs"] = s.ai_runs if s else 0
        item["history"] = _history(db, s.id) if s else []
        item["evaluation_full"] = (_latest_ai(db, s.id) or {}).get("result") if s and item["type"] in GRADED_SECTIONS else None
        item["conversion_missing"] = bool(s and item["type"] == "SCHREIBEN" and s.ai_raw is not None and detail.get("exam") not in ("GOETHE_A1", "GOETHE_A2", "GOETHE_B1")
                                          and scoring.schreiben_score(s.ai_raw, settings["schreiben_table"]) is None)
    return detail


# ============================================================
# AI evaluations + Super Admin overrides (rows in ai_evaluations, kind ML_SECTION)
# ============================================================


def _latest_ai(db: Session, section_id: UUID) -> dict | None:
    from app.models.lesson_skill import EVAL_SOURCE_AI, EVAL_SUCCEEDED, AiEvaluation

    row = db.scalar(select(AiEvaluation).where(AiEvaluation.kind == ML_SECTION_KIND, AiEvaluation.submission_id == section_id,
                                               AiEvaluation.source == EVAL_SOURCE_AI, AiEvaluation.status == EVAL_SUCCEEDED)
                    .order_by(AiEvaluation.created_at.desc()).limit(1))
    return {"result": row.result, "score": row.score, "model": row.model, "created_at": row.created_at} if row else None


def public_evaluation(latest: dict | None) -> dict | None:
    """What the student and the teacher see of the AI result: per Teil score + explanation, criteria, strengths / mistakes / recommendations,
    the transcript of a recording. Never the prompt, the model's raw answer or anything about other students."""
    if not latest or not isinstance(latest.get("result"), dict):
        return None
    r = latest["result"]
    keep = ("raw", "raw_max", "converted", "teile", "summary", "strengths", "mistakes", "recommendations", "limitations", "conversion_missing",
            "scale_version", "max_converted", "needs_admin", "normalization", "scheme")  # scheme: TEIL_V2 (Sprechen 1.1 / 1.2 / 2 / 3), none = older
    out = {k: r.get(k) for k in keep} | {"evaluated_at": latest.get("created_at"), "score_source": "AI"}
    # the field names of the scoring spec (2026-11-28 #2) next to the short ones the UI uses
    return out | {"raw_score": out["raw"], "max_raw_score": out["raw_max"], "converted_score": out["converted"],
                  "max_converted_score": out.get("max_converted") or SECTION_MAX, "scoring_scale_version": out.get("scale_version")}


def evaluation_of(db: Session, s: MockAttemptSection, section_type: str, audience: str = "student") -> dict | None:
    """The explanation shown for a Schreiben / Sprechen section: a person's Teil-by-Teil Sprechen evaluation (teacher / Super Admin, scheme
    TEIL_V2, multilevel_speaking_eval) when there is one — it is what counts, an AI run never replaces it — else the latest AI result.
    audience "staff" (teacher / Super Admin views) also gets the evaluator's id, "student" does not."""
    if section_type == "SPRECHEN":
        from app.services.mock_exam import multilevel_speaking_eval as speaking_eval

        manual = speaking_eval.evaluation_view(db, s, audience)
        if manual is not None:
            return manual
    return public_evaluation(_latest_ai(db, s.id))


def _history(db: Session, section_id: UUID) -> list[dict]:
    from app.models.lesson_skill import AiEvaluation

    rows = db.execute(select(AiEvaluation, User.username).outerjoin(User, AiEvaluation.actor_id == User.id)
                      .where(AiEvaluation.kind == ML_SECTION_KIND, AiEvaluation.submission_id == section_id)
                      .order_by(AiEvaluation.created_at.desc())).all()
    out = []
    for ev, actor in rows:
        r = ev.result if isinstance(ev.result, dict) else {}
        out.append({"id": ev.id, "source": ev.source, "status": ev.status, "score": ev.score, "created_at": ev.created_at, "actor": actor,
                    "model": ev.model, "error": ev.error, "old_score": r.get("old_score"), "new_score": r.get("new_score"),
                    "reason": r.get("reason"), "raw": r.get("raw"), "raw_max": r.get("raw_max"), "cleared": bool(r.get("cleared")),
                    "scale_version": r.get("scale_version"), "normalization": r.get("normalization")})
    return out


def _locked_section(db: Session, attempt_id: UUID, section_type: str) -> tuple[MockTestAttempt, MockAttemptSection]:
    attempt = db.scalar(select(MockTestAttempt).where(MockTestAttempt.id == attempt_id).with_for_update())
    test = db.get(ModelTest, attempt.model_test_id) if attempt else None
    if attempt is None or test is None or test.level_id not in _exam_level_ids(db):
        raise _err(404, "ATTEMPT_NOT_FOUND")
    if attempt.status == STATUS_CANCELLED:
        raise _err(409, "ATTEMPT_CANCELLED")  # never graded, also not by hand
    _expire_overdue(db, attempt)
    s = _sections(db, attempt).get(section_type)
    if s is None or s.status == SECTION_OPEN:
        db.commit()
        raise _err(409, "SECTION_NOT_CLOSED")
    return attempt, s


def override_section(db: Session, admin: User, attempt_id: UUID, section_type: str, score: int | None, reason: str,
                     feedback: str | None = None, raw: float | None = None) -> dict:
    """Super Admin sets (or with score None and no raw clears) the score of any of the four sections. Schreiben / Sprechen may be given as a
    RAW score (Schreiben 0–36, Sprechen 0–21) — converted by the same official table as the AI's (convert_raw); a Schreiben raw score in a range
    the table does not have needs the final score too. Old / new score, raw, scale version, reason, admin and time go to ai_evaluations
    (MANUAL_OVERRIDE) + the audit log; the rule / AI score stays in auto_score and counts again once the override is cleared."""
    from app.models.lesson_skill import EVAL_SOURCE_OVERRIDE, EVAL_SUCCEEDED, AiEvaluation

    if section_type not in SECTIONS:
        raise _err(422, "UNKNOWN_SECTION")
    target = db.get(MockTestAttempt, attempt_id)
    g = goethe_module(db, target.model_test_id) if target is not None else None
    is_goethe = g is not None
    maximum = g.RAW_MAX if is_goethe else SECTION_MAX
    if score is not None and not 0 <= score <= maximum:
        raise _err(422, "SCORE_OUT_OF_RANGE")
    if is_goethe and raw is not None:
        raise _err(422, f"RAW_NOT_USED: a Goethe section score is the raw score (0–{g.RAW_MAX})")
    reason = (reason or "").strip()
    if len(reason) < 3:
        raise _err(422, "REASON_REQUIRED")
    settings = get_settings(db)
    note = None
    if raw is not None:
        if section_type not in GRADED_SECTIONS:
            raise _err(422, "RAW_ONLY_FOR_SCHREIBEN_SPRECHEN")
        try:
            raw, note = scoring.validate_raw_score(section_type, raw)
            converted = convert_raw(section_type, raw, settings)
        except ValueError as exc:
            raise _err(422, f"INVALID_RAW: {exc}") from None
        if converted is None and score is None:
            raise _err(422, "CONVERSION_MISSING: the Schreiben table has no row for this raw score — give the final score too")
        if converted is not None and score is not None and converted != score:
            raise _err(422, f"RAW_SCORE_MISMATCH: raw {raw:g} converts to {converted}")
        score = converted if converted is not None else score
    attempt, s = _locked_section(db, attempt_id, section_type)
    old = s.score
    s.override_score = score
    if score is not None:
        s.graded_by, s.graded_at = admin.id, _now()
    _settle(s, scoring_source(s))
    if feedback is not None:
        s.feedback = feedback.strip() or None
    s.level = section_level(s.score, settings) if s.score is not None and not is_goethe else None
    db.add(AiEvaluation(kind=ML_SECTION_KIND, submission_id=s.id, user_id=attempt.user_id, source=EVAL_SOURCE_OVERRIDE, status=EVAL_SUCCEEDED,
                        score=score, actor_id=admin.id,
                        result={"old_score": old, "new_score": s.score, "reason": reason[:1000], "auto_score": s.auto_score, "cleared": score is None,
                                "section_type": section_type, "attempt_id": str(attempt.id), "raw": raw,
                                "raw_max": scoring.RAW_MAX.get(section_type) if raw is not None else None, "max_converted": maximum,
                                "scale_version": scoring.get_scoring_scale_version(settings) if raw is not None else None,
                                "normalization": note, "score_source": "MANUAL"}))
    _recompute(db, attempt, settings)
    db.commit()
    write_audit(db, actor_id=str(admin.id), action="multilevel_section_override", target_user_id=str(attempt.user_id),
                details=f"attempt={attempt.id}; section={section_type}; old={old}; new={s.score}; raw={raw}; cleared={score is None}"
                        + (f"; {note}" if note else ""))
    return admin_attempt_detail(db, attempt.id)


def grade_section(db: Session, grader: User, attempt_id: UUID, section_type: str, score: int, feedback: str | None, reason: str | None = None) -> dict:
    """Old name of the Super Admin override (kept for the existing endpoint / callers)."""
    return override_section(db, grader, attempt_id, section_type, score, reason or "Bewertung durch den Super Admin", feedback)


def request_reevaluation(db: Session, admin: User, attempt_id: UUID, section_type: str) -> dict:
    """Super Admin: run the AI again for a closed Schreiben / Sprechen section. A manual override is never touched by the new result."""
    if section_type not in GRADED_SECTIONS:
        raise _err(422, "SECTION_AUTO_GRADED")
    attempt, s = _locked_section(db, attempt_id, section_type)
    if not _has_work(db, attempt, s):
        db.commit()
        raise _err(409, "NOTHING_TO_EVALUATE")
    s.ai_status, s.ai_claimed_at = AI_PENDING, None
    db.commit()
    write_audit(db, actor_id=str(admin.id), action="multilevel_ai_reevaluate", target_user_id=str(attempt.user_id),
                details=f"attempt={attempt.id}; section={section_type}")
    return admin_attempt_detail(db, attempt.id)


def convert_raw(section_type: str, raw: float, settings: dict) -> int | None:
    """The one place a Schreiben / Sprechen raw score becomes 0–75 (official tables in the settings). None: the Schreiben table has no row."""
    if section_type == "SCHREIBEN":
        return scoring.writing_raw_to_rating(raw, settings["schreiben_table"])
    return scoring.speaking_raw_to_rating(raw, settings["sprechen_table"])


def apply_ai_result(db: Session, s: MockAttemptSection, raw: float, raw_max: float, settings: dict, needs_admin: bool = False) -> None:
    """Store the AI's raw score on the section and settle the score (the caller holds the attempt lock and commits). `needs_admin`: the AI
    could not judge everything (e.g. a recording nobody could hear) — the raw score is kept, the section waits for the Super Admin."""
    s.ai_raw, s.ai_raw_max = raw, raw_max
    is_goethe = _goethe_section(db, s)
    if needs_admin:
        s.auto_score = None
    else:
        s.auto_score = int(raw) if is_goethe else convert_raw(s.section_type, raw, settings)
    s.ai_status = AI_DONE if s.auto_score is not None else AI_NEEDS_ADMIN
    _settle(s, SOURCE_AI)
    s.level = section_level(s.score, settings) if s.score is not None and not is_goethe else None


def rescore_attempt(db: Session, attempt: MockTestAttempt, settings: dict) -> bool:
    """Recompute one finished attempt under the current tables (overrides stay). Older rows without a scoring trail: a Schreiben / Sprechen
    score given by a teacher / admin becomes a manual score, one that was never graded is queued for the AI. True when anything changed."""
    secs = _sections(db, attempt)
    if not secs or attempt.status == STATUS_CANCELLED:
        return False  # a cancelled attempt, or one without any section row (never really started): nothing to score, its status stays
    before = (attempt.total_score, attempt.result_level, tuple((t, secs[t].score, secs[t].level) for t in sorted(secs)))
    for s in secs.values():
        if s.status == SECTION_OPEN:
            continue
        if s.section_type in AUTO_SECTIONS:
            if s.raw_max:
                _apply_auto(s, settings)
            continue
        if s.score_source is None and s.override_score is None:
            if s.score is not None and s.graded_by is not None:
                s.override_score, s.score_source = s.score, SOURCE_MANUAL  # graded by a person before the AI existed
            elif s.score is not None and s.raw_points == 0 and s.raw_max is None:
                s.auto_score, s.score_source = s.score, SOURCE_AUTO  # nothing written / recorded
            elif s.score is None and s.ai_status is None and _has_work(db, attempt, s):
                # a teacher already scored a submission (old per-task review, its own scale): never let the AI replace a person —
                # the Super Admin sets the section score (the teacher's score is shown next to the text / recording)
                s.ai_status = AI_NEEDS_ADMIN if _has_teacher_score(db, attempt, s) else AI_PENDING
        # the table may have changed: re-convert a stored raw score of the CURRENT scale (Schreiben 0–36, Sprechen 0–21; an old Sprechen raw of
        # the former 6-criteria scheme is never put through the new table — it needs a new AI run: scripts/multilevel_speaking_rescore)
        on_scale = s.ai_raw is not None and (s.ai_raw_max or 0) == scoring.RAW_MAX[s.section_type]
        if on_scale and s.ai_status == AI_DONE:
            apply_ai_result(db, s, s.ai_raw, s.ai_raw_max, settings)
        elif on_scale and s.ai_status == AI_NEEDS_ADMIN and s.section_type == "SCHREIBEN":
            apply_ai_result(db, s, s.ai_raw, s.ai_raw_max, settings)  # a completed Schreiben table converts it now
    _recompute(db, attempt, settings, secs)
    after = (attempt.total_score, attempt.result_level, tuple((t, secs[t].score, secs[t].level) for t in sorted(secs)))
    return before != after


def statistics(db: Session) -> dict:
    ids = _multilevel_level_ids(db)
    if not ids:
        return {"attempts": 0, "finished": 0, "graded": 0, "sections": {}, "levels": {}, "tests": []}
    base = (select(MockTestAttempt).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
            .where(ModelTest.level_id.in_(ids), MockTestAttempt.status != STATUS_CANCELLED))
    attempts = list(db.scalars(base))
    secs = list(db.scalars(select(MockAttemptSection).where(MockAttemptSection.attempt_id.in_([a.id for a in attempts])))) if attempts else []
    by_type: dict[str, list[int]] = {t: [] for t in SECTIONS}
    for s in secs:
        if s.score is not None:
            by_type[s.section_type].append(s.score)
    levels: dict[str, int] = {}
    for a in attempts:
        if a.result_level:
            levels[a.result_level] = levels.get(a.result_level, 0) + 1
    tests = {}
    for a in attempts:
        tests.setdefault(a.model_test_id, []).append(a)
    titles = {t.id: t.title for t in db.scalars(select(ModelTest).where(ModelTest.id.in_(list(tests))))} if tests else {}
    return {"attempts": len(attempts), "finished": sum(1 for a in attempts if a.status != STATUS_IN_PROGRESS),
            "graded": sum(1 for a in attempts if a.status == STATUS_GRADED),
            "sections": {t: {"count": len(v), "average": round(sum(v) / len(v), 1) if v else None} for t, v in by_type.items()},
            "levels": levels,
            "tests": sorted(({"model_test_id": k, "title": titles.get(k, ""), "attempts": len(v),
                              "average_total": (round(sum(a.total_score for a in v if a.total_score is not None) / n, 1)
                                                if (n := sum(1 for a in v if a.total_score is not None)) else None)} for k, v in tests.items()),
                            key=lambda x: x["title"])}


def update_settings(db: Session, actor: User, score_50: str | None = None, overall_rule: str | None = None, *, bands: dict | None = None,
                    lesen_table: list | None = None, schreiben_table: list | None = None, sprechen_table: list | None = None) -> dict:
    """Super Admin: overall rule, level bands, Lesen / Hören table, Schreiben table (each optional — what is not sent stays). Every finished
    attempt is recomputed under the new settings (overrides stay); audited with what changed."""
    current = get_settings(db)
    value = {k: current[k] for k in DEFAULT_SETTINGS}
    try:
        if score_50 is not None:
            if score_50 not in SCORE_50_CHOICES:
                raise ValueError("score_50")
            value["score_50"] = score_50
        if overall_rule is not None:
            if overall_rule not in OVERALL_RULES:
                raise ValueError("overall_rule")
            value["overall_rule"] = overall_rule
        if bands is not None:
            value["bands"] = scoring.validate_bands(bands)
        if lesen_table is not None:
            value["lesen_table"] = scoring.validate_lesen_table(lesen_table)
        if schreiben_table is not None:
            value["schreiben_table"] = scoring.validate_schreiben_table(schreiben_table)
        if sprechen_table is not None:
            value["sprechen_table"] = scoring.validate_sprechen_table(sprechen_table)
    except ValueError as exc:
        raise _err(422, f"INVALID_SETTING: {exc}") from None
    row = db.scalar(select(AppSetting).where(AppSetting.key == SETTINGS_KEY).with_for_update())
    if row is None:
        db.add(AppSetting(key=SETTINGS_KEY, value=value, updated_by=actor.id))
    else:
        row.value, row.updated_by = value, actor.id
    db.flush()
    settings = get_settings(db)
    ids = _multilevel_level_ids(db)
    changed = 0
    if ids:
        for a in db.scalars(select(MockTestAttempt).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
                            .where(ModelTest.level_id.in_(ids), MockTestAttempt.status != STATUS_IN_PROGRESS).with_for_update(of=MockTestAttempt)):
            changed += int(rescore_attempt(db, a, settings))
    db.commit()
    what = [k for k in DEFAULT_SETTINGS if value[k] != current[k]]
    write_audit(db, actor_id=str(actor.id), action="multilevel_scoring_settings",
                details=f"changed={','.join(what) or 'nothing'}; overall_rule={settings['overall_rule']}; bands={settings['bands']}; results_changed={changed}")
    return settings_view(settings) | {"results_changed": changed}


def settings_view(settings: dict) -> dict:
    """Settings + what the admin needs to read them: the Schreiben raw ranges the table does not convert, the owner's defaults."""
    return settings | {"schreiben_missing": scoring.missing_schreiben_ranges(settings["schreiben_table"]),
                       "defaults": {"bands": scoring.DEFAULT_BANDS, "lesen_table": scoring.default_lesen_table(),
                                    "schreiben_table": scoring.DEFAULT_SCHREIBEN_TABLE, "sprechen_table": scoring.DEFAULT_SPRECHEN_TABLE},
                       "schreiben_teil_max": scoring.SCHREIBEN_TEIL_MAX, "sprechen_criteria": [n for _, n in scoring.SPRECHEN_CRITERIA],
                       "sprechen_task_max": scoring.SPRECHEN_TASK_MAX, "raw_max": scoring.RAW_MAX,
                       "sprechen_teil_max": scoring.SPRECHEN_TEIL_MAX, "sprechen_scheme": scoring.SPRECHEN_SCHEME,
                       "scale_version": scoring.get_scoring_scale_version(settings)}
