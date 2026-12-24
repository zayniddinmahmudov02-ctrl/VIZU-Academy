"""Account deletion requests (Google Play data-deletion requirement): the public form, the signed-in request, and the processing tool
(`plan` read-only, `apply --confirm`). Integration test (VIZU_WB_TEST_DB_URL, DATABASE_NAME the same, migrated to head)."""

import os
import tempfile
import unittest
import uuid
from pathlib import Path

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
PASSWORD = "Student#12345"


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestAccountDeletion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine, delete
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.security.password import hash_password
        from app.main import app
        from app.models.auth_rate_limit_event import AuthRateLimitEvent
        from app.models.user import User

        cls.app, cls.client = app, TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.sess = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        s = cls.sess
        tag = cls.tag = uuid.uuid4().hex[:6]

        def user(name, role, **extra):
            u = User(email=f"del-{name}-{tag}@test.local", username=f"del_{name}_{tag}", password_hash=hash_password(PASSWORD), is_active=True,
                     is_verified=True, is_superuser=False, role=role, is_banned=False, preferred_language="uz", first_name=name, last_name="Tester",
                     phone_number="+998901112233", **extra)
            s.add(u)
            return u

        cls.student, cls.other, cls.staff = user("s", "STUDENT"), user("o", "STUDENT"), user("t", "TEACHER")
        cls.tg = user("g", "STUDENT", telegram_id=int(uuid.uuid4().int % 10**12))
        cls.tg.email = f"tg{tag}@telegram.local"
        s.execute(delete(AuthRateLimitEvent).where(AuthRateLimitEvent.action == "deletion_request"))
        s.commit()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.api.dependencies.auth import get_current_user
        from app.models.account_deletion_request import AccountDeletionRequest
        from app.models.audit_log import AuditLog
        from app.models.auth_rate_limit_event import AuthRateLimitEvent
        from app.models.notification import Notification
        from app.models.user import User

        cls.app.dependency_overrides.pop(get_current_user, None)
        s = cls.sess
        s.rollback()
        ids = [cls.student.id, cls.other.id, cls.staff.id, cls.tg.id]
        s.execute(delete(AccountDeletionRequest).where(AccountDeletionRequest.identifier.like(f"%{cls.tag}%")))
        s.execute(delete(AccountDeletionRequest).where(AccountDeletionRequest.user_id.in_(ids)))
        s.execute(delete(AuditLog).where(AuditLog.target_user_id.in_([str(i) for i in ids])))
        s.execute(delete(Notification).where(Notification.title == "Konto-Löschung angefragt"))
        s.execute(delete(AuthRateLimitEvent).where(AuthRateLimitEvent.action == "deletion_request"))
        s.execute(delete(User).where(User.id.in_(ids)))
        s.commit()
        s.close()
        cls.engine.dispose()

    def as_(self, user):
        from app.api.dependencies.auth import get_current_user

        if user is None:
            self.app.dependency_overrides.pop(get_current_user, None)
        else:
            self.app.dependency_overrides[get_current_user] = lambda: user

    # --- public form -------------------------------------------------------------------------------------------------------------------
    def test_01_public_form_needs_no_login_and_never_reveals_accounts(self):
        self.as_(None)
        known = self.client.post("/api/v1/account/deletion-request", json={"identifier": self.student.email, "message": "please"})
        unknown = self.client.post("/api/v1/account/deletion-request", json={"identifier": f"nobody-{self.tag}@example.org"})
        self.assertEqual(known.status_code, 202, known.text)
        self.assertEqual(unknown.status_code, 202)
        self.assertEqual(known.json(), unknown.json())  # same answer: no account enumeration

    def test_02_public_form_validates_and_is_rate_limited(self):
        self.as_(None)
        self.assertEqual(self.client.post("/api/v1/account/deletion-request", json={"identifier": "ab"}).status_code, 422)
        self.assertEqual(self.client.post("/api/v1/account/deletion-request", json={"identifier": "abc", "extra": 1}).status_code, 422)
        codes = [self.client.post("/api/v1/account/deletion-request", json={"identifier": f"flood-{i}-{self.tag}"}).status_code for i in range(8)]
        self.assertIn(429, codes)
        self.assertEqual(codes[0], 202)

    # --- signed-in request -------------------------------------------------------------------------------------------------------------
    def test_03_signed_in_endpoints_need_a_login(self):
        self.as_(None)
        self.assertEqual(self.client.get("/api/v1/account/deletion-status").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/account/deletion-request/me", json={"confirm": True, "password": PASSWORD}).status_code, 401)

    def test_04_own_request_needs_confirm_and_password(self):
        self.as_(self.student)
        url = "/api/v1/account/deletion-request/me"
        self.assertEqual(self.client.post(url, json={"confirm": False, "password": PASSWORD}).status_code, 422)
        self.assertEqual(self.client.post(url, json={"confirm": True, "password": "wrong"}).status_code, 403)
        self.assertEqual(self.client.post(url, json={"confirm": True}).status_code, 403)
        self.assertFalse(self.client.get("/api/v1/account/deletion-status").json()["pending"])
        ok = self.client.post(url, json={"confirm": True, "password": PASSWORD})
        self.assertEqual(ok.status_code, 202, ok.text)
        again = self.client.post(url, json={"confirm": True, "password": PASSWORD})
        self.assertEqual(again.status_code, 202)
        status = self.client.get("/api/v1/account/deletion-status").json()
        self.assertTrue(status["pending"])
        self.assertTrue(status["needs_password"])
        from sqlalchemy import func, select

        from app.models.account_deletion_request import AccountDeletionRequest

        self.sess.rollback()
        n = self.sess.scalar(select(func.count()).select_from(AccountDeletionRequest).where(AccountDeletionRequest.user_id == self.student.id))
        self.assertEqual(n, 1)  # asking twice does not make a second request
        self.assertTrue(self.sess.get(type(self.student), self.student.id).is_active)  # nothing is deleted by the request itself

    def test_05_other_students_are_not_affected(self):
        self.as_(self.other)
        status = self.client.get("/api/v1/account/deletion-status").json()
        self.assertFalse(status["pending"])  # only the own request is ever visible

    def test_06_telegram_account_needs_no_password(self):
        self.as_(self.tg)
        self.assertFalse(self.client.get("/api/v1/account/deletion-status").json()["needs_password"])
        self.assertEqual(self.client.post("/api/v1/account/deletion-request/me", json={"confirm": True}).status_code, 202)

    # --- processing --------------------------------------------------------------------------------------------------------------------
    def test_07_plan_is_read_only_and_apply_needs_backup_and_plan_id(self):
        from app.models.account_deletion_request import AccountDeletionRequest
        from app.models.user import User
        from app.services.account import anonymize

        s = self.sess
        s.rollback()
        # a staff request must be rejected, never anonymised
        s.add(AccountDeletionRequest(user_id=self.staff.id, source="app"))
        s.commit()
        plan = anonymize.plan(s)
        mine = {str(i["user_id"]): i["action"] for i in plan["requests"] if i["user_id"] in (self.student.id, self.staff.id, self.tg.id)}
        self.assertEqual(mine[str(self.student.id)], "ANONYMISE")
        self.assertTrue(mine[str(self.staff.id)].startswith("STAFF_ACCOUNT"))
        self.assertTrue(s.get(User, self.student.id).is_active)  # plan changed nothing
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(RuntimeError):
                anonymize.apply(s, Path(empty), plan["plan_id"])  # no backup
        with tempfile.TemporaryDirectory() as backup:
            (Path(backup) / "dump.sql").write_text("x")
            with self.assertRaises(RuntimeError):
                anonymize.apply(s, Path(backup), "deadbeef0000")  # wrong plan id
            report = anonymize.apply(s, Path(backup), plan["plan_id"])
        self.assertGreaterEqual(report["anonymised"], 2)
        s.rollback()
        for u in (self.student, self.tg):
            s.refresh(u)
            self.assertFalse(u.is_active)
            self.assertTrue(u.email.endswith("@deleted.invalid"))
            self.assertIsNone(u.phone_number)
            self.assertEqual(u.first_name, "Deleted")
            self.assertIsNone(u.telegram_id)
        s.refresh(self.staff)
        self.assertTrue(s.get(User, self.staff.id).is_active)  # staff account untouched
        self.assertTrue(s.get(User, self.other.id).is_active)
        self.assertEqual(s.get(User, self.other.id).first_name, "o")


if __name__ == "__main__":
    unittest.main()
