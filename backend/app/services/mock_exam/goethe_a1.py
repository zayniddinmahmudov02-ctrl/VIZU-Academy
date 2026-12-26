"""Goethe A1 Modelltests (Vorbereitung → Goethe A1, the youth exam "Goethe-Zertifikat A1: Fit in Deutsch 1" of the owner's book "Arena A1"):
level identification, the official scoring and the AI grading of Schreiben / Sprechen. The exam itself (timed sections, saving, results) is the
engine of multilevel_exam_service, which dispatches here for these tests.

Scoring (Goethe-Institut, Durchführungsbestimmungen A1–A2 Fit in Deutsch 1, Stand 1 September 2025, and Übungssatz 01):
* Every part is marked in raw points 0–12 (stored in mock_attempt_sections.score): Hören 12 questions, Lesen 12 questions, Schreiben 12,
  Sprechen 12 (Teil 1 0–2, Teil 2 0–4, Teil 3 0–4, Aussprache 0–2).
* Result points (owner 2026-12-09): every part counts 25 points = raw × 25 / 12 (one decimal); total = the sum rounded half up to whole points, max 100.
* A part is passed with at least 15 of its 25 points (60 %, raw 8 of 12 and up). The exam is passed when ALL four parts are taken and passed; the certificate
  lists the parts that were passed (one passed part is enough for a certificate). Prädikate of a fully passed exam: 84–100 sehr gut, 67–83 gut, 60–66 befriedigend
  (the official 60-point scale × 5/3), otherwise nicht bestanden.
* Schreiben: two criteria — Kommunikative Gestaltung / Inhalt / Umfang 0–3 (3 = fits and at least 30 words, 2 = largely fits, 20–30 words,
  1 = partly fits / too short / copied, 0 = does not fit) and Formale Richtigkeit 0–3 (0 = unintelligible). Either 0 → the whole Schreiben is 0.
  Two raters score both and are added: raw = (A + B) × 2. The word limits are enforced here, not by the AI.
* Sprechen on the platform: the student records alone, so in Teil 2 / 3 they ask and answer / request and react themselves.
The platform's certificate is a practice certificate of VIZU Academy, never a Goethe-Institut certificate (goethe_a1_certificate)."""

import math
import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.certification_provider import CertificationProvider
from app.models.mock_exam_level import MockExamLevel
from app.models.model_test import ModelTest

