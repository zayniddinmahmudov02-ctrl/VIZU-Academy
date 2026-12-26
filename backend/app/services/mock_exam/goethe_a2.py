"""Goethe A2 Modelltests (Vorbereitung → Goethe A2, VIZU-Vorbereitung zum Goethe-Zertifikat A2, 10 Modelltests): level identification, the scoring and the AI
grading of Schreiben / Sprechen. The exam itself (timed sections, saving, results, payment) is the engine of multilevel_exam_service, which dispatches
here for these tests exactly as for Goethe A1 (goethe_a1.py has the same interface).

Scoring (owner 2026-12-11; the Goethe-Institut A2 exam is 4 × 25 points, passed with 60 of 100, written part 45 of 75, spoken part 15 of 25):
* Every part is marked in RAW points 0–20 (stored in mock_attempt_sections.score) and counts 25 points = raw × 1.25.
  Lesen / Hören: 20 questions, every right answer 1.25 points. Schreiben / Sprechen: the AI (rubrics below, validated here) gives 0–20.
* Total = (sum of the four raws) × 1.25, whole points rounded DOWN for display in `attempt.total_score` (exact value: `total_exact`).
* Passed = total ≥ 60 AND written (Lesen + Hören + Schreiben) ≥ 45 AND Sprechen ≥ 15 (all three conditions; in raw: 48 / 36 / 12).
  Prädikate of a passed exam: 90–100 sehr gut, 80–89 gut, 70–79 befriedigend, 60–69 bestanden; otherwise nicht bestanden.
* Schreiben (two tasks, SMS 20–30 words and e-mail 30–40 words): per task Aufgabenerfüllung 0–4, Kohärenz 0–2, Wortschatz 0–2, Strukturen 0–2 = 10;
  the word minimum caps Aufgabenerfüllung (under 50 % → 1, under 80 % → 2, under 100 % → 3), Aufgabenerfüllung 0 → the task is 0, an empty task is 0.
* Sprechen (three Teile, the student records alone): Aufgabenbewältigung, Wortschatz, Strukturen, Aussprache each 0–5; Aufgabenbewältigung is capped by
  the number of Teile that were really answered (0 → 0, 1 → 2, 2 → 4, 3 → 5); Aussprache only from audio observations, else the Super Admin decides.
These are VIZU practice rubrics modelled on the published criteria, never an official Goethe-Institut mark."""

import math
import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.certification_provider import CertificationProvider
from app.models.mock_exam_level import MockExamLevel
from app.models.model_test import ModelTest

