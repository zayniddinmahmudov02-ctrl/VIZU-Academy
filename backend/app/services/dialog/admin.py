"""Admin side of VIZU Dialog: topics, scripts (turns), publishing, provider status and anonymised statistics.

Rules: a topic can only be published when its script is complete (a student turn exists, every turn valid, answer templates compile, the scene exists). A turn that already has
learner attempts is never deleted (its history would go with it): unpublish the topic instead. Statistics never contain user ids, names or transcripts."""

import json
import re
from collections import Counter

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.dialog import DialogAttempt, DialogPronunciationAssessment, DialogProgress, DialogSession, DialogTopic, DialogTurn
from app.services.dialog import answers, config, providers, settings_store, tts, vosk_stt

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLOT_NAME = re.compile(r"^[a-z_]{1,30}$")


def _audit(db: Session, actor, action: str, details: dict) -> None:
    db.add(AuditLog(actor_id=str(actor.id), action=action, details=json.dumps(details, ensure_ascii=False)))


# ------------------------------------------------------------------ validation ----


def validate_turn(data: dict) -> dict:
    """Normalise + check one turn (the router's body as dict). 422 UPPER_SNAKE errors."""
    speaker, kind = data.get("speaker"), data.get("kind")
    if (speaker, kind) not in (("bot", "say"), ("student", "repeat"), ("student", "answer")):
        raise HTTPException(422, "TURN_KIND_INVALID: bot speaks 'say', the student 'repeat' or 'answer'")
    out = dict(data)
    out["text_de"], out["text_uz"] = (data.get("text_de") or "").strip(), (data.get("text_uz") or "").strip()
    if not out["text_de"] or not out["text_uz"]:
        raise HTTPException(422, "TURN_TEXT_REQUIRED: German and Uzbek text are both required")
    if re.search(r"[Ѐ-ӿ]", out["text_uz"]):
        raise HTTPException(422, "TURN_UZBEK_LATIN: write Uzbek in the Latin alphabet")
    accepted = [a.strip() for a in (data.get("accepted") or []) if isinstance(a, str) and a.strip()]
    if len(accepted) > 40 or any(len(a) > 200 for a in accepted):
        raise HTTPException(422, "TURN_ACCEPTED_INVALID: at most 40 variants of 200 characters")
    for template in accepted:
        try:
            answers.compile_template(template)
        except re.error:
            raise HTTPException(422, f"TURN_TEMPLATE_INVALID: {template[:40]}") from None
    out["accepted"] = accepted or None
    slot = (data.get("slot") or "").strip() or None
    if slot and not SLOT_NAME.match(slot):
        raise HTTPException(422, "TURN_SLOT_INVALID: lower-case letters and underscore only")
    out["slot"] = slot
    out["intent"] = ((data.get("intent") or "").strip().upper() or None) if kind == "answer" else None
    pron = data.get("pron") or None
    if pron is not None:
        if not isinstance(pron, dict) or any(k not in config.PRON_KEYS for k in pron):
            raise HTTPException(422, "TURN_PRON_INVALID")
        for key, value in pron.items():
            if not settings_store._valid(key, value):  # noqa: SLF001 - same validation as the global settings
                raise HTTPException(422, f"TURN_PRON_INVALID: {key}")
    out["pron"] = pron
    vocab = [{"de": str(v.get("de", "")).strip()[:80], "uz": str(v.get("uz", "")).strip()[:80]} for v in (data.get("vocab") or []) if isinstance(v, dict) and str(v.get("de", "")).strip()]
    out["vocab"] = vocab[:12] or None
    if kind == "say":
        out["accepted"] = out["slot"] = out["pron"] = out["vocab"] = None
    return out


def _turn_dict(t: DialogTurn) -> dict:
    return {"id": str(t.id), "position": t.position, "speaker": t.speaker, "kind": t.kind, "text_de": t.text_de, "text_uz": t.text_uz, "intent": t.intent, "slot": t.slot, "accepted": t.accepted or [],
            "pron": t.pron, "hint_de": t.hint_de, "hint_uz": t.hint_uz, "vocab": t.vocab or [], "next_position": t.next_position}


