"""Multilevel Modelltest AI grading, lenient rules (owner 2026-12-09): the score is the AI's "task_score" (Aufgabenerfüllung / topic / content, no grammar
deduction) minus 0.25 per counted grammar error, never below 0; spelling never costs a point; the prompts say so. Pure, the AI is not called."""

import unittest

from app.services.mock_exam import multilevel_ai as ai

W_PARTS = [{"key": "1.1", "title": "Teil 1.1", "max": 5.0, "task": "E-Mail an Freund", "word_limit": 50, "answer": "Ich habe keine Zeit, weil ich arbeite."},
           {"key": "1.2", "title": "Teil 1.2", "max": 7.0, "task": "Beschwerde", "word_limit": 80, "answer": "Sehr geehrte Damen und Herren, ich bin unzufrieden."},
           {"key": "2", "title": "Teil 2", "max": 24.0, "task": "Forumsbeitrag", "word_limit": 200, "answer": "Ich finde Sport wichtig, weil er gesund ist."}]
HEARD = {"pronunciation": "klar", "fluency": "flüssig"}
S_PARTS = [{"title": t, "task": "Sprechen", "submission": object(), "transcript": "Ich wohne in Taschkent.", "observations": HEARD} for t in ("Teil 1.1", "Teil 1.2", "Teil 2", "Teil 3")]


def teile(**by_teil):
    return {"teile": [{"teil": k.replace("t", "").replace("_", "."), **v} for k, v in by_teil.items()], "summary": "x"}


class TestGrammarPenalty(unittest.TestCase):
    def test_every_grammar_error_costs_a_quarter_point(self):
        out = ai.validate_schreiben(teile(t1_1={"task_score": 4, "grammar_errors": 2}, t1_2={"task_score": 6, "grammar_errors": 0},
                                          t2={"task_score": 20, "grammar_errors": 5}), W_PARTS)
        by = {t["teil"]: t for t in out["teile"]}
        self.assertEqual((by["1.1"]["score"], by["1.2"]["score"], by["2"]["score"]), (3.5, 6.0, 18.75))
        self.assertEqual((by["1.1"]["task_score"], by["1.1"]["grammar_errors"], by["1.1"]["grammar_deduction"]), (4.0, 2, 0.5))
        self.assertEqual(out["raw"], 28.5)  # 3.5 + 6 + 18.75 = 28.25 -> steps of 0.5, half up

    def test_the_deduction_never_goes_below_zero_and_is_capped(self):
        out = ai.validate_schreiben(teile(t1_1={"task_score": 1, "grammar_errors": 30}, t1_2={"task_score": 0, "grammar_errors": 3},
                                          t2={"task_score": 24, "grammar_errors": 10_000}), W_PARTS)
        by = {t["teil"]: t for t in out["teile"]}
        self.assertEqual((by["1.1"]["score"], by["1.2"]["score"]), (0.0, 0.0))
        self.assertEqual(by["2"]["grammar_errors"], ai.MAX_GRAMMAR_ERRORS)  # a runaway count is capped
        self.assertEqual(by["2"]["score"], 14.0)

    def test_spelling_is_never_a_deduction(self):
        out = ai.validate_schreiben(teile(t1_1={"task_score": 5, "grammar_errors": 0, "mistakes": [{"original": "weil ich arbeite", "correction": "x", "explanation": "Rechtschreibung"}]},
                                          t1_2={"task_score": 7}, t2={"task_score": 24}), W_PARTS)
        self.assertEqual([t["score"] for t in out["teile"]], [5.0, 7.0, 24.0])
        self.assertEqual(out["raw"], 36.0)

    def test_old_answers_with_only_a_score_are_still_valid(self):
        out = ai.validate_schreiben({"teile": [{"teil": "1.1", "score": 4.5}, {"teil": "1.2", "score": 6}, {"teil": "2", "score": 20}]}, W_PARTS)
        self.assertEqual([t["score"] for t in out["teile"]], [4.5, 6.0, 20.0])
        self.assertNotIn("grammar_errors", out["teile"][0])

    def test_invalid_numbers_are_refused(self):
        for bad in (teile(t1_1={"task_score": 5.5, "grammar_errors": 0}, t1_2={"task_score": 1}, t2={"task_score": 1}),  # above the Teil maximum
                    teile(t1_1={"task_score": 3, "grammar_errors": -1}, t1_2={"task_score": 1}, t2={"task_score": 1}),
                    teile(t1_1={"task_score": 3, "grammar_errors": "2"}, t1_2={"task_score": 1}, t2={"task_score": 1}),
                    teile(t1_1={"task_score": "3"}, t1_2={"task_score": 1}, t2={"task_score": 1})):
            with self.subTest(bad=str(bad)[:70]), self.assertRaises(ai.InvalidAIResult):
                ai.validate_schreiben(bad, W_PARTS)

    def test_sprechen_uses_the_same_rule(self):
        raw = {"tasks": [{"task": "1.1", "task_score": 4.5, "grammar_errors": 2}, {"task": "1.2", "task_score": 4, "grammar_errors": 0},
                         {"task": "2", "task_score": 4, "grammar_errors": 1}, {"task": "3", "task_score": 5, "grammar_errors": 4}]}
        out = ai.validate_sprechen(raw, S_PARTS)
        self.assertEqual([t["score"] for t in out["teile"]], [4.0, 4.0, 3.75, 4.0])
        self.assertEqual(out["raw"], 16.0)  # 15.75 -> 16.0 (steps of 0.5, half up)
        self.assertEqual(out["teile"][0]["grammar_deduction"], 0.5)


class TestPromptsSayLenient(unittest.TestCase):
    def test_the_rules_are_in_both_prompts(self):
        for prompt in (ai.schreiben_prompt(W_PARTS), ai.sprechen_prompt(S_PARTS)):
            self.assertIn("task_score", prompt)
            self.assertIn("grammar_errors", prompt)
            self.assertIn("0.25", prompt)
            self.assertIn("Aufgabenerfüllung", prompt)
            self.assertIn("Imlo", prompt)
            self.assertIn("AYIRMA", prompt)


if __name__ == "__main__":
    unittest.main()
