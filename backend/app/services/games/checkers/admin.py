"""Shashka admin: live and finished games, player search, suspicious results, reports, usage numbers, vocabulary cards.
Reads: any admin panel role; writes: content editors (cards, report decisions); the clock / Elo settings are Super Admin only (see the router)."""

import json
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.checkers import CheckersMatch, CheckersPlayer, CheckersQueue, CheckersRatingHistory, CheckersReport, CheckersWord
from app.models.user import User
from app.services.battle.profiles import display_name
from app.services.games.checkers import config, matches, rules, vocab

PAGE = 25


def _names(db: Session, ids: set) -> dict:
    return {u.id: u for u in db.execute(select(User).where(User.id.in_(ids))).scalars()} if ids else {}


def overview(db: Session) -> dict:
    matches.sweep(db)
    now = datetime.now(timezone.utc)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    count = lambda *where: db.execute(select(func.count()).select_from(CheckersMatch).where(*where)).scalar_one()  # noqa: E731
    per_day = db.execute(
        select(func.date_trunc("day", CheckersMatch.created_at).label("d"), func.count()).where(CheckersMatch.created_at >= day - timedelta(days=13), CheckersMatch.status != "waiting")
        .group_by("d").order_by("d")
    ).all()
    reasons = db.execute(select(CheckersMatch.finish_reason, func.count()).where(CheckersMatch.finished_at >= day - timedelta(days=30)).group_by(CheckersMatch.finish_reason)).all()
    return {
        "active": count(CheckersMatch.status == "active"), "waiting_rooms": count(CheckersMatch.status == "waiting"),
        "queue": db.execute(select(func.count()).select_from(CheckersQueue)).scalar_one(),
        "started_today": count(CheckersMatch.created_at >= day, CheckersMatch.status != "waiting"), "finished_today": count(CheckersMatch.finished_at >= day, CheckersMatch.status == "finished"),
        "rated_total": count(CheckersMatch.rated.is_(True), CheckersMatch.status == "finished"),
        "players": db.execute(select(func.count()).select_from(CheckersPlayer).where(CheckersPlayer.games > 0)).scalar_one(),
        "active_players_7d": db.execute(select(func.count(func.distinct(CheckersRatingHistory.user_id))).where(CheckersRatingHistory.created_at >= now - timedelta(days=7))).scalar_one(),
        "avg_plies": float(db.execute(select(func.coalesce(func.avg(CheckersMatch.ply), 0)).where(CheckersMatch.status == "finished")).scalar_one()),
        "open_reports": db.execute(select(func.count()).select_from(CheckersReport).where(CheckersReport.status == "open")).scalar_one(),
        "per_day": [{"day": d.date().isoformat(), "matches": n} for d, n in per_day],
        "reasons": {r or "none": n for r, n in reasons},
    }


def _match_row(m: CheckersMatch, users: dict) -> dict:
    return {
        "id": str(m.id), "mode": m.mode, "status": m.status, "ply": m.ply, "result": m.result, "reason": m.finish_reason, "rated": m.rated,
        "white": display_name(users.get(m.white_id)), "black": display_name(users.get(m.black_id)) if m.black_id else ("Bot" if m.mode == "bot" else None),
        "time_minutes": m.time_minutes, "bot_level": m.bot_level,
        "white_rating": [m.white_rating_before, m.white_rating_after], "black_rating": [m.black_rating_before, m.black_rating_after],
        "created_at": m.created_at.isoformat(), "finished_at": m.finished_at.isoformat() if m.finished_at else None,
    }


def match_list(db: Session, status: str | None, mode: str | None, q: str | None, page: int) -> dict:
    where = []
    if status:
        where.append(CheckersMatch.status == status)
    if mode:
        where.append(CheckersMatch.mode == mode)
    if q:
        like = f"%{q.strip().lower()}%"
        ids = select(User.id).where(or_(func.lower(User.username).like(like), func.lower(func.coalesce(User.first_name, "")).like(like), func.lower(func.coalesce(User.last_name, "")).like(like)))
        where.append(or_(CheckersMatch.white_id.in_(ids), CheckersMatch.black_id.in_(ids)))
    base = select(CheckersMatch).where(*where)
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    rows = db.execute(base.order_by(CheckersMatch.created_at.desc()).offset((page - 1) * PAGE).limit(PAGE)).scalars().all()
    users = _names(db, {i for m in rows for i in (m.white_id, m.black_id) if i})
    return {"items": [_match_row(m, users) for m in rows], "total": total, "page": page, "page_size": PAGE}