def _topic_dict(t: DialogTopic, turns: int = 0, student_turns: int = 0) -> dict:
    return {"id": str(t.id), "slug": t.slug, "level": t.level, "title_de": t.title_de, "title_uz": t.title_uz, "description_de": t.description_de, "description_uz": t.description_uz, "scene_key": t.scene_key,
            "sort_order": t.sort_order, "estimated_minutes": t.estimated_minutes, "status": t.status, "pron_config": t.pron_config, "published_at": t.published_at.isoformat() if t.published_at else None,
            "turns": turns, "student_turns": student_turns}


def readiness(db: Session, topic: DialogTopic) -> list[str]:
    """Why the topic cannot be published (empty = ready)."""
    problems = []
    turns = list(db.execute(select(DialogTurn).where(DialogTurn.topic_id == topic.id).order_by(DialogTurn.position)).scalars())
    if topic.scene_key not in config.SCENES:
        problems.append("SCENE_UNKNOWN")
    if not any(t.speaker == "student" for t in turns):
        problems.append("NO_STUDENT_TURN")
    if not any(t.speaker == "bot" for t in turns):
        problems.append("NO_BOT_TURN")
    if turns and turns[-1].speaker == "student" and turns[-1].next_position:
        problems.append("LAST_TURN_LOOPS")
    for t in turns:
        if t.kind == "answer" and not t.hint_de:
            problems.append(f"HINT_MISSING_AT_{t.position}")
    return problems


# --------------------------------------------------------------------- topics ----


def list_topics(db: Session) -> list[dict]:
    rows = db.execute(select(DialogTopic).order_by(DialogTopic.level, DialogTopic.sort_order, DialogTopic.title_de)).scalars().all()
    counts = {tid: (n, s) for tid, n, s in db.execute(select(DialogTurn.topic_id, func.count(), func.count().filter(DialogTurn.speaker == "student")).group_by(DialogTurn.topic_id)).all()}
    return [_topic_dict(t, *counts.get(t.id, (0, 0))) for t in rows]


def get_topic(db: Session, topic_id) -> dict:
    topic = _load(db, topic_id)
    turns = list(db.execute(select(DialogTurn).where(DialogTurn.topic_id == topic.id).order_by(DialogTurn.position)).scalars())
    return {**_topic_dict(topic, len(turns), sum(1 for t in turns if t.speaker == "student")), "turn_list": [_turn_dict(t) for t in turns], "problems": readiness(db, topic)}


def _load(db: Session, topic_id) -> DialogTopic:
    try:
        topic = db.get(DialogTopic, topic_id)
    except Exception:  # noqa: BLE001 - malformed id
        topic = None
    if topic is None:
        raise HTTPException(404, "TOPIC_NOT_FOUND")
    return topic


def _check_topic_fields(data: dict) -> None:
    if "level" in data and data["level"] not in config.LEVELS:
        raise HTTPException(422, "LEVEL_INVALID")
    if "scene_key" in data and data["scene_key"] not in config.SCENES:
        raise HTTPException(422, "SCENE_UNKNOWN")
    if "slug" in data and not SLUG.match(data["slug"] or ""):
        raise HTTPException(422, "SLUG_INVALID: lower-case letters, digits and hyphens")
    if data.get("pron_config"):
        if any(k not in config.PRON_KEYS or not settings_store._valid(k, v) for k, v in data["pron_config"].items()):  # noqa: SLF001
            raise HTTPException(422, "PRON_CONFIG_INVALID")


def create_topic(db: Session, actor, data: dict) -> dict:
    _check_topic_fields(data)
    if db.execute(select(DialogTopic.id).where(DialogTopic.slug == data["slug"])).first():
        raise HTTPException(409, "SLUG_TAKEN")
    topic = DialogTopic(**{k: v for k, v in data.items() if k not in ("status",)}, status="draft")
    db.add(topic)
    _audit(db, actor, "dialog_topic_create", {"slug": topic.slug})
    db.commit()
    return get_topic(db, topic.id)


