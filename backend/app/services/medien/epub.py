"""EPUB books of the Bibliothek (2026-12-30). The file stays as uploaded (download = the original); the reader gets one chapter — one spine
item — at a time as sanitised HTML. Only formatting tags survive, no attributes; scripts, styles, forms and links are gone and the only images are
the EPUB's own JPEG / PNG / GIF / WebP files, inlined as `data:` URIs (nothing is ever loaded from outside). Standard library only; the archive is
read with size limits (zip bombs) and a document that declares XML entities is refused."""

import base64
import posixpath
import re
import zipfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

MB = 1024 * 1024
MAX_ENTRIES = 4000
MAX_XML = 8 * MB  # container / OPF / table of contents / one chapter
MAX_IMAGE = 4 * MB
MAX_CHAPTER_IMAGES = 12 * MB  # images inlined into one chapter
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"}
ALLOWED = {"p", "br", "hr", "strong", "b", "em", "i", "u", "s", "sup", "sub", "small", "cite", "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
           "table", "thead", "tbody", "tr", "th", "td", "div", "figure", "figcaption", "pre", "code"}
VOID = {"br", "hr"}
DROP_WITH_CONTENT = {"head", "script", "style", "iframe", "object", "embed", "template", "noscript", "math", "form", "audio", "video"}


class EpubUnreadable(Exception):
    pass


def is_epub(head: bytes) -> bool:
    """The EPUB container starts with an uncompressed `mimetype` entry."""
    return head[:4] == b"PK\x03\x04" and head[30:58] == b"mimetypeapplication/epub+zip"


def _read(z: zipfile.ZipFile, name: str, limit: int) -> bytes:
    try:
        info = z.getinfo(name)
    except KeyError:
        raise EpubUnreadable(f"missing entry {name}") from None
    if info.file_size > limit:
        raise EpubUnreadable("entry too large")
    with z.open(info) as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise EpubUnreadable("entry too large")
    return data


def _xml(data: bytes):
    if re.search(rb"<!ENTITY", data, re.I):
        raise EpubUnreadable("XML entities are not accepted")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise EpubUnreadable("broken XML") from exc


def _tag(element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _join(base: str, href: str) -> str:
    """A path inside the archive for `href` used by the document at `base` ("" when it points outside)."""
    path = posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(href.split("#", 1)[0])))
    return "" if path.startswith(("..", "/")) or ":" in path else path


class _Book:
    def __init__(self, z: zipfile.ZipFile):
        self.z = z
        if len(z.infolist()) > MAX_ENTRIES:
            raise EpubUnreadable("too many entries")
        container = _xml(_read(z, "META-INF/container.xml", MAX_XML))
        roots = [e.get("full-path") for e in container.iter() if _tag(e) == "rootfile" and e.get("full-path")]
        if not roots:
            raise EpubUnreadable("no package document")
        self.opf_path = roots[0]
        package = _xml(_read(z, self.opf_path, MAX_XML))
        self.items: dict[str, dict] = {}
        spine, toc_id, cover_id = [], None, None
        for element in package.iter():
            name = _tag(element)
            if name == "item" and element.get("id") and element.get("href"):
                self.items[element.get("id")] = {"path": _join(self.opf_path, element.get("href")), "type": element.get("media-type") or "",
                                                 "properties": (element.get("properties") or "").split()}
            elif name == "itemref" and element.get("linear", "yes") != "no":
                spine.append(element.get("idref"))
            elif name == "spine":
                toc_id = element.get("toc")
            elif name == "meta" and element.get("name") == "cover":
                cover_id = element.get("content")
        self.spine = [self.items[i]["path"] for i in spine if i in self.items and self.items[i]["path"] and "html" in self.items[i]["type"]]
        if not self.spine:
            raise EpubUnreadable("no readable chapters")
        self.toc_item = self.items.get(toc_id or "")
        self.cover_item = next((i for i in self.items.values() if "cover-image" in i["properties"]), None) or self.items.get(cover_id or "")

    def toc_titles(self) -> dict[str, str]:
        """chapter path -> its first label in the EPUB 3 navigation document, else in the EPUB 2 NCX."""
        titles: dict[str, str] = {}

        def add(base: str, href: str | None, label: str):
            path = _join(base, href) if href else ""
            text = " ".join(label.split())[:200]
            if path and text:
                titles.setdefault(path, text)

        nav = next((i for i in self.items.values() if "nav" in i["properties"]), None)
        try:
            if nav:
                for a in _xml(_read(self.z, nav["path"], MAX_XML)).iter():
                    if _tag(a) == "a":
                        add(nav["path"], a.get("href"), "".join(a.itertext()))
            if not titles and self.toc_item:
                for point in _xml(_read(self.z, self.toc_item["path"], MAX_XML)).iter():
                    if _tag(point) != "navPoint":
                        continue
                    label = next((e for e in point if _tag(e) == "navLabel"), None)
                    content = next((e for e in point if _tag(e) == "content"), None)
                    if label is not None and content is not None:
                        add(self.toc_item["path"], content.get("src"), "".join(label.itertext()))
        except EpubUnreadable:
            return {}  # a broken table of contents never blocks reading
        return titles


