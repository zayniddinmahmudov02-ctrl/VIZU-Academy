"""Kreuzwortraetsel - Deutschland Reise API.

Student routes (/games/crossword): `get_current_user`; the caller is always the token's user. Bodies never carry a user id, score or "correct" flag (extra fields are
rejected): the client sends the letters it typed, the server verifies them, scores them and decides what is unlocked. Answer letters are never sent except for a
revealed hint and, after completion, the room's word list. Asset routes (/games/crossword/assets/...) are public but only serve files that a room / track / word row
references (random names), with a long cache time.

Admin routes (/admin/games/crossword): read = require_admin_panel_access, content and audio changes = require_content_editor, global settings = require_super_admin."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor, require_super_admin
from app.db.session import get_db
from app.models.crossword import CrosswordAudioTrack, CrosswordRoom, CrosswordWord
from app.models.user import User
from app.services.games.crossword import admin, assets, config, play, settings_store

router = APIRouter(prefix="/games/crossword", tags=["Games · Crossword"])
admin_router = APIRouter(prefix="/admin/games/crossword", tags=["Admin Games · Crossword"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CheckIn(_In):
    cells: dict[str, str] = Field(max_length=config.ATTEMPT_MAX_CELLS)


class HintIn(_In):
    row: int = Field(ge=0, le=40)
    col: int = Field(ge=0, le=40)


# ── student ──────────────────────────────────────────────────────────────────


@router.get("/home")
def home(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings_store.throttle(user.id, "read")
    return play.home(db, user)


@router.get("/rooms/{number}")
def room(number: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings_store.throttle(user.id, "read")
    return play.room_detail(db, user, number)


@router.post("/rooms/{number}/start")
def start_room(number: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Begin the room (or resume the running attempt): the puzzle without letters plus the verified cells of the attempt."""
    return play.start(db, user, number)