def update_topic(db: Session, actor, topic_id, data: dict) -> dict:
    topic = _load(db, topic_id)
    data = {k: v for k, v in data.items() if v is not None or k in ("pron_config", "description_de", "description_uz")}
    _check_topic_fields(data)
    if "slug" in data and data["slug"] != topic.slug:
        raise HTTPException(409, "SLUG_LOCKED: the slug identifies progress and cannot change")
    for key, value in data.items():
        setattr(topic, key, value)
    _audit(db, actor, "dialog_topic_update", {"slug": topic.slug, "fields": sorted(data)})
    db.commit()
    return get_topic(db, topic.id)


def set_status(db: Session, actor, topic_id, status: str) -> dict:
    topic = _load(db, topic_id)
    if status not in ("draft", "published"):
        raise HTTPException(422, "STATUS_INVALID")
    if status == "published":
        problems = readiness(db, topic)
        if problems:
            raise HTTPException(422, "TOPIC_NOT_READY: " + ", ".join(problems))
        topic.published_at = topic.published_at or func.now()
    topic.status = status
    _audit(db, actor, "dialog_topic_status", {"slug": topic.slug, "status": status})
    db.commit()
    return get_topic(db, topic.id)


# ---------------------------------------------------------------------- turns ----


def save_turn(db: Session, actor, topic_id, data: dict, turn_id=None) -> dict:
    topic = _load(db, topic_id)
    clean = validate_turn(data)
    position = clean.get("position")
    if not isinstance(position, int) or position < 1 or position > 200:
        raise HTTPException(422, "POSITION_INVALID")
    fields = ("position", "speaker", "kind", "text_de", "text_uz", "intent", "slot", "accepted", "pron", "hint_de", "hint_uz", "vocab", "next_position")
    values = {k: clean.get(k) for k in fields}
    values["hint_de"] = (values["hint_de"] or "").strip()[:300] or None
    values["hint_uz"] = (values["hint_uz"] or "").strip()[:300] or None
    clash = db.execute(select(DialogTurn).where(DialogTurn.topic_id == topic.id, DialogTurn.position == position)).scalar_one_or_none()
    if turn_id is None:
        if clash:
            raise HTTPException(409, "POSITION_TAKEN")
        db.add(DialogTurn(topic_id=topic.id, **values))
    else:
        turn = db.get(DialogTurn, turn_id)
        if turn is None or turn.topic_id != topic.id:
            raise HTTPException(404, "TURN_NOT_FOUND")
        if clash and clash.id != turn.id:
            raise HTTPException(409, "POSITION_TAKEN")
        has_history = db.execute(select(DialogAttempt.id).where(DialogAttempt.turn_id == turn.id).limit(1)).first()
        if has_history and (turn.speaker, turn.kind) != (values["speaker"], values["kind"]):
            raise HTTPException(409, "TURN_HAS_HISTORY: the kind of a turn with attempts cannot change")
        for key, value in values.items():
            setattr(turn, key, value)
    if topic.status == "published":
        problems = readiness(db, topic)
        if problems:
            db.rollback()
            raise HTTPException(422, "TOPIC_NOT_READY: " + ", ".join(problems))
    _audit(db, actor, "dialog_turn_save", {"slug": topic.slug, "position": position})
    db.commit()
    return get_topic(db, topic.id)


def delete_turn(db: Session, actor, topic_id, turn_id) -> dict:
    topic = _load(db, topic_id)
    turn = db.get(DialogTurn, turn_id)
    if turn is None or turn.topic_id != topic.id:
        raise HTTPException(404, "TURN_NOT_FOUND")
    if db.execute(select(DialogAttempt.id).where(DialogAttempt.turn_id == turn.id).limit(1)).first():
        raise HTTPException(409, "TURN_HAS_HISTORY: unpublish the topic instead")
    if db.execute(select(DialogSession.id).where(DialogSession.topic_id == topic.id, DialogSession.status == "active", DialogSession.position == turn.position).limit(1)).first():
        raise HTTPException(409, "TURN_IN_USE: a student is waiting at this turn")
    db.delete(turn)
    _audit(db, actor, "dialog_turn_delete", {"slug": topic.slug, "position": turn.position})
    db.commit()
    return get_topic(db, topic.id)


