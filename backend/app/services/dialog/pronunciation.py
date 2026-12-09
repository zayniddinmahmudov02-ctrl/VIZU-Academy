"""German pronunciation / answer-match assessment for VIZU Dialog (deterministic, no network).

Two sources, kept apart on purpose:
* `compare(transcript, expected)` - word-level comparison of what the speech recogniser HEARD with the target sentence: matched / missing / wrong / extra words, word order,
  `word_accuracy` and `completeness`. This is a text-based proxy: speech recognition confidence is NOT pronunciation accuracy and is never reported as such.
* a provider result (`ProviderPron`, e.g. Azure Pronunciation Assessment) carries real accuracy / fluency / prosody / phoneme scores. Only then `phoneme_level` is true.

`sound_issues(pairs)` looks at the wrong words (expected vs heard) and names typical German sound problems (ch / sch, ue, oe, ae, r, endings, vowel length). They are derived from
the text difference, so they are hints, not a phonetic measurement: the assessment says so (`source`)."""

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher

_WORD = re.compile(r"[a-zäöüß0-9]+(?:['’-][a-zäöüß0-9]+)*", re.IGNORECASE)
_UNITS = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf", "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
_TENS = {2: "zwanzig", 3: "dreißig", 4: "vierzig", 5: "fünfzig", 6: "sechzig", 7: "siebzig", 8: "achtzig", 9: "neunzig"}


