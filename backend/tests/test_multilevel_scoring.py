"""Multilevel scoring tables (app/services/mock_exam/multilevel_scoring.py, owner 2026-11-28) — pure, no database.

Lesen bands → a deterministic 0–35 → 0–75 table; Hören 30 put on the 35 scale (30/30 = 75); the official Schreiben 36 → 75 rows with the two
unreadable ranges left open (never invented); Sprechen linear; level bands; validation of admin-edited tables."""

import unittest

from app.services.mock_exam import multilevel_scoring as s


class TestLesenTable(unittest.TestCase):
    def test_default_table_follows_the_owners_bands(self):
        t = s.default_lesen_table()
        self.assertEqual(len(t), 36)
        self.assertEqual(t, sorted(t))  # never goes down
        # band ends exactly as given: below B1 0–9 → 0–37, B1 10–17 → 38–50, B2 18–27 → 51–64, C1 28–35 → 65–75
        self.assertEqual([t[0], t[9], t[10], t[17], t[18], t[27], t[28], t[35]], [0, 37, 38, 50, 51, 64, 65, 75])
        # inside a band: linear, rounded half up — e.g. 23 → 51 + 5 × 13/9 = 58.2 → 58; 31 → 65 + 3 × 10/7 = 69.3 → 69
        self.assertEqual((t[23], t[31], t[5], t[14]), (58, 69, 21, 45))
        self.assertEqual(t, s.default_lesen_table())  # deterministic
        for raw, level in ((9, "NICHT_BESTANDEN"), (10, "B1"), (17, "B1"), (18, "B2"), (27, "B2"), (28, "C1"), (35, "C1")):
            self.assertEqual(s.band_level(t[raw], s.DEFAULT_BANDS), level, raw)

    def test_hoeren_30_on_the_35_scale(self):
        t = s.default_lesen_table()
        self.assertEqual(s.equivalent_correct(30, 30), 35)
        self.assertEqual(s.auto_score(30, 30, t), 75)  # 30 / 30 = 75
        self.assertEqual(s.equivalent_correct(15, 30), 18)  # 17.5 → 18 (half up)
        self.assertEqual(s.equivalent_correct(24, 30), 28)
        self.assertEqual(s.auto_score(24, 30, t), 65)  # same level threshold as 28 / 35
        self.assertEqual(s.auto_score(0, 30, t), 0)
        self.assertEqual(s.auto_score(35, 35, t), 75)
        self.assertEqual(s.auto_score(40, 35, t), 75)  # never above
        self.assertIsNone(s.auto_score(3, 0, t))  # no key at all: not scored

    def test_table_validation(self):
        good = s.default_lesen_table()
        self.assertEqual(s.validate_lesen_table(good), good)
        for bad in (good[:-1], good[:-1] + [74], [5] + good[1:3] + [1] + good[4:], good[:-1] + [76], good[:-1] + ["75"]):
            with self.subTest(bad=bad[-3:]), self.assertRaises(ValueError):
                s.validate_lesen_table(bad)


class TestSchreibenTable(unittest.TestCase):
    def test_official_rows(self):
        rows = s.validate_schreiben_table(s.DEFAULT_SCHREIBEN_TABLE)
        cases = {36.0: 75, 35.5: 75, 35.0: 74, 34.0: 73, 33.5: 73, 33.0: 72, 32.5: 71, 30.0: 66, 29.0: 65, 27.0: 63, 25.5: 60,
                 22.5: 54, 16.5: 42, 16.0: 41, 12.0: 33, 8.5: 26, 6.0: 21}
        for raw, score in cases.items():
            self.assertEqual(s.schreiben_score(raw, rows), score, raw)

    def test_unreadable_ranges_are_not_invented(self):
        rows = s.validate_schreiben_table(s.DEFAULT_SCHREIBEN_TABLE)
        for raw in (22.0, 20.0, 17.0, 5.5, 3.0, 0.0):
            self.assertIsNone(s.schreiben_score(raw, rows), raw)
        self.assertEqual(s.missing_schreiben_ranges(rows), [[0.0, 5.5], [17.0, 22.0]])
        # once the Super Admin completes the table, the gap closes
        filled = s.validate_schreiben_table(rows + [[19.6, 20.0, 47]])
        self.assertEqual(s.schreiben_score(20.0, filled), 47)
        self.assertEqual(s.missing_schreiben_ranges(filled), [[0.0, 5.5], [17.0, 19.5], [20.5, 22.0]])

    def test_validation(self):
        for bad in ([[10, 12, 30], [11, 13, 31]],  # overlap
                    [[10, 12, 40], [12.1, 14, 30]],  # higher raw, lower score
                    [[0, 37, 75]], [[5, 4, 10]], [[1, 2, 76]], [[1, 2]], "x", []):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.validate_schreiben_table(bad)

    def test_teil_keys(self):
        self.assertEqual([s.schreiben_teil_key(t) for t in ("Teil 1.1", "Teil 1,2", "teil 2", "Teil 3", None)], ["1.1", "1.2", "2", None, None])
        self.assertEqual(sum(s.SCHREIBEN_TEIL_MAX.values()), 36)


