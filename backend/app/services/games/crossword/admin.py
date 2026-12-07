"""Admin side of Kreuzwortraetsel: rooms, vocabulary, crossword layout, publishing, backgrounds and music.

Rules:
* Reading needs the admin panel (router dependency), every write needs a content editor, global settings a Super Admin; each write adds an audit log entry.
* A word change rebuilds the room's grid. A PUBLISHED room must stay publishable: a change that would make it invalid (not the part's word count - 6 for part 1, 7 for part 2 -, a missing clue ...) is refused
  with 409 ROOM_WOULD_BE_INVALID - unpublish first, edit, publish again. A draft may be incomplete.
* `answer` is never typed by the admin: it is derived from the German spelling (upper case, ß -> SS, umlauts stay), so the grid and the display spelling cannot drift.
* A room with learner history (attempts / progress) cannot be deleted - unpublish it instead."""

import json
import re
import unicodedata
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.crossword import CrosswordAttempt, CrosswordAudioTrack, CrosswordProgress, CrosswordRoom, CrosswordWord
from app.services.games.crossword import assets, config, play, puzzle, settings_store
from app.services.games.crossword import layout as L


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _audit(db: Session, actor, action: str, **details) -> None:
    db.add(AuditLog(actor_id=str(actor.id), action=f"crossword_{action}", details=json.dumps(details, ensure_ascii=False, default=str)[:900]))


def _slug(text: str) -> str:
    base = unicodedata.normalize("NFKD", text.replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("Ä", "ae").replace("Ö", "oe").replace("Ü", "ue"))
    return re.sub(r"[^a-z0-9]+", "-", base.encode("ascii", "ignore").decode().lower()).strip("-")[:40]


# ── views ────────────────────────────────────────────────────────────────────


def _room_row(db: Session, room: CrosswordRoom, check: dict | None = None) -> dict:
    words = puzzle.all_words(db, room.id)
    check = check or puzzle.validate_room(db, room)
    return {"id": str(room.id), "number": room.number, "part": room.part, "words_needed": config.words_for(room), "slug": room.slug, "city": room.city, "title": room.title, "theme": room.theme, "intro_de": room.intro_de,
            "intro_uz": room.intro_uz, "background_key": room.background_key, "background": play.background_url(room), "music_track_id": str(room.music_track_id) if room.music_track_id else None,
            "unlock_after": room.unlock_after, "status": room.status, "is_enabled": room.is_enabled, "published_at": room.published_at.isoformat() if room.published_at else None,
            "words_active": sum(1 for w in words if w.is_active), "words_total": len(words), "errors": check["errors"], "warnings": check["warnings"],
            "publishable": not check["errors"]}


def _word_row(w: CrosswordWord) -> dict:
    return {"id": str(w.id), "room_id": str(w.room_id), "position": w.position, "answer": w.answer, "german": w.display, "uz": w.uz, "level": w.level, "kind": w.kind,
            "clue_type": w.clue_type, "clue": w.clue, "gap_sentence": w.gap_sentence, "example_de": w.example_de, "example_uz": w.example_uz, "hint": w.hint,
            "audio": f"{play.API}/assets/word/{w.audio_name}" if w.audio_name else None, "is_active": w.is_active}


def _track_row(t: CrosswordAudioTrack) -> dict:
    return {"id": str(t.id), "title": t.title, "description": t.description, "ext": t.ext, "mime": t.mime, "size_bytes": t.size_bytes, "is_active": t.is_active,
            "is_default": t.is_default, "sort_order": t.sort_order, "url": f"{play.API}/assets/music/{t.storage_name}", "created_at": t.created_at.isoformat() if t.created_at else None}


