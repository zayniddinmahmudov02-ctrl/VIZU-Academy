"""Shashka match engine: matchmaking, private rooms, bot games, moves, clocks, the daily limit, draws, results and the Elo update. Server-authoritative; clients poll.

Why polling (same as VIZU-Battle): production runs one uvicorn worker, has no WebSocket library and nginx has no upgrade headers for /api, so there is no
WebSocket infrastructure to reuse; every state read locks the match row and advances it to "now" (`_tick`), the clock is the server's, and PostgreSQL holds
the truth (works with any worker count, survives restarts, a refreshed browser simply reads the same match again).

* The browser never sends a board, a winner, a rating or a time. A move is a list of squares; the server accepts it only if it is exactly one of the legal
  moves (rules.legal_moves) of the player whose turn it is and the client's `ply` equals the match's `ply` (a repeated / replayed request gets 409).
* One row lock per match serialises both players; `checkers_moves(match_id, ply)` is unique as a second guard; every valid move stores its German card.
* Quick match (`rated`): rating window widens with the waiting time (config.MATCH_WINDOWS); the queue is serialised by an advisory lock, a waiting player
  re-runs the search on every poll, so two waiting players always meet and nobody is matched twice (an open match is returned instead).
* Private room (`friendly`): 6 character code, never changes the rating.
* Game length: the player picks 3, 5 or 7 minutes (`time_minutes`); quick match pairs only players who picked the same length.
* Bot (`bot`): the student plays white against the computer (levels 1..3, services/games/checkers/bot.py); `black_id` is NULL. The bot "thinks" first
  (config.BOT_THINK_S, longer for a stronger level): no request waits, the student's polls play its move once that time has passed. Its clock never runs,
  nothing is rated and no win / loss counter changes.
* Daily limit (`daily_limit_minutes`, default 30): the sum of a student's own thinking time (`checkers_moves.spent_ms` + the running turn) since midnight
  Asia/Tashkent. At the limit no new game can be started (403 DAILY_LIMIT_REACHED); a running game may be finished.
* Disconnection: a player who has not polled for `reconnect_seconds` forfeits (the opponent's poll or the sweep settles it); a refresh inside the window just
  reads the same match. Results: no moves left, resign, timeout, abandon, repetition, kings rule, draw by agreement.
* Rating: only `rated` matches with at least `min_rated_plies` plies move the rating, exactly once (`rating_applied` + unique history rows); the same two
  players get at most `rated_pair_daily_limit` rated results per day; an early resign / abandon / timeout cancels the game without any rating change."""

import json
import random
import secrets
import time
import uuid
from collections import deque
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import and_, delete, func, or_, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.checkers import CheckersMatch, CheckersMove, CheckersPlayer, CheckersQueue, CheckersRatingHistory, CheckersReport
from app.models.user import User
from app.services.battle.profiles import display_name
from app.services.games.checkers import bot, config, rules, settings_store, vocab

OPEN = ("waiting", "active")
QUEUE_LOCK_KEY = 74_211_001
DRAW_OFFER_MIN_PLY = 6
WAITING_ROOM_TTL = timedelta(minutes=30)
FINISH_REASONS = ("no_moves", "resign", "timeout", "abandon", "repetition", "kings_rule", "agreement")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(d: datetime | None) -> str | None:
    return d.isoformat() if d else None


def _ms(delta: timedelta) -> int:
    return int(delta.total_seconds() * 1000)


def _audit(db: Session, action: str, details: dict, actor_id=None) -> None:
    db.add(AuditLog(actor_id=str(actor_id) if actor_id else None, action=action, details=json.dumps(details, default=str)))


# ── rate limit (per process; production has one worker, the database constraints stay the real guard) ───────────

_hits: dict[tuple, deque] = {}
LIMITS = {"move": (12, 10.0), "action": (10, 10.0), "poll": (40, 10.0), "queue": (20, 10.0)}


def throttle(user_id, bucket: str) -> None:
    limit, window = LIMITS[bucket]
    now = time.monotonic()
    q = _hits.setdefault((user_id, bucket), deque())
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "TOO_MANY_REQUESTS")
    q.append(now)
    if len(_hits) > 5000:  # bounded memory
        for key in [k for k, v in _hits.items() if not v or now - v[-1] > window][:2500]:
            _hits.pop(key, None)


# ── players ──────────────────────────────────────────────────────────────────


