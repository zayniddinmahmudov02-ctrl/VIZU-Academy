"""VIZU Dialog engine: the deterministic dialogue state machine (Conversation agent). The SERVER decides the position, the outcome of every attempt, the completion and the score.

Model of a session: `position` always points at the next STUDENT turn that has to be answered; the bot turns before it (`pending_bot`) are what the client plays first. A
submitted answer is evaluated (evaluate.py), stored once per `request_id` (a repeated request returns the stored result), and moves the position only on ACCEPT or ASSISTED
(retries used up). No endpoint lets the client skip a turn, set a score or complete a session; an LLM (tutor.py) can only help judge one personalised answer.

Audio keys sent to the client (`turn-N`, `target-N`, `phrase-code`) name text the server chooses: the client can never make the bot say arbitrary text."""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.dialog import DialogAttempt, DialogPronunciationAssessment, DialogProgress, DialogSession, DialogTopic, DialogTurn
from app.services.dialog import answers, audio, config, evaluate, providers, report, settings_store, tts
from app.services.dialog.providers import ProviderError

log = logging.getLogger("vizu.dialog")


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ loading ----


def _turns(db: Session, topic_id) -> list[DialogTurn]:
    return list(db.execute(select(DialogTurn).where(DialogTurn.topic_id == topic_id).order_by(DialogTurn.position)).scalars())


def _topic_by_id(db: Session, topic_id) -> DialogTopic:
    topic = db.get(DialogTopic, topic_id)
    if topic is None:
        raise HTTPException(404, "TOPIC_NOT_FOUND")
    return topic


def _own_session(db: Session, user, session_id, lock: bool = False) -> DialogSession:
    try:
        sid = uuid.UUID(str(session_id))
    except ValueError:
        raise HTTPException(404, "SESSION_NOT_FOUND") from None
    query = select(DialogSession).where(DialogSession.id == sid, DialogSession.user_id == user.id)
    session = db.execute(query.with_for_update() if lock else query).scalar_one_or_none()
    if session is None:  # somebody else's session looks exactly like a missing one
        raise HTTPException(404, "SESSION_NOT_FOUND")
    return session


def _student(turn: DialogTurn) -> bool:
    return turn.speaker == "student"


def _next_pos(turn: DialogTurn) -> int:
    return turn.next_position or turn.position + 1


def _walk(by_pos: dict[int, DialogTurn], start: int | None) -> tuple[list[DialogTurn], int | None]:
    """The bot turns from `start` up to the next student turn: (bot turns, student position or None at the end)."""
    bots, pos, guard = [], start, 0
    while pos is not None and pos in by_pos and guard < 300:
        turn = by_pos[pos]
        if _student(turn):
            return bots, pos
        bots.append(turn)
        pos, guard = _next_pos(turn), guard + 1
    return bots, None


def _slots(session: DialogSession) -> dict:
    return dict((session.state or {}).get("slots", {}))


def _bot_payload(turn: DialogTurn, slots: dict) -> dict:
    return {"position": turn.position, "speaker": "bot", "text_de": answers.render(turn.text_de, slots), "text_uz": answers.render(turn.text_uz, slots), "audio": f"turn-{turn.position}"}


def _student_payload(turn: DialogTurn, slots: dict) -> dict:
    repeat = turn.kind == "repeat"
    return {
        "position": turn.position,
        "speaker": "student",
        "kind": turn.kind,
        "instruction_uz": answers.render(turn.text_uz, slots),
        "target_de": answers.render(turn.text_de, slots) if repeat else None,
        "audio": f"turn-{turn.position}" if repeat else None,
        "has_hint": bool(turn.hint_de or turn.hint_uz),
    }


def _progress(session: DialogSession) -> dict:
    total = session.student_turns or 1
    return {"student_turns": session.student_turns, "turns_done": session.turns_done, "percent": round(100 * session.turns_done / total), "retries": session.retries, "position": session.position}


