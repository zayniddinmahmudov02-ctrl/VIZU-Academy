"""scripts/regrade_pending: the plan id depends only on the waiting ids, `apply` refuses a wrong id or a changed plan before it touches anything,
and a failing item is reported (and retried once) without stopping the run."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.scripts import regrade_pending as rp

ITEMS = {c: [] for c in rp.CATEGORIES} | {"mock": [{"id": "b"}, {"id": "a"}], "writing": [{"id": "w"}]}


class TestPlan(unittest.TestCase):
    def test_plan_id_ignores_order_and_changes_with_ids(self):
        shuffled = dict(ITEMS, mock=[{"id": "a"}, {"id": "b"}])
        self.assertEqual(rp.plan_id(ITEMS), rp.plan_id(shuffled))
        self.assertNotEqual(rp.plan_id(ITEMS), rp.plan_id(dict(ITEMS, mock=[{"id": "a"}])))

    def test_apply_refuses_wrong_or_stale_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "plan.json"
            report.write_text(json.dumps({"plan_id": rp.plan_id(ITEMS), "items": ITEMS}), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                rp.apply_plan(MagicMock(), "wrong-id", report, Path(tmp) / "bk")
            with patch.object(rp, "collect", return_value={"items": dict(ITEMS, mock=[]), "protected": {}}):
                with self.assertRaises(RuntimeError):
                    rp.apply_plan(MagicMock(), rp.plan_id(ITEMS), report, Path(tmp) / "bk")
            self.assertFalse((Path(tmp) / "bk").exists())  # nothing written before the checks passed


class TestRunItem(unittest.TestCase):
    def test_failure_is_retried_once_and_reported(self):
        calls, waits = [], []
        with patch.object(rp, "do_mock", side_effect=lambda db, ident: (calls.append(ident), (False, "FAILED"))[1]):
            r = rp.run_item(MagicMock(), "mock", "00000000-0000-0000-0000-000000000001", sleep=waits.append)
        self.assertEqual((r["ok"], r["note"], len(calls), waits), (False, "FAILED", 2, [rp.RETRY_WAIT]))

    def test_exception_does_not_stop_and_success_is_not_retried(self):
        db = MagicMock()
        with patch.object(rp, "do_ml_sprechen", side_effect=RuntimeError("boom")):
            r = rp.run_item(db, "ml_sprechen", "00000000-0000-0000-0000-000000000002", sleep=lambda s: None)
        self.assertFalse(r["ok"])
        self.assertIn("RuntimeError", r["note"])
        with patch.object(rp, "do_mock", return_value=(True, "DONE score=40")) as once:
            r = rp.run_item(db, "mock", "00000000-0000-0000-0000-000000000003", sleep=lambda s: None)
        self.assertTrue(r["ok"])
        self.assertEqual(once.call_count, 1)

    def test_not_eligible_is_not_retried(self):
        waits = []
        with patch.object(rp, "do_lesson", return_value=(False, "not eligible: AI_EVALUATION_DISABLED")) as c:
            r = rp.run_item(MagicMock(), "writing", "00000000-0000-0000-0000-000000000004", sleep=waits.append)
        self.assertEqual((r["ok"], c.call_count, waits), (False, 1, []))


if __name__ == "__main__":
    unittest.main()