def get_player(db: Session, user_id, lock: bool = False) -> CheckersPlayer:
    db.execute(pg_insert(CheckersPlayer).values(user_id=user_id).on_conflict_do_nothing(index_elements=["user_id"]))
    q = select(CheckersPlayer).where(CheckersPlayer.user_id == user_id)
    if lock:
        q = q.with_for_update()
    return db.execute(q).scalar_one()


def open_match(db: Session, user_id) -> CheckersMatch | None:
    return db.execute(
        select(CheckersMatch).where(CheckersMatch.status.in_(OPEN), or_(CheckersMatch.white_id == user_id, CheckersMatch.black_id == user_id))
        .order_by(CheckersMatch.created_at.desc()).limit(1)
    ).scalar_one_or_none()


def _locked(db: Session, match_id) -> CheckersMatch:
    m = db.execute(select(CheckersMatch).where(CheckersMatch.id == match_id).with_for_update()).scalar_one_or_none()
    if m is None:
        raise HTTPException(404, "MATCH_NOT_FOUND")
    return m


def _color(m: CheckersMatch, user_id) -> str:
    if m.white_id == user_id:
        return "w"
    if m.black_id == user_id:
        return "b"
    raise HTTPException(403, "NOT_A_PLAYER")  # a stranger never learns more than "not yours"


# ── starting a game ──────────────────────────────────────────────────────────


def _minutes(value: int | None, cfg: dict) -> int:
    """The game length: a chosen 3 / 5 / 7, else the default setting (when it is one of them) or 5."""
    if value is None:
        value = cfg["match_minutes"] if cfg["match_minutes"] in config.ALLOWED_MINUTES else 5
    if value not in config.ALLOWED_MINUTES:
        raise HTTPException(422, "MINUTES_INVALID: choose 3, 5 or 7")
    return value


def _activate(m: CheckersMatch, cfg: dict, now: datetime) -> None:
    start = rules.start_board(8)
    m.status, m.board, m.turn, m.ply, m.quiet_plies = "active", start, "w", 0, 0
    m.positions = {rules.position_key(start, "w"): 1}
    m.time_minutes = _minutes(m.time_minutes, cfg)
    m.base_seconds, m.increment_seconds = m.time_minutes * 60, cfg["increment_seconds"]
    m.white_ms = m.black_ms = m.base_seconds * 1000
    m.started_at = m.turn_started_at = m.white_seen_at = m.black_seen_at = now


def _new_match(db: Session, mode: str, white, black, cfg: dict, now: datetime, code: str | None = None, minutes: int | None = None,
               bot_level: int | None = None) -> CheckersMatch:
    m = CheckersMatch(mode=mode, status="waiting", room_code=code, white_id=white, black_id=black, board=rules.start_board(8), time_minutes=minutes,
                      bot_level=bot_level)
    db.add(m)
    if black is not None or mode == "bot":
        _activate(m, cfg, now)
    db.flush()
    return m


# ── the daily limit ──────────────────────────────────────────────────────────


def _day_start(now: datetime) -> datetime:
    """Midnight of the student's day (Asia/Tashkent, UTC+5) as a UTC time."""
    local = now + timedelta(hours=config.DAY_OFFSET_HOURS)
    return local.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(hours=config.DAY_OFFSET_HOURS)