class _Chapter(HTMLParser):
    def __init__(self, book: _Book, path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.book, self.path = book, path
        self.out: list[str] = []
        self.open: list[str] = []
        self.skip = 0
        self.image_bytes = 0

    def _image(self, href: str | None, alt: str) -> None:
        path = _join(self.path, href) if href else ""
        kind = IMAGE_TYPES.get(posixpath.splitext(path)[1].lower())
        if not kind:
            return
        try:
            data = _read(self.book.z, path, MAX_IMAGE)
        except EpubUnreadable:
            return
        if self.image_bytes + len(data) > MAX_CHAPTER_IMAGES:
            return
        self.image_bytes += len(data)
        self.out.append(f'<img src="data:{kind};base64,{base64.b64encode(data).decode()}" alt="{escape(alt[:200], quote=True)}">')

    def handle_starttag(self, tag, attrs):
        if tag in DROP_WITH_CONTENT:
            self.skip += 1
            return
        if self.skip:
            return
        values = dict(attrs)
        if tag == "img":
            self._image(values.get("src"), values.get("alt") or "")
        elif tag == "image":  # a picture wrapped in <svg> (usual for cover pages)
            self._image(values.get("xlink:href") or values.get("href"), "")
        elif tag in ALLOWED:
            self.out.append(f"<{tag}>")
            if tag not in VOID:
                self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in ALLOWED - VOID or tag in DROP_WITH_CONTENT:
            return  # an empty <div/> / <script/> says nothing
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in ALLOWED or tag in VOID or tag not in self.open:
            return
        while self.open:
            last = self.open.pop()
            self.out.append(f"</{last}>")
            if last == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(escape(data, quote=False))

    def result(self) -> str:
        while self.open:
            self.out.append(f"</{self.open.pop()}>")
        return "".join(self.out).strip()


def _text_of(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _with_book(path: Path, work):
    try:
        with zipfile.ZipFile(path) as z:
            return work(_Book(z))
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, ValueError) as exc:
        raise EpubUnreadable(type(exc).__name__) from exc


def chapters(path: Path) -> list[dict]:
    """[{"title": str | None}] in reading order (the title from the table of contents, else the chapter's first heading)."""

    def work(book: _Book):
        titles = book.toc_titles()
        out = []
        for name in book.spine:
            title = titles.get(name)
            if not title:
                try:
                    found = re.search(r"<h[1-3][^>]*>(.*?)</h[1-3]>", _text_of(_read(book.z, name, MAX_XML)), re.S | re.I)
                except EpubUnreadable:
                    found = None
                title = " ".join(re.sub(r"<[^>]+>", " ", found.group(1)).split())[:200] if found else None
            out.append({"title": title or None})
        return out

    return _with_book(path, work)


def chapter_count(path: Path) -> int | None:
    try:
        return _with_book(path, lambda book: len(book.spine))
    except EpubUnreadable:
        return None


def chapter_html(path: Path, index: int) -> str | None:
    """Sanitised HTML of chapter `index` (0-based); None when there is no such chapter."""

    def work(book: _Book):
        if not 0 <= index < len(book.spine):
            return None
        parser = _Chapter(book, book.spine[index])
        parser.feed(_text_of(_read(book.z, book.spine[index], MAX_XML)))
        parser.close()
        return parser.result()

    return _with_book(path, work)


def cover_image(path: Path) -> tuple[bytes, str] | None:
    """(bytes, extension) of the book's cover picture, or None."""

    def work(book: _Book):
        item = book.cover_item
        ext = posixpath.splitext(item["path"])[1].lower() if item and item["path"] else ""
        if ext not in IMAGE_TYPES:
            return None
        return _read(book.z, item["path"], MAX_IMAGE), ext.lstrip(".").replace("jpeg", "jpg")

    try:
        return _with_book(path, work)
    except EpubUnreadable:
        return None
