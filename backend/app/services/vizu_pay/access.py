from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import object_session

from app.core.security.roles import UserRole
from app.models.lesson import Lesson
from app.models.module import Module
from app.models.subscription_order import SubscriptionOrder
from app.models.user import User

from .offers import free_lessons, level_available, level_purchasable, level_sales_enabled, offer_codes, offer_levels
from .plans import STATUS_APPROVED


def is_user_premium(user: User | None) -> bool:
    """Single source of truth for "does this user currently have Premium".
    Legacy time-based Premium (no longer sold, see offers.py); still
    honoured everywhere access is gated (mock tests, level content,
    status) so a future change to what Premium means only happens here."""
    if user is None:
        return False
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return bool(user.premium_until and user.premium_until > now)


def has_premium_bypass(user: User | None) -> bool:
    """Admin/staff roles always get through a Premium gate — they need to
    review content regardless of subscription state."""
    return user is not None and user.role in UserRole.ADMIN_PANEL_ROLES


def is_free_model_test(model_test) -> bool:
    """Business rule (other providers): "Modelltest 1" (the lowest sort_order in its level)
    is free; every other model test in that level requires Premium. Multilevel and Goethe
    Modelltests have their own first-attempt rule handled by can_access_model_test."""
    return model_test.sort_order == 1


def is_multilevel_model_test(model_test) -> bool:
    """A Modelltest of the Vorbereitung Multilevel level ("Multilevel B1–C1" — identified by its title like
    multilevel_exam_service.is_multilevel_test, so the gate is never looser than the exam mode)."""
    from app.services.mock_exam.multilevel_service import LEVEL_TITLE

    level = getattr(model_test, "level", None)
    return bool(level is not None and level.title == LEVEL_TITLE)


def is_goethe_a1_model_test(model_test) -> bool:
    """A Modelltest of the Goethe A1 preparation level."""
    level = getattr(model_test, "level", None)
    provider = getattr(level, "provider", None) if level is not None else None
    return bool(level is not None and level.level == "A1"
                and getattr(provider, "code", None) == "GOETHE")


def is_goethe_a2_model_test(model_test) -> bool:
    """A Modelltest of the Goethe A2 preparation level."""
    level = getattr(model_test, "level", None)
    provider = getattr(level, "provider", None) if level is not None else None
    return bool(level is not None and level.level == "A2"
                and getattr(provider, "code", None) == "GOETHE")


def is_goethe_b1_model_test(model_test) -> bool:
    """A Modelltest of the Goethe B1 preparation level."""
    level = getattr(model_test, "level", None)
    provider = getattr(level, "provider", None) if level is not None else None
    return bool(level is not None and level.level == "B1"
                and getattr(provider, "code", None) == "GOETHE")


def has_free_goethe_or_multilevel_attempt(model_test, user: User | None) -> bool:
    """Modelltest 1 may be started once without payment. An already running first
    attempt stays open, while a completed, submitted or second start is paid."""
    if user is None or model_test is None or model_test.sort_order != 1:
        return False
    session = object_session(model_test)
    if session is None:
        return False
    from sqlalchemy import select
    from app.models.mock_test_attempt import MockTestAttempt, STATUS_CANCELLED

    attempts = list(session.scalars(
        select(MockTestAttempt).where(
            MockTestAttempt.model_test_id == model_test.id,
            MockTestAttempt.user_id == user.id,
            MockTestAttempt.status != STATUS_CANCELLED,
        ).order_by(MockTestAttempt.started_at)
    ))
    if not attempts:
        return True
    return len(attempts) == 1 and attempts[0].status == "IN_PROGRESS"


def has_multilevel_premium(user: User | None) -> bool:
    """An active Multilevel Modelltest Premium entitlement (paid + approved, or a 100 % approved promo) — see vizu_pay/multilevel_premium.py.
    Legacy time-based Premium does not open it."""
    if user is None:
        return False
    cache = _session_cache(user, "ml_premium")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return False
        from app.models.user_entitlement import PRODUCT_MULTILEVEL_PREMIUM, UserEntitlement

        now = datetime.now(timezone.utc)
        row = session.execute(
            select(UserEntitlement.id).where(
                UserEntitlement.user_id == user.id, UserEntitlement.product == PRODUCT_MULTILEVEL_PREMIUM, UserEntitlement.revoked_at.is_(None),
                (UserEntitlement.expires_at.is_(None)) | (UserEntitlement.expires_at > now),
            ).limit(1)
        ).first()
        cache[key] = row is not None
    return cache[key]