def daily_usage(db: Session, user_id, now: datetime | None = None, cfg: dict | None = None) -> dict:
    """Shashka time used today: the player's own thinking time of every stored move plus the turn that is running now."""
    now = now or _now()
    cfg = cfg or settings_store.get_all(db)
    used_ms = db.execute(
        select(func.coalesce(func.sum(CheckersMove.spent_ms), 0)).select_from(CheckersMove).join(CheckersMatch, CheckersMatch.id == CheckersMove.match_id).where(
            CheckersMove.created_at >= _day_start(now),
            or_(and_(CheckersMatch.white_id == user_id, CheckersMove.color == "w"), and_(CheckersMatch.black_id == user_id, CheckersMove.color == "b")))
    ).scalar_one()
    # the turn that was running when a game ended (resign, timeout, abandon): its time was never stored as a move
    last_turn_ms = db.execute(
        select(func.coalesce(func.sum(func.least(func.extract("epoch", CheckersMatch.finished_at - CheckersMatch.turn_started_at) * 1000, CheckersMatch.base_seconds * 1000)), 0))
        .where(CheckersMatch.status.in_(("finished", "cancelled")), CheckersMatch.finished_at >= _day_start(now), CheckersMatch.turn_started_at.is_not(None),
               or_(and_(CheckersMatch.turn == "w", CheckersMatch.white_id == user_id), and_(CheckersMatch.turn == "b", CheckersMatch.black_id == user_id)))
    ).scalar_one()
    used_ms = int(used_ms) + int(max(0, last_turn_ms))
    running = db.execute(select(CheckersMatch).where(CheckersMatch.status == "active", or_(CheckersMatch.white_id == user_id, CheckersMatch.black_id == user_id))).scalars().first()
    if running is not None and running.turn_started_at is not None and ((running.turn == "w") == (running.white_id == user_id)):
        w, b = running.white_ms, running.black_ms
        used_ms += max(0, min(_ms(now - running.turn_started_at), w if running.turn == "w" else b))
    limit_s = cfg["daily_limit_minutes"] * 60
    used_s = int(used_ms // 1000)
    return {"used_s": min(used_s, limit_s), "limit_s": limit_s, "remaining_s": max(0, limit_s - used_s), "limit_minutes": cfg["daily_limit_minutes"],
            "reached": used_s >= limit_s}


def _require_daily_time(db: Session, user_id, cfg: dict, now: datetime) -> None:
    if daily_usage(db, user_id, now, cfg)["reached"]:
        raise HTTPException(403, "DAILY_LIMIT_REACHED")


def queue(db: Session, user: User, minutes: int | None = None) -> dict:
    """Join (or keep) the quick-match queue; the call is idempotent and is repeated by the client every second until a match appears."""
    cfg = settings_store.get_all(db)
    now = _now()
    minutes = _minutes(minutes, cfg)
    existing = open_match(db, user.id)
    if existing is not None:
        db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == user.id))
        db.commit()
        return state(db, existing.id, user)
    _require_daily_time(db, user.id, cfg, now)
    db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": QUEUE_LOCK_KEY})
    db.execute(delete(CheckersQueue).where(CheckersQueue.last_seen_at < now - timedelta(seconds=cfg["queue_stale_seconds"])))
    player = get_player(db, user.id)
    mine = db.execute(select(CheckersQueue).where(CheckersQueue.user_id == user.id)).scalar_one_or_none()
    if mine is None:
        mine = CheckersQueue(user_id=user.id, rating=player.rating, minutes=minutes, joined_at=now, last_seen_at=now)
        db.add(mine)
        db.flush()
    else:
        mine.last_seen_at, mine.rating, mine.minutes = now, player.rating, minutes
    candidates = db.execute(select(CheckersQueue).where(CheckersQueue.user_id != user.id, CheckersQueue.minutes == minutes).order_by(CheckersQueue.joined_at)).scalars().all()
    for other in candidates:
        waited = (now - min(mine.joined_at, other.joined_at)).total_seconds()
        window = config.match_window(waited)
        if window is not None and abs(other.rating - mine.rating) > window:
            continue
        if daily_usage(db, other.user_id, now, cfg)["reached"]:  # the other player's day ended while waiting: not a partner
            db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == other.user_id))
            continue
        white, black = (user.id, other.user_id) if secrets.randbelow(2) else (other.user_id, user.id)
        m = _new_match(db, "rated", white, black, cfg, now, minutes=minutes)
        db.execute(delete(CheckersQueue).where(CheckersQueue.user_id.in_([user.id, other.user_id])))
        db.commit()
        return state(db, m.id, user)
    size = db.execute(select(func.count()).select_from(CheckersQueue)).scalar_one()
    db.commit()
    return {"status": "queued", "waited_s": int((now - mine.joined_at).total_seconds()), "queue_size": size, "rating": mine.rating, "minutes": minutes,
            "window": config.match_window((now - mine.joined_at).total_seconds())}


def leave_queue(db: Session, user: User) -> dict:
    db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == user.id))
    db.commit()
    return {"status": "left"}


def create_room(db: Session, user: User, minutes: int | None = None) -> dict:
    cfg = settings_store.get_all(db)
    minutes = _minutes(minutes, cfg)
    if open_match(db, user.id) is not None:
        raise HTTPException(409, "MATCH_ALREADY_OPEN")
    _require_daily_time(db, user.id, cfg, _now())
    db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == user.id))
    for _ in range(8):
        code = "".join(secrets.choice(config.ROOM_ALPHABET) for _ in range(config.ROOM_CODE_LEN))
        if db.execute(select(CheckersMatch.id).where(CheckersMatch.room_code == code)).first() is None:
            break
    m = _new_match(db, "friendly", user.id, None, cfg, _now(), code, minutes=minutes)
    m.white_seen_at = _now()
    db.commit()
    return state(db, m.id, user)


