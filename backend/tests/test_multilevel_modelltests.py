"""Multilevel Modelltests 1–10 (app/data/multilevel, app/services/mock_exam/multilevel_service.py): the data files
(all from the owner's PDFs without keys, 35 Lesen + 35 Hören questions each; 2–10 from the 2026 PDF), super-admin-only
endpoints (401/403), and against PostgreSQL (VIZU_WB_TEST_DB_URL) the idempotent import, the publish guard and the key rules."""

import os
import re
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
DATA = Path(__file__).resolve().parents[1] / "app" / "data" / "multilevel"
PDF_2026 = "Multilevel Mock Test 2026 - Modelltest 1-10.pdf"
HOEREN_PARTS = [5, 5, 6, 7, 6, 6]


def _docs():
    from app.services.mock_exam.multilevel_service import load_docs

    return {d["number"]: d for d in load_docs()}


class TestMultilevelData(unittest.TestCase):
    def test_ten_tests_numbered(self):
        docs = _docs()
        self.assertEqual(sorted(docs), list(range(1, 11)))
        for n, d in docs.items():
            self.assertEqual(d["title"], f"Modelltest {n}")
            self.assertEqual(d["origin"], "pdf")
            self.assertEqual(d["source_pdf"], "Multilevel Mock Variant 1.pdf" if n == 1 else PDF_2026)

    def test_pdf_tests_have_no_invented_keys(self):
        for n in range(1, 11):
            d = _docs()[n]
            for k in d["kompetenzen"]:
                for t in k["teile"]:
                    for q in t["questions"]:
                        self.assertFalse(any(o.get("correct") for o in q["options"]), f"MT{n} {q['no']}")

    def test_every_test_has_four_sections_35_lesen_and_35_hoeren(self):
        for n, d in _docs().items():
            komps = {k["type"]: k for k in d["kompetenzen"]}
            self.assertEqual([k["type"] for k in d["kompetenzen"]], ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"], n)
            for section in ("LESEN", "HOEREN"):
                numbers = [q["no"] for t in komps[section]["teile"] for q in t["questions"]]
                self.assertEqual(numbers, [f"A{i}" for i in range(1, 36)], (n, section))
            self.assertEqual([len(t["questions"]) for t in komps["HOEREN"]["teile"]], HOEREN_PARTS, n)
            # Teil 4 / 5 of the old variants 5 and 6 have 10 + 8 questions, all others 9 + 9
            self.assertEqual([len(t["questions"]) for t in komps["LESEN"]["teile"]], [5, 5, 7, 10, 8] if n in (5, 6) else [5, 5, 7, 9, 9], n)
            self.assertEqual([len(komps[s]["teile"]) for s in ("SCHREIBEN", "SPRECHEN")], [3, 4], n)
            for k in d["kompetenzen"]:
                for t in k["teile"]:
                    blob = str(t)
                    self.assertFalse(any(bad in blob for bad in ("\x00", "\u0308", "VIZU ACADEMY |")), (n, k["type"], t["title"]))
                    if t.get("image"):
                        self.assertTrue((DATA / "images" / t["image"]).is_file(), t["image"])

    def test_lesen_texts_are_not_repeated_between_tests(self):
        seen = {}
        for n, d in _docs().items():
            for k in d["kompetenzen"]:
                for t in k["teile"]:
                    text = re.sub(r"\s+", " ", t["text"]).strip()
                    if k["type"] == "LESEN" and len(text.split()) > 40:
                        self.assertNotIn(text, seen, (n, seen.get(text)))
                        seen[text] = n


class TestMultilevelEndpointsAuth(unittest.TestCase):
    def test_http_401_and_403(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from types import SimpleNamespace

        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        some = uuid.uuid4()
        calls = [("get", f"/api/v1/mock-exam/model-tests/{some}/review", None),
                 ("get", f"/api/v1/mock-exam/model-tests/{some}/source-pdf", None),
                 ("put", f"/api/v1/mock-exam/questions/{some}/key", {"option_ids": []}),
                 ("put", f"/api/v1/mock-exam/questions/{some}/text", {"question_text": "x"}),
                 ("put", f"/api/v1/mock-exam/question-options/{some}/text", {"option_text": "x"})]
        for method, url, body in calls:
            self.assertEqual(getattr(client, method)(url, **({"json": body} if body else {})).status_code, 401, url)
        for role in ("ADMIN", "CONTENT_MANAGER", "TEACHER", "STUDENT"):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role)
            try:
                for method, url, body in calls:
                    with self.subTest(role=role, url=url):
                        self.assertEqual(getattr(client, method)(url, **({"json": body} if body else {})).status_code, 403)
            finally:
                app.dependency_overrides.pop(get_current_user, None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestMultilevelImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.services.mock_exam import multilevel_service as svc

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        provider = db.scalar(select(CertificationProvider).where(CertificationProvider.code == svc.PROVIDER_CODE))
        cls.created_provider = provider is None
        if provider is None:
            provider = CertificationProvider(name=f"National test {uuid.uuid4().hex[:6]}", code=svc.PROVIDER_CODE, is_active=True)
            db.add(provider)
            db.commit()
        if db.scalar(select(MockExamLevel).where(MockExamLevel.provider_id == provider.id, MockExamLevel.title == svc.LEVEL_TITLE)):
            db.close()
            raise unittest.SkipTest("the test database already holds the Multilevel level")
        cls.provider_id = provider.id
        db.close()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.patches = [patch.object(type(svc.SOURCES), "ROOT", root / "sources"),
                       patch.object(svc.LocalStorage, "ROOT", root / "uploads")]
        for p in cls.patches:
            p.start()
        cls.pdf_dir = root / "pdfs"
        cls.pdf_dir.mkdir()
        for name in ("Multilevel Mock Variant 1.pdf", PDF_2026):
            (cls.pdf_dir / name).write_bytes(b"%PDF-1.4\n% test " + name.encode())

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.services.mock_exam import multilevel_service as svc

        with cls.Session() as db:
            for level in db.query(MockExamLevel).filter(MockExamLevel.provider_id == cls.provider_id, MockExamLevel.title == svc.LEVEL_TITLE):
                db.delete(level)
            if cls.created_provider:
                db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.commit()
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    def test_import_idempotent_guard_and_keys(self):
        from fastapi import HTTPException
        from sqlalchemy import select

        from app.models.mock_question import MockQuestion
        from app.models.model_test import ModelTest
        from app.models.reading_content import ReadingContent
        from app.models.teil import Teil
        from app.models.kompetenz import Kompetenz
        from app.schemas.mock_exam import ModelTestUpdate
        from app.services.mock_exam import hierarchy_service
        from app.services.mock_exam import multilevel_service as svc

        with self.Session() as db:
            first = svc.plan(db, self.pdf_dir)
            self.assertTrue(first["create_level"])
            self.assertEqual([i["action"] for i in first["items"]], ["create"] * 10)
            with self.assertRaises(RuntimeError):
                svc.apply(db, "wrong", self.pdf_dir)
            result = svc.apply(db, first["plan_id"], self.pdf_dir)
            self.assertEqual(sum(1 for r in result["results"] if r["pdf_stored"]), 10)

        with self.Session() as db:
            again = svc.plan(db, self.pdf_dir)
            self.assertEqual([i["action"] for i in again["items"]], ["skip"] * 10)
            svc.apply(db, again["plan_id"], self.pdf_dir)
            tests = {t.title: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id == result["level_id"]))}
            self.assertEqual(len(tests), 10)
            self.assertTrue(all(t.status == "DRAFT" for t in tests.values()))

            mt1, mt7 = tests["Modelltest 1"], tests["Modelltest 7"]
            info = svc.source_info(db, mt1.id)
            self.assertTrue(info["has_source_pdf"])
            self.assertTrue(info["review"])
            self.assertEqual(info["readiness"]["keys_set"], 0)
            self.assertTrue(svc.source_pdf_path(db, mt1.id).read_bytes().startswith(b"%PDF"))
            with self.assertRaises(HTTPException) as ctx:
                svc.source_pdf_path(db, uuid.uuid4())
            self.assertEqual(ctx.exception.status_code, 404)

            # Modelltest 1–6 (2026-11-18): missing keys / audio are warnings only — the guard lets them through (no status change here)
            r1 = svc.readiness(db, mt1.id)
            self.assertEqual((r1["ready"], r1["warn_only"], r1["publishable"]), (False, True, True))
            self.assertTrue(any("ohne Lösung" in w for w in r1["warnings"]))
            svc.assert_publishable(db, mt1.id)  # does not raise
            # 7–10 keep the full publish rule: no keys and no Hören audio yet → refused
            with self.assertRaises(HTTPException) as ctx:
                hierarchy_service.update_model_test(db, mt7.id, ModelTestUpdate(status="PUBLISHED"))
            self.assertIn("ohne Audio", ctx.exception.detail)
            r7 = svc.readiness(db, mt7.id)
            self.assertEqual((len(r7["missing_keys"]), len(r7["missing_audio"]), r7["missing_sections"]), (70, 6, []))

            q = db.scalar(select(MockQuestion).join(ReadingContent, MockQuestion.reading_content_id == ReadingContent.id)
                          .join(Teil, ReadingContent.teil_id == Teil.id).join(Kompetenz, Teil.kompetenz_id == Kompetenz.id)
                          .where(Kompetenz.model_test_id == mt1.id).order_by(Teil.sort_order, MockQuestion.sort_order))
            options = [o.id for o in q.options]
            with self.assertRaises(HTTPException):
                svc.set_question_key(db, q.id, options[:2])
            with self.assertRaises(HTTPException):
                svc.set_question_key(db, q.id, [uuid.uuid4()])
            svc.set_question_key(db, q.id, [options[1]])
            self.assertEqual([o.is_correct for o in db.get(MockQuestion, q.id).options].count(True), 1)
            self.assertEqual(svc.readiness(db, mt1.id)["keys_set"], 1)
            svc.set_question_key(db, q.id, [])
            self.assertEqual(svc.readiness(db, mt1.id)["keys_set"], 0)

            from app.schemas.mock_exam import PublicQuestion

            dumped = PublicQuestion.model_validate(q, from_attributes=True).model_dump()
            self.assertNotIn("is_correct", str(dumped))
            self.assertNotIn("explanation", dumped)
            self.assertTrue(all(set(o) == {"id", "option_text", "sort_order"} for o in dumped["options"]))


if __name__ == "__main__":
    unittest.main()
