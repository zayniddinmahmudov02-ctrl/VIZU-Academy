"""Personalised answers: templates such as "Ich heiße {name}" / "Mein Name ist {name}" / "{name}" turned into tolerant regular expressions.

`{slot}` captures the student's own value (name, city, ...); `{*}` accepts any short phrase. Matching is case-insensitive, ß = ss, ignores end punctuation and polite filler
words ("ja", "also", "hallo", "äh") before the answer and "und du?" / "danke" after it. The captured value is cleaned and kept in the session so later bot lines can use it.
Nothing here asks an LLM: this is the deterministic path (the optional tutor in tutor.py is only asked when no template matches)."""

import re
from functools import lru_cache

_FILLER = r"(?:(?:ja|also|hallo|hi|ähm|äh|okay|ok|gut|danke|bitte|entschuldigung|guten\s+(?:tag|morgen|abend)),?\s+)*"
_TAIL = r"(?:\s*,?\s*(?:und\s+du|und\s+dir|danke|bitte|vielen\s+dank))?"
_SLOT = re.compile(r"\{(\*|\?|[a-z_]+)\}")  # {*} any short phrase, {?} exactly one word (only built by match_lenient), {name} a captured value
SLOT_MAX = 40
TITLE_SLOTS = {"name", "city", "country", "nationality", "language", "company", "university"}


def _literal(text: str) -> str:
    out = []
    for word in text.split():
        piece = re.escape(word.replace("ß", "ss"))  # ß and ss are the same word for a recogniser
        out.append(piece.replace("ss", "(?:ß|ss)"))
    return r"\s+".join(out) + (r"\s+" if text.endswith(" ") else "")


def _lead(text: str) -> str:
    return (r"\s+" if text.startswith(" ") else "") + _literal(text)


@lru_cache(maxsize=512)
def compile_template(template: str) -> re.Pattern:
    parts, pos, names = [], 0, 0
    bare = bool(_SLOT.fullmatch(template.strip()))
    for m in _SLOT.finditer(template):
        parts.append(_literal(template[pos : m.start()]) if pos == 0 else _lead(template[pos : m.start()]))
        if m.group(1) == "*":
            names += 1
            parts.append(f"(?P<_w{names}>[^.!?]{{1,60}}?)")
        elif m.group(1) == "?":
            names += 1
            parts.append(f"(?P<_w{names}>[\\wäöüÄÖÜß'’-]+)")
        else:
            more = "{0,1}" if bare else "{0,2}"
            parts.append(f"(?P<{m.group(1)}>[\\wäöüÄÖÜß'’-]+(?:\\s+[\\wäöüÄÖÜß'’-]+){more}?)")
        pos = m.end()
    parts.append(_lead(template[pos:]) if pos else _literal(template[pos:]))
    return re.compile(rf"^{_FILLER}{''.join(parts)}{_TAIL}$", re.IGNORECASE | re.UNICODE)


def _strip(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[.!?;:\"“”„«»]+", " ", text or "")).strip(" ,")


def clean_slot(name: str, value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip(" ,.'’-")[:SLOT_MAX]
    if name in TITLE_SLOTS and value:
        value = " ".join(w[:1].upper() + w[1:] if w.islower() else w for w in value.split(" "))
    return value


def match(transcript: str, templates: list[str]) -> dict | None:
    """The first template that fits -> {slot: value} (empty dict when the template has no slot); None when none fits."""
    text = _strip(transcript)
    if not text:
        return None
    for template in templates or []:
        m = compile_template(template).match(text)
        if m:
            return {k: clean_slot(k, v) for k, v in m.groupdict().items() if not k.startswith("_w") and v}
    return None


def match_lenient(transcript: str, templates: list[str]) -> dict | None:
    """Like `match`, but one small flaw is forgiven: ONE literal word of the template missing or replaced by another single word (a recogniser drops or mishears small words).
    Only for templates with 3+ literal words, so the words that carry the meaning (and a slot) are never the flawed ones; None when nothing fits even so."""
    text = _strip(transcript)
    if not text:
        return None
    for template in templates or []:
        tokens = template.split()
        literal = [i for i, tok in enumerate(tokens) if not _SLOT.search(tok)]
        if len(literal) < 3:
            continue
        for i in literal:
            for variant in (tokens[:i] + tokens[i + 1 :], tokens[:i] + ["{?}"] + tokens[i + 1 :]):
                m = compile_template(" ".join(variant)).match(text)
                if m:
                    return {k: clean_slot(k, v) for k, v in m.groupdict().items() if not k.startswith("_w") and v}
    return None


def is_free_answer(transcript: str, min_words: int = 2) -> bool:
    """Open question without templates: accepted when it is a real phrase (letters, enough words)."""
    words = re.findall(r"[^\W\d_]{2,}", transcript or "", re.UNICODE)
    return len(words) >= min_words


def render(text: str, slots: dict) -> str:
    """Fill {slot} / {slot|fallback} in a bot line; an unknown slot without fallback becomes empty (and the spacing is tidied)."""

    def sub(m: re.Match) -> str:
        return str(slots.get(m.group(1)) or (m.group(2) or ""))

    out = re.sub(r"\{([a-z_]+)(?:\|([^}]*))?\}", sub, text)
    out = re.sub(r"\s+([,.!?])", r"\1", re.sub(r"\s{2,}", " ", out))
    return re.sub(r",\s*([.!?])", r"\1", out).strip()


def template_for_model(accepted: list[str], slots_example: dict | None = None) -> str:
    """A readable model answer from the first template (used in the 'try this' hint)."""
    if not accepted:
        return ""
    return render(re.sub(r"\{([a-z_]+)\}", lambda m: f"<{m.group(1)}>", accepted[0]), {})