def overview(db: Session) -> dict:
    rooms = list(db.execute(select(CrosswordRoom).order_by(CrosswordRoom.number)).scalars())
    players = db.scalar(select(func.count(func.distinct(CrosswordProgress.user_id)))) or 0
    done = db.scalar(select(func.count()).select_from(CrosswordProgress).where(CrosswordProgress.status == "completed")) or 0
    tracks = db.scalar(select(func.count()).select_from(CrosswordAudioTrack)) or 0
    return {"rooms": [_room_row(db, r) for r in rooms], "players": players, "room_completions": done, "tracks": tracks, "settings": settings_store.describe(db),
            "scenes": list(config.BUILTIN_SCENES), "limits": {"words_per_room": config.WORDS_PER_ROOM, "max_rooms": config.MAX_ROOMS},
            "parts": [{"part": k, "country": v["country"], "level": v["level"], "words_per_room": v["words"]} for k, v in config.PARTS.items()]}


def _get_room(db: Session, room_id) -> CrosswordRoom:
    room = db.get(CrosswordRoom, room_id)
    if room is None:
        raise _err(404, "ROOM_NOT_FOUND")
    return room


def room_detail(db: Session, room_id) -> dict:
    """Full room for the editor / preview, WITH the answers and the grid letters (staff only)."""
    room = _get_room(db, room_id)
    words = puzzle.all_words(db, room.id)
    active = [w for w in words if w.is_active]
    check = puzzle.validate_room(db, room)
    grid = None
    if len(active) >= 2:
        try:
            layout = puzzle.ensure_layout(db, room)
            db.commit()
            letters = puzzle.answer_cells(layout, active)
            grid = {"rows": layout["rows"], "cols": layout["cols"], "components": layout.get("components", 1),
                    "cells": [{"row": r, "col": c, "letter": ch} for (r, c), ch in sorted(letters.items())],
                    "entries": [{"id": e["word_id"], "number": e["number"], "dir": e["dir"], "row": e["row"], "col": e["col"], "length": e["length"]} for e in layout["entries"]]}
        except HTTPException:
            db.rollback()
    return {"room": _room_row(db, room, check), "words": [_word_row(w) for w in words], "grid": grid}


# ── rooms ────────────────────────────────────────────────────────────────────


def _ensure_publishable_if_published(db: Session, room: CrosswordRoom) -> None:
    if room.status != "published":
        return
    check = puzzle.validate_room(db, room)
    if check["errors"]:
        db.rollback()
        raise _err(409, "ROOM_WOULD_BE_INVALID: " + ", ".join(check["errors"]))


def create_room(db: Session, actor, data: dict) -> dict:
    if (db.scalar(select(func.count()).select_from(CrosswordRoom)) or 0) >= config.MAX_ROOMS:
        raise _err(409, "ROOM_LIMIT")
    if db.scalar(select(CrosswordRoom.id).where(CrosswordRoom.number == data["number"])):
        raise _err(409, "ROOM_NUMBER_TAKEN")
    slug = _slug(data.get("slug") or data["city"])
    if not slug:
        raise _err(422, "ROOM_SLUG_INVALID")
    if db.scalar(select(CrosswordRoom.id).where(CrosswordRoom.slug == slug)):
        raise _err(409, "ROOM_SLUG_TAKEN")
    part = data.get("part") or 1
    if part not in config.PARTS:
        raise _err(422, "PART_INVALID")
    room = CrosswordRoom(number=data["number"], part=part, slug=slug, city=data["city"].strip(), title=(data.get("title") or data["city"]).strip(), theme=data.get("theme"),
                         intro_de=data.get("intro_de"), intro_uz=data.get("intro_uz"), background_key=data.get("background_key"),
                         unlock_after=data.get("unlock_after", data["number"] - 1 if data["number"] > 1 else None), status="draft", is_enabled=True)
    _check_background_key(room.background_key)
    db.add(room)
    db.flush()
    _audit(db, actor, "room_create", room=slug, number=room.number)
    db.commit()
    return room_detail(db, room.id)


def _check_background_key(key: str | None) -> None:
    if key is None or key == "":
        return
    if key.startswith("builtin:") and key[8:] in config.BUILTIN_SCENES:
        return
    if key.startswith("upload:") and (assets.BACKGROUND_ROOT / key[7:]).is_file() and "/" not in key[7:] and "\\" not in key[7:]:
        return
    raise _err(422, "BACKGROUND_INVALID")