def _session_head(session: DialogSession, topic: DialogTopic) -> dict:
    return {
        "id": str(session.id),
        "status": session.status,
        "topic": {"slug": topic.slug, "title_de": topic.title_de, "title_uz": topic.title_uz, "scene_key": topic.scene_key, "level": topic.level},
        "progress": _progress(session),
        "started_at": session.started_at.isoformat() if session.started_at else None,
    }


def view(db: Session, session: DialogSession) -> dict:
    topic = _topic_by_id(db, session.topic_id)
    turns = _turns(db, topic.id)
    by_pos = {t.position: t for t in turns}
    slots = _slots(session)
    out = {"session": _session_head(session, topic), "voice": tts.status(db), "pending_bot": [], "student_turn": None}
    if session.status == "completed":
        out["report"] = session.report
        return out
    if session.status != "active":
        return out
    # the bot turns that lead to the pending student turn: walk back from it to the previous student turn
    cur = by_pos.get(session.position)
    if cur is None:
        return out
    back, p = [], cur.position - 1
    while p in by_pos and not _student(by_pos[p]):
        back.append(by_pos[p])
        p -= 1
    out["pending_bot"] = [_bot_payload(t, slots) for t in reversed(back)]
    out["student_turn"] = _student_payload(cur, slots)
    return out


# ------------------------------------------------------------------- topics ----


def list_topics(db: Session, user) -> list[dict]:
    topics = list(db.execute(select(DialogTopic).where(DialogTopic.status == "published").order_by(DialogTopic.level, DialogTopic.sort_order, DialogTopic.title_de)).scalars())
    progress = {p.topic_id: p for p in db.execute(select(DialogProgress).where(DialogProgress.user_id == user.id)).scalars()}
    active = {s.topic_id: s for s in db.execute(select(DialogSession).where(DialogSession.user_id == user.id, DialogSession.status == "active")).scalars()}
    counts = dict(db.execute(select(DialogTurn.topic_id, func.count()).where(DialogTurn.speaker == "student").group_by(DialogTurn.topic_id)).all())
    out = []
    for t in topics:
        p, s = progress.get(t.id), active.get(t.id)
        out.append({
            "slug": t.slug, "level": t.level, "title_de": t.title_de, "title_uz": t.title_uz, "description_de": t.description_de, "description_uz": t.description_uz,
            "scene_key": t.scene_key, "estimated_minutes": t.estimated_minutes, "student_turns": counts.get(t.id, 0),
            "completions": p.completions if p else 0, "best_score": p.best_score if p else None,
            "active": {"session_id": str(s.id), "percent": _progress(s)["percent"]} if s else None,
        })
    return out


def start(db: Session, user, slug: str, restart: bool = False) -> dict:
    topic = db.execute(select(DialogTopic).where(DialogTopic.slug == slug, DialogTopic.status == "published")).scalar_one_or_none()
    if topic is None:
        raise HTTPException(404, "TOPIC_NOT_FOUND")
    turns = _turns(db, topic.id)
    student = [t for t in turns if _student(t)]
    if not student:
        raise HTTPException(409, "TOPIC_EMPTY")
    existing = db.execute(select(DialogSession).where(DialogSession.user_id == user.id, DialogSession.topic_id == topic.id, DialogSession.status == "active")).scalar_one_or_none()
    if existing is not None:
        stale = existing.last_activity_at and _now() - existing.last_activity_at > timedelta(days=config.STALE_SESSION_DAYS)
        if restart or stale:
            existing.status = "abandoned"
            db.flush()
        else:
            return view(db, existing)
    by_pos = {t.position: t for t in turns}
    _, first = _walk(by_pos, turns[0].position)
    session = DialogSession(user_id=user.id, topic_id=topic.id, position=first or student[0].position, student_turns=len(student), state={"slots": {}, "fails": {}, "audio_fails": {}, "done": {}})
    db.add(session)
    try:
        db.commit()
    except IntegrityError:  # two tabs started at once: the other one's session wins
        db.rollback()
        existing = db.execute(select(DialogSession).where(DialogSession.user_id == user.id, DialogSession.topic_id == topic.id, DialogSession.status == "active")).scalar_one()
        return view(db, existing)
    log.info("dialog session started topic=%s", topic.slug)
    return view(db, session)


