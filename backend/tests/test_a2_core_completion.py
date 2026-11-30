"""A2 completion rule (owner, 2026-11-30): Lesen, Hören, Schreiben and Sprechen alone complete an A2 lesson, watching videos counts nowhere,
Wortschatz / Frage des Themas / the rest are optional; other levels keep their rule. Plus the A2 book word list file. No database."""

import unittest
import uuid
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

from app.models.lms import COMPETENCY_ORDER
from app.services.lesson_skills import results as skill_results
from app.services.lms import progress

CORE = ["LESEN", "HOEREN", "SPRECHEN", "SCHREIBEN"]  # the lesson's own order


def _state(level: str, done: set[str], videos: tuple[str, ...] = ("EINFUEHRUNG", "LESEN"), missing: tuple[str, ...] = ()) -> dict:
    skills = {name: {"available": False, "status": skill_results.NOT_STARTED, "score": None} for name in (*progress.SKILL_OF.values(), "frage")}
    for kind, name in {**progress.SKILL_OF, "EINFUEHRUNG": "frage"}.items():
        if kind not in missing:
            skills[name] = {"available": True, "submitted": kind in done, "score": None,
                            "status": skill_results.COMPLETED if kind in done else skill_results.NOT_STARTED}
    comps = [NS(kind=kind, is_published=True, body="") for kind in COMPETENCY_ORDER]
    with patch.object(progress.structure, "lesson_level", return_value=(NS(level=level), None)), \
         patch.object(progress.structure, "ensure_competencies", return_value=comps), \
         patch.object(progress.skill_results, "lesson_skill_results", return_value={"skills": skills}), \
         patch.object(progress, "published_videos", return_value={k: [NS(id=uuid.uuid4())] for k in videos}), \
         patch.object(progress, "content_counts", return_value={"resources": {}, "vocabulary": 5, "grammar": 0, "readings": 0, "listenings": 0}), \
         patch.object(progress, "snapshot_rows", return_value={}), \
         patch.object(progress, "_wortschatz_tests_part", return_value=None), \
         patch.object(progress, "_legacy_quiz_part", return_value=None):
        db = MagicMock()
        db.scalars.return_value = []
        return progress.compute(db, NS(id=uuid.uuid4()), NS(id=uuid.uuid4()))


def _counted(state: dict) -> list[str]:
    return [c["kind"] for c in state["competencies"] if c["counts_for_completion"]]


class TestA2CoreCompletion(unittest.TestCase):
    def test_four_competencies_complete_an_a2_lesson_without_videos_or_wortschatz(self):
        state = _state("A2", set(CORE))
        self.assertEqual((_counted(state), state["completed"], state["percent"], state["competencies_total"]), (CORE, True, 100, 4))
        status = {c["kind"]: c["progress_status"] for c in state["competencies"]}
        self.assertEqual(status["LESEN"], "completed")  # although its video was never watched
        self.assertNotEqual(status["WORTSCHATZ"], "completed")
        self.assertNotEqual(status["EINFUEHRUNG"], "completed")

    def test_each_of_the_four_is_needed_and_the_optional_ones_do_not_help(self):
        for left_out in CORE:
            state = _state("A2", set(CORE) - {left_out} | {"WORTSCHATZ", "EINFUEHRUNG", "GRAMMATIK", "UEBUNGEN", "ABSCHLUSSTEST"})
            self.assertEqual((state["completed"], state["percent"]), (False, 75), left_out)

    def test_a_competency_without_content_does_not_block_and_nothing_core_means_not_completed(self):
        state = _state("A2", {"LESEN", "SCHREIBEN", "SPRECHEN"}, videos=(), missing=("HOEREN",))
        self.assertEqual((_counted(state), state["completed"]), (["LESEN", "SPRECHEN", "SCHREIBEN"], True))
        state = _state("A2", set(), videos=("EINFUEHRUNG",), missing=tuple(CORE))
        self.assertEqual((_counted(state), state["completed"]), ([], False))

    def test_other_levels_keep_videos_and_every_competency(self):
        state = _state("B1", set(CORE))
        self.assertFalse(state["completed"])
        self.assertIn("WORTSCHATZ", _counted(state))
        done = set(progress.SKILL_OF) | {"EINFUEHRUNG"}
        self.assertFalse(_state("B1", done)["completed"])  # the videos are still to watch
        self.assertTrue(_state("B1", done, videos=())["completed"])


class TestA2WordList(unittest.TestCase):
    def test_lessons_5_to_13_with_translations_and_sources(self):
        from app.scripts.a2_wortschatz_book import load_data

        data = load_data()
        self.assertEqual(sorted(int(n) for n in data["lessons"]), list(range(5, 14)))
        for number, block in data["lessons"].items():
            keys = [(w["article"], w["german_word"].casefold()) for w in block["words"]]
            self.assertEqual(len(keys), len(set(keys)), number)
            self.assertGreaterEqual(len(keys), 25, number)
            for w in block["words"]:
                self.assertTrue(w["german_word"] and w["translation"] and len(w["translation"]) <= 255, w)
                self.assertIn(w["article"], (None, "der", "die", "das"), w)
                self.assertRegex(w["source"], r"^(woerterbuch:[A-C][12]-\d+|handout|vizu)$")
        self.assertEqual(len(data["bilingual"]), 6)
        self.assertTrue(all(b["old"] in b["new"] for b in data["bilingual"]))


if __name__ == "__main__":
    unittest.main()