def has_goethe_a1_entitlement(user: User | None) -> bool:
    """An active "Goethe A1 Modelltest" purchase (approved by the Super Admin) — see vizu_pay/goethe_a1_product.py. An owned A1 course opens the tests too
    (can_access_model_test)."""
    if user is None:
        return False
    cache = _session_cache(user, "ga1_entitlement")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return False
        from app.models.user_entitlement import PRODUCT_GOETHE_A1, UserEntitlement

        now = datetime.now(timezone.utc)
        row = session.execute(
            select(UserEntitlement.id).where(
                UserEntitlement.user_id == user.id, UserEntitlement.product == PRODUCT_GOETHE_A1, UserEntitlement.revoked_at.is_(None),
                (UserEntitlement.expires_at.is_(None)) | (UserEntitlement.expires_at > now),
            ).limit(1)
        ).first()
        cache[key] = row is not None
    return cache[key]


def has_goethe_a2_entitlement(user: User | None) -> bool:
    """An active "Goethe A2 Modelltest" purchase (approved by the Super Admin) — see vizu_pay/goethe_a2_product.py. An owned A2 course opens the tests too
    (can_access_model_test)."""
    if user is None:
        return False
    cache = _session_cache(user, "ga2_entitlement")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return False
        from app.models.user_entitlement import PRODUCT_GOETHE_A2, UserEntitlement

        now = datetime.now(timezone.utc)
        row = session.execute(
            select(UserEntitlement.id).where(
                UserEntitlement.user_id == user.id, UserEntitlement.product == PRODUCT_GOETHE_A2, UserEntitlement.revoked_at.is_(None),
                (UserEntitlement.expires_at.is_(None)) | (UserEntitlement.expires_at > now),
            ).limit(1)
        ).first()
        cache[key] = row is not None
    return cache[key]


def has_goethe_b1_entitlement(user: User | None) -> bool:
    """An active "Goethe B1 Modelltest" purchase (approved by the Super Admin) — see vizu_pay/goethe_b1_product.py. An owned B1 course opens the tests too
    (can_access_model_test)."""
    if user is None:
        return False
    cache = _session_cache(user, "gb1_entitlement")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return False
        from app.models.user_entitlement import PRODUCT_GOETHE_B1, UserEntitlement

        now = datetime.now(timezone.utc)
        row = session.execute(
            select(UserEntitlement.id).where(
                UserEntitlement.user_id == user.id, UserEntitlement.product == PRODUCT_GOETHE_B1, UserEntitlement.revoked_at.is_(None),
                (UserEntitlement.expires_at.is_(None)) | (UserEntitlement.expires_at > now),
            ).limit(1)
        ).first()
        cache[key] = row is not None
    return cache[key]


def mock_reward_products(user: User | None) -> set:
    """Mock Modelltest products opened for free by the student's completed courses ("Free Course Completion Reward", services/mock_rewards.py):
    an ACTIVE, unexpired reward row whose medal the student still owns (a manual Super-Admin grant has no medal). Never a payment. Cached per session."""
    if user is None:
        return set()
    cache = _session_cache(user, "mock_reward")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return set()
        from app.models.achievement import UserAchievement
        from app.models.mock_reward import STATUS_ACTIVE, MockRewardEntitlement

        now = datetime.now(timezone.utc)
        owned = select(UserAchievement.id).where(UserAchievement.user_id == user.id, UserAchievement.achievement_id == MockRewardEntitlement.achievement_id).exists()
        cache[key] = set(session.scalars(
            select(MockRewardEntitlement.product).where(
                MockRewardEntitlement.user_id == user.id, MockRewardEntitlement.status == STATUS_ACTIVE, MockRewardEntitlement.product.is_not(None),
                (MockRewardEntitlement.expires_at.is_(None)) | (MockRewardEntitlement.expires_at > now),
                (MockRewardEntitlement.achievement_id.is_(None)) | owned,
            ).distinct()))
    return set(cache[key])


def has_mock_reward_access(model_test, user: User | None) -> bool:
    """The test belongs to a product the student's completion rewards open (Goethe A1, Goethe A2 or Multilevel); the level is matched by the product, so a
    reward never opens another one."""
    if user is None:
        return False
    from app.models.mock_reward import PRODUCT_GOETHE_A1, PRODUCT_GOETHE_A2, PRODUCT_MULTILEVEL

    product = (PRODUCT_GOETHE_A1 if is_goethe_a1_model_test(model_test) else PRODUCT_GOETHE_A2 if is_goethe_a2_model_test(model_test)
               else PRODUCT_MULTILEVEL if is_multilevel_model_test(model_test) else None)
    return product is not None and product in mock_reward_products(user)


