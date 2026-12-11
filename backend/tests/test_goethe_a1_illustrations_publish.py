"""Publishing the new Goethe A1 picture pages (services/mock_exam/goethe_a1_illustrations_publish.py): plan / apply --confirm / rollback on a throw-away
Modelltest (PostgreSQL via VIZU_WB_TEST_DB_URL). Checks the approval gate, the id / hash / original-picture guards, that only the two picture URLs change
(never questions, audio, points, text), the audit entries, a wrong plan id and the rollback. Also that the real mapping.json is publishable as written."""

import hashlib
import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
V2 = Path(__file__).resolve().parents[1] / "app" / "data" / "goethe_a1" / "images_v2"
OLD_H, OLD_S = "/uploads/images/mock-exams/goethe-a1/ga01-h1.jpg", "/uploads/images/mock-exams/goethe-a1/ga01-s3.jpg"
NEW_H, NEW_S = "/uploads/images/mock-exams/goethe-a1/mt01-h1-page.png", "/uploads/images/mock-exams/goethe-a1/mt01-s3-sheet.png"


class TestRealMapping(unittest.TestCase):
    def test_the_shipped_pages_match_their_recorded_hashes_and_cover_every_picture_once(self):
        mapping = json.loads((V2 / "mapping.json").read_text(encoding="utf-8"))
        covered = [a for c in mapping["composites"] for a in c["covers"]]
        self.assertEqual(sorted(covered), sorted(i["asset_id"] for i in mapping["items"]))
        for c in mapping["composites"]:
            self.assertEqual(hashlib.sha256((V2 / "pages" / c["name"]).read_bytes()).hexdigest(), c["sha256"], c["name"])
            first = next(i for i in mapping["items"] if i["asset_id"] == c["covers"][0])
            self.assertEqual(first["page"], c["name"])
            self.assertTrue(all(i["teil_id"] == first["teil_id"] for i in mapping["items"] if i["page"] == c["name"]), "one Teil per page")


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestPublish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.storage.local import LocalStorage
        from app.models.certification_provider import CertificationProvider
        from app.models.kompetenz import Kompetenz
        from app.models.listening_content import ListeningContent
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.speaking_task import SpeakingTask
        from app.models.teil import Teil

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        tag = uuid.uuid4().hex[:6]
        with cls.Session() as db:
            provider = CertificationProvider(name=f"GIP {tag}", code=f"GIP{tag}".upper(), is_active=True)
            db.add(provider)
            db.flush()
            level = MockExamLevel(provider_id=provider.id, level="A1", is_active=True, sort_order=1)
            db.add(level)
            db.flush()
            test = ModelTest(level_id=level.id, title="Modelltest 1", status="PUBLISHED", sort_order=1)
            db.add(test)
            db.flush()
            kh = Kompetenz(model_test_id=test.id, type="HOEREN", title="Hören", total_points=25, duration_minutes=20, sort_order=1)
            ks = Kompetenz(model_test_id=test.id, type="SPRECHEN", title="Sprechen", total_points=25, duration_minutes=15, sort_order=2)
            db.add_all([kh, ks])
            db.flush()
            th = Teil(kompetenz_id=kh.id, title="Teil 1", points=6, sort_order=1)
            ts = Teil(kompetenz_id=ks.id, title="Teil 3", points=6, sort_order=3)
            db.add_all([th, ts])
            db.flush()
            lc = ListeningContent(teil_id=th.id, audio_url="/protected/x.mp3", image_url=OLD_H)
            task = SpeakingTask(teil_id=ts.id, task_text="Bitten und Fragen", image_url=OLD_S)
            db.add_all([lc, task])
            db.commit()
            cls.ids = {"provider": provider.id, "level": level.id, "test": test.id, "teil_h": th.id, "teil_s": ts.id, "lc": lc.id, "task": task.id}
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.data = root / "data"
        pages = cls.data / "images_v2" / "pages"
        pages.mkdir(parents=True)
        cls.sha = {}
        for name in ("mt01-h1-page.png", "mt01-s3-sheet.png"):
            (pages / name).write_bytes(b"\x89PNG-fake-" + name.encode())
            cls.sha[name] = hashlib.sha256((pages / name).read_bytes()).hexdigest()
        cls.patch = patch.object(LocalStorage, "ROOT", root / "uploads")
        cls.patch.start()
        cls.root = root

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest

        cls.patch.stop()
        with cls.Session() as db:
            db.execute(delete(AuditLog).where(AuditLog.action.in_(["goethe_a1_illustrations_publish", "goethe_a1_illustrations_rollback"]), AuditLog.details.like(f"%{cls.ids['teil_h']}%")))
            db.execute(delete(AuditLog).where(AuditLog.action.in_(["goethe_a1_illustrations_publish", "goethe_a1_illustrations_rollback"]), AuditLog.details.like(f"%{cls.ids['teil_s']}%")))
            db.execute(delete(AppSetting).where(AppSetting.key == "goethe_a1_illustrations"))
            db.execute(delete(ModelTest).where(ModelTest.id == cls.ids["test"]))
            db.execute(delete(MockExamLevel).where(MockExamLevel.id == cls.ids["level"]))
            db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.ids["provider"]))
            db.commit()
        cls.engine.dispose()
        cls.tmp.cleanup()

    def mapping(self, *, rejected=False, wrong_test=False, bad_hash=False):
        ids = self.ids
        items, composites = [], []
        for name, section, teil, row_key, covers in (("mt01-h1-page.png", "HOEREN", "teil_h", "lc", ["a1", "a2"]), ("mt01-s3-sheet.png", "SPRECHEN", "teil_s", "task", ["c1", "c2"])):
            for k, asset in enumerate(covers):
                item = {"asset_id": f"mt01-{asset}", "status": "REJECTED" if rejected and k == 0 and section == "HOEREN" else "APPROVED", "model_test_number": 1, "model_test_id": str(uuid.uuid4() if wrong_test else ids["test"]),
                        "section": section, "teil": 1 if section == "HOEREN" else 3, "teil_id": str(ids[teil]), "old_image": "ga01-x.jpg", "new_image": "png/x.png", "page": name, "kind": "x"}
                item |= {"listening_content_id": str(ids["lc"])} if section == "HOEREN" else {"speaking_task_id": str(ids["task"])}
                items.append(item)
            composites.append({"name": name, "replaces": "ga01-h1.jpg" if section == "HOEREN" else "ga01-s3.jpg", "complete": True, "covers": [f"mt01-{a}" for a in covers],
                               "sha256": "0" * 64 if bad_hash else self.sha[name]})
        (self.data / "images_v2").mkdir(parents=True, exist_ok=True)
        (self.data / "images_v2" / "mapping.json").write_text(json.dumps({"items": items, "composites": composites}), encoding="utf-8")

    def urls(self):
        from app.models.listening_content import ListeningContent
        from app.models.speaking_task import SpeakingTask

        with self.Session() as db:
            return db.get(ListeningContent, self.ids["lc"]).image_url, db.get(SpeakingTask, self.ids["task"]).image_url

    def reset(self):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.listening_content import ListeningContent
        from app.models.speaking_task import SpeakingTask

        with self.Session() as db:
            db.get(ListeningContent, self.ids["lc"]).image_url = OLD_H
            db.get(SpeakingTask, self.ids["task"]).image_url = OLD_S
            db.execute(delete(AppSetting).where(AppSetting.key == "goethe_a1_illustrations"))
            db.commit()

    def setUp(self):
        self.reset()

    def run_plan(self, **kw):
        from app.services.mock_exam import goethe_a1_illustrations_publish as pub

        with self.Session() as db:
            return pub.plan(db, self.data, **kw)

    def run_apply(self, confirm, **kw):
        from app.services.mock_exam import goethe_a1_illustrations_publish as pub

        with self.Session() as db:
            return pub.apply(db, confirm, self.data, **kw)

    def test_plan_is_read_only_and_publishes_both_pages(self):
        self.mapping()
        plan = self.run_plan()
        self.assertEqual([p["action"] for p in plan["pages"]], ["publish", "publish"])
        self.assertEqual(self.urls(), (OLD_H, OLD_S))
        self.assertEqual(plan["plan_id"], self.run_plan()["plan_id"])

    def test_apply_changes_only_the_two_urls_copies_the_files_and_audits(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog
        from app.models.listening_content import ListeningContent
        from app.models.speaking_task import SpeakingTask

        self.mapping()
        with self.assertRaises(RuntimeError):
            self.run_apply("wrongid00000")
        self.assertEqual(self.urls(), (OLD_H, OLD_S))
        result = self.run_apply(self.run_plan()["plan_id"])
        self.assertEqual(sorted(result["changed"]), ["mt01-h1-page.png", "mt01-s3-sheet.png"])
        self.assertEqual(self.urls(), (NEW_H, NEW_S))
        for name in ("mt01-h1-page.png", "mt01-s3-sheet.png"):
            copied = self.root / "uploads" / "images" / "mock-exams" / "goethe-a1" / name
            self.assertEqual(hashlib.sha256(copied.read_bytes()).hexdigest(), self.sha[name])
        with self.Session() as db:
            self.assertEqual(db.get(ListeningContent, self.ids["lc"]).audio_url, "/protected/x.mp3")
            self.assertEqual(db.get(SpeakingTask, self.ids["task"]).task_text, "Bitten und Fragen")
            logs = list(db.scalars(select(AuditLog.details).where(AuditLog.action == "goethe_a1_illustrations_publish", AuditLog.details.like(f"%{self.ids['teil_h']}%"))))
            self.assertEqual(len(logs), 1)
            self.assertIn(f"{OLD_H} -> {NEW_H}", logs[0])
        again = self.run_plan()
        self.assertEqual([(p["action"], p["reason"]) for p in again["pages"]], [("skip", "already published")] * 2)

    def test_one_picture_not_approved_blocks_its_page_only(self):
        self.mapping(rejected=True)
        plan = self.run_plan()
        self.assertEqual([(p["page"], p["action"]) for p in plan["pages"]], [("mt01-h1-page.png", "skip"), ("mt01-s3-sheet.png", "publish")])
        self.run_apply(plan["plan_id"])
        self.assertEqual(self.urls(), (OLD_H, NEW_S))

    def test_a_stored_rejection_beats_the_approval_in_the_mapping(self):
        from app.models.app_setting import AppSetting

        self.mapping()
        with self.Session() as db:
            db.add(AppSetting(key="goethe_a1_illustrations", value={"items": {"mt01-c2": {"status": "REJECTED"}}}))
            db.commit()
        self.assertEqual([p["action"] for p in self.run_plan()["pages"]], ["publish", "skip"])

    def test_foreign_ids_a_wrong_hash_and_an_unexpected_current_picture_are_refused(self):
        self.mapping(wrong_test=True)
        self.assertEqual({p["action"] for p in self.run_plan()["pages"]}, {"skip"})
        self.mapping(bad_hash=True)
        self.assertEqual({p["action"] for p in self.run_plan()["pages"]}, {"skip"})
        self.mapping()
        from app.models.listening_content import ListeningContent

        with self.Session() as db:
            db.get(ListeningContent, self.ids["lc"]).image_url = "/uploads/images/mock-exams/other.jpg"
            db.commit()
        self.assertEqual([p["action"] for p in self.run_plan()["pages"]], ["skip", "publish"])

    def test_rollback_points_the_pages_back_and_is_audited(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        self.mapping()
        self.run_apply(self.run_plan()["plan_id"])
        undo = self.run_plan(rollback=True)
        self.assertEqual([p["action"] for p in undo["pages"]], ["rollback", "rollback"])
        self.run_apply(undo["plan_id"], rollback=True)
        self.assertEqual(self.urls(), (OLD_H, OLD_S))
        with self.Session() as db:
            self.assertEqual(db.scalar(select(AuditLog.details).where(AuditLog.action == "goethe_a1_illustrations_rollback", AuditLog.details.like(f"%{self.ids['teil_s']}%"))).count("->"), 1)
        self.assertEqual({p["action"] for p in self.run_plan(rollback=True)["pages"]}, {"skip"})


if __name__ == "__main__":
    unittest.main()
