"""Shashka statistics: the player card, leaderboards (all time / week / month), personal rating history, match history and replay.
Public fields only: display name, profile photo, rating, rank, counters — never e-mail, phone or user ids of other players."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.checkers import CheckersMatch, CheckersMove, CheckersPlayer, CheckersRatingHistory
from app.models.user import User
from app.services.battle.profiles import display_name
from app.services.games.checkers import config, matches, rules


def period_start(period: str, now: datetime | None = None) -> datetime | None:
    now = now or datetime.now(timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "week":
        return midnight - timedelta(days=midnight.weekday())
    if period == "month":
        return midnight.replace(day=1)
    return None


def _rate(wins: int, games: int) -> float:
    return round(wins / games, 3) if games else 0.0


def player_stats(p: CheckersPlayer) -> dict:
    return {"rating": p.rating, "peak_rating": p.peak_rating, "rank": config.rank_for(p.rating), "games": p.games, "wins": p.wins, "losses": p.losses,
            "draws": p.draws, "win_rate": _rate(p.wins, p.games), "rated_games": p.rated_games}


def position_of(db: Session, p: CheckersPlayer) -> int | None:
    """Rank on the all-time board (None until the first rated game)."""
    if p.rated_games == 0:
        return None
    return db.execute(
        select(func.count()).select_from(CheckersPlayer).join(User, User.id == CheckersPlayer.user_id)
        .where(CheckersPlayer.rated_games > 0, User.is_active.is_(True), User.is_banned.is_(False), CheckersPlayer.rating > p.rating)
    ).scalar_one() + 1


def me(db: Session, user: User) -> dict:
    p = matches.get_player(db, user.id)
    db.commit()
    history = db.execute(
        select(CheckersRatingHistory).where(CheckersRatingHistory.user_id == user.id).order_by(CheckersRatingHistory.created_at.desc()).limit(30)
    ).scalars().all()
    return {**player_stats(p), "position": position_of(db, p),
            "history": [{"at": h.created_at.isoformat(), "rating": h.after, "delta": h.delta, "outcome": h.outcome} for h in reversed(history)],
            "recent": history_page(db, user, 1, 5)["items"]}


def leaderboard(db: Session, user: User, period: str = "all", page: int = 1) -> dict:
    if period not in config.PERIODS:
        raise HTTPException(422, "PERIOD_UNKNOWN")
    size = config.LEADERBOARD_PAGE
    offset = (page - 1) * size
    limit = max(0, min(size, config.TOP_LIMIT - offset))
    active = (User.is_active.is_(True), User.is_banned.is_(False))
    since = period_start(period)
    mine = matches.get_player(db, user.id)
    if since is None:
        base = select(CheckersPlayer, User).join(User, User.id == CheckersPlayer.user_id).where(CheckersPlayer.rated_games > 0, *active)
        total = min(config.TOP_LIMIT, db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
        rows = db.execute(base.order_by(CheckersPlayer.rating.desc(), CheckersPlayer.wins.desc(), CheckersPlayer.created_at).offset(offset).limit(limit)).all()
        items = [_row(offset + n + 1, u, p, None, user) for n, (p, u) in enumerate(rows)]
        position, gain = position_of(db, mine), None
    else:
        gain_q = (select(CheckersRatingHistory.user_id.label("uid"), func.sum(CheckersRatingHistory.delta).label("gain"), func.count().label("n"))
                  .where(CheckersRatingHistory.created_at >= since).group_by(CheckersRatingHistory.user_id).subquery())
        base = select(CheckersPlayer, User, gain_q.c.gain).join(User, User.id == CheckersPlayer.user_id).join(gain_q, gain_q.c.uid == CheckersPlayer.user_id).where(*active)
        total = min(config.TOP_LIMIT, db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
        rows = db.execute(base.order_by(gain_q.c.gain.desc(), CheckersPlayer.rating.desc()).offset(offset).limit(limit)).all()
        items = [_row(offset + n + 1, u, p, int(g), user) for n, (p, u, g) in enumerate(rows)]
        gain = db.execute(select(gain_q.c.gain).where(gain_q.c.uid == user.id)).scalar_one_or_none()
        position = None if gain is None else db.execute(
            select(func.count()).select_from(gain_q).join(User, User.id == gain_q.c.uid).where(*active, gain_q.c.gain > gain)).scalar_one() + 1
    db.commit()
    return {"items": items, "total": total, "page": page, "page_size": size, "period": period, "top_limit": config.TOP_LIMIT,
            "me": {"position": position, "name": display_name(user), "photo": user.profile_image, **player_stats(mine), "period_gain": int(gain) if gain is not None else (0 if since else None)}}


def _row(position: int, u: User, p: CheckersPlayer, gain: int | None, viewer: User) -> dict:
    return {"position": position, "name": display_name(u), "photo": u.profile_image, "rating": p.rating, "rank": config.rank_for(p.rating)["name"],
            "rank_uz": config.rank_for(p.rating)["name_uz"], "games": p.games, "wins": p.wins, "win_rate": _rate(p.wins, p.games), "period_gain": gain, "me": u.id == viewer.id}


def history_page(db: Session, user: User, page: int = 1, size: int = config.HISTORY_PAGE) -> dict:
    """Finished games of the caller, newest first (indexed on white_id / black_id + finished_at)."""
    mine = or_(CheckersMatch.white_id == user.id, CheckersMatch.black_id == user.id)
    base = select(CheckersMatch).where(mine, CheckersMatch.status == "finished", CheckersMatch.mode != "bot")  # games against the bot are practice, not history
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    rows = db.execute(base.order_by(CheckersMatch.finished_at.desc()).offset((page - 1) * size).limit(size)).scalars().all()
    ids = {m.black_id if m.white_id == user.id else m.white_id for m in rows}
    users = {u.id: u for u in db.execute(select(User).where(User.id.in_(ids))).scalars()} if ids else {}
    items = []
    for m in rows:
        color = "w" if m.white_id == user.id else "b"
        opp = users.get(m.black_id if color == "w" else m.white_id)
        before, after = (m.white_rating_before, m.white_rating_after) if color == "w" else (m.black_rating_before, m.black_rating_after)
        items.append({
            "id": str(m.id), "mode": m.mode, "color": color, "outcome": "draw" if m.result == "draw" else ("win" if m.result == color else "loss"),
            "reason": m.finish_reason, "moves": m.ply, "opponent": display_name(opp) if opp else None, "opponent_photo": opp.profile_image if opp else None,
            "rated": m.rated, "rating_delta": (after - before) if before is not None and after is not None else None,
            "finished_at": m.finished_at.isoformat() if m.finished_at else None,
        })
    return {"items": items, "total": total, "page": page, "page_size": size}


def replay(db: Session, user: User, match_id) -> dict:
    """The caller's own finished game: players, result and every move with the board after it (computed here by replaying the stored moves)."""
    m = db.get(CheckersMatch, match_id)
    if m is None or m.mode == "bot" or user.id not in (m.white_id, m.black_id):
        raise HTTPException(404, "MATCH_NOT_FOUND")
    if m.status != "finished":
        raise HTTPException(409, "MATCH_NOT_FINISHED")
    color = "w" if m.white_id == user.id else "b"
    start = rules.start_board(rules.size_of(m.board))
    boards, board = [start], start
    moves = matches.moves_view(db, m.id, 0)
    for mv in moves:
        board = rules.apply_move(board, rules.Move(tuple(mv["path"]), tuple(mv["captured"])))
        boards.append(board)
    ids = [m.white_id, m.black_id]
    users = {u.id: u for u in db.execute(select(User).where(User.id.in_(ids))).scalars()}
    view = lambda uid, c, b, a: {"name": display_name(users.get(uid)), "photo": users[uid].profile_image if uid in users else None, "color": c, "rating_before": b, "rating_after": a}  # noqa: E731
    return {
        "id": str(m.id), "mode": m.mode, "my_color": color, "result": m.result, "reason": m.finish_reason, "rated": m.rated, "plies": m.ply,
        "size": rules.size_of(m.board), "time_minutes": m.time_minutes,
        "white": view(m.white_id, "w", m.white_rating_before, m.white_rating_after), "black": view(m.black_id, "b", m.black_rating_before, m.black_rating_after),
        "started_at": m.started_at.isoformat() if m.started_at else None, "finished_at": m.finished_at.isoformat() if m.finished_at else None,
        "moves": moves, "boards": boards,
    }
