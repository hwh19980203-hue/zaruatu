import tempfile
import unittest
from pathlib import Path

import hs_selection_ai as hs


class SelectionAITest(unittest.TestCase):
    def candidate(self, **changes):
        data = {
            "candidate_id": "HS-20260709-001", "analysis_date": "2026-07-09",
            "analyst": "tester", "status": "new", "source_type": "manual",
            "marketplace": "US", "target_asin": "B0EXAMPLE1",
            "product_title": "Example", "currency": "USD", "current_price": "19.99",
            "review_count": "10", "core_keywords": "example",
        }
        data.update(changes)
        return hs.Candidate(2, data)

    def test_g0_ready_then_g1_blocked(self):
        row = self.candidate()
        states = row.gate_status()
        self.assertEqual(states[0][1], "就绪")
        self.assertEqual(states[1][1], "阻塞")
        self.assertEqual(row.current_gate(), "G1")

    def test_validation_detects_duplicate(self):
        rows = [self.candidate(), self.candidate(target_asin="B0EXAMPLE2")]
        _, errors = hs.validate(list(rows[0].data), rows)
        self.assertIn("candidate_id 重复", errors["HS-20260709-001"])

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.md"
            target.write_text("human", encoding="utf-8")
            self.assertEqual(hs.write_text(target, "generated"), "skipped")
            self.assertEqual(target.read_text(encoding="utf-8"), "human")


if __name__ == "__main__":
    unittest.main()