# the owner's official Speaking table, typed again from the task text (2026-11-28 #2) — independent of the module's list
OWNER_SPEAKING = {21: 75, 20.5: 73, 20: 71, 19.5: 69, 19: 67, 18.5: 65, 18: 64, 17.5: 63, 17: 61, 16.5: 59, 16: 57, 15.5: 56, 15: 54,
                  14.5: 52, 14: 51, 13.5: 50, 13: 49, 12.5: 47, 12: 46, 11.5: 45, 11: 43, 10.5: 42, 10: 40, 9.5: 39, 9: 38, 8.5: 37, 8: 35,
                  7.5: 33, 7: 32, 6.5: 30, 6: 29, 5.5: 27, 5: 26, 4.5: 24, 4: 23, 3.5: 21, 3: 19, 2.5: 17, 2: 15, 1.5: 13, 1: 11, 0.5: 10, 0: 0}
# the owner's visible Schreiben rows (from – to → score)
OWNER_WRITING = [(35.1, 36.0, 75), (34.1, 35.0, 74), (33.1, 34.0, 73), (32.6, 33.0, 72), (32.1, 32.5, 71), (31.6, 32.0, 70), (31.1, 31.5, 69),
                 (30.6, 31.0, 68), (30.1, 30.5, 67), (29.1, 30.0, 66), (28.1, 29.0, 65), (27.1, 28.0, 64), (26.6, 27.0, 63), (26.1, 26.5, 62),
                 (25.6, 26.0, 61), (25.1, 25.5, 60), (24.6, 25.0, 59), (24.1, 24.5, 58), (23.6, 24.0, 57), (23.1, 23.5, 56), (22.6, 23.0, 55),
                 (22.1, 22.5, 54), (16.1, 16.5, 42), (15.6, 16.0, 41), (15.1, 15.5, 40), (14.6, 15.0, 39), (14.1, 14.5, 38), (13.6, 14.0, 37),
                 (13.1, 13.5, 36), (12.6, 13.0, 35), (12.1, 12.5, 34), (11.6, 12.0, 33), (11.1, 11.5, 32), (10.6, 11.0, 31), (10.1, 10.5, 30),
                 (9.6, 10.0, 29), (9.1, 9.5, 28), (8.6, 9.0, 27), (8.1, 8.5, 26), (7.6, 8.0, 25), (7.1, 7.5, 24), (6.6, 7.0, 23), (6.1, 6.5, 22),
                 (5.6, 6.0, 21)]


