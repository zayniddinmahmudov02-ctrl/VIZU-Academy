"""EPUB books and book audio tracks: the reader gets sanitised chapters only (no scripts, links or outside pictures), the book's access rule covers
chapters, tracks and their streams, admin endpoints need content-editor rights, deleting the book removes the files. Integration test on a throwaway
database (VIZU_WB_TEST_DB_URL)."""

import base64
import io
import unittest
import wave
import zipfile

from tests.medien_base import MedienBase, make_pdf

PIXEL = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgAAACAAFUok9CAAAAAElFTkSuQmCC")
CONTAINER = """<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
OPF = """<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata/>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="c1" href="text/one.xhtml" media-type="application/xhtml+xml"/><item id="c2" href="text/two.xhtml" media-type="application/xhtml+xml"/>
<item id="img" href="img/pic.png" media-type="image/png" properties="cover-image"/></manifest>
<spine><itemref idref="c1"/><itemref idref="c2"/></spine></package>"""
NAV = """<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body>
<nav epub:type="toc"><ol><li><a href="text/one.xhtml">Erstes Kapitel</a></li></ol></nav></body></html>"""
ONE = """<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>HEADTITLE</title><style>p{color:red}</style></head><body>
<h1>Anfang</h1><p onclick="alert(1)" style="x">Hallo &amp; <b>Welt</b> &lt;i&gt;kein Tag&lt;/i&gt;</p><script>alert('x')</script>
<a href="javascript:alert(2)">Linktext</a><iframe src="https://evil.test/"></iframe>
<img src="../img/pic.png" alt="bild"/><img src="https://evil.test/track.png"/><img src="../../secret.png"/>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><image xlink:href="../img/pic.png"/></svg></body></html>"""
TWO = """<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><div/><h2>Zweites</h2><p>Ende</p></body></html>"""


def make_epub(**overrides) -> bytes:
    files = {"META-INF/container.xml": CONTAINER, "OEBPS/book.opf": OPF, "OEBPS/nav.xhtml": NAV, "OEBPS/text/one.xhtml": ONE,
             "OEBPS/text/two.xhtml": TWO, "OEBPS/img/pic.png": PIXEL, **overrides}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, data in files.items():
            z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def make_wav(seconds: float = 0.2) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))
    return buffer.getvalue()


class TestEpubAndTracks(MedienBase):
    def epub_book(self, name, data=None, **extra):
        book = self.new_book(name, pdf=False, **extra)
        return self.api("post", f"/admin/medien/books/{book['id']}/file", "admin",
                        files={"file": ("b.epub", data or make_epub(), "application/epub+zip")}).json()

    def test_1_epub_chapters_are_sanitised(self):
        book = self.epub_book("Epub")
        self.assertEqual((book["file_format"], book["page_count"]), ("epub", 2))
        opened = self.api("post", f"/medien/books/{book['id']}/epub", "a").json()
        self.assertEqual([c["title"] for c in opened["chapters"]], ["Erstes Kapitel", "Zweites"])
        r = self.api("get", f"/medien/books/{book['id']}/epub/0", "a")
        self.assertIn("no-store", r.headers["cache-control"])
        html = r.json()["html"]
        for bad in ("<script", "alert(", "onclick", "style", "<a ", "javascript:", "<iframe", "evil.test", "secret", "HEADTITLE", "<svg"):
            self.assertNotIn(bad, html)
        self.assertIn("<h1>Anfang</h1><p>Hallo &amp; <b>Welt</b> &lt;i&gt;kein Tag&lt;/i&gt;</p>", html)
        self.assertIn("Linktext", html)
        self.assertEqual(html.count('<img src="data:image/png;base64,'), 2)  # the <img> and the <svg><image>
        self.assertIn("Ende", self.api("get", f"/medien/books/{book['id']}/epub/1", "a").json()["html"])
        self.api("get", f"/medien/books/{book['id']}/epub/2", "a", expect=404)
        link = self.api("post", f"/medien/books/{book['id']}/download-link", "a").json()
        self.assertTrue(link["filename"].endswith(".epub"))
        download = self.api("get", link["url"].removeprefix("/api/v1"), None)
        self.assertEqual(download.headers["content-type"], "application/epub+zip")

    def test_2_epub_access_and_bad_files(self):
        paid = self.epub_book("PaidEpub", access_type="PAID", price=1000)
        detail = self.api("get", f"/medien/books/{paid['id']}", "a").json()
        self.assertEqual((detail["locked"], detail["preview_available"], detail["can_download"]), (True, False, False))
        self.api("post", f"/medien/books/{paid['id']}/epub", "a", expect=403)
        self.api("get", f"/medien/books/{paid['id']}/epub/0", "a", expect=403)
        self.api("post", f"/medien/books/{paid['id']}/open", "a", expect=403)
        self.api("post", f"/medien/books/{paid['id']}/epub", None, expect=401)
        pdf = self.new_book("JustPdf")
        self.api("post", f"/medien/books/{pdf['id']}/epub", "a", expect=404)
        # a zip that is not an EPUB is refused; an EPUB with XML entities is stored but never parsed into the reader
        plain = io.BytesIO()
        with zipfile.ZipFile(plain, "w") as z:
            z.writestr("x.txt", "x")
        self.api("post", f"/admin/medien/books/{pdf['id']}/file", "admin", expect=400, files={"file": ("b.epub", plain.getvalue(), "application/epub+zip")})
        bomb = make_epub(**{"META-INF/container.xml": '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY b "bbbb">]><container>&b;</container>'})
        broken = self.epub_book("Bomb", data=bomb)
        self.assertIsNone(broken["page_count"])
        self.api("post", f"/medien/books/{broken['id']}/epub", "a", expect=422)

    def test_3_audio_tracks(self):
        book = self.new_book("WithAudio", access_type="PAID", price=1000)
        url = f"/admin/medien/books/{book['id']}/tracks"
        self.api("post", url, "a", expect=403, files={"file": ("x.wav", make_wav(), "audio/wav")})
        self.api("get", url, None, expect=401)
        self.api("post", url, "admin", expect=400, files={"file": ("x.mp3", b"not audio at all....", "audio/mpeg")})
        first = self.api("post", url, "admin", files={"file": ("01_Kapitel_1.wav", make_wav(), "audio/wav")}).json()
        second = self.api("post", url, "admin", files={"file": ("02 Kapitel 2.wav", make_wav(), "audio/wav")}).json()
        self.assertEqual((first["title"], first["position"], second["position"]), ("01 Kapitel 1", 1, 2))
        detail = self.api("get", f"/medien/books/{book['id']}", "a").json()
        self.assertEqual([t["title"] for t in detail["tracks"]], ["01 Kapitel 1", "02 Kapitel 2"])
        self.assertEqual(detail["track_count"], 2)
        self.assertNotIn("file_key", str(detail))
        self.api("post", f"/medien/books/{book['id']}/tracks/{first['id']}/play", "a", expect=403)
        play = self.api("post", f"/medien/books/{book['id']}/tracks/{first['id']}/play", "admin").json()
        audio = self.api("get", play["url"].removeprefix("/api/v1"), None)
        self.assertEqual((audio.headers["content-type"], audio.content[:4]), ("audio/wav", b"RIFF"))
        # a token is good for its own track only, and a student's access is checked again on the stream
        self.api("get", f"/medien/track/{second['id']}?token={play['url'].split('token=')[1]}", None, expect=403)
        self.api("put", f"/admin/medien/books/{book['id']}", "admin", json={"access_type": "FREE"})
        mine = self.api("post", f"/medien/books/{book['id']}/tracks/{first['id']}/play", "a").json()
        self.api("get", mine["url"].removeprefix("/api/v1"), None)
        self.api("put", f"/admin/medien/books/{book['id']}", "admin", json={"access_type": "PAID", "price": 1000})
        self.api("get", mine["url"].removeprefix("/api/v1"), None, expect=403)
        other = self.new_book("Other")
        self.api("post", f"/medien/books/{other['id']}/tracks/{first['id']}/play", "a", expect=404)
        # deleting one track and then the book removes the files
        before = {f for f in self.disk() if f.startswith("tracks/")}
        self.assertEqual(len(before), 2)
        self.api("delete", f"{url}/{second['id']}", "admin", expect=204)
        self.assertEqual(len({f for f in self.disk() if f.startswith("tracks/")}), 1)
        self.api("delete", f"/admin/medien/books/{book['id']}", "admin", expect=204)
        self.assertEqual({f for f in self.disk() if f.startswith("tracks/")}, set())

    def test_4_pdf_still_opens(self):
        book = self.new_book("Plain", pages=3)
        self.assertEqual((book["file_format"], book["page_count"], book["track_count"]), ("pdf", 3, 0))
        opened = self.api("post", f"/medien/books/{book['id']}/open", "a").json()
        self.assertEqual(opened["mode"], "full")
        self.assertTrue(make_pdf(1).startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
