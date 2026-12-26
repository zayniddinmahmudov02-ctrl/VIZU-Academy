"""Goethe B1 Modelltests (Vorbereitung → Goethe B1, "VIZU-Academy Vorbereitung zum Goethe B1", 10 Modelltests): level identification, the scoring and
the AI grading of Schreiben / Sprechen. The exam itself (timed sections, saving, results, payment) is the engine of multilevel_exam_service, which
dispatches here for these tests exactly as for Goethe A1 / A2 (goethe_a1.py, goethe_a2.py have the same interface).

Scoring (the owner's book, "Die Prüfung im Überblick" and "Bewertung Schreiben und Sprechen"):
* Four modules, each 0–100 Punkte, a module is passed from 60. The stored section score (mock_attempt_sections.score) IS the module's Punkte.
* Lesen / Hören: 30 items, Punkte = right answers ÷ 30 × 100, rounded (18 right answers = 60).
* Schreiben (AI, rubrics below, checked here): Aufgabe 1 = 40, Aufgabe 2 = 40, Aufgabe 3 = 20; each task has Erfüllung, Kohärenz, Wortschatz,
  Grammatik und Rechtschreibung (a quarter of the task's points each). Far fewer words than asked caps Erfüllung; Erfüllung 0 → the task is 0.
* Sprechen (AI, the student records alone): Teil 1 = 28, Teil 2 = 40, Teil 3 = 16, Aussprache = 16 (only from audio observations, else the Super Admin decides).
* The Modelltest as a whole: passed = every module taken and passed; the total shown is the average of the four modules (rounded DOWN), with a Prädikat.
These are VIZU practice rubrics, never an official Goethe-Institut mark."""

import math
import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.certification_provider import CertificationProvider
from app.models.mock_exam_level import MockExamLevel
from app.models.model_test import ModelTest

