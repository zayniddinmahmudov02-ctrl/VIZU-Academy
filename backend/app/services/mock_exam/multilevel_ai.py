"""AI grading of Multilevel Modelltest Schreiben / Sprechen (owner, 2026-11-28). Same provider setup and safety rules as the lesson AI grading
(lesson_skills/ai_evaluation.py: Gemini in JSON mode, temperature 0, the key only from settings, never in logs; the server validates every
number and computes every total itself).

Flow: a closed Schreiben / Sprechen section with work gets ai_status PENDING (multilevel_exam_service._close_section, or a Super Admin
"re-evaluate") → a worker claims it (conditional UPDATE … FOR UPDATE SKIP LOCKED, RUNNING) → evaluate → under the attempt lock the raw score
is stored and converted (apply_ai_result) → the attempt total / level are recomputed → one ai_evaluations row (kind ML_SECTION, source AI).
A Super Admin override is never replaced by an AI result (it only updates auto_score).

* Schreiben: one call with the three Teile; the AI gives Teil 1.1 0–5, Teil 1.2 0–7, Teil 2 0–24 (rounded here to steps of 0.5) with an
  explanation, comments per criterion (Teil 1: Aufgabe, Grammatik, Wortschatz, Satzbau, Kohärenz; Teil 2: Aufgabenbewältigung, Inhalt und
  Argumentation, Struktur und Kohärenz, Grammatik, Wortschatz, Sprachliche Angemessenheit), strengths, mistakes (quoted literally from the
  student's text, else dropped) and recommendations. An empty Teil is 0 without asking the AI. Raw 0–36 → the official table; a raw score
  the table does not cover leaves the section NEEDS_ADMIN (the Super Admin scores it or completes the table).
* Sprechen (official scale, owner 2026-11-28 #2; Teil scheme owner 2026-12-05): every recording is transcribed by a model that LISTENS to the
  audio (speech.speech_to_text_service, Gemini) and reports what it heard about pronunciation / fluency. Four Teile — 1.1 (0–5), 1.2 (0–5),
  Teil 2 (0–5), Teil 3 (0–6), steps of 0.5, with comments on Aufgabenbewältigung, Flüssigkeit, Wortschatz, Grammatik, Aussprache, Kohärenz;
  the server adds them up (raw 0–21) and converts with the official Speaking table (multilevel_scoring.speaking_raw_to_rating) — the same
  scheme a teacher / Super Admin uses (multilevel_speaking_eval); the result carries scheme TEIL_V2 (an older result has the three tasks × 0–7
  and no scheme). A Teil without a recording is 0. If a recording could not be heard (no audio observations), Aussprache / Flüssigkeit cannot
  be judged — the raw score is kept but the section waits for the Super Admin (NEEDS_ADMIN), nothing is guessed from the transcript.
* A score that is not a step of 0.5 is normalized half up; every normalization is listed in the result and written to the audit log.
* Goethe A1 attempts (Vorbereitung → Goethe A1) run through the same worker with their own prompts and raw 0–12 rules (goethe_a1).
* Failures (no key, network, malformed answer) → FAILED, retried automatically up to MAX_AUTO_RUNS times (RETRY_AFTER apart); the text /
  audio stays; the Super Admin can re-run or score by hand."""

import logging
import threading
import time
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.models.mock_attempt_section import AI_FAILED, AI_RUNNING, MockAttemptSection
from app.models.mock_speaking_submission import MockSpeakingSubmission
from app.models.mock_test_attempt import STATUS_GRADED, MockTestAttempt
from app.models.mock_writing_submission import MockWritingSubmission
from app.models.model_test import ModelTest
from app.models.speaking_task import SpeakingTask
from app.models.teil import Teil
from app.models.writing_task import WritingTask
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import goethe_a2
from app.services.mock_exam import goethe_b1
from app.services.mock_exam import multilevel_scoring as scoring

log = logging.getLogger(__name__)

INTERVAL = 15
LOCK_KEY = 7_302_412  # pg advisory lock of this worker (the special-lesson scheduler uses 7_302_411)
PER_ROUND = 3
STALE_AFTER = timedelta(minutes=15)
RETRY_AFTER = timedelta(minutes=5)
MAX_AUTO_RUNS = 3
_started = False
_guard = threading.Lock()

TEIL1_CRITERIA = ("Topshiriq talablari (Aufgabe)", "Grammatik", "Wortschatz", "Satzbau", "Kohärenz")
TEIL2_CRITERIA = ("Aufgabenbewältigung", "Inhalt und Argumentation", "Struktur und Kohärenz", "Grammatik", "Wortschatz",
                  "Sprachliche Angemessenheit")


