"""Language Tutor agent (optional, bounded): judges ONE personalised answer that none of the script's templates matched.

It never moves the dialogue: the engine asks it a narrow question and only reads a validated structured answer
    {"answers_question": bool, "grammar_ok": bool, "corrected": str, "note_uz": str, "slot_value": str}
Timeouts and a single retry apply; any failure (no key, network, malformed JSON, out-of-range text) returns None and the engine falls back to its rules. It is skipped when
GEMINI_API_KEY is not set, so tests and offline setups never call it (tests patch `_call`)."""

import json
import logging
import urllib.error
import urllib.request

from app.core.config import settings
from app.services.mock_exam.ai_service import GEMINI_ENDPOINT, _extract_json

log = logging.getLogger("vizu.dialog")
TIMEOUT = 15

PROMPT = """Du bist VIZU-Bot, eine geduldige Deutschlehrerin für Anfänger (CEFR A1) mit usbekischen Lernenden.
Frage von VIZU-Bot: "{question}"
Gemeinte Absicht der Antwort: {intent}
Antwort der lernenden Person (Spracherkennung, Rechtschreibung nicht bewerten): "{answer}"

Bewerte nur diese zwei Punkte:
1. answers_question: beantwortet die Antwort die Frage sinnvoll (Inhalt/Thema)? Rechtschreibfehler und kleine Wortstellungsfehler sind egal.
2. grammar_ok: ist die Antwort für A1 grammatisch verständlich und im Wesentlichen korrekt?
Wenn grammar_ok false ist: "corrected" = ein einfacher, korrekter A1-Satz mit derselben Aussage, sonst "".
"note_uz": EIN kurzer Satz auf Usbekisch (lotin) mit dem wichtigsten Hinweis, sonst "".
"slot_value": der wichtigste persönliche Wert aus der Antwort (z. B. Name, Stadt), sonst "".
Antworte NUR mit JSON: {{"answers_question": true, "grammar_ok": true, "corrected": "", "note_uz": "", "slot_value": ""}}"""


def available() -> bool:
    return bool(settings.GEMINI_API_KEY) and settings.DIALOG_TUTOR_ENABLED


def _call(prompt: str) -> dict:
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}).encode()
    last: Exception | None = None
    for model in dict.fromkeys([settings.GEMINI_FALLBACK_MODEL, settings.GEMINI_MODEL]):
        for _ in range(2):
            url = GEMINI_ENDPOINT.format(model=model) + f"?key={settings.GEMINI_API_KEY}"
            request = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                    body = json.loads(response.read().decode("utf-8"))
                return _extract_json(body["candidates"][0]["content"]["parts"][0]["text"])
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code in (400, 401, 403):
                    break
            except Exception as exc:  # noqa: BLE001
                last = exc
    raise RuntimeError(type(last).__name__ if last else "no answer")


def judge(question: str, intent: str, answer: str) -> dict | None:
    """Validated judgement or None. `answer` is cut to 300 characters; the result's strings are cut and stripped."""
    if not available() or not answer.strip():
        return None
    try:
        raw = _call(PROMPT.format(question=question[:200], intent=intent or "free", answer=answer[:300].replace('"', "'")))
        if not isinstance(raw.get("answers_question"), bool) or not isinstance(raw.get("grammar_ok"), bool):
            return None
        return {
            "answers_question": raw["answers_question"],
            "grammar_ok": raw["grammar_ok"],
            "corrected": str(raw.get("corrected") or "")[:200].strip(),
            "note_uz": str(raw.get("note_uz") or "")[:200].strip(),
            "slot_value": str(raw.get("slot_value") or "")[:40].strip(),
        }
    except Exception as exc:  # noqa: BLE001 - the tutor is optional
        log.warning("dialog tutor failed reason=%s", exc)
        return None
