import unittest
import uuid

from app.core.utils.safe_html import sanitize_html, sanitize_rich_html, sanitize_rich_if_html
from app.schemas.mock_exam.schema import ReadingContentUpdate, SpeakingTaskUpdate, TeilBase, TeilUpdate, WritingTaskBase
from app.schemas.reading.schema import ReadingCreate, ReadingUpdate


class SafeHtmlTests(unittest.TestCase):
    def test_keeps_simple_formatting(self):
        html = "<p>Hallo! Ich heiße <strong>Tom</strong>.<br>Ich komme aus <em>Berlin</em>.</p>"
        self.assertEqual(sanitize_html(html), html)

    def test_drops_scripts_handlers_and_links(self):
        dirty = (
            '<p onclick="x()">A</p><script>alert(1)</script><img src=x onerror=alert(1)>'
            '<a href="javascript:alert(1)">B</a><iframe src="//evil"></iframe><style>p{}</style>'
        )
        self.assertEqual(sanitize_html(dirty), "<p>A</p>B")

    def test_escapes_text_and_closes_tags(self):
        self.assertEqual(sanitize_html("<p>1 < 2 & <b>fett"), "<p>1 &lt; 2 &amp; <b>fett</b></p>")

    def test_reading_schemas_sanitize_content(self):
        created = ReadingCreate(lesson_id=uuid.uuid4(), title="T", content="<p>x</p><script>y</script>")
        self.assertEqual(created.content, "<p>x</p>")
        self.assertEqual(ReadingUpdate(content='<p style="c">z</p>').content, "<p>z</p>")
        self.assertIsNone(ReadingUpdate(title="only title").content)

    def test_rich_variant_keeps_editor_output_but_no_script_or_handlers(self):
        keep = '<div>Zeile 1</div><div>Zeile <span>2</span><br></div><img src="https://vizu-deutsch.com/uploads/a.png">'
        self.assertEqual(sanitize_rich_html(keep), keep)
        dirty = ('<div onclick="x()" style="a:b">A</div><img src=x onerror=alert(1)><img src="javascript:alert(1)">'
                 '<img src="//evil.example/p.png"><img src="data:text/html;base64,AAAA"><script>alert(1)</script>'
                 '<svg onload=alert(1)></svg><a href="javascript:alert(1)">B</a>')
        self.assertEqual(sanitize_rich_html(dirty), "<div>A</div>B")
        self.assertEqual(sanitize_rich_html('<img src="/uploads/x.png" onerror="y()">'), '<img src="/uploads/x.png">')

    def test_rich_if_html_leaves_plain_text_alone(self):
        plain = "Anzeige 1\nPreis: 3 < 5 & 7 > 2\n\nAn: Mich"
        self.assertEqual(sanitize_rich_if_html(plain), plain)
        self.assertIsNone(sanitize_rich_if_html(None))
        self.assertEqual(sanitize_rich_if_html("<p>x</p><script>y</script>"), "<p>x</p>")

    def test_mock_exam_schemas_sanitize_student_visible_texts(self):
        evil = "<p>ok</p><img src=x onerror=alert(1)><script>alert(1)</script>"
        self.assertEqual(TeilUpdate(description=evil).description, "<p>ok</p>")
        self.assertEqual(ReadingContentUpdate(text=evil).text, "<p>ok</p>")
        self.assertEqual(WritingTaskBase(task_text=evil).task_text, "<p>ok</p>")
        self.assertEqual(SpeakingTaskUpdate(task_text=evil).task_text, "<p>ok</p>")
        self.assertEqual(TeilBase(title="T", description="Zeile 1\nZeile 2").description, "Zeile 1\nZeile 2")


if __name__ == "__main__":
    unittest.main()