class InvalidAIResult(ValueError):
    """The AI answer does not have the required structure."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _texts(values, limit: int = 300, count: int = 5) -> list[str]:
    return [str(s).strip()[:limit] for s in (values if isinstance(values, list) else []) if str(s).strip()][:count]


def _half(value, notes: list | None = None, where: str = "") -> float:
    """A score in steps of 0.5 (half up); a normalization is appended to `notes` (shown to the admin, written to the audit log)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidAIResult("score is not a number")
    out = scoring.round_half_up(float(value) * 2) / 2
    if notes is not None and abs(out - float(value)) > 1e-9:
        notes.append(f"{where}: {float(value):g} → {out:g} (steps of 0.5, half up)")
    return out


GRAMMAR_PENALTY = 0.25  # owner 2026-12-09: every grammar error costs 0.25 points; spelling never costs anything
MAX_GRAMMAR_ERRORS = 40

LENIENT_RULES = """Baholash yumshoq bo'lsin (egasining qarori): asosiy e'tibor Aufgabenerfüllung (topshiriq talablari to'liq bajarilganmi: barcha bandlar, shakl, hajm)
va mavzu doirasida qolishga qaratiladi — ball asosan shu ikkisiga beriladi. Kichik til kamchiliklari uchun ball tushirma.
- "task_score": shu Teil uchun ball (0.5 qadam), grammatik xatolar uchun AYIRMASDAN: topshiriq bajarilishi, mavzuga mosligi, mazmun, so'z boyligi, uyg'unlik.
  Topshiriq bajarilmagan yoki mavzudan butunlay chetda bo'lsa — past ball.
- "grammar_errors": haqiqiy grammatik xatolar soni (artikel, kelishik, tuslanish, zamon, so'z tartibi, bog'lovchilar va h.k.; bir xil xato bir marta sanaladi).
  Server har bir xato uchun 0.25 ball ayiradi — o'zing ayirma.
- Imlo (Rechtschreibung), tinish belgilari, bosh / kichik harf va umlautlarning yozilishi uchun ball AYIRMA va ularni "grammar_errors"ga qo'shma."""


def _teil_score(item: dict, maximum: float, notes: list, where: str) -> tuple[float, dict]:
    """The score of one Teil: the AI's "task_score" (task fulfilment, topic, content — no grammar deduction) minus GRAMMAR_PENALTY per counted
    grammar error, never below 0. An answer in the old format (only "score") is taken as it is."""
    if item.get("task_score") is None:
        score = _half(item.get("score"), notes, where)
        if not 0 <= score <= maximum:
            raise InvalidAIResult(f"{where} score {score} outside 0–{maximum:g}")
        return score, {}
    task_score = _half(item.get("task_score"), notes, where)
    if not 0 <= task_score <= maximum:
        raise InvalidAIResult(f"{where} score {task_score} outside 0–{maximum:g}")
    errors = item.get("grammar_errors", 0)
    if isinstance(errors, bool) or not isinstance(errors, (int, float)) or errors < 0:
        raise InvalidAIResult(f"{where}: grammar_errors is not a count")
    errors = min(int(errors), MAX_GRAMMAR_ERRORS)
    score = max(0.0, task_score - GRAMMAR_PENALTY * errors)
    return score, {"task_score": task_score, "grammar_errors": errors, "grammar_deduction": round(task_score - score, 2)}


# ============================================================
# Schreiben
# ============================================================


def _writing_parts(db: Session, s: MockAttemptSection) -> list[dict]:
    """[{key, title, max, task, word_limit, answer}] for every Schreiben Teil of the section's Kompetenz."""
    teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == s.kompetenz_id).order_by(Teil.sort_order)))
    answers = {w.writing_task_id: w for w in db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == s.attempt_id))}
    parts = []
    for teil in teile:
        key = scoring.schreiben_teil_key(teil.title)
        if key is None:
            raise InvalidAIResult(f"unknown Schreiben Teil {teil.title!r}")
        tasks = list(db.scalars(select(WritingTask).where(WritingTask.teil_id == teil.id)))
        answer = " ".join((answers[tasks[0].id].answer_text or "").split()) if tasks and tasks[0].id in answers else ""
        for t in tasks[1:]:
            if t.id in answers:
                answer = (answer + "\n" + (answers[t.id].answer_text or "")).strip()
        parts.append({"key": key, "title": teil.title, "max": scoring.SCHREIBEN_TEIL_MAX[key],
                      "task": "\n".join(t.task_text for t in tasks)[:4000], "word_limit": tasks[0].word_limit if tasks else None,
                      "answer": answer[:8000]})
    return parts


