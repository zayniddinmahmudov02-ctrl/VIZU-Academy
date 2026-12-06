"""Shashka API (online Russian draughts 8x8, with a bot; the first edition was "VIZU Dame" 10x10 and its path stays /games/checkers).

Student routes (/games/checkers) need a logged-in user (`get_current_user`); the caller is always the token's user. Bodies never carry a user id, board,
winner, rating or time (extra fields are rejected): a move is `{ply, path}` and the server decides whether it is legal and whose turn it is.
Only the two players of a match can read or change it (everyone else gets 403 NOT_A_PLAYER / 404). The board and the legal moves are never sent to
anyone else.

Admin routes (/admin/games/checkers): read = require_admin_panel_access, cards and report decisions = require_content_editor,
clock / Elo settings = require_super_admin."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, require_admin_panel_access, require_content_editor, require_super_admin
from app.db.session import get_db
from app.models.user import User
from app.services.games.checkers import admin, config, matches, settings_store, stats

router = APIRouter(prefix="/games/checkers", tags=["Games · Checkers"])
admin_router = APIRouter(prefix="/admin/games/checkers", tags=["Admin Games · Checkers"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MoveIn(_In):
    ply: int = Field(ge=0, le=1000)
    path: list[int] = Field(min_length=2, max_length=40)

    def squares(self) -> list[int]:
        if any(not 0 <= s < 50 for s in self.path):  # (the service checks the move against the board of the match: 32 squares in Shashka)
            from fastapi import HTTPException

            raise HTTPException(422, "ILLEGAL_MOVE")
        return self.path


class RoomJoinIn(_In):
    code: str = Field(min_length=4, max_length=8)


class StartIn(_In):
    """Game length for a quick match / private room (3, 5 or 7 minutes; omitted = the default)."""

    minutes: Literal[3, 5, 7] | None = None


class BotIn(_In):
    level: Literal[1, 2, 3]
    minutes: Literal[3, 5, 7] | None = None


class ReportIn(_In):
    reason: Literal["cheating", "abuse", "other"]
    note: str | None = Field(None, max_length=500)


# ── student ──────────────────────────────────────────────────────────────────


@router.get("/home")
def home(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Everything the Dame start page shows: own rating / rank / counters, the open match, the top of the board, the rules in numbers."""
    matches.throttle(user.id, "poll")
    matches.sweep(db)
    mine = stats.me(db, user)
    open_match = matches.open_match(db, user.id)
    board = stats.leaderboard(db, user, "all", 1)
    cfg = settings_store.get_all(db)
    return {"me": mine, "open_match_id": str(open_match.id) if open_match else None, "leaderboard": {"items": board["items"][:5], "me": board["me"]},
            "ranks": [{"floor": f, "name": de, "name_uz": uz} for f, de, uz in config.RANKS], "daily": matches.daily_usage(db, user.id, cfg=cfg),
            "rules": {"board": "8x8", "match_minutes": matches._minutes(None, cfg), "minutes_options": list(config.ALLOWED_MINUTES), "bot_levels": list(config.BOT_LEVELS),
                      "increment_seconds": cfg["increment_seconds"], "start_rating": config.START_RATING}}


@router.post("/queue")
def join_queue(data: StartIn | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "queue")
    return matches.queue(db, user, data.minutes if data else None)


