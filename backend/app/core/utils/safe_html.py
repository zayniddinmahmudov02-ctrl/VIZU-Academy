"""Allowlist HTML sanitizer for admin-authored lesson texts (Lesen).

The student lesson player renders a reading text as HTML, so whatever an
admin-panel role stores here reaches every student's browser. Only simple
formatting tags survive, with no attributes at all; everything else is
dropped (its text kept, except inside script/style, which are removed with
their content). Standard library only.

`sanitize_rich_html` is the variant for Modelltest texts (editor output with
<div>, <span> and images): the same tag allowlist plus div / span and
<img src> where src is an https URL or a site path — no other attribute.
`sanitize_rich_if_html` leaves plain text (imported tests, line breaks) alone:
the student pages render only text that contains tags as HTML.
"""

import re
from html import escape
from html.parser import HTMLParser

ALLOWED_TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "ul", "ol", "li", "h3", "h4", "blockquote",
    # grammar rules: plain tables (still without any attribute)
    "table", "thead", "tbody", "tr", "th", "td",
}
VOID_TAGS = {"br"}
DROP_WITH_CONTENT = {"script", "style", "iframe", "object", "embed", "template", "noscript", "svg", "math"}


RICH_TAGS = ALLOWED_TAGS | {"div", "span", "img"}
RICH_VOID_TAGS = VOID_TAGS | {"img"}
_SAFE_SRC = re.compile(r"^(https://[^\s\"'<>]+|/(?!/)[^\s\"'<>]*)$")
_TAG_LIKE = re.compile(r"</?[a-z][^>]*>", re.I)


class _Sanitizer(HTMLParser):
    def __init__(self, rich: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.open: list[str] = []
        self.skip_depth = 0
        self.allowed = RICH_TAGS if rich else ALLOWED_TAGS
        self.void = RICH_VOID_TAGS if rich else VOID_TAGS

    def handle_starttag(self, tag, attrs):
        if tag in DROP_WITH_CONTENT:
            self.skip_depth += 1
            return
        if self.skip_depth or tag not in self.allowed:
            return
        if tag == "img":
            src = (dict(attrs).get("src") or "").strip()
            if _SAFE_SRC.match(src):
                self.out.append(f'<img src="{escape(src, quote=True)}">')
            return
        self.out.append(f"<{tag}>")
        if tag not in self.void:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        if not self.skip_depth and tag in self.void:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in DROP_WITH_CONTENT:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth or tag not in self.allowed or tag in self.void or tag not in self.open:
            return
        while self.open:
            last = self.open.pop()
            self.out.append(f"</{last}>")
            if last == tag:
                break

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(escape(data, quote=False))

    def result(self) -> str:
        while self.open:
            self.out.append(f"</{self.open.pop()}>")
        return "".join(self.out)


def sanitize_html(value: str | None) -> str | None:
    if value is None:
        return None
    parser = _Sanitizer()
    parser.feed(value)
    parser.close()
    return parser.result()


def sanitize_rich_html(value: str | None) -> str | None:
    if value is None:
        return None
    parser = _Sanitizer(rich=True)
    parser.feed(value)
    parser.close()
    return parser.result()


def sanitize_rich_if_html(value: str | None) -> str | None:
    """Text without any tag stays as it is (the pages show it as plain text)."""
    if value is None or not _TAG_LIKE.search(value):
        return value
    return sanitize_rich_html(value)
