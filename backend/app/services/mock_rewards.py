"""Free Mock Modelltest rewards for completed course levels ("Free Course Completion Reward").

Business rules (all checked on the server, never trusted from the browser):
* A reward exists per course level A1–C1 (`mock_reward_rules`: level -> medal -> Modelltest product). Rules are seeded DISABLED.
* It is granted only when the student OWNS the rule's medal (`user_achievements`, awarded by app.services.achievements) AND the whole course
  of that level is completed by the LMS rule (`achievements.level_course_completed`) — a medal alone or an opened course never counts.
* One row per (student, level) (`mock_reward_entitlements`, unique): a repeated medal event, a parallel request or a re-run of the backfill
  inserts nothing (INSERT … ON CONFLICT DO NOTHING). A revoked reward is never re-granted automatically.
* The reward is no payment: no order, no receipt, no price, the payment history is never touched.
* It opens one product only (GOETHE_A1, GOETHE_A2 or MULTILEVEL, snapshot of the rule at grant time); see `vizu_pay/access.py:has_mock_reward_access`.
* Students whose course was finished before a rule was enabled get the reward only through the reviewed backfill (`backfill_plan` /
  `backfill_apply`, script `app/scripts/mock_rewards_backfill.py`) unless the rule says `grant_existing`.
* Manual grant / revoke / backfill need a reason, are Super-Admin only, are written to `mock_reward_events` and the audit log.
"""

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.achievement import Achievement, UserAchievement
from app.models.mock_reward import (
    ACTION_GRANTED,
    ACTION_REGRANTED,
    ACTION_REVOKED,
    COURSE_LEVELS,
    PRODUCT_GOETHE_A1,
    PRODUCT_GOETHE_A2,
    PRODUCT_MULTILEVEL,
    PRODUCTS,
    REWARD_TYPE_COURSE_COMPLETION,
    SOURCE_ADMIN,
    SOURCE_AUTO,
    SOURCE_BACKFILL,
    STATUS_ACTIVE,
    STATUS_REVOKED,
    MockRewardEntitlement,
    MockRewardEvent,
    MockRewardRule,
)
from app.models.student_progress import StudentProgress
from app.models.user import User
from app.services import achievements

logger = logging.getLogger(__name__)

CACHE_KEY = "vizu_pay_access:mock_reward"
MEDAL_CONDITIONS = ("LEVEL_COURSE_COMPLETED", "LEVEL_LESSONS_COMPLETED")
PRODUCT_LINKS = {PRODUCT_GOETHE_A1: "/vorbereitung/goethe-a1", PRODUCT_GOETHE_A2: "/vorbereitung/goethe-a2", PRODUCT_MULTILEVEL: "/vorbereitung/multilevel"}
PRODUCT_LABELS = {PRODUCT_GOETHE_A1: "Goethe A1 Modelltests", PRODUCT_GOETHE_A2: "Goethe A2 Modelltests", PRODUCT_MULTILEVEL: "Multilevel B1–C1 Modelltests"}
REASON_MIN, REASON_MAX = 5, 500
MAX_VALID_DAYS = 3650


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def clear_access_cache(db: Session) -> None:
    db.info.pop(CACHE_KEY, None)


def clean_reason(reason) -> str:
    text = " ".join(str(reason or "").split())
    if len(text) < REASON_MIN or len(text) > REASON_MAX:
        raise _err(422, f"REASON_REQUIRED: {REASON_MIN}–{REASON_MAX} Zeichen")
    return text


def normalize_level(level) -> str:
    code = str(level or "").strip().upper()
    if code not in COURSE_LEVELS:
        raise _err(422, f"INVALID_LEVEL: {', '.join(COURSE_LEVELS)}")
    return code


# ============================================================
# Verification + granting (automatic, idempotent)
# ============================================================

def _rule(db: Session, level: str) -> MockRewardRule | None:
    return db.scalar(select(MockRewardRule).where(MockRewardRule.course_level == level))