def start_bot(db: Session, user: User, level: int, minutes: int | None = None) -> dict:
    """A game against the computer: the student plays white, the bot (black) answers inside the student's move request. Never rated."""
    cfg = settings_store.get_all(db)
    now = _now()
    if level not in config.BOT_LEVELS:
        raise HTTPException(422, "BOT_LEVEL_INVALID: choose 1, 2 or 3")
    minutes = _minutes(minutes, cfg)
    if open_match(db, user.id) is not None:
        raise HTTPException(409, "MATCH_ALREADY_OPEN")
    _require_daily_time(db, user.id, cfg, now)
    db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == user.id))
    m = _new_match(db, "bot", user.id, None, cfg, now, minutes=minutes, bot_level=level)
    db.commit()
    return state(db, m.id, user)


def join_room(db: Session, user: User, code: str) -> dict:
    cfg = settings_store.get_all(db)
    now = _now()
    m = db.execute(select(CheckersMatch).where(CheckersMatch.room_code == code.strip().upper()).with_for_update()).scalar_one_or_none()
    if m is None or m.status != "waiting":
        raise HTTPException(404, "ROOM_NOT_FOUND")
    if m.white_id == user.id:
        raise HTTPException(409, "OWN_ROOM")
    if open_match(db, user.id) is not None:
        raise HTTPException(409, "MATCH_ALREADY_OPEN")
    _require_daily_time(db, user.id, cfg, now)
    if daily_usage(db, m.white_id, now, cfg)["reached"]:
        raise HTTPException(409, "ROOM_OWNER_LIMIT_REACHED")
    if secrets.randbelow(2):  # the guest may get white: colours are decided here, never by a client
        m.white_id, m.black_id = user.id, m.white_id
    else:
        m.black_id = user.id
    db.execute(delete(CheckersQueue).where(CheckersQueue.user_id == user.id))
    _activate(m, cfg, now)
    db.commit()
    return state(db, m.id, user)


def cancel_room(db: Session, user: User, match_id) -> dict:
    m = _locked(db, match_id)
    if m.white_id != user.id:
        raise HTTPException(403, "NOT_A_PLAYER")
    if m.status != "waiting":
        raise HTTPException(409, "MATCH_NOT_WAITING")
    m.status, m.finish_reason, m.finished_at = "cancelled", "cancelled", _now()
    db.commit()
    return {"status": "cancelled"}


# ── clocks, results, rating ──────────────────────────────────────────────────


def _bot_to_move(m: CheckersMatch) -> bool:
    return m.mode == "bot" and m.turn == "b"


def _clock(m: CheckersMatch, now: datetime) -> tuple[int, int]:
    """(white ms, black ms) left now; only the player to move is running (never the bot)."""
    w, b = m.white_ms, m.black_ms
    if m.status == "active" and m.turn_started_at is not None and not _bot_to_move(m):
        spent = max(0, _ms(now - m.turn_started_at))
        if m.turn == "w":
            w = max(0, w - spent)
        else:
            b = max(0, b - spent)
    return w, b


def _tick(db: Session, m: CheckersMatch, cfg: dict, now: datetime) -> None:
    """Bring an active match to `now`: time out the player to move, forfeit a player who disappeared."""
    if m.status != "active":
        return
    w, b = _clock(m, now)
    if (w if m.turn == "w" else b) <= 0:
        _finish(db, m, rules.other(m.turn), "timeout", cfg, now)
        return
    stale = now - timedelta(seconds=cfg["reconnect_seconds"])
    gone = {c: (seen is None or seen < stale) for c, seen in (("w", m.white_seen_at), ("b", m.black_seen_at))}
    if m.mode == "bot":
        gone["b"] = False  # the computer is always there
    if gone["w"] and gone["b"]:
        _finish(db, m, rules.other(m.turn), "abandon", cfg, now)  # nobody is here: the player to move loses
    elif gone[m.turn]:
        _finish(db, m, rules.other(m.turn), "abandon", cfg, now)
    elif gone[rules.other(m.turn)]:
        _finish(db, m, m.turn, "abandon", cfg, now)