def get(db: Session, user, session_id) -> dict:
    return view(db, _own_session(db, user, session_id))


def abandon(db: Session, user, session_id) -> dict:
    session = _own_session(db, user, session_id, lock=True)
    if session.status == "active":
        session.status = "abandoned"
        db.commit()
    return {"id": str(session.id), "status": session.status}


# -------------------------------------------------------------------- audio ----


def audio_text(db: Session, user, session_id, key: str) -> str:
    """The text VIZU-Bot speaks for `key` (turn-N | target-N | phrase-code) in this student's session; 404 for anything else."""
    session = _own_session(db, user, session_id)
    if key.startswith("phrase-"):
        phrase = config.PHRASES.get(key[7:])
        if phrase is None:
            raise HTTPException(404, "AUDIO_NOT_FOUND")
        return phrase[0]
    kind, _, num = key.partition("-")
    if kind not in ("turn", "target") or not num.isdigit():
        raise HTTPException(404, "AUDIO_NOT_FOUND")
    turn = db.execute(select(DialogTurn).where(DialogTurn.topic_id == session.topic_id, DialogTurn.position == int(num))).scalar_one_or_none()
    if turn is None:
        raise HTTPException(404, "AUDIO_NOT_FOUND")
    if kind == "turn" and _student(turn) and turn.kind != "repeat":
        raise HTTPException(404, "AUDIO_NOT_FOUND")  # a personalised answer's model sentence is only spoken after a failed attempt (target-N)
    if kind == "target" and not _student(turn):
        raise HTTPException(404, "AUDIO_NOT_FOUND")
    return answers.render(turn.text_de, _slots(session))


def audio_file(db: Session, user, session_id, key: str):
    settings_store.throttle(user.id, "audio")
    text = audio_text(db, user, session_id, key)
    try:
        return tts.get_audio(db, text)
    except ProviderError as exc:
        log.warning("dialog audio unavailable reason=%s", exc)
        raise HTTPException(503, "TTS_UNAVAILABLE") from None


# ------------------------------------------------------------------ answers ----


def _replay(db: Session, session: DialogSession, request_id: str, position: int) -> dict | None:
    prior = db.execute(select(DialogAttempt).where(DialogAttempt.session_id == session.id, DialogAttempt.request_id == request_id)).scalar_one_or_none()
    if prior is None:
        return None
    if prior.position != position or not prior.result:
        raise HTTPException(409, "REQUEST_ID_REUSED")
    return {**prior.result, "replayed": True}


def _daily_count(db: Session, user) -> int:
    start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    return db.execute(select(func.count()).select_from(DialogAttempt).where(DialogAttempt.user_id == user.id, DialogAttempt.created_at >= start)).scalar_one()


def _check_request_id(request_id: str) -> str:
    request_id = (request_id or "").strip()
    if not (8 <= len(request_id) <= 64) or not all(c.isalnum() or c in "-_" for c in request_id):
        raise HTTPException(422, "REQUEST_ID_INVALID")
    return request_id