def schreiben_prompt(parts: list[dict]) -> str:
    blocks = []
    for p in parts:
        criteria = TEIL2_CRITERIA if p["key"] == "2" else TEIL1_CRITERIA
        words = f" (taxminan {p['word_limit']} so'z)" if p["word_limit"] else ""
        blocks.append(f"""=== TEIL {p['key']} — maksimal {p['max']:g} ball{words}
Mezonlar: {", ".join(criteria)}
TOPSHIRIQ:
\"\"\"{p['task']}\"\"\"
O'QUVCHI JAVOBI:
\"\"\"{p['answer']}\"\"\"""")
    return f"""Sen nemis tili imtihoni (Multilevel / Zertifikat, B1–C1) bo'yicha tajribali baholovchisan. O'quvchining Schreiben ishini bahola.

{LENIENT_RULES}

Qoidalar:
- Har bir Teil uchun "task_score" va "grammar_errors" ber: "task_score" 0 dan shu Teil maksimumigacha, 0.5 qadam bilan (Teil 1.1: 0–5, Teil 1.2: 0–7, Teil 2: 0–24).
- "explanation": nima uchun aynan shu ball (topshiriq bajarilgani, mavzuga moslik, grammatik xatolar soni) — 2–4 gap.
- "criteria": har bir mezon uchun {{"name": ..., "comment": ...}} — qisqa, aniq.
- "mistakes": {{"original": o'quvchi matnidan AYNAN ko'chirilgan qism, "correction": to'g'ri nemischa, "explanation": qisqa izoh}} — faqat haqiqiy xatolar.
- "strengths", "recommendations": qisqa ro'yxatlar.
- Faqat matnda bor narsani bahola; topshiriqqa javob bo'lmasa yoki mavzudan chetda bo'lsa past ball ber.
- Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Umumiy ballni hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"teile": [{{"teil": "1.1", "task_score": 0, "grammar_errors": 0, "explanation": "...", "criteria": [{{"name": "...", "comment": "..."}}], "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "...", "strengths": ["..."], "mistakes": ["..."], "recommendations": ["..."]}}"""


def validate_schreiben(raw, parts: list[dict]) -> dict:
    from app.services.lesson_skills.ai_evaluation import verify_errors

    if not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    by_key = {}
    for item in raw.get("teile") or []:
        if isinstance(item, dict) and item.get("teil") is not None:
            by_key[str(item["teil"]).replace("Teil", "").strip().replace(",", ".")] = item
    teile, total, maximum, notes = [], 0.0, 0.0, []
    for p in parts:
        maximum += p["max"]
        if not p["answer"]:
            teile.append({"teil": p["key"], "title": p["title"], "score": 0.0, "max": p["max"], "explanation": "Javob yozilmagan — 0 ball.",
                          "criteria": [], "strengths": [], "mistakes": [], "recommendations": [], "answered": False})
            continue
        item = by_key.get(p["key"])
        if item is None:
            raise InvalidAIResult(f"Teil {p['key']} missing")
        score, grammar = _teil_score(item, p["max"], notes, f"Teil {p['key']}")
        total += score
        teile.append({"teil": p["key"], "title": p["title"], "score": score, "max": p["max"], **grammar,
                      "explanation": str(item.get("explanation", "")).strip()[:1200],
                      "criteria": [{"name": str(c.get("name", "")).strip()[:80], "comment": str(c.get("comment", "")).strip()[:500]}
                                   for c in (item.get("criteria") or []) if isinstance(c, dict)][:8],
                      "strengths": _texts(item.get("strengths")), "mistakes": verify_errors(p["answer"], item.get("mistakes")),
                      "recommendations": _texts(item.get("recommendations")), "answered": True})
    if maximum <= 0:
        raise InvalidAIResult("no Teil")
    raw36 = _half(total if maximum == scoring.SCHREIBEN_RAW_MAX else total * scoring.SCHREIBEN_RAW_MAX / maximum, notes, "Schreiben total")  # 0.25 steps → 0.5, half up
    raw36, _ = scoring.validate_raw_score("SCHREIBEN", raw36)
    return {"kind": "SCHREIBEN", "raw": raw36, "raw_max": scoring.SCHREIBEN_RAW_MAX, "teile": teile,
            "summary": str(raw.get("summary", "")).strip()[:1500], "strengths": _texts(raw.get("strengths")),
            "mistakes": _texts(raw.get("mistakes")), "recommendations": _texts(raw.get("recommendations")), "limitations": [],
            "normalization": notes, "needs_admin": False}


# ============================================================
# Sprechen
# ============================================================


def _speaking_parts(db: Session, s: MockAttemptSection) -> list[dict]:
    teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == s.kompetenz_id).order_by(Teil.sort_order)))
    subs = {r.speaking_task_id: r for r in db.scalars(select(MockSpeakingSubmission).where(MockSpeakingSubmission.attempt_id == s.attempt_id))}
    parts = []
    for teil in teile:
        tasks = list(db.scalars(select(SpeakingTask).where(SpeakingTask.teil_id == teil.id)))
        sub = next((subs[t.id] for t in tasks if t.id in subs), None)
        parts.append({"key": teil.title, "title": teil.title, "task": "\n".join(t.task_text for t in tasks)[:3000], "submission": sub})
    return parts


