"""Certificate of a Goethe A1 Modelltest ("VIZU-Academy Vorbereitung zum Goethe", owner 2026-11-30) — derived from the attempt, nothing is stored.

One certificate per attempt with at least ONE PASSED part (owner 2026-12-09: every part is worth 25 points, passed from 15; the certificate lists only the parts that
were passed, and says so when all four were - then it carries the total and the Prädikat). It always shows the attempt's current result (a Super Admin override
or a new AI run changes it; with no passed part there is none any more). Number "VIZU-GA1-<year of the exam>-<first 10 hex digits of the
attempt id>"; registry item "ga1:<attempt id>" (source VORBEREITUNG). It is a practice certificate of VIZU Academy and says so on its face — not a
certificate of the Goethe-Institut, no Goethe branding. The PDF uses the VIZU certificate family (vizu_multilevel/certificate_pdf, unchanged).
The exam service imports this module; this module imports the exam service only inside functions (no import cycle)."""

import io
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from fastapi.responses import Response
from reportlab.lib.colors import white
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mock_attempt_section import MockAttemptSection
from app.models.mock_test_attempt import STATUS_GRADED, MockTestAttempt
from app.models.model_test import ModelTest
from app.models.user import User
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import multilevel_certificate_pdf as layout
from app.services.mock_exam.multilevel_certificate import _local, student_name
from app.services.vizu_multilevel import certificate_pdf as base

ITEM_PREFIX = "ga1"
TITLE = "VIZU-Academy Vorbereitung zum Goethe"
DISCLAIMER = "Übungszertifikat der VIZU-Academy für einen Modelltest – kein offizielles Zertifikat des Goethe-Instituts."
GRADE_LABELS = {"SEHR_GUT": "sehr gut", "GUT": "gut", "BEFRIEDIGEND": "befriedigend"}
PARTS = (("HOEREN", "Hören"), ("LESEN", "Lesen"), ("SCHREIBEN", "Schreiben"), ("SPRECHEN", "Sprechen"))

NOT_GRADED = "NOT_GRADED"  # the exam is not finished or a Schreiben / Sprechen score is still missing
NOT_PASSED = "NOT_PASSED"  # no part reached 15 of 25 points
NOT_GOETHE = "NOT_GOETHE_A1"