def _finish(db: Session, m: CheckersMatch, result: str, reason: str, cfg: dict, now: datetime) -> None:
    """Close a running match once. `result` is w / b / draw."""
    if m.status != "active":
        return
    m.draw_offer_by = 0
    m.finished_at = now
    w, b = _clock(m, now)
    m.white_ms, m.black_ms = w, b
    if reason in ("resign", "abandon", "timeout") and m.ply < cfg["min_rated_plies"]:
        m.status, m.result, m.finish_reason = "cancelled", None, "cancelled"  # too short to count for anything
        return
    m.status, m.result, m.finish_reason = "finished", result, reason
    if m.mode == "bot":  # practice: no counters, no rating
        m.rated, m.rating_applied = False, True
        return
    m.rated = m.mode == "rated" and m.ply >= cfg["min_rated_plies"] and not _pair_limit_reached(db, m, now, cfg)
    _settle(db, m, cfg, now)


def _pair_limit_reached(db: Session, m: CheckersMatch, now: datetime, cfg: dict) -> bool:
    since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    pair = or_(and_(CheckersMatch.white_id == m.white_id, CheckersMatch.black_id == m.black_id),
               and_(CheckersMatch.white_id == m.black_id, CheckersMatch.black_id == m.white_id))
    n = db.execute(select(func.count()).select_from(CheckersMatch).where(
        CheckersMatch.rated.is_(True), CheckersMatch.status == "finished", CheckersMatch.finished_at >= since, CheckersMatch.id != m.id, pair)).scalar_one()
    if n >= cfg["rated_pair_daily_limit"]:
        _audit(db, "checkers_pair_limit", {"match": str(m.id), "white": str(m.white_id), "black": str(m.black_id), "rated_today": n})
        return True
    return False


def _settle(db: Session, m: CheckersMatch, cfg: dict, now: datetime) -> None:
    """Counters for both players and, for a rated match, the Elo update — exactly once (m.rating_applied, unique history rows)."""
    if m.rating_applied or m.status != "finished":
        return
    ids = sorted([m.white_id, m.black_id], key=str)  # fixed lock order: two matches settling together cannot deadlock
    players = {uid: get_player(db, uid, lock=True) for uid in ids}
    pw, pb = players[m.white_id], players[m.black_id]
    outcome = {"w": ("win", "loss"), "b": ("loss", "win"), "draw": ("draw", "draw")}[m.result]
    for p, o in ((pw, outcome[0]), (pb, outcome[1])):
        p.games += 1
        p.last_game_at = now
        if o == "win":
            p.wins += 1
        elif o == "loss":
            p.losses += 1
        else:
            p.draws += 1
    if m.rated:
        score_w = {"w": 1.0, "b": 0.0, "draw": 0.5}[m.result]
        bw, bb = pw.rating, pb.rating
        aw = config.new_rating(bw, bb, score_w, config.k_for(pw.rated_games, cfg))
        ab = config.new_rating(bb, bw, 1.0 - score_w, config.k_for(pb.rated_games, cfg))
        done = db.execute(pg_insert(CheckersRatingHistory).values([
            {"user_id": m.white_id, "match_id": m.id, "before": bw, "after": aw, "delta": aw - bw, "opponent_rating": bb, "outcome": outcome[0]},
            {"user_id": m.black_id, "match_id": m.id, "before": bb, "after": ab, "delta": ab - bb, "opponent_rating": bw, "outcome": outcome[1]},
        ]).on_conflict_do_nothing(constraint="uq_checkers_rating_history_user_match").returning(CheckersRatingHistory.id)).all()
        if len(done) == 2:
            pw.rating, pb.rating = aw, ab
            pw.peak_rating, pb.peak_rating = max(pw.peak_rating, aw), max(pb.peak_rating, ab)
            pw.rated_games += 1
            pb.rated_games += 1
            m.white_rating_before, m.black_rating_before, m.white_rating_after, m.black_rating_after = bw, bb, aw, ab
            if abs(aw - bw) >= 40 or abs(ab - bb) >= 40:
                _audit(db, "checkers_big_rating_change", {"match": str(m.id), "white": [bw, aw], "black": [bb, ab], "ply": m.ply})
        else:  # a history row already existed: never change the rating twice
            m.rated = False
            _audit(db, "checkers_duplicate_rating_blocked", {"match": str(m.id)})
    if m.rated and m.finish_reason != "abandon":  # VIZU Coin: a finished RATED match pays both players for completing it (event reference = the match, so a retry never pays twice)
        from app.services.coin import hooks as coin_hooks

        for uid in (m.white_id, m.black_id):
            coin_hooks.checkers_match(db, uid, m.id)
    m.rating_applied = True