def _enabled_rules(db: Session) -> list[MockRewardRule]:
    return list(db.scalars(select(MockRewardRule).where(MockRewardRule.is_enabled.is_(True), MockRewardRule.achievement_id.is_not(None))))


def _owned_medal(db: Session, user_id, achievement_id) -> UserAchievement | None:
    if achievement_id is None:
        return None
    return db.scalar(select(UserAchievement).where(UserAchievement.user_id == user_id, UserAchievement.achievement_id == achievement_id))


def completion_time(db: Session, user_id, level: str) -> datetime | None:
    """When the student finished the last lesson of the level (latest `completed_at` of the level's lessons)."""
    ids = [x.id for x in achievements._level_lessons(db, level)]
    if not ids:
        return None
    return db.scalar(select(func.max(StudentProgress.completed_at)).where(
        StudentProgress.user_id == user_id, StudentProgress.lesson_id.in_(ids), StudentProgress.lesson_completed.is_(True)))


def not_eligible_reason(db: Session, user_id, rule: MockRewardRule, *, backfill: bool = False) -> str | None:
    """None = the reward may be granted now; otherwise the reason code. Checks medal ownership and the real course completion."""
    if rule.achievement_id is None:
        return "NO_MEDAL_CONFIGURED"
    if _owned_medal(db, user_id, rule.achievement_id) is None:
        return "MEDAL_NOT_EARNED"
    if not achievements.level_course_completed(db, user_id, rule.course_level):
        return "COURSE_INCOMPLETE"
    if not backfill and not rule.grant_existing and rule.enabled_at is not None:
        done = completion_time(db, user_id, rule.course_level)
        if done is None or done < rule.enabled_at:
            return "COMPLETED_BEFORE_RULE"  # the reviewed backfill decides about these students
    return None


def _expiry(rule: MockRewardRule, granted_at: datetime) -> datetime | None:
    return granted_at + timedelta(days=rule.valid_days) if rule.valid_days else None


def _record(db: Session, ent: MockRewardEntitlement, action: str, source: str, actor_id, reason: str | None) -> None:
    db.add(MockRewardEvent(id=uuid4(), entitlement_id=ent.id, user_id=ent.user_id, action=action, source=source, actor_id=actor_id, reason=reason))


def _notify_granted(db: Session, user_id, level: str, product: str | None) -> None:
    """In-app success notification (medal reward). Never breaks the grant."""
    try:
        from app.services.notification.service import create_notification

        user = db.get(User, user_id)
        uz = (getattr(user, "preferred_language", "uz") or "uz") != "de"
        label = PRODUCT_LABELS.get(product or "", "Mock Modelltests")
        if uz:
            title, msg = f"{level} kursi yakunlandi!", f"Mukofot ochildi: {label} — BEPUL. Medallar bo‘limida ko‘ring."
        else:
            title, msg = f"{level}-Kurs erfolgreich abgeschlossen!", f"Belohnung freigeschaltet: {label} — KOSTENLOS. Siehe Medaillen."
        create_notification(db, str(user_id), title, msg, "achievement", link_path="/achievements")
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("mock reward notification failed for user %s", user_id)


def _insert(db: Session, user_id, rule: MockRewardRule, source: str, actor_id, details: dict) -> MockRewardEntitlement | None:
    """INSERT … ON CONFLICT DO NOTHING on (user, level): only the request that really inserted gets the row back."""
    now = _now()
    stmt = insert(MockRewardEntitlement).values(
        id=uuid4(), user_id=user_id, achievement_id=rule.achievement_id, course_level=rule.course_level, reward_type=REWARD_TYPE_COURSE_COMPLETION,
        product=rule.product, status=STATUS_ACTIVE, source=source, granted_at=now, expires_at=_expiry(rule, now), granted_by_id=actor_id,
        details=details, created_at=now, updated_at=now,
    ).on_conflict_do_nothing(constraint="uq_mock_reward_user_level").returning(MockRewardEntitlement.id)
    new_id = db.execute(stmt).scalar()
    return db.get(MockRewardEntitlement, new_id) if new_id is not None else None