class TestOfficialSpeaking(unittest.TestCase):
    def test_all_43_values(self):
        self.assertEqual(len(OWNER_SPEAKING), 43)
        for raw, rating in OWNER_SPEAKING.items():
            with self.subTest(raw=raw):
                self.assertEqual(s.speaking_raw_to_rating(raw), rating)
        self.assertEqual(s.validate_sprechen_table(s.DEFAULT_SPRECHEN_TABLE), s.DEFAULT_SPRECHEN_TABLE)

    def test_owner_examples(self):
        for raw, rating in ((21, 75), (20, 71), (18.5, 65), (15, 54), (10, 40), (5, 26), (0, 0)):
            self.assertEqual(s.speaking_raw_to_rating(raw), rating, raw)

    def test_invalid_raw_is_never_rounded_silently(self):
        for bad, code in ((None, "RAW_MISSING"), (float("nan"), "RAW_MISSING"), ("10", "RAW_MISSING"), (True, "RAW_MISSING"),
                          (-0.5, "RAW_NEGATIVE"), (21.5, "RAW_ABOVE_MAX"), (40, "RAW_ABOVE_MAX"), (10.3, "RAW_NOT_A_TABLE_STEP")):
            with self.subTest(raw=bad), self.assertRaises(ValueError) as c:
                s.speaking_raw_to_rating(bad)
            self.assertEqual(str(c.exception), code)

    def test_normalization_is_reported(self):
        self.assertEqual(s.validate_raw_score("SPRECHEN", 15), (15.0, None))
        self.assertEqual(s.validate_raw_score("SPRECHEN", 15.5), (15.5, None))
        value, note = s.validate_raw_score("SPRECHEN", 10.3)
        self.assertEqual(value, 10.5)  # half up to 0.5
        self.assertIn("10.3 → 10.5", note)
        self.assertEqual(s.validate_raw_score("SPRECHEN", 10.2)[0], 10.0)
        self.assertEqual(s.validate_raw_score("SPRECHEN", 10.25)[0], 10.5)
        with self.assertRaises(ValueError):
            s.validate_raw_score("LESEN", 3)

    def test_table_validation_and_tasks(self):
        for bad in (s.DEFAULT_SPRECHEN_TABLE[:-1], s.DEFAULT_SPRECHEN_TABLE[:-1] + [74], [5] + s.DEFAULT_SPRECHEN_TABLE[1:],
                    s.DEFAULT_SPRECHEN_TABLE[:10] + [9] + s.DEFAULT_SPRECHEN_TABLE[11:]):
            with self.assertRaises(ValueError):
                s.validate_sprechen_table(bad)
        self.assertEqual([s.sprechen_task_key(t) for t in ("Teil 1.1", "Teil 1.2", "Teil 2", "teil 3", "Teil 4", None)], ["1", "1", "2", "3", None, None])
        self.assertEqual(s.SPRECHEN_TASK_MAX * len(s.SPRECHEN_TASKS), s.SPRECHEN_RAW_MAX)


class TestOfficialWriting(unittest.TestCase):
    def test_every_visible_interval(self):
        self.assertEqual([tuple(r) for r in s.validate_schreiben_table(s.DEFAULT_SCHREIBEN_TABLE)], OWNER_WRITING)
        for lo, hi, score in OWNER_WRITING:
            mid = round((lo + hi) / 2, 1)
            for raw in (lo, mid, hi):
                with self.subTest(raw=raw):
                    self.assertEqual(s.writing_raw_to_rating(raw), score)

    def test_owner_examples(self):
        for raw, score in ((35.1, 75), (34.1, 74), (32.6, 72), (30.1, 67), (25.1, 60), (22.1, 54), (16.1, 42), (10.1, 30), (5.6, 21)):
            self.assertEqual(s.writing_raw_to_rating(raw), score, raw)

    def test_unknown_ranges_and_invalid_values(self):
        for raw in (16.6, 19.0, 22.0, 5.5, 3.0, 0.0):  # not readable in the official upload: no score, never an estimate
            self.assertIsNone(s.writing_raw_to_rating(raw), raw)
        self.assertEqual(s.writing_raw_to_rating(36), 75)  # maximum
        for bad in (None, -1, 36.5, float("inf")):
            with self.subTest(raw=bad), self.assertRaises(ValueError):
                s.writing_raw_to_rating(bad)
        self.assertEqual(s.validate_raw_score("SCHREIBEN", 22.05), (22.1, "normalized 22.05 → 22.1 (steps of 0.1, half up)"))
        self.assertEqual(s.writing_raw_to_rating(22.05), 54)

    def test_same_raw_same_score_and_scale_version(self):
        self.assertEqual({s.speaking_raw_to_rating(18.5) for _ in range(5)}, {65})
        self.assertEqual(s.get_scoring_scale_version(None), s.OFFICIAL_SCALE)
        official = {"schreiben_table": s.validate_schreiben_table(s.DEFAULT_SCHREIBEN_TABLE), "sprechen_table": list(s.DEFAULT_SPRECHEN_TABLE)}
        self.assertEqual(s.get_scoring_scale_version(official), s.OFFICIAL_SCALE)
        edited = dict(official, schreiben_table=official["schreiben_table"] + [[19.6, 20.0, 47]])
        version = s.get_scoring_scale_version(edited)
        self.assertTrue(version.startswith(s.OFFICIAL_SCALE + "+custom-"))
        self.assertEqual(version, s.get_scoring_scale_version(edited))  # deterministic