PROVIDER_CODE = "GOETHE"
LEVEL_CODE = "A2"
RULE = "GA2"  # mock_test_attempts.result_rule of these attempts
EXAM_CODE, AREA = "GOETHE_A2", "goethe-a2"  # the `exam` value of a result, the /vorbereitung/<area> pages
EXAM_NAME = "Goethe-Zertifikat A2"
RAW_MAX = 20
SECTION_POINTS = 25
FACTOR = SECTION_POINTS / RAW_MAX  # 1.25 points per raw point
FACTORS = {t: FACTOR for t in ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")}
POINTS_MAX = {t: SECTION_POINTS for t in FACTORS}
TOTAL_MAX = sum(POINTS_MAX.values())  # 100
PASS_POINTS = 60  # total
WRITTEN_PASS_POINTS, WRITTEN_MAX = 45, 75  # Lesen + Hören + Schreiben
SPEAKING_PASS_POINTS = 15  # Sprechen
PASS_RAW, WRITTEN_PASS_RAW, SPEAKING_PASS_RAW = 48, 36, 12  # the same thresholds in raw points (integers, no rounding question)
BANDS = ((90, "SEHR_GUT"), (80, "GUT"), (70, "BEFRIEDIGEND"), (60, "BESTANDEN"))
NICHT_BESTANDEN = "NICHT_BESTANDEN"
# exam time (owner brief 2026-12-11): Lesen 30, Schreiben 30, Sprechen 15; Hören = length of the audio + 5 minutes to hand in the answers (set per test)
DEFAULT_MINUTES = {"LESEN": 30, "HOEREN": 25, "SCHREIBEN": 30, "SPRECHEN": 15}
HOEREN_EXTRA_MINUTES = 5
SCHREIBEN_WORDS = {"1": (20, 30), "2": (30, 40)}  # (minimum, maximum) words of the SMS / the e-mail
SCHREIBEN_CRITERIA = (("aufgabe", "Aufgabenerfüllung", 4), ("kohaerenz", "Kohärenz", 2), ("wortschatz", "Wortschatz", 2), ("strukturen", "Strukturen", 2))
TASK_MAX = sum(m for _, _, m in SCHREIBEN_CRITERIA)  # 10 per Schreiben task
SPRECHEN_TASKS = (("1", "Teil 1 – Fragen stellen und beantworten"), ("2", "Teil 2 – Über sich sprechen"), ("3", "Teil 3 – Gemeinsam etwas planen"))
SPRECHEN_CRITERIA = (("aufgabe", "Aufgabenbewältigung"), ("wortschatz", "Wortschatz"), ("strukturen", "Strukturen"), ("aussprache", "Aussprache"))
SPRECHEN_CRITERION_MAX = 5
TASK_CAP = {0: 0, 1: 2, 2: 4, 3: 5}  # Aufgabenbewältigung by the number of answered Teile
# The footer texts of the material (vizu_a2_tests.json `disclaimer` / `credits`; the import script refuses a JSON that differs) — public, no answers.
DISCLAIMER = "Unabhängiges Übungsmaterial der VIZU Academy – kein offizielles Material des Goethe-Instituts."
CREDITS = "Bildsymbole: Twemoji, CC BY 4.0. Sprecherstimmen: computererzeugt (Supertonic)."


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
    """The result points of one part: raw 0–20 → 0–25 (exact: multiples of 1.25)."""
    return None if raw is None else round(raw * FACTORS[section_type], 2)


def section_passed(section_type: str, raw: int | None) -> bool | None:
    """Goethe A2 has no pass mark per part (only the total / written / spoken rule): `None` = not applicable."""
    return None


def total(raws: dict[str, int]) -> int:
    """Whole points of the exam, rounded DOWN (raw sum × 1.25): 59.75 shows as 59 and is not passed, 60.0 is."""
    return sum(raws.values()) * 5 // 4


def total_exact(raws: dict[str, int]) -> float:
    return round(sum(raws.values()) * FACTOR, 2)


def written_points(raws: dict[str, int]) -> float:
    return round((raws["LESEN"] + raws["HOEREN"] + raws["SCHREIBEN"]) * FACTOR, 2)


def exam_ok(raws: dict[str, int], taken: dict[str, bool] | None = None) -> bool:
    """Passed: total ≥ 60 and written ≥ 45 and Sprechen ≥ 15 (an untaken part has raw 0 anyway)."""
    return (sum(raws.values()) >= PASS_RAW and raws["LESEN"] + raws["HOEREN"] + raws["SCHREIBEN"] >= WRITTEN_PASS_RAW
            and raws["SPRECHEN"] >= SPEAKING_PASS_RAW)


def grade(total_points: int, all_passed: bool = True) -> str:
    """Prädikat of the exam; `all_passed` = the three pass conditions hold (else nicht bestanden)."""
    if all_passed:
        for bound, name in BANDS:
            if total_points >= bound:
                return name
    return NICHT_BESTANDEN


def pass_rule() -> dict:
    return {"total": PASS_POINTS, "total_max": TOTAL_MAX, "written": WRITTEN_PASS_POINTS, "written_max": WRITTEN_MAX, "speaking": SPEAKING_PASS_POINTS,
            "speaking_max": SECTION_POINTS}


# ============================================================
# AI grading (prompts + server-side validation; the caller does the model calls)
# ============================================================


def count_words(text: str) -> int:
    return len(re.findall(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*|\d+", text or ""))


def _whole(value, high: int, where: str) -> int:
    from app.services.mock_exam.multilevel_ai import InvalidAIResult

    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= high:
        raise InvalidAIResult(f"{where}: score {value!r} outside 0–{high}")
    return math.floor(value + 0.5)


def _result(kind: str, score: int, teile: list[dict], raw: dict) -> dict:
    from app.services.mock_exam.multilevel_ai import _texts

    return {"kind": kind, "raw": score, "raw_max": RAW_MAX, "teile": teile, "summary": str(raw.get("summary", "")).strip()[:1500],
            "strengths": _texts(raw.get("strengths")), "mistakes": [], "recommendations": _texts(raw.get("summary_recommendations")), "limitations": [],
            "normalization": [], "needs_admin": False}


def schreiben_prompt(parts: list[dict]) -> str:
    """`parts`: [{"key": "1" | "2", "title", "task", "answer"}] — the answered tasks only."""
    blocks = []
    for p in parts:
        low, high = SCHREIBEN_WORDS[p["key"]]
        blocks.append(f"=== AUFGABE {p['key']} — {p['title']} ({low}–{high} so'z kutiladi)\nTOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\nO'QUVCHI JAVOBI:\n\"\"\"{p['answer']}\"\"\"")
    names = "; ".join(f"\"{k}\" — {n} (0–{m})" for k, n, m in SCHREIBEN_CRITERIA)
    return f"""Sen "Goethe-Zertifikat A2" imtihonining Schreiben qismi bo'yicha tajribali baholovchisan (kattalar, A2 daraja). O'quvchi ikkita topshiriq yozgan
(SMS va e-mail). Har bir topshiriqni to'rtta mezon bo'yicha BUTUN sonda bahola: {names}.

Yumshoq baholash (egasining qarori): asosiy e'tibor Aufgabenerfüllung — barcha uchta band (Leitpunkte) bajarilganmi, matn shaklga (SMS / e-mail) mos va tushunarlimi.
Kichik til kamchiliklari, imlo, tinish belgilari va bosh / kichik harf uchun ball tushirma. A2 darajadan yuqori talab qo'yma.
- "aufgabe": 4 = barcha bandlar bajarilgan; 3 = deyarli; 2 = bir-ikki band yetishmaydi yoki juda qisqa; 1 = faqat qisman mos; 0 = topshiriqqa mos emas.
- "kohaerenz": 2 = gaplar mantiqan bog'langan (und, aber, weil ...); 1 = ayrim bog'lanishlar; 0 = bog'lanish yo'q yoki tushunarsiz.
- "wortschatz": 2 = mavzuga mos so'zlar yetarli; 1 = cheklangan; 0 = juda kam.
- "strukturen": 2 = oddiy gaplar asosan to'g'ri; 1 = ko'p xato, lekin tushunarli; 0 = tushunib bo'lmaydi.
"mistakes": {{"original": o'quvchi matnidan AYNAN ko'chirilgan qism, "correction": to'g'ri nemischa, "explanation": qisqa izoh}}. Barcha izohlar o'zbek tilida (lotin yozuvida);
nemischa misollar nemis tilida qolsin. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"tasks": [{{"task": "1", "aufgabe": 0, "kohaerenz": 0, "wortschatz": 0, "strukturen": 0, "explanation": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "..."}}"""


def _empty_task(key: str, title: str) -> dict:
    return {"teil": key, "title": title, "score": 0, "max": TASK_MAX, "criteria": [], "strengths": [], "mistakes": [], "recommendations": [],
            "explanation": "Javob yozilmagan — 0 ball.", "answered": False}


def validate_schreiben(raw, parts: list[dict]) -> dict:
    """`parts`: BOTH Schreiben tasks ({"key", "title", "task", "answer"}); an empty one is 0 without the AI. Server rules on top of the AI's criteria: the word
    minimum caps Aufgabenerfüllung, Aufgabenerfüllung 0 makes the task 0; raw = task 1 + task 2 (0–20)."""
    from app.services.lesson_skills.ai_evaluation import verify_errors
    from app.services.mock_exam.multilevel_ai import InvalidAIResult, _texts

    answered = [p for p in parts if count_words(p["answer"])]
    if answered and not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    by_task = {}
    if isinstance(raw, dict):
        by_task = {str(i.get("task", "")).lower().replace("aufgabe", "").strip()[:1]: i for i in raw.get("tasks") or [] if isinstance(i, dict)}
    teile, score_sum, notes = [], 0, []
    for p in parts:
        words = count_words(p["answer"])
        if not words:
            teile.append(_empty_task(p["key"], p["title"]))
            continue
        item = by_task.get(p["key"])
        if item is None:
            raise InvalidAIResult(f"task {p['key']} missing")
        values = {key: _whole(item.get(key), high, f"{p['key']}.{key}") for key, _, high in SCHREIBEN_CRITERIA}
        low, high = SCHREIBEN_WORDS[p["key"]]
        cap = 1 if words < low * 0.5 else 2 if words < low * 0.8 else 3 if words < low else 4
        if values["aufgabe"] > cap:
            notes.append(f"Aufgabe {p['key']}: Aufgabenerfüllung {values['aufgabe']} → {cap} ({words} Wörter, Minimum {low})")
            values["aufgabe"] = cap
        score = 0 if values["aufgabe"] == 0 else sum(values.values())
        explanation = str(item.get("explanation", "")).strip()[:1200]
        if values["aufgabe"] == 0:
            explanation = (explanation + "\nTopshiriqqa mos emas (Aufgabenerfüllung 0): bu topshiriq 0 ball.").strip()
        criteria = [{"key": key, "name": name, "score": values[key], "max": high_, "status": "assessed"} for key, name, high_ in SCHREIBEN_CRITERIA]
        score_sum += score
        teile.append({"teil": p["key"], "title": f"{p['title']} ({words} Wörter)", "score": score, "max": TASK_MAX, "criteria": criteria, "explanation": explanation,
                      "strengths": _texts(item.get("strengths")), "mistakes": verify_errors(p["answer"], item.get("mistakes")),
                      "recommendations": _texts(item.get("recommendations")), "answered": True})
    return _result("SCHREIBEN", score_sum, teile, raw if isinstance(raw, dict) else {}) | {"normalization": notes}


def sprechen_prompt(parts: list[dict]) -> str:
    """`parts`: the recorded and understood Teile as {"key", "title", "task", "transcript", "observations"}."""
    blocks = []
    for p in parts:
        heard = p.get("observations") or {}
        listened = (f"AUDIONI TINGLAGAN MODEL KUZATUVLARI: tushunarlilik: {heard.get('intelligibility', '')}; talaffuz: "
                    f"{heard.get('pronunciation', '')}; ravonlik: {heard.get('fluency', '')}") if heard else "Audio kuzatuvi yo'q."
        blocks.append(f"=== TEIL {p['key']} — {p['title']}\nTOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\nTRANSKRIPT (so'zma-so'z):\n\"\"\"{p['transcript']}\"\"\"\n{listened}")
    return f"""Sen "Goethe-Zertifikat A2" imtihonining Sprechen qismi bo'yicha tajribali baholovchisan (kattalar, A2). Imtihon juftlikda o'tadi, platformada esa o'quvchi
yolg'iz yozib oladi: Teil 1 va 3 da savollarni ham, javoblarni ham o'zi aytadi.

Butun Sprechen uchun to'rtta mezonni BUTUN sonda 0–5 oralig'ida bahola: "aufgabe" (Aufgabenbewältigung: topshiriqlar bajarilganmi, savol-javob, reaksiya),
"wortschatz", "strukturen", "aussprache". Yumshoq baholash: kichik xatolar uchun ball tushirma, A2 darajadan yuqori talab qo'yma; asosiy e'tibor topshiriqni bajarishga.
"aussprache": FAQAT audio kuzatuvlari asosida; kuzatuv bo'lmasa null qo'y.
Har bir Teil uchun qisqa izoh, kuchli tomonlar, xatolar va tavsiyalar ber. "mistakes": {{"original": transkriptdan AYNAN ko'chirilgan qism, "correction": ..., "explanation": ...}}.
Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"aufgabe": 0, "wortschatz": 0, "strukturen": 0, "aussprache": 0, "aussprache_comment": "...", "tasks": [{{"task": "1", "explanation": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "..."}}"""


def validate_sprechen(raw, parts: list[dict]) -> dict:
    """`parts`: all three Teile ({"key", "title", "submission", "transcript", "observations"}). A Teil without a recording / speech is not answered; with no
    speech at all the Sprechen is 0 without the AI. A recording nobody could hear → Aussprache is not judged and the Super Admin decides (needs_admin)."""
    from app.services.lesson_skills.ai_evaluation import verify_errors
    from app.services.mock_exam.multilevel_ai import InvalidAIResult, _texts

    by_key = {p["key"]: p for p in parts}
    spoken = [p for p in parts if p.get("transcript")]
    by_task = {}
    if isinstance(raw, dict):
        by_task = {str(i.get("task", "")).lower().replace("teil", "").strip()[:1]: i for i in raw.get("tasks") or [] if isinstance(i, dict)}
    teile = []
    for key, title in SPRECHEN_TASKS:
        p = by_key.get(key) or {}
        transcript = p.get("transcript") or ""
        if not transcript:
            note = "Javob yozib olinmagan — baholanmaydi." if not p.get("submission") else "Yozuvda nemischa nutq aniqlanmadi."
            teile.append({"teil": key, "title": title, "score": None, "max": None, "criteria": [], "transcript": "", "explanation": note, "strengths": [],
                          "mistakes": [], "recommendations": [], "answered": bool(p.get("submission"))})
            continue
        item = by_task.get(key) or {}
        teile.append({"teil": key, "title": title, "score": None, "max": None, "criteria": [], "transcript": transcript,
                      "explanation": str(item.get("explanation", "")).strip()[:1200], "strengths": _texts(item.get("strengths")),
                      "mistakes": verify_errors(transcript, item.get("mistakes")), "recommendations": _texts(item.get("recommendations")), "answered": True})
    if not spoken:
        out = _result("SPRECHEN", 0, teile, {})
        out["summary"] = "Hech bir Teil ovozli javob bermadi — 0 ball."
        return out
    if not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    needs_admin = not all((p.get("observations") or {}).get("pronunciation") for p in spoken)
    notes = []
    values = {key: _whole(raw.get(key), SPRECHEN_CRITERION_MAX, key) for key, _ in SPRECHEN_CRITERIA if key != "aussprache"}
    cap = TASK_CAP[len(spoken)]
    if values["aufgabe"] > cap:
        notes.append(f"Aufgabenbewältigung {values['aufgabe']} → {cap} ({len(spoken)} von 3 Teilen beantwortet)")
        values["aufgabe"] = cap
    pronunciation = 0 if needs_admin else _whole(raw.get("aussprache"), SPRECHEN_CRITERION_MAX, "aussprache")
    values["aussprache"] = pronunciation
    comment = "Audio tahlili yo'q — transkriptdan baholanmaydi." if needs_admin else str(raw.get("aussprache_comment", "")).strip()[:800]
    criteria = [{"key": key, "name": name, "score": None if (key == "aussprache" and needs_admin) else values[key], "max": SPRECHEN_CRITERION_MAX,
                 "status": "not_assessed" if (key == "aussprache" and needs_admin) else "assessed", "comment": comment if key == "aussprache" else ""}
                for key, name in SPRECHEN_CRITERIA]
    out = _result("SPRECHEN", sum(values.values()), teile, raw) | {"needs_admin": needs_admin, "criteria": criteria, "normalization": notes}
    if needs_admin:
        out["limitations"] = ["Bir yoki bir nechta yozuv eshitilmadi: talaffuz baholanmadi, yakuniy ballni Super Admin qo'yadi."]
    return out
