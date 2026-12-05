"""The historical Sprechen script (app/scripts/multilevel_speaking_teile.py): what is kept, what is recalculated, what goes to manual review — pure,
no database. The conversion itself is the one official Speaking table (multilevel_scoring.speaking_raw_to_rating), never a proportional formula."""

import unittest
from types import SimpleNamespace

from app.scripts import multilevel_speaking_teile as script
from app.services.mock_exam import multilevel_scoring as scoring

TABLE = scoring.DEFAULT_SPRECHEN_TABLE


def section(**kw):
    base = dict(ai_raw=None, ai_raw_max=None, ai_status=None, auto_score=None, override_score=None, score=None, score_source=None)
    return SimpleNamespace(**(base | kw))


class TestClassify(unittest.TestCase):
    def test_kinds(self):
        right = scoring.speaking_raw_to_rating(14.5, TABLE)
        cases = [
            (section(ai_raw=14.5, ai_raw_max=21, ai_status="DONE", auto_score=right, score=right, score_source="AI"), "SCALE_21", False),
            (section(ai_raw=14.5, ai_raw_max=21, ai_status="DONE", auto_score=right + 3, score=right + 3, score_source="AI"), "SCALE_21", True),
            (section(ai_raw=14.5, ai_raw_max=21, ai_status="DONE", auto_score=right - 5, override_score=70, score=70, score_source="MANUAL"), "SCALE_21", True),
            (section(ai_raw=84, ai_raw_max=120, ai_status="DONE", auto_score=55, score=55, score_source="AI"), "OLD_SCALE", False),
            (section(override_score=48, score=48, score_source="MANUAL"), "MANUAL_SCORE", False),
            (section(score=0, auto_score=0, score_source="AUTO"), "NOTHING_RECORDED", False),
            (section(ai_status="FAILED"), "WAITING", False),
        ]
        for s, kind, fix in cases:
            self.assertEqual(script.classify(s, False, TABLE), (kind, fix), vars(s))
        self.assertEqual(script.classify(cases[0][0], True, TABLE), ("NEW_SCHEME", False))  # Teil rows: the new scheme, never touched

    def test_only_old_scale_goes_to_review(self):
        self.assertEqual(sorted(script.REVIEW), ["OLD_SCALE", "WAITING"])

    def test_the_21_raw_points_are_the_new_teile(self):
        self.assertEqual(scoring.SPRECHEN_TEILE, (("1.1", 5.0), ("1.2", 5.0), ("2", 5.0), ("3", 6.0)))
        self.assertEqual(scoring.SPRECHEN_RAW_MAX, 21.0)
        self.assertEqual((scoring.speaking_raw_to_rating(0, TABLE), scoring.speaking_raw_to_rating(21, TABLE)), (0, 75))


if __name__ == "__main__":
    unittest.main()
