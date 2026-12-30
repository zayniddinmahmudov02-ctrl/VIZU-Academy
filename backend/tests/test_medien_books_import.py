"""app.scripts.medien_books_import: plan changes nothing, apply needs the plan id, creates category / book / cover / tracks, skips what exists (same
file or title), fills only empty fields of existing books, and a second run adds nothing. Integration test on a throwaway database
(VIZU_WB_TEST_DB_URL)."""

import json
import tempfile
import unittest
from pathlib import Path

from tests.medien_base import MedienBase, make_pdf, make_png
from tests.test_medien_epub_tracks import make_wav


class TestBooksImport(MedienBase):
    def tearDown(self):
        from sqlalchemy import delete

        from app.models.medien import MediaBook, MediaCategory

        self.sess.rollback()
        self.sess.execute(delete(MediaBook).where(MediaBook.title.like(f"T{self.tag}%")))
        self.sess.execute(delete(MediaCategory).where(MediaCategory.name.like(f"K{self.tag}%")))
        self.sess.commit()

    def test_plan_apply_and_rerun(self):
        from app.models.medien import MediaBook, MediaBookTrack, MediaCategory
        from app.scripts.medien_books_import import ManifestError, apply_plan, build_plan

        old = self.new_book("Alt", description="bleibt", level=None)
        category = f"K{self.tag} Dramen"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "new.pdf").write_bytes(make_pdf(3, "neu"))
            (folder / "copy.pdf").write_bytes((self.stored(old)).read_bytes())
            (folder / "cover.png").write_bytes(make_png())
            (folder / "01.wav").write_bytes(make_wav())
            (folder / "manifest.json").write_text(json.dumps({
                "categories": [{"name": category, "sort_order": 5}],
                "books": [
                    {"title": self.title("Neu"), "author": "A", "description": "Kurz.", "level": "B1", "category": category, "status": "PUBLISHED",
                     "file": "new.pdf", "cover": "cover.png", "tracks": [{"file": "01.wav", "title": "Kapitel 1"}]},
                    {"title": self.title("Nur Audio"), "category": category, "tracks": [{"file": "01.wav"}]},
                    {"title": self.title("Kopie"), "file": "copy.pdf", "status": "PUBLISHED"},
                    {"title": self.title("alt").upper(), "tracks": [{"file": "01.wav"}]},
                ],
                "updates": [{"title": old["title"], "category": category, "level": "A1", "description": "neu"}],
            }), encoding="utf-8")

            before = self.disk()
            plan = build_plan(self.sess, folder)
            self.assertEqual((len(plan["create"]), len(plan["updates"]), len(plan["skip"])), (2, 1, 2))
            self.assertEqual(self.disk(), before)
            self.assertIsNone(self.sess.query(MediaCategory).filter_by(name=category).first())
            with self.assertRaises(ManifestError):
                apply_plan(self.sess, folder, "000000000000")

            result = apply_plan(self.sess, folder, plan["plan_id"])
            self.assertEqual(result, {"categories": 1, "created": 2, "updated": 1, "skipped": 2})
            book = self.sess.query(MediaBook).filter_by(title=self.title("Neu")).one()
            self.assertEqual((book.status, book.access_type, book.level, book.page_count, book.file_format), ("PUBLISHED", "FREE", "B1", 3, "pdf"))
            self.assertEqual(self.sess.query(MediaBookTrack).filter_by(book_id=book.id).one().title, "Kapitel 1")
            self.assertEqual(len(self.disk()), len(before) + 4)  # book, cover, two tracks
            audio_only = self.sess.query(MediaBook).filter_by(title=self.title("Nur Audio")).one()
            self.assertEqual((audio_only.status, audio_only.file_key), ("DRAFT", None))
            updated = self.refresh(MediaBook, old["id"])
            self.assertEqual((updated.level, updated.description, updated.category_id), ("A1", "bleibt", book.category_id))
            detail = self.api("get", f"/medien/books/{book.id}", "a").json()
            self.assertEqual((detail["locked"], len(detail["tracks"])), (False, 1))
            self.api("get", f"/medien/books/{audio_only.id}", "a", expect=404)  # a draft is hidden from students

            again = build_plan(self.sess, folder)
            self.assertEqual((again["categories"], again["create"], again["updates"]), ([], [], []))

    def test_bad_manifest_is_refused(self):
        from app.scripts.medien_books_import import ManifestError, build_plan

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "x.pdf").write_bytes(b"not a pdf at all")
            for book in ({"title": self.title("X"), "file": "x.pdf"}, {"title": self.title("X"), "file": "../x.pdf"},
                         {"title": self.title("X")}, {"title": self.title("X"), "category": "gibt es nicht", "file": "x.pdf"}):
                (folder / "manifest.json").write_text(json.dumps({"books": [book]}), encoding="utf-8")
                with self.assertRaises(ManifestError):
                    build_plan(self.sess, folder)

    def stored(self, book) -> Path:
        from app.models.medien import MediaBook
        from app.services.medien import common as c

        return c.file_path(self.refresh(MediaBook, book["id"]).file_key)


if __name__ == "__main__":
    unittest.main()
