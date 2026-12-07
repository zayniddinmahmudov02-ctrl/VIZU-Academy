"""The student side of Kreuzwortraetsel: map, rooms, attempts, server-side answer checks, hints, scoring and unlocking.

Rules (all decided on the server):
* Rooms: only published + enabled rooms exist for students. Room n opens when the room it names (`unlock_after`, default n-1) is completed
  (mode "sequential"); a disabled / unpublished prerequisite is skipped along its own chain; mode "open" opens every published room.
* An attempt holds what the server verified (`state`): correct cells, hint cells, credited words, wrong guesses. The client sends letters, the server compares them with the
  answers (Ä Ö Ü ß and lower case count as A O U S / upper case) and answers per cell; the answer letters are never in a response except for a revealed hint or a completed room.
* Score = letters verified (hint cells give none) x points_letter + completed words x points_word + the crossword bonus - hints x penalty, never below 0,
  recomputed from the state on every call, so repeating a request can never add points.
* Completion is recorded once per attempt; a replay is a new attempt. The student's total counts each room's BEST score only (no farming), the completion bonus is
  part of that best score and is paid once per room by construction.
* A start finds an active attempt and resumes it; when the room's words changed since (layout hash differs) the old attempt is abandoned and a fresh one starts."""

import copy
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.crossword import CrosswordAttempt, CrosswordAudioTrack, CrosswordProgress, CrosswordRoom, CrosswordWord
from app.services.games.crossword import config, puzzle, settings_store
from app.services.games.crossword import layout as L

API = "/api/v1/games/crossword"
MAX_CHECKS = 250  # answer checks per attempt (a room has < 100 cells; stops cell-by-cell guessing)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


# ── map / rooms ──────────────────────────────────────────────────────────────


def background_url(room: CrosswordRoom) -> str | None:
    key = room.background_key or ""
    if key.startswith("builtin:"):
        return f"/crossword/scenes/{key[8:]}.svg"
    if key.startswith("upload:"):
        return f"{API}/assets/background/{key[7:]}"
    return None


def _visible_rooms(db: Session) -> list[CrosswordRoom]:
    return list(db.execute(select(CrosswordRoom).where(CrosswordRoom.status == "published", CrosswordRoom.is_enabled.is_(True)).order_by(CrosswordRoom.number)).scalars())


def _progress_map(db: Session, user_id) -> dict:
    return {p.room_id: p for p in db.execute(select(CrosswordProgress).where(CrosswordProgress.user_id == user_id)).scalars()}


def _prerequisite(room: CrosswordRoom, by_number: dict[int, CrosswordRoom], all_by_number: dict[int, CrosswordRoom]) -> CrosswordRoom | None:
    """The room that must be completed first: the named one, or - when that room is not available - the next one along its own chain."""
    number, guard = room.unlock_after, 0
    while number is not None and guard < 100:
        found = by_number.get(number)
        if found is not None:
            return found
        previous = all_by_number.get(number)
        number = previous.unlock_after if previous is not None else None
        guard += 1
    return None


def room_states(db: Session, user, settings: dict | None = None) -> list[dict]:
    settings = settings or settings_store.get_all(db)
    rooms = _visible_rooms(db)
    everything = {r.number: r for r in db.execute(select(CrosswordRoom)).scalars()}
    by_number = {r.number: r for r in rooms}
    progress = _progress_map(db, user.id)
    out, current_taken, seen = [], set(), {}  # one "current" room per part (each journey has its own next stop); `index` = position inside the part
    for room in rooms:
        seen[room.part] = seen.get(room.part, 0) + 1
        pg = progress.get(room.id)
        completed = bool(pg and pg.status == "completed")
        pre = None if settings["unlock_mode"] == "open" else _prerequisite(room, by_number, everything)
        unlocked = pre is None or bool(progress.get(pre.id) and progress[pre.id].status == "completed")
        if completed:
            state = "completed"
        elif not unlocked:
            state = "locked"
        elif room.part not in current_taken:
            state = "current"
            current_taken.add(room.part)
        else:
            state = "available"
        out.append({"number": room.number, "slug": room.slug, "part": room.part, "index": seen[room.part], "level": config.part_info(room.part)["level"], "city": room.city, "title": room.title,
                    "theme": room.theme, "state": state, "background": background_url(room), "words_total": config.words_for(room),
                    "best_score": pg.best_score if pg else 0, "completions": pg.completions if pg else 0,
                    "unlock_after": {"number": pre.number, "city": pre.city} if pre is not None and not unlocked else None})
    for card in out:
        card["part_total"] = seen[card["part"]]
    return out