def submit(db: Session, user, session_id, position: int, request_id: str, *, upload: tuple[bytes, str | None] | None = None, text: str | None = None, duration_ms: int | None = None) -> dict:
    """One answer of the student: a recording (`upload` = bytes + declared MIME) or typed text (keyboard fallback, pronunciation is then not assessed)."""
    settings_store.throttle(user.id, "answer")
    request_id = _check_request_id(request_id)
    session = _own_session(db, user, session_id)
    replay = _replay(db, session, request_id, position)
    if replay:
        return replay
    if session.status != "active":
        raise HTTPException(409, "SESSION_NOT_ACTIVE")
    if position != session.position:
        raise HTTPException(409, "NOT_CURRENT_TURN")
    cfg = settings_store.get_all(db)
    if _daily_count(db, user) >= cfg["daily_attempt_limit"]:
        raise HTTPException(429, "DAILY_LIMIT_REACHED")
    topic = _topic_by_id(db, session.topic_id)
    turns = _turns(db, topic.id)
    by_pos = {t.position: t for t in turns}
    turn = by_pos.get(position)
    if turn is None or not _student(turn):
        raise HTTPException(409, "NOT_CURRENT_TURN")
    th = settings_store.thresholds(cfg, topic.pron_config, turn.pron)
    slots = _slots(session)
    typed = upload is None

    heard_text, confidence, stt_name, observations, provider_pron = "", None, None, None, None
    if typed:
        heard_text = " ".join((text or "").split())[: config.MAX_TEXT_CHARS]
        if not heard_text:
            raise HTTPException(422, "TEXT_REQUIRED")
    else:
        data, declared = upload
        mime, seconds = audio.check_upload(data, declared)
        try:
            heard = providers.transcribe(data, mime, cfg["stt_provider"])
        except ProviderError as exc:
            log.warning("dialog stt failed reason=%s", exc)
            raise HTTPException(503, "STT_UNAVAILABLE") from None  # nothing was stored: the student can answer again
        heard_text, confidence, stt_name, observations = heard.text, heard.confidence, heard.provider, heard.observations
        reference = answers.render(turn.text_de, slots) if turn.kind == "repeat" else None
        provider_pron = providers.assess_pronunciation(cfg["pron_provider"], data, reference)

    if turn.kind == "repeat":
        variants = [answers.render(turn.text_de, slots)] + [answers.render(a, slots) for a in (turn.accepted or []) if isinstance(a, str) and "{" not in a]
        verdict, assessment = evaluate.judge_repeat(heard_text, confidence, variants, provider_pron, observations, th, typed=typed)
    else:
        prev_bot = [t for t in turns if t.position < turn.position and not _student(t)]
        question = answers.render(prev_bot[-1].text_de, slots) if prev_bot else ""
        verdict, assessment = evaluate.judge_answer(heard_text, confidence, turn, question, provider_pron, observations, th, typed=typed)
    return _finish(db, user, session.id, topic, turns, turn, request_id, typed, heard_text, stt_name, confidence, verdict, assessment, th, duration_ms)


