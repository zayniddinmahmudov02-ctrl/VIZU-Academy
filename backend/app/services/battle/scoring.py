"""Battle Points of one finished match: the single place that writes `battle_points_ledger` rows (the audit history of every point).

Rows per user and match (reason is unique per user + match, so a repeated finish adds nothing):
* `match`  = own score (+1 per correct word) + 3 for the winner — `match_capped` when a daily limit cut it;
* `streak` = +STREAK_BONUS for a run of STREAK_BONUS_RUN correct answers in a row, `perfect` = +PERFECT_BONUS when every round was right;
* `daily_win` = DAILY_WIN_BONUS for the first win of the day (the daily challenge: "win a match today").
Anti-farming limits (UTC day, see config): DAILY_POINT_CAP in total, DAILY_BOT_POINT_CAP from bot matches, DAILY_SAME_OPPONENT_MATCHES rewarded ranked
matches against the same opponent. Everything is computed on the server from the stored answers; the client sends no score. The caller holds the
profile row lock (`get_profile(lock=True)`), so two matches of one user finishing together are serialised."""

from datetime import datetime, timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.battle import BattleAnswer, BattleMatch, BattlePointsLedger, BattleProfile
from app.services.battle import config


def day_start(now: datetime) -> datetime:
    return now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def longest_run(correct: list[bool]) -> int:
    best = run = 0
    for ok in correct:
        run = run + 1 if ok else 0
        best = max(best, run)
    return best


def _ledger_sum(db: Session, user_id, since: datetime, mode: str | None = None) -> int:
    q = select(func.coalesce(func.sum(BattlePointsLedger.delta), 0)).where(BattlePointsLedger.user_id == user_id, BattlePointsLedger.created_at >= since)
    if mode:
        q = q.join(BattleMatch, BattleMatch.id == BattlePointsLedger.match_id).where(BattleMatch.mode == mode)
    return int(db.execute(q).scalar_one())


def _same_opponent_rewards(db: Session, m: BattleMatch, slot: int, since: datetime) -> int:
    """Ranked matches finished today against the same opponent in which this player was rewarded."""
    if m.mode != "ranked" or m.player2_id is None:
        return 0
    pair = or_(and_(BattleMatch.player1_id == m.player1_id, BattleMatch.player2_id == m.player2_id),
               and_(BattleMatch.player1_id == m.player2_id, BattleMatch.player2_id == m.player1_id))
    uid = m.player1_id if slot == 1 else m.player2_id
    delta = case((BattleMatch.player1_id == uid, BattleMatch.p1_delta), else_=BattleMatch.p2_delta)
    return int(db.execute(
        select(func.count()).select_from(BattleMatch).where(BattleMatch.mode == "ranked", BattleMatch.status == "finished", BattleMatch.id != m.id,
                                                          BattleMatch.finished_at >= since, pair, delta > 0)
    ).scalar_one())


def award(db: Session, m: BattleMatch, slot: int, user_id, profile: BattleProfile, result: str, now: datetime) -> int:
    """Write the ledger rows of this user for the match, update `profile.points` and `m.p<slot>_delta`; returns the points granted."""
    if db.execute(select(BattlePointsLedger.id).where(BattlePointsLedger.user_id == user_id, BattlePointsLedger.match_id == m.id).limit(1)).first():
        return 0
    since = day_start(now)
    base = config.points_delta(result, getattr(m, f"p{slot}_score"))
    parts: list[tuple[str, int]] = [("match", base)]
    answers = [a.correct for a in db.execute(
        select(BattleAnswer).where(BattleAnswer.match_id == m.id, BattleAnswer.slot == slot).order_by(BattleAnswer.round_no)
    ).scalars()]
    if longest_run(answers) >= config.STREAK_BONUS_RUN:
        parts.append(("streak", config.STREAK_BONUS))
    if m.rounds and len(answers) == m.rounds and all(answers):
        parts.append(("perfect", config.PERFECT_BONUS))
    if result == "win" and not db.execute(
        select(BattlePointsLedger.id).where(BattlePointsLedger.user_id == user_id, BattlePointsLedger.reason == "daily_win", BattlePointsLedger.created_at >= since).limit(1)
    ).first():
        parts.append(("daily_win", config.DAILY_WIN_BONUS))

    room = max(0, config.DAILY_POINT_CAP - _ledger_sum(db, user_id, since))
    if m.mode == "bot":
        room = min(room, max(0, config.DAILY_BOT_POINT_CAP - _ledger_sum(db, user_id, since, "bot")))
    if _same_opponent_rewards(db, m, slot, since) >= config.DAILY_SAME_OPPONENT_MATCHES:
        room = 0

    balance, total = profile.points, 0
    for reason, wanted in parts:
        grant = min(wanted, room)
        room -= grant
        if reason != "match" and grant <= 0:
            continue
        balance += grant
        total += grant
        db.execute(pg_insert(BattlePointsLedger).values(
            user_id=user_id, match_id=m.id, delta=grant, balance_after=balance, reason="match_capped" if reason == "match" and grant < wanted else reason,
        ).on_conflict_do_nothing(constraint="uq_battle_points_ledger_event"))
    profile.points += total
    setattr(m, f"p{slot}_delta", total)
    if m.mode == "ranked" and m.finish_reason == "normal":  # VIZU Coin: a RATED match played to its end (not bot / private, not an afk or forfeit result) pays both players, win or lose
        from app.services.coin import hooks as coin_hooks

        coin_hooks.battle_match(db, user_id, m.id, m.mode)
    if result == "win" and total > 0:  # VIZU Coin: only a win that Battle itself rewarded (daily / bot / same-opponent caps) may pay; no rule is active by default
        from app.services.coin import hooks as coin_hooks

        coin_hooks.battle_victory(db, user_id, m.id, m.mode)
    return total