def grant_if_eligible(db: Session, user_id, rule: MockRewardRule, *, source: str = SOURCE_AUTO, actor_id=None, reason: str | None = None) -> str:
    """'granted' | 'exists' | a not-eligible reason code. Safe to call any number of times."""
    existing = db.scalar(select(MockRewardEntitlement.id).where(MockRewardEntitlement.user_id == user_id, MockRewardEntitlement.course_level == rule.course_level))
    if existing is not None:
        return "exists"  # also a REVOKED one: only a Super Admin re-activates it
    why = not_eligible_reason(db, user_id, rule, backfill=source == SOURCE_BACKFILL)
    if why is not None:
        return why
    ent = _insert(db, user_id, rule, source, actor_id, {"medal_verified": True, "course_verified": True})
    if ent is None:
        db.rollback()
        return "exists"  # a parallel request inserted it first
    _record(db, ent, ACTION_GRANTED, source, actor_id, reason)
    db.commit()
    clear_access_cache(db)
    write_audit(db, str(actor_id) if actor_id else None, "mock_reward_granted", target_user_id=str(user_id),
                details=f"level={rule.course_level} product={rule.product} source={source}")
    if source == SOURCE_AUTO:
        _notify_granted(db, user_id, rule.course_level, rule.product)
    return "granted"


def grant_for_medal(db: Session, user_id, medal: Achievement) -> list[str]:
    """Called right after a medal was awarded: the rules that point at this medal."""
    results = []
    for rule in _enabled_rules(db):
        if rule.achievement_id == medal.id:
            results.append(grant_if_eligible(db, user_id, rule))
    return results


def reconcile_user(db: Session, user_id) -> list[str]:
    """Idempotent catch-up for one student: every enabled rule whose medal the student owns but that has no reward row yet."""
    rules = _enabled_rules(db)
    if not rules:
        return []
    have = set(db.scalars(select(MockRewardEntitlement.course_level).where(MockRewardEntitlement.user_id == user_id)))
    granted = []
    for rule in rules:
        if rule.course_level not in have and grant_if_eligible(db, user_id, rule) == "granted":
            granted.append(rule.course_level)
    return granted


# ============================================================
# Access (used by vizu_pay/access.py) and the student view
# ============================================================

def product_tests(db: Session, product: str | None) -> list:
    """The published Modelltests of a product."""
    from app.models.model_test import ModelTest
    from app.services.mock_exam import goethe_a1 as goethe
    from app.services.mock_exam import goethe_a2
    from app.services.mock_exam import multilevel_exam_service as exam

    if product == PRODUCT_GOETHE_A1:
        ids = goethe.level_ids(db)
    elif product == PRODUCT_GOETHE_A2:
        ids = goethe_a2.level_ids(db)
    elif product == PRODUCT_MULTILEVEL:
        ids = exam._multilevel_level_ids(db)
    else:
        return []
    if not ids:
        return []
    return list(db.scalars(select(ModelTest).where(ModelTest.level_id.in_(ids), ModelTest.status == "PUBLISHED").order_by(ModelTest.sort_order)))