# ── moves ────────────────────────────────────────────────────────────────────


def move(db: Session, user: User, match_id, expected_ply: int, path: list[int]) -> dict:
    cfg = settings_store.get_all(db)
    now = _now()
    m = _locked(db, match_id)
    color = _color(m, user.id)
    _touch(m, color, now)
    _tick(db, m, cfg, now)
    if m.status != "active":
        db.commit()
        raise HTTPException(409, "MATCH_NOT_ACTIVE")
    if m.turn != color:
        raise HTTPException(409, "NOT_YOUR_TURN")
    if expected_ply != m.ply:
        raise HTTPException(409, f"STALE_MOVE: the game is at ply {m.ply}")  # a replayed or duplicated request
    chosen = rules.find_move(m.board, color, path)
    if chosen is None:
        _audit(db, "checkers_illegal_move", {"match": str(m.id), "color": color, "path": path[:12]}, user.id)
        db.commit()
        raise HTTPException(422, "ILLEGAL_MOVE")
    spent = max(0, _ms(now - m.turn_started_at)) if m.turn_started_at else 0
    left = (m.white_ms if color == "w" else m.black_ms) - spent
    if left <= 0:
        _finish(db, m, rules.other(color), "timeout", cfg, now)
        db.commit()
        raise HTTPException(409, "MATCH_NOT_ACTIVE")
    _play(db, m, color, chosen, left + m.increment_seconds * 1000, spent, now, cfg)
    db.commit()
    return _view(db, m, user, now, cfg, since=expected_ply)


def _bot_think_s(m: CheckersMatch) -> float:
    """The bot's pause before this move; the same for every poll of the same position."""
    low, high = config.BOT_THINK_S[m.bot_level or 2]
    return random.Random(f"{m.id}:{m.ply}").uniform(low, high)


def _bot_move(db: Session, m: CheckersMatch, cfg: dict, now: datetime) -> None:
    """The computer's answer, once it has thought long enough (the caller holds the match row lock and commits)."""
    if m.status != "active" or not _bot_to_move(m) or (now - m.turn_started_at).total_seconds() < _bot_think_s(m):
        return
    reply = bot.choose(m.board, "b", m.bot_level or 2)
    if reply is not None:  # (no reply = the bot has no move: `outcome` already ended the game)
        _play(db, m, "b", reply, m.black_ms, 0, now, cfg)  # the bot's clock never runs and the student is not charged for its thinking


def _play(db: Session, m: CheckersMatch, color: str, chosen: rules.Move, new_left_ms: int, spent_ms: int, now: datetime, cfg: dict) -> None:
    """Store one validated move: board, clock, repetition count, the move row with its German card, and the result when the game ends."""
    new_board = rules.apply_move(m.board, chosen)
    if color == "w":
        m.white_ms = new_left_ms
    else:
        m.black_ms = new_left_ms
    m.quiet_plies = rules.next_quiet_count(m.quiet_plies, m.board, chosen)
    size = rules.size_of(m.board)
    m.board, m.ply, m.turn, m.turn_started_at, m.draw_offer_by = new_board, m.ply + 1, rules.other(color), now, 0
    key = rules.position_key(new_board, m.turn)
    positions = dict(m.positions or {})
    positions[key] = positions.get(key, 0) + 1
    m.positions = positions
    card = vocab.pick(db, m.id, m.ply)
    db.add(CheckersMove(match_id=m.id, ply=m.ply, color=color, path=list(chosen.path), captured=list(chosen.captured), notation=rules.notation(chosen, size),
                        word_id=uuid.UUID(card["id"]) if card["id"] else None, spent_ms=spent_ms))
    try:
        db.flush()
    except IntegrityError:  # (match, ply) is unique: a second writer of the same ply loses
        db.rollback()
        raise HTTPException(409, "STALE_MOVE")
    result, reason = rules.outcome(new_board, m.turn, m.quiet_plies, positions[key])
    if result:
        _finish(db, m, result, reason, cfg, now)


def _touch(m: CheckersMatch, color: str, now: datetime) -> None:
    """Remember that this player is here (not on every poll: a write per second per player is not needed for a 15+ second reconnect window)."""
    seen = m.white_seen_at if color == "w" else m.black_seen_at
    if seen is not None and (now - seen).total_seconds() < 2:
        return
    if color == "w":
        m.white_seen_at = now
    else:
        m.black_seen_at = now


