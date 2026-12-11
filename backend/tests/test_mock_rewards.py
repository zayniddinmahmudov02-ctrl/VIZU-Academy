"""Free Mock Modelltest rewards for completed course levels (services/mock_rewards.py, vizu_pay/access.py:has_mock_reward_access).

Against PostgreSQL (VIZU_WB_TEST_DB_URL): a private course per level A1–C1 (the real lesson query is replaced by it), the five seeded medals
`level-a1` … `level-c1` and their disabled rules (migration e1f6b3a9c8d4). The Modelltests are stand-ins (the access rule only looks at provider /
level title / sort order). Everything the tests change is restored in tearDownClass."""

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
LEVELS = ("A1", "A2", "B1", "B2", "C1")
PRODUCT_OF = {"A1": "GOETHE_A1", "A2": "GOETHE_A2", "B1": "MULTILEVEL", "B2": "MULTILEVEL", "C1": "MULTILEVEL"}


class TestRoutes(unittest.TestCase):
    def test_every_admin_reward_route_is_super_admin_only(self):
        from app.api.achievements.router import admin_router
        from app.api.dependencies.auth import require_super_admin

        routes = [r for r in admin_router.routes if "/mock-rewards" in r.path]
        self.assertGreaterEqual(len(routes), 8)
        for route in routes:
            deps = {d.call for d in route.dependant.dependencies}
            self.assertIn(require_super_admin, deps, route.path)

    def test_student_route_needs_a_login_and_has_no_user_parameter(self):
        from app.api.achievements.router import router
        from app.api.dependencies.auth import get_current_user

        route = next(r for r in router.routes if r.path.endswith("/mock-rewards"))
        self.assertIn(get_current_user, {d.call for d in route.dependant.dependencies})
        self.assertTrue({p.name for p in route.dependant.query_params + route.dependant.path_params} == set())  # nobody can ask for another student's rewards

    def test_write_bodies_forbid_extra_fields(self):
        from app.api.achievements.router import BackfillIn, GrantIn, ReasonIn, RuleIn

        for model in (BackfillIn, GrantIn, ReasonIn, RuleIn):
            self.assertEqual(model.model_config.get("extra"), "forbid", model.__name__)

    def test_anonymous_gets_401(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.main import app

        c = TestClient(app)
        for method, path in (("get", "/api/v1/achievements/mock-rewards"), ("get", "/api/v1/admin/achievements/mock-rewards/rules"),
                             ("post", "/api/v1/admin/achievements/mock-rewards/grant"), ("get", "/api/v1/admin/achievements/mock-rewards/backfill/plan")):
            self.assertEqual(getattr(c, method)(path).status_code, 401, path)

    def test_migration_seeds_nothing_active(self):
        # structural: the seeded rows are disabled / inactive (checked against the migration source, no database needed)
        import pathlib

        src = pathlib.Path(__file__).resolve().parents[1].joinpath("alembic", "versions", "e1f6b3a9c8d4_mock_rewards.py").read_text(encoding="utf-8")
        self.assertIn("false, false, :ord", src)  # medal: combine=false, is_active=false
        self.assertIn("CAST(:product AS varchar), false, false", src)  # rule: is_enabled=false, grant_existing=false


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL")
class TestMockRewards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.achievement import Achievement
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.mock_reward import MockRewardRule
        from app.models.module import Module
        from app.models.user import User
        from app.services import achievements

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        cls.tag = uuid.uuid4().hex[:6]
        with cls.Session() as db:
            seeded = db.scalars(select(Achievement).where(Achievement.key.in_([f"level-{l.lower()}" for l in LEVELS]))).all()
            if len(seeded) != 5 or db.scalar(select(MockRewardRule.id).limit(1)) is None:
                raise unittest.SkipTest("migration e1f6b3a9c8d4 is not applied to the test database")
            cls.medal_state = {a.id: a.is_active for a in seeded}
            cls.rule_state = {r.course_level: (r.is_enabled, r.grant_existing, r.enabled_at, r.valid_days, r.achievement_id, r.product) for r in db.scalars(select(MockRewardRule))}
            lang = Language(code="mr", locale=f"mr-{cls.tag}", name=f"mrtest-{cls.tag}", is_active=True)
            db.add(lang)
            db.flush()
            cls.lessons = {}
            cls.course_ids = []
            for level in LEVELS:
                course = Course(language_id=lang.id, level=level, title=f"MR {level} {cls.tag}", order_index=0, is_active=True)
                db.add(course)
                db.flush()
                module = Module(course_id=course.id, number=1, title="m", order_index=0, is_active=True)
                db.add(module)
                db.flush()
                rows = [Lesson(module_id=module.id, number=n, title=f"L{n}", duration=1, is_free=False, is_published=True) for n in (1, 2)]
                db.add_all(rows)
                db.flush()
                cls.lessons[level] = [r.id for r in rows]
                cls.course_ids.append(course.id)
            cls.language_id = lang.id
            admin = User(email=f"mr-admin-{cls.tag}@test.local", username=f"mr_admin_{cls.tag}", password_hash="x", is_active=True, is_verified=True,
                         is_superuser=True, role="SUPER_ADMIN", is_banned=False, preferred_language="de", premium_until=None)
            db.add(admin)
            db.commit()
            cls.admin_id = admin.id
        cls.user_ids = []

        def fake_level_lessons(db, level):
            ids = cls.lessons.get(level, [])
            return [db.get(Lesson, i) for i in ids]

        cls.patch = patch.object(achievements, "_level_lessons", fake_level_lessons)
        cls.patch.start()

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        from sqlalchemy import delete, update

        from app.models.achievement import Achievement
        from app.models.audit_log import AuditLog
        from app.models.course import Course
        from app.models.language import Language
        from app.models.mock_reward import MockRewardRule
        from app.models.user import User

        with cls.Session() as db:
            for a_id, active in cls.medal_state.items():
                db.execute(update(Achievement).where(Achievement.id == a_id).values(is_active=active))
            for level, (en, ge, at, vd, ach, prod) in cls.rule_state.items():
                db.execute(update(MockRewardRule).where(MockRewardRule.course_level == level)
                           .values(is_enabled=en, grant_existing=ge, enabled_at=at, valid_days=vd, achievement_id=ach, product=prod))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_([str(u) for u in cls.user_ids])))
            db.execute(delete(User).where(User.id.in_(cls.user_ids + [cls.admin_id])))  # cascades progress, medals, rewards, notifications
            db.execute(delete(Course).where(Course.id.in_(cls.course_ids)))  # cascades modules + lessons
            db.execute(delete(Language).where(Language.id == cls.language_id))
            db.commit()
        cls.engine.dispose()

    def setUp(self):
        from sqlalchemy import select, update

        from app.models.achievement import Achievement
        from app.models.mock_reward import MockRewardEntitlement, MockRewardRule
        from app.models.user import User

        self.db = self.Session()
        self.admin = self.db.get(User, self.admin_id)
        # a clean slate for the rules: medals active, rules enabled for the mapping A1 / A2 / B1 / B2 / C1
        for level in LEVELS:
            medal = self.db.scalar(select(Achievement).where(Achievement.key == f"level-{level.lower()}"))
            medal.is_active = True
            self.db.execute(update(MockRewardRule).where(MockRewardRule.course_level == level).values(
                is_enabled=True, grant_existing=False, enabled_at=datetime.now(timezone.utc) - timedelta(days=1), valid_days=None,
                achievement_id=medal.id, product=PRODUCT_OF[level]))
        self.db.commit()
        self.db.expire_all()
        self._unused = MockRewardEntitlement

    def tearDown(self):
        self.db.close()

    # helpers

    def _student(self, name="s"):
        from app.models.user import User

        u = User(email=f"mr-{name}-{uuid.uuid4().hex[:8]}@test.local", username=f"mr_{name}_{uuid.uuid4().hex[:8]}", password_hash="x", is_active=True,
                 is_verified=True, is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", premium_until=None)
        self.db.add(u)
        self.db.commit()
        self.user_ids.append(u.id)
        return u

    def _complete(self, user, level, count=2, when=None):
        from app.models.student_progress import StudentProgress

        for lesson_id in self.lessons[level][:count]:
            self.db.add(StudentProgress(user_id=user.id, lesson_id=lesson_id, lesson_completed=True, completed_at=when or datetime.now(timezone.utc)))
        self.db.commit()

    def _rewards(self, user):
        from sqlalchemy import select

        from app.models.mock_reward import MockRewardEntitlement

        self.db.expire_all()
        return {e.course_level: e for e in self.db.scalars(select(MockRewardEntitlement).where(MockRewardEntitlement.user_id == user.id))}

    def _events(self, user):
        from sqlalchemy import select

        from app.models.mock_reward import MockRewardEvent

        return [e.action for e in self.db.scalars(select(MockRewardEvent).where(MockRewardEvent.user_id == user.id).order_by(MockRewardEvent.created_at))]

    def _can(self, user, kind):
        from app.models.mock_reward import MockRewardEntitlement  # noqa: F401
        from app.services.mock_exam.multilevel_service import LEVEL_TITLE
        from app.services.vizu_pay.access import can_access_model_test

        self.db.info.clear()
        user = self.db.get(type(user), user.id)
        if kind == "goethe":
            test = SimpleNamespace(sort_order=2, level=SimpleNamespace(level="A1", title=None, provider=SimpleNamespace(code="GOETHE")), level_id=uuid.uuid4())
        elif kind == "goethe_a2":
            test = SimpleNamespace(sort_order=2, level=SimpleNamespace(level="A2", title=None, provider=SimpleNamespace(code="GOETHE")), level_id=uuid.uuid4())
        elif kind == "multilevel":
            test = SimpleNamespace(sort_order=2, level=SimpleNamespace(level="B1–C1", title=LEVEL_TITLE, provider=SimpleNamespace(code="NATIONAL")), level_id=uuid.uuid4())
        else:  # an unrelated provider: the legacy rule (Modelltest 1 free, the rest Premium)
            test = SimpleNamespace(sort_order=2, level=SimpleNamespace(level="B1", title="x", provider=SimpleNamespace(code="TELC")), level_id=uuid.uuid4())
        return can_access_model_test(test, user)

    # grants

    def test_each_completed_level_grants_its_own_reward(self):
        from app.services import achievements

        for level in LEVELS:
            with self.subTest(level=level):
                u = self._student(level.lower())
                self._complete(u, level)
                self.assertIn(f"level-{level.lower()}", achievements.evaluate_user(self.db, u.id))
                rewards = self._rewards(u)
                self.assertEqual(set(rewards), {level})
                self.assertEqual(rewards[level].product, PRODUCT_OF[level])
                self.assertEqual((rewards[level].status, rewards[level].source), ("ACTIVE", "AUTO"))
                self.assertIsNone(rewards[level].expires_at)  # permanent by default
                self.assertEqual(self._events(u), ["GRANTED"])

    def test_an_incomplete_course_grants_nothing(self):
        from app.services import achievements

        u = self._student()
        self._complete(u, "A1", count=1)  # one of two lessons
        self.assertNotIn("level-a1", achievements.evaluate_user(self.db, u.id))  # (the "starter" medal of lesson 1 is a different one)
        self.assertEqual(self._rewards(u), {})
        self.assertFalse(self._can(u, "goethe"))

    def test_a_finished_course_without_the_medal_grants_nothing(self):
        from app.models.achievement import Achievement
        from app.models.mock_reward import MockRewardRule
        from app.services import achievements, mock_rewards
        from sqlalchemy import select

        u = self._student()
        self._complete(u, "B1")
        medal = self.db.scalar(select(Achievement).where(Achievement.key == "level-b1"))
        medal.is_active = False  # the medal cannot be awarded now
        self.db.commit()
        self.assertNotIn("level-b1", achievements.evaluate_user(self.db, u.id))
        rule = self.db.scalar(select(MockRewardRule).where(MockRewardRule.course_level == "B1"))
        self.assertEqual(mock_rewards.grant_if_eligible(self.db, u.id, rule), "MEDAL_NOT_EARNED")
        self.assertEqual(self._rewards(u), {})

    def test_a_medal_without_the_completed_course_does_not_count(self):
        # a medal row forged / left over without real completion: the reward re-verifies the course
        from app.models.achievement import Achievement, UserAchievement
        from app.models.mock_reward import MockRewardRule
        from app.services import mock_rewards
        from sqlalchemy import select

        u = self._student()
        medal = self.db.scalar(select(Achievement).where(Achievement.key == "level-a1"))
        self.db.add(UserAchievement(user_id=u.id, achievement_id=medal.id, awarded_at=datetime.now(timezone.utc)))
        self.db.commit()
        rule = self.db.scalar(select(MockRewardRule).where(MockRewardRule.course_level == "A1"))
        self.assertEqual(mock_rewards.grant_if_eligible(self.db, u.id, rule), "COURSE_INCOMPLETE")
        self.assertEqual(self._rewards(u), {})

    def test_repeated_events_create_one_reward_one_event_one_notification(self):
        from sqlalchemy import func, select

        from app.models.achievement import Achievement
        from app.models.notification import Notification
        from app.services import achievements, mock_rewards

        u = self._student()
        self._complete(u, "A1")
        achievements.evaluate_user(self.db, u.id)
        medal = self.db.scalar(select(Achievement).where(Achievement.key == "level-a1"))
        for _ in range(3):
            achievements.evaluate_user(self.db, u.id)
            self.assertEqual(mock_rewards.grant_for_medal(self.db, u.id, medal), ["exists"])
            self.assertEqual(mock_rewards.reconcile_user(self.db, u.id), [])
        self.assertEqual(len(self._rewards(u)), 1)
        self.assertEqual(self._events(u), ["GRANTED"])
        self.assertEqual(self.db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == u.id, Notification.type == "achievement")), 1)

    def test_levels_accumulate(self):
        from app.services import achievements

        u = self._student()
        for level in ("A1", "A2", "B1"):
            self._complete(u, level)
            achievements.evaluate_user(self.db, u.id)
        self.assertEqual(set(self._rewards(u)), {"A1", "A2", "B1"})
        self.assertTrue(self._can(u, "goethe") and self._can(u, "multilevel"))

    def test_a_disabled_rule_grants_nothing(self):
        from sqlalchemy import update

        from app.models.mock_reward import MockRewardRule
        from app.services import achievements

        self.db.execute(update(MockRewardRule).where(MockRewardRule.course_level == "A1").values(is_enabled=False))
        self.db.commit()
        u = self._student()
        self._complete(u, "A1")
        achievements.evaluate_user(self.db, u.id)
        self.assertEqual(self._rewards(u), {})

    # access

    def test_access_is_level_isolated_and_free(self):
        from sqlalchemy import func, select

        from app.models.subscription_order import SubscriptionOrder
        from app.services import achievements

        a1, b1, none = self._student("a1"), self._student("b1"), self._student("none")
        self._complete(a1, "A1")
        self._complete(b1, "B1")
        for u in (a1, b1):
            achievements.evaluate_user(self.db, u.id)
        self.assertTrue(self._can(a1, "goethe"))
        self.assertFalse(self._can(a1, "multilevel"))  # A1 never opens B1–C1
        self.assertTrue(self._can(b1, "multilevel"))
        self.assertFalse(self._can(b1, "goethe"))
        self.assertFalse(self._can(none, "goethe") or self._can(none, "multilevel"))
        self.assertFalse(self._can(a1, "other"))  # unrelated providers keep their own rule
        self.assertEqual(self.db.scalar(select(func.count()).select_from(SubscriptionOrder).where(SubscriptionOrder.user_id.in_([a1.id, b1.id]))), 0)  # no payment

    def test_a2_reward_opens_only_the_goethe_a2_tests(self):
        from app.services import achievements, mock_rewards

        u = self._student()
        self._complete(u, "A2")
        self.assertFalse(self._can(u, "goethe_a2"))  # nothing before the course is completed
        achievements.evaluate_user(self.db, u.id)
        self.assertEqual(self._rewards(u)["A2"].product, "GOETHE_A2")
        self.assertTrue(self._can(u, "goethe_a2"))
        self.assertFalse(self._can(u, "goethe") or self._can(u, "multilevel"))  # A2 never opens A1 or B1–C1
        other = self._student("a1only")
        self._complete(other, "A1")
        achievements.evaluate_user(self.db, other.id)
        self.assertTrue(self._can(other, "goethe"))
        self.assertFalse(self._can(other, "goethe_a2"))  # and A1 never opens A2
        card = next(i for i in mock_rewards.my_rewards(self.db, u)["items"] if i["course_level"] == "A2")
        self.assertEqual((card["state"], card["product"], card["link"], card["product_label"]), ("ACTIVE", "GOETHE_A2", "/vorbereitung/goethe-a2", "Goethe A2 Modelltests"))
        self.assertIn("GOETHE_A2", [p["code"] for p in mock_rewards.admin_rules(self.db)["products"]])

    def test_revoked_reward_is_denied_and_never_granted_again_automatically(self):
        from app.services import achievements, mock_rewards

        u = self._student()
        self._complete(u, "B1")
        achievements.evaluate_user(self.db, u.id)
        self.assertTrue(self._can(u, "multilevel"))
        ent = self._rewards(u)["B1"]
        mock_rewards.revoke(self.db, self.admin, ent.id, "wrongly granted in a test")
        self.assertFalse(self._can(u, "multilevel"))
        achievements.evaluate_user(self.db, u.id)
        self.assertEqual(self._rewards(u)["B1"].status, "REVOKED")  # the automatic path never re-activates
        with self.assertRaises(HTTPException) as ctx:
            mock_rewards.revoke(self.db, self.admin, ent.id, "second revoke should fail")
        self.assertEqual(ctx.exception.status_code, 409)
        mock_rewards.manual_grant(self.db, self.admin, u.id, "B1", "re-activated by the owner")
        self.assertTrue(self._can(u, "multilevel"))
        self.assertEqual(self._events(u), ["GRANTED", "REVOKED", "REGRANTED"])

    def test_paid_access_is_untouched(self):
        from datetime import datetime as dt

        from app.models.user_entitlement import PRODUCT_GOETHE_A1, SOURCE_PAYMENT, UserEntitlement
        from app.services import achievements, mock_rewards

        u = self._student()
        self.db.add(UserEntitlement(user_id=u.id, product=PRODUCT_GOETHE_A1, source=SOURCE_PAYMENT, granted_at=dt.now(timezone.utc)))
        self.db.commit()
        self.assertTrue(self._can(u, "goethe"))  # paid, no reward
        self._complete(u, "A1")
        achievements.evaluate_user(self.db, u.id)
        mock_rewards.revoke(self.db, self.admin, self._rewards(u)["A1"].id, "revoking the reward only")
        self.assertTrue(self._can(u, "goethe"))  # the purchase stays
        self.assertEqual(self.db.query(UserEntitlement).filter_by(user_id=u.id).count(), 1)  # no second / changed row

    def test_losing_the_medal_closes_the_reward(self):
        from sqlalchemy import delete

        from app.models.achievement import UserAchievement
        from app.services import achievements

        u = self._student()
        self._complete(u, "C1")
        achievements.evaluate_user(self.db, u.id)
        self.assertTrue(self._can(u, "multilevel"))
        self.db.execute(delete(UserAchievement).where(UserAchievement.user_id == u.id))
        self.db.commit()
        self.assertFalse(self._can(u, "multilevel"))

    def test_expiry_policy(self):
        from sqlalchemy import update

        from app.models.mock_reward import MockRewardEntitlement, MockRewardRule
        from app.services import achievements

        self.db.execute(update(MockRewardRule).where(MockRewardRule.course_level == "B2").values(valid_days=30))
        self.db.commit()
        u = self._student()
        self._complete(u, "B2")
        achievements.evaluate_user(self.db, u.id)
        ent = self._rewards(u)["B2"]
        self.assertAlmostEqual((ent.expires_at - ent.granted_at).days, 30, delta=1)
        self.assertTrue(self._can(u, "multilevel"))
        self.db.execute(update(MockRewardEntitlement).where(MockRewardEntitlement.id == ent.id).values(expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
        self.db.commit()
        self.assertFalse(self._can(u, "multilevel"))

    # the student view

    def test_student_view_lists_only_own_rewards(self):
        from app.services import achievements, mock_rewards

        mine, other = self._student("mine"), self._student("other")
        self._complete(other, "A1")
        achievements.evaluate_user(self.db, other.id)
        view = mock_rewards.my_rewards(self.db, mine)
        self.assertEqual([i["state"] for i in view["items"] if i["course_level"] == "A1"], ["LOCKED"])  # configured, not earned
        self.assertEqual(view["active_count"], 0)
        theirs = mock_rewards.my_rewards(self.db, other)
        a1 = next(i for i in theirs["items"] if i["course_level"] == "A1")
        self.assertEqual((a1["state"], a1["product"], a1["free"], a1["medal"]["earned"]), ("ACTIVE", "GOETHE_A1", True, True))
        self.assertEqual(a1["link"], "/vorbereitung/goethe-a1")

    # admin

    def test_admin_rules_are_validated(self):
        from sqlalchemy import select

        from app.models.achievement import Achievement
        from app.services import mock_rewards

        medal_a2 = self.db.scalar(select(Achievement).where(Achievement.key == "level-a2"))
        medal_b1 = self.db.scalar(select(Achievement).where(Achievement.key == "level-b1"))
        with self.assertRaises(HTTPException) as c1:
            mock_rewards.update_rule(self.db, "B1", {"achievement_id": str(medal_a2.id)}, self.admin)  # another level's medal
        self.assertEqual(c1.exception.status_code, 422)
        with self.assertRaises(HTTPException):
            mock_rewards.update_rule(self.db, "B1", {"product": "PREMIUM_ALL"}, self.admin)
        with self.assertRaises(HTTPException):
            mock_rewards.update_rule(self.db, "B1", {"valid_days": 0}, self.admin)
        with self.assertRaises(HTTPException) as c2:
            mock_rewards.update_rule(self.db, "X9", {}, self.admin)
        self.assertEqual(c2.exception.status_code, 422)
        out = mock_rewards.update_rule(self.db, "B1", {"achievement_id": str(medal_b1.id), "product": "MULTILEVEL", "valid_days": 90}, self.admin)
        self.assertEqual((out["valid_days"], out["product"]), (90, "MULTILEVEL"))
        out = mock_rewards.update_rule(self.db, "B1", {"valid_days": None}, self.admin)
        self.assertIsNone(out["valid_days"])
        # enabling needs a medal
        mock_rewards.update_rule(self.db, "B2", {"achievement_id": None, "is_enabled": False}, self.admin)
        with self.assertRaises(HTTPException) as c3:
            mock_rewards.update_rule(self.db, "B2", {"is_enabled": True}, self.admin)
        self.assertEqual(c3.exception.detail.split(":")[0], "MEDAL_REQUIRED")

    def test_manual_grant_and_revoke_need_a_reason_and_are_audited(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog
        from app.services import mock_rewards

        u = self._student()
        for bad in ("", "  ", "abc"):
            with self.assertRaises(HTTPException) as ctx:
                mock_rewards.manual_grant(self.db, self.admin, u.id, "A1", bad)
            self.assertEqual(ctx.exception.status_code, 422)
        with self.assertRaises(HTTPException) as nf:
            mock_rewards.manual_grant(self.db, self.admin, uuid.uuid4(), "A1", "unknown student here")
        self.assertEqual(nf.exception.status_code, 404)
        out = mock_rewards.manual_grant(self.db, self.admin, u.id, "A1", "owner approved the exception", expires_in_days=10)
        self.assertEqual((out["source"], out["status"]), ("ADMIN", "ACTIVE"))
        self.assertTrue(out["details"]["manual"] and not out["details"]["course_completed"])
        self.assertTrue(self._can(u, "goethe"))
        with self.assertRaises(HTTPException) as dup:
            mock_rewards.manual_grant(self.db, self.admin, u.id, "A1", "granting the same reward twice")
        self.assertEqual(dup.exception.status_code, 409)
        with self.assertRaises(HTTPException) as noreason:
            mock_rewards.revoke(self.db, self.admin, out["id"], "no")
        self.assertEqual(noreason.exception.status_code, 422)
        mock_rewards.revoke(self.db, self.admin, out["id"], "granted to the wrong student")
        hist = mock_rewards.history(self.db, uuid.UUID(out["id"]))
        self.assertEqual([h["action"] for h in hist], ["GRANTED", "REVOKED"])
        self.assertEqual(hist[1]["reason"], "granted to the wrong student")
        actions = {a.action for a in self.db.scalars(select(AuditLog).where(AuditLog.target_user_id == str(u.id)))}
        self.assertTrue({"mock_reward_manual_grant", "mock_reward_revoked"} <= actions)

    def test_admin_list_search_and_user_detail(self):
        from app.services import achievements, mock_rewards

        u = self._student("findme")
        self._complete(u, "A1")
        achievements.evaluate_user(self.db, u.id)
        found = mock_rewards.admin_list(self.db, u.email.split("@")[0], "A1", "ACTIVE", 1, 25)
        self.assertEqual([i["user_id"] for i in found["items"]], [str(u.id)])
        self.assertEqual(mock_rewards.admin_list(self.db, "no-such-student-xyz", None, None, 1, 25)["total"], 0)
        # a wildcard in the term is literal: "_" / "%" must not match every row, and a real "_" in an e-mail still matches
        self.assertEqual(mock_rewards.admin_list(self.db, "%", None, None, 1, 25)["total"], 0)
        self.assertEqual([i["user_id"] for i in mock_rewards.admin_list(self.db, u.email, None, None, 1, 25)["items"]], [str(u.id)])
        with self.assertRaises(HTTPException):
            mock_rewards.admin_list(self.db, None, None, "BOGUS", 1, 25)
        detail = mock_rewards.admin_user(self.db, u.id)
        self.assertEqual(detail["unlocked_levels"], ["A1"])
        self.assertIn("level-a1", [m["key"] for m in detail["medals"]])
        self.assertEqual([e["action"] for e in detail["events"]], ["GRANTED"])

    # backfill

    def test_students_who_finished_before_the_rule_need_the_reviewed_backfill(self):
        from sqlalchemy import update

        from app.models.mock_reward import MockRewardRule
        from app.services import achievements, mock_rewards

        old = self._student("old")
        self._complete(old, "A1", when=datetime.now(timezone.utc) - timedelta(days=30))  # before the rule was enabled (1 day ago)
        achievements.evaluate_user(self.db, old.id)
        self.assertEqual(self._rewards(old), {})  # medal yes, reward waits for the backfill
        plan = mock_rewards.backfill_plan(self.db)
        mine = [p for p in plan["pairs"] if p[0] == str(old.id)]
        self.assertEqual(mine, [(str(old.id), "A1")])
        level = next(l for l in plan["levels"] if l["course_level"] == "A1")
        self.assertGreaterEqual(level["eligible"], 1)
        # dry run wrote nothing
        self.assertEqual(self._rewards(old), {})
        with self.assertRaises(HTTPException) as stale:
            mock_rewards.backfill_apply(self.db, "0" * 12, self.admin, "wrong plan id used here")
        self.assertEqual(stale.exception.status_code, 409)
        with self.assertRaises(HTTPException) as noreason:
            mock_rewards.backfill_apply(self.db, plan["plan_id"], self.admin, "")
        self.assertEqual(noreason.exception.status_code, 422)
        result = mock_rewards.backfill_apply(self.db, plan["plan_id"], self.admin, "owner approved the plan")
        self.assertEqual(result["granted"], result["eligible"])
        self.assertEqual(self._rewards(old)["A1"].source, "BACKFILL")
        again = mock_rewards.backfill_plan(self.db)
        self.assertEqual([p for p in again["pairs"] if p[0] == str(old.id)], [])  # idempotent: nothing left to do
        # the other path: a rule with grant_existing rewards them automatically
        late = self._student("late")
        self._complete(late, "B1", when=datetime.now(timezone.utc) - timedelta(days=30))
        self.db.execute(update(MockRewardRule).where(MockRewardRule.course_level == "B1").values(grant_existing=True))
        self.db.commit()
        achievements.evaluate_user(self.db, late.id)
        self.assertEqual(set(self._rewards(late)), {"B1"})


if __name__ == "__main__":
    unittest.main()