class CertificateUnavailable(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class CertificateData:
    student_name: str
    test_title: str
    total: int
    grade: str  # German Prädikat (only meaningful when all_passed)
    parts: tuple[tuple[str, float, int], ...]  # the PASSED parts: (label, result points, maximum)
    exam_date: datetime
    certificate_number: str
    level: str = goethe.LEVEL_CODE
    all_passed: bool = True  # the exam itself was passed (all four parts)


def certificate_number(attempt: MockTestAttempt) -> str:
    attempt_id = attempt.id if isinstance(attempt.id, UUID) else UUID(str(attempt.id))
    return f"VIZU-GA1-{_local(attempt.submitted_at or attempt.started_at).year}-{attempt_id.hex[:10].upper()}"


def passed_types(secs: dict[str, MockAttemptSection]) -> list[str]:
    """The parts (in certificate order) that reached the pass mark."""
    return [t for t, _ in PARTS if t in secs and goethe.section_passed(t, secs[t].score)]


def unavailable_reason(attempt: MockTestAttempt, secs: dict[str, MockAttemptSection]) -> str | None:
    if attempt.status != STATUS_GRADED or attempt.result_rule != goethe.RULE or attempt.total_score is None:
        return NOT_GRADED
    return None if passed_types(secs) else NOT_PASSED


def view(attempt: MockTestAttempt, secs: dict[str, MockAttemptSection]) -> dict:
    """The certificate part of a result summary (student, history, admin) — same shape as the Multilevel one."""
    reason = unavailable_reason(attempt, secs)
    ok = reason is None
    return {"available": ok, "reason": reason, "level": goethe.LEVEL_CODE if ok else None, "number": certificate_number(attempt) if ok else None,
            "item_id": f"{ITEM_PREFIX}:{attempt.id}" if ok else None}


def build(db: Session, attempt: MockTestAttempt, user: User | None = None) -> CertificateData:
    """Everything printed on the certificate, from the database only (raises CertificateUnavailable). Callers check who may see it."""
    test = db.get(ModelTest, attempt.model_test_id)
    if not goethe.is_goethe_test(db, test):
        raise CertificateUnavailable(NOT_GOETHE)
    secs = {s.section_type: s for s in db.scalars(select(MockAttemptSection).where(MockAttemptSection.attempt_id == attempt.id))}
    reason = unavailable_reason(attempt, secs)
    if reason:
        raise CertificateUnavailable(reason)
    passed = passed_types(secs)
    return CertificateData(student_name=student_name(user or db.get(User, attempt.user_id)), test_title=test.title,
                           total=attempt.total_score, grade=GRADE_LABELS.get(attempt.result_level, ""),
                           parts=tuple((label, goethe.points(t, secs[t].score), goethe.POINTS_MAX[t]) for t, label in PARTS if t in passed),
                           all_passed=len(passed) == len(PARTS) and attempt.result_level in GRADE_LABELS,
                           exam_date=attempt.submitted_at, certificate_number=certificate_number(attempt))


def collect(db: Session, user_id: UUID | None = None) -> list[dict]:
    """Every attempt with a passed part (or only one student's) — for the certificate registry."""
    ids = goethe.level_ids(db)
    if not ids:
        return []
    query = (select(MockTestAttempt, ModelTest.title).join(ModelTest, MockTestAttempt.model_test_id == ModelTest.id)
             .where(ModelTest.level_id.in_(ids), MockTestAttempt.status == STATUS_GRADED, MockTestAttempt.result_rule == goethe.RULE))
    if user_id is not None:
        query = query.where(MockTestAttempt.user_id == user_id)
    rows = db.execute(query).all()
    secs: dict = {}
    for s in db.scalars(select(MockAttemptSection).where(MockAttemptSection.attempt_id.in_([a.id for a, _ in rows]))):
        secs.setdefault(s.attempt_id, {})[s.section_type] = s
    return [{"attempt": a, "title": title, "total": a.total_score, "number": certificate_number(a)} for a, title in rows if passed_types(secs.get(a.id, {}))]


# ============================================================
# PDF
# ============================================================


def _points(value: float) -> str:
    return f"{value:g}".replace(".", ",")


def _body(c: Canvas, theme, data: CertificateData) -> None:
    cx = base.PAGE_W / 2
    base._centered(c, "ZERTIFIKAT", 440, base.SERIF_BOLD, 36, base.INK, char_space=7)
    c.setStrokeColor(theme.accent)
    c.setLineWidth(1.2)
    c.line(cx - 46, 427, cx + 46, 427)
    base._centered(c, TITLE, 407, base.SANS_BOLD, 15, theme.accent)
    subtitle = f"{goethe.EXAM_NAME} · {data.test_title}"
    base._centered(c, subtitle, 390, base.SANS, base._fit_size(subtitle, base.SANS, 560, 10, 7.5), base.MUTED, char_space=0.6)

    base._centered(c, "Hiermit wird bestätigt, dass", 362, base.SERIF_ITALIC, 13, base.MUTED)
    size = base._fit_size(data.student_name, base.SERIF_BOLD, 560, 30, 16)
    base._centered(c, data.student_name, 330, base.SERIF_BOLD, size, base.INK)
    c.setStrokeColor(base.RULE)
    c.setLineWidth(0.7)
    c.line(cx - 210, 320, cx + 210, 320)
    base._centered(c, "diesen Modelltest der VIZU-Academy bestanden hat." if data.all_passed else "die folgenden Teile des Modelltests der VIZU-Academy bestanden hat:",
                   298, base.SERIF, 13, base.INK)

    label = f"{data.total} / {goethe.TOTAL_MAX} Punkte  ·  {data.grade}" if data.all_passed else f"{len(data.parts)} von {len(PARTS)} Teilen bestanden"
    width = base._text_width(label, base.SERIF_BOLD, 20, 0.8) + 48
    c.saveState()
    c.setFillColor(theme.accent)
    c.roundRect(cx - width / 2, 250, width, 36, 6, stroke=0, fill=1)
    c.restoreState()
    base._centered(c, label, 261, base.SERIF_BOLD, 20, white, char_space=0.8)

    cell_w, cell_h, gap = 112, 40, 12
    x = cx - (len(data.parts) * cell_w + (len(data.parts) - 1) * gap) / 2  # only the passed parts, centred
    y = 194
    for name, got, maximum in data.parts:
        c.saveState()
        c.setFillColor(theme.accent_soft)
        c.setStrokeColor(base.RULE)
        c.setLineWidth(0.5)
        c.roundRect(x, y, cell_w, cell_h, 5, stroke=1, fill=1)
        c.restoreState()
        base._centered(c, name.upper(), y + 26, base.SANS_BOLD, 7.5, base.MUTED, char_space=1.2, x=x + cell_w / 2)
        base._centered(c, f"{_points(got)} / {maximum}", y + 9, base.SANS_BOLD, 13, base.INK, x=x + cell_w / 2)
        x += cell_w + gap
    base._centered(c, f"Jeder Teil zählt {goethe.SECTION_POINTS} Punkte; bestanden ab {goethe.SECTION_PASS} Punkten je Teil.", 176, base.SANS, 9, base.MUTED)
    base._centered(c, DISCLAIMER, 160, base.SANS_BOLD, 9, base.INK)


def render_certificate_pdf(data: CertificateData) -> bytes:
    theme = replace(base.CERTIFICATE_THEMES["B1"], level=goethe.LEVEL_CODE)  # the ring seal says A1
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=(base.PAGE_W, base.PAGE_H), pageCompression=1)
    c.setTitle(f"{TITLE} – {data.test_title}")
    c.setAuthor("VIZU-Academy")
    c.setSubject(DISCLAIMER)
    c.setCreator("VIZU-Academy")
    c.setKeywords(f"Übungszertifikat, A1, Modelltest, {data.certificate_number}")
    c.setFillColor(white)
    c.rect(0, 0, base.PAGE_W, base.PAGE_H, stroke=0, fill=1)
    base._frame(c, theme)
    if theme.watermark:
        base._watermark(c)
    if theme.guilloche:
        base._guilloche(c, theme)
    base._corners(c, theme)
    base._header(c, theme)
    _body(c, theme, data)
    layout._footer(c, theme, data)  # date, number, director, seal, website — the same footer as the other Modelltest certificate
    c.showPage()
    c.save()
    return buffer.getvalue()


def certificate_pdf_response(data: CertificateData) -> Response:
    name = f"VIZU-Zertifikat-Goethe-A1-{data.certificate_number}.pdf"
    return Response(content=render_certificate_pdf(data), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})