def _finish(db: Session, user, session_id, topic, turns, turn, request_id, typed, heard_text, stt_name, confidence, verdict, assessment, th, duration_ms) -> dict:
    session = _own_session(db, user, session_id, lock=True)  # serialises two requests of the same student
    replay = _replay(db, session, request_id, turn.position)
    if replay:
        db.rollback()
        return replay
    if session.status != "active" or session.position != turn.position:
        db.rollback()
        raise HTTPException(409, "NOT_CURRENT_TURN")
    by_pos = {t.position: t for t in turns}
    state = dict(session.state or {})
    fails, audio_fails, done, slots = dict(state.get("fails", {})), dict(state.get("audio_fails", {})), dict(state.get("done", {})), dict(state.get("slots", {}))
    key = str(turn.position)
    outcome = verdict.outcome
    if outcome != config.ACCEPT:
        if outcome == config.RETRY_AUDIO:
            audio_fails[key] = audio_fails.get(key, 0) + 1
        else:
            fails[key] = fails.get(key, 0) + 1
        if fails.get(key, 0) >= th["max_retries"] or audio_fails.get(key, 0) >= th["max_retries"] + 2:
            outcome = config.ASSISTED
    attempt_no = db.execute(select(func.count()).select_from(DialogAttempt).where(DialogAttempt.session_id == session.id, DialogAttempt.position == turn.position)).scalar_one() + 1
    finished = outcome in (config.ACCEPT, config.ASSISTED)
    if outcome != config.ACCEPT:
        session.retries += 1 if verdict.outcome != config.RETRY_AUDIO else 0

    if finished:
        if verdict.slots and turn.slot:
            value = verdict.slots.get(turn.slot) or next(iter(verdict.slots.values()), "")
            if value:
                slots[turn.slot] = answers.clean_slot(turn.slot, str(value))
        for name, value in (verdict.slots or {}).items():  # a template may capture more than one value
            if value and name != turn.slot and name not in slots:
                slots[name] = answers.clean_slot(name, str(value))
        score = evaluate.turn_score(outcome, fails.get(key, 0), typed)
        done[key] = {"score": score, "outcome": outcome, "fails": fails.get(key, 0), "typed": typed}
        session.turns_done += 1
        if outcome == config.ACCEPT and fails.get(key, 0) == 0 and audio_fails.get(key, 0) == 0:
            session.first_try += 1
        if outcome == config.ASSISTED:
            session.assisted += 1
        if typed:
            session.typed += 1
        bots, nxt = _walk(by_pos, _next_pos(turn))
    else:
        bots, nxt = [], turn.position
    state.update({"slots": slots, "fails": fails, "audio_fails": audio_fails, "done": done})
    session.state = state
    session.last_activity_at = _now()
    completed = finished and nxt is None
    if finished and nxt is not None:
        session.position = nxt
    reward = _complete(db, session, topic, turns, state) if completed else None

    attempt = DialogAttempt(
        session_id=session.id, turn_id=turn.id, user_id=user.id, position=turn.position, attempt_no=attempt_no, request_id=request_id, input_mode="text" if typed else "voice",
        transcript=heard_text, stt_provider=stt_name, stt_confidence=round(confidence, 3) if isinstance(confidence, (int, float)) else None, outcome=outcome, accepted=finished and outcome == config.ACCEPT,
        accuracy=verdict.accuracy, pron_score=assessment.pronunciation_score, duration_ms=duration_ms if isinstance(duration_ms, int) and 0 <= duration_ms <= 120_000 else None,
    )
    db.add(attempt)
    db.flush()
    db.add(DialogPronunciationAssessment(
        attempt_id=attempt.id, provider=assessment.provider, basis=assessment.basis, phoneme_level=assessment.phoneme_level, word_accuracy=assessment.word_accuracy, accuracy=assessment.accuracy,
        fluency=assessment.fluency, completeness=assessment.completeness, prosody=assessment.prosody, words=assessment.words[:60], issues=assessment.issues,
    ))
    result = _result(db, session, turn, by_pos, verdict, outcome, assessment, heard_text, typed, fails.get(key, 0), th, bots, nxt, completed, finished, slots)
    if reward:
        result["reward_vc"] = int(reward["amount"])  # VIZU Coin paid for this finished topic (first completion of the topic only)
    attempt.result = result
    try:
        db.commit()
    except IntegrityError:  # the same request_id arrived twice at once
        db.rollback()
        again = _replay(db, _own_session(db, user, session_id), request_id, turn.position)
        if again:
            return again
        raise HTTPException(409, "REQUEST_CONFLICT") from None
    log.info("dialog attempt topic=%s pos=%d outcome=%s mode=%s", topic.slug, turn.position, outcome, "text" if typed else "voice")
    return result


