"""Small, offline, retrieval-only knowledge base for the AI Teacher voice feature.

Answers come only from reviewed local JSON entries. If nothing relevant is found, the engine asks for clarification
instead of generating an answer or calling an external model.
"""

import json
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


_TOKEN = re.compile(r"[a-z0-9äöüß]+", re.IGNORECASE)
_UZBEK_SUFFIXES = ("lardan", "larning", "ingiz", "imiz", "dan", "ning", "lar", "ga", "ni", "da", "mi")
_UZBEK_DETECTION_SUFFIXES = ("ingiz", "laring", "imiz", "lar", "ning", "dan", "ga", "ni", "da", "mi", "ing", "ib", "cha")
_STOP_WORDS = {
    "a", "aber", "als", "am", "an", "and", "auf", "aus", "bei", "das", "dem", "den", "der", "des", "die", "ein",
    "eine", "einer", "eines", "bitte", "für", "gibt", "hat", "ich", "im", "in", "ist", "mit", "oder", "und", "was", "wie",
    "wo", "zu", "the", "is", "are", "men", "sen", "bu", "shu", "va", "uchun", "bilan", "qanday", "nima", "iltimos",
    "tushuntir", "tushuntiring", "ayting", "misol", "misollar", "ber", "bering",
}
_FOLLOW_UP = {"beispiele", "beispiel", "examples", "misol", "misollar", "yana", "mehr", "noch", "weiter"}


@dataclass(frozen=True)
class Entry:
    id: str
    category: str
    title_de: str
    title_uz: str
    keywords: tuple[str, ...]
    answer_de: str
    answer_uz: str


