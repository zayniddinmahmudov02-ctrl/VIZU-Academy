"""Multilevel Modelltest certificate PDF (A4 landscape, vector-only, reportlab) — owner 2026-11-28 #3.

Same certificate family as every VIZU certificate: the B1 / B2 / C1 level themes (frame, corners, guilloche, seal, watermark), the header with
the official logo, fonts and colours come from services/vizu_multilevel/certificate_pdf.py (imported, that module is not changed). This module
only draws its own body — the student, the Modelltest, the level badge, the four skills × 0–75 and the final score (their average) — and the
footer with the exam date and the certificate number. All text German, like the other VIZU certificates. No external calls."""

import io

from fastapi.responses import Response
from reportlab.lib.colors import white
from reportlab.pdfgen.canvas import Canvas

from app.services.mock_exam.multilevel_certificate import CertificateData
from app.services.mock_exam.multilevel_scoring import SECTION_MAX
from app.services.vizu_multilevel import certificate_pdf as base
from app.services.vizu_multilevel.certificate_service import german_date


def _badge(c: Canvas, theme, level: str) -> None:
    cx = base.PAGE_W / 2
    label = f"Niveau {level}"
    bw, bh = base._text_width(label, base.SERIF_BOLD, 22, 1.5) + 48, 36
    c.saveState()
    c.setFillColor(theme.accent)
    c.roundRect(cx - bw / 2, 255, bw, bh, 6, stroke=0, fill=1)
    if level in ("B2", "C1"):
        c.setStrokeColor(base.GOLD)
        c.setLineWidth(0.8)
        c.roundRect(cx - bw / 2 + 3, 258, bw - 6, bh - 6, 4, stroke=1, fill=0)
    c.restoreState()
    base._centered(c, label, 266, base.SERIF_BOLD, 22, base.GOLD_LIGHT if level == "C1" else white, char_space=1.5)


def _body(c: Canvas, theme, data: CertificateData) -> None:
    cx = base.PAGE_W / 2
    base._centered(c, "ZERTIFIKAT", 432, base.SERIF_BOLD, 40, base.INK, char_space=7)
    c.setStrokeColor(theme.accent)
    c.setLineWidth(1.2)
    c.line(cx - 46, 418, cx + 46, 418)
    subtitle = f"VIZU-Vorbereitung · {data.test_title}"
    base._centered(c, subtitle, 400, base.SANS, base._fit_size(subtitle, base.SANS, 560, 10, 7.5), base.MUTED, char_space=1.2)

    base._centered(c, "Hiermit wird bestätigt, dass", 368, base.SERIF_ITALIC, 13, base.MUTED)
    size = base._fit_size(data.student_name, base.SERIF_BOLD, 560, 31, 16)
    base._centered(c, data.student_name, 334, base.SERIF_BOLD, size, base.INK)
    c.setStrokeColor(base.RULE)
    c.setLineWidth(0.7)
    c.line(cx - 210, 324, cx + 210, 324)
    base._centered(c, "den Multilevel-Modelltest der VIZU-Akademie erfolgreich abgelegt und das", 302, base.SERIF, 13, base.INK)
    _badge(c, theme, data.level)
    base._centered(c, "nach dem Gemeinsamen Europäischen Referenzrahmen (GER) erreicht hat.", 234, base.SERIF, 13, base.INK)

    # the four skills (0–75 each), then the final score = their average
    cell_w, cell_h, gap = 112, 40, 12
    x = cx - (4 * cell_w + 3 * gap) / 2
    y = 172
    for label, score in data.skills:
        c.saveState()
        c.setFillColor(theme.accent_soft)
        c.setStrokeColor(base.RULE)
        c.setLineWidth(0.5)
        c.roundRect(x, y, cell_w, cell_h, 5, stroke=1, fill=1)
        c.restoreState()
        base._centered(c, label.upper(), y + 26, base.SANS_BOLD, 7.5, base.MUTED, char_space=1.2, x=x + cell_w / 2)
        base._centered(c, f"{score} / {SECTION_MAX}", y + 9, base.SANS_BOLD, 13, base.INK, x=x + cell_w / 2)
        x += cell_w + gap
    base._centered(c, f"Gesamtergebnis (Durchschnitt der vier Fertigkeiten): {data.final_score} / {SECTION_MAX} Punkte", 150, base.SANS_BOLD, 11.5,
                   theme.accent if data.level != "C1" else base.INK)


def _footer(c: Canvas, theme, data: CertificateData) -> None:
    left_x = base.MARGIN + 62
    c.setFillColor(base.INK)
    c.setFont(base.SANS_BOLD, 10.5)
    c.drawString(left_x, 98, f"Prüfungsdatum: {german_date(data.exam_date)}")
    c.setFont(base.SANS, 8.5)
    c.setFillColor(base.MUTED)
    c.drawString(left_x, 82, f"Zertifikatsnummer: {data.certificate_number}")

    right_cx = base.PAGE_W - base.MARGIN - 150
    c.setStrokeColor(base.INK)
    c.setLineWidth(0.7)
    c.line(right_cx - 95, 106, right_cx + 95, 106)
    base._centered(c, base.DIRECTOR_NAME, 90, base.SERIF_BOLD, 13, base.INK, x=right_cx)
    base._centered(c, base.DIRECTOR_TITLE, 76, base.SANS, 8.5, base.MUTED, char_space=0.6, x=right_cx)

    base._seal(c, theme, base.PAGE_W / 2, 106)

    link_y = 50
    color = theme.accent if data.level != "C1" else base.INK
    base._centered(c, base.WEBSITE, link_y, base.SANS, 9, color, char_space=0.4)
    w = base._text_width(base.WEBSITE, base.SANS, 9, 0.4)
    c.linkURL(base.WEBSITE, (base.PAGE_W / 2 - w / 2, link_y - 3, base.PAGE_W / 2 + w / 2, link_y + 10), relative=0, thickness=0)


def render_certificate_pdf(data: CertificateData) -> bytes:
    theme = base.CERTIFICATE_THEMES[data.level]  # B1 / B2 / C1 only (multilevel_certificate never builds one below B1)
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=(base.PAGE_W, base.PAGE_H), pageCompression=1)
    c.setTitle(f"VIZU-Zertifikat – Multilevel-Modelltest – Niveau {data.level}")
    c.setAuthor("VIZU-Akademie")
    c.setSubject(f"Multilevel-Modelltest: {data.test_title}")
    c.setCreator("VIZU-Akademie")
    c.setKeywords(f"Zertifikat, Multilevel-Modelltest, Niveau {data.level}, {data.certificate_number}")
    c.setFillColor(white)
    c.rect(0, 0, base.PAGE_W, base.PAGE_H, stroke=0, fill=1)
    base._frame(c, theme)  # paints the white inner area — decorations go on top
    if theme.watermark:
        base._watermark(c)
    if theme.guilloche:
        base._guilloche(c, theme)
    base._corners(c, theme)
    base._header(c, theme)
    _body(c, theme, data)
    _footer(c, theme, data)
    c.showPage()
    c.save()
    return buffer.getvalue()


def pdf_filename(data: CertificateData) -> str:
    return f"VIZU-Modelltest-Zertifikat-{data.level}-{data.certificate_number}.pdf"


def certificate_pdf_response(data: CertificateData) -> Response:
    return Response(content=render_certificate_pdf(data), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{pdf_filename(data)}"', "Cache-Control": "private, no-store"})