def match_detail(db: Session, match_id) -> dict:
    m = db.get(CheckersMatch, match_id)
    if m is None:
        raise HTTPException(404, "MATCH_NOT_FOUND")
    users = _names(db, {i for i in (m.white_id, m.black_id) if i})
    moves = matches.moves_view(db, m.id, 0)
    start = rules.start_board(rules.size_of(m.board))
    boards, board = [start], start
    for mv in moves:
        board = rules.apply_move(board, rules.Move(tuple(mv["path"]), tuple(mv["captured"])))
        boards.append(board)
    reports = db.execute(select(CheckersReport).where(CheckersReport.match_id == m.id).order_by(CheckersReport.created_at)).scalars().all()
    return {**_match_row(m, users), "board": m.board, "turn": m.turn, "moves": moves, "boards": boards, "clock": {"white_ms": m.white_ms, "black_ms": m.black_ms},
            "reports": [{"id": str(r.id), "reason": r.reason, "note": r.note, "status": r.status, "created_at": r.created_at.isoformat()} for r in reports]}


def players(db: Session, q: str | None, page: int) -> dict:
    base = select(CheckersPlayer, User).join(User, User.id == CheckersPlayer.user_id)
    if q:
        like = f"%{q.strip().lower()}%"
        base = base.where(or_(func.lower(User.username).like(like), func.lower(func.coalesce(User.first_name, "")).like(like), func.lower(func.coalesce(User.last_name, "")).like(like)))
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    rows = db.execute(base.order_by(CheckersPlayer.rating.desc()).offset((page - 1) * PAGE).limit(PAGE)).all()
    return {"items": [{"name": display_name(u), "username": u.username, "rating": p.rating, "peak": p.peak_rating, "games": p.games, "wins": p.wins, "losses": p.losses,
                       "draws": p.draws, "rank": config.rank_for(p.rating)["name"], "banned": bool(u.is_banned)} for p, u in rows], "total": total, "page": page, "page_size": PAGE}


def suspicious(db: Session) -> dict:
    """Things worth a look: big rating swings in very short games, the same two players meeting again and again, and the audit events written by the engine."""
    since = datetime.now(timezone.utc) - timedelta(days=7)
    short = db.execute(
        select(CheckersMatch).where(CheckersMatch.rated.is_(True), CheckersMatch.status == "finished", CheckersMatch.ply < 14, CheckersMatch.finished_at >= since)
        .order_by(CheckersMatch.finished_at.desc()).limit(50)
    ).scalars().all()
    a, b = CheckersMatch.white_id, CheckersMatch.black_id
    lo, hi = func.least(cast(a, String), cast(b, String)), func.greatest(cast(a, String), cast(b, String))
    pairs = db.execute(
        select(lo, hi, func.count()).where(CheckersMatch.rated.is_(True), CheckersMatch.status == "finished", CheckersMatch.finished_at >= since)
        .group_by(lo, hi).having(func.count() >= 4).order_by(func.count().desc()).limit(25)
    ).all()
    users = _names(db, {i for m in short for i in (m.white_id, m.black_id) if i})
    pair_users = {u.id: u for u in db.execute(select(User).where(cast(User.id, String).in_([x for r in pairs for x in (r[0], r[1])]))).scalars()} if pairs else {}
    by_id = {str(k): v for k, v in pair_users.items()}
    events = db.execute(
        select(AuditLog).where(AuditLog.action.in_(["checkers_big_rating_change", "checkers_pair_limit", "checkers_duplicate_rating_blocked", "checkers_illegal_move"]), AuditLog.created_at >= since)
        .order_by(AuditLog.created_at.desc()).limit(60)
    ).scalars().all()
    return {
        "short_rated": [_match_row(m, users) for m in short],
        "repeated_pairs": [{"a": display_name(by_id.get(x)), "b": display_name(by_id.get(y)), "games": n} for x, y, n in pairs],
        "events": [{"action": e.action, "details": json.loads(e.details) if e.details else None, "at": e.created_at.isoformat()} for e in events],
    }


def reports(db: Session, status: str | None) -> list[dict]:
    q = select(CheckersReport)
    if status:
        q = q.where(CheckersReport.status == status)
    rows = db.execute(q.order_by(CheckersReport.created_at.desc()).limit(100)).scalars().all()
    users = _names(db, {r.reporter_id for r in rows})
    return [{"id": str(r.id), "match_id": str(r.match_id), "reporter": display_name(users.get(r.reporter_id)), "reason": r.reason, "note": r.note, "status": r.status,
             "created_at": r.created_at.isoformat(), "resolution_note": r.resolution_note} for r in rows]