class TestSprechenAndBands(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(s.validate_bands({"B1": 38, "B2": 51, "C1": 65}), s.DEFAULT_BANDS)
        for bad in ({"B1": 51, "B2": 51, "C1": 65}, {"B1": 0, "B2": 51, "C1": 65}, {"B1": 38, "B2": 51, "C1": 76}, {"B1": 38}, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.validate_bands(bad)
        self.assertEqual([s.band_level(x, s.DEFAULT_BANDS) for x in (0, 37, 38, 50, 51, 64, 65, 75)],
                         ["NICHT_BESTANDEN", "NICHT_BESTANDEN", "B1", "B1", "B2", "B2", "C1", "C1"])
        self.assertIsNone(s.band_level(None, s.DEFAULT_BANDS))


class TestFinalScore(unittest.TestCase):
    """Owner 2026-11-28 #3: Final Score = (Listening + Reading + Writing + Speaking) / 4, half up (owner's choice), CEFR 65–75 C1, 51–64 B2,
    38–50 B1, 0–37 below B1 (no certificate); a missing skill is never 0."""

    def test_every_final_score_has_the_owners_level(self):
        expected = {**{x: "NICHT_BESTANDEN" for x in range(0, 38)}, **{x: "B1" for x in range(38, 51)},
                    **{x: "B2" for x in range(51, 65)}, **{x: "C1" for x in range(65, 76)}}
        for score, level in expected.items():
            with self.subTest(score=score):
                self.assertEqual(s.final_score([score] * 4), score)
                self.assertEqual(s.final_level(score), level)
                self.assertEqual(level in s.CERTIFIED_LEVELS, score >= 38)

    def test_formula_and_half_up(self):
        cases = [([75, 75, 75, 75], 75), ([0, 0, 0, 0], 0), ([70, 60, 55, 40], 56),  # 56.25
                 ([51, 50, 50, 51], 51),  # 50.5 → 51 = B2
                 ([50, 50, 50, 51], 50),  # 50.25 → 50 = B1
                 ([51, 51, 51, 50], 51),  # 50.75 → 51
                 ([37, 37, 38, 38], 38),  # 37.5 → 38 = B1
                 ([37, 37, 37, 38], 37),  # 37.25 → 37 = below B1
                 ([64, 65, 65, 65], 65),  # 64.75 → 65 = C1
                 ([64, 64, 65, 65], 65),  # 64.5 → 65
                 ([64, 64, 64, 65], 64)]  # 64.25 → 64 = B2
        for scores, final in cases:
            with self.subTest(scores=scores):
                self.assertEqual(s.final_score(scores), final)
        self.assertEqual(s.final_level(s.final_score([51, 50, 50, 51])), "B2")
        self.assertEqual(s.final_level(s.final_score([37, 37, 37, 38])), "NICHT_BESTANDEN")

    def test_missing_skill_is_never_zero(self):
        for scores in ([70, 60, 55, None], [None, None, None, None], [70, 60, 55], [70, 60, 55, 40, 30], [], None):
            with self.subTest(scores=scores):
                self.assertIsNone(s.final_score(scores))
        self.assertIsNone(s.final_level(None))
        self.assertEqual(s.final_score([0, 0, 0, 0]), 0)  # a real 0 (nothing answered) is a score

    def test_invalid_scores(self):
        for bad in ([76, 70, 70, 70], [-1, 70, 70, 70], [50.5, 50, 50, 50], [True, 50, 50, 50], ["50", 50, 50, 50]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.final_score(bad)
        self.assertEqual(s.average_score([70, 60, 55]), 62)  # 61.67 (a test without a Lesen / Hören key: the level over the counted ones)


if __name__ == "__main__":
    unittest.main()
