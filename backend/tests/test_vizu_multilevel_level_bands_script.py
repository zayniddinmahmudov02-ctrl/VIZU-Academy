"""scripts/vizu_multilevel_level_bands (owner 2026-12-09): a finished attempt's stored level follows its Gesamtergebnis (1-20 A1 ... 81-100 C1, 0 below A1).
Pure — the database session and the result builder are mocked."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.scripts import vizu_multilevel_level_bands as script
from app.services.vizu_multilevel import service

COMPLETED = service.STATUS_COMPLETED


def attempt(i, score, level, discarded=None):
    return SimpleNamespace(id=f"a{i}", status=COMPLETED, result_score=score, overall_level=level, discarded_reason=discarded, completed_at=None,
                           __table__=None)


def result(level, final=True):
    comp = {"skill": "lesen", "status": service.R_GRADED if final else service.R_PENDING_REVIEW}
    overall = {"status": service.O_FINAL if level else service.O_BELOW_A1, "level": level}
    return {"overall": overall, "competencies": [comp]}


class TestPlan(unittest.TestCase):
    def run_plan(self, attempts, results):
        db = MagicMock()
        db.scalars.return_value = attempts
        with patch.object(service, "build_result", side_effect=lambda _db, a: results[a.id]):
            return script._changes(db)

    def test_only_attempts_whose_level_changes_are_listed(self):
        attempts = [attempt(1, 30, "B1"), attempt(2, 30, "A2"), attempt(3, 15, None, "BELOW_A1"), attempt(4, 0, None, "BELOW_A1"), attempt(5, 50, "B1")]
        results = {"a1": result("A2"), "a2": result("A2"), "a3": result("A1"), "a4": result(None), "a5": result(None, final=False)}
        rows = self.run_plan(attempts, results)
        self.assertEqual([(r["attempt_id"], r["before"], r["after"]) for r in rows], [("a1", "B1", "A2"), ("a3", "BELOW_A1", "A1")])  # a5 is not final: left alone

    def test_apply_updates_the_level_and_clears_below_a1(self):
        a1, a3 = attempt(1, 30, "B1"), attempt(3, 15, None, "BELOW_A1")
        rows = [{"attempt_id": "a1", "before": "B1", "after": "A2", "score": 30}, {"attempt_id": "a3", "before": "BELOW_A1", "after": "A1", "score": 15}]
        plan = {"plan_id": "x", "attempts": 2, "counts": {"B1 -> A2": 1}, "rows": rows}
        db = MagicMock()
        db.scalars.return_value = [a1, a3]
        with tempfile.TemporaryDirectory() as tmp, patch.object(script, "build_plan", return_value=plan), patch.object(script, "write_audit") as audit, \
                patch.object(script.VizuMultilevelAttempt, "__table__", SimpleNamespace(columns=[])):
            out = script.apply_plan(db, "x", Path(tmp))
            self.assertEqual(out["changed"], 2)
            self.assertTrue(Path(out["backup"]).exists())
            with self.assertRaises(RuntimeError):
                script.apply_plan(db, "wrong", Path(tmp))
        self.assertEqual((a1.overall_level, a1.discarded_reason), ("A2", None))
        self.assertEqual((a3.overall_level, a3.discarded_reason), ("A1", None))
        audit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
