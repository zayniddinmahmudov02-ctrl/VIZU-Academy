"""Header statistics (services/site_stats.py): subscribers = registered learner accounts in good standing, online = distinct students with a recent
heartbeat. Against PostgreSQL (VIZU_WB_TEST_DB_URL); counts are compared with the numbers before the fixture rows, so other data does not matter."""

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestRoute(unittest.TestCase):
    def test_needs_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from app.main import app

        self.assertEqual(TestClient(app).get("/api/v1/site-stats").status_code, 401)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestSiteStats(unittest.TestCase):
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

    def _user(self, db, role="STUDENT", **extra):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"ss-{tag}@test.local", username=f"ss_{tag}", password_hash="x", is_active=extra.pop("is_active", True), is_verified=True,
                 is_superuser=False, role=role, is_banned=extra.pop("is_banned", False), preferred_language="uz", **extra)
        db.add(u)
        db.flush()
        self.ids.append(u.id)
        return u

    def _session(self, db, user, seconds_ago, open_=True):
        from app.models.student_activity import StudentSession

        now = datetime.now(timezone.utc)
        db.add(StudentSession(user_id=user.id, day=now.date(), started_at=now - timedelta(seconds=seconds_ago + 60), last_seen_at=now - timedelta(seconds=seconds_ago),
                              ended_at=None if open_ else now))
        db.flush()

    def test_counts(self):
        from app.services import site_stats

        with self.Session() as db:
            before = (site_stats.subscribers(db), site_stats.online(db))
            counted = [self._user(db) for _ in range(3)]
            self._user(db, is_banned=True)
            self._user(db, is_active=False)
            self._user(db, suspended_until=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=2))
            self._user(db, role="TEACHER")
            self._user(db, role="SUPER_ADMIN")
            past = self._user(db, suspended_until=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1))  # over: counts again
            teacher = self._user(db, role="TEACHER")
            self._session(db, counted[0], 20)  # online
            self._session(db, counted[1], 119)  # online (inside the 2 minutes)
            self._session(db, counted[2], 300)  # idle: gone
            self._session(db, past, 10, open_=False)  # a closed session is not "now"
            self._session(db, teacher, 5)  # staff are not tracked and never counted
            banned = self._user(db, is_banned=True)
            self._session(db, banned, 5)
            db.commit()
            self.assertEqual(site_stats.subscribers(db), before[0] + 4)
            self.assertEqual(site_stats.online(db), before[1] + 2)

    def test_snapshot_is_cached_and_aggregate_only(self):
        from app.services import site_stats

        with self.Session() as db:
            site_stats.reset_cache()
            first = site_stats.snapshot(db)
            self.assertEqual(set(first), {"subscribers", "online", "online_window_seconds", "as_of"})
            self.assertEqual(first["online_window_seconds"], 120)
            self.assertEqual(first["online"], site_stats.online(db) + 50)  # the real count plus the base of 50 (never below 50)
            self._user(db)
            db.commit()
            self.assertEqual(site_stats.snapshot(db), first)  # inside the cache window
            site_stats.reset_cache()
            self.assertEqual(site_stats.snapshot(db)["subscribers"], first["subscribers"] + 1)
            site_stats.reset_cache()


if __name__ == "__main__":
    unittest.main()
