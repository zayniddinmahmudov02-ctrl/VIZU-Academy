"""VIZU Dialog API (AI voice conversations with VIZU-Bot).

Student routes (/dialog): `get_current_user`; the caller is always the token's user and a session is only visible to its owner (someone else's id is a 404). Bodies carry no score,
outcome or completion flag (`extra="forbid"`): the client sends a recording (or typed text) and a request id, the SERVER evaluates it, moves the position and decides completion.
Audio of VIZU-Bot is fetched per session by key (`turn-N`, `target-N`, `phrase-code`), never from client-supplied text; it is private and not cacheable by shared caches.

Admin routes (/admin/dialog): read = require_admin_panel_access, content changes = require_content_editor, provider / threshold settings = require_super_admin."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor, require_super_admin
from app.db.session import get_db
from app.models.user import User
from app.services.dialog import admin, config, engine, settings_store

router = APIRouter(prefix="/dialog", tags=["Dialog"])
admin_router = APIRouter(prefix="/admin/dialog", tags=["Admin Dialog"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StartIn(_In):
    restart: bool = False


class TextIn(_In):
    position: int = Field(ge=1, le=500)
    request_id: str = Field(min_length=8, max_length=64)
    text: str = Field(min_length=1, max_length=config.MAX_TEXT_CHARS)


# ---------------------------------------------------------------- student ----


@router.get("/topics")
def topics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings_store.throttle(user.id, "read")
    return {"topics": engine.list_topics(db, user), "voice": engine.tts.status(db)}


@router.post("/topics/{slug}/start")
def start(slug: str, body: StartIn | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Begin the topic or resume the active session (`restart` abandons it and begins again)."""
    settings_store.throttle(user.id, "start")
    return engine.start(db, user, slug, restart=bool(body and body.restart))


@router.get("/sessions/{session_id}")
def session(session_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings_store.throttle(user.id, "read")
    return engine.get(db, user, session_id)


@router.post("/sessions/{session_id}/answer")
async def answer(
    session_id: str,
    audio: UploadFile = File(...),
    position: int = Form(..., ge=1, le=500),
    request_id: str = Form(..., min_length=8, max_length=64),
    duration_ms: int | None = Form(None, ge=0, le=120_000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The student's recorded answer (16 kHz mono WAV from the web client): speech-to-text, pronunciation / answer evaluation, next state. Repeating a request id returns the stored result."""
    data = await audio.read(config.MAX_AUDIO_BYTES + 1)
    return engine.submit(db, user, session_id, position, request_id, upload=(data, audio.content_type), duration_ms=duration_ms)


@router.post("/sessions/{session_id}/text")
def answer_text(session_id: str, body: TextIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Keyboard fallback: a typed answer (the pronunciation is then NOT assessed and the turn score is capped)."""
    return engine.submit(db, user, session_id, body.position, body.request_id, text=body.text)


@router.post("/sessions/{session_id}/abandon")
def abandon(session_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings_store.throttle(user.id, "read")
    return engine.abandon(db, user, session_id)


@router.get("/sessions/{session_id}/audio/{key}")
def audio_file(session_id: str, key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    path, mime = engine.audio_file(db, user, session_id, key)
    return FileResponse(path, media_type=mime, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


# ------------------------------------------------------------------ admin ----


class TopicIn(_In):
    slug: str = Field(min_length=2, max_length=40)
    level: str = "A1"
    title_de: str = Field(min_length=1, max_length=120)
    title_uz: str = Field(min_length=1, max_length=120)
    description_de: str | None = Field(None, max_length=400)
    description_uz: str | None = Field(None, max_length=400)
    scene_key: str = "intro"
    sort_order: int = Field(0, ge=0, le=999)
    estimated_minutes: int = Field(5, ge=1, le=60)
    pron_config: dict | None = None


class TopicPatch(_In):
    slug: str | None = Field(None, min_length=2, max_length=40)
    level: str | None = None
    title_de: str | None = Field(None, min_length=1, max_length=120)
    title_uz: str | None = Field(None, min_length=1, max_length=120)
    description_de: str | None = Field(None, max_length=400)
    description_uz: str | None = Field(None, max_length=400)
    scene_key: str | None = None
    sort_order: int | None = Field(None, ge=0, le=999)
    estimated_minutes: int | None = Field(None, ge=1, le=60)
    pron_config: dict | None = None


class StatusIn(_In):
    status: str


class TurnIn(_In):
    position: int = Field(ge=1, le=200)
    speaker: str
    kind: str
    text_de: str = Field(max_length=600)
    text_uz: str = Field(max_length=600)
    intent: str | None = Field(None, max_length=30)
    slot: str | None = Field(None, max_length=30)
    accepted: list[str] | None = None
    pron: dict | None = None
    hint_de: str | None = Field(None, max_length=300)
    hint_uz: str | None = Field(None, max_length=300)
    vocab: list[dict] | None = None
    next_position: int | None = Field(None, ge=1, le=500)


class SettingsIn(_In):
    values: dict


@admin_router.get("/topics")
def admin_topics(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return {"topics": admin.list_topics(db), "scenes": list(config.SCENES), "levels": list(config.LEVELS)}


@admin_router.get("/topics/{topic_id}")
def admin_topic(topic_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return admin.get_topic(db, topic_id)


@admin_router.post("/topics")
def admin_create(body: TopicIn, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.create_topic(db, actor, body.model_dump())


@admin_router.patch("/topics/{topic_id}")
def admin_update(topic_id: str, body: TopicPatch, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.update_topic(db, actor, topic_id, body.model_dump(exclude_unset=True))


@admin_router.post("/topics/{topic_id}/status")
def admin_status(topic_id: str, body: StatusIn, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.set_status(db, actor, topic_id, body.status)


@admin_router.post("/topics/{topic_id}/turns")
def admin_turn_create(topic_id: str, body: TurnIn, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.save_turn(db, actor, topic_id, body.model_dump())


@admin_router.put("/topics/{topic_id}/turns/{turn_id}")
def admin_turn_update(topic_id: str, turn_id: str, body: TurnIn, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.save_turn(db, actor, topic_id, body.model_dump(), turn_id=_uuid(turn_id))


@admin_router.delete("/topics/{topic_id}/turns/{turn_id}")
def admin_turn_delete(topic_id: str, turn_id: str, db: Session = Depends(get_db), actor: User = Depends(require_content_editor)):
    return admin.delete_turn(db, actor, topic_id, _uuid(turn_id))


@admin_router.get("/providers")
def admin_providers(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return admin.providers_status(db)


@admin_router.get("/stats")
def admin_stats(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return admin.stats(db)


@admin_router.get("/settings")
def admin_settings(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    return {"settings": settings_store.describe(db)}


@admin_router.put("/settings")
def admin_settings_update(body: SettingsIn, db: Session = Depends(get_db), actor: User = Depends(require_super_admin)):
    return {"settings": settings_store.update(db, actor, body.values)}


def _uuid(value: str):
    import uuid

    try:
        return uuid.UUID(value)
    except ValueError:
        raise HTTPException(404, "TURN_NOT_FOUND") from None