def resign(db: Session, user: User, match_id) -> dict:
    cfg, now = settings_store.get_all(db), _now()
    m = _locked(db, match_id)
    color = _color(m, user.id)
    _tick(db, m, cfg, now)
    if m.status != "active":
        db.commit()
        raise HTTPException(409, "MATCH_NOT_ACTIVE")
    _finish(db, m, rules.other(color), "resign", cfg, now)
    db.commit()
    return _view(db, m, user, now, cfg)


def draw_action(db: Session, user: User, match_id, action: str) -> dict:
    """offer / accept / decline. An offer stands until the opponent answers or moves; accepting ends the game as a draw by agreement."""
    cfg, now = settings_store.get_all(db), _now()
    m = _locked(db, match_id)
    color = _color(m, user.id)
    mine, theirs = (1, 2) if color == "w" else (2, 1)
    if m.mode == "bot":
        raise HTTPException(409, "DRAW_NOT_AVAILABLE: the bot does not agree to draws")
    _tick(db, m, cfg, now)
    if m.status != "active":
        db.commit()
        raise HTTPException(409, "MATCH_NOT_ACTIVE")
    if action == "offer":
        if m.ply < DRAW_OFFER_MIN_PLY:
            raise HTTPException(409, "DRAW_TOO_EARLY")
        if m.draw_offer_by:
            raise HTTPException(409, "DRAW_ALREADY_OFFERED")
        m.draw_offer_by = mine
    elif m.draw_offer_by != theirs:
        raise HTTPException(409, "NO_DRAW_OFFER")
    elif action == "accept":
        _finish(db, m, "draw", "agreement", cfg, now)
    else:
        m.draw_offer_by = 0
    db.commit()
    return _view(db, m, user, now, cfg)


# ── state ────────────────────────────────────────────────────────────────────


def sweep(db: Session) -> int:
    """Close stale games (time ran out, a player vanished) and old empty rooms; bounded work per call."""
    cfg, now = settings_store.get_all(db), _now()
    stale = now - timedelta(seconds=cfg["reconnect_seconds"])
    ids = db.execute(
        select(CheckersMatch.id).where(
            CheckersMatch.status == "active",
            text("(turn_started_at + (CASE WHEN turn = 'w' THEN white_ms ELSE black_ms END) * interval '1 millisecond' < :now "
                 "OR white_seen_at < :stale OR (mode <> 'bot' AND black_seen_at < :stale))").bindparams(now=now, stale=stale),
        ).limit(config.SWEEP_LIMIT)
    ).scalars().all()
    for mid in ids:
        _tick(db, _locked(db, mid), cfg, now)
    db.execute(text("UPDATE checkers_matches SET status='cancelled', finish_reason='cancelled', finished_at=:now WHERE status='waiting' AND created_at < :old").bindparams(
        now=now, old=now - WAITING_ROOM_TTL))
    db.commit()
    return len(ids)


def current(db: Session, user: User) -> dict | None:
    sweep(db)
    m = open_match(db, user.id)
    if m is not None:
        return state(db, m.id, user)
    q = db.execute(select(CheckersQueue).where(CheckersQueue.user_id == user.id)).scalar_one_or_none()
    if q is not None:
        return {"status": "queued", "waited_s": int((_now() - q.joined_at).total_seconds()), "rating": q.rating}
    return None


def state(db: Session, match_id, user: User, since: int | None = None) -> dict:
    cfg, now = settings_store.get_all(db), _now()
    m = _locked(db, match_id)
    color = _color(m, user.id)
    _touch(m, color, now)
    _tick(db, m, cfg, now)
    _bot_move(db, m, cfg, now)
    db.commit()
    return _view(db, m, user, now, cfg, since=since)


def _player_view(db: Session, uid, color: str, ms: int) -> dict:
    u = db.get(User, uid) if uid else None
    rating = (db.execute(select(CheckersPlayer.rating).where(CheckersPlayer.user_id == uid)).scalar_one_or_none() or config.START_RATING) if uid else None
    rank = config.rank_for(rating) if rating else None
    return {"name": display_name(u) if u else None, "photo": u.profile_image if u else None, "color": color, "ms": ms,
            "rating": rating, "rank": rank["name"] if rank else None, "rank_uz": rank["name_uz"] if rank else None, "is_bot": False, "bot_level": None}