def _transcribe(parts: list[dict]) -> None:
    from app.services.mock_exam.multilevel_exam_service import AUDIO_MEDIA, speaking_storage
    from app.services.speech.speech_to_text_service import SpeechToTextService

    service = SpeechToTextService()
    for p in parts:
        sub = p["submission"]
        p["transcript"], p["observations"] = "", None
        if sub is None:
            continue
        path = speaking_storage._inside_root(sub.audio_url)
        result = service.transcribe(path, AUDIO_MEDIA.get(path.suffix.lstrip("."), "audio/webm"), "de", None)
        p["transcript"], p["observations"] = (result.text or "").strip()[:6000], result.observations or None


def _task_groups(parts: list[dict]) -> list[dict]:
    """The four official Teile — 1.1, 1.2, 2, 3 — each with its recorded parts and its own maximum (5 / 5 / 5 / 6). Before 2026-12-05 these
    were three tasks (Teil 1 = 1.1 + 1.2, each 0–7); a Teil that is none of the four stops the run (never guessed)."""
    groups = {k: {"task": k, "title": f"Teil {k}", "max": m, "parts": []} for k, m in scoring.SPRECHEN_TEILE}
    for p in parts:
        key = scoring.sprechen_teil_key(p["title"])
        if key is None:
            raise InvalidAIResult(f"unknown Sprechen Teil {p['title']!r}")
        groups[key]["parts"].append(p)
    return [groups[k] for k, _ in scoring.SPRECHEN_TEILE]


def _teil_of(value) -> str | None:
    """The Teil key the AI named: "1.1", "Teil 1.2", "2" … → "1.1" / "1.2" / "2"; anything else (also a bare "1") → None."""
    named = str(value).strip()
    return scoring.sprechen_teil_key(named if named.lower().startswith("teil") else f"Teil {named}")


def sprechen_prompt(parts: list[dict]) -> str:
    names = ", ".join(n for _, n in scoring.SPRECHEN_CRITERIA)
    blocks = []
    for g in _task_groups(parts):
        recorded = [p for p in g["parts"] if p["submission"] and p.get("transcript")]
        if not recorded:
            continue
        lines = []
        for p in recorded:
            heard = p["observations"] or {}
            listened = (f"AUDIONI TINGLAGAN MODEL KUZATUVLARI: tushunarlilik: {heard.get('intelligibility', '')}; talaffuz: "
                        f"{heard.get('pronunciation', '')}; ravonlik: {heard.get('fluency', '')}") if heard else \
                "Audio kuzatuvi yo'q: Aussprache va Flüssigkeit haqida hukm chiqarma."
            lines.append(f"--- {p['title']}\nTOPSHIRIQ:\n\"\"\"{p['task']}\"\"\"\nTRANSKRIPT (so'zma-so'z):\n\"\"\"{p['transcript']}\"\"\"\n{listened}")
        blocks.append(f"=== TOPSHIRIQ {g['task']} — {g['title']} (0–{g['max']:g} ball)\n" + "\n".join(lines))
    return f"""Sen nemis tili og'zaki imtihoni (Multilevel / Zertifikat, B1–C1) bo'yicha tajribali baholovchisan. O'quvchining Sprechen javoblarini bahola.

To'rtta topshiriq bor: 1.1 (Teil 1.1, 0–5 ball), 1.2 (Teil 1.2, 0–5 ball), 2 (Teil 2, 0–5 ball), 3 (Teil 3, 0–6 ball). Har bir topshiriqqa "task_score" va "grammar_errors" ber:
"task_score" 0 dan o'sha topshiriqning maksimal balligacha, 0.5 qadam bilan. "task" maydoniga topshiriq raqamini aynan yoz: "1.1", "1.2", "2" yoki "3".
Mezonlar (har topshiriqda izoh bilan): {names}.

{LENIENT_RULES}
Transkript nutqdan avtomatik olingan: yozilishdagi (imlo) farqlar o'quvchining xatosi emas.

Qoidalar:
- Aussprache va Flüssigkeitni faqat audio kuzatuvlari berilgan qismda bahola; transkriptdan taxmin qilma.
- Faqat transkriptda bor narsani bahola. Javob topshiriqqa mos kelmasa yoki juda qisqa bo'lsa, past ball ber.
- "explanation": nima uchun aynan shu ball — 2–4 gap. "criteria": har mezonga {{"key": ..., "comment": ...}} (key: aufgabe, fluessigkeit, wortschatz, grammatik, aussprache, kohaerenz).
- "mistakes": {{"original": transkriptdan AYNAN ko'chirilgan qism, "correction": to'g'ri nemischa, "explanation": qisqa izoh}}.
- "strengths", "recommendations": qisqa ro'yxatlar.
- Barcha izohlar o'zbek tilida (lotin yozuvida); nemischa misollar nemis tilida qolsin. Umumiy ballni ham, 75 ballik ballni ham hisoblama.

{chr(10).join(blocks)}

Faqat JSON qaytar:
{{"tasks": [{{"task": "1.1", "task_score": 0, "grammar_errors": 0, "explanation": "...", "criteria": [{{"key": "aufgabe", "comment": "..."}}], "strengths": ["..."], "mistakes": [{{"original": "...", "correction": "...", "explanation": "..."}}], "recommendations": ["..."]}}], "summary": "...", "strengths": ["..."], "mistakes": ["..."], "recommendations": ["..."]}}"""