def patch_room(db: Session, actor, room_id, data: dict) -> dict:
    room = _get_room(db, room_id)
    if "part" in data and data["part"] != room.part:
        raise _err(422, "PART_LOCKED")  # a room never moves to another country: its words, level and progress belong to the part
    if "number" in data and data["number"] != room.number:
        if db.scalar(select(CrosswordRoom.id).where(CrosswordRoom.number == data["number"], CrosswordRoom.id != room.id)):
            raise _err(409, "ROOM_NUMBER_TAKEN")
    if "music_track_id" in data and data["music_track_id"] is not None and db.get(CrosswordAudioTrack, data["music_track_id"]) is None:
        raise _err(422, "TRACK_NOT_FOUND")
    if "background_key" in data:
        _check_background_key(data["background_key"])
    if data.get("unlock_after") is not None and data["unlock_after"] == data.get("number", room.number):
        raise _err(422, "UNLOCK_SELF")
    old_background = puzzle.background_file(room)
    for key, value in data.items():
        setattr(room, key, value.strip() if isinstance(value, str) else value)
    _ensure_publishable_if_published(db, room)
    _audit(db, actor, "room_update", room=room.slug, fields=sorted(data))
    db.commit()
    if "background_key" in data and old_background is not None and puzzle.background_file(room) != old_background:
        assets.delete_file(assets.BACKGROUND_ROOT, old_background.name)
    return room_detail(db, room.id)


def delete_room(db: Session, actor, room_id) -> dict:
    room = _get_room(db, room_id)
    history = (db.scalar(select(func.count()).select_from(CrosswordAttempt).where(CrosswordAttempt.room_id == room.id)) or 0) + \
              (db.scalar(select(func.count()).select_from(CrosswordProgress).where(CrosswordProgress.room_id == room.id)) or 0)
    if history:
        raise _err(409, "ROOM_HAS_HISTORY")
    words = puzzle.all_words(db, room.id)
    background = puzzle.background_file(room)
    _audit(db, actor, "room_delete", room=room.slug, number=room.number)
    db.delete(room)
    db.commit()
    if background is not None:
        assets.delete_file(assets.BACKGROUND_ROOT, background.name)
    for w in words:
        assets.delete_file(assets.WORD_AUDIO_ROOT, w.audio_name)
    return {"deleted": True}


def regenerate_layout(db: Session, actor, room_id) -> dict:
    room = _get_room(db, room_id)
    words = puzzle.active_words(db, room.id)
    if len(words) < 2:
        raise _err(409, "LAYOUT_TOO_FEW_WORDS")
    try:
        room.layout = L.build(puzzle.pairs(words))
    except L.LayoutError as exc:
        raise _err(409, str(exc)) from None
    _audit(db, actor, "layout_regenerate", room=room.slug)
    db.commit()
    return room_detail(db, room.id)


def publish(db: Session, actor, room_id) -> dict:
    room = _get_room(db, room_id)
    check = puzzle.validate_room(db, room)
    if check["errors"]:
        raise _err(409, "ROOM_NOT_PUBLISHABLE: " + ", ".join(check["errors"]))
    puzzle.rebuild_layout(db, room)
    room.status, room.published_at = "published", datetime.now(timezone.utc)
    _audit(db, actor, "room_publish", room=room.slug)
    db.commit()
    return room_detail(db, room.id)


def unpublish(db: Session, actor, room_id) -> dict:
    room = _get_room(db, room_id)
    room.status = "draft"
    db.execute(update(CrosswordAttempt).where(CrosswordAttempt.room_id == room.id, CrosswordAttempt.status == "active").values(status="abandoned"))
    _audit(db, actor, "room_unpublish", room=room.slug)
    db.commit()
    return room_detail(db, room.id)