def public_settings(settings: dict) -> dict:
    return {k: settings[k] for k in ("title", "subtitle", "enabled", "points_letter", "points_word", "points_complete", "hint_penalty", "max_hints", "sfx_volume")}


def home(db: Session, user) -> dict:
    settings = settings_store.get_all(db)
    if not settings["enabled"]:
        return {"enabled": False, "settings": public_settings(settings), "rooms": [], "summary": _empty_summary()}
    rooms = room_states(db, user, settings)
    done = [r for r in rooms if r["state"] == "completed"]
    current = next((r for r in rooms if r["state"] == "current"), None)
    summary = {"rooms_total": len(rooms), "rooms_completed": len(done), "total_score": sum(r["best_score"] for r in done),
               "best_score": max((r["best_score"] for r in done), default=0), "completion_percent": round(100 * len(done) / len(rooms)) if rooms else 0,
               "current_room": current["number"] if current else None}
    parts = []
    for number in sorted({r["part"] for r in rooms}):
        mine = [r for r in rooms if r["part"] == number]
        finished = [r for r in mine if r["state"] == "completed"]
        info = config.PARTS.get(number, config.PARTS[1])
        parts.append({"part": number, "country": info["country"], "level": info["level"], "words_per_room": info["words"], "map": info["map"], "rooms_total": len(mine),
                      "rooms_completed": len(finished), "total_score": sum(r["best_score"] for r in finished), "best_score": max((r["best_score"] for r in finished), default=0),
                      "completion_percent": round(100 * len(finished) / len(mine)) if mine else 0,
                      "current_room": next((r["number"] for r in mine if r["state"] == "current"), None)})
    return {"enabled": True, "settings": public_settings(settings), "rooms": rooms, "summary": summary, "parts": parts, "music": music_for(db, None, settings)}


def _empty_summary() -> dict:
    return {"rooms_total": 0, "rooms_completed": 0, "total_score": 0, "best_score": 0, "completion_percent": 0, "current_room": None}


def music_for(db: Session, room: CrosswordRoom | None, settings: dict) -> dict:
    """The playlist for the map or a room: the room's own track, else the default track (mode single) or every active track (order / random)."""
    tracks = list(db.execute(select(CrosswordAudioTrack).where(CrosswordAudioTrack.is_active.is_(True)).order_by(CrosswordAudioTrack.sort_order, CrosswordAudioTrack.created_at)).scalars())
    chosen: list[CrosswordAudioTrack] = []
    own = next((t for t in tracks if room is not None and t.id == room.music_track_id), None)
    if own is not None:
        chosen = [own]
    elif settings["music_mode"] == "single":
        default = next((t for t in tracks if t.is_default), None)
        chosen = [default] if default else []
    else:
        chosen = tracks
    return {"tracks": [{"id": str(t.id), "title": t.title, "url": f"{API}/assets/music/{t.storage_name}"} for t in chosen], "volume": settings["music_volume"],
            "loop": settings["music_loop"], "mode": "order" if own is not None else settings["music_mode"], "continue_between_rooms": settings["music_continue"]}