def my_rewards(db: Session, user: User) -> dict:
    """The caller's reward cards: one per configured level (enabled rule or an existing reward)."""
    now = _now()
    rows = {e.course_level: e for e in db.scalars(select(MockRewardEntitlement).where(MockRewardEntitlement.user_id == user.id))}
    items, unlocked_total = [], 0
    for rule in db.scalars(select(MockRewardRule).order_by(MockRewardRule.course_level)):
        ent = rows.get(rule.course_level)
        if not rule.is_enabled and ent is None:
            continue
        medal = db.get(Achievement, rule.achievement_id) if rule.achievement_id else None
        owned = _owned_medal(db, user.id, rule.achievement_id)
        product = ent.product if ent is not None else rule.product
        active = ent is not None and ent.status == STATUS_ACTIVE and (ent.expires_at is None or ent.expires_at > now)
        tests = len(product_tests(db, product)) if active else 0
        unlocked_total += tests
        items.append({
            "course_level": rule.course_level,
            "state": "ACTIVE" if active else "EXPIRED" if ent is not None and ent.status == STATUS_ACTIVE else "REVOKED" if ent is not None else "LOCKED",
            "reward_type": REWARD_TYPE_COURSE_COMPLETION,
            "product": product, "product_label": PRODUCT_LABELS.get(product or ""), "link": PRODUCT_LINKS.get(product or ""),
            "unlocked_tests": tests, "free": True,
            "granted_at": ent.granted_at if ent else None, "expires_at": ent.expires_at if ent else None,
            "medal": {"key": medal.key, "name_de": medal.name_de, "name_uz": medal.name_uz, "icon_preset": medal.icon_preset, "icon_color": medal.icon_color,
                      "image_url": medal.image_url, "earned": owned is not None, "awarded_at": owned.awarded_at if owned else None} if medal else None,
        })
    return {"items": items, "active_count": sum(1 for i in items if i["state"] == "ACTIVE"), "unlocked_tests": unlocked_total}


# ============================================================
# Admin
# ============================================================

def _rule_item(db: Session, rule: MockRewardRule) -> dict:
    medal = db.get(Achievement, rule.achievement_id) if rule.achievement_id else None
    counts = dict(db.execute(select(MockRewardEntitlement.status, func.count()).where(MockRewardEntitlement.course_level == rule.course_level)
                             .group_by(MockRewardEntitlement.status)).all())
    owners = db.scalar(select(func.count()).select_from(UserAchievement).where(UserAchievement.achievement_id == rule.achievement_id)) if rule.achievement_id else 0
    return {
        "course_level": rule.course_level, "is_enabled": rule.is_enabled, "grant_existing": rule.grant_existing, "enabled_at": rule.enabled_at,
        "product": rule.product, "product_label": PRODUCT_LABELS.get(rule.product or ""), "valid_days": rule.valid_days,
        "published_tests": len(product_tests(db, rule.product)),
        "medal": {"id": str(medal.id), "key": medal.key, "name_de": medal.name_de, "name_uz": medal.name_uz, "is_active": medal.is_active,
                  "condition_type": medal.condition_type, "owners": owners} if medal else None,
        "active": counts.get(STATUS_ACTIVE, 0), "revoked": counts.get(STATUS_REVOKED, 0),
    }


def admin_rules(db: Session) -> dict:
    items = [_rule_item(db, r) for r in db.scalars(select(MockRewardRule).order_by(MockRewardRule.course_level))]
    medals = [{"id": str(a.id), "key": a.key, "name_de": a.name_de, "condition_type": a.condition_type, "condition_params": a.condition_params, "is_active": a.is_active}
              for a in db.scalars(select(Achievement).where(Achievement.condition_type.in_(MEDAL_CONDITIONS)).order_by(Achievement.order_index, Achievement.key))]
    return {"rules": items, "medals": medals, "products": [{"code": p, "label": PRODUCT_LABELS[p]} for p in PRODUCTS]}


