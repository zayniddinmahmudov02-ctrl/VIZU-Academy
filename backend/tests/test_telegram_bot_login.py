"""Sign-in through the Telegram bot (services/auth/telegram_bot_login.py): the shared-secret link call, the one-time code, who may not sign
in, and that neither the Mini App login nor account deletion is confused by these accounts. Integration test (VIZU_WB_TEST_DB_URL,
DATABASE_NAME the same, migrated to head)."""

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
SECRET = "bot-login-test-secret-0123456789"
API = "/api/v1/auth/telegram-bot"


class TestCleanName(unittest.TestCase):
    def test_names_in_uzbek_latin_and_cyrillic_are_accepted(self):
        from app.services.auth.telegram_bot_login import clean_name

        for name in ("Ali", "  Dilshod   Karimov ", "Oʻgʻiloy", "O'g'iloy", "Шахзода", "Anna-Maria"):
            self.assertIsNotNone(clean_name(name), name)
        self.assertEqual(clean_name("  Dilshod   Karimov "), "Dilshod Karimov")

    def test_not_a_name(self):
        from app.services.auth.telegram_bot_login import clean_name

        for name in ("", "A", "12345", "Ali123", "🎮 So'z O'yini", "/start", "<b>x</b>", "a" * 61, "''", None):
            self.assertIsNone(clean_name(name), name)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestTelegramBotLogin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.config import settings
        from app.main import app

        cls.settings_patch = patch.object(settings, "TELEGRAM_LOGIN_SECRET", SECRET)
        cls.settings_patch.start()
        cls.client = TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.sess = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        cls.base = uuid.uuid4().int % 10**11 * 10
        cls.ids = [cls.base + n for n in range(10)]

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete, or_, select

        from app.models.user import User

        cls.settings_patch.stop()
        s = cls.sess
        s.rollback()
        emails = [f"tg_{i}@telegram.local" for i in cls.ids] + [f"telegram_{i}@telegram.local" for i in cls.ids]
        ids = list(s.scalars(select(User.id).where(or_(User.email.in_(emails), User.telegram_id.in_(cls.ids)))))
        s.execute(delete(User).where(User.id.in_(ids)))  # telegram_logins and login history follow by cascade
        s.commit()
        s.close()
        cls.engine.dispose()

    def link(self, telegram_id, name=None, username=None, secret=SECRET):
        body = {"telegram_id": telegram_id, "name": name, "username": username}
        headers = {} if secret is None else {"X-Vizu-Bot-Secret": secret}
        return self.client.post(f"{API}/link", json=body, headers=headers)

    def code(self, response) -> str:
        self.assertEqual(response.status_code, 200, response.text)
        url = response.json()["url"]
        self.assertIn("/login/telegram#", url)
        return url.split("#", 1)[1]

    def user_of(self, telegram_id):
        from sqlalchemy import select

        from app.models.telegram_login import TelegramLogin
        from app.models.user import User

        self.sess.rollback()
        row = self.sess.scalar(select(TelegramLogin).where(TelegramLogin.telegram_id == telegram_id))
        return None if row is None else self.sess.get(User, row.user_id)

    def test_link_needs_the_bot_secret(self):
        from app.core.config import settings

        self.assertEqual(self.link(self.ids[0], "Ali", secret=None).status_code, 403)
        self.assertEqual(self.link(self.ids[0], "Ali", secret="wrong").status_code, 403)
        with patch.object(settings, "TELEGRAM_LOGIN_SECRET", ""):
            self.assertEqual(self.link(self.ids[0], "Ali").status_code, 404)
        self.assertIsNone(self.user_of(self.ids[0]))

    def test_new_person_is_asked_for_a_name_then_signs_in_once(self):
        tid = self.ids[1]
        first = self.link(tid)
        self.assertEqual(first.json(), {"need_name": True})
        self.assertIsNone(self.user_of(tid))  # nothing is created before the name
        self.assertEqual(self.link(tid, "x1").status_code, 422)

        code = self.code(self.link(tid, "  Dilnoza   Aliyeva "))
        user = self.user_of(tid)
        self.assertEqual((user.first_name, user.last_name, user.role), ("Dilnoza", "Aliyeva", "STUDENT"))
        self.assertIsNone(user.telegram_id)  # the Mini App login must never reach this account
        self.assertEqual(self.client.post(f"{API}/preview", json={"code": code}).json(), {"first_name": "Dilnoza"})

        tokens = self.client.post(f"{API}/exchange", json={"code": code})
        self.assertEqual(tokens.status_code, 200, tokens.text)
        me = self.client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {tokens.json()['access_token']}"})
        self.assertEqual(me.json()["first_name"], "Dilnoza")
        self.assertFalse(me.json()["phone_verification_required"])
        for path in ("preview", "exchange"):  # single use
            self.assertEqual(self.client.post(f"{API}/{path}", json={"code": code}).status_code, 400, path)

    def test_known_person_gets_a_link_without_a_name_and_only_the_latest_code_works(self):
        tid = self.ids[2]
        old = self.code(self.link(tid, "Sardor", username="sardor_tg"))
        again = self.link(tid)
        self.assertEqual(again.json()["first_name"], "Sardor")
        self.assertEqual(self.client.post(f"{API}/exchange", json={"code": old}).status_code, 400)
        self.assertEqual(self.client.post(f"{API}/exchange", json={"code": self.code(again)}).status_code, 200)

    def test_expired_and_unknown_codes_are_refused(self):
        from sqlalchemy import update

        from app.models.telegram_login import TelegramLogin

        code = self.code(self.link(self.ids[3], "Kamola"))
        self.sess.execute(update(TelegramLogin).where(TelegramLogin.telegram_id == self.ids[3])
                          .values(token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        self.sess.commit()
        for value in (code, "x" * 43):
            res = self.client.post(f"{API}/exchange", json={"code": value})
            self.assertEqual((res.status_code, res.json()["message"]), (400, "LINK_INVALID"))

    def test_banned_and_staff_accounts_get_no_session(self):
        banned, staff = self.ids[4], self.ids[5]
        banned_code = self.code(self.link(banned, "Jasur"))
        staff_code = self.code(self.link(staff, "Nodira"))
        self.user_of(banned).is_banned = True
        self.sess.commit()
        self.user_of(staff).role = "ADMIN"
        self.sess.commit()
        for code, error in ((banned_code, "ACCOUNT_BLOCKED"), (staff_code, "STAFF_PASSWORD_ONLY")):
            res = self.client.post(f"{API}/exchange", json={"code": code})
            self.assertEqual((res.status_code, res.json()["message"]), (403, error))
        self.assertEqual(self.link(banned).status_code, 403)
        self.assertEqual(self.link(staff).status_code, 403)

    def test_mini_app_login_opens_no_second_account(self):
        tid = self.ids[6]
        self.code(self.link(tid, "Umida"))
        with patch("app.api.auth.router.validate_telegram_init_data", return_value={"user": {"id": tid, "first_name": "Umida"}}):
            res = self.client.post("/api/v1/auth/telegram", json={"init_data": "signed"})
        self.assertEqual((res.status_code, res.json()["message"]), (401, "USE_BOT_LOGIN"))

    def test_account_deletion_needs_no_password_and_closing_removes_the_link(self):
        from app.services.account.anonymize import _anonymise
        from app.services.account.deletion import needs_password

        tid = self.ids[7]
        self.code(self.link(tid, "Otabek"))
        user = self.user_of(tid)
        self.assertFalse(needs_password(user))
        _anonymise(self.sess, user)
        self.sess.commit()
        self.assertIsNone(self.user_of(tid))


if __name__ == "__main__":
    unittest.main()