def _number_word(n: int) -> str:
    if n < 20:
        return _UNITS[n]
    unit = {1: "ein"}.get(n % 10, _UNITS[n % 10])
    return _TENS[n // 10] if n % 10 == 0 else f"{unit}und{_TENS[n // 10]}"


_DIGITS = {str(n): _number_word(n).replace("ß", "ss") for n in range(100)}  # a recogniser may write "20" for "zwanzig" (ß is folded to ss like every word)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").replace("’", "'")).lower()


def words(text: str) -> list[str]:
    return [_DIGITS.get(w, w) for w in _WORD.findall(normalize(text).replace("ß", "ss"))]  # ß / ss: a recogniser may write either


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


@dataclass
class WordResult:
    expected: str | None
    heard: str | None
    status: str  # ok | close | wrong | missing | extra
    score: int

    def as_dict(self) -> dict:
        return {"expected": self.expected, "heard": self.heard, "status": self.status, "score": self.score}


@dataclass
class Comparison:
    words: list[WordResult]
    word_accuracy: int
    completeness: int
    order_ok: bool
    issues: list[dict] = field(default_factory=list)

    @property
    def missing(self) -> list[str]:
        return [w.expected for w in self.words if w.status == "missing" and w.expected]

    @property
    def wrong(self) -> list[tuple[str, str]]:
        return [(w.expected, w.heard) for w in self.words if w.status == "wrong" and w.expected and w.heard]


@dataclass
class ProviderPron:
    provider: str
    accuracy: int | None = None
    fluency: int | None = None
    completeness: int | None = None
    prosody: int | None = None
    phoneme_level: bool = False
    words: list[dict] = field(default_factory=list)  # [{word, accuracy, error, phonemes:[{phoneme, accuracy}]}]


CLOSE = 0.8  # a heard word this similar to the expected one counts as "close" (recogniser spelled it differently / slightly off)
OK = 0.92


def compare(transcript: str, expected: str) -> Comparison:
    """Align the heard words with the expected ones (difflib on the word lists, then a fuzzy pass over the replaced blocks)."""
    exp, heard = words(expected), words(transcript)
    out: list[WordResult] = []
    if not exp:
        return Comparison([], 0, 0, True)
    matcher = SequenceMatcher(None, exp, heard, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            out += [WordResult(w, w, "ok", 100) for w in exp[i1:i2]]
        elif tag == "delete":
            out += [WordResult(w, None, "missing", 0) for w in exp[i1:i2]]
        elif tag == "insert":
            out += [WordResult(None, w, "extra", 0) for w in heard[j1:j2]]
        else:  # replace: pair them up in order, the rest is missing / extra
            a, b = exp[i1:i2], heard[j1:j2]
            for k in range(max(len(a), len(b))):
                if k < len(a) and k < len(b):
                    s = similarity(a[k], b[k])
                    if s >= OK:
                        out.append(WordResult(a[k], b[k], "ok", 100))
                    elif s >= CLOSE:
                        out.append(WordResult(a[k], b[k], "close", int(s * 100)))
                    else:
                        out.append(WordResult(a[k], b[k], "wrong", int(s * 100)))
                elif k < len(a):
                    out.append(WordResult(a[k], None, "missing", 0))
                else:
                    out.append(WordResult(None, b[k], "extra", 0))
    expected_rows = [w for w in out if w.expected is not None]
    gained = sum(w.score for w in expected_rows)
    extra = sum(1 for w in out if w.status == "extra")
    accuracy = max(0, round(gained / len(expected_rows) - extra * 100 / (len(expected_rows) * 2))) if expected_rows else 0
    present = sum(1 for w in expected_rows if w.status in ("ok", "close"))
    order_ok = not (sorted(exp) == sorted(heard) and exp != heard)  # same words in another order (difflib alone cannot see a swap)
    comp = Comparison(out, min(100, accuracy), round(100 * present / len(expected_rows)), order_ok)
    comp.issues = sound_issues([(w.expected, w.heard) for w in out if w.status in ("wrong", "close") and w.expected and w.heard and w.expected != w.heard])
    return comp


def _ending_differs(e: str, h: str) -> bool:
    n = min(len(e), len(h))
    return n >= 3 and e[: n - 1] == h[: n - 1] and (e != h) and (len(e) != len(h) or e[-1] != h[-1])


# (code, test(expected, heard) -> bool, German tip, Uzbek tip)
_RULES = [
    ("sch", lambda e, h: "sch" in e and "sch" not in h and ("s" in h or "ch" in h), "„sch“ wie in „Schule“: die Lippen leicht runden.", "„sch“ — «Schule» soʻzidagidek, lablarni biroz yumaloqlang."),
    ("ch", lambda e, h: ("ch" in e.replace("sch", "")) and ("ch" not in h.replace("sch", "")) and any(c in h for c in "ksh"), "„ch“ wie in „ich“ / „nicht“ ist ein Hauch, kein „k“ und kein „sch“.", "„ch“ — «ich», «nicht» dagi nafasli tovush, „k“ ham, „sch“ ham emas."),
    ("ue", lambda e, h: "ü" in e and "ü" not in h and any(c in h for c in "ui"), "„ü“: Lippen wie bei „u“, Zunge wie bei „i“.", "„ü“ — lablar „u“ kabi, til „i“ kabi holatda."),
    ("oe", lambda e, h: "ö" in e and "ö" not in h and any(c in h for c in "oe"), "„ö“: Lippen wie bei „o“, Zunge wie bei „e“.", "„ö“ — lablar „o“ kabi, til „e“ kabi holatda."),
    ("ae", lambda e, h: "ä" in e and "ä" not in h and "e" in h, "„ä“ klingt offen wie „e“ in „Bär“.", "„ä“ — «Bär» dagidek ochiq „e“ tovushi."),
    ("r", lambda e, h: e.count("r") != h.count("r"), "Das deutsche „r“ kommt hinten im Hals; am Wortende klingt es wie „a“ („Bruder“).", "Nemischa „r“ tomoqdan chiqadi; soʻz oxirida „a“ ga oʻxshaydi («Bruder»)."),
    ("ending", lambda e, h: _ending_differs(e, h), "Achte auf die Wortendung (-e, -en, -t, -st): sie ist wichtig.", "Soʻz oxiriga eʼtibor bering (-e, -en, -t, -st): bu muhim."),
    ("vowel_length", lambda e, h: re.sub(r"(.)\1|h", r"\1", e) == re.sub(r"(.)\1|h", r"\1", h) and e != h, "Lange und kurze Vokale unterscheiden: „Staat“ ≠ „Stadt“, „Miete“ ≠ „Mitte“.", "Choʻziq va qisqa unlilarni ajrating: «Staat» ≠ «Stadt», «Miete» ≠ «Mitte»."),
]


def sound_issues(pairs: list[tuple[str, str]]) -> list[dict]:
    issues, seen = [], set()
    for expected, heard in pairs:
        for code, test, tip_de, tip_uz in _RULES:
            if code in seen:
                continue
            try:
                hit = test(expected, heard)
            except Exception:  # noqa: BLE001 - a hint must never break an answer
                hit = False
            if hit:
                seen.add(code)
                issues.append({"code": code, "expected": expected, "heard": heard, "tip_de": tip_de, "tip_uz": tip_uz, "source": "text_comparison"})
                break
    return issues[:3]


def stress_hint(prosody: int | None, threshold: int = 55) -> dict | None:
    """Sentence stress can only be judged from audio: a hint appears only when a provider returned a prosody score."""
    if prosody is not None and prosody < threshold:
        return {"code": "stress", "tip_de": "Betone das wichtigste Wort im Satz und sprich in einer ruhigen Melodie.", "tip_uz": "Gapdagi asosiy soʻzga urgʻu bering va bir tekis ohangda gapiring.", "source": "provider"}
    return None


@dataclass
class Assessment:
    """The pronunciation layer's findings for one attempt (stored in dialog_pronunciation_assessments)."""

    provider: str  # none | azure | text
    basis: str  # provider | recognition_match | text_only
    phoneme_level: bool
    word_accuracy: int | None
    accuracy: int | None  # provider accuracy score (never derived from recognition confidence)
    fluency: int | None
    completeness: int | None
    prosody: int | None
    words: list[dict]
    issues: list[dict]
    order_ok: bool = True
    observations: dict | None = None

    @property
    def pronunciation_score(self) -> int | None:
        """The one number shown as 'pronunciation': the provider's accuracy; None when no provider measured it."""
        return self.accuracy


def assess(transcript: str, expected: str, provider: ProviderPron | None = None, observations: dict | None = None, typed: bool = False) -> Assessment:
    comp = compare(transcript, expected)
    issues = list(comp.issues)
    if provider is not None and provider.accuracy is not None:
        for w in provider.words:
            weak = [p for p in w.get("phonemes", []) if isinstance(p.get("accuracy"), (int, float)) and p["accuracy"] < 60]
            if weak and provider.phoneme_level and len(issues) < 5:
                issues.append({"code": "phoneme", "expected": w.get("word"), "phonemes": [p.get("phoneme") for p in weak][:4], "source": "provider",
                               "tip_de": f"Übe den Laut „{weak[0].get('phoneme')}“ im Wort „{w.get('word')}“.", "tip_uz": f"«{w.get('word')}» soʻzidagi „{weak[0].get('phoneme')}“ tovushini mashq qiling."})
        hint = stress_hint(provider.prosody)
        if hint:
            issues.append(hint)
        return Assessment(provider.provider, "provider", provider.phoneme_level, comp.word_accuracy, provider.accuracy, provider.fluency, provider.completeness, provider.prosody,
                          provider.words or [w.as_dict() for w in comp.words], issues, comp.order_ok, observations)
    return Assessment("text" if typed else "none", "text_only" if typed else "recognition_match", False, comp.word_accuracy, None, None, comp.completeness, None,
                      [w.as_dict() for w in comp.words], issues, comp.order_ok, observations)