def _room_for_student(db: Session, user, number: int, lock: bool = False) -> tuple[CrosswordRoom, dict]:
    settings = settings_store.get_all(db)
    if not settings["enabled"]:
        raise _err(403, "GAME_DISABLED")
    room = db.execute(select(CrosswordRoom).where(CrosswordRoom.number == number, CrosswordRoom.status == "published", CrosswordRoom.is_enabled.is_(True))).scalar_one_or_none()
    if room is None:
        raise _err(404, "ROOM_NOT_FOUND")
    state = next((r for r in room_states(db, user, settings) if r["number"] == number), None)
    if state is None or state["state"] == "locked":
        raise _err(403, "ROOM_LOCKED")
    return room, settings


def room_detail(db: Session, user, number: int) -> dict:
    room, settings = _room_for_student(db, user, number)
    state = next(r for r in room_states(db, user, settings) if r["number"] == number)
    return {"room": {**state, "intro_de": room.intro_de, "intro_uz": room.intro_uz}, "settings": public_settings(settings), "music": music_for(db, room, settings)}


# ── attempts ─────────────────────────────────────────────────────────────────


def _entry_cells_by_id(layout: dict) -> dict[str, list[str]]:
    return {e["word_id"]: [f"{r},{c}" for r, c in L.entry_cells(e)] for e in layout["entries"]}


def _score(state: dict, settings: dict, hints_used: int, completed: bool) -> int:
    hinted = set(state.get("hinted", []))
    letters = sum(1 for k in state.get("cells", {}) if k not in hinted)
    total = letters * settings["points_letter"] + len(state.get("words", [])) * settings["points_word"] + (settings["points_complete"] if completed else 0)
    return max(0, total - hints_used * settings["hint_penalty"])


def _attempt_view(attempt: CrosswordAttempt, settings: dict) -> dict:
    state = attempt.state or {}
    return {"id": str(attempt.id), "score": attempt.score, "mistakes": attempt.mistakes, "hints_used": attempt.hints_used,
            "hints_left": max(0, settings["max_hints"] - attempt.hints_used), "solved": dict(state.get("cells", {})), "hinted": list(state.get("hinted", [])), "solved_words": list(state.get("words", [])),
            "started_at": attempt.started_at.isoformat(), "status": attempt.status}


def _progress_row(db: Session, user_id, room_id) -> CrosswordProgress:
    row = db.execute(select(CrosswordProgress).where(CrosswordProgress.user_id == user_id, CrosswordProgress.room_id == room_id).with_for_update()).scalar_one_or_none()
    if row is None:
        try:
            with db.begin_nested():
                db.add(CrosswordProgress(user_id=user_id, room_id=room_id, status="in_progress", best_score=0, completions=0, attempts=0))
        except IntegrityError:
            pass
        row = db.execute(select(CrosswordProgress).where(CrosswordProgress.user_id == user_id, CrosswordProgress.room_id == room_id).with_for_update()).scalar_one()
    return row


def _puzzle_payload(db: Session, room: CrosswordRoom, layout: dict, words: list[CrosswordWord]) -> dict:
    clues = {str(w.id): {"clue": puzzle.clue_text(w), "clue_type": w.clue_type} for w in words}
    data = L.public_layout(layout, clues)
    hints = {str(w.id): (w.hint or "").strip() for w in words}
    for entry in data["entries"]:
        entry["hint"] = hints.get(entry["id"]) or None
    return data


