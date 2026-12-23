"""AI Teacher API (students). Every route needs a login (`get_current_user`) and only touches the caller's own usage and conversation; the rules
(50 / day in Asia/Tashkent, general AI chat, rate limit, resource budget, saved history) live in app/services/ai_teacher/service.py."""

from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response as BinaryResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.ai_teacher import service, voice, voice_chat

router = APIRouter(prefix="/ai-teacher", tags=["AI Teacher"])


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=service.MAX_MESSAGE * 2)
    level: str = Field(default="A1", max_length=2)


class VoiceAskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=voice.MAX_TEXT_CHARS)
    language: str = Field(default="auto", pattern="^(auto|de|uz)$")
    previous_topic: str | None = Field(default=None, max_length=80)


class VoiceSpeakIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=voice.MAX_SPEAK_CHARS)
    language: str = Field(pattern="^(de|uz)$")


class VoiceFeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=1, max_length=80)
    helpful: bool
    reason: str | None = Field(default=None, max_length=16)


@router.get("/usage")
def get_usage(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return service.usage(db, user)


@router.post("/chat")
def post_chat(payload: ChatIn, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return service.chat(db, user, payload.message, payload.level)


@router.get("/history")
def get_history(response: Response, before: datetime | None = Query(default=None), limit: int = Query(default=service.HISTORY_LIMIT, ge=1, le=service.HISTORY_LIMIT),
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The newest `limit` messages (older than `before` for the next page), oldest first, and `has_more`."""
    response.headers["Cache-Control"] = "private, no-store"
    return service.history_page(db, user, before, limit)


@router.delete("/history")
def delete_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"deleted": service.clear_history(db, user)}


@router.get("/voice/status")
def get_voice_status(response: Response, user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return voice.worker_status()


@router.get("/voice/languages")
def get_voice_languages(response: Response, user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return voice.worker_languages()


@router.post("/voice/transcribe")
async def post_voice_transcribe(
    response: Response,
    audio_file: UploadFile = File(..., alias="audio"),
    language: str = Form(default="auto"),
    user: User = Depends(get_current_user),
):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        data = await audio_file.read(voice.MAX_AUDIO_BYTES + 1)
    finally:
        await audio_file.close()
    if len(data) > voice.MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="AUDIO_TOO_LARGE")
    # The worker call blocks for seconds (Uzbek Whisper); keep it off the event loop.
    return await run_in_threadpool(voice.worker_transcribe, user.id, data, audio_file.content_type, language)


@router.post("/voice/ask")
def post_voice_ask(
    payload: VoiceAskIn,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    response.headers["Cache-Control"] = "private, no-store"
    return voice.ask(db, user, payload.message, payload.language, payload.previous_topic)


@router.post("/voice/speak")
def post_voice_speak(payload: VoiceSpeakIn, user: User = Depends(get_current_user)):
    data, mime = voice.worker_speak(user.id, payload.text, payload.language)
    return BinaryResponse(content=data, media_type=mime, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


@router.post("/voice/feedback")
def post_voice_feedback(payload: VoiceFeedbackIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return voice.feedback(user.id, payload.topic, payload.helpful, payload.reason, db)


# ---- VIZU-Teacher voice chat (services/ai_teacher/voice_chat.py): 20 minutes of conversation per student and day -------------------------------------
@router.get("/voice-chat/status")
def get_voice_chat_status(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return voice_chat.status(db, user)


@router.post("/voice-chat/start")
def post_voice_chat_start(
    response: Response,
    mode: str = Form(default="talk"),
    level: str = Form(default="A1"),
    scenario: str | None = Form(default=None),
    reply_lang: str = Form(default="de"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    response.headers["Cache-Control"] = "private, no-store"
    return voice_chat.turn(db, user, None, mode, level, scenario, None, reply_lang)


@router.post("/voice-chat/turn")
def post_voice_chat_turn(
    response: Response,
    audio_file: UploadFile = File(..., alias="audio"),
    mode: str = Form(default="talk"),
    level: str = Form(default="A1"),
    scenario: str | None = Form(default=None),
    history: str | None = Form(default=None, max_length=8000),
    reply_lang: str = Form(default="de"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        data = audio_file.file.read(voice_chat.MAX_AUDIO_BYTES + 1)
    finally:
        audio_file.file.close()
    return voice_chat.turn(db, user, data, mode, level, scenario, history, reply_lang)
