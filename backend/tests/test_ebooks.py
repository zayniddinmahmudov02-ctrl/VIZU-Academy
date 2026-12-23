"""E-books: the "VIZU-Books Javoni" shelf (level books, `access_type = COURSE`): SOON / LOCKED / OPEN per level, access by the level's course (here legacy
Premium stands in for an order; staff always), no preview and no purchase for a level book, one book per level, the chunked upload up to 1 GB, and the
401/403 rules. Integration test on a throwaway database (VIZU_WB_TEST_DB_URL)."""

import unittest
from datetime import datetime, timedelta, timezone

from tests.medien_base import MedienBase, make_pdf


class TestEbooks(MedienBase):
    def level_book(self, level, name=None, pdf=True, **extra):
        body = {"title": self.title(name or f"Level {level}"), "author": "VIZU", "language": "de", "level": level, "status": "PUBLISHED", "access_type": "COURSE", **extra}
        book = self.api("post", "/admin/medien/books", "admin", json=body).json()
        if pdf:
            book = self.api("post", f"/admin/medien/books/{book['id']}/file", "admin", files={"file": ("b.pdf", make_pdf(12, "L"), "application/pdf")}).json()
        return book

    def shelf(self, who):
        r = self.api("get", "/medien/ebooks/shelf", who)
        self.assertEqual(r.headers["cache-control"], "private, no-store")
        return {i["level"]: i for i in r.json()["items"]}

    def clear_level_books(self):
        from sqlalchemy import delete

        from app.models.medien import MediaBook

        self.sess.rollback()
        self.sess.execute(delete(MediaBook).where(MediaBook.access_type == "COURSE", MediaBook.title.like(f"T{self.tag}%")))
        self.sess.commit()

    def test_1_shelf_states_and_course_access(self):
        self.clear_level_books()
        self.assertEqual(set(self.shelf("a")), {"A1", "A2", "B1", "B2", "C1"})
        a1 = self.level_book("A1")
        self.level_book("B1", pdf=False)  # no file yet: still "in preparation"
        shelf = self.shelf("a")
        self.assertEqual(shelf["A1"]["state"], "LOCKED")
        self.assertEqual(shelf["A1"]["book"]["id"], a1["id"])
        self.assertEqual(shelf["B1"]["state"], "SOON")
        self.assertIsNone(shelf["B1"]["book"])
        self.assertNotIn("file_key", str(shelf["A1"]))
        # a student without the course gets neither the file nor a preview
        detail = self.api("get", f"/medien/books/{a1['id']}", "a").json()
        self.assertEqual((detail["locked"], detail["preview_available"], detail["can_download"]), (True, False, False))
        self.api("post", f"/medien/books/{a1['id']}/open", "a", expect=403)
        self.api("post", f"/medien/books/{a1['id']}/payment-request", "a", expect=None)  # never a purchase path
        # the level book is not in the Bibliothek lists
        ids = [b["id"] for b in self.api("get", "/medien/books?page_size=60", "a").json()["items"]]
        self.assertNotIn(a1["id"], ids)
        # a student who has the course (legacy Premium counts like an order) opens it; so does staff
        self.users["b"].premium_until = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=30)
        self.sess.commit()
        try:
            self.assertEqual(self.shelf("b")["A1"]["state"], "OPEN")
            opened = self.api("post", f"/medien/books/{a1['id']}/open", "b").json()
            self.assertEqual(opened["mode"], "full")
        finally:
            self.users["b"].premium_until = None
            self.sess.commit()
        self.assertEqual(self.shelf("admin")["A1"]["state"], "OPEN")
        self.assertEqual(self.shelf("a")["A1"]["state"], "LOCKED")

    def test_2_one_book_per_level_and_rules(self):
        self.clear_level_books()
        first = self.level_book("A2", pdf=False)
        self.assertEqual((first["access_type"], first["price"]), ("COURSE", None))
        r = self.api("post", "/admin/medien/books", "admin", expect=409, json={"title": self.title("Second"), "language": "de", "level": "A2", "access_type": "COURSE"})
        self.assertIn("LEVEL_BOOK_EXISTS", r.text)
        self.api("post", "/admin/medien/books", "admin", expect=422, json={"title": self.title("NoLevel"), "language": "de", "access_type": "COURSE"})
        # a price on a level book is dropped; a PAID book may share the level tag
        priced = self.api("put", f"/admin/medien/books/{first['id']}", "admin", json={"price": 5000}).json()
        self.assertIsNone(priced["price"])
        self.new_book("PaidA2", access_type="PAID", price=1000, level="A2")
        # moving the book to a level that has one already is refused
        self.level_book("C1", pdf=False)
        self.api("put", f"/admin/medien/books/{first['id']}", "admin", expect=409, json={"level": "C1"})
        # songs / films cannot be COURSE
        self.api("post", "/admin/medien/songs", "admin", expect=422, json={"title": self.title("S"), "language": "de", "access_type": "COURSE", "level": "A1"})

    def test_3_chunked_upload_and_permissions(self):
        from app.services.medien import admin as svc

        self.clear_level_books()
        book = self.level_book("B2", pdf=False)
        data = make_pdf(40, "Big")
        url = f"/admin/medien/books/{book['id']}/file"
        self.api("post", f"{url}/init", None, expect=401, json={"filename": "a.pdf", "size": len(data)})
        self.api("post", f"{url}/init", "a", expect=403, json={"filename": "a.pdf", "size": len(data)})
        self.api("post", f"{url}/init", "admin", expect=422, json={"filename": "a.pdf", "size": 1024 * 1024 * 1024 + 1})
        self.api("post", f"{url}/init", "admin", expect=422, json={"filename": "a.exe", "size": 10})
        old = svc.CHUNK_SIZE
        svc.CHUNK_SIZE = 4096  # small chunks in the test
        try:
            init = self.api("post", f"{url}/init", "admin", json={"filename": "Buch B2.pdf", "size": len(data)}).json()
            self.assertEqual(init["chunk_size"], 4096)
            up = f"{url}/{init['upload_id']}"
            self.api("post", f"{up}/complete", "admin", expect=409)  # nothing sent yet
            self.api("put", f"{up}/0", "a", expect=403, content=data[:4096])
            for i in range(init["chunks"]):
                self.api("put", f"{up}/{i}", "admin", content=data[i * 4096:(i + 1) * 4096])
            done = self.api("post", f"{up}/complete", "admin").json()
        finally:
            svc.CHUNK_SIZE = old
        self.assertEqual((done["file_size"], done["page_count"], done["file_format"]), (len(data), 40, "pdf"))
        self.assertEqual(self.shelf("admin")["B2"]["book"]["page_count"], 40)
        # a non-PDF is refused and nothing stays on disk
        before = self.disk()
        svc.CHUNK_SIZE = 4096
        try:
            init = self.api("post", f"{url}/init", "admin", json={"filename": "x.pdf", "size": 100}).json()
            self.api("put", f"{url}/{init['upload_id']}/0", "admin", content=b"MZ" + b"0" * 98)
            self.api("post", f"{url}/{init['upload_id']}/complete", "admin", expect=400)
        finally:
            svc.CHUNK_SIZE = old
        self.assertEqual(self.disk(), before)
        # an abort removes the chunks; another book's upload id is not found
        init = self.api("post", f"{url}/init", "admin", json={"filename": "y.pdf", "size": 100}).json()
        other = self.level_book("C1", pdf=False)
        self.api("delete", f"/admin/medien/books/{other['id']}/file/{init['upload_id']}", "admin", expect=404)
        self.api("delete", f"{url}/{init['upload_id']}", "admin", expect=204)

    def test_4_shelf_needs_login(self):
        self.api("get", "/medien/ebooks/shelf", None, expect=401)


if __name__ == "__main__":
    unittest.main()