def start(db: Session, user, number: int, restart: bool = False) -> dict:
    settings_store.throttle(user.id, "start")
    room, settings = _room_for_student(db, user, number)
    layout = puzzle.ensure_layout(db, room)
    words = puzzle.active_words(db, room.id)
    progress = _progress_row(db, user.id, room.id)
    active = db.execute(select(CrosswordAttempt).where(CrosswordAttempt.user_id == user.id, CrosswordAttempt.room_id == room.id, CrosswordAttempt.status == "active").with_for_update()).scalar_one_or_none()
    if active is not None and (restart or active.layout_hash != layout["hash"]):
        active.status = "abandoned"
        db.flush()
        active = None
    if active is None:
        active = CrosswordAttempt(user_id=user.id, room_id=room.id, status="active", layout_hash=layout["hash"], state={"cells": {}, "hinted": [], "words": [], "wrong": [], "checks": 0},
                                  started_at=_now())
        db.add(active)
        progress.attempts += 1
        try:
            db.flush()
        except IntegrityError:  # a parallel start created the attempt first: use it
            db.rollback()
            return start(db, user, number)
    db.commit()
    db.refresh(active)
    return {"room": room_detail(db, user, number)["room"], "puzzle": _puzzle_payload(db, room, layout, words), "attempt": _attempt_view(active, settings),
            "settings": public_settings(settings), "music": music_for(db, room, settings)}


def _locked_attempt(db: Session, user, attempt_id) -> tuple[CrosswordAttempt, CrosswordRoom, dict, list[CrosswordWord], dict]:
    attempt = db.execute(select(CrosswordAttempt).where(CrosswordAttempt.id == attempt_id).with_for_update()).scalar_one_or_none()
    if attempt is None or attempt.user_id != user.id:
        raise _err(404, "ATTEMPT_NOT_FOUND")  # someone else's attempt looks like a missing one
    if attempt.status != "active":
        raise _err(409, "ATTEMPT_NOT_ACTIVE")
    room = db.get(CrosswordRoom, attempt.room_id)
    settings = settings_store.get_all(db)
    if room is None or room.status != "published" or not room.is_enabled or not settings["enabled"]:
        raise _err(409, "ROOM_UNAVAILABLE")
    layout = puzzle.ensure_layout(db, room)
    if layout["hash"] != attempt.layout_hash:
        raise _err(409, "ATTEMPT_STALE")  # the words changed: the client starts again
    return attempt, room, layout, puzzle.active_words(db, room.id), settings


def _settle(db: Session, user, attempt: CrosswordAttempt, room: CrosswordRoom, layout: dict, words: list[CrosswordWord], settings: dict, state: dict) -> dict:
    """Credit finished words, finish the crossword when every word is done, recompute the score and store state (a fresh object: JSONB changes are only
    detected on assignment). Returns the extra response fields."""
    verified = state["cells"]
    ids_cells = _entry_cells_by_id(layout)
    newly_done = []
    for word_id, keys in ids_cells.items():
        if word_id not in state["words"] and all(k in verified for k in keys):
            state["words"].append(word_id)
            newly_done.append(word_id)
    attempt.state = state
    attempt.correct_words = len(state["words"])
    completed = len(state["words"]) == len(ids_cells)
    attempt.score = _score(state, settings, attempt.hints_used, completed)
    extra: dict = {"completed_words": newly_done, "solved_words": list(state["words"]), "completed": False}
    if completed:
        now = _now()
        attempt.status, attempt.completed_at = "completed", now
        attempt.duration_seconds = max(0, int((now - attempt.started_at).total_seconds()))
        progress = _progress_row(db, user.id, room.id)
        first = progress.completions == 0
        progress.completions += 1
        progress.status = "completed"
        progress.best_score = max(progress.best_score, attempt.score)
        progress.best_seconds = attempt.duration_seconds if progress.best_seconds is None else min(progress.best_seconds, attempt.duration_seconds)
        if progress.first_completed_at is None:
            progress.first_completed_at = now
        db.flush()
        states = room_states(db, user, settings)
        nxt = next((r for r in states if r["number"] > room.number and r["part"] == room.part and r["state"] in ("current", "available")), None)
        if first:  # VIZU Coin: only the first completion of a room can pay (replays never farm); no rule is active by default
            from app.services.coin import hooks as coin_hooks

            coin_hooks.crossword_room_completed(db, user.id, attempt.id, room.number, bool(states) and all(r["state"] == "completed" for r in states))
        extra.update(completed=True, review=review_words(words), best_score=progress.best_score, new_best=attempt.score >= progress.best_score,
                     reward={"first_time": first, "stamp": room.slug, "city": room.city, "points": attempt.score},
                     next_room={"number": nxt["number"], "city": nxt["city"]} if nxt else None)
    return extra


