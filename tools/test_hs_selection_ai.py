import tempfile
import unittest
from pathlib import Path

import hs_selection_ai as hs


class SelectionAITest(unittest.TestCase):
    def candidate(self, **changes):
        data = {
            "candidate_id": "HS-20260709-001", "analysis_date": "2026-07-09",
            "analyst": "tester", "status": "new", "source_type": "manual",
            "marketplace": "US", "target_asin": "B0EXAMPL01",
            "product_title": "Example", "currency": "USD", "current_price": "19.99",
            "review_count": "10", "core_keywords": "example",
        }
        data.update(changes)
        return hs.Candidate(2, data)

    def cleared_risk(self, **changes):
        fields = {f: "low" for f in hs.RISK_FIELDS}
        fields.update(risk_result="pass", risk_evidence_links="archive/search-log.md",
                      risk_checked_date="2026-07-09", risk_reviewer="Human",
                      risk_marketplace="US", design_version="v1", risk_design_version="v1",
                      risk_scope_note="检索范围及不适用项说明")
        fields.update(changes)
        return self.candidate(**fields)

    def test_legacy_intake_stays_at_g0(self):
        row = self.candidate()
        states = row.gate_status()
        self.assertEqual(states[0][1], "阻塞")
        self.assertEqual(states[1][1], "未到达")
        self.assertEqual(row.current_gate(), "G0")

    def test_g0_ready_then_g1_blocked(self):
        row = self.cleared_risk()
        states = row.gate_status()
        self.assertEqual(states[0][1], "就绪")
        self.assertEqual(states[1][1], "阻塞")
        self.assertEqual(row.current_gate(), "G1")

    def test_validation_detects_duplicate(self):
        rows = [self.candidate(), self.candidate(target_asin="B0EXAMPL02")]
        _, errors = hs.validate(list(rows[0].data), rows)
        self.assertIn("candidate_id 重复", errors["HS-20260709-001"])

    def test_risk_states_are_not_field_completeness(self):
        for value in ("unchecked", "medium", "high", "nonsense"):
            with self.subTest(value=value):
                row = self.cleared_risk(trademark_risk=value)
                self.assertEqual(row.current_gate(), "G0")
                self.assertEqual(row.gate_status()[0][1], "阻塞")
        self.assertIn("放弃", self.cleared_risk(trademark_risk="high").workflow_decision())

    def test_reject_and_manual_review_override_all_low(self):
        for value in ("reject", "manual_review"):
            row = self.cleared_risk(risk_result=value)
            self.assertEqual(row.gate_status()[0][1], "阻塞")
        self.assertIn("放弃", self.cleared_risk(risk_result="reject").workflow_decision())

    def test_design_and_site_must_match(self):
        for changes in ({"design_version": "v2"}, {"risk_marketplace": "UK"}):
            self.assertEqual(self.cleared_risk(**changes).gate_status()[0][1], "阻塞")

    def test_missing_or_future_risk_evidence_blocks(self):
        for changes in ({"risk_evidence_links": ""}, {"risk_checked_date": "2999-01-01"}, {"risk_reviewer": ""}):
            self.assertEqual(self.cleared_risk(**changes).gate_status()[0][1], "阻塞")

    def test_duplicate_hit_requires_reason_and_reviewer(self):
        row = self.cleared_risk(existing_sku_match="similar", in_progress_match="none", dedup_result="proceed")
        self.assertEqual(row.gate_status()[1][1], "阻塞")
        row.data.update(dedup_reason="不同尺寸和人群", dedup_reviewer="Human")
        self.assertEqual(row.gate_status()[1][1], "就绪")

    def test_unchecked_dedup_blocks(self):
        row = self.cleared_risk(existing_sku_match="unchecked", in_progress_match="none")
        self.assertEqual(row.gate_status()[1][1], "阻塞")

    def test_invalid_numeric_values(self):
        for field, value in (("current_price", "-1"), ("current_price", "0"), ("current_price", "NaN"),
                             ("unit_cost", "inf"), ("moq", "1.5"), ("rating", "5.1"),
                             ("review_count", "-1"), ("target_margin", "25"), ("target_margin", "0")):
            with self.subTest(field=field, value=value):
                row = self.candidate(**{field: value})
                _, errors = hs.validate(list(row.data), [row])
                self.assertTrue(errors)

    def test_valid_input_passes_format_validation_without_business_approval(self):
        row = self.candidate()
        self.assertEqual(hs.validate(list(row.data), [row]), ([], {}))
        self.assertIn("暂缓", row.workflow_decision())

    def complete(self, **changes):
        row = self.cleared_risk()
        for fields in hs.GATE_FIELDS.values():
            for field in fields:
                row.data.setdefault(field, "evidence")
        row.data.update(existing_sku_match="none", in_progress_match="none", cost_currency="CNY",
                        unit_cost="2", moq="100", package_weight="40", first_leg_cost="1",
                        fba_fee="2", referral_fee="1", ad_cost_estimate="1", return_loss_reserve="0",
                        target_price="20", target_margin="0.25", final_decision="approve",
                        review_date="2026-07-09", deadline="2026-10-31")
        row.data.update(changes)
        return row

    def test_all_ready_does_not_authorize_execution(self):
        row = self.complete()
        self.assertTrue(all(state == "就绪" for _, state, _ in row.gate_status()))
        self.assertIn("工具不授权", row.workflow_decision())

    def test_negative_human_decision_or_candidate_status_blocks(self):
        for value in ("pause", "rework", "reject"):
            row = self.complete(final_decision=value)
            self.assertEqual(row.gate_status()[-1][1], "阻塞")
        for value in ("paused", "archived", "rejected"):
            self.assertEqual(self.complete(status=value).gate_status()[0][1], "阻塞")

    def test_invalid_filename_cannot_escape_output(self):
        row = self.candidate(candidate_id="../../escape", target_asin="../../escape")
        self.assertEqual(hs.report_filename(row), "ROW-2-INVALID-ASIN.md")

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.md"
            target.write_text("human", encoding="utf-8")
            self.assertEqual(hs.write_text(target, "generated"), "skipped")
            self.assertEqual(target.read_text(encoding="utf-8"), "human")


if __name__ == "__main__":
    unittest.main()