def update_rule(db: Session, level: str, data: dict, actor: User, ip: str | None = None) -> dict:
    level = normalize_level(level)
    rule = _rule(db, level)
    if rule is None:
        raise _err(404, "RULE_NOT_FOUND")
    before = _rule_item(db, rule)
    if "achievement_id" in data:
        raw = data["achievement_id"]
        if raw in (None, ""):
            rule.achievement_id = None
        else:
            try:
                medal = db.get(Achievement, UUID(str(raw)))
            except ValueError:
                medal = None
            params = (medal.condition_params or {}) if medal else {}
            if medal is None or medal.condition_type not in MEDAL_CONDITIONS or params.get("level") != level:
                raise _err(422, f"INVALID_MEDAL: a medal whose condition is a completed course of {level}")
            rule.achievement_id = medal.id
    if "product" in data:
        if data["product"] not in (None, *PRODUCTS):
            raise _err(422, f"INVALID_PRODUCT: {', '.join(PRODUCTS)}")
        rule.product = data["product"]
    if "grant_existing" in data:
        if not isinstance(data["grant_existing"], bool):
            raise _err(422, "INVALID_FLAG: grant_existing true / false")
        rule.grant_existing = data["grant_existing"]
    if "valid_days" in data:
        v = data["valid_days"]
        if v is not None and (not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= MAX_VALID_DAYS):
            raise _err(422, f"INVALID_VALID_DAYS: 1–{MAX_VALID_DAYS} or empty (permanent)")
        rule.valid_days = v
    if "is_enabled" in data:
        if not isinstance(data["is_enabled"], bool):
            raise _err(422, "INVALID_FLAG: is_enabled true / false")
        if data["is_enabled"] and rule.achievement_id is None:
            raise _err(422, "MEDAL_REQUIRED: choose the medal first")
        if data["is_enabled"] and not rule.is_enabled:
            rule.enabled_at = _now()  # students who finished earlier need the reviewed backfill (or grant_existing)
        rule.is_enabled = data["is_enabled"]
    rule.updated_by_id = actor.id
    db.commit()
    after = _rule_item(db, rule)
    write_audit(db, str(actor.id), "mock_reward_rule_updated", ip_address=ip,
                details=json.dumps({"before": before, "after": after}, default=str)[:4000])
    return after


def _entitlement_item(ent: MockRewardEntitlement, user: User | None, medal: Achievement | None, now: datetime) -> dict:
    active = ent.status == STATUS_ACTIVE and (ent.expires_at is None or ent.expires_at > now)
    name = " ".join(x for x in ((user.first_name if user else None), (user.last_name if user else None)) if x) or (user.username if user else "")
    return {
        "id": str(ent.id), "user_id": str(ent.user_id), "name": name, "email": user.email if user else None,
        "course_level": ent.course_level, "reward_type": ent.reward_type, "product": ent.product, "product_label": PRODUCT_LABELS.get(ent.product or ""),
        "status": ent.status, "effective": active, "source": ent.source, "granted_at": ent.granted_at, "expires_at": ent.expires_at,
        "revoked_at": ent.revoked_at, "revocation_reason": ent.revocation_reason, "details": ent.details,
        "medal": {"key": medal.key, "name_de": medal.name_de} if medal else None,
    }


def admin_list(db: Session, q: str | None, level: str | None, status: str | None, page: int, size: int) -> dict:
    page, size = max(page, 1), min(max(size, 1), 100)
    query = (select(MockRewardEntitlement, User, Achievement).join(User, User.id == MockRewardEntitlement.user_id)
             .outerjoin(Achievement, Achievement.id == MockRewardEntitlement.achievement_id))
    if level:
        query = query.where(MockRewardEntitlement.course_level == normalize_level(level))
    if status:
        if status not in (STATUS_ACTIVE, STATUS_REVOKED):
            raise _err(422, "INVALID_STATUS")
        query = query.where(MockRewardEntitlement.status == status)
    term = " ".join((q or "").split())[:80]
    if term:
        like = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"  # wildcards in the term are literal
        query = query.where(or_(User.email.ilike(like, escape="\\"), User.username.ilike(like, escape="\\"),
                                User.first_name.ilike(like, escape="\\"), User.last_name.ilike(like, escape="\\")))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(query.order_by(MockRewardEntitlement.granted_at.desc()).offset((page - 1) * size).limit(size)).all()
    now = _now()
    return {"total": total, "page": page, "size": size, "items": [_entitlement_item(e, u, m, now) for e, u, m in rows]}


