"""Pre-computes the crossword grids of the ten Frankreich rooms (part 2) into app/data/crossword/rooms_fr_layouts.json.

A room with seven words can take the grid search a few seconds (the first admin overview would build ten of them in a row), so migration e7c2a5d9b1f4 stores
these grids with the seed instead. A grid is only valid for the exact words: the layout hash covers the word ids + answers, and tests/test_crossword.py fails
when rooms_fr.json and this file drift apart. Re-run after editing rooms_fr.json:

    python -m app.scripts.crossword_fr_layouts          # writes the file (no database access)
"""

import json
import uuid
from pathlib import Path

from app.services.games.crossword import layout as L

DATA = Path(__file__).resolve().parents[1] / "data" / "crossword"


def word_id(slug: str, answer: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"vizu-crossword-word:{slug}:{answer}"))


def compute() -> dict[str, dict]:
    rooms = json.loads((DATA / "rooms_fr.json").read_text(encoding="utf-8"))["rooms"]
    return {r["slug"]: L.build([(word_id(r["slug"], w["answer"]), w["answer"]) for w in r["words"]]) for r in rooms}


def main() -> None:
    layouts = compute()
    (DATA / "rooms_fr_layouts.json").write_text(json.dumps(layouts, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print({slug: (lay["rows"], lay["cols"], lay["components"]) for slug, lay in layouts.items()})


if __name__ == "__main__":
    main()