def resolve_report(db: Session, actor: User, report_id, status: str, note: str | None) -> dict:
    r = db.get(CheckersReport, report_id)
    if r is None:
        raise HTTPException(404, "REPORT_NOT_FOUND")
    r.status, r.resolved_by, r.resolved_at, r.resolution_note = status, actor.id, datetime.now(timezone.utc), (note or None)
    db.add(AuditLog(actor_id=str(actor.id), action="checkers_report_resolved", details=json.dumps({"report": str(r.id), "status": status})))
    db.commit()
    return {"id": str(r.id), "status": r.status}


# ── vocabulary cards ─────────────────────────────────────────────────────────


def word_view(w: CheckersWord) -> dict:
    return {"id": str(w.id), "german": w.german, "uzbek": w.uzbek, "sentence_de": w.sentence_de, "sentence_uz": w.sentence_uz, "level": w.level, "kind": w.kind,
            "is_active": w.is_active}


def words(db: Session, q: str | None, active: bool | None, level: str | None) -> dict:
    where = []
    if q:
        like = f"%{q.strip().lower()}%"
        where.append(or_(func.lower(CheckersWord.german).like(like), func.lower(CheckersWord.uzbek).like(like)))
    if active is not None:
        where.append(CheckersWord.is_active.is_(active))
    if level:
        where.append(CheckersWord.level == level)
    rows = db.execute(select(CheckersWord).where(*where).order_by(CheckersWord.level, CheckersWord.german)).scalars().all()
    totals = db.execute(select(func.count(), func.count().filter(CheckersWord.is_active.is_(True))).select_from(CheckersWord)).one()
    return {"items": [word_view(w) for w in rows], "total": totals[0], "active": totals[1]}


def _clean(data: dict) -> dict:
    out = {}
    for key in ("german", "uzbek", "sentence_de", "sentence_uz"):
        if key in data:
            v = (data[key] or "").strip() or None
            if v and any(c in v for c in "<>"):
                raise HTTPException(422, f"WORD_INVALID: {key} must be plain text")
            if key in ("german", "uzbek") and not v:
                raise HTTPException(422, f"WORD_INVALID: {key} is required")
            out[key] = v
    if "level" in data:
        if data["level"] not in vocab.LEVELS:
            raise HTTPException(422, "WORD_INVALID: level")
        out["level"] = data["level"]
    if "kind" in data:
        if data["kind"] not in vocab.KINDS:
            raise HTTPException(422, "WORD_INVALID: kind")
        out["kind"] = data["kind"]
    if "is_active" in data:
        out["is_active"] = bool(data["is_active"])
    return out


def _unique(db: Session, german: str, exclude=None) -> None:
    q = select(CheckersWord.id).where(func.lower(CheckersWord.german) == german.lower())
    if exclude:
        q = q.where(CheckersWord.id != exclude)
    if db.execute(q).first():
        raise HTTPException(409, "WORD_EXISTS")


def add_word(db: Session, actor: User, data: dict) -> dict:
    clean = _clean({"level": "A1", "kind": "noun", "is_active": True, **data})
    if "german" not in clean or "uzbek" not in clean:
        raise HTTPException(422, "WORD_INVALID: german and uzbek are required")
    _unique(db, clean["german"])
    w = CheckersWord(**clean, audio_text=clean["german"], created_by=actor.id)
    db.add(w)
    db.add(AuditLog(actor_id=str(actor.id), action="checkers_word_add", details=json.dumps({"german": w.german})))
    db.commit()
    vocab.invalidate()
    return word_view(w)


def patch_word(db: Session, actor: User, word_id, data: dict) -> dict:
    w = db.get(CheckersWord, word_id)
    if w is None:
        raise HTTPException(404, "WORD_NOT_FOUND")
    clean = _clean(data)
    if "german" in clean:
        _unique(db, clean["german"], exclude=w.id)
        w.audio_text = clean["german"]
    for k, v in clean.items():
        setattr(w, k, v)
    if clean.get("is_active") is False and db.execute(select(func.count()).select_from(CheckersWord).where(CheckersWord.is_active.is_(True), CheckersWord.id != w.id)).scalar_one() == 0:
        raise HTTPException(409, "LAST_ACTIVE_WORD")  # the cards must never run dry
    db.add(AuditLog(actor_id=str(actor.id), action="checkers_word_update", details=json.dumps({"word": str(w.id), **{k: v for k, v in clean.items()}})))
    db.commit()
    vocab.invalidate()
    return word_view(w)