def validate_sprechen(raw, parts: list[dict]) -> dict:
    """Four Teile — 1.1 0–5, 1.2 0–5, 2 0–5, 3 0–6 (steps of 0.5) → raw 0–21 (server sum). A Teil with no recording / no speech is 0 without
    asking the AI. A recording without audio observations → Aussprache / Flüssigkeit "not assessed" and needs_admin (the section waits for
    the Super Admin)."""
    from app.services.lesson_skills.ai_evaluation import verify_errors

    if not isinstance(raw, dict):
        raise InvalidAIResult("not an object")
    by_task = {}
    for item in raw.get("tasks") or []:
        key = _teil_of(item["task"]) if isinstance(item, dict) and item.get("task") is not None else None
        if key:
            by_task[key] = item
    names = dict(scoring.SPRECHEN_CRITERIA)
    tasks, total, notes, needs_admin = [], 0.0, [], False
    for g in _task_groups(parts):
        recorded = [p for p in g["parts"] if p["submission"]]
        spoken = [p for p in recorded if p.get("transcript")]
        transcript = "\n".join(f"{p['title']}: {p.get('transcript', '')}" for p in recorded)
        if not spoken:
            note = "Javob yozib olinmagan — 0 ball." if not recorded else "Yozuvda nemischa nutq aniqlanmadi — 0 ball."
            tasks.append({"teil": g["task"], "title": g["title"], "score": 0.0, "max": g["max"], "criteria": [],
                          "transcript": transcript, "explanation": note, "strengths": [], "mistakes": [], "recommendations": [],
                          "answered": bool(recorded)})
            continue
        heard = all(p.get("observations") and p["observations"].get("pronunciation") for p in spoken)
        needs_admin |= not heard
        item = by_task.get(g["task"])
        if item is None:
            raise InvalidAIResult(f"Teil {g['task']} missing")
        score, grammar = _teil_score(item, g["max"], notes, f"Sprechen {g['title']}")
        total += score
        crit_in = {str(c.get("key", "")).strip().lower(): c for c in (item.get("criteria") or []) if isinstance(c, dict)}
        criteria = []
        for key, name in scoring.SPRECHEN_CRITERIA:
            if key in scoring.AUDIO_ONLY and not heard:
                criteria.append({"key": key, "name": name, "status": "not_assessed", "comment": "Audio tahlili yo'q — transkriptdan baholanmaydi."})
            else:
                criteria.append({"key": key, "name": name, "status": "assessed", "comment": str((crit_in.get(key) or {}).get("comment", "")).strip()[:500]})
        tasks.append({"teil": g["task"], "title": g["title"], "score": score, "max": g["max"], **grammar, "criteria": criteria,
                      "transcript": transcript, "heard": [p.get("observations") for p in spoken], "explanation": str(item.get("explanation", "")).strip()[:1200],
                      "strengths": _texts(item.get("strengths")), "mistakes": verify_errors(" ".join(p["transcript"] for p in spoken), item.get("mistakes")),
                      "recommendations": _texts(item.get("recommendations")), "answered": True})
    raw21, _ = scoring.validate_raw_score("SPRECHEN", _half(total, notes, "Sprechen total"))  # 0.25 steps → 0.5, half up
    return {"kind": "SPRECHEN", "scheme": scoring.SPRECHEN_SCHEME, "raw": raw21, "raw_max": scoring.SPRECHEN_RAW_MAX, "teile": tasks,
            "criteria_names": names,
            "summary": str(raw.get("summary", "")).strip()[:1500], "strengths": _texts(raw.get("strengths")),
            "mistakes": _texts(raw.get("mistakes")), "recommendations": _texts(raw.get("recommendations")),
            "limitations": ["Bir yoki bir nechta yozuv eshitilmadi: Aussprache / Flüssigkeit baholanmadi, yakuniy ballni Super Admin qo'yadi."] if needs_admin else [],
            "normalization": notes, "needs_admin": needs_admin}


# ============================================================
# One run
# ============================================================


def _call(prompt: str) -> tuple[dict, str]:
    from app.services.lesson_skills.ai_evaluation import call_gemini_json

    return call_gemini_json(prompt)


# The outside services take minutes. Nothing may wait for them inside a transaction: the database closes such a connection
# (idle_in_transaction_session_timeout) and the grading was lost. What was read stays usable (expire_on_commit=False).
def _listen(db: Session, parts: list[dict]) -> None:
    db.commit()
    _transcribe(parts)


