"""Seeds the five A1 dialogues (services/dialog/content) into dialog_topics / dialog_turns. CREATE-ONLY: a topic whose slug already exists is never touched (an admin may have
edited it), so running it again is safe. `plan_id` is a hash of the content that would be written, used by `app/scripts/dialog_seed.py apply --confirm <id>`."""

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dialog import DialogTopic, DialogTurn
from app.services.dialog.content import TOPICS

TURN_FIELDS = ("position", "speaker", "kind", "text_de", "text_uz", "intent", "slot", "accepted", "hint_de", "hint_uz", "vocab", "next_position")


def missing(db: Session, topics: list[dict] | None = None) -> list[dict]:
    have = set(db.execute(select(DialogTopic.slug)).scalars())
    return [t for t in (topics or TOPICS) if t["slug"] not in have]


def plan(db: Session, topics: list[dict] | None = None) -> dict:
    todo = missing(db, topics)
    blob = json.dumps([{k: t[k] for k in ("slug", "turns")} for t in todo], sort_keys=True, ensure_ascii=False)
    return {"plan_id": hashlib.sha256(blob.encode()).hexdigest()[:12], "topics": [{"slug": t["slug"], "turns": len(t["turns"])} for t in todo]}


def apply(db: Session, topics: list[dict] | None = None, publish: bool = True) -> list[str]:
    created = []
    for t in missing(db, topics):
        topic = DialogTopic(
            slug=t["slug"], level=t["level"], title_de=t["title_de"], title_uz=t["title_uz"], description_de=t.get("description_de"), description_uz=t.get("description_uz"),
            scene_key=t["scene_key"], sort_order=t["sort_order"], estimated_minutes=t["estimated_minutes"], status="published" if publish else "draft",
            published_at=datetime.now(timezone.utc) if publish else None,
        )
        db.add(topic)
        db.flush()
        for raw in t["turns"]:
            db.add(DialogTurn(topic_id=topic.id, **{k: raw.get(k) for k in TURN_FIELDS}))
        created.append(t["slug"])
    db.commit()
    return created
