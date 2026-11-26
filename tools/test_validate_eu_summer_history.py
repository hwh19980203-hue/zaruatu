import csv
import tempfile
import unittest
from pathlib import Path

import validate_eu_summer_history as audit_tool


PARENTS = [
    "B0D3X64RC7", "B07DP3F4B2", "B0GWZHCBK2",
    "B0D4KPX4ZY", "B0H33N9LLG", "B0GTVD1392",
    "B08TH9L8XW", "B0FD9VLVY9", "B0F3XK3JNB",
]


class HistoryAuditTest(unittest.TestCase):
    def write_request(self, folder: Path, minimum="24") -> Path:
        path = folder / "request.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["priority", "direction", "parent_asin", "site", "history_period", "minimum_months"],
            )
            writer.writeheader()
            for index, asin in enumerate(PARENTS):
                writer.writerow({
                    "priority": f"P{index // 3 + 1}", "direction": f"D{index // 3 + 1}",
                    "parent_asin": asin, "site": "FR", "history_period": "2024-01至2025-12",
                    "minimum_months": minimum,
                })
        return path

    def write_complete_export(self, folder: Path, blank_one_sale=False) -> Path:
        path = folder / "sellersprite_FR_all_parents.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["parent_asin", "month", "buy_box_price", "sales_rank", "estimated_sales", "stockout", "rating", "reviews", "site", "currency"],
            )
            writer.writeheader()
            for asin in PARENTS:
                for year in (2024, 2025):
                    for month in range(1, 13):
                        writer.writerow({
                            "parent_asin": asin, "month": f"{year}-{month:02d}", "buy_box_price": "19.99",
                            "sales_rank": "1000", "estimated_sales": "" if blank_one_sale and asin == PARENTS[0] and month == 1 and year == 2024 else "100",
                            "stockout": "0", "rating": "4.3", "reviews": "100", "site": "FR", "currency": "EUR",
                        })
        return path

    def test_empty_directory_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            report = audit_tool.audit(folder, self.write_request(folder))
            self.assertFalse(report["ready_for_history_analysis"])
            self.assertEqual(report["source_file_count"], 0)
            self.assertEqual(sum(row["ready"] for row in report["parent_results"]), 0)

    def test_complete_export_is_ready(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            request = self.write_request(folder)
            self.write_complete_export(folder)
            report = audit_tool.audit(folder, request)
            self.assertTrue(report["ready_for_history_analysis"])
            self.assertEqual(sum(row["ready"] for row in report["parent_results"]), 9)

    def test_exact_duplicate_files_block(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            request = self.write_request(folder)
            source = self.write_complete_export(folder)
            (folder / "duplicate.csv").write_bytes(source.read_bytes())
            report = audit_tool.audit(folder, request)
            self.assertFalse(report["ready_for_history_analysis"])
            self.assertEqual(len(report["duplicate_file_groups"]), 1)

    def test_blank_sales_is_missing_not_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            request = self.write_request(folder)
            self.write_complete_export(folder, blank_one_sale=True)
            report = audit_tool.audit(folder, request)
            first = next(row for row in report["parent_results"] if row["parent_asin"] == PARENTS[0])
            self.assertGreater(first["blank_sales_cells"], 0)


if __name__ == "__main__":
    unittest.main()
