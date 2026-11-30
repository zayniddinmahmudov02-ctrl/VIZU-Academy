"""Enter the official answer key of the book "Arena A1" (Lösungsschlüssel, owner 2026-11-30) into Goethe A1 Modelltest 1–10: Hören 1–12 and
Lesen 1–12 from app/data/goethe_a1/loesungen.json, through multilevel_keys (a section is saved completely or not at all, audit log). Publishing is
not touched; stored results are not regraded. Default is the read-only plan.

    python -m app.scripts.goethe_a1_keys plan
    python -m app.scripts.goethe_a1_keys apply --confirm <plan id>"""

import argparse
import hashlib
import json
import sys

from sqlalchemy.orm import Session

from app import models  # noqa: F401 — registers every table
from app.db.session import SessionLocal
from app.services.mock_exam import goethe_a1_import, multilevel_keys

KEYS = goethe_a1_import.DATA_DIR / "loesungen.json"
SECTIONS = ("HOEREN", "LESEN")


def load_keys() -> dict[int, dict[str, list[str]]]:
    tests = json.loads(KEYS.read_text(encoding="utf-8"))["tests"]
    out = {int(n): {s: sections[s].split() for s in SECTIONS} for n, sections in tests.items()}
    if sorted(out) != list(goethe_a1_import.NUMBERS):
        raise RuntimeError("loesungen.json does not cover Modelltest 1–10 — nothing was changed")
    for n, sections in out.items():
        for section, keys in sections.items():
            if len(keys) != 12 or any(k not in "abc" for k in keys[:6]) or any(k not in ("r", "f") for k in keys[6:]):
                raise RuntimeError(f"loesungen.json: Modelltest {n} {section} is not 6 × a/b/c + 6 × r/f — nothing was changed")
    return out


def plan(db: Session) -> dict:
    keys, tests = load_keys(), goethe_a1_import._tests(db)
    items = []
    for n in goethe_a1_import.NUMBERS:
        if n not in tests:
            raise RuntimeError(f"Modelltest {n} not found — nothing was changed")
        for section in SECTIONS:
            table = multilevel_keys.key_table(db, tests[n].id, section)
            current = [(i["answer"] or "").lower() for i in table["items"]]
            if len(current) != 12:
                raise RuntimeError(f"Modelltest {n} {section} has {len(current)} questions — nothing was changed")
            wanted = keys[n][section]
            items.append({"number": n, "section": section, "model_test_id": str(tests[n].id), "attempts": table["attempts"],
                          "new": [i + 1 for i in range(12) if not current[i]],
                          "corrected": [f"{i + 1}: {current[i]} → {wanted[i]}" for i in range(12) if current[i] and current[i] != wanted[i]]})
    state = [items, {str(n): v for n, v in keys.items()}]
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "items": items}


def apply(db: Session, confirm: str) -> dict:
    current = plan(db)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    keys, tests = load_keys(), goethe_a1_import._tests(db)
    saved = 0
    for item in current["items"]:
        if not item["new"] and not item["corrected"]:
            continue
        n, section = item["number"], item["section"]
        multilevel_keys.apply_keys(db, None, tests[n].id, section, dict(enumerate(keys[n][section], start=1)), require_complete=True,
                                   source="Lösungsschlüssel Arena A1")
        saved += 1
    return {"plan_id": current["plan_id"], "sections_saved": saved}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply"), nargs="?", default="plan")
    parser.add_argument("--confirm", help="plan id of the plan that was reviewed (apply)")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.command == "apply":
            if not args.confirm:
                parser.error("apply needs --confirm <plan id>")
            print(json.dumps(apply(db, args.confirm), ensure_ascii=False))
        else:
            print(json.dumps(plan(db), ensure_ascii=False))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
