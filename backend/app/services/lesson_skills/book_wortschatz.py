"""Wortschatz tests of the A1–C1 book lessons, built from `app/data/wortschatz/<level>.txt` (pure, deterministic).

Per lesson the data file holds the words of the book's own vocabulary page, gap sentences (`*`) and
sentences to build (`+`). Everything a test asks, distractors included, comes from that one lesson.

Sets (skill WORTSCHATZ, source "vizu"), each graded on the server like every other exercise set:
Bedeutung, Übersetzung, Artikel (services/lesson_skills/wortschatz_tests.py), Zuordnung, Lückentext,
Satzbau, Wörter schreiben. A set with fewer than its minimum of questions is left out.

File format:
    == <lesson number>
    word | translation          nouns with der/die/das; "(Pl.)" = plural form, no article question
    word :: German explanation  the book explains the word in German; not asked in "Wörter schreiben"
    * Sentence with {gap}. | Uzbek translation or "(hint)"
    + Sentence to build. | Uzbek translation | alternative order [| ...]"""

import hashlib
import re
from functools import lru_cache
from pathlib import Path

from app.services.lesson_skills import wortschatz_tests

LEVELS = ("A1", "A2", "B1", "B2", "C1")
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "wortschatz"

SOURCE = "vizu"
CHOICE_LIMIT = 10
MATCH_GROUPS, MATCH_SIZE = 2, 6
WRITE_LIMIT = 10
# dropdown size of a gap (the answer plus other words of the lesson); at most 8 (question_types)
GAP_OPTIONS = {"A1": 3, "A2": 3, "B1": 5, "B2": 6, "C1": 6}
TRANSLATION_MAX = 300  # a Zuordnung text
BRACE = re.compile(r"\{([^{}]+)\}")

TITLES = {
    "zuordnung": ("Wortschatz-Test: Zuordnung", "Har bir nemischa so'zga mos tarjimani tanlang."),
    "lueckentext": ("Wortschatz-Test: Lückentext", "Bo'sh joyga mos so'zni tanlang. Qavsda — gapning tarjimasi."),
    "satzbau": ("Wortschatz-Test: Satzbau", "So'zlarni to'g'ri tartibda joylashtirib, tarjimaga mos gap tuzing."),
    "schreiben": ("Wortschatz-Test: Wörter schreiben", "Nemischa so'zni yozing. Otlarni artikli bilan yozsangiz ham bo'ladi (ä = ae, ö = oe, ü = ue, ß = ss)."),
}
ORDER = ("bedeutung", "uebersetzung", "artikel", "zuordnung", "lueckentext", "satzbau", "schreiben")


def _norm(value) -> str:
    return " ".join(str(value or "").split()).casefold()


def _h(*parts) -> str:
    return hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()


# ============================================================
# Data files
# ============================================================


def _word(german: str, translation: str, explained: bool) -> dict:
    article, _, rest = german.partition(" ")
    if article not in wortschatz_tests.ARTICLES or not rest:
        article, rest = None, german
    plural_only = rest.endswith("(Pl.)")
    rest = rest.removesuffix("(Pl.)").strip()
    return {
        "german_word": rest, "article": article, "translation": translation, "explained": explained,
        "word_type": "Nomen" if article else "Other", "plural": rest if plural_only else None,
    }