def multilevel_group_levels(user: User | None) -> set:
    """Vorbereitung levels (mock_exam_levels.id) opened by the user's groups: an ACTIVE student membership in an ACTIVE group linked to the level
    (study_groups.mock_exam_level_id, set by a SUPER_ADMIN). Owner 2026-11-28: a Multilevel group opens all its Modelltests without the Premium;
    leaving / removal / pausing, archiving or blocking the group closes them again. Cached per session."""
    if user is None:
        return set()
    cache = _session_cache(user, "ml_group_levels")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return set()
        from app.models.study_group import GROUP_ACTIVE, MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember

        cache[key] = set(session.scalars(
            select(StudyGroup.mock_exam_level_id).join(StudyGroupMember, StudyGroupMember.group_id == StudyGroup.id).where(
                StudyGroupMember.user_id == user.id, StudyGroupMember.role == MEMBER_STUDENT, StudyGroupMember.status == MEMBER_ACTIVE,
                StudyGroup.status == GROUP_ACTIVE, StudyGroup.mock_exam_level_id.is_not(None)).distinct()))
    return set(cache[key])


def can_access_model_test(model_test, user: User | None) -> bool:
    if has_premium_bypass(user):
        return True
    if is_goethe_a1_model_test(model_test):
        return user is not None and (
            has_free_goethe_or_multilevel_attempt(model_test, user)
            or owns_level(user, "A1")  # the A1 course includes the preparation for free
            or has_goethe_a1_entitlement(user)  # or the separate Goethe A1 Modelltest purchase (29 000 UZS)
            or has_mock_reward_access(model_test, user)  # or the free A1 course-completion reward
        )
    if is_goethe_a2_model_test(model_test):
        # Modelltest 1: only the first attempt is free; 2–10: the A2 course or the separate Goethe A2 Modelltest purchase (29 000 UZS).
        return user is not None and (
            has_free_goethe_or_multilevel_attempt(model_test, user)
            or owns_level(user, "A2")
            or has_goethe_a2_entitlement(user)
            or has_mock_reward_access(model_test, user)  # or the free A2 course-completion reward
        )
    if is_goethe_b1_model_test(model_test):
        # Modelltest 1: only the first attempt is free; 2–10: the B1 course or the separate Goethe B1 Modelltest purchase (29 000 UZS). No medal
        # reward opens these (the B1 medal is mapped to the Multilevel tests).
        return user is not None and (
            has_free_goethe_or_multilevel_attempt(model_test, user)
            or owns_level(user, "B1")
            or has_goethe_b1_entitlement(user)
        )
    if is_multilevel_model_test(model_test):
        # Modelltest 1: only the student's first attempt is free.
        # Modelltest 2–10: the Premium / linked active Multilevel group is required.
        return user is not None and (
            (model_test.sort_order == 1 and has_free_goethe_or_multilevel_attempt(model_test, user))
            or has_multilevel_premium(user)
            or model_test.level_id in multilevel_group_levels(user)
            or has_mock_reward_access(model_test, user)  # or a free B1 / B2 / C1 course-completion reward
        )
    return is_free_model_test(model_test) or is_user_premium(user)


# ----------------------------------------------------------------------
# Lessons — Angebote model
# ----------------------------------------------------------------------
# Only the FIRST lesson of every course is free (offers.free_lessons(), default
# 1, set in Admin -> Angebote; a "Tez orada" level has none). "First" = the
# course's first lesson(s) in the same order students see
# (Module.order_index, then Lesson.number) — not `Lesson.number == 1`, which
# repeats per module. Everything else needs one of:
#   * an APPROVED Angebote order covering the lesson's course level,
#   * legacy time-based Premium (premium_until) — existing subscribers keep
#     their full access,
#   * a staff role (content review).
# Lookups are cached in `Session.info` so a lesson list costs one query per
# course / per user, not one per lesson.


def _session_cache(obj, name: str) -> dict:
    try:
        session = object_session(obj)
    except Exception:  # not an ORM instance (e.g. a test double)
        return {}
    info = getattr(session, "info", None)
    if not isinstance(info, dict):
        return {}
    return info.setdefault(f"vizu_pay_access:{name}", {})


