"""VIZU-DEUTSCH B1 — book edition 2026-12-24 ("VIZU-Deutsch_B1.pdf", 559 pages, 20 lessons).

Everything in a lesson comes from the book page by page, in the book's order:
Frage des Themas, Grammatik, Lesen, Hören, Schreiben, Sprechen, Wortschatz. Nothing is
written by VIZU: no Einführung / Zusammenfassung, no Übungen, no Abschlusstest (the book's
"Abschluss-Wiederholung" is not imported either) and no questions the book does not have.
Where the book has no key for a task (e.g. the open Grammatik sentences) the task is shown
without a test. Answer keys come only from "VIZU-Deutsch B1 kalit.pdf"; what the key leaves
open is listed in the item's metadata ("key_source") and is not auto-graded.

Content ids "vizu-b1buch-l<NN>-…": the first edition ("vizu-b1-…") keeps its ids and is
never touched; re-running the import skips what exists.

    python -m app.scripts.vizu_deutsch_b1_buch.build --modules 1
"""

from app.scripts.vizu_deutsch_a1 import (  # noqa: F401  (shared item helpers)
    choice_gap,
    exercise,
    gap,
    gap_paragraphs,
    html_table,
    match,
    mc,
    short,
    text_gap,
    tf,
    ul,
    words,
)

LEVEL = "B1"
MODULE = 1  # every book lesson ("Unterricht") is a lesson of the B1 course's module 1
NEW_PREFIX = "vizu-b1buch-"
EDITION = "buch-2026-12-24"
RECORDER_CAP_SECONDS = 300  # technical recording limit, not from the book


def cid(lesson: int, skill: str, n: int = 1) -> str:
    return f"{NEW_PREFIX}l{lesson:02d}-{skill}-{n:02d}"


def base(lesson: int, skill: str, n: int, title: str, page: int | str | None = None, **extra) -> dict:
    item = {"content_id": cid(lesson, skill, n), "level": LEVEL, "module": MODULE, "lesson": lesson, "skill": skill,
            "title": title, "source": "book"}
    meta = {"edition": EDITION}
    if page is not None:
        meta["book_page"] = page
    meta.update(extra.pop("metadata", None) or {})
    item["metadata"] = meta
    item.update({k: v for k, v in extra.items() if v is not None})
    return item


def _unique(words_: list[str]) -> list[str]:
    seen, out = set(), []
    for w in words_:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out


def gap_bank(question: str, text: str, key: dict, bank: list[str] | None = None, points: int | None = None, passage: int = 1) -> dict:
    """A Lückentext with the book's word bank: a bank of up to 8 words becomes a choice list in every gap, a longer bank stays free input
    (the bank is then part of the task text). key: {"1": "word" | ["word", "variant"]}."""
    options = _unique(bank) if bank else None
    gaps = {}
    for k, v in key.items():
        accepted = [v] if isinstance(v, str) else list(v)
        gaps[k] = {"accepted": accepted, "options": options} if options and len(options) <= 8 and set(accepted) <= set(options) else accepted
    return gap(question, text, gaps, points=points or len(key), passage=passage)


def bank_line(bank: list[str]) -> str:
    return "Wörter: " + " · ".join(bank)


GRAMMATIK_AUFGABE_KEY = ("Offene Satzergänzung aus dem Buch, die kalit hat keinen festen Schlüssel: jede Ergänzung ist richtig, die sinnvoll ist und zur Grammatik der Aufgabe passt "
                         "({rule}). Korrigiere Grammatikfehler kurz.")


def grammatik_aufgaben(lesson: int, sets: list[tuple], rule: str, first_n: int = 11) -> list[dict]:
    """The book's open sentence tasks after the Grammatik rules: written tasks of the Grammatik competency (checked by the AI / teacher).
    sets: (title, page, instruction, [sentence starts])."""
    out = []
    for i, (title, page, instruction, lines) in enumerate(sets):
        prompt = instruction + "\n\n" + "\n".join(f"{n}. {s} …" for n, s in enumerate(lines, start=1))
        out.append(base(lesson, "schreiben", first_n + i, f"Grammatik {title}", page=page, competency="GRAMMATIK", task_type="other", prompt=prompt,
                        ai_instructions=GRAMMATIK_AUFGABE_KEY.format(rule=rule),
                        metadata={"key_source": f"Buch S. {page}: offene Satzergänzung, im kalit ohne festen Schlüssel (von der KI / vom Lehrer geprüft)"}))
    return out


def schreiben(lesson: int, n: int, title: str, page, prompt: str, task_type: str, audience: str, muster: str | None, note: str = "") -> dict:
    """A Schreiben task: the book's Musterlösung stays server-side (ai_instructions)."""
    key = "Kalit: erkin yozma ish, Musterlösung steht im Buch. Bewerte einen eigenen Text zur Aufgabe (Inhaltspunkte, Aufbau, Konnektoren) in B1-Niveau."
    instructions = key + (f" {note}" if note else "") + (f"\n\nMusterlösung des Buchs:\n{muster}" if muster else "")
    return base(lesson, "schreiben", n, title, page=page, prompt=prompt, task_type=task_type, audience=audience, ai_instructions=instructions,
                metadata={"key_source": "kalit (erkin yozma ish); Musterlösung des Buchs nur serverseitig"})


def sprechen(lesson: int, n: int, title: str, page, topic: str, prompt: str, questions: list[str], sample: str, response_type: str = "monolog", preparation: int = 0) -> dict:
    extra = {"preparation_time": preparation} if preparation else {}
    return base(lesson, "sprechen", n, title, page=page, topic=topic, prompt=prompt, questions=questions, sample_answer=sample, response_type=response_type,
                min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch: Musterlösung / Muster, keine Einzelantwort"}, **extra)


def redewendungen(lesson: int, rows: list[tuple], page=None) -> dict:
    """Wortschatz page "Wichtige Redewendungen": (phrase, German explanation, example); the book has no translation."""
    group = f"Wichtige Redewendungen für Unterricht {lesson}"
    return base(lesson, "wortschatz", 1, f"Wortschatz: {group}", page=page, words=[{"word": w, "translation": e, "example": x, "group": group} for w, e, x in rows],
                exercises=[], auto_practice=False, metadata={"key_source": "Buch: Erklärung und Beispiel stehen deutsch im Buch (keine Übersetzung im Buch)"})
