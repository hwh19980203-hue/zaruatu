import tempfile
import unittest
from pathlib import Path

import pandas as pd
import diagnose_letter_profit as tool


class ProfitDiagnosticsTest(unittest.TestCase):
    def frame(self, rows):
        return pd.DataFrame([dict(店铺="test", 站点="美国", ASIN=asin, SKU=asin,
                                  品名="木质字母", 标题="wooden letters", 属于木质字母=True,
                                  净销售额=sales, 毛利润=profit, 销量=qty, 广告花费=2, 退货量=1)
                             for asin, sales, profit, qty in rows])

    def test_hand_calculated_bridge(self):
        a = self.frame([("A", 100, 20, 10)])
        b = self.frame([("A", 240, 24, 20)])
        r = tool.bridge(a, b).iloc[0]
        self.assertAlmostEqual(r["销量规模项"], 16)
        self.assertAlmostEqual(r["单件净收入项"], 30)
        self.assertAlmostEqual(r["单件差额项"], -42)
        self.assertAlmostEqual(r["毛利润变化"], 4)
        self.assertAlmostEqual(r["分解残差"], 0)

    def test_enter_exit_zero_units_and_reclassification_close(self):
        a = self.frame([("A", 100, 20, 10), ("Z", 0, -5, 0), ("R", 10, 1, 1)])
        b = self.frame([("B", 80, 10, 5), ("Z", 0, -8, 0), ("R", 40, 5, 2)])
        b.loc[b.ASIN.eq("R"), "属于木质字母"] = False
        d = tool.bridge(a, b)
        self.assertAlmostEqual(d["毛利润变化"].sum(), -14)
        self.assertAlmostEqual(d["新增退出及零销量项"].sum(), -14)
        self.assertTrue(d["分解残差"].abs().lt(1e-8).all())

    def test_unmatched_window_rejected(self):
        for current in ("x20260101-20260824.xlsx", "x20240101-20241231.xlsx", "no_date.xlsx"):
            with self.subTest(current=current), self.assertRaises(ValueError):
                tool.check_windows(Path("x20240101-20241231.xlsx"), Path(current))

    def test_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                tool.run(Path("x20240101-20241231.xlsx"), Path("x20250101-20251231.xlsx"), Path(tmp))

    def test_duplicate_keys_stop_ingestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.xlsx"
            d = self.frame([("A", 100, 20, 10), ("A", 100, 20, 10)])
            d["币种"] = "USD"
            d.to_excel(path, index=False)
            with self.assertRaisesRegex(ValueError, "重复经营键"):
                tool.load(path)

    def test_country_currency_scope_and_missing_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.xlsx"
            d = self.frame([("A", 100, 20, 10), ("B", 80, 10, 5), ("C", 40, 5, 2)])
            d["币种"] = ["USD", "CAD", "USD"]
            d.loc[d.ASIN.eq("C"), "站点"] = "美国,加拿大"
            d.to_excel(path, index=False)
            actual, _ = tool.load(path)
            self.assertEqual(actual.ASIN.tolist(), ["A"])
            d.loc[d.ASIN.eq("A"), "毛利润"] = float("nan")
            d.to_excel(path, index=False)
            with self.assertRaisesRegex(ValueError, "存在空值"):
                tool.load(path)

    def test_latest_snapshot_is_status_check_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [root / name for name in ("x20240101-20241231.xlsx", "x20250101-20251231.xlsx", "x20260101-20260824.xlsx")]
            for path, profit in zip(paths, (20, -10, 5)):
                d = self.frame([("A", 100, profit, 10)])
                d["币种"] = "USD"
                d.to_excel(path, index=False)
            result, _, _, _ = tool.run(paths[0], paths[1], root / "out", paths[2])
            self.assertEqual(result["对比期毛利润"], -10)
            self.assertEqual(result["较新快照"]["前20核查分类"], {"较新快照利润非负，先核对是否已修复": 1})
            self.assertTrue(result["核查"]["输入未改动"])


if __name__ == "__main__":
    unittest.main()