PROVIDER_CODE = "GOETHE"
EXAM_CODE, AREA = "GOETHE_A1", "goethe-a1"  # the `exam` value of a result, the /vorbereitung/<area> pages
LEVEL_CODE = "A1"
RULE = "FIT1"  # mock_test_attempts.result_rule of these attempts
EXAM_NAME = "Goethe-Zertifikat A1: Fit in Deutsch 1"
RAW_MAX = 12
SECTION_POINTS = 25  # every part is worth 25 points (owner 2026-12-09; before: Hören / Sprechen 18, Lesen / Schreiben 12)
FACTORS = {t: SECTION_POINTS / RAW_MAX for t in ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")}
POINTS_MAX = {t: SECTION_POINTS for t in FACTORS}
TOTAL_MAX = sum(POINTS_MAX.values())  # 100
SECTION_PASS = 15  # a part is passed from 15 of its 25 points
PASS_POINTS = SECTION_PASS
BANDS = ((84, "SEHR_GUT"), (67, "GUT"), (60, "BEFRIEDIGEND"))
NICHT_BESTANDEN = "NICHT_BESTANDEN"
DEFAULT_MINUTES = {"LESEN": 20, "HOEREN": 20, "SCHREIBEN": 20, "SPRECHEN": 15}
SCHREIBEN_CRITERIA = (("inhalt", "Kommunikative Gestaltung, Inhalt, Umfang"), ("form", "Formale Richtigkeit"))
# Sprechen: (key of the AI answer, Teil title prefix, name, max)
SPRECHEN_TASKS = (("1", "Teil 1 – Sich vorstellen", 2), ("2", "Teil 2 – Fragen stellen und beantworten", 4),
                  ("3", "Teil 3 – Bitten und reagieren", 4))
PRONUNCIATION_MAX = 2


def auto_score(raw: int, raw_max: int) -> int:
    """Lesen / Hören: the section score is the raw count of right answers."""
    return min(raw, RAW_MAX)


def level_ids(db: Session) -> list[UUID]:
    return list(db.scalars(select(MockExamLevel.id).join(CertificationProvider, MockExamLevel.provider_id == CertificationProvider.id)
                           .where(CertificationProvider.code == PROVIDER_CODE, MockExamLevel.level == LEVEL_CODE)))


def is_goethe_test(db: Session, test: ModelTest | None) -> bool:
    return test is not None and test.level_id in level_ids(db)


# ============================================================
# Scoring (pure)
# ============================================================


def points(section_type: str, raw: int | None) -> float | None:
    """The result points of one part: raw 0–12 → 0–25, one decimal."""
    return None if raw is None else math.floor(raw * FACTORS[section_type] * 10 + 0.5) / 10


def section_passed(section_type: str, raw: int | None) -> bool:
    """A part is passed with at least SECTION_PASS of its 25 points."""
    value = points(section_type, raw)
    return value is not None and value >= SECTION_PASS


def exam_ok(raws: dict[str, int], taken: dict[str, bool]) -> bool:
    """Passed: every part taken AND passed (15 of 25 points)."""
    return all(taken[t] and section_passed(t, raws[t]) for t in FACTORS)


def total(raws: dict[str, int]) -> int:
    """Sum of the four parts, rounded half up to whole points (0–100)."""
    return math.floor(sum(points(t, raws[t]) for t in FACTORS) + 0.5)


def grade(total_points: int, all_passed: bool = True) -> str:
    """Prädikat of the exam; `all_passed` = every part taken AND passed (else nicht bestanden)."""
    if all_passed:
        for bound, name in BANDS:
            if total_points >= bound:
                return name
    return NICHT_BESTANDEN


# ============================================================
# AI grading (prompts + server-side validation; the caller does the model calls)
# ============================================================


def count_words(text: str) -> int:
    return len(re.findall(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*|\d+", text or ""))


def schreiben_prompt(task: str, answer: str) -> str:
    return f"""Sen "Goethe-Zertifikat A1: Fit in Deutsch 1" imtihonining Schreiben qismi bo'yicha tajribali baholovchisan. O'quvchi (bolalar / o'smirlar,
A1 daraja) kelgan e-mailga javob yozgan. Ikkita mezonni rasmiy qoidalar bo'yicha butun sonda bahola:

1) "inhalt" — Kommunikative Gestaltung, Inhalt, Umfang (0–3): 3 = topshiriqqa mos va kamida 30 so'z; 2 = asosan mos (20–30 so'z);
   1 = faqat qisman mos, juda qisqa yoki matn ko'chirilgan; 0 = topshiriqqa umuman mos emas.
2) "form" — Formale Richtigkeit (0–3): A1 darajasidan kelib chiqib: 3 = xatolar deyarli yo'q yoki tushunishga xalaqit bermaydi;
   2 = bir nechta xato, tushunarli; 1 = ko'p xato, qiyin tushuniladi; 0 = tushunib bo'lmaydi.
Qoidalar: faqat matnda bor narsani bahola. "mistakes": {{"original": o'quvchi matnidan AYNAN ko'chirilgan qism, "correction": to'g'ri nemischa,
"explanation": qisqa izoh}}. Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Umumiy ballni hisoblama.

TOPSHIRIQ:
\"\"\"{task}\"\"\"
O'QUVCHI JAVOBI:
\"\"\"{answer}\"\"\"

Faqat JSON qaytar:
{{"inhalt": 0, "form": 0, "explanation": "...", "inhalt_comment": "...", "form_comment": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."], "summary": "..."}}"""


def _whole(value, high: int, where: str) -> int:
    from app.services.mock_exam.multilevel_ai import InvalidAIResult

    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= high:
        raise InvalidAIResult(f"{where}: score {value!r} outside 0–{high}")
    return math.floor(value + 0.5)


def validate_schreiben(raw, answer: str) -> dict:
    """Server rules on top of the AI's two criteria: the word limits cap "Inhalt", a 0 in either criterion makes the whole Schreiben 0,
    raw = (Inhalt + Form) × 2 (two raters added). An empty answer is 0 without the AI."""
    from app.services.lesson_skills.ai_evaluation import verify_errors
    from app.services.mock_exam.multilevel_ai import InvalidAIResult, _texts

    words = count_words(answer)
    if not words:
        return _result("SCHREIBEN", 0, [{"teil": "1", "title": "Schreiben – E-Mail", "score": 0, "max": RAW_MAX, "criteria": [], "strengths": [],
                                         "mistakes": [], "recommendations": [], "explanation": "Javob yozilmagan — 0 ball.", "answered": False}], {})
    if not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    content, form = _whole(raw.get("inhalt"), 3, "inhalt"), _whole(raw.get("form"), 3, "form")
    notes = []
    cap = 1 if words < 20 else 2 if words < 30 else 3
    if content > cap:
        notes.append(f"Inhalt {content} → {cap} ({words} Wörter)")
        content = cap
    zero = content == 0 or form == 0
    score = 0 if zero else (content + form) * 2
    explanation = str(raw.get("explanation", "")).strip()[:1200]
    if zero:
        explanation = (explanation + "\nBir mezon 0 ball: rasmiy qoida bo'yicha butun Schreiben 0 ball.").strip()
    criteria = [{"key": key, "name": name, "score": value, "max": 3, "status": "assessed", "comment": str(raw.get(f"{key}_comment", "")).strip()[:500]}
                for (key, name), value in zip(SCHREIBEN_CRITERIA, (content, form))]
    teil = {"teil": "1", "title": f"Schreiben – E-Mail ({words} Wörter)", "score": score, "max": RAW_MAX, "criteria": criteria,
            "explanation": explanation, "strengths": _texts(raw.get("strengths")), "mistakes": verify_errors(answer, raw.get("mistakes")),
            "recommendations": _texts(raw.get("recommendations")), "answered": True}
    return _result("SCHREIBEN", score, [teil], raw) | {"normalization": notes}


def sprechen_prompt(parts: list[dict]) -> str:
    """`parts`: the recorded and understood Teile as {"key", "title", "task", "transcript", "observations"}."""
    blocks = []
    for p in parts:
        maximum = next(m for k, _, m in SPRECHEN_TASKS if k == p["key"])
        heard = p.get("observations") or {}
        listened = (f"AUDIONI TINGLAGAN MODEL KUZATUVLARI: tushunarlilik: {heard.get('intelligibility', '')}; talaffuz: "
                    f"{heard.get('pronunciation', '')}; ravonlik: {heard.get('fluency', '')}") if heard else "Audio kuzatuvi yo'q."
        blocks.append(f"=== TEIL {p['key']} — {p['title']} (0–{maximum} ball)\nTOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\n"
                      f"TRANSKRIPT (so'zma-so'z):\n\"\"\"{p['transcript']}\"\"\"\n{listened}")
    return f"""Sen "Goethe-Zertifikat A1: Fit in Deutsch 1" imtihonining Sprechen qismi bo'yicha tajribali baholovchisan (bolalar / o'smirlar, A1).
Platformada o'quvchi yolg'iz yozib oladi: Teil 2 va 3 da savolni / iltimosni o'zi aytib, o'zi javob beradi.

Rasmiy ballar (butun son): Teil 1 (o'zini tanishtirish): 0–2. Teil 2 (ikkita karta: har biri uchun savol 0–2 va javob): 0–4 jami.
Teil 3 (ikkita rasm: har biri uchun iltimos / savol va reaksiya): 0–4 jami. Har bir topshiriq: 2 = to'liq bajarilgan va tushunarli;
1 = xatolar tufayli qisman tushunarli yoki qisman bajarilgan; 0 = bajarilmagan yoki tushunarsiz.
"aussprache" (butun Sprechen uchun, 0–2): FAQAT audio kuzatuvlari asosida; kuzatuv bo'lmasa null qo'y.
Qoidalar: faqat transkriptda bor narsani bahola. "mistakes": {{"original": transkriptdan AYNAN ko'chirilgan qism, "correction": ..., "explanation": ...}}.
Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"tasks": [{{"task": "1", "score": 0, "explanation": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "aussprache": 0, "aussprache_comment": "...", "summary": "..."}}"""


def validate_sprechen(raw, parts: list[dict]) -> dict:
    """`parts`: all three Teile ({"key", "title", "submission", "transcript", "observations"}). A Teil without a recording / speech is 0 without
    the AI; a recording nobody could hear → the pronunciation is not judged and the Super Admin decides (needs_admin)."""
    from app.services.lesson_skills.ai_evaluation import verify_errors
    from app.services.mock_exam.multilevel_ai import InvalidAIResult, _texts

    if not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    by_task = {str(i.get("task", "")).lower().replace("teil", "").strip()[:1]: i for i in raw.get("tasks") or [] if isinstance(i, dict)}
    by_key = {p["key"]: p for p in parts}
    teile, score_sum, spoken = [], 0, []
    for key, title, maximum in SPRECHEN_TASKS:
        p = by_key.get(key) or {}
        transcript = p.get("transcript") or ""
        if not transcript:
            note = "Javob yozib olinmagan — 0 ball." if not p.get("submission") else "Yozuvda nemischa nutq aniqlanmadi — 0 ball."
            teile.append({"teil": key, "title": title, "score": 0, "max": maximum, "criteria": [], "transcript": "", "explanation": note,
                          "strengths": [], "mistakes": [], "recommendations": [], "answered": bool(p.get("submission"))})
            continue
        spoken.append(p)
        item = by_task.get(key)
        if item is None:
            raise InvalidAIResult(f"task {key} missing")
        score = _whole(item.get("score"), maximum, f"Teil {key}")
        score_sum += score
        teile.append({"teil": key, "title": title, "score": score, "max": maximum, "criteria": [], "transcript": transcript,
                      "explanation": str(item.get("explanation", "")).strip()[:1200], "strengths": _texts(item.get("strengths")),
                      "mistakes": verify_errors(transcript, item.get("mistakes")), "recommendations": _texts(item.get("recommendations")),
                      "answered": True})
    needs_admin = bool(spoken) and not all((p.get("observations") or {}).get("pronunciation") for p in spoken)
    pronunciation = 0
    if spoken and not needs_admin:
        pronunciation = _whole(raw.get("aussprache"), PRONUNCIATION_MAX, "aussprache")
    if spoken:
        comment = "Audio tahlili yo'q — transkriptdan baholanmaydi." if needs_admin else str(raw.get("aussprache_comment", "")).strip()[:800]
        teile.append({"teil": "A", "title": "Aussprache", "score": pronunciation, "max": PRONUNCIATION_MAX, "criteria": [], "explanation": comment,
                      "strengths": [], "mistakes": [], "recommendations": [], "answered": True})
    out = _result("SPRECHEN", score_sum + pronunciation, teile, raw) | {"needs_admin": needs_admin}
    if needs_admin:
        out["limitations"] = ["Bir yoki bir nechta yozuv eshitilmadi: talaffuz baholanmadi, yakuniy ballni Super Admin qo'yadi."]
    return out


def _result(kind: str, score: int, teile: list[dict], raw: dict) -> dict:
    from app.services.mock_exam.multilevel_ai import _texts

    return {"kind": kind, "raw": score, "raw_max": RAW_MAX, "teile": teile, "summary": str(raw.get("summary", "")).strip()[:1500],
            "strengths": [], "mistakes": [], "recommendations": _texts(raw.get("summary_recommendations")), "limitations": [], "normalization": [],
            "needs_admin": False}
