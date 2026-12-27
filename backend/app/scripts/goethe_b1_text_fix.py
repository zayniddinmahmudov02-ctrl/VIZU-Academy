"""One text correction in the imported Goethe B1 Modelltests (owner 2026-12-27): Modelltest 7, Lesen Teil 4 — the book says "für ein vegetarischer
Pflichttag", correct is "für einen vegetarischen Pflichttag". The JSON is corrected too; the importer never rewrites a filled test, hence this script.
Default is the read-only plan.

    python -m app.scripts.goethe_b1_text_fix plan
    python -m app.scripts.goethe_b1_text_fix apply --confirm <plan id>"""

import argparse
import hashlib
import json
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401 — registers every table
from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.models.kompetenz import Kompetenz
from app.models.model_test import ModelTest
from app.models.teil import Teil
from app.services.mock_exam import goethe_b1

OLD = "für ein vegetarischer Pflichttag"
NEW = "für einen vegetarischen Pflichttag"


def _teile(db: Session) -> list[tuple[Teil, ModelTest]]:
    return list(db.execute(select(Teil, ModelTest).join(Kompetenz, Teil.kompetenz_id == Kompetenz.id).join(ModelTest, Kompetenz.model_test_id == ModelTest.id)
                           .where(ModelTest.level_id.in_(goethe_b1.level_ids(db)), Teil.instructions.contains(OLD)).order_by(Teil.id)).all())


def plan(db: Session) -> dict:
    items = [{"teil_id": str(teil.id), "model_test": test.title, "teil": teil.title, "instructions": teil.instructions.replace(OLD, NEW)} for teil, test in _teile(db)]
    state = [OLD, NEW, [i["teil_id"] for i in items]]
    return {"plan_id": hashlib.sha256(json.dumps(state, ensure_ascii=False).encode()).hexdigest()[:12], "items": items}


def apply(db: Session, confirm: str) -> dict:
    current = plan(db)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    changed = _teile(db)
    for teil, _ in changed:
        teil.instructions = teil.instructions.replace(OLD, NEW)
    db.commit()
    if changed:
        write_audit(db, actor_id=None, action="mock_exam_goethe_b1_text_fix", details=f"teile={','.join(str(t.id) for t, _ in changed)}; plan={confirm}")
    return {"plan_id": confirm, "changed": len(changed)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("plan", "apply"), nargs="?", default="plan")
    parser.add_argument("--confirm", help="plan id of the plan that was reviewed (apply)")
    args = parser.parse_args()
    if args.command == "apply" and not args.confirm:
        parser.error("apply needs --confirm <plan id>")
    db = SessionLocal()
    try:
        print(json.dumps(apply(db, args.confirm) if args.command == "apply" else plan(db), ensure_ascii=False, indent=1))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
