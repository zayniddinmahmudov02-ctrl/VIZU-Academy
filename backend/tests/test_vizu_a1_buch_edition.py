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


class TestAllModules(unittest.TestCase):
    """Lessons 1-14 (book pages 3-322): valid documents, book order, Wiederholung only after lessons 3 / 6 / 9 / 12, images and audio wired, no Abschlusstest."""

    MODULES = range(1, 15)
    ORDER = ["frage", "grammatik", "lesen", "hoeren", "schreiben", "sprechen", "wortschatz", "uebungen"]

    def _module(self, n):
        import importlib

        return importlib.import_module(f"app.scripts.vizu_deutsch_a1_buch.modul_{n:02d}")

    def test_every_document_is_valid_with_unique_new_edition_ids(self):
        for n in self.MODULES:
            doc = document(n)
            ContentDocument.model_validate(doc)
            ids = [i["content_id"] for i in doc["items"]]
            self.assertEqual(len(ids), len(set(ids)), n)
            self.assertTrue(all(i.startswith(f"vizu-a1buch-l{n:02d}-") for i in ids), n)
            self.assertTrue(all(i["source"] == "book" for i in doc["items"]), n)

    def test_items_follow_the_book_order_and_have_no_abschlusstest(self):
        for n in self.MODULES:
            own = [i for i in document(n)["items"] if not i["title"].startswith("Wiederholung")]  # Wiederholung Schreiben / Sprechen tasks sit after the test
            skills = [i["skill"].split("_")[0] for i in own]
            self.assertFalse({"kompetenz", "yakuniy", "abschlusstest"} & set(skills), n)
            positions = [self.ORDER.index(k) for k in skills if k in self.ORDER]
            self.assertEqual(positions, sorted(positions), (n, skills))

    def test_wiederholung_only_after_lessons_3_6_9_12(self):
        for n in self.MODULES:
            has = any(i["skill"] == "uebungen" for i in document(n)["items"])
            self.assertEqual(has, n in (3, 6, 9, 12), n)

    def test_wiederholung_audio_resources_only_for_those_lessons(self):
        for n in self.MODULES:
            self.assertEqual(bool(getattr(self._module(n), "RESOURCE_AUDIO", [])), n in (3, 6, 9, 12), n)

    def test_each_hoeren_item_has_its_audio_and_no_abschluss_audio(self):
        for n in self.MODULES:
            mod = self._module(n)
            hoeren = {i["content_id"] for i in document(n)["items"] if i["skill"] == "hoeren"}
            self.assertEqual(set(mod.AUDIO), hoeren, n)
            files = [f for v in mod.AUDIO.values() for f in (v if isinstance(v, list) else [v])]
            self.assertFalse([f for f in files if "Abschluss" in f], n)
            self.assertTrue(all(f.startswith("A1-") for f in files), n)

    def test_lessons_12_to_14_are_present_with_their_grammar_topics(self):
        self.assertIn("Konjunktionen", document(12)["lesson"]["description"] if "lesson" in document(12) else self._module(12).LESSON_DESCRIPTION)
        self.assertIn("Präteritum", self._module(13).LESSON_DESCRIPTION)
        self.assertIn("Futur I", self._module(14).LESSON_DESCRIPTION)
        self.assertEqual(self._module(14).AUDIO["vizu-a1buch-l14-hoeren-01"], ["A1-14.1.mp3", "A1-14.2.mp3"])

    def test_lesson_14_hoeren_has_the_ten_alisa_alex_questions(self):
        hoeren = next(i for i in document(14)["items"] if i["skill"] == "hoeren")
        self.assertEqual(len(hoeren["questions"]), 10)

    def test_lesson_13_lesen_matching_key(self):
        lesen = next(i for i in document(13)["items"] if i["skill"] == "lesen")
        self.assertEqual(lesen["questions"][0]["pairs"], {"1": "B", "2": "D", "3": "C", "4": "A"})

    def test_all_page_images_exist_as_webp(self):
        base = Path(pkg.__file__).resolve().parents[2] / "data" / "vizu_deutsch_a1_buch" / "images"
        for n in self.MODULES:
            for filename, competency, title, description in getattr(self._module(n), "IMAGES", []):
                data = (base / f"modul_{n:02d}" / filename).read_bytes()
                self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), (n, filename))
                self.assertTrue(title and description, (n, filename))


class TestFirstEditionArchive(unittest.TestCase):
    """The book import must not treat the hidden first edition as "already there" (words are deduplicated per lesson)."""

    def test_archived_rows_do_not_count_as_present_words(self):
        from app.scripts import import_vizu_deutsch_a1_buch as importer_script
        from app.scripts.a1_buch_archive_first_edition import ARCHIVE_PREFIX, FIRST_PREFIX
        from app.services.content_import import service

        old = service.ARCHIVED_CONTENT_PREFIXES
        try:
            importer_script._use_edition()
            self.assertIn(FIRST_PREFIX, service.ARCHIVED_CONTENT_PREFIXES)
            self.assertIn(ARCHIVE_PREFIX, service.ARCHIVED_CONTENT_PREFIXES)
        finally:
            service.ARCHIVED_CONTENT_PREFIXES = old


if __name__ == "__main__":
    unittest.main()
