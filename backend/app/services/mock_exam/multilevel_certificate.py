"""Multilevel Modelltest certificate (Vorbereitung → Multilevel, owner 2026-11-28 #3) — derived from the attempt, nothing copied or stored.

Eligibility = a GRADED attempt whose four skills (Hören, Lesen, Schreiben, Sprechen) ALL have a 0–75 score, whose overall level was decided by
the owner's average rule (`result_rule` AVERAGE), and whose CEFR level — Final Score = (Listening + Reading + Writing + Speaking) / 4, half up
(multilevel_exam_service.final_result) in the bands 65–75 C1 / 51–64 B2 / 38–50 B1 — is B1, B2 or C1. Below B1 (0–37) never gets one.
The certificate always shows the attempt's current result: a Super Admin override or an AI re-evaluation changes it, and a result that falls
below B1 has no certificate any more (nothing to revoke). Number = "VIZU-MT-<year of the exam>-<first 10 hex digits of the attempt id>": stable,
one per attempt, no sequence / column / migration. Listed by the certificate registry as "mt:<attempt id>" (source VORBEREITUNG); the PDF
(multilevel_certificate_pdf) is rendered on request for its owner (/my-certificates/{id}/pdf) and staff (/admin/zertifikate/{id}/pdf).
The exam service imports this module; this module imports the exam service only inside functions (no import cycle)."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mock_attempt_section import MockAttemptSection
from app.models.mock_test_attempt import STATUS_GRADED, MockTestAttempt
from app.models.model_test import OLD_VERSION_SUFFIX, ModelTest
from app.models.user import User
from app.services.mock_exam import multilevel_scoring as scoring

DISPLAY_TZ = timezone(timedelta(hours=5))  # Tashkent (no DST): the exam date as the student experienced it
OFFICIAL_RULE = "AVERAGE"
ITEM_PREFIX = "mt"
# Listening, Reading, Writing, Speaking — the owner's order
SKILLS = (("HOEREN", "Hören"), ("LESEN", "Lesen"), ("SCHREIBEN", "Schreiben"), ("SPRECHEN", "Sprechen"))

# why there is no certificate (machine-readable; the UI maps them to its own text)
NOT_GRADED = "NOT_GRADED"  # the exam is not finished or a Schreiben / Sprechen score is still missing
INCOMPLETE = "INCOMPLETE"  # finished, but not all four skills have a score (e.g. a Lesen / Hören without any answer key)
OTHER_RULE = "OTHER_RULE"  # the overall level was decided by another rule than the average
BELOW_B1 = "BELOW_B1"
NOT_MULTILEVEL = "NOT_MULTILEVEL"


class CertificateUnavailable(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class CertificateData:
    student_name: str
    test_title: str
    level: str
    final_score: int
    skills: tuple[tuple[str, int], ...]  # (German label, score 0–75) in SKILLS order
    exam_date: datetime
    certificate_number: str


def _local(moment: datetime) -> datetime:
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(DISPLAY_TZ)


def certificate_number(attempt: MockTestAttempt) -> str:
    attempt_id = attempt.id if isinstance(attempt.id, UUID) else UUID(str(attempt.id))
    return f"VIZU-MT-{_local(attempt.submitted_at or attempt.started_at).year}-{attempt_id.hex[:10].upper()}"


def unavailable_reason(attempt: MockTestAttempt, final_score: int | None, level: str | None) -> str | None:
    if attempt.status != STATUS_GRADED:
        return NOT_GRADED
    if final_score is None:
        return INCOMPLETE
    if attempt.result_rule != OFFICIAL_RULE:
        return OTHER_RULE
    if level not in scoring.CERTIFIED_LEVELS:
        return BELOW_B1
    return None


def view(attempt: MockTestAttempt, final_score: int | None, level: str | None) -> dict:
    """The certificate part of every result summary (student, history, admin)."""
    reason = unavailable_reason(attempt, final_score, level)
    ok = reason is None
    return {"available": ok, "reason": reason, "level": level if ok else None, "number": certificate_number(attempt) if ok else None,
            "item_id": f"{ITEM_PREFIX}:{attempt.id}" if ok else None}


def student_name(user: User | None) -> str:
    if user is None:
        return ""
    return f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username


def build(db: Session, attempt: MockTestAttempt, user: User | None = None) -> CertificateData:
    """Everything printed on the certificate, from the database only (raises CertificateUnavailable). Callers check who may see it."""
    from app.services.mock_exam import multilevel_exam_service as exam

    test = db.get(ModelTest, attempt.model_test_id)
    if test is None or test.level_id not in exam._multilevel_level_ids(db):
        raise CertificateUnavailable(NOT_MULTILEVEL)
    secs = exam._sections(db, attempt)
    result = exam.final_result(attempt, secs)
    cert = result["certificate"]
    if not cert["available"]:
        raise CertificateUnavailable(cert["reason"])
    return CertificateData(student_name=student_name(user or db.get(User, attempt.user_id)), test_title=(test.title or "Multilevel-Modelltest").removesuffix(OLD_VERSION_SUFFIX),
                           level=result["cefr_level"], final_score=result["final_score"],
                           skills=tuple((label, secs[t].score) for t, label in SKILLS),
                           exam_date=attempt.submitted_at, certificate_number=cert["number"])


def collect(db: Session, user_id: UUID | None = None) -> list[dict]:
    """Every attempt that has a certificate now (or only one student's) — for the certificate registry. Three queries, no N+1."""
    from app.services.mock_exam import multilevel_exam_service as exam

    ids = exam._multilevel_level_ids(db)
    if not ids:
        return []
    query = (select(MockTestAttempt, ModelTest.title).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
             .where(ModelTest.level_id.in_(ids), MockTestAttempt.status == STATUS_GRADED,
                    MockTestAttempt.result_level.in_(scoring.CERTIFIED_LEVELS), MockTestAttempt.result_rule == OFFICIAL_RULE))
    if user_id is not None:
        query = query.where(MockTestAttempt.user_id == user_id)
    rows = db.execute(query).all()
    if not rows:
        return []
    secs: dict = defaultdict(dict)
    for s in db.scalars(select(MockAttemptSection).where(MockAttemptSection.attempt_id.in_([a.id for a, _ in rows]))):
        secs[s.attempt_id][s.section_type] = s
    out = []
    for a, title in rows:
        result = exam.final_result(a, secs.get(a.id, {}))
        if result["certificate"]["available"]:
            out.append({"attempt": a, "title": title.removesuffix(OLD_VERSION_SUFFIX), "final_score": result["final_score"], "level": result["cefr_level"],
                        "number": result["certificate"]["number"]})
    return out
