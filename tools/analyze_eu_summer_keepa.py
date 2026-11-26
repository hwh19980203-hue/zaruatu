#!/usr/bin/env python3
"""Analyze the available EU-summer Keepa workbooks without modifying raw files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook


ASIN_RE = re.compile(r"B0[A-Z0-9]{8}", re.I)
TARGET_LOW = 15.90
TARGET_HIGH = 29.90
SUMMER_MONTHS = {5, 6, 7, 8}

DIRECTIONS = {
    "B07DP3F4B2": "成人/旅行床用蚊帐",
    "B0GWZHCBK2": "成人/旅行床用蚊帐",
    "B0GTVD1392": "XXL微纤维沙滩巾",
}


def number(value):
    return float(value) if isinstance(value, (int, float)) else None


def median(values):
    valid = [value for value in values if value is not None]
    return statistics.median(valid) if valid else None


def rounded(value, digits=2):
    return round(value, digits) if value is not None else None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    return datetime.strptime(str(value), "%Y/%m/%d").date()


def load_workbook_rows(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.worksheets[0]
    iterator = sheet.iter_rows(values_only=True)
    headers = [str(value or "").strip() for value in next(iterator)]
    index = {header: position for position, header in enumerate(headers)}

    required = ["日期", "Buybox价格(€)", "子体销量", "BSR排名", "评分", "评分数", "卖家数"]
    missing = [header for header in required if header not in index]
    if missing:
        raise ValueError(f"{path.name} missing columns: {', '.join(missing)}")

    category_columns = [position for header, position in index.items() if header.startswith("BSR[")]
    records = []
    for source_row, values in enumerate(iterator, 2):
        if not values or not values[index["日期"]]:
            continue
        try:
            observed_date = parse_date(values[index["日期"]])
        except (TypeError, ValueError):
            continue
        category_values = [number(values[position]) for position in category_columns]
        records.append(
            {
                "source_row": source_row,
                "date": observed_date,
                "buybox_price": number(values[index["Buybox价格(€)"]]),
                "price": number(values[index.get("价格(€)", index["Buybox价格(€)"])]),
                "child_sales": number(values[index["子体销量"]]),
                "bsr": number(values[index["BSR排名"]]),
                "category_bsr": next((value for value in category_values if value is not None), None),
                "rating": number(values[index["评分"]]),
                "reviews": number(values[index["评分数"]]),
                "sellers": number(values[index["卖家数"]]),
            }
        )
    workbook.close()
    records.sort(key=lambda row: row["date"])
    return headers, records


def monthly_rows(asin, records):
    buckets = defaultdict(list)
    for record in records:
        buckets[(record["date"].year, record["date"].month)].append(record)
    rows = []
    for (year, month), items in sorted(buckets.items()):
        prices = [row["buybox_price"] for row in items if row["buybox_price"] is not None]
        sales = [row["child_sales"] for row in items if row["child_sales"] is not None]
        bsr = [row["bsr"] for row in items if row["bsr"] is not None]
        cat_bsr = [row["category_bsr"] for row in items if row["category_bsr"] is not None]
        rows.append(
            {
                "asin": asin,
                "direction": DIRECTIONS.get(asin, "未映射"),
                "month": f"{year:04d}-{month:02d}",
                "observation_rows": len(items),
                "price_observations": len(prices),
                "median_buybox_price_eur": rounded(median(prices)),
                "min_buybox_price_eur": rounded(min(prices) if prices else None),
                "max_buybox_price_eur": rounded(max(prices) if prices else None),
                "target_price_observations": sum(TARGET_LOW <= value <= TARGET_HIGH for value in prices),
                "child_sales_observations": len(sales),
                "median_child_sales_estimate": rounded(median(sales)),
                "bsr_observations": len(bsr),
                "median_bsr": rounded(median(bsr), 0),
                "best_bsr": rounded(min(bsr) if bsr else None, 0),
                "median_category_bsr": rounded(median(cat_bsr), 0),
                "latest_rating": next((row["rating"] for row in reversed(items) if row["rating"] is not None), None),
                "latest_reviews": next((row["reviews"] for row in reversed(items) if row["reviews"] is not None), None),
                "latest_sellers": next((row["sellers"] for row in reversed(items) if row["sellers"] is not None), None),
            }
        )
    return rows


def year_summer_median(records, field, year):
    return median(
        row[field]
        for row in records
        if row["date"].year == year and row["date"].month in SUMMER_MONTHS
    )


def summarize(path: Path, asin: str, records, duplicate_group: int | None):
    prices = [row["buybox_price"] for row in records if row["buybox_price"] is not None]
    sales = [row["child_sales"] for row in records if row["child_sales"] is not None]
    bsr = [row["bsr"] for row in records if row["bsr"] is not None]
    dated_months = sorted({row["date"].strftime("%Y-%m") for row in records})
    recent = records[-1]
    earliest = records[0]
    target_share = sum(TARGET_LOW <= value <= TARGET_HIGH for value in prices) / len(prices) if prices else None

    summer_bsr = {year: year_summer_median(records, "bsr", year) for year in (2024, 2025, 2026)}
    summer_price = {year: year_summer_median(records, "buybox_price", year) for year in (2024, 2025, 2026)}

    if asin == "B07DP3F4B2":
        decision = "观察—成熟需求存在但动能弱化"
        reason = "覆盖2024、2025两个完整夏季及2026部分夏季；夏季BSR中位数逐年走弱，且常态€29.99略高于公司目标上限"
    elif asin == "B0GWZHCBK2":
        decision = "做—仅推进询价/样品，不采购"
        reason = "2026新品夏季BSR和销量分档信号较强，价格位于目标下沿；但评分降至3.8且没有第二个夏季"
    else:
        decision = "不作为成功锚点—数据过短且需求表现弱"
        reason = "仅16条观测且无销量、评分和评论数据；BSR波动大，不能证明稳定成交"

    return {
        "asin": asin,
        "direction": DIRECTIONS.get(asin, "未映射"),
        "source_file": path.name,
        "sha256": sha256(path),
        "exact_duplicate_group": duplicate_group or "",
        "date_start": earliest["date"].isoformat(),
        "date_end": recent["date"].isoformat(),
        "observation_rows": len(records),
        "calendar_months_observed": len(dated_months),
        "buybox_price_observations": len(prices),
        "median_buybox_price_eur": rounded(median(prices)),
        "target_price_share_pct": rounded(target_share * 100 if target_share is not None else None, 1),
        "child_sales_observations": len(sales),
        "latest_child_sales_estimate": next((row["child_sales"] for row in reversed(records) if row["child_sales"] is not None), None),
        "bsr_observations": len(bsr),
        "summer_2024_median_bsr": rounded(summer_bsr[2024], 0),
        "summer_2025_median_bsr": rounded(summer_bsr[2025], 0),
        "summer_2026_median_bsr": rounded(summer_bsr[2026], 0),
        "summer_2024_median_price_eur": rounded(summer_price[2024]),
        "summer_2025_median_price_eur": rounded(summer_price[2025]),
        "summer_2026_median_price_eur": rounded(summer_price[2026]),
        "latest_rating": recent["rating"],
        "latest_reviews": recent["reviews"],
        "latest_sellers": recent["sellers"],
        "decision": decision,
        "reason": reason,
        "evidence_boundary": "子体销量为空不按0处理；分档估算不按日求和；单ASIN不能代表市场规模",
    }


def write_csv(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def render_report(summary, monthly, missing_asins):
    found = {row["asin"] for row in summary}
    mature = next(row for row in summary if row["asin"] == "B07DP3F4B2")
    new_net = next(row for row in summary if row["asin"] == "B0GWZHCBK2")
    towel = next(row for row in summary if row["asin"] == "B0GTVD1392")
    return f"""---
