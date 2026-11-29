"""Writes the VIZU-DEUTSCH B1 book content as import documents:
app/data/vizu_deutsch_b1/unterricht_01.json … unterricht_16.json.

    python -m app.scripts.vizu_deutsch_b1.build
    python -m app.scripts.vizu_deutsch_b1.build --modules 1
"""

import hashlib
import importlib
import json
from pathlib import Path

from app.scripts.vizu_deutsch_b1.grammar_extra import GRAMMAR
from app.scripts.vizu_deutsch_b1.uz import uzbek_sets
from app.services.content_import.schema import SCHEMA_VERSION, ContentDocument

MODULES = range(1, 21)  # 1-16 from the book; 17-20 written by VIZU from the table of contents (the files have no pages for them)
OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "vizu_deutsch_b1"
LETTERS = "ABCDEFGHIJ"


def document(n: int) -> dict:
    mod = importlib.import_module(f"app.scripts.vizu_deutsch_b1.unterricht_{n:02d}")
    return {"schema_version": SCHEMA_VERSION, "language": "de", "source": "vizu-deutsch-b1-book", "items": finish(n, mod.items())}


def mixed(question: dict) -> dict:
    """The same choice question with its options in a fixed pseudo-random order (every build gives the same result)."""
    if not isinstance(question, dict):  # Frage / Sprechen: the questions are plain prompts
        return question
    kind = question.get("type")
    key = question.get("correct_answers" if kind == "multiple_select" else "correct_answer")
    if kind not in ("multiple_choice", "multiple_select") or key is None:
        return question
    options = question["options"]
    order = sorted(options, key=lambda o: hashlib.sha256(f"{question['question']}|{o}".encode()).hexdigest())

    def moved(answer) -> str:
        old = answer - 1 if isinstance(answer, int) else LETTERS.index(answer.upper())
        return LETTERS[order.index(options[old])]

    if kind == "multiple_select":
        return {**question, "options": order, "correct_answers": sorted(moved(a) for a in key)}
    return {**question, "options": order, "correct_answer": moved(key)}


def finish(n: int, items: list[dict]) -> list[dict]:
    """Rules for every lesson: the book's written Grammatik / Wortschatz worksheets belong to that competency (not to Schreiben), grammar
    without an auto-graded book exercise gets the sets from grammar_extra.py, the lesson's words get German <-> Uzbek practice (uz.py),
    and the options of VIZU-written choice questions are mixed (they are authored right answer first; the book's own a / b / c order
    stays)."""
    for item in items:
        if item["skill"] == "grammatik":
            # the lesson page shows the rule's title itself: do not repeat it as the first heading of the text
            item["rules"] = [{**r, "html": r["html"].removeprefix(f"<h3>{r['title']}</h3>")} for r in item["rules"]]
            if n in GRAMMAR:
                item["exercises"] = [*(item.get("exercises") or []), *GRAMMAR[n]]
        for owner in [item, *(item.get("exercises") or [])]:
            if "vizu" in (item.get("source"), owner.get("source")):
                owner.update({"questions": [mixed(q) for q in owner["questions"]]} if owner.get("questions") else {})
        if item["skill"] == "schreiben" and not item.get("competency"):
            for competency in ("Grammatik", "Wortschatz"):
                if item["title"].startswith(competency):
                    item["competency"] = competency.upper()
        if item["skill"] == "wortschatz":
            extra = uzbek_sets(n, item.get("words") or [])
            if extra:
                item["exercises"] = [*(item.get("exercises") or []), *extra]
    return items


def available_modules() -> list[int]:
    out = []
    for n in MODULES:
        try:
            importlib.import_module(f"app.scripts.vizu_deutsch_b1.unterricht_{n:02d}")
        except ModuleNotFoundError:
            continue
        out.append(n)
    return out


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Write the B1 book lessons as import documents.")
    parser.add_argument("--modules", type=int, nargs="*", help="book lessons (default: all available)")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for n in args.modules or available_modules():
        doc = document(n)
        ContentDocument.model_validate(doc)
        path = OUT_DIR / f"unterricht_{n:02d}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path.name}: {len(doc['items'])} items")


if __name__ == "__main__":
    main()