@router.post("/rooms/{number}/restart")
def restart_room(number: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Abandon the running attempt and start a clean one (the "reset" button after the student confirmed it)."""
    return play.start(db, user, number, restart=True)


@router.get("/rooms/{number}/review")
def review_room(number: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return play.review(db, user, number)


@router.post("/attempts/{attempt_id}/check")
def check(attempt_id: UUID, data: CheckIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return play.check(db, user, attempt_id, data.cells)


@router.post("/attempts/{attempt_id}/hint")
def hint(attempt_id: UUID, data: HintIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return play.hint(db, user, attempt_id, data.row, data.col)


@router.get("/assets/background/{name}")
def background_asset(name: str, db: Session = Depends(get_db)):
    if not db.scalar(select(CrosswordRoom.id).where(CrosswordRoom.background_key == f"upload:{name}")):
        raise HTTPException(404, "NOT_FOUND")
    return assets.background_response(name)


@router.get("/assets/music/{name}")
def music_asset(name: str, db: Session = Depends(get_db)) -> FileResponse:
    if not db.scalar(select(CrosswordAudioTrack.id).where(CrosswordAudioTrack.storage_name == name, CrosswordAudioTrack.is_active.is_(True))):
        raise HTTPException(404, "NOT_FOUND")
    return assets.serve_audio(assets.audio_path(assets.MUSIC_ROOT, name))


@router.get("/assets/word/{name}")
def word_asset(name: str, db: Session = Depends(get_db)) -> FileResponse:
    if not db.scalar(select(CrosswordWord.id).where(CrosswordWord.audio_name == name)):
        raise HTTPException(404, "NOT_FOUND")
    return assets.serve_audio(assets.audio_path(assets.WORD_AUDIO_ROOT, name))


# ── admin ────────────────────────────────────────────────────────────────────


class SettingsIn(_In):
    values: dict[str, int | bool | str] = Field(min_length=1, max_length=len(config.SETTINGS))


class RoomIn(_In):
    number: int = Field(ge=1, le=99)
    part: int = Field(1, ge=1, le=9)  # the journey the room belongs to (config.PARTS); fixed after creation
    city: str = Field(min_length=1, max_length=60)
    title: str | None = Field(None, max_length=80)
    slug: str | None = Field(None, max_length=40)
    theme: str | None = Field(None, max_length=80)
    intro_de: str | None = Field(None, max_length=1000)
    intro_uz: str | None = Field(None, max_length=1000)
    background_key: str | None = Field(None, max_length=80)
    unlock_after: int | None = Field(None, ge=1, le=99)


class RoomPatchIn(_In):
    number: int | None = Field(None, ge=1, le=99)
    city: str | None = Field(None, min_length=1, max_length=60)
    title: str | None = Field(None, min_length=1, max_length=80)
    theme: str | None = Field(None, max_length=80)
    intro_de: str | None = Field(None, max_length=1000)
    intro_uz: str | None = Field(None, max_length=1000)
    background_key: str | None = Field(None, max_length=80)
    unlock_after: int | None = Field(None, ge=1, le=99)
    music_track_id: UUID | None = None
    is_enabled: bool | None = None


class WordIn(_In):
    german: str = Field(min_length=2, max_length=40)
    uz: str = Field(min_length=1, max_length=120)
    level: str | None = Field(None, pattern="^A[12]$")  # default: the level of the room's part
    kind: str = Field("noun", pattern="^(noun|verb|adjective|phrase|adverb)$")
    clue_type: str = Field("definition", pattern="^(definition|gap)$")
    clue: str | None = Field(None, max_length=300)
    gap_sentence: str | None = Field(None, max_length=300)
    example_de: str | None = Field(None, max_length=300)
    example_uz: str | None = Field(None, max_length=300)
    hint: str | None = Field(None, max_length=200)
    is_active: bool = True


class WordPatchIn(_In):
    german: str | None = Field(None, min_length=2, max_length=40)
    uz: str | None = Field(None, min_length=1, max_length=120)
    kind: str | None = Field(None, pattern="^(noun|verb|adjective|phrase|adverb)$")
    clue_type: str | None = Field(None, pattern="^(definition|gap)$")
    clue: str | None = Field(None, max_length=300)
    gap_sentence: str | None = Field(None, max_length=300)
    example_de: str | None = Field(None, max_length=300)
    example_uz: str | None = Field(None, max_length=300)
    hint: str | None = Field(None, max_length=200)
    is_active: bool | None = None


class TrackPatchIn(_In):
    title: str | None = Field(None, min_length=1, max_length=120)
    description: str | None = Field(None, max_length=300)
    is_active: bool | None = None
    is_default: bool | None = None
    sort_order: int | None = Field(None, ge=0, le=1000)


class AssignAllIn(_In):
    track_id: UUID | None = None


@admin_router.get("/overview")
def admin_overview(db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.overview(db)


@admin_router.put("/settings")
def admin_update_settings(data: SettingsIn, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    return {"items": settings_store.update(db, user, data.values)}


@admin_router.post("/rooms")
def admin_create_room(data: RoomIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.create_room(db, user, data.model_dump(exclude_unset=True))


@admin_router.get("/rooms/{room_id}")
def admin_room(room_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.room_detail(db, room_id)


@admin_router.patch("/rooms/{room_id}")
def admin_patch_room(room_id: UUID, data: RoomPatchIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.patch_room(db, user, room_id, data.model_dump(exclude_unset=True))


@admin_router.delete("/rooms/{room_id}")
def admin_delete_room(room_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.delete_room(db, user, room_id)


@admin_router.post("/rooms/{room_id}/layout")
def admin_regenerate_layout(room_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.regenerate_layout(db, user, room_id)


@admin_router.post("/rooms/{room_id}/publish")
def admin_publish(room_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.publish(db, user, room_id)


@admin_router.post("/rooms/{room_id}/unpublish")
def admin_unpublish(room_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.unpublish(db, user, room_id)


@admin_router.post("/rooms/{room_id}/background")
async def admin_background(room_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    data = await file.read(assets.media.MAX_UPLOAD_BYTES + 1)
    return await admin.upload_background(db, user, room_id, data, file.filename, file.content_type)


@admin_router.post("/rooms/{room_id}/words")
def admin_add_word(room_id: UUID, data: WordIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.add_word(db, user, room_id, data.model_dump())


@admin_router.patch("/words/{word_id}")
def admin_patch_word(word_id: UUID, data: WordPatchIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.patch_word(db, user, word_id, data.model_dump(exclude_unset=True))


@admin_router.delete("/words/{word_id}")
def admin_delete_word(word_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.delete_word(db, user, word_id)


@admin_router.post("/words/{word_id}/audio")
async def admin_word_audio(word_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    data = await file.read(30 * 1024 * 1024 + 1)
    return await admin.upload_word_audio(db, user, word_id, data, file.filename, file.content_type)


@admin_router.delete("/words/{word_id}/audio")
def admin_delete_word_audio(word_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.delete_word_audio(db, user, word_id)


@admin_router.get("/tracks")
def admin_tracks(db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.list_tracks(db)


@admin_router.post("/tracks")
async def admin_upload_track(file: UploadFile = File(...), title: str = Form(..., min_length=1, max_length=120), description: str | None = Form(None, max_length=300),
                             db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    data = await file.read(30 * 1024 * 1024 + 1)
    return await admin.upload_track(db, user, data, file.filename, file.content_type, title, description)


@admin_router.put("/tracks/{track_id}/file")
async def admin_replace_track(track_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    data = await file.read(30 * 1024 * 1024 + 1)
    return await admin.replace_track_file(db, user, track_id, data, file.filename, file.content_type)


@admin_router.patch("/tracks/{track_id}")
def admin_patch_track(track_id: UUID, data: TrackPatchIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.patch_track(db, user, track_id, data.model_dump(exclude_unset=True))


@admin_router.delete("/tracks/{track_id}")
def admin_delete_track(track_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.delete_track(db, user, track_id)


@admin_router.post("/tracks/assign-all")
def admin_assign_all(data: AssignAllIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.assign_track_to_all(db, user, data.track_id)