def _course_of(lesson) -> tuple[str | None, str | None]:
    """(course_id, course level) for a lesson, cached per module."""
    cache = _session_cache(lesson, "module_course")
    key = str(lesson.module_id)
    if key not in cache:
        module = getattr(lesson, "module", None)
        course = getattr(module, "course", None) if module is not None else None
        cache[key] = (str(course.id), course.level) if course is not None else (None, None)
    return cache[key]


def _first_lesson_ids(lesson, course_id: str, n: int) -> set[str]:
    cache = _session_cache(lesson, "first_lessons")
    key = f"{course_id}:{n}"
    if key not in cache:
        session = object_session(lesson)
        rows = session.execute(
            select(Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
            .order_by(Module.order_index, Module.number, Lesson.number)
            .limit(n)
        ).scalars().all() if n > 0 else []
        cache[key] = {str(r) for r in rows}
    return cache[key]


def is_free_lesson(lesson) -> bool:
    """True for the first `free_lessons` lessons of its course (default 1 —
    "faqat 1-dars bepul", set in Admin -> Angebote) of an available level.
    `Lesson.is_free` is no override."""
    course_id, level = _course_of(lesson)
    if course_id is None or not level_available(level):
        return False
    return str(lesson.id) in _first_lesson_ids(lesson, course_id, free_lessons())


def owned_levels(user: User | None) -> set[str]:
    """CEFR levels unlocked by currently active, approved course orders."""
    if user is None:
        return set()
    cache = _session_cache(user, "owned_levels")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return set()
        now = datetime.now(timezone.utc)
        rows = session.execute(
            select(SubscriptionOrder.plan, SubscriptionOrder.included_levels).where(
                SubscriptionOrder.user_id == user.id,
                SubscriptionOrder.status == STATUS_APPROVED,
                SubscriptionOrder.plan.in_(list(offer_codes())),
                SubscriptionOrder.access_start_date <= now,
                SubscriptionOrder.access_end_date > now,
            )
        ).all()
        levels: set[str] = set()
        for plan, included in rows:
            # the levels fixed at checkout; older orders: the package's levels
            levels.update(included if included else offer_levels(plan))
        cache[key] = levels
    return set(cache[key])


def owns_level(user: User | None, level: str | None) -> bool:
    return bool(level) and level in owned_levels(user)


def group_level_windows(user: User | None) -> dict[str, datetime]:
    """{level: end of the access} of the video courses opened by the user's groups right now (owner 2026-12-09): an ACTIVE student membership in an ACTIVE
    group that is still set to that level, inside the window written by services/study_groups/level_access (the level's usual term, never extended).
    No purchase is involved, so `owned_levels` / `owns_level` (checkout, VC discounts, "already owned") are NOT changed. Cached per session."""
    if user is None or getattr(user, "id", None) is None:  # no user / a test double: nothing is opened by a group
        return {}
    cache = _session_cache(user, "group_level_windows")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return {}
        from app.models.group_level_access import StudyGroupLevelAccess as Window
        from app.models.study_group import GROUP_ACTIVE, MEMBER_ACTIVE, MEMBER_STUDENT, StudyGroup, StudyGroupMember

        now = datetime.now(timezone.utc)
        rows = session.execute(
            select(Window.level, func.max(Window.ends_at))
            .join(StudyGroupMember, (StudyGroupMember.group_id == Window.group_id) & (StudyGroupMember.user_id == Window.user_id))
            .join(StudyGroup, StudyGroup.id == Window.group_id)
            .where(Window.user_id == user.id, StudyGroupMember.role == MEMBER_STUDENT, StudyGroupMember.status == MEMBER_ACTIVE,
                   StudyGroup.status == GROUP_ACTIVE, StudyGroup.mock_exam_level_id.is_(None), StudyGroup.level == Window.level,
                   Window.starts_at <= now, Window.ends_at > now)
            .group_by(Window.level)
        ).all()
        cache[key] = {level: end for level, end in rows}
    return dict(cache[key])


def group_levels(user: User | None) -> set[str]:
    return set(group_level_windows(user))


def _course_order_windows(user: User) -> list[tuple[set[str], datetime | None, datetime | None]]:
    """(levels, access_start, access_end) of every APPROVED course / package order of the user (active or not), cached per session."""
    cache = _session_cache(user, "order_windows")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return []
        rows = session.execute(
            select(SubscriptionOrder.plan, SubscriptionOrder.included_levels, SubscriptionOrder.access_start_date, SubscriptionOrder.access_end_date)
            .where(SubscriptionOrder.user_id == user.id, SubscriptionOrder.status == STATUS_APPROVED,
                   SubscriptionOrder.plan.in_(list(offer_codes())))
        ).all()
        cache[key] = [(set(included if included else offer_levels(plan)), start, end) for plan, included, start, end in rows]
    return cache[key]


def level_access_window(user: User | None, level: str | None) -> dict:
    """When the student's own purchase of a level ends — what the course card shows (owner 2026-11-25: access stays time-limited,
    but the student must see why a bought course is closed):
      * access_until — the latest end of an ACTIVE approved order covering the level (None: no active order);
      * expired_at   — only when no order is active: the end of the latest expired order covering the level (the "bought, but the
        access period is over" case, shown with a renew button instead of the plain purchase prompt).
    Presentation only: can_access_lesson stays the one rule."""
    out = {"access_until": None, "expired_at": None}
    if user is None or not level:
        return out
    now = datetime.now(timezone.utc)
    active_ends, expired_ends = [], []
    for levels, start, end in _course_order_windows(user):
        if level not in levels or start is None or end is None:
            continue
        if start <= now < end:
            active_ends.append(end)
        elif end <= now:
            expired_ends.append(end)
    group_end = group_level_windows(user).get(level)
    if group_end is not None:
        active_ends.append(group_end)
    if active_ends:
        out["access_until"] = max(active_ends)
    elif expired_ends:
        out["expired_at"] = max(expired_ends)
    return out


def level_payment_state(user: User | None, level: str | None) -> dict | None:
    """The student's latest course payment request that covers this level and did not (yet) open it — what the course card shows next to the
    enroll button: PENDING (being checked), REJECTED / FAILED / EXPIRED (failed, try again), CANCELLED, REFUNDED. None: no request, or the
    latest one was approved. Presentation only: access follows can_access_lesson."""
    if user is None or not level:
        return None
    cache = _session_cache(user, "course_requests")
    key = str(user.id)
    if key not in cache:
        session = object_session(user)
        if session is None:
            return None
        rows = session.execute(
            select(SubscriptionOrder.id, SubscriptionOrder.plan, SubscriptionOrder.included_levels, SubscriptionOrder.status)
            .where(SubscriptionOrder.user_id == user.id, SubscriptionOrder.plan.in_(list(offer_codes())))
            .order_by(SubscriptionOrder.created_at.desc())
        ).all()
        cache[key] = [(oid, set(included if included else offer_levels(plan)), status) for oid, plan, included, status in rows]
    for oid, levels, status in cache[key]:
        if level in levels:
            return None if status == STATUS_APPROVED else {"status": status, "order_id": str(oid)}
    return None


def lesson_level(lesson) -> str | None:
    return _course_of(lesson)[1]


def is_level_coming_soon(lesson) -> bool:
    """The lesson's level is not available yet ("Tez orada", B2 / C1)."""
    _, level = _course_of(lesson)
    return level is not None and not level_available(level)


def is_level_sales_closed(lesson) -> bool:
    """The lesson's level is available but no ACTIVE package opens it (nothing to buy yet). Since 2026-11-14 the package
    status decides this, not the old per-level "Verkauf" flag (that one only gates legacy Premium, see below)."""
    _, level = _course_of(lesson)
    return level is not None and level_available(level) and not level_purchasable(level)


def can_access_level_content(user: User | None, level: str | None) -> bool:
    """Paid content of a whole level (book PDFs, ...) — same rule as a paid
    lesson in can_access_lesson: staff; a level not approved for sale only
    for an APPROVED order naming it; otherwise legacy Premium or an order."""
    if has_premium_bypass(user):
        return True
    if level and not level_sales_enabled(level):
        return owns_level(user, level)
    return is_user_premium(user) or owns_level(user, level)


def can_access_lesson(user: User | None, lesson) -> bool:
    if has_premium_bypass(user):
        return True
    # a "Tez orada" level opens for nobody — not with legacy Premium, not with
    # the A1 → C1 package — until the admin makes it available
    if is_level_coming_soon(lesson):
        return False
    if is_free_lesson(lesson):
        return True
    _, level = _course_of(lesson)
    # the video course of the level a group is set to: open for its active students for the usual term (owner 2026-12-09)
    if level in group_levels(user):
        return True
    # a level not approved for sale: its paid lessons open only for an APPROVED
    # order that names the level (bought before the freeze) — legacy Premium
    # (all-access subscription) does not open them; re-approving the level
    # restores every access at once, nothing is deleted
    if not level_sales_enabled(level):
        return owns_level(user, level)
    if is_user_premium(user):
        return True
    return owns_level(user, level)