def review_words(words: list[CrosswordWord]) -> list[dict]:
    return [{"id": str(w.id), "german": w.display, "answer": w.answer, "uz": w.uz, "example_de": w.example_de, "example_uz": w.example_uz,
             "audio": f"{API}/assets/word/{w.audio_name}" if w.audio_name else None} for w in words]


def check(db: Session, user, attempt_id, cells: dict[str, str]) -> dict:
    settings_store.throttle(user.id, "check")
    attempt, room, layout, words, settings = _locked_attempt(db, user, attempt_id)
    expected = puzzle.answer_cells(layout, words)
    state = copy.deepcopy(attempt.state)
    if state.get("checks", 0) >= MAX_CHECKS:
        raise _err(429, "TOO_MANY_CHECKS")
    state["checks"] = state.get("checks", 0) + 1
    if len(cells) > config.ATTEMPT_MAX_CELLS:
        raise _err(422, "TOO_MANY_CELLS")
    correct, wrong = [], []
    for key, typed in cells.items():
        try:
            r, c = (int(x) for x in key.split(","))
        except ValueError:
            raise _err(422, "BAD_CELL") from None
        if (r, c) not in expected:
            raise _err(422, "BAD_CELL")
        letter = L.fold_cell(typed)
        if not letter or key in state["cells"]:
            continue
        if letter == L.fold_cell(expected[(r, c)]):
            state["cells"][key] = expected[(r, c)]
            correct.append(key)
        else:
            wrong.append(key)
            token = f"{key}:{letter}"
            if token not in state["wrong"]:
                state["wrong"].append(token)
                attempt.mistakes += 1
    extra = _settle(db, user, attempt, room, layout, words, settings, state)
    db.commit()
    return {"correct": correct, "wrong": wrong, "score": attempt.score, "mistakes": attempt.mistakes, "hints_left": max(0, settings["max_hints"] - attempt.hints_used),
            "solved": dict(state["cells"]), **extra}


def hint(db: Session, user, attempt_id, row: int, col: int) -> dict:
    settings_store.throttle(user.id, "hint")
    attempt, room, layout, words, settings = _locked_attempt(db, user, attempt_id)
    if attempt.hints_used >= settings["max_hints"]:
        raise _err(409, "HINT_LIMIT")
    expected = puzzle.answer_cells(layout, words)
    key = f"{row},{col}"
    if (row, col) not in expected:
        raise _err(422, "BAD_CELL")
    state = copy.deepcopy(attempt.state)
    if key in state["cells"]:
        raise _err(409, "CELL_ALREADY_SOLVED")
    state["cells"][key] = expected[(row, col)]
    state["hinted"].append(key)
    attempt.hints_used += 1
    extra = _settle(db, user, attempt, room, layout, words, settings, state)
    db.commit()
    return {"cell": key, "letter": expected[(row, col)], "score": attempt.score, "hints_left": max(0, settings["max_hints"] - attempt.hints_used),
            "mistakes": attempt.mistakes, "solved": dict(state["cells"]), **extra}


def review(db: Session, user, number: int) -> dict:
    """The room's words with translations and examples - only for a room the student has completed."""
    settings_store.throttle(user.id, "read")
    room, settings = _room_for_student(db, user, number)
    progress = db.execute(select(CrosswordProgress).where(CrosswordProgress.user_id == user.id, CrosswordProgress.room_id == room.id)).scalar_one_or_none()
    if progress is None or progress.status != "completed":
        raise _err(403, "ROOM_NOT_COMPLETED")
    return {"room": {"number": room.number, "city": room.city, "title": room.title}, "words": review_words(puzzle.active_words(db, room.id))}
