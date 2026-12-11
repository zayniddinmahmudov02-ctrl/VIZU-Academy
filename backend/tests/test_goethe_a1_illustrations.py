"""Goethe A1 Modelltest illustrations (Modelltest 1, 2026-12-11): the mapping / inventory files are consistent (every new picture exists, hash and ids match, the
ORIGINAL pictures are untouched), and over HTTP (PostgreSQL via VIZU_WB_TEST_DB_URL + httpx) staff-only access, the approve / reject decision, the audit
entry and that a decision never touches a Modelltest picture."""

import hashlib
import json
import os
import unittest
import uuid
from pathlib import Path

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
try:
    import httpx  # noqa: F401

    HAVE_HTTPX = True
except ImportError:  # the server has no httpx; these tests only run locally
    HAVE_HTTPX = False

DATA = Path(__file__).resolve().parents[1] / "app" / "data" / "goethe_a1"
V2 = DATA / "images_v2"
API = "/api/v1/admin/goethe-a1/illustrations"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestAssetFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = json.loads((V2 / "mapping.json").read_text(encoding="utf-8"))
        cls.inventory = json.loads((V2 / "inventory.json").read_text(encoding="utf-8"))

    def test_every_picture_has_a_file_a_source_matching_hashes_and_the_right_status(self):
        items = self.mapping["items"]
        self.assertEqual((len(items), len({i["asset_id"] for i in items})), (240, 240))
        self.assertEqual(sum(1 for i in items if i["kind"] == "hoeren_option"), 180)  # Modelltests 1-10: 10 x 6 questions x 3 pictures
        self.assertEqual(sum(1 for i in items if i["kind"] == "sprechen_card"), 60)  # 10 x 6 cards
        self.assertEqual({i["model_test_number"] for i in items}, set(range(1, 11)))
        for item in items:
            self.assertEqual(sha(V2 / item["new_image"]), item["new_image_sha256"], item["asset_id"])
            source = (V2 / item["new_source"]).read_text(encoding="utf-8")
            if not item.get("contains_text"):
                self.assertNotIn("<text", source, f"{item['asset_id']}: only pictures flagged contains_text may carry text")
            else:
                self.assertIn("<text", source, item["asset_id"])
            self.assertEqual(item["status"], "APPROVED", item["asset_id"])  # the owner approved Modelltest 1 and ordered 2-10 to be published
            self.assertTrue(item.get("approval"), item["asset_id"])
        self.assertEqual(len(self.mapping["composites"]), 20)
        for composite in self.mapping["composites"]:
            self.assertTrue((V2 / "pages" / composite["name"]).is_file())
            self.assertTrue(composite["complete"])
            self.assertTrue((DATA / "images" / composite["replaces"]).is_file())
            self.assertEqual(set(composite["covers"]), {i["asset_id"] for i in items if i["page"] == composite["name"]})
            self.assertEqual(len(composite["covers"]), 18 if "-h1-" in composite["name"] else 6)
        self.assertEqual({c["replaces"] for c in self.mapping["composites"]}, {f"ga{n:02d}-{k}.jpg" for n in range(1, 11) for k in ("h1", "s3")})
        self.assertEqual({i["mark"] for i in items if i["kind"] == "sprechen_card"}, {"?", "!"})

    def test_the_original_pictures_are_untouched(self):
        self.assertEqual(self.inventory["page_images"], 20)
        seen = 0
        for test in self.inventory["tests"]:
            for part, key in (("hoeren_teil1", "image"), ("sprechen_teil3", "image")):
                path = DATA / "images" / test[part][key]
                self.assertEqual(sha(path), test[part]["image_sha256"], path.name)  # the live picture == the audited one
                seen += 1
        self.assertEqual(seen, 20)
        for item in self.mapping["items"]:
            self.assertEqual(sha(DATA / "images" / item["old_image"]), item["old_image_sha256"])
        self.assertFalse(any(p.parent.name == "images" for p in V2.rglob("*") if p.is_file()), "new assets must not be written into images/")

    def test_inventory_counts_and_picture_ids(self):
        self.assertEqual((self.inventory["hoeren_option_pictures"], self.inventory["sprechen_cards"]), (180, 60))
        slots, questions = {}, {}
        for test in self.inventory["tests"]:
            self.assertEqual(len(test["sprechen_teil3"]["cards"]), 6)
            for q in test["hoeren_teil1"]["pictures"]:
                self.assertEqual(len(q["options"]), 3)
                questions[q["question_id"]] = q
                for slot in q["slots"]:
                    slots[slot] = q["question_id"]
        self.assertEqual(len(slots), 180)
        cards = {c: t["sprechen_teil3"] for t in self.inventory["tests"] for c in t["sprechen_teil3"]["cards"]}
        for item in self.mapping["items"]:
            if item["kind"] == "hoeren_option":
                self.assertEqual(slots[item["asset_id"]], item["question_id"], item["asset_id"])
                q = questions[item["question_id"]]
                self.assertEqual(q["options"]["abc".index(item["option"])], item["option_text"])
            else:
                self.assertEqual(cards[item["asset_id"]]["speaking_task_id"], item["speaking_task_id"], item["asset_id"])
                self.assertEqual(cards[item["asset_id"]]["teil_id"], item["teil_id"], item["asset_id"])


