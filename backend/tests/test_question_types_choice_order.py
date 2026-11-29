"""MULTI_SELECT (Mehrfachauswahl) and WORD_ORDER (Satzbildung): validation, student view without the key, grading, content import."""

import json
import unittest
from types import SimpleNamespace
from uuid import uuid4

from app.models.lesson_skill import CONFIG_TYPES, QUESTION_TYPES
from app.services.lesson_skills import question_types as qt
from app.services.lesson_skills.levels import speaking_rubric, writing_rubric
from app.services.lesson_skills.skill_tests import clean_answers, grade, public_question

MULTI = {"options": [{"id": "A", "text": "weil"}, {"id": "B", "text": "aber"}, {"id": "C", "text": "da"}, {"id": "D", "text": "oder"}], "correct": ["A", "C"]}
ORDER = {"accepted": ["Ich bleibe zu Hause, weil ich krank bin."]}


def question(qtype, config, points=4):
    return SimpleNamespace(id=uuid4(), question="Frage", question_type=qtype, points=points, config=qt.validate_config(qtype, config),
                           options=[], explanation=None)


class ChoiceAndOrderTests(unittest.TestCase):
    def test_types_are_registered(self):
        self.assertLessEqual({"MULTI_SELECT", "WORD_ORDER"}, QUESTION_TYPES & CONFIG_TYPES)

    def test_multi_select_validation(self):
        for bad in ({**MULTI, "correct": []}, {**MULTI, "correct": ["Z"]}, {**MULTI, "correct": ["A", "A"]},
                    {**MULTI, "correct": ["A", "B", "C", "D"]}, {**MULTI, "options": MULTI["options"][:2]},
                    {**MULTI, "options": [{"id": "A", "text": "x"}] * 3}):
            with self.assertRaises(qt.QuestionConfigError, msg=str(bad)):
                qt.validate_config("MULTI_SELECT", bad)

    def test_multi_select_partial_credit_and_hidden_key(self):
        q = question("MULTI_SELECT", MULTI)
        view = public_question(q)
        self.assertNotIn("correct", json.dumps(view["config"]))
        self.assertEqual([o["id"] for o in view["config"]["options"]], ["A", "B", "C", "D"])

        def points(ticks):
            return grade([q], clean_answers([q], {str(q.id): {t: "1" for t in ticks}}))["points"]

        self.assertEqual(points(["A", "C"]), 4)
        self.assertEqual(points(["A"]), 2)
        self.assertEqual(points(["A", "B"]), 0)
        self.assertEqual(points(["A", "B", "C", "D"]), 0)  # ticking everything earns nothing
        self.assertEqual(points(["Z"]), 0)
        self.assertEqual(points([]), 0)

    def test_word_order_validation(self):
        config = qt.validate_config("WORD_ORDER", ORDER)
        self.assertEqual(config["tokens"], ["Ich", "bleibe", "zu", "Hause,", "weil", "ich", "krank", "bin"])
        groups = qt.validate_config("WORD_ORDER", {"accepted": ["Morgen fahre ich nach Hause", "Ich fahre morgen nach Hause"],
                                                   "tokens": ["morgen", "fahre", "ich", "nach Hause"]})
        self.assertEqual(len(groups["tokens"]), 4)
        for bad in ({"accepted": []}, {"accepted": ["Hallo"]}, {"accepted": ["Ich gehe", "Ich laufe"]},
                    {"accepted": ["Ich gehe heim"], "tokens": ["Ich", "gehe"]}, {"accepted": [" ".join(["a"] * 25)]}):
            with self.assertRaises(qt.QuestionConfigError, msg=str(bad)):
                qt.validate_config("WORD_ORDER", bad)

    def test_word_order_is_shuffled_and_graded(self):
        for _ in range(20):
            q = question("WORD_ORDER", ORDER, points=2)
            view = public_question(q)["config"]
            self.assertEqual(list(view), ["tokens"])
            self.assertEqual([t["id"] for t in view["tokens"]], [str(i) for i in range(1, 9)])
            self.assertEqual(sorted(t["text"] for t in view["tokens"]), sorted(q.config["tokens"]))
            self.assertNotEqual([t["text"] for t in view["tokens"]], q.config["tokens"])
        two = question("WORD_ORDER", {"accepted": ["Komm her"]})
        self.assertEqual([t["text"] for t in public_question(two)["config"]["tokens"]], ["her", "Komm"])
        right = grade([q], {str(q.id): "Ich bleibe zu Hause, weil ich krank bin"})
        self.assertEqual((right["points"], right["results"][0]["is_correct"]), (2, True))
        wrong = grade([q], {str(q.id): "Ich bleibe zu Hause, weil ich bin krank"})
        self.assertEqual(wrong["points"], 0)
        self.assertEqual(wrong["results"][0]["correct_answer"], "Ich bleibe zu Hause, weil ich krank bin")
        self.assertEqual(clean_answers([q], {str(q.id): {"1": "x"}}), {})

    def test_content_import_builds_the_same_config(self):
        from app.services.content_import.schema import Question
        from app.services.content_import.service import question_payload

        multi = question_payload(Question(type="multiple_select", question="?", options=["weil", "aber", "da"], correct_answers=["a", "C"]))
        self.assertEqual(qt.validate_config("MULTI_SELECT", multi["config"])["correct"], ["A", "C"])
        order = question_payload(Question(type="word_order", question="?", accepted=["Wir lernen Deutsch"]))
        self.assertEqual(qt.validate_config("WORD_ORDER", order["config"])["tokens"], ["Wir", "lernen", "Deutsch"])

    def test_b1_rubrics(self):
        self.assertEqual([c["key"] for c in writing_rubric("B1")], ["task", "content", "grammar", "vocabulary", "sentence", "coherence"])
        for level in ("A1", "A2", "B1", "B2", "C1"):
            self.assertEqual(sum(c["max"] for c in writing_rubric(level)), 100, level)
            self.assertEqual(sum(c["max"] for c in speaking_rubric(level)), 100, level)
        self.assertEqual([c["key"] for c in writing_rubric("A2")], ["task", "grammar", "vocabulary", "sentence", "spelling", "coherence", "structure"])


if __name__ == "__main__":
    unittest.main()