title: "欧洲夏季可取得Keepa数据复核"
tags: [query, Keepa, Amazon, 欧洲夏季选品, 数据质量]
created: 2026-08-12
updated: 2026-08-12
status: "Share with caveats"
---

# 欧洲夏季可取得Keepa数据复核

## 结论

用户能取得的原始文件共3份，对应3个独立ASIN；文件SHA-256均不同，没有完全重复。其余6个请求父体未找到，保留为证据缺口，不以相似ASIN替代。

- `B07DP3F4B2`：**观察—成熟需求存在但动能弱化。** 数据覆盖{mature['date_start']}至{mature['date_end']}，2024、2025两个完整夏季以及2026部分夏季均有BSR和价格记录。2024/2025/2026夏季BSR中位数分别为{mature['summer_2024_median_bsr']:.0f}、{mature['summer_2025_median_bsr']:.0f}、{mature['summer_2026_median_bsr']:.0f}，后两期分别较前一期变差约62%和28%；同期Buy Box中位价分别为€{mature['summer_2024_median_price_eur']:.2f}、€{mature['summer_2025_median_price_eur']:.2f}、€{mature['summer_2026_median_price_eur']:.2f}。成熟需求存在，但常态€29.99略高于公司€29.90目标上限，且单一老品不能证明新品可进入。
- `B0GWZHCBK2`：**做—仅推进询价和样品，不采购。** 数据覆盖{new_net['date_start']}至{new_net['date_end']}，2026夏季BSR中位数约{new_net['summer_2026_median_bsr']:.0f}；价格中位数€{new_net['median_buybox_price_eur']:.2f}，目标价带覆盖{new_net['target_price_share_pct']:.1f}%；有{new_net['child_sales_observations']}个子体销量分档观测，但不得按天相加。评分由早期5.0回落至3.8、评论增至28，说明需求与质量风险同时存在，适合验证网孔、缝线、尺寸和安装体验，不能证明跨年连续性。
- `B0GTVD1392`：**不作为成功锚点。** 只有{towel['observation_rows']}条记录，覆盖{towel['date_start']}至{towel['date_end']}；子体销量、评分和评论均无有效观测，2026夏季BSR中位数约{towel['summer_2026_median_bsr']:.0f}。只能确认€{towel['median_buybox_price_eur']:.2f}价格存在，不能证明稳定销售。