def moves_view(db: Session, match_id, since: int = 0) -> list[dict]:
    rows = db.execute(select(CheckersMove).where(CheckersMove.match_id == match_id, CheckersMove.ply > since).order_by(CheckersMove.ply)).scalars().all()
    cards = vocab.by_ids(db, {r.word_id for r in rows if r.word_id})
    # a move without a stored word (the shipped fallback list, or the word was deleted later) gets the deterministic card of its ply
    return [{"ply": r.ply, "color": r.color, "path": r.path, "captured": r.captured, "notation": r.notation,
             "card": cards.get(str(r.word_id)) if r.word_id and str(r.word_id) in cards else vocab.pick(db, match_id, r.ply)}
            for r in rows]


def _view(db: Session, m: CheckersMatch, user: User, now: datetime, cfg: dict, since: int | None = None) -> dict:
    color = _color(m, user.id)
    other = rules.other(color)
    w_ms, b_ms = _clock(m, now)
    mine_ms, their_ms = (w_ms, b_ms) if color == "w" else (b_ms, w_ms)
    opp_id = m.black_id if color == "w" else m.white_id
    my_turn = m.status == "active" and m.turn == color
    seen = m.black_seen_at if color == "w" else m.white_seen_at
    moves = moves_view(db, m.id, since or 0)
    last = db.execute(select(CheckersMove).where(CheckersMove.match_id == m.id).order_by(CheckersMove.ply.desc()).limit(1)).scalar_one_or_none()
    if m.mode == "bot":
        bot_side = {"name": None, "photo": None, "color": other, "ms": their_ms, "rating": None, "rank": None, "rank_uz": None, "is_bot": True, "bot_level": m.bot_level}
    out = {
        "id": str(m.id), "mode": m.mode, "status": m.status, "server_time": now.isoformat(), "room_code": m.room_code if m.status == "waiting" else None,
        "my_color": color, "turn": m.turn, "ply": m.ply, "board": m.board, "rated": m.mode == "rated",
        "me": _player_view(db, user.id, color, mine_ms), "opponent": bot_side if m.mode == "bot" else (_player_view(db, opp_id, other, their_ms) if opp_id else None),
        "size": rules.size_of(m.board), "time_minutes": m.time_minutes, "bot_level": m.bot_level, "daily": daily_usage(db, user.id, now, cfg),
        "clock": {"white_ms": w_ms, "black_ms": b_ms, "running": m.turn if m.status == "active" and not _bot_to_move(m) else None, "increment_s": m.increment_seconds},
        "draw_offer": None if not m.draw_offer_by else ("me" if (m.draw_offer_by == 1) == (color == "w") else "opponent"),
        "last_move": {"path": last.path, "captured": last.captured} if last else None,
        "moves": moves, "moves_since": since or 0,
        "legal": rules.moves_with_captures_info(m.board, color) if my_turn else [],
        "opponent_connected": (True if m.mode == "bot" else bool(seen and (now - seen).total_seconds() < cfg["reconnect_seconds"] / 2)) if m.status == "active" else None,
        "settings": {"vocab_card_ms": cfg["vocab_card_ms"], "reconnect_seconds": cfg["reconnect_seconds"], "draw_min_ply": DRAW_OFFER_MIN_PLY},
        "result": None,
    }
    if m.status in ("finished", "cancelled"):
        won = None if m.result in (None, "draw") else (m.result == color)
        mine_before, mine_after = (m.white_rating_before, m.white_rating_after) if color == "w" else (m.black_rating_before, m.black_rating_after)
        out["result"] = {
            "outcome": "cancelled" if m.status == "cancelled" else ("draw" if m.result == "draw" else ("win" if won else "loss")), "reason": m.finish_reason,
            "rated": m.rated, "rating_before": mine_before, "rating_after": mine_after,
            "rating_delta": (mine_after - mine_before) if mine_before is not None and mine_after is not None else None,
        }
    return out

def report_match(db: Session, user: User, match_id, reason: str, note: str | None) -> dict:
    """A player reports a game (cheating, abuse, other) for the admin review: one report per player and game, never shown to the opponent."""
    m = db.get(CheckersMatch, match_id)
    if m is None or m.mode == "bot" or user.id not in (m.white_id, m.black_id):
        raise HTTPException(404, "MATCH_NOT_FOUND")
    done = db.execute(pg_insert(CheckersReport).values(match_id=m.id, reporter_id=user.id, reason=reason, note=(note or "").strip()[:500] or None)
                      .on_conflict_do_nothing(constraint="uq_checkers_reports_match_reporter").returning(CheckersReport.id)).first()
    db.commit()
    return {"status": "reported" if done else "already_reported"}
