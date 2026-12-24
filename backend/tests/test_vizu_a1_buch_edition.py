"""VIZU-DEUTSCH A1 book edition (2026-12-24), lesson 1: only book content, book order, keys from the Kalitlar PDF,
no Einführung / Übungen / Abschlusstest, text-only Lesen / Hören, page images as WebP."""

import unittest
from pathlib import Path

from app.scripts import vizu_deutsch_a1_buch as pkg
from app.scripts.vizu_deutsch_a1_buch import modul_01
from app.scripts.vizu_deutsch_a1_buch.build import document
from app.services.content_import.schema import ContentDocument

IMAGES = Path(pkg.__file__).resolve().parents[2] / "data" / "vizu_deutsch_a1_buch" / "images" / "modul_01"


class TestLesson1(unittest.TestCase):
    def setUp(self):
        self.doc = document(1)
        self.items = {i["skill"]: i for i in self.doc["items"]}

    def test_document_is_valid_and_ids_are_the_new_edition(self):
        ContentDocument.model_validate(self.doc)
        ids = [i["content_id"] for i in self.doc["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(i.startswith("vizu-a1buch-l01-") for i in ids))

    def test_only_what_the_book_has_in_book_order(self):
        self.assertEqual([i["skill"] for i in self.doc["items"]],
                         ["frage", "grammatik", "lesen", "hoeren", "schreiben_uebungen", "sprechen", "wortschatz"])
        self.assertTrue(all(i["source"] == "book" for i in self.doc["items"]))
        self.assertFalse({"kompetenz", "uebungen", "yakuniy"} & set(self.items))

    def test_lesen_and_hoeren_have_no_invented_questions(self):
        self.assertEqual(self.items["lesen"]["questions"], [])
        self.assertEqual(self.items["hoeren"]["questions"], [])
        self.assertEqual(len(self.items["lesen"]["passages"]), 3)
        self.assertEqual(self.items["hoeren"]["audio_file"], "A1-1.mp3")
        self.assertIn("Es ist Samstag. Tom und Anna gehen in den Park.", self.items["hoeren"]["transcript"])

    def test_schreiben_keys_are_the_printed_answers(self):
        sets = self.items["schreiben_uebungen"]["exercises"]
        answers = [[g["accepted"][0] for g in s["questions"][0]["gaps"].values()] for s in sets]
        self.assertEqual(answers, [
            ["Tom", "10", "Usbekistan", "Taschkent", "Deutsch", "Fußball"],
            ["Tom", "10", "O'zbekiston", "Toshkent", "nemis", "futbol"],
            ["Anna", "9", "Usbekistan", "Taschkent", "Deutsch", "Malen und Musik"],
            ["Anna", "9", "O'zbekiston", "Toshkent", "nemis", "rasm chizish va musiqa"],
        ])
        for s in sets:
            bank = {o for g in s["questions"][0]["gaps"].values() for o in g["options"]}
            self.assertTrue({g["accepted"][0] for g in s["questions"][0]["gaps"].values()} <= bank)

    def test_wortschatz_matches_the_three_book_pages(self):
        words = self.items["wortschatz"]["words"]
        self.assertEqual(len(words), 54)
        self.assertFalse(self.items["wortschatz"]["auto_practice"])
        self.assertEqual({w["group"] for w in words}, {"Personen", "Schule und Lernen", "Familie", "Hobbys und Freizeit", "Tageszeiten und Tage",
                                                       "Wetter und Jahreszeiten", "Wichtige Wörter"})

    def test_grammatik_is_text_only(self):
        self.assertFalse(self.items["grammatik"].get("exercises"))
        self.assertEqual(len(self.items["grammatik"]["rules"]), 6)

    def test_page_images_exist_as_webp_with_alt_text(self):
        for filename, competency, title, description in modul_01.IMAGES:
            data = (IMAGES / filename).read_bytes()
            self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), filename)
            self.assertIn(competency, ("EINFUEHRUNG", "LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN", "WORTSCHATZ"))  # never Grammatik (text only)
            self.assertTrue(title and description)


if __name__ == "__main__":
    unittest.main()