def _result(db, session, turn, by_pos, verdict, outcome, assessment, heard_text, typed, fails_now, th, bots, nxt, completed, finished, slots) -> dict:
    target = answers.render(turn.text_de, slots)
    say: list[str] = []
    if finished and outcome == config.ACCEPT:
        say = [f"phrase-{config.PRAISE[turn.position % len(config.PRAISE)]}"]
    elif outcome == config.ASSISTED:
        say = [f"target-{turn.position}", "phrase-no_problem"]
    elif verdict.outcome == config.RETRY_AUDIO:
        say = ["phrase-speak_again"]
    elif verdict.outcome == config.RETRY_PRONUNCIATION and turn.kind == "answer":
        say = ["phrase-try_again"]
    elif turn.kind == "repeat":
        say = ["phrase-retry", f"target-{turn.position}"]
    else:
        say = ["phrase-answer_again", f"target-{turn.position}"]
    out = {
        "outcome": outcome,
        "accepted": outcome == config.ACCEPT,
        "advance": finished,
        "input_mode": "text" if typed else "voice",
        "transcript": heard_text,
        "feedback": {
            "de": verdict.de, "uz": verdict.uz, "corrected": verdict.corrected, "evaluated_by": verdict.by,
            "word_accuracy": assessment.word_accuracy, "pronunciation": assessment.pronunciation_score, "basis": assessment.basis, "phoneme_level": assessment.phoneme_level,
            "words": [{"expected": w.get("expected") or w.get("word"), "heard": w.get("heard"), "status": w.get("status") or ("ok" if (w.get("accuracy") or 0) >= 60 else "wrong")} for w in assessment.words[:30]],
            "issues": [{k: i.get(k) for k in ("code", "expected", "heard", "tip_de", "tip_uz", "source")} for i in assessment.issues],
            "pronunciation_scored": not typed,
        },
        "retry": {"used": fails_now, "max": th["max_retries"], "remaining": max(0, th["max_retries"] - fails_now)},
        "say": say,
        "show": None if finished and outcome == config.ACCEPT else {"target_de": target, "hint_de": turn.hint_de, "hint_uz": turn.hint_uz},
        "next": {"bot_turns": [_bot_payload(t, slots) for t in bots], "student_turn": _student_payload(by_pos[nxt], slots) if finished and nxt is not None else None},
        "completed": completed,
        "progress": _progress(session),
    }
    if completed:
        out["say_after"] = ["phrase-done"]
        out["report"] = session.report
        out["score"] = session.score
    return out


def _complete(db: Session, session: DialogSession, topic: DialogTopic, turns: list[DialogTurn], state: dict) -> dict | None:
    """Finishes the session on the server (score, report, progress) and pays the VIZU Coin reward of the topic; returns the reward ({"amount", ...}) or None."""
    done = state.get("done", {})
    scores = [v.get("score", 0) for v in done.values()]
    session.score = round(sum(scores) / len(scores)) if scores else 0
    session.status = "completed"
    session.completed_at = _now()
    session.duration_seconds = int(min(3 * 3600, (session.completed_at - session.started_at).total_seconds()))
    db.flush()
    rep = report.build(db, session, turns)
    session.pronunciation_avg = rep["pronunciation"]["provider_avg"]
    session.report = rep
    progress = db.execute(select(DialogProgress).where(DialogProgress.user_id == session.user_id, DialogProgress.topic_id == topic.id)).scalar_one_or_none()
    if progress is None:
        progress = DialogProgress(user_id=session.user_id, topic_id=topic.id, completions=0, correct_total=0, retries_total=0, last_position=0, first_completed_at=session.completed_at)
        db.add(progress)
    progress.completions = (progress.completions or 0) + 1
    progress.best_score = max(progress.best_score or 0, session.score)
    progress.last_score = session.score
    if session.pronunciation_avg is not None:
        progress.best_pronunciation = max(progress.best_pronunciation or 0, session.pronunciation_avg)
    progress.correct_total = (progress.correct_total or 0) + session.first_try
    progress.retries_total = (progress.retries_total or 0) + session.retries
    progress.last_position = max((t.position for t in turns), default=0)
    progress.last_completed_at = session.completed_at
    progress.last_session_id = session.id
    from app.services.coin import hooks  # lazy: the Dialog engine must stay importable on its own

    return hooks.dialog_completed(db, session.user_id, topic.id)  # savepoint inside: a failing reward never breaks the dialogue
