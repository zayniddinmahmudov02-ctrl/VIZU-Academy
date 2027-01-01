"""Automatic translation of Uzbek admin notifications (the AI call is replaced)."""

import unittest
from types import SimpleNamespace
from unittest import mock

from app.services.notification import admin, translate


def entry(code):
    return {"title": f"T-{code}", "message": f"M-{code}"}


class TestTranslate(unittest.TestCase):
    def test_all_languages(self):
        with mock.patch.object(translate, "_ask", return_value={c: entry(c) for c in translate.TARGETS}) as ask:
            result = translate.translate("Salom", "Matn")
        self.assertEqual(sorted(result), ["de", "en", "ru", "tr"])
        prompt = ask.call_args.args[0]
        self.assertIn("Salom", prompt)
        self.assertIn("Turkish", prompt)

    def test_incomplete_answer_keeps_only_complete_languages(self):
        answer = {"de": entry("de"), "ru": {"title": "x", "message": " "}, "en": "no", "fr": entry("fr")}
        with mock.patch.object(translate, "_ask", return_value=answer):
            result = translate.translate("Salom", "Matn")
        self.assertEqual(list(result), ["de"])
        self.assertEqual(translate.missing(result), ["ru", "en", "tr"])

    def test_ai_failure_is_not_an_error(self):
        with mock.patch.object(translate, "_ask", side_effect=RuntimeError("down")):
            self.assertEqual(translate.translate("Salom", "Matn"), {})

    def test_long_title_fits_the_column(self):
        with mock.patch.object(translate, "_ask", return_value={"de": {"title": "a" * 300, "message": "b"}}):
            title = translate.translate("Salom", "Matn", ["de"])["de"]["title"]
        self.assertEqual(len(title), translate.TITLE_MAX)

    def test_nothing_wanted_means_no_call(self):
        with mock.patch.object(translate, "_ask") as ask:
            self.assertEqual(translate.translate("Salom", "Matn", []), {})
        ask.assert_not_called()


class TestStoredTexts(unittest.TestCase):
    def item(self):
        return SimpleNamespace(title_uz="Salom", message_uz="Matn", title_de="", message_de="", translations=None)

    def test_german_mirrors_the_translation(self):
        b = self.item()
        admin.set_translations(b, {"de": entry("de")})
        self.assertEqual((b.title_de, b.message_de), ("T-de", "M-de"))

    def test_uzbek_stands_in_without_german(self):
        b = self.item()
        admin.set_translations(b, {})
        self.assertEqual((b.title_de, b.message_de, b.translations), ("Salom", "Matn", {}))


if __name__ == "__main__":
    unittest.main()
