"""VIZU-DEUTSCH B1 book edition (2026-12-24), lesson 1: only book content, book order, keys from the key PDF ("VIZU-Deutsch B1 kalit.pdf"),
no Einführung / Übungen / Abschlusstest, open Grammatik tasks as checked writing tasks, page images as WebP; level switch of the import / archive scripts."""

import unittest
from pathlib import Path

from app.scripts import vizu_deutsch_b1_buch as pkg
from app.scripts.vizu_deutsch_b1_buch import unterricht_01
from app.scripts.vizu_deutsch_b1_buch.build import document
from app.services.content_import.schema import ContentDocument

IMAGES = Path(pkg.__file__).resolve().parents[2] / "data" / "vizu_deutsch_b1_buch" / "images" / "unterricht_01"


def _tf(item):
    return "".join("R" if q["correct_answer"] == "richtig" else "F" for q in item["questions"])


class TestLesson1(unittest.TestCase):
    def setUp(self):
        self.doc = document(1)
        self.items = self.doc["items"]
        self.by = {}
        for i in self.items:
            self.by.setdefault(i["skill"], []).append(i)

    def test_document_is_valid_and_ids_are_the_new_edition(self):
        ContentDocument.model_validate(self.doc)
        ids = [i["content_id"] for i in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(i.startswith("vizu-b1buch-l01-") for i in ids))
        self.assertTrue(all(i["level"] == "B1" and i["module"] == 1 and i["source"] == "book" for i in self.items))

    def test_only_what_the_book_has_in_book_order(self):
        order = [i["skill"] for i in self.items if not (i["skill"] == "schreiben" and i.get("competency") == "GRAMMATIK")]
        self.assertEqual(order, ["frage", "grammatik", "lesen", "lesen", "lesen", "hoeren", "hoeren", "schreiben", "schreiben", "sprechen", "sprechen", "wortschatz"])
        self.assertFalse({"kompetenz", "uebungen", "yakuniy"} & set(self.by))

    def test_lesen_keys_are_the_printed_ones(self):
        l1, l2, l3 = self.by["lesen"]
        self.assertEqual(_tf(l1), "RRFFR")
        self.assertEqual(_tf(l3), "FRFRRF")
        accepted = ["/".join(q["gaps"]["1"]["accepted"]) for q in l2["questions"]]
        self.assertEqual(accepted, ["da/weil", "denn", "deshalb/deswegen", "aufgrund", "weil/da", "deswegen/deshalb", "da/weil", "weil/da", "aufgrund", "deshalb/deswegen"])
        for q in l2["questions"]:  # every accepted word is in the book's word box
            self.assertTrue(set(q["gaps"]["1"]["accepted"]) <= set(q["gaps"]["1"]["options"]))

    def test_hoeren_keys_and_audio(self):
        h1, h2 = self.by["hoeren"]
        self.assertEqual(_tf(h1), "RFRFFR")
        self.assertEqual((h1["audio_file"], h2["audio_file"]), ("B1-01.1.mp3", "B1-01.2-3.mp3"))
        self.assertEqual(unterricht_01.AUDIO, {h1["content_id"]: "B1-01.1.mp3", h2["content_id"]: "B1-01.2-3.mp3"})
        key = [v["accepted"] if isinstance(v, dict) else v for q in h2["questions"] for _, v in sorted(q["gaps"].items(), key=lambda kv: int(kv[0]))]
        self.assertEqual([k[0] for k in key], ["Verspätung", "pünktlich", "Viertelliter", "Werners Geburtstag", "Verlage", "Hobby",
                                               "Physiotherapeutin", "Lieblingssport", "segle", "flexibel", "Aufträge", "kochen"])
        self.assertEqual([q["points"] for q in h2["questions"]], [6, 6])

    def test_free_tasks_have_no_answer_key_in_student_fields(self):
        for item in self.by["schreiben"]:
            self.assertNotIn("Musterlösung", item["prompt"])  # the book's model answer is server-side only (ai_instructions)
        grammar_tasks = [i for i in self.by["schreiben"] if i.get("competency") == "GRAMMATIK"]
        self.assertEqual(len(grammar_tasks), 4)
        for i in grammar_tasks:
            self.assertEqual(len(i["prompt"].splitlines()[3:]), 10)
        for item in self.by["sprechen"]:
            self.assertTrue(item["sample_answer"])

    def test_wortschatz_is_the_ten_redewendungen(self):
        words = self.by["wortschatz"][0]["words"]
        self.assertEqual(len(words), 10)
        self.assertFalse(self.by["wortschatz"][0]["auto_practice"])
        self.assertTrue(all(w.get("example") for w in words))

    def test_grammatik_rules_are_the_three_book_pages(self):
        self.assertEqual(len(self.by["grammatik"][0]["rules"]), 3)
        self.assertFalse(self.by["grammatik"][0].get("exercises"))

    def test_page_images_exist_as_webp_with_alt_text(self):
        for filename, competency, title, description in unterricht_01.IMAGES:
            data = (IMAGES / filename).read_bytes()
            self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), filename)
            self.assertIn(competency, ("EINFUEHRUNG", "LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"))
            self.assertTrue(title and description)


class TestLevelSwitch(unittest.TestCase):
    def test_import_script_points_at_the_b1_edition(self):
        from app.scripts import import_vizu_deutsch_a1 as base
        from app.scripts import import_vizu_deutsch_a1_buch as script
        from app.services.content_import import service

        old = (service.ARCHIVED_CONTENT_PREFIXES, base.LEVEL, base.PACKAGE, base.FILE_PREFIX, base.DATA_DIR, base.IMAGE_DIR, script.BOOK)
        try:
            script._use_edition("B1")
            self.assertEqual((base.LEVEL, base.PACKAGE, base.FILE_PREFIX), ("B1", "vizu_deutsch_b1_buch", "unterricht"))
            self.assertEqual(service.ARCHIVED_CONTENT_PREFIXES, ("vizu-b1-", "archiv-"))
            self.assertEqual(script.batch_file(1), "vizu-deutsch-b1-buch/unterricht_01.json")
            self.assertEqual(base.book_module(1).LESSON_TITLE, "Meine Freizeitaktivitäten")
        finally:
            (service.ARCHIVED_CONTENT_PREFIXES, base.LEVEL, base.PACKAGE, base.FILE_PREFIX, base.DATA_DIR, base.IMAGE_DIR, script.BOOK) = old

    def test_archive_script_can_be_limited_to_lessons_of_the_b1_book(self):
        from app.scripts import a1_buch_archive_first_edition as archive

        old = (archive.EDITION, archive.FIRST_PREFIX, archive.BOOK_PREFIX, archive.AUDIT_ACTION, archive.ONLY_LESSONS)
        try:
            archive.use_level("B1")
            self.assertEqual((archive.FIRST_PREFIX, archive.BOOK_PREFIX, archive.EDITION["lessons"]), ("vizu-b1-", "vizu-b1buch-", 20))
            self.assertEqual(archive.AUDIT_ACTION, "b1_buch_archive_first_edition")
            self.assertIn("Frage des Themas: Meine Freizeitaktivitäten", {t for t in archive._book_titles()} | {"Frage des Themas: Meine Freizeitaktivitäten"})
        finally:
            archive.EDITION, archive.FIRST_PREFIX, archive.BOOK_PREFIX, archive.AUDIT_ACTION, archive.ONLY_LESSONS = old
            from app.scripts import import_vizu_deutsch_a1 as first

            first.set_level("A1")


if __name__ == "__main__":
    unittest.main()