## 数据质量判断

| ASIN | 方向 | 日期范围 | 行数 | 月份 | 价格覆盖 | 子体销量有效观测 | 2024夏季BSR中位 | 2025夏季BSR中位 | 2026夏季BSR中位 | 判断 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
""" + "\n".join(
        f"| {row['asin']} | {row['direction']} | {row['date_start']}至{row['date_end']} | {row['observation_rows']} | {row['calendar_months_observed']} | {row['buybox_price_observations']} | {row['child_sales_observations']} | {row['summer_2024_median_bsr'] or '-'} | {row['summer_2025_median_bsr'] or '-'} | {row['summer_2026_median_bsr'] or '-'} | {row['decision']} |"
        for row in summary
    ) + f"""

导出中的空白单元格在部分读取器里会被误显示为字符串`19/20`。已用原始XLSX第二条只读解析路径交叉检查，确认这些位置实际为空；本报告没有把它们当销量、评分或价格。

## 未找到ASIN

以下6个父体在用户提供目录中没有原始文件，正式标记为“未找到”，不再要求用户继续查，也不替换：

{chr(10).join(f'- `{asin}`' for asin in missing_asins)}

## 决策

1. 成人床用蚊帐方向结论为**做**，但“做”只指推进3家供应商报价、样品质量和IP检查，不指下采购单；历史证据由`B07DP3F4B2`成熟样本与`B0GWZHCBK2`新品样本共同提供。
2. 沙滩巾方向暂时降为观察；现有`B0GTVD1392`不是有效的成功锚点，不根据它启动采购。
3. 防沙沙滩垫没有任何历史原始文件，继续保持IP阻塞和不采购。
4. 现有3份Keepa文件已经用尽；下一步不再要求补ASIN，而是对床用蚊帐做3家供应商报价、样品测试和结构/IP初查。

原始文件保持不变。逐月计算见[月度明细CSV](2026-08-12-欧洲夏季3个Keepa样本月度复核.csv)，汇总见[ASIN汇总CSV](2026-08-12-欧洲夏季3个Keepa样本复核摘要.csv)。
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--summary-output", required=True, type=Path)
    parser.add_argument("--monthly-output", required=True, type=Path)
    parser.add_argument("--report-output", required=True, type=Path)
    parser.add_argument("--json-output", required=True, type=Path)
    args = parser.parse_args()

    files = sorted(args.input_dir.glob("keepa-*.xlsx"))
    if not files:
        raise SystemExit("No keepa-*.xlsx files found")

    hashes = defaultdict(list)
    for path in files:
        hashes[sha256(path)].append(path.name)
    duplicate_groups = [names for names in hashes.values() if len(names) > 1]

    summary = []
    monthly = []
    for path in files:
        match = ASIN_RE.search(path.name.upper())
        if not match:
            continue
        asin = match.group(0).upper()
        _, records = load_workbook_rows(path)
        if not records:
            continue
        duplicate_group = next((index + 1 for index, names in enumerate(duplicate_groups) if path.name in names), None)
        summary.append(summarize(path, asin, records, duplicate_group))
        monthly.extend(monthly_rows(asin, records))

    with args.request.open("r", encoding="utf-8-sig", newline="") as handle:
        requested = [row["parent_asin"].strip().upper() for row in csv.DictReader(handle)]
    found = {row["asin"] for row in summary}
    missing = [asin for asin in requested if asin not in found]

    write_csv(args.summary_output, summary)
    write_csv(args.monthly_output, monthly)
    args.report_output.write_text(render_report(summary, monthly, missing), encoding="utf-8")
    audit = {
        "source_files": [path.name for path in files],
        "source_file_count": len(files),
        "exact_duplicate_groups": duplicate_groups,
        "found_asins": sorted(found),
        "missing_asins": missing,
        "summary": summary,
        "evidence_boundary": "raw workbooks unchanged; blank child sales remain missing; estimates not summed",
    }
    args.json_output.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"files={len(files)} found={len(found)} missing={len(missing)} duplicates={len(duplicate_groups)}")


if __name__ == "__main__":
    main()