async def upload_background(db: Session, actor, room_id, data: bytes, filename: str | None, content_type: str | None) -> dict:
    room = _get_room(db, room_id)
    name = assets.store_background(data, filename, content_type)
    old = puzzle.background_file(room)
    room.background_key = f"upload:{name}"
    _audit(db, actor, "background_upload", room=room.slug)
    db.commit()
    if old is not None:
        assets.delete_file(assets.BACKGROUND_ROOT, old.name)
    return room_detail(db, room.id)


# ── words ────────────────────────────────────────────────────────────────────


def _word_values(data: dict) -> dict:
    out = dict(data)
    if "german" in out:
        german = (out.pop("german") or "").strip()
        answer = L.normalize_answer(german)
        if len(answer) < 2 or len(answer) > 20:
            raise _err(422, "WORD_INVALID")
        out["display"], out["answer"] = german, answer
    for key in ("uz", "clue", "gap_sentence", "example_de", "example_uz", "hint"):
        if isinstance(out.get(key), str):
            out[key] = out[key].strip() or None if key not in ("uz",) else out[key].strip()
    if out.get("clue_type") == "gap" and "gap_sentence" in out and out["gap_sentence"] and "___" not in out["gap_sentence"]:
        raise _err(422, "GAP_SENTENCE_NEEDS_BLANK")
    return out


def _after_word_change(db: Session, room: CrosswordRoom) -> None:
    puzzle.rebuild_layout(db, room)
    db.flush()
    _ensure_publishable_if_published(db, room)


def add_word(db: Session, actor, room_id, data: dict) -> dict:
    room = _get_room(db, room_id)
    values = _word_values(data)
    values["level"] = values.get("level") or config.part_info(room.part)["level"]
    existing = puzzle.all_words(db, room.id)
    if len(existing) >= 12:
        raise _err(409, "WORD_LIMIT")
    position = max((w.position for w in existing), default=0) + 1
    word = CrosswordWord(room_id=room.id, position=position, **values)
    db.add(word)
    db.flush()
    _after_word_change(db, room)
    _audit(db, actor, "word_add", room=room.slug, word=word.answer)
    db.commit()
    return room_detail(db, room.id)


def patch_word(db: Session, actor, word_id, data: dict) -> dict:
    word = db.get(CrosswordWord, word_id)
    if word is None:
        raise _err(404, "WORD_NOT_FOUND")
    room = _get_room(db, word.room_id)
    for key, value in _word_values(data).items():
        setattr(word, key, value)
    db.flush()
    _after_word_change(db, room)
    _audit(db, actor, "word_update", room=room.slug, word=word.answer, fields=sorted(data))
    db.commit()
    return room_detail(db, room.id)


def delete_word(db: Session, actor, word_id) -> dict:
    word = db.get(CrosswordWord, word_id)
    if word is None:
        raise _err(404, "WORD_NOT_FOUND")
    room = _get_room(db, word.room_id)
    audio = word.audio_name
    answer = word.answer
    db.delete(word)
    db.flush()
    _after_word_change(db, room)
    _audit(db, actor, "word_delete", room=room.slug, word=answer)
    db.commit()
    assets.delete_file(assets.WORD_AUDIO_ROOT, audio)
    return room_detail(db, room.id)


async def upload_word_audio(db: Session, actor, word_id, data: bytes, filename: str | None, content_type: str | None) -> dict:
    word = db.get(CrosswordWord, word_id)
    if word is None:
        raise _err(404, "WORD_NOT_FOUND")
    ext, _ = assets.check_audio(data, filename, content_type, settings_store.get_all(db)["max_audio_mb"] * 1024 * 1024)
    old = word.audio_name
    word.audio_name = assets.store_audio(assets.WORD_AUDIO_ROOT, data, ext)
    _audit(db, actor, "word_audio_upload", word=word.answer)
    db.commit()
    assets.delete_file(assets.WORD_AUDIO_ROOT, old)
    return room_detail(db, word.room_id)


def delete_word_audio(db: Session, actor, word_id) -> dict:
    word = db.get(CrosswordWord, word_id)
    if word is None:
        raise _err(404, "WORD_NOT_FOUND")
    old, word.audio_name = word.audio_name, None
    _audit(db, actor, "word_audio_delete", word=word.answer)
    db.commit()
    assets.delete_file(assets.WORD_AUDIO_ROOT, old)
    return room_detail(db, word.room_id)