def _ask(db: Session, prompt: str) -> tuple[dict, str]:
    db.commit()
    return _call(prompt)


def evaluate(db: Session, s: MockAttemptSection) -> tuple[dict, str | None]:
    """(validated result, model). Raises InvalidAIResult / AIServiceError / SpeechToTextError on failure."""
    try:
        return _grade(db, s)
    finally:
        # the transaction was ended before the outside calls: the caller must see the rows as they are now (the Super Admin may
        # have scored or re-queued the section meanwhile)
        db.expire_all()


def _grade(db: Session, s: MockAttemptSection) -> tuple[dict, str | None]:
    attempt = db.get(MockTestAttempt, s.attempt_id)
    test = db.get(ModelTest, attempt.model_test_id)
    if goethe_a2.is_goethe_test(db, test):
        return _evaluate_goethe_a2(db, s)
    if goethe_b1.is_goethe_test(db, test):
        return _evaluate_goethe_b1(db, s)
    if goethe.is_goethe_test(db, test):
        return _evaluate_goethe(db, s)
    if s.section_type == "SCHREIBEN":
        parts = _writing_parts(db, s)
        if not any(p["answer"] for p in parts):
            return validate_schreiben({"teile": []}, parts), None
        raw, model = _ask(db, schreiben_prompt(parts))
        return validate_schreiben(raw, parts), model
    parts = _speaking_parts(db, s)
    _listen(db, parts)
    if not any(p["transcript"] for p in parts):
        return validate_sprechen({"tasks": []}, parts), None
    raw, model = _ask(db, sprechen_prompt(parts))
    return validate_sprechen(raw, parts), model


def _goethe_writing(db: Session, s: MockAttemptSection) -> tuple[str, str]:
    """(task, answer) of the one e-mail task of a Goethe A1 Schreiben section."""
    tasks = list(db.scalars(select(WritingTask).join(Teil, WritingTask.teil_id == Teil.id).where(Teil.kompetenz_id == s.kompetenz_id)
                            .order_by(Teil.sort_order)))
    answers = {w.writing_task_id: w.answer_text or "" for w in
               db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == s.attempt_id))}
    return "\n".join(t.task_text for t in tasks)[:4000], "\n".join(answers.get(t.id, "") for t in tasks).strip()[:8000]


def _evaluate_goethe(db: Session, s: MockAttemptSection) -> tuple[dict, str | None]:
    if s.section_type == "SCHREIBEN":
        task, answer = _goethe_writing(db, s)
        if not goethe.count_words(answer):
            return goethe.validate_schreiben(None, answer), None
        raw, model = _ask(db, goethe.schreiben_prompt(task, answer))
        return goethe.validate_schreiben(raw, answer), model
    parts = _speaking_parts(db, s)
    for key, p in zip((k for k, _, _ in goethe.SPRECHEN_TASKS), parts):  # the Teile are stored in the official order 1–3
        p["key"] = key
    _listen(db, parts)
    spoken = [p for p in parts if p["transcript"]]
    if not spoken:
        return goethe.validate_sprechen({"tasks": []}, parts), None
    raw, model = _ask(db, goethe.sprechen_prompt(spoken))
    return goethe.validate_sprechen(raw, parts), model


def _evaluate_goethe_a2(db: Session, s: MockAttemptSection) -> tuple[dict, str | None]:
    """Goethe A2 (goethe_a2.py): Schreiben = two tasks (SMS, e-mail), Sprechen = three recorded Teile; raw 0–20 each."""
    if s.section_type == "SCHREIBEN":
        teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == s.kompetenz_id).order_by(Teil.sort_order)))
        answers = {w.writing_task_id: w.answer_text or "" for w in
                   db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == s.attempt_id))}
        parts = []
        for key, teil in zip(("1", "2"), teile):
            tasks = list(db.scalars(select(WritingTask).where(WritingTask.teil_id == teil.id)))
            parts.append({"key": key, "title": teil.title, "task": "\n".join(t.task_text for t in tasks)[:3000],
                          "answer": "\n".join(answers.get(t.id, "") for t in tasks).strip()[:6000]})
        if not any(goethe_a2.count_words(p["answer"]) for p in parts):
            return goethe_a2.validate_schreiben(None, parts), None
        raw, model = _ask(db, goethe_a2.schreiben_prompt([p for p in parts if goethe_a2.count_words(p["answer"])]))
        return goethe_a2.validate_schreiben(raw, parts), model
    parts = _speaking_parts(db, s)
    for (key, _), p in zip(goethe_a2.SPRECHEN_TASKS, parts):  # the Teile are stored in the official order 1–3
        p["key"] = key
    _listen(db, parts)
    spoken = [p for p in parts if p["transcript"]]
    if not spoken:
        return goethe_a2.validate_sprechen(None, parts), None
    raw, model = _ask(db, goethe_a2.sprechen_prompt(spoken))
    return goethe_a2.validate_sprechen(raw, parts), model


