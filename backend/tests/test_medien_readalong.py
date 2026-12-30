"""Read-along audio books: only a valid sync file of an existing track counts, the word boxes and the audio address follow the book's access rule,
a replaced PDF or a deleted book drops the sync file, the bulk import writes it. Integration test on a throwaway database (VIZU_WB_TEST_DB_URL)."""

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from tests.medien_base import MedienBase, make_pdf
from tests.test_medien_epub_tracks import make_wav


def sync(**over) -> dict:
    return {"version": 1, "duration_ms": 2000, "words": [[2, 0, 100, 100, 500, 200, 0, 400], [2, 0, 700, 100, 500, 200, 400, 900]],
            "chapters": [{"title": "Kapitel 1", "start_ms": 0, "page": 2}], **over}


class TestReadalong(MedienBase):
    def tearDown(self):
        from sqlalchemy import delete

        from app.models.medien import MediaBook

        self.sess.rollback()
        self.sess.execute(delete(MediaBook).where(MediaBook.title.like(f"T{self.tag}%")))
        self.sess.commit()

    def with_track(self, name, **extra):
        book = self.new_book(name, **extra)
        track = self.api("post", f"/admin/medien/books/{book['id']}/tracks", "admin", files={"file": ("01.wav", make_wav(), "audio/wav")}).json()
        return book, track["id"]

    def test_1_only_a_checked_sync_file_is_read(self):
        from app.services.medien import readalong

        good = readalong.parse(json.dumps(sync()).encode())
        self.assertEqual(len(good["words"]), 2)
        for bad in (sync(version=2), sync(words=[]), sync(words=[[2, 0, 100, 100, 500, 200, 500, 400]]), sync(words=[[2, 0, 100, 100, 50000, 200, 0, 400]]),
                    sync(words=[[2, 0, 100, 100, 500, 200, 900, 1000], [2, 0, 100, 100, 500, 200, 0, 100]]), sync(words=[["2", 0, 1, 1, 1, 1, 0, 1]]),
                    sync(duration_ms=None), sync(chapters=[{"title": "", "start_ms": 0, "page": 1}])):
            with self.assertRaises(ValueError):
                readalong.parse(json.dumps(bad).encode())

    def test_2_access_and_lifetime(self):
        from app.services.medien import readalong

        book, track_id = self.with_track("Frei")
        self.assertFalse(self.api("get", f"/medien/books/{book['id']}", "a").json()["readalong"])
        self.api("post", f"/medien/books/{book['id']}/readalong", "a", expect=404)
        readalong.write(book["id"], uuid.uuid4(), sync())  # made for a track the book does not have
        self.assertFalse(self.api("get", f"/medien/books/{book['id']}", "a").json()["readalong"])
        readalong.write(book["id"], track_id, sync())
        self.assertTrue(self.api("get", f"/medien/books/{book['id']}", "a").json()["readalong"])
        r = self.api("post", f"/medien/books/{book['id']}/readalong", "a")
        self.assertIn("no-store", r.headers["cache-control"])
        data = r.json()
        self.assertEqual((len(data["words"]), data["duration_ms"], data["chapters"][0]["title"]), (2, 2000, "Kapitel 1"))
        self.assertNotIn("track_id", data)
        audio = self.api("get", data["audio_url"].removeprefix("/api/v1"), None)
        self.assertEqual(audio.headers["content-type"], "audio/wav")
        self.api("post", f"/medien/books/{book['id']}/readalong", None, expect=401)

        self.api("post", f"/admin/medien/books/{book['id']}/file", "admin", files={"file": ("n.pdf", make_pdf(3, "neu"), "application/pdf")})
        self.assertFalse(readalong.path_of(book["id"]).exists())  # its boxes belonged to the old pages
        readalong.write(book["id"], track_id, sync())
        self.api("delete", f"/admin/medien/books/{book['id']}/tracks/{track_id}", "admin", expect=None)
        self.api("post", f"/medien/books/{book['id']}/readalong", "a", expect=404)
        self.api("delete", f"/admin/medien/books/{book['id']}", "admin", expect=None)
        self.assertFalse(readalong.path_of(book["id"]).exists())

    def test_3_paid_and_draft_books_stay_closed(self):
        from app.services.medien import readalong

        paid, track_id = self.with_track("Bezahlt", access_type="PAID", price=1000)
        readalong.write(paid["id"], track_id, sync())
        self.api("post", f"/medien/books/{paid['id']}/readalong", "a", expect=403)
        self.api("post", f"/medien/books/{paid['id']}/readalong", "admin")
        draft, track_id = self.with_track("Entwurf", status="DRAFT")
        readalong.write(draft["id"], track_id, sync())
        self.api("post", f"/medien/books/{draft['id']}/readalong", "a", expect=404)
        self.api("post", f"/medien/books/{draft['id']}/readalong", "admin")

    def test_4_import_writes_the_sync_file(self):
        from app.models.medien import MediaBook
        from app.scripts.medien_books_import import ManifestError, apply_plan, build_plan
        from app.services.medien import readalong

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "b.pdf").write_bytes(make_pdf(3, "hoer"))
            (folder / "01.wav").write_bytes(make_wav())
            (folder / "sync.json").write_text(json.dumps(sync()), encoding="utf-8")
            item = {"title": self.title("Hörbuch"), "file": "b.pdf", "tracks": [{"file": "01.wav", "title": "Ganzes Buch"}], "readalong": "sync.json"}
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps({"books": [{**item, "tracks": item["tracks"] * 2}]}), encoding="utf-8")
            with self.assertRaises(ManifestError):
                build_plan(self.sess, folder)  # two tracks: the times would not fit
            manifest.write_text(json.dumps({"books": [item]}), encoding="utf-8")
            plan = build_plan(self.sess, folder)
            apply_plan(self.sess, folder, plan["plan_id"])
            book = self.sess.query(MediaBook).filter_by(title=item["title"]).one()
            self.assertEqual(book.status, "DRAFT")
            self.assertIsNotNone(readalong.current(self.sess, book))


if __name__ == "__main__":
    unittest.main()