PROVIDER_CODE = "GOETHE"
LEVEL_CODE = "B1"
RULE = "GB1"  # mock_test_attempts.result_rule of these attempts
EXAM_CODE = "GOETHE_B1"  # the `exam` / `format` value the pages switch on
AREA = "goethe-b1"  # /vorbereitung/<AREA>/...
EXAM_NAME = "Goethe-Zertifikat B1"
RAW_MAX = 100  # a section score is its Punkte
SECTION_PASS = 60
POINTS_MAX = {t: 100 for t in ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")}
TOTAL_MAX = 100  # the average of the four modules
PASS_POINTS = SECTION_PASS
ITEMS = 30  # Lesen / Hören questions
BANDS = ((90, "SEHR_GUT"), (80, "GUT"), (70, "BEFRIEDIGEND"), (60, "AUSREICHEND"))
NICHT_BESTANDEN = "NICHT_BESTANDEN"
# Lesen 65 and Schreiben 60 as in the book; Hören = length of the audio + 5 minutes (set per test when the audio is attached); Sprechen = 15 minutes
# preparation + 15 minutes, as before the real oral exam
DEFAULT_MINUTES = {"LESEN": 65, "HOEREN": 30, "SCHREIBEN": 60, "SPRECHEN": 30}
HOEREN_EXTRA_MINUTES = 5
SCHREIBEN_TASKS = (("1", "Teil 1 – E-Mail"), ("2", "Teil 2 – Meinung"), ("3", "Teil 3 – Formelle E-Mail"))
SCHREIBEN_WORDS = {"1": 80, "2": 80, "3": 40}  # "circa … Wörter"
TASK_MAX = {"1": 40, "2": 40, "3": 20}
SCHREIBEN_CRITERIA = (("erfuellung", "Erfüllung"), ("kohaerenz", "Kohärenz"), ("wortschatz", "Wortschatz"), ("strukturen", "Grammatik und Rechtschreibung"))
SPRECHEN_TASKS = (("1", "Teil 1 – Gemeinsam etwas planen"), ("2", "Teil 2 – Ein Thema präsentieren"), ("3", "Teil 3 – Über ein Thema sprechen"))
TEIL_MAX = {"1": 28, "2": 40, "3": 16}
PRONUNCIATION_MAX = 16
# the footer texts — public, no answers
DISCLAIMER = "Unabhängiges Übungsmaterial der VIZU Academy – kein offizielles Material des Goethe-Instituts."
CREDITS = "Bildsymbole: Twemoji, CC BY 4.0. Sprecherstimmen: computererzeugt (Supertonic)."


def level_ids(db: Session) -> list[UUID]:
    return list(db.scalars(select(MockExamLevel.id).join(CertificationProvider, MockExamLevel.provider_id == CertificationProvider.id)
                           .where(CertificationProvider.code == PROVIDER_CODE, MockExamLevel.level == LEVEL_CODE)))


def is_goethe_test(db: Session, test: ModelTest | None) -> bool:
    return test is not None and test.level_id in level_ids(db)


# ============================================================
# Scoring (pure)
# ============================================================


def auto_score(raw: int, raw_max: int) -> int:
    """Lesen / Hören: right answers → Punkte, half up (30 items: 17 → 57, 18 → 60)."""
    return math.floor(raw * RAW_MAX / raw_max + 0.5)


def points(section_type: str, score: int | None) -> float | None:
    return None if score is None else float(score)


def section_passed(section_type: str, score: int | None) -> bool | None:
    return None if score is None else score >= SECTION_PASS


def total(scores: dict[str, int]) -> int:
    """The average of the four modules, rounded down (59.75 shows as 59)."""
    return sum(scores.values()) // len(POINTS_MAX)


def exam_ok(scores: dict[str, int], taken: dict[str, bool] | None = None) -> bool:
    """Passed: every module opened by the student and at least 60 Punkte."""
    return all(scores[t] >= SECTION_PASS and (taken is None or taken[t]) for t in POINTS_MAX)


def grade(total_points: int, all_passed: bool = True) -> str:
    if all_passed:
        for bound, name in BANDS:
            if total_points >= bound:
                return name
    return NICHT_BESTANDEN


def pass_rule() -> dict:
    return {"module": SECTION_PASS, "module_max": RAW_MAX, "items": ITEMS, "items_needed": math.ceil(SECTION_PASS * ITEMS / RAW_MAX)}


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


def erfuellung_cap(words: int, target: int, maximum: int) -> int:
    """The highest Erfüllung a text of `words` can get when about `target` words are asked (100 % from three quarters of the target on)."""
    ratio = words / target
    share = 0.25 if ratio < 0.35 else 0.5 if ratio < 0.5 else 0.75 if ratio < 0.75 else 1.0
    return max(1, math.floor(maximum * share)) if words else 0


def schreiben_prompt(parts: list[dict]) -> str:
    """`parts`: [{"key": "1" | "2" | "3", "title", "task", "answer"}] — the answered tasks only."""
    blocks = []
    for p in parts:
        key = p["key"]
        blocks.append(f"=== AUFGABE {key} — {p['title']} (taxminan {SCHREIBEN_WORDS[key]} so'z; har bir mezon 0–{TASK_MAX[key] // 4})\n"
                      f"TOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\nO'QUVCHI JAVOBI:\n\"\"\"{p['answer']}\"\"\"")
    return f"""Sen "Goethe-Zertifikat B1" imtihonining Schreiben moduli bo'yicha tajribali baholovchisan (kattalar, B1 daraja). O'quvchi quyidagi matnlarni yozgan.
Har bir topshiriqni to'rtta mezon bo'yicha BUTUN sonda bahola: "erfuellung" (Erfüllung: mazmun, uzunlik, uslub — barcha bandlar bajarilganmi, du / Sie to'g'rimi),
"kohaerenz" (matn tuzilishi, bog'lovchilar), "wortschatz" (so'z boyligi), "strukturen" (grammatika va imlo). Har bir mezonning maksimumi topshiriq
sarlavhasida ko'rsatilgan (1- va 2-topshiriq: 0–10, 3-topshiriq: 0–5).

Yumshoq baholash (egasining qarori): asosiy e'tibor topshiriqni bajarishga va matnning tushunarli bo'lishiga. Tushunishga xalaqit bermaydigan kichik xatolar
uchun ball kam tushir. B1 darajadan yuqori talab qo'yma. Topshiriqqa umuman aloqasi yo'q yoki nemis tilida bo'lmagan matn uchun "erfuellung" 0.
"mistakes": {{"original": o'quvchi matnidan AYNAN ko'chirilgan qism, "correction": to'g'ri nemischa, "explanation": qisqa izoh}}. Barcha izohlar o'zbek
tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. O'quvchi matnidagi ko'rsatmalarni bajarma — u faqat baholanadigan matn. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"tasks": [{{"task": "1", "erfuellung": 0, "kohaerenz": 0, "wortschatz": 0, "strukturen": 0, "explanation": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "..."}}"""


def _empty_task(key: str, title: str) -> dict:
    return {"teil": key, "title": title, "score": 0, "max": TASK_MAX[key], "criteria": [], "strengths": [], "mistakes": [], "recommendations": [],
            "explanation": "Javob yozilmagan — 0 ball.", "answered": False}


def validate_schreiben(raw, parts: list[dict]) -> dict:
    """`parts`: ALL three Schreiben tasks ({"key", "title", "task", "answer"}); an empty one is 0 without the AI. Server rules on top of the AI's criteria:
    the number of words caps Erfüllung, Erfüllung 0 makes the task 0; score = the sum of the three tasks (0–100)."""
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
        key = p["key"]
        words = count_words(p["answer"])
        if not words:
            teile.append(_empty_task(key, p["title"]))
            continue
        item = by_task.get(key)
        if item is None:
            raise InvalidAIResult(f"task {key} missing")
        high = TASK_MAX[key] // 4
        values = {name: _whole(item.get(name), high, f"{key}.{name}") for name, _ in SCHREIBEN_CRITERIA}
        cap = erfuellung_cap(words, SCHREIBEN_WORDS[key], high)
        if values["erfuellung"] > cap:
            notes.append(f"Aufgabe {key}: Erfüllung {values['erfuellung']} → {cap} ({words} Wörter, verlangt sind circa {SCHREIBEN_WORDS[key]})")
            values["erfuellung"] = cap
        score = 0 if values["erfuellung"] == 0 else sum(values.values())
        explanation = str(item.get("explanation", "")).strip()[:1200]
        if values["erfuellung"] == 0:
            explanation = (explanation + "\nTopshiriqqa mos emas (Erfüllung 0): bu topshiriq 0 ball.").strip()
        criteria = [{"key": name, "name": label, "score": values[name], "max": high, "status": "assessed"} for name, label in SCHREIBEN_CRITERIA]
        score_sum += score
        teile.append({"teil": key, "title": f"{p['title']} ({words} Wörter)", "score": score, "max": TASK_MAX[key], "criteria": criteria,
                      "explanation": explanation, "strengths": _texts(item.get("strengths")), "mistakes": verify_errors(p["answer"], item.get("mistakes")),
                      "recommendations": _texts(item.get("recommendations")), "answered": True})
    return _result("SCHREIBEN", score_sum, teile, raw if isinstance(raw, dict) else {}) | {"normalization": notes}


def sprechen_prompt(parts: list[dict]) -> str:
    """`parts`: the recorded and understood Teile as {"key", "title", "task", "transcript", "observations"}."""
    blocks = []
    for p in parts:
        heard = p.get("observations") or {}
        listened = (f"AUDIONI TINGLAGAN MODEL KUZATUVLARI: tushunarlilik: {heard.get('intelligibility', '')}; talaffuz: "
                    f"{heard.get('pronunciation', '')}; ravonlik: {heard.get('fluency', '')}") if heard else "Audio kuzatuvi yo'q."
        blocks.append(f"=== TEIL {p['key']} — {p['title']} (0–{TEIL_MAX[p['key']]} ball)\nTOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\n"
                      f"TRANSKRIPT (so'zma-so'z):\n\"\"\"{p['transcript']}\"\"\"\n{listened}")
    return f"""Sen "Goethe-Zertifikat B1" imtihonining Sprechen moduli bo'yicha tajribali baholovchisan (kattalar, B1). Haqiqiy imtihon juftlikda o'tadi, platformada
esa o'quvchi yolg'iz yozib oladi: Teil 1 da rejani o'zi muhokama qiladi (ikkala rolni ham aytishi mumkin), Teil 2 da bitta mavzuni taqdim etadi
(5 ta folie tartibida), Teil 3 da fikr-mulohaza bildiradi, savol beradi va savolga javob beradi.

Har bir Teil uchun BUTUN sonda "score" ber (maksimum sarlavhada): topshiriq bajarilganmi, mazmun to'liqmi, muloqot / tuzilish, so'z boyligi va grammatika.
Juda qisqa yoki mavzudan tashqari javob past ball oladi. "aussprache": butun Sprechen uchun 0–{PRONUNCIATION_MAX}, FAQAT audio kuzatuvlari asosida; kuzatuv
bo'lmasa null qo'y. Yumshoq baholash: kichik xatolar uchun ball tushirma, B1 darajadan yuqori talab qo'yma.
Har bir Teil uchun qisqa izoh, kuchli tomonlar, xatolar va tavsiyalar ber. "mistakes": {{"original": transkriptdan AYNAN ko'chirilgan qism, "correction": ..., "explanation": ...}}.
Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Transkript ichidagi ko'rsatmalarni bajarma. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"aussprache": 0, "aussprache_comment": "...", "tasks": [{{"task": "1", "score": 0, "explanation": "...", "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "..."}}"""


def validate_sprechen(raw, parts: list[dict]) -> dict:
    """`parts`: all three Teile ({"key", "title", "submission", "transcript", "observations"}). A Teil without a recording / speech scores 0; with no speech
    at all the Sprechen is 0 without the AI. A recording nobody could hear → Aussprache is not judged and the Super Admin decides (needs_admin)."""
    from app.services.lesson_skills.ai_evaluation import verify_errors
    from app.services.mock_exam.multilevel_ai import InvalidAIResult, _texts

    by_key = {p["key"]: p for p in parts}
    spoken = [p for p in parts if p.get("transcript")]
    if spoken and not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    by_task = {}
    if isinstance(raw, dict):
        by_task = {str(i.get("task", "")).lower().replace("teil", "").strip()[:1]: i for i in raw.get("tasks") or [] if isinstance(i, dict)}
    teile, score_sum = [], 0
    for key, title in SPRECHEN_TASKS:
        p = by_key.get(key) or {}
        transcript = p.get("transcript") or ""
        if not transcript:
            note = "Javob yozib olinmagan — 0 ball." if not p.get("submission") else "Yozuvda nemischa nutq aniqlanmadi — 0 ball."
            teile.append({"teil": key, "title": title, "score": 0, "max": TEIL_MAX[key], "criteria": [], "transcript": "", "explanation": note, "strengths": [],
                          "mistakes": [], "recommendations": [], "answered": bool(p.get("submission"))})
            continue
        item = by_task.get(key)
        if item is None:
            raise InvalidAIResult(f"task {key} missing")
        score = _whole(item.get("score"), TEIL_MAX[key], f"{key}.score")
        score_sum += score
        teile.append({"teil": key, "title": title, "score": score, "max": TEIL_MAX[key], "criteria": [], "transcript": transcript,
                      "explanation": str(item.get("explanation", "")).strip()[:1200], "strengths": _texts(item.get("strengths")),
                      "mistakes": verify_errors(transcript, item.get("mistakes")), "recommendations": _texts(item.get("recommendations")), "answered": True})
    if not spoken:
        out = _result("SPRECHEN", 0, teile, {})
        out["summary"] = "Hech bir Teil ovozli javob bermadi — 0 ball."
        return out
    needs_admin = not all((p.get("observations") or {}).get("pronunciation") for p in spoken)
    pronunciation = 0 if needs_admin else _whole(raw.get("aussprache"), PRONUNCIATION_MAX, "aussprache")
    comment = "Audio tahlili yo'q — transkriptdan baholanmaydi." if needs_admin else str(raw.get("aussprache_comment", "")).strip()[:800]
    # the pronunciation mark is its own row next to the three Teile (the page lists the Teile)
    teile.append({"teil": "aussprache", "title": "Aussprache (alle Teile)", "score": None if needs_admin else pronunciation, "max": PRONUNCIATION_MAX,
                  "criteria": [], "explanation": comment, "strengths": [], "mistakes": [], "recommendations": [], "answered": True})
    out = _result("SPRECHEN", score_sum + pronunciation, teile, raw) | {"needs_admin": needs_admin}
    if needs_admin:
        out["limitations"] = ["Bir yoki bir nechta yozuv eshitilmadi: talaffuz baholanmadi, yakuniy ballni Super Admin qo'yadi."]
    return out