def _evaluate_goethe_b1(db: Session, s: MockAttemptSection) -> tuple[dict, str | None]:
    """Goethe B1 (goethe_b1.py): Schreiben = three tasks, Sprechen = three recorded Teile; 0–100 Punkte each."""
    if s.section_type == "SCHREIBEN":
        teile = list(db.scalars(select(Teil).where(Teil.kompetenz_id == s.kompetenz_id).order_by(Teil.sort_order)))
        answers = {w.writing_task_id: w.answer_text or "" for w in
                   db.scalars(select(MockWritingSubmission).where(MockWritingSubmission.attempt_id == s.attempt_id))}
        parts = []
        for (key, _), teil in zip(goethe_b1.SCHREIBEN_TASKS, teile):  # the Teile are stored in the official order 1–3
            tasks = list(db.scalars(select(WritingTask).where(WritingTask.teil_id == teil.id)))
            parts.append({"key": key, "title": teil.title, "task": "\n".join(t.task_text for t in tasks)[:3000],
                          "answer": "\n".join(answers.get(t.id, "") for t in tasks).strip()[:6000]})
        answered = [p for p in parts if goethe_b1.count_words(p["answer"])]
        if not answered:
            return goethe_b1.validate_schreiben(None, parts), None
        raw, model = _ask(db, goethe_b1.schreiben_prompt(answered))
        return goethe_b1.validate_schreiben(raw, parts), model
    parts = _speaking_parts(db, s)
    for (key, _), p in zip(goethe_b1.SPRECHEN_TASKS, parts):
        p["key"] = key
    _listen(db, parts)
    spoken = [p for p in parts if p["transcript"]]
    if not spoken:
        return goethe_b1.validate_sprechen(None, parts), None
    raw, model = _ask(db, goethe_b1.sprechen_prompt(spoken))
    return goethe_b1.validate_sprechen(raw, parts), model


def claim(db: Session, section_id: UUID | None = None) -> UUID | None:
    """Take one section to grade (or the given one if it may run): PENDING, a RUNNING one left stale, or a FAILED one due for a retry."""
    row = db.execute(text("""
        UPDATE mock_attempt_sections SET ai_status = 'RUNNING', ai_claimed_at = now()
        WHERE id = (
            SELECT id FROM mock_attempt_sections
            WHERE section_type IN ('SCHREIBEN', 'SPRECHEN') AND status <> 'OPEN' AND (CAST(:sid AS uuid) IS NULL OR id = CAST(:sid AS uuid))
              AND (ai_status = 'PENDING' OR (ai_status = 'RUNNING' AND ai_claimed_at < :stale)
                   OR (ai_status = 'FAILED' AND ai_runs < :max_runs AND ai_claimed_at < :retry))
            ORDER BY ai_claimed_at NULLS FIRST, submitted_at
            LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id"""), {"sid": str(section_id) if section_id else None, "stale": _now() - STALE_AFTER, "max_runs": MAX_AUTO_RUNS,
                           "retry": _now() - RETRY_AFTER}).first()
    db.commit()
    return row[0] if row else None


def run_claimed(db: Session, section_id: UUID) -> str:
    """Evaluate a claimed section and store the outcome. Returns the new ai_status."""
    from app.models.lesson_skill import EVAL_FAILED, EVAL_SOURCE_AI, EVAL_SUCCEEDED, AiEvaluation
    from app.services.mock_exam import multilevel_exam_service as exam

    s = db.get(MockAttemptSection, section_id)
    attempt = db.get(MockTestAttempt, s.attempt_id) if s else None
    if s is None or attempt is None:
        return "GONE"
    model = None
    try:
        result, model = evaluate(db, s)
        error = None
    except Exception as exc:  # noqa: BLE001 — every failure is stored and retried; the text / audio stays
        result, error = None, f"{type(exc).__name__}: {str(exc)[:300]}"
    db.rollback()  # nothing of the reads above is kept open while we lock
    attempt = db.scalar(select(MockTestAttempt).where(MockTestAttempt.id == attempt.id).with_for_update())
    s = db.scalar(select(MockAttemptSection).where(MockAttemptSection.id == section_id).with_for_update())
    if s.ai_status != AI_RUNNING:  # re-queued or changed meanwhile: leave it to the next run
        db.commit()
        return s.ai_status or "UNCHANGED"
    s.ai_runs = (s.ai_runs or 0) + 1
    if result is None:
        s.ai_status, s.ai_claimed_at = AI_FAILED, _now()
        db.add(AiEvaluation(kind=exam.ML_SECTION_KIND, submission_id=s.id, user_id=attempt.user_id, source=EVAL_SOURCE_AI, status=EVAL_FAILED,
                            error=error[:500], model=model))
        db.commit()
        log.warning("multilevel AI grading failed: section=%s reason=%s", s.id, error[:120])
        return AI_FAILED
    store_result(db, attempt, s, result, model)
    db.commit()
    if result.get("normalization"):
        from app.core.audit import write_audit

        write_audit(db, actor_id=None, action="multilevel_ai_score_normalized", target_user_id=str(attempt.user_id),
                    details=f"section={s.id}; " + "; ".join(result["normalization"])[:900])
    log.info("multilevel AI grading done: section=%s raw=%s/%s score=%s", s.id, result["raw"], result["raw_max"], s.auto_score)
    return s.ai_status