@unittest.skipUnless(DB_URL and HAVE_HTTPX, "integration test: needs VIZU_WB_TEST_DB_URL and httpx")
class TestIllustrationApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.main import app

        cls.client = TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        cls.user_ids: list = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.audit_log import AuditLog
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids)))
            db.execute(delete(AppSetting).where(AppSetting.key == "goethe_a1_illustrations"))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.commit()
        cls.engine.dispose()

    def setUp(self):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting

        with self.Session() as db:
            db.execute(delete(AppSetting).where(AppSetting.key == "goethe_a1_illustrations"))
            db.commit()

    def make(self, role):
        from app.core.security.jwt import create_user_token
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        with self.Session() as db:
            user = User(email=f"gil-{tag}@vizu-statistics.org.uz", username=f"gil_{tag}", password_hash="x", is_active=True, is_verified=True,
                        is_superuser=False, role=role, is_banned=False, preferred_language="uz")
            db.add(user)
            db.commit()
            self.user_ids.append(user.id)
            return user.id, {"Authorization": f"Bearer {create_user_token(user)}"}

    def test_every_endpoint_needs_staff_and_decisions_need_a_content_editor(self):
        calls = [("GET", API), ("GET", f"{API}/mt01-h1-q3-a/image"), ("GET", f"{API}/composite/mt01-h1-page.png"),
                 ("PUT", f"{API}/mt01-h1-q3-a")]
        body = {"status": "APPROVED"}
        _, student = self.make("STUDENT")
        _, support = self.make("SUPPORT")
        for method, path in calls:
            self.assertEqual(self.client.request(method, path, json=body).status_code, 401, path)
            self.assertEqual(self.client.request(method, path, json=body, headers=student).status_code, 403, path)
        self.assertEqual(self.client.get(API, headers=support).status_code, 200)
        self.assertEqual(self.client.get(f"{API}/mt01-h1-q3-a/image", headers=support).status_code, 200)
        self.assertEqual(self.client.put(f"{API}/mt01-h1-q3-a", json=body, headers=support).status_code, 403)

    def test_files_are_private_png_and_unknown_ids_never_reach_the_disk(self):
        _, editor = self.make("CONTENT_MANAGER")
        r = self.client.get(f"{API}/mt01-h1-q3-a/image", headers=editor)
        self.assertEqual((r.status_code, r.headers["content-type"], r.headers["cache-control"]), (200, "image/png", "private, no-store"))
        self.assertTrue(r.content.startswith(b"\x89PNG"))
        c = self.client.get(f"{API}/composite/mt01-h1-page.png", headers=editor)
        self.assertEqual((c.status_code, c.headers["cache-control"]), (200, "private, no-store"))
        for bad in ("nope", "..%2F..%2Fetc%2Fpasswd", "mt01-h1-q1-z"):
            self.assertEqual(self.client.get(f"{API}/{bad}/image", headers=editor).status_code, 404, bad)
        for bad in ("mapping.json", "..%2Fmapping.json", "x.png"):
            self.assertEqual(self.client.get(f"{API}/composite/{bad}", headers=editor).status_code, 404, bad)

    def test_decision_is_recorded_audited_and_changes_no_modelltest(self):
        from sqlalchemy import func, select

        from app.models.audit_log import AuditLog
        from app.models.listening_content import ListeningContent

        admin_id, editor = self.make("ADMIN")
        with self.Session() as db:
            before = db.scalar(select(func.count()).select_from(ListeningContent).where(ListeningContent.image_url.like("%images_v2%")))
        first = self.client.get(API, headers=editor).json()
        self.assertEqual(first["summary"], {"PENDING": 0, "APPROVED": 240, "REJECTED": 0, "total": 240})
        self.assertFalse(first["live_exam_changed"])
        status = {i["asset_id"]: i["status"] for i in first["items"]}
        self.assertEqual((status["mt01-h1-q1-a"], status["mt01-s3-card1"]), ("APPROVED", "APPROVED"))  # the owner's approval comes from mapping.json
        rej = self.client.put(f"{API}/mt01-h1-q3-a", json={"status": "REJECTED", "note": "  Farbe  "}, headers=editor)
        self.assertEqual((rej.status_code, rej.json()["status"], rej.json()["note"]), (200, "REJECTED", "Farbe"))
        self.assertEqual(self.client.put(f"{API}/mt01-h1-q3-b", json={"status": "PENDING"}, headers=editor).json()["status"], "PENDING")
        after = self.client.get(API, headers=editor).json()
        self.assertEqual(after["summary"], {"PENDING": 1, "APPROVED": 238, "REJECTED": 1, "total": 240})
        self.assertEqual(self.client.put(f"{API}/mt01-h1-q3-a", json={"status": "APPROVED"}, headers=editor).json()["status"], "APPROVED")
        with self.Session() as db:
            actions = list(db.scalars(select(AuditLog.details).where(AuditLog.actor_id == str(admin_id), AuditLog.action == "goethe_a1_illustration_decision")))
            self.assertEqual(sorted(actions), ["mt01-h1-q3-a -> APPROVED", "mt01-h1-q3-a -> REJECTED", "mt01-h1-q3-b -> PENDING"])
            self.assertEqual(db.scalar(select(func.count()).select_from(ListeningContent).where(ListeningContent.image_url.like("%images_v2%"))), before)

    def test_invalid_input_is_refused(self):
        _, editor = self.make("ADMIN")
        for body in ({"status": "PUBLISHED"}, {"status": "APPROVED", "extra": 1}, {"status": "APPROVED", "note": "x" * 301}, {}):
            self.assertEqual(self.client.put(f"{API}/mt01-h1-q3-a", json=body, headers=editor).status_code, 422, body)
        self.assertEqual(self.client.put(f"{API}/unknown", json={"status": "APPROVED"}, headers=editor).status_code, 404)


if __name__ == "__main__":
    unittest.main()