def _tokens(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in _TOKEN.findall(unicodedata.normalize("NFKC", text).lower()):
        token = raw
        if token not in _STOP_WORDS:
            for suffix in _UZBEK_SUFFIXES:
                if len(token) - len(suffix) >= 4 and token.endswith(suffix):
                    token = token[:-len(suffix)]
                    break
        if token and token not in _STOP_WORDS:
            tokens.append(token)
    return tokens


def _load_entries() -> tuple[Entry, ...]:
    root = Path(__file__).with_name("knowledge")
    entries: list[Entry] = []
    for path in sorted(root.rglob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError(f"Voice knowledge file must contain a list: {path.name}")
        for row in rows:
            entries.append(Entry(
                id=row["id"],
                category=row["category"],
                title_de=row["title_de"],
                title_uz=row["title_uz"],
                keywords=tuple(row["keywords"]),
                answer_de=row["answer_de"],
                answer_uz=row["answer_uz"],
            ))
    ids = [entry.id for entry in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("Voice knowledge entry ids must be unique")
    return tuple(entries)


ENTRIES = _load_entries()


def entries(db=None) -> tuple[Entry, ...]:
    if db is None:
        return ENTRIES
    from sqlalchemy import select

    from app.models.app_setting import AppSetting

    stored = db.scalar(select(AppSetting.value).where(AppSetting.key == "ai_teacher_voice_knowledge"))
    if stored is None:
        return ENTRIES
    rows = stored.get("entries") if isinstance(stored, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("Stored AI Teacher knowledge catalog is invalid")
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Stored AI Teacher knowledge entry is invalid")
        try:
            entry = Entry(
                id=row["id"],
                category=row["category"],
                title_de=row["title_de"],
                title_uz=row["title_uz"],
                keywords=tuple(row["keywords"]),
                answer_de=row["answer_de"],
                answer_uz=row["answer_uz"],
            )
        except (KeyError, TypeError):
            raise ValueError("Stored AI Teacher knowledge entry is invalid") from None
        if not all(isinstance(value, str) for value in (entry.id, entry.category, entry.title_de, entry.title_uz, entry.answer_de, entry.answer_uz)):
            raise ValueError("Stored AI Teacher knowledge entry is invalid")
        if not entry.keywords or not all(isinstance(value, str) for value in entry.keywords):
            raise ValueError("Stored AI Teacher knowledge entry is invalid")
        result.append(entry)
    ids = [entry.id for entry in result]
    if len(ids) != len(set(ids)):
        raise ValueError("Stored AI Teacher knowledge ids must be unique")
    return tuple(result)


def detect_language(text: str) -> str:
    """Conservative German / Uzbek Latin detection; ambiguous text defaults to Uzbek."""
    normalized = unicodedata.normalize("NFKC", text).lower()
    normalized = normalized.translate(str.maketrans({"ʻ": "'", "ʼ": "'", "’": "'", "‘": "'", "`": "'"}))
    normalized = re.sub(r"(?<=[a-z])'(?=[a-z])", "", normalized)
    tokens = set(_TOKEN.findall(normalized))
    uzbek_markers = {
        "men", "sen", "siz", "bu", "uchun", "bilan", "qanday", "nima", "kerak", "iltimos",
        "misol", "nemis", "ozbek", "tushuntir", "ber", "ayt", "korsat",
    }
    german_markers = {
        "ich", "du", "wir", "sie", "der", "die", "das", "und", "ist", "was", "wer", "wie",
        "bitte", "beispiele", "erklären", "unterschied", "warum", "kann", "können", "bin", "bist",
        "sind", "habe", "haben", "ein", "eine", "einen", "einem", "einer", "eines", "nicht",
        "deutsch", "lernen", "lerne", "lernst", "sprache", "heute", "morgen",
    }
    uzbek_stems = set(tokens)
    for token in tokens:
        for suffix in _UZBEK_DETECTION_SUFFIXES:
            if len(token) - len(suffix) >= 3 and token.endswith(suffix):
                uzbek_stems.add(token[:-len(suffix)])
                break
    uz_score = len(uzbek_stems & uzbek_markers)
    de_score = len(tokens & german_markers)
    if any(ch in normalized for ch in "äöüß"):
        de_score += 2
    return "de" if de_score > uz_score else "uz"


def _score(query_tokens: list[str], document: list[str], entry_count: int, document_frequency: dict[str, int]) -> float:
    if not query_tokens or not document:
        return 0.0
    frequencies: dict[str, int] = {}
    for token in document:
        frequencies[token] = frequencies.get(token, 0) + 1
    query_terms = set(query_tokens)
    weights = {term: math.log(1 + entry_count / (1 + document_frequency.get(term, 0))) + 1 for term in query_terms}
    total = sum(weights.values())
    matched = sum(weights[term] for term in query_terms if term in frequencies)
    for term in query_terms:
        if term in frequencies or len(term) < 5:
            continue
        if any(len(candidate) >= 5 and _similar(term, candidate) >= 0.82 for candidate in frequencies):
            matched += weights[term] * 0.5
    return min(1.0, matched / max(total, 1))


def _similar(left: str, right: str) -> float:
    """A low-cost character similarity for small typos; avoid a dependency for this compact corpus."""
    from difflib import SequenceMatcher

    return SequenceMatcher(None, left, right, autojunk=False).ratio()


def retrieve(question: str, previous_topic: str | None = None, db=None) -> tuple[Entry | None, float]:
    catalog = entries(db)
    documents = tuple(_tokens(" ".join((entry.id, entry.title_de, entry.title_uz, *entry.keywords))) for entry in catalog)
    document_frequency: dict[str, int] = {}
    for document in documents:
        for term in set(document):
            document_frequency[term] = document_frequency.get(term, 0) + 1
    tokens = _tokens(question)
    raw_tokens = set(_TOKEN.findall(unicodedata.normalize("NFKC", question).lower()))
    follow_up_tokens = raw_tokens - _STOP_WORDS
    if previous_topic and follow_up_tokens and follow_up_tokens <= _FOLLOW_UP:
        prior = next((entry for entry in catalog if entry.id == previous_topic), None)
        if prior is not None:
            return prior, 0.25
    ranked = [(_score(tokens, doc, len(catalog), document_frequency), entry) for entry, doc in zip(catalog, documents)]
    ranked.sort(key=lambda item: item[0], reverse=True)
    if ranked and ranked[0][0] >= 0.25:
        return ranked[0][1], ranked[0][0]
    if raw_tokens & _FOLLOW_UP and previous_topic:
        prior = next((entry for entry in catalog if entry.id == previous_topic), None)
        if prior is not None:
            return prior, 0.25
    return None, ranked[0][0] if ranked else 0.0


def answer(question: str, response_language: str = "auto", previous_topic: str | None = None, db=None) -> dict:
    language = detect_language(question) if response_language == "auto" else response_language
    entry, confidence = retrieve(question, previous_topic, db)
    if entry is None:
        return {
            "answer": (
                "Bu mavzu bo'yicha tekshirilgan oflayn material topilmadi. Savolingizni nemis tili grammatikasi yoki lug'ati "
                "bo'yicha aniqroq yozing. Masalan: Dativ, Akkusativ, artikellar yoki fe'l tartibi."
                if language == "uz"
                else "Dazu habe ich noch kein geprüftes Offline-Material. Bitte formuliere die Frage genauer, zum Beispiel zu Dativ, "
                     "Akkusativ, Artikeln oder der Wortstellung."
            ),
            "topic": None,
            "confidence": round(confidence, 3),
            "language": language,
            "answered_from_knowledge": False,
        }
    return {
        "answer": entry.answer_uz if language == "uz" else entry.answer_de,
        "topic": entry.id,
        "confidence": round(confidence, 3),
        "language": language,
        "answered_from_knowledge": True,
    }


def topic_exists(topic: str, db=None) -> bool:
    return any(entry.id == topic for entry in entries(db))


def topic_ids(db=None) -> tuple[str, ...]:
    return tuple(entry.id for entry in entries(db))