def parse(text: str) -> dict[int, dict]:
    """{lesson number: {"words": [...], "gaps": [(sentence, hint)], "sentences": [(sentence, translation, [other orders])]}}"""
    lessons: dict[int, dict] = {}
    current = None
    for n, raw in enumerate(text.lstrip("﻿").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("=="):
            number = int(line[2:].strip())
            if number in lessons:
                raise ValueError(f"line {n}: lesson {number} twice")
            current = lessons[number] = {"words": [], "gaps": [], "sentences": []}
            continue
        if current is None:
            raise ValueError(f"line {n}: text before the first lesson")
        if line[0] in "*+":
            parts = [p.strip() for p in line[1:].split("|")]
            if len(parts) < 2 or not all(parts):
                raise ValueError(f"line {n}: sentence and translation are required")
            if line[0] == "*":
                if not BRACE.search(parts[0]):
                    raise ValueError(f"line {n}: a gap sentence needs a {{gap}}")
                current["gaps"].append((parts[0], parts[1]))
            else:
                current["sentences"].append((parts[0], parts[1], parts[2:]))
            continue
        explained = "::" in line
        german, sep, translation = line.partition("::" if explained else "|")
        if not sep or not german.strip() or not translation.strip():
            raise ValueError(f"line {n}: 'word | translation' expected")
        word = _word(german.strip(), translation.strip(), explained)
        same = next((w for w in current["words"] if (w["article"], w["german_word"]) == (word["article"], word["german_word"])), None)
        if same is None:
            current["words"].append(word)
        elif _norm(word["translation"]) not in _norm(same["translation"]):
            same["translation"] += f"; {word['translation']}"
    return lessons


@lru_cache(maxsize=len(LEVELS))
def lessons(level: str) -> dict[int, dict]:
    path = DATA_DIR / f"{level.lower()}.txt"
    return parse(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


# ============================================================
# Builders
# ============================================================


def _label(word: dict) -> str:
    return f"{word['article']} {word['german_word']}" if word["article"] else word["german_word"]


def _question(text: str, qtype: str, config: dict, points: int, explanation: str) -> dict:
    return {"question": text, "question_type": qtype, "points": points, "explanation": explanation, "options": [], "config": config}


def _zuordnung(words: list, seed: str) -> list[dict]:
    pool = [w for w in wortschatz_tests._meaning_words(words) if len(w["translation"]) <= TRANSLATION_MAX]
    pool.sort(key=lambda w: _h(seed, "z", _label(w)))
    out = []
    for group in range(MATCH_GROUPS):
        chunk = pool[group * MATCH_SIZE:(group + 1) * MATCH_SIZE]
        if len(chunk) < 4:
            break
        items = [{"id": str(i), "text": _label(w)} for i, w in enumerate(chunk, start=1)]
        targets = [{"id": f"t{i}", "text": w["translation"]} for i, w in enumerate(chunk, start=1)]
        config = {"items": items, "targets": targets, "pairs": {str(i): f"t{i}" for i in range(1, len(chunk) + 1)}}
        explanation = "; ".join(f"{_label(w)} — {w['translation']}" for w in chunk)
        out.append(_question(f"So'zlarni tarjimasi bilan moslang ({group + 1})", "MATCHING", config, len(chunk), explanation))
    return out


def _upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def _no_umlaut(text: str) -> str:
    return text.casefold().replace("ä", "a").replace("ö", "o").replace("ü", "u")


def _lueckentext(level: str, words: list, gaps: list, seed: str) -> list[dict]:
    # stems of the lesson's nouns: a capital at the start of a sentence does not say whether a word is a noun
    nouns = {_no_umlaut(t[: max(4, len(t) - 2)]) for w in words for t in w["german_word"].split() if t[:1].isupper()}

    def base(form: str, initial: bool) -> str:
        noun = not initial or form.isupper() or any(_no_umlaut(form).startswith(s) for s in nouns)
        return form if noun else form[:1].lower() + form[1:]

    parsed = []
    for sentence, hint in gaps:
        forms = [(m.group(1).strip(), not sentence[: m.start()].strip(" „\"'«(")) for m in BRACE.finditer(sentence)]
        parsed.append((sentence, hint, forms))
    pool = {base(f, i).casefold(): base(f, i) for _, _, forms in parsed for f, i in forms}
    spare = {w["german_word"].casefold(): w["german_word"] for w in words if " " not in w["german_word"]}
    want = GAP_OPTIONS[level]

    out = []
    for sentence, hint, forms in parsed:
        answers = {f.casefold() for f, _ in forms}
        config_gaps = {}
        for n, (form, initial) in enumerate(forms, start=1):
            noun_like = base(form, initial)[:1].isupper()
            key = f"g:{seed}:{sentence}:{n}"
            found: list[str] = []
            for source in (pool, spare):
                rest = [v for k, v in source.items() if k not in answers and k not in {f.casefold() for f in found}]
                rest.sort(key=lambda v: (v[:1].isupper() != noun_like, _h(key, v)))
                found += rest[: max(0, want - 1 - len(found))]
            options = [form, *found]
            if initial:
                options = [_upper_first(o) for o in options]
            config_gaps[str(n)] = {"accepted": [form], "options": options}
        counter = iter(range(1, len(forms) + 1))
        text = BRACE.sub(lambda _m: f"[[{next(counter)}]]", sentence)
        question = hint if hint.startswith("(") else f"({hint})"
        out.append(_question(question, "GAP_FILL", {"text": text, "gaps": config_gaps, "case_sensitive": False}, len(forms),
                             BRACE.sub(lambda m: m.group(1), sentence)))
    return out


def _satzbau(sentences: list) -> list[dict]:
    return [
        _question(translation, "WORD_ORDER", {"accepted": [sentence, *others]}, 1, sentence)
        for sentence, translation, others in sentences
    ]


def _spellings(text: str) -> list[str]:
    """The form as typed with and without umlaut keys."""
    plain = text
    for letter, replacement in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss")):
        plain = plain.replace(letter, replacement)
    return [text] if plain == text else [text, plain]


def _accepted_forms(word: dict) -> list[str]:
    german = word["german_word"]
    forms = [_label(word), german] if word["article"] else [german]
    if german.startswith("sich "):
        forms.append(german.removeprefix("sich "))
    return [s for f in forms for s in _spellings(f)]


def _schreiben(words: list, seed: str) -> list[dict]:
    by_meaning: dict[str, list[dict]] = {}
    for w in words:
        if not w["explained"] and "…" not in w["german_word"] and "/" not in w["german_word"]:
            by_meaning.setdefault(_norm(w["translation"]), []).append(w)
    groups = sorted(by_meaning.values(), key=lambda g: _h(seed, "s", _label(g[0])))[:WRITE_LIMIT]
    out = []
    for group in groups:
        accepted = list(dict.fromkeys(f for w in group for f in _accepted_forms(w)))[:20]
        config = {"accepted": accepted, "case_sensitive": False, "max_length": 80}
        translation = group[0]["translation"]
        out.append(_question(f"„{translation}“ — nemischa yozing.", "SHORT_ANSWER", config, 1,
                             f"{', '.join(_label(w) for w in group)} — {translation}"))
    return out


def build(level: str, number: int) -> list[dict]:
    """The lesson's sets: [{"key", "title", "instruction", "source", "questions"}]; [] without data."""
    data = lessons(level).get(number)
    if not data:
        return []
    words, seed = data["words"], f"{level}:{number}"
    built = {s["key"]: s for s in wortschatz_tests.build_sets(words, limit=CHOICE_LIMIT) if s["key"] in ("bedeutung", "uebersetzung", "artikel")}
    own = {
        "zuordnung": _zuordnung(words, seed),
        "lueckentext": _lueckentext(level, words, data["gaps"], seed),
        "satzbau": _satzbau(data["sentences"]),
        "schreiben": _schreiben(words, seed),
    }
    for key, questions in own.items():
        if len(questions) >= (1 if key == "zuordnung" else wortschatz_tests.MIN_QUESTIONS):
            title, instruction = TITLES[key]
            built[key] = {"key": key, "title": title, "instruction": instruction, "source": SOURCE, "questions": questions}
    return [built[key] for key in ORDER if key in built]


def content_id(level: str, number: int, key: str) -> str:
    return f"{level.lower()}wt-L{number:02d}-{key}"