# ── music ────────────────────────────────────────────────────────────────────


def list_tracks(db: Session) -> dict:
    tracks = list(db.execute(select(CrosswordAudioTrack).order_by(CrosswordAudioTrack.sort_order, CrosswordAudioTrack.created_at)).scalars())
    usage = dict(db.execute(select(CrosswordRoom.music_track_id, func.count()).where(CrosswordRoom.music_track_id.is_not(None)).group_by(CrosswordRoom.music_track_id)).all())
    return {"items": [{**_track_row(t), "rooms_using": usage.get(t.id, 0)} for t in tracks], "max_mb": settings_store.get_all(db)["max_audio_mb"]}


async def upload_track(db: Session, actor, data: bytes, filename: str | None, content_type: str | None, title: str, description: str | None) -> dict:
    ext, mime = assets.check_audio(data, filename, content_type, settings_store.get_all(db)["max_audio_mb"] * 1024 * 1024)
    name = assets.store_audio(assets.MUSIC_ROOT, data, ext)
    first = (db.scalar(select(func.count()).select_from(CrosswordAudioTrack)) or 0) == 0
    track = CrosswordAudioTrack(title=title.strip(), description=(description or "").strip() or None, storage_name=name, ext=ext, mime=mime, size_bytes=len(data),
                                is_active=True, is_default=first, sort_order=int(db.scalar(select(func.coalesce(func.max(CrosswordAudioTrack.sort_order), 0))) or 0) + 1,
                                created_by=actor.id)
    db.add(track)
    _audit(db, actor, "track_upload", title=track.title, size=len(data))
    db.commit()
    return list_tracks(db)


async def replace_track_file(db: Session, actor, track_id, data: bytes, filename: str | None, content_type: str | None) -> dict:
    track = _get_track(db, track_id)
    ext, mime = assets.check_audio(data, filename, content_type, settings_store.get_all(db)["max_audio_mb"] * 1024 * 1024)
    old = track.storage_name
    track.storage_name, track.ext, track.mime, track.size_bytes = assets.store_audio(assets.MUSIC_ROOT, data, ext), ext, mime, len(data)
    _audit(db, actor, "track_replace", title=track.title)
    db.commit()
    assets.delete_file(assets.MUSIC_ROOT, old)
    return list_tracks(db)


def _get_track(db: Session, track_id) -> CrosswordAudioTrack:
    track = db.get(CrosswordAudioTrack, track_id)
    if track is None:
        raise _err(404, "TRACK_NOT_FOUND")
    return track


def patch_track(db: Session, actor, track_id, data: dict) -> dict:
    track = _get_track(db, track_id)
    if data.get("is_default"):
        db.execute(update(CrosswordAudioTrack).where(CrosswordAudioTrack.id != track.id).values(is_default=False))
        data["is_active"] = True  # the default track must play
    for key, value in data.items():
        setattr(track, key, value.strip() if isinstance(value, str) else value)
    if data.get("is_active") is False:
        track.is_default = False
    _audit(db, actor, "track_update", title=track.title, fields=sorted(data))
    db.commit()
    return list_tracks(db)


def delete_track(db: Session, actor, track_id) -> dict:
    track = _get_track(db, track_id)
    name, title = track.storage_name, track.title
    db.delete(track)  # rooms using it fall back to the default (ON DELETE SET NULL)
    _audit(db, actor, "track_delete", title=title)
    db.commit()
    assets.delete_file(assets.MUSIC_ROOT, name)
    return list_tracks(db)


def assign_track_to_all(db: Session, actor, track_id) -> dict:
    """One track for every room (None clears all room assignments: the default plays again)."""
    if track_id is not None:
        _get_track(db, track_id)
    db.execute(update(CrosswordRoom).values(music_track_id=track_id))
    _audit(db, actor, "track_assign_all", track=str(track_id) if track_id else None)
    db.commit()
    return overview(db)
