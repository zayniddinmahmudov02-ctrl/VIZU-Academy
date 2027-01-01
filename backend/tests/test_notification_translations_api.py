"""Admin writes Uzbek, students get their own language (API, throwaway database; the AI call is replaced)."""

import unittest
from unittest.mock import patch

from tests.medien_base import MedienBase

ALL = {code: {"title": f"T-{code}", "message": f"M-{code}"} for code in ("de", "ru", "en", "tr")}
ASK = "app.services.notification.translate._ask"
URL = "/admin/notifications"


class NotificationTranslations(MedienBase):
    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.broadcast_notification import BroadcastNotification

        cls.sess.execute(delete(BroadcastNotification).where(BroadcastNotification.title_uz.like(f"T{cls.tag}%")))
        cls.sess.commit()
        super().tearDownClass()

    def create(self, name, **patch_body):
        body = {"title_uz": self.title(name), "message_uz": "Matn", "audience_type": "USER", "audience_value": str(self.users["a"].id), **patch_body}
        return self.api("post", URL, "admin", expect=201, json=body).json()

    def test_uzbek_only_is_translated_and_reaches_the_student(self):
        with patch(ASK, return_value=ALL):
            item = self.create("full")
        self.assertEqual((item["title_de"], item["translations_missing"]), ("T-de", []))
        self.api("post", f"{URL}/{item['id']}/publish", "admin", json={"confirm": True})
        row = next(i for i in self.api("get", "/notifications/feed", "a").json()["items"] if i["id"] == f"b:{item['id']}")
        self.assertEqual(row["title_uz"], self.title("full"))
        self.assertEqual({code: row["translations"][code]["title"] for code in ALL}, {code: f"T-{code}" for code in ALL})

    def test_failed_translation_keeps_the_draft_and_blocks_publishing(self):
        with patch(ASK, side_effect=RuntimeError("down")):
            item = self.create("down")
            self.assertEqual((item["title_de"], item["translations_missing"]), (self.title("down"), ["de", "ru", "en", "tr"]))
            answer = self.api("post", f"{URL}/{item['id']}/publish", "admin", expect=503, json={"confirm": True}).json()
        self.assertIn("TRANSLATION_UNAVAILABLE", str(answer))
        with patch(ASK, return_value=ALL):
            published = self.api("post", f"{URL}/{item['id']}/publish", "admin", json={"confirm": True}).json()
        self.assertEqual((published["status"], published["translations_missing"]), ("PUBLISHED", []))

    def test_unchanged_text_is_not_translated_again(self):
        with patch(ASK, return_value=ALL):
            item = self.create("same")
        with patch(ASK) as ask:
            self.api("put", f"{URL}/{item['id']}", "admin", json={"type": "WARNING"})
        ask.assert_not_called()
        changed = {code: {"title": f"N-{code}", "message": "n"} for code in ALL}
        with patch(ASK, return_value=changed):
            item = self.api("put", f"{URL}/{item['id']}", "admin", json={"title_uz": self.title("same2")}).json()
        self.assertEqual(item["translations"]["tr"]["title"], "N-tr")

    def test_students_cannot_write(self):
        self.api("post", URL, None, expect=401, json={})
        self.api("post", URL, "a", expect=403, json={"title_uz": "x", "message_uz": "y"})


if __name__ == "__main__":
    unittest.main()