def admin_user(db: Session, user_id) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise _err(404, "USER_NOT_FOUND")
    now = _now()
    medals = db.execute(select(UserAchievement, Achievement).join(Achievement, Achievement.id == UserAchievement.achievement_id)
                        .where(UserAchievement.user_id == user_id).order_by(UserAchievement.awarded_at)).all()
    ents = db.execute(select(MockRewardEntitlement, Achievement).outerjoin(Achievement, Achievement.id == MockRewardEntitlement.achievement_id)
                      .where(MockRewardEntitlement.user_id == user_id).order_by(MockRewardEntitlement.course_level)).all()
    events = db.scalars(select(MockRewardEvent).where(MockRewardEvent.user_id == user_id).order_by(MockRewardEvent.created_at.desc()).limit(100)).all()
    return {
        "user": {"id": str(user.id), "name": " ".join(x for x in (user.first_name, user.last_name) if x) or user.username, "email": user.email},
        "medals": [{"key": a.key, "name_de": a.name_de, "awarded_at": ua.awarded_at} for ua, a in medals],
        "rewards": [_entitlement_item(e, user, a, now) for e, a in ents],
        "unlocked_levels": sorted({e.course_level for e, _ in ents if e.status == STATUS_ACTIVE and (e.expires_at is None or e.expires_at > now)}),
        "events": [{"action": ev.action, "source": ev.source, "reason": ev.reason, "actor_id": str(ev.actor_id) if ev.actor_id else None, "at": ev.created_at} for ev in events],
    }


def manual_grant(db: Session, actor: User, user_id, level: str, reason: str, expires_in_days: int | None = None, ip: str | None = None) -> dict:
    """A Super Admin grants a reward by hand (reason required). The medal / course checks are reported in `details` but not required — the
    admin decides. An already ACTIVE reward is refused; a REVOKED one is re-activated (history stays)."""
    level = normalize_level(level)
    reason = clean_reason(reason)
    if expires_in_days is not None and (not isinstance(expires_in_days, int) or isinstance(expires_in_days, bool) or not 1 <= expires_in_days <= MAX_VALID_DAYS):
        raise _err(422, f"INVALID_EXPIRY: 1–{MAX_VALID_DAYS} days or empty (permanent)")
    user = db.get(User, user_id)
    if user is None:
        raise _err(404, "USER_NOT_FOUND")
    rule = _rule(db, level)
    if rule is None:
        raise _err(404, "RULE_NOT_FOUND")
    now = _now()
    expires = now + timedelta(days=expires_in_days) if expires_in_days else _expiry(rule, now)
    details = {"manual": True, "medal_owned": _owned_medal(db, user_id, rule.achievement_id) is not None,
               "course_completed": achievements.level_course_completed(db, user_id, level)}
    ent = db.scalar(select(MockRewardEntitlement).where(MockRewardEntitlement.user_id == user_id, MockRewardEntitlement.course_level == level).with_for_update())
    if ent is not None and ent.status == STATUS_ACTIVE:
        raise _err(409, "ALREADY_GRANTED")
    if ent is None:
        ent = _insert(db, user_id, rule, SOURCE_ADMIN, actor.id, details)
        if ent is None:
            db.rollback()
            raise _err(409, "ALREADY_GRANTED")
        ent.expires_at = expires
        ent.achievement_id = rule.achievement_id if details["medal_owned"] else None  # no medal, no medal link: the admin's decision stands alone
        action = ACTION_GRANTED
    else:
        ent.status, ent.source, ent.product = STATUS_ACTIVE, SOURCE_ADMIN, rule.product
        ent.achievement_id = rule.achievement_id if details["medal_owned"] else None
        ent.granted_at, ent.expires_at, ent.granted_by_id = now, expires, actor.id
        ent.revoked_at = ent.revoked_by_id = ent.revocation_reason = None
        ent.details = details
        action = ACTION_REGRANTED
    _record(db, ent, action, SOURCE_ADMIN, actor.id, reason)
    db.commit()
    clear_access_cache(db)
    write_audit(db, str(actor.id), "mock_reward_manual_grant", target_user_id=str(user_id), ip_address=ip,
                details=f"level={level} product={ent.product} action={action} reason={reason}")
    return _entitlement_item(ent, user, db.get(Achievement, ent.achievement_id) if ent.achievement_id else None, now)