def store_result(db: Session, attempt: MockTestAttempt, s: MockAttemptSection, result: dict, model: str | None, source_note: str | None = None) -> None:
    """Write one validated AI result on the (locked) section: raw → official table (exam.apply_ai_result), the ai_evaluations row with
    raw / max raw / converted / max 75 / scale version / criteria / feedback, recompute the attempt, notify when it became GRADED.
    Shared by the worker and the approved historical rescoring (scripts/multilevel_speaking_rescore). Does not commit."""
    from app.models.lesson_skill import EVAL_SOURCE_AI, EVAL_SUCCEEDED, AiEvaluation
    from app.services.mock_exam import multilevel_exam_service as exam

    settings = exam.get_settings(db)
    was_graded = attempt.status == STATUS_GRADED
    exam.apply_ai_result(db, s, result["raw"], result["raw_max"], settings, needs_admin=bool(result.get("needs_admin")))
    s.ai_claimed_at = None
    result["converted"] = s.auto_score
    result["conversion_missing"] = s.auto_score is None and not result.get("needs_admin")
    g = exam.goethe_module(db, attempt.model_test_id)
    is_goethe = g is not None
    result["max_converted"] = g.RAW_MAX if is_goethe else exam.SECTION_MAX
    result["scale_version"] = g.RULE if is_goethe else scoring.get_scoring_scale_version(settings)
    result["score_source"] = "AI"
    if source_note:
        result["source_note"] = source_note
    db.add(AiEvaluation(kind=exam.ML_SECTION_KIND, submission_id=s.id, user_id=attempt.user_id, source=EVAL_SOURCE_AI, status=EVAL_SUCCEEDED,
                        score=s.auto_score, result=result, model=model))
    exam._recompute(db, attempt, settings)
    if attempt.status == STATUS_GRADED and not was_graded:
        _notify_result(db, attempt, g.AREA if is_goethe else "multilevel")


def _notify_result(db: Session, attempt: MockTestAttempt, area: str = "multilevel") -> None:
    from app.models.notification import TYPE_COURSE, Notification

    db.add(Notification(user_id=attempt.user_id, type=TYPE_COURSE, link_path=f"/vorbereitung/{area}/ergebnis/{attempt.id}",
                        title="Modelltest natijasi tayyor / Ergebnis ist da",
                        message=f"Natijangiz: {attempt.total_score} / {attempt.max_score or 300}. / Ihr Ergebnis: {attempt.total_score} / {attempt.max_score or 300}."))


def run_section(section_id: UUID) -> None:
    """Background entry (own session): grade this section now if it may run (BackgroundTasks after a Super Admin re-run)."""
    from app.db.session import WorkerSessionLocal as SessionLocal

    db = SessionLocal()
    try:
        sid = claim(db, section_id)
        if sid:
            run_claimed(db, sid)
    except Exception:  # noqa: BLE001
        db.rollback()
        log.exception("multilevel AI grading crashed: section=%s", section_id)
    finally:
        db.close()


def tick(db: Session, limit: int = PER_ROUND) -> int:
    done = 0
    for _ in range(limit):
        sid = claim(db)
        if sid is None:
            break
        run_claimed(db, sid)
        done += 1
    return done


# ============================================================
# Worker thread (one over all processes: advisory lock on its own connection)
# ============================================================


def _round() -> bool:
    from app.db.database import worker_engine as engine
    from app.db.session import WorkerSessionLocal as SessionLocal

    with engine.connect() as lock:
        got = bool(lock.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}).scalar())
        lock.commit()
        if not got:
            return False
        try:
            db = SessionLocal()
            try:
                tick(db)
            except Exception:  # noqa: BLE001
                db.rollback()
                log.exception("multilevel AI round failed")
            finally:
                db.close()
        finally:
            lock.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
            lock.commit()
    return True


def _loop() -> None:
    while True:
        try:
            _round()
        except Exception:  # noqa: BLE001 — DB restart etc.
            log.exception("multilevel AI worker round failed")
        time.sleep(INTERVAL)


def on_startup() -> None:
    global _started
    if not app_settings.MULTILEVEL_AI_ENABLED or app_settings.APP_ENV == "test":
        return
    with _guard:
        if _started:
            return
        _started = True
    threading.Thread(target=_loop, name="multilevel-ai", daemon=True).start()