@router.delete("/queue")
def leave_queue(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return matches.leave_queue(db, user)


@router.post("/rooms")
def create_room(data: StartIn | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "queue")
    return matches.create_room(db, user, data.minutes if data else None)


@router.post("/bot")
def start_bot(data: BotIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """A game against the computer (level 1 oson / 2 o'rta / 3 qiyin): unrated, the student plays white."""
    matches.throttle(user.id, "queue")
    return matches.start_bot(db, user, data.level, data.minutes)


@router.post("/rooms/join")
def join_room(data: RoomJoinIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "queue")
    return matches.join_room(db, user, data.code)


@router.delete("/rooms/{match_id}")
def cancel_room(match_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return matches.cancel_room(db, user, match_id)


@router.get("/matches/current")
def current_match(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "poll")
    return matches.current(db, user) or {"status": "none"}


@router.get("/matches/{match_id}")
def match_state(match_id: UUID, since: int = Query(0, ge=0, le=1000), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The running (or just finished) game. `since` = the last ply the client already has: only newer moves (with their cards) are returned."""
    matches.throttle(user.id, "poll")
    return matches.state(db, match_id, user, since=since)


@router.post("/matches/{match_id}/move")
def play_move(match_id: UUID, data: MoveIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "move")
    return matches.move(db, user, match_id, data.ply, data.squares())


@router.post("/matches/{match_id}/resign")
def resign(match_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "action")
    return matches.resign(db, user, match_id)


@router.post("/matches/{match_id}/draw/{action}")
def draw(match_id: UUID, action: Literal["offer", "accept", "decline"], db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "action")
    return matches.draw_action(db, user, match_id, action)


@router.post("/matches/{match_id}/report")
def report(match_id: UUID, data: ReportIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    matches.throttle(user.id, "action")
    return matches.report_match(db, user, match_id, data.reason, data.note)


@router.get("/matches/{match_id}/replay")
def replay(match_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """A finished game of the caller with every move and the board after it (review)."""
    return stats.replay(db, user, match_id)


@router.get("/leaderboard")
def leaderboard(period: Literal["all", "week", "month"] = "all", page: int = Query(1, ge=1, le=5), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return stats.leaderboard(db, user, period, page)


@router.get("/me")
def my_stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return stats.me(db, user)


@router.get("/me/history")
def my_history(page: int = Query(1, ge=1, le=500), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return stats.history_page(db, user, page)


# ── admin ────────────────────────────────────────────────────────────────────


class WordIn(_In):
    german: str = Field(min_length=1, max_length=80)
    uzbek: str = Field(min_length=1, max_length=200)
    sentence_de: str | None = Field(None, max_length=200)
    sentence_uz: str | None = Field(None, max_length=200)
    level: Literal["A1", "A2", "B1", "B2", "C1"] = "A1"
    kind: Literal["noun", "verb", "adjective", "phrase", "adverb"] = "noun"
    is_active: bool = True


class WordPatchIn(_In):
    german: str | None = Field(None, min_length=1, max_length=80)
    uzbek: str | None = Field(None, min_length=1, max_length=200)
    sentence_de: str | None = Field(None, max_length=200)
    sentence_uz: str | None = Field(None, max_length=200)
    level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None
    kind: Literal["noun", "verb", "adjective", "phrase", "adverb"] | None = None
    is_active: bool | None = None


class SettingsIn(_In):
    values: dict[str, int] = Field(min_length=1, max_length=len(config.SETTINGS))


class ReportDecisionIn(_In):
    status: Literal["resolved", "dismissed"]
    note: str | None = Field(None, max_length=500)


@admin_router.get("/overview")
def admin_overview(db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.overview(db)


@admin_router.get("/matches")
def admin_matches(status: Literal["waiting", "active", "finished", "cancelled"] | None = None, mode: Literal["rated", "friendly", "bot"] | None = None,
                  q: str | None = Query(None, max_length=60), page: int = Query(1, ge=1, le=2000), db: Session = Depends(get_db),
                  user: User = Depends(require_admin_panel_access)):
    return admin.match_list(db, status, mode, q, page)


@admin_router.get("/matches/{match_id}")
def admin_match(match_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.match_detail(db, match_id)


@admin_router.get("/players")
def admin_players(q: str | None = Query(None, max_length=60), page: int = Query(1, ge=1, le=2000), db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.players(db, q, page)


@admin_router.get("/suspicious")
def admin_suspicious(db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.suspicious(db)


@admin_router.get("/reports")
def admin_reports(status: Literal["open", "resolved", "dismissed"] | None = None, db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return {"items": admin.reports(db, status)}


@admin_router.patch("/reports/{report_id}")
def admin_resolve_report(report_id: UUID, data: ReportDecisionIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.resolve_report(db, user, report_id, data.status, data.note)


@admin_router.get("/words")
def admin_words(q: str | None = Query(None, max_length=60), active: bool | None = None, level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None,
                db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return admin.words(db, q, active, level)


@admin_router.post("/words")
def admin_add_word(data: WordIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.add_word(db, user, data.model_dump())


@admin_router.patch("/words/{word_id}")
def admin_patch_word(word_id: UUID, data: WordPatchIn, db: Session = Depends(get_db), user: User = Depends(require_content_editor)):
    return admin.patch_word(db, user, word_id, data.model_dump(exclude_unset=True))


@admin_router.get("/settings")
def admin_settings(db: Session = Depends(get_db), user: User = Depends(require_admin_panel_access)):
    return {"items": settings_store.describe(db)}


@admin_router.put("/settings")
def admin_update_settings(data: SettingsIn, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    return {"items": settings_store.update(db, user, data.values)}