# ------------------------------------------------------------------ providers ----


def providers_status(db: Session) -> dict:
    """Which providers are configured (names and yes / no only - never a key, a key length or a region)."""
    cfg = settings_store.get_all(db)
    ready = providers.tts_configured()
    return {
        "tts": {"selected": cfg["tts_provider"] or settings.DIALOG_TTS_PROVIDER, "configured": ready, "chain": providers.tts_chain(cfg["tts_provider"]), "browser_fallback": True},
        "stt": {"selected": providers.stt_provider_name(cfg["stt_provider"]), "configured": {"gemini": bool(settings.GEMINI_API_KEY), "openai": bool(settings.OPENAI_API_KEY), "groq": bool(settings.GROQ_API_KEY), "vosk": vosk_stt.available()}},
        "pronunciation": {"selected": providers.pron_provider_name(cfg["pron_provider"]), "azure_configured": bool(settings.AZURE_SPEECH_KEY and settings.AZURE_SPEECH_REGION),
                          "phoneme_level": providers.pron_provider_name(cfg["pron_provider"]) == "azure"},
        "tutor": {"configured": bool(settings.GEMINI_API_KEY) and settings.DIALOG_TUTOR_ENABLED},
        "voice": tts.status(db),
    }


# ----------------------------------------------------------------------- stats ----


def stats(db: Session) -> dict:
    topics = {t.id: t for t in db.execute(select(DialogTopic)).scalars()}
    per = {}
    for topic_id, status, n, avg_score, avg_retries in db.execute(
        select(DialogSession.topic_id, DialogSession.status, func.count(), func.avg(DialogSession.score), func.avg(DialogSession.retries)).group_by(DialogSession.topic_id, DialogSession.status)
    ).all():
        row = per.setdefault(topic_id, {"started": 0, "completed": 0, "abandoned": 0, "active": 0, "avg_score": None, "avg_retries": None})
        row["started"] += n
        row[status] = n
        if status == "completed":
            row["avg_score"], row["avg_retries"] = round(float(avg_score or 0)), round(float(avg_retries or 0), 1)
    students = dict(db.execute(select(DialogProgress.topic_id, func.count(func.distinct(DialogProgress.user_id))).where(DialogProgress.completions > 0).group_by(DialogProgress.topic_id)).all())
    out = []
    for topic_id, topic in topics.items():
        row = per.get(topic_id, {"started": 0, "completed": 0, "abandoned": 0, "active": 0, "avg_score": None, "avg_retries": None})
        row["completion_rate"] = round(100 * row["completed"] / row["started"]) if row["started"] else None
        out.append({"slug": topic.slug, "title_de": topic.title_de, "level": topic.level, "status": topic.status, "students_completed": students.get(topic_id, 0), **row})
    fail_rows = db.execute(
        select(DialogTurn.topic_id, DialogAttempt.position, func.count(), func.count().filter(DialogAttempt.accepted.is_(False)))
        .join(DialogTurn, DialogTurn.id == DialogAttempt.turn_id).group_by(DialogTurn.topic_id, DialogAttempt.position)
    ).all()
    hardest = sorted(({"slug": topics[t].slug, "position": pos, "attempts": n, "failed": f, "fail_rate": round(100 * f / n)} for t, pos, n, f in fail_rows if n >= 5 and t in topics), key=lambda r: -r["fail_rate"])[:8]
    issues = Counter()
    for (rows,) in db.execute(select(DialogPronunciationAssessment.issues).where(DialogPronunciationAssessment.issues.isnot(None)).limit(5000)).all():
        for item in rows or []:
            if isinstance(item, dict) and item.get("code"):
                issues[item["code"]] += 1
    return {"topics": sorted(out, key=lambda r: (r["level"], r["slug"])), "hardest_turns": hardest, "common_issues": [{"code": c, "count": n} for c, n in issues.most_common(8)],
            "attempts_total": db.execute(select(func.count()).select_from(DialogAttempt)).scalar_one()}
