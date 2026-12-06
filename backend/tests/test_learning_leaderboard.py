"""Dashboard panel "Eng ko'p o'qiganlar" (services/activity/stats.usage_leaderboard, GET /dashboard/learning-leaderboard) - the Kontroll usage numbers:
students only, blocked accounts left out, the caller always gets a `me` card, no private fields. Against PostgreSQL
(VIZU_WB_TEST_DB_URL); the fixture rows carry huge second counts so other data in the database does not matter."""

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
BIG = 2_000_000_000


class TestRoute(unittest.TestCase):
    def test_needs_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from app.main import app

        self.assertEqual(TestClient(app).get("/api/v1/dashboard/learning-leaderboard").status_code, 401)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestLeaderboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL))
        cls.ids = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.student_activity import StudentSession
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(StudentSession).where(StudentSession.user_id.in_(cls.ids)))
            db.execute(delete(User).where(User.id.in_(cls.ids)))
            db.commit()

    def _user(self, db, seconds, role="STUDENT", days_ago=0, **extra):
        from app.models.student_activity import StudentSession
        from app.models.user import User
        from app.services.activity.tracker import local_day

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"lb-{tag}@test.local", username=f"lb_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                 role=role, is_banned=extra.pop("is_banned", False), preferred_language="uz", **extra)
        db.add(u)
        db.flush()
        self.ids.append(u.id)
        at = datetime.now(timezone.utc) - timedelta(days=days_ago)
        db.add(StudentSession(user_id=u.id, day=local_day(at), started_at=at, last_seen_at=at, ended_at=at, active_seconds=seconds))
        db.flush()
        return u

    def test_order_filters_and_public_fields(self):
        from app.services.activity import stats as la

        with self.Session() as db:
            first = self._user(db, BIG, first_name="Top")
            second = self._user(db, BIG - 1000)
            staff = self._user(db, BIG, role="TEACHER")
            banned = self._user(db, BIG, is_banned=True)
            old = self._user(db, BIG - 2000, days_ago=30)
            db.commit()

            board = la.usage_leaderboard(db, second, "all", limit=50)
            names = [i["name"] for i in board["items"]]
            self.assertLess(names.index("Top"), names.index(second.username))
            self.assertNotIn(staff.username, names)
            self.assertNotIn(banned.username, names)
            self.assertEqual([i["position"] for i in board["items"]], list(range(1, len(board["items"]) + 1)))
            self.assertEqual({k for i in board["items"] for k in i}, {"position", "name", "photo", "seconds", "me"})
            self.assertTrue(board["me"]["me"] and board["me"]["seconds"] == BIG - 1000 and board["me"]["position"] >= 2)

            week = la.usage_leaderboard(db, old, "week", limit=50)  # nothing this week: no place, 0 seconds
            self.assertNotIn(old.username, [i["name"] for i in week["items"]])
            self.assertEqual((week["me"]["seconds"], week["me"]["position"]), (0, None))
            self.assertIn(first.first_name, [i["name"] for i in week["items"]])

    def test_limit_and_unknown_period(self):
        from fastapi import HTTPException

        from app.services.activity import stats as la

        with self.Session() as db:
            u = self._user(db, BIG)
            db.commit()
            self.assertLessEqual(len(la.usage_leaderboard(db, u, "all")["items"]), la.LEADERBOARD_SIZE)
            with self.assertRaises(HTTPException):
                la.usage_leaderboard(db, u, "year")


if __name__ == "__main__":
    unittest.main()
