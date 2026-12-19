"""Loopback-only process boundary for AI Teacher voice inference."""

import hmac
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings
from app.services.ai_teacher import voice

app = FastAPI(title="VIZU AI Teacher Voice Worker", docs_url=None, redoc_url=None, openapi_url=None)


def _authorize(authorization: str | None = Header(default=None)) -> None:
    expected = settings.AI_TEACHER_VOICE_WORKER_TOKEN.strip()
    if not expected:
        raise HTTPException(status_code=503, detail="VOICE_WORKER_AUTH_NOT_CONFIGURED")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="VOICE_WORKER_UNAUTHORIZED")


class SpeakIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=voice.MAX_SPEAK_CHARS)
    language: str = Field(pattern="^(de|uz)$")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/internal/status", dependencies=[Depends(_authorize)])
def status():
    return voice.status()


@app.get("/internal/languages", dependencies=[Depends(_authorize)])
def languages():
    return {"languages": voice.languages()}


@app.post("/internal/transcribe", dependencies=[Depends(_authorize)])
async def transcribe(
    request: Request,
    user_id: str = Header(alias="X-Vizu-Voice-User", min_length=1, max_length=80),
    language: str = Header(alias="X-Vizu-Voice-Language", pattern="^(auto|de|uz)$"),
):
    try:
        length = int(request.headers.get("content-length", "0"))
    except ValueError:
        raise HTTPException(status_code=400, detail="AUDIO_INVALID_LENGTH") from None
    if length > voice.MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="AUDIO_TOO_LARGE")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > voice.MAX_AUDIO_BYTES:
            raise HTTPException(status_code=413, detail="AUDIO_TOO_LARGE")
        data.extend(chunk)
    if not data:
        raise HTTPException(status_code=422, detail="VOICE_NOT_UNDERSTOOD")
    result = await run_in_threadpool(
        voice.transcribe, user_id, bytes(data), request.headers.get("content-type"), language
    )
    return result


@app.post("/internal/speak", dependencies=[Depends(_authorize)])
def speak(payload: SpeakIn):
    data, mime = voice.speak(payload.user_id, payload.text, payload.language)
    return Response(
        content=data,
        media_type=mime,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.services.ai_teacher.voice_worker:app",
        host="127.0.0.1",
        port=8765,
        workers=1,
        access_log=False,
    )