def revoke(db: Session, actor: User, entitlement_id, reason: str, ip: str | None = None) -> dict:
    reason = clean_reason(reason)
    ent = db.scalar(select(MockRewardEntitlement).where(MockRewardEntitlement.id == entitlement_id).with_for_update())
    if ent is None:
        raise _err(404, "REWARD_NOT_FOUND")
    if ent.status != STATUS_ACTIVE:
        raise _err(409, "ALREADY_REVOKED")
    ent.status, ent.revoked_at, ent.revoked_by_id, ent.revocation_reason = STATUS_REVOKED, _now(), actor.id, reason
    _record(db, ent, ACTION_REVOKED, SOURCE_ADMIN, actor.id, reason)
    db.commit()
    clear_access_cache(db)
    write_audit(db, str(actor.id), "mock_reward_revoked", target_user_id=str(ent.user_id), ip_address=ip,
                details=f"level={ent.course_level} product={ent.product} reason={reason}")
    return _entitlement_item(ent, db.get(User, ent.user_id), db.get(Achievement, ent.achievement_id) if ent.achievement_id else None, _now())


def history(db: Session, entitlement_id) -> list[dict]:
    if db.get(MockRewardEntitlement, entitlement_id) is None:
        raise _err(404, "REWARD_NOT_FOUND")
    rows = db.scalars(select(MockRewardEvent).where(MockRewardEvent.entitlement_id == entitlement_id).order_by(MockRewardEvent.created_at)).all()
    return [{"action": e.action, "source": e.source, "reason": e.reason, "actor_id": str(e.actor_id) if e.actor_id else None, "at": e.created_at} for e in rows]


# ============================================================
# Backfill for students who finished before a rule existed (dry-run first)
# ============================================================

def backfill_plan(db: Session) -> dict:
    """Read-only: medal holders of every ENABLED rule who have no reward row yet and whose course is really completed. Nothing is written."""
    levels, pairs = [], []
    for rule in _enabled_rules(db):
        holders = list(db.scalars(select(UserAchievement.user_id).where(UserAchievement.achievement_id == rule.achievement_id)))
        have = set(db.scalars(select(MockRewardEntitlement.user_id).where(MockRewardEntitlement.course_level == rule.course_level)))
        eligible, incomplete = [], 0
        for uid in holders:
            if uid in have:
                continue
            if achievements.level_course_completed(db, uid, rule.course_level):
                eligible.append(uid)
            else:
                incomplete += 1
        pairs += [(str(u), rule.course_level) for u in eligible]
        levels.append({"course_level": rule.course_level, "product": rule.product, "medal_holders": len(holders), "already_rewarded": len(have & set(holders)),
                       "eligible": len(eligible), "medal_but_course_incomplete": incomplete})
    plan_id = hashlib.sha1(json.dumps(sorted(pairs)).encode()).hexdigest()[:12]
    return {"plan_id": plan_id, "total_eligible": len(pairs), "levels": levels, "pairs": sorted(pairs)}


def backfill_apply(db: Session, plan_id: str, actor: User, reason: str, ip: str | None = None) -> dict:
    """Applies exactly the reviewed plan (the id must match the plan recomputed now); idempotent, never touches payments or paid access."""
    reason = clean_reason(reason)
    plan = backfill_plan(db)
    if plan_id != plan["plan_id"]:
        raise _err(409, "PLAN_CHANGED: run the plan again and review it")
    granted = 0
    for uid, level in plan["pairs"]:
        rule = _rule(db, level)
        if rule is not None and grant_if_eligible(db, UUID(uid), rule, source=SOURCE_BACKFILL, actor_id=actor.id, reason=reason) == "granted":
            granted += 1
    write_audit(db, str(actor.id) if actor.id else None, "mock_reward_backfill_applied", ip_address=ip, details=f"plan={plan_id} eligible={plan['total_eligible']} granted={granted} reason={reason}")
    return {"plan_id": plan_id, "eligible": plan["total_eligible"], "granted": granted}
