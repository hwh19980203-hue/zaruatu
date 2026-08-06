"""Analyze paginated SellerSprite product-history workbooks.

The exporter creates five parallel sheets: parent sales, parent revenue,
child sales, child revenue, and price. This script joins them by ASIN and
prints a compact market audit. It never modifies the source workbooks.
"""

from __future__ import annotations

import argparse
import csv
import glob
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook


CLUSTERS = [
    ("table_runner_placemat", r"placemat|place mat|table runner|tablecloth|table cloth|napkin"),
    ("stocking_holder", r"stocking holder|stocking hanger|mantle hook|mantel hook"),
    ("ornament", r"ornament|tree decor"),
    ("tiered_tray", r"tiered tray"),
    ("centerpiece", r"centerpiece|table decor"),
    ("pillow_textile", r"pillow cover|throw pillow|blanket"),
    ("candle", r"candle|candle holder|candlestick"),
    ("kitchen", r"cutting board|tumbler|mug|cup|baking|cookie|kitchen towel|dish towel"),
    ("figurine_sign", r"figurine|wooden sign|tabletop sign|wood sign|statue"),
    ("wreath_garland", r"wreath|garland"),
    ("tree_skirt", r"tree skirt|tree collar"),
    ("storage_gift", r"gift bag|gift box|storage|wrapping"),
]

IP_TERMS = re.compile(
    r"disney|grinch|marvel|pokemon|harry potter|star wars|snoopy|hello kitty|"
    r"nfl|nba|barbie|coca.?cola|hallmark|taylor swift|mickey|peanuts|"
    r"nightmare before|elf on the shelf",
    re.I,
)

FIRST_PASS_EXCLUSIONS = re.compile(
    r"candle|glass|ceramic|mug|tumbler|knife|cutting board|electric|light|"
    r"lantern|food|cookie|baking|toy|kids|baby",
    re.I,
)


def number(value):
    return value if isinstance(value, (int, float)) else 0


def load_rows(pattern: str):
    rows = {}
    files = sorted(glob.glob(pattern))
    for filename in files:
        workbook = load_workbook(filename, read_only=True, data_only=True)
        sheets = workbook.worksheets[:5]
        if len(sheets) < 5:
            raise ValueError(f"Expected five history sheets: {filename}")
        sheet_rows = [
            list(sheet.iter_rows(min_col=1, max_col=32, values_only=True))
            for sheet in sheets
        ]
        headers = list(sheet_rows[0][0])
        months = headers[7:32]
        for row_index in range(1, len(sheet_rows[0])):
            base = list(sheet_rows[0][row_index][:7])
            asin = base[1]
            if not asin:
                continue
            record = {
                "asin": asin,
                "sku": base[2] or "",
                "url": base[3] or "",
                "category": base[4] or "",
                "title": base[5] or "",
                "parent": base[6] or asin,
                "source_file": Path(filename).name,
            }
            for values, key in zip(
                sheet_rows,
                ("sales", "revenue", "child_sales", "child_revenue", "price"),
            ):
                record[key] = {
                    month: values[row_index][column_index]
                    for column_index, month in enumerate(months, 7)
                }
            rows[asin] = record
    return files, list(rows.values())


def enrich(rows):
    for row in rows:
        sales = row["child_sales"]
        prices = row["price"]
        row["sales_2025_12"] = number(sales.get("2025-12"))
        row["sales_2024_12"] = number(sales.get("2024-12"))
        row["sales_2026_07"] = number(sales.get("2026-07"))
        off_season = [
            sales.get(month)
            for month in ("2025-03", "2025-04", "2025-05", "2025-06", "2025-07", "2025-08")
            if isinstance(sales.get(month), (int, float))
        ]
        row["off_season_median"] = statistics.median(off_season) if off_season else 0
        row["seasonal_lift"] = (row["sales_2025_12"] + 1) / (row["off_season_median"] + 1)
        row["price_2025_12"] = prices.get("2025-12")
        row["repeat_season"] = row["sales_2024_12"] > 50 and row["sales_2025_12"] > 100
        lowered = row["title"].lower()
        row["cluster"] = "other"
        for cluster, pattern in CLUSTERS:
            if re.search(pattern, lowered):
                row["cluster"] = cluster
                break
        row["ip_term_hit"] = bool(IP_TERMS.search(row["title"]))
        row["first_pass_excluded"] = bool(FIRST_PASS_EXCLUSIONS.search(row["title"]))
        score = min(math.log1p(row["sales_2025_12"]), 8) * 2
        score += 3 if row["repeat_season"] else 0
        score += min(math.log1p(row["seasonal_lift"]), 5)
        score += 2 if row["sales_2026_07"] > 0 else 0
        score -= 1 if row["cluster"] == "other" else 0
        row["screen_score"] = round(score, 4)


def write_candidates(rows, output: Path):
    candidates = [
        row
        for row in rows
        if not row["ip_term_hit"]
        and not row["first_pass_excluded"]
        and isinstance(row["price_2025_12"], (int, float))
        and 15.9 <= row["price_2025_12"] <= 29.9
    ]
    candidates.sort(key=lambda item: item["screen_score"], reverse=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "asin", "parent", "title", "category", "cluster", "sku", "url",
        "sales_2024_12", "sales_2025_12", "sales_2026_07", "off_season_median",
        "seasonal_lift", "price_2025_12", "repeat_season", "screen_score",
        "ip_term_hit", "first_pass_excluded", "source_file",
    ]
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(candidates)
    return candidates


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Glob for SellerSprite workbooks")
    parser.add_argument("--output", required=True, type=Path, help="Candidate CSV path")
    args = parser.parse_args()
    files, rows = load_rows(args.input)
    enrich(rows)
    candidates = write_candidates(rows, args.output)

    print(f"files={len(files)} unique_asins={len(rows)} unique_parents={len({r['parent'] for r in rows})}")
    print(f"repeat_season={sum(r['repeat_season'] for r in rows)} july_active={sum(r['sales_2026_07'] > 0 for r in rows)}")
    print(f"ip_term_hits={sum(r['ip_term_hit'] for r in rows)} candidates={len(candidates)}")
    clusters = defaultdict(list)
    for row in rows:
        clusters[row["cluster"]].append(row)
    print("clusters:")
    for cluster, items in sorted(clusters.items(), key=lambda pair: -len(pair[1])):
        median_sales = statistics.median(item["sales_2025_12"] for item in items)
        print(
            f"  {cluster}: n={len(items)} repeat={sum(i['repeat_season'] for i in items)} "
            f"dec25_median={median_sales} july_active={sum(i['sales_2026_07'] > 0 for i in items)}"
        )
    print("top_candidates:")
    for row in candidates[:40]:
        print(
            row["asin"], row["cluster"], row["sales_2024_12"], row["sales_2025_12"],
            row["sales_2026_07"], round(row["seasonal_lift"], 1), row["price_2025_12"],
            row["title"][:130], sep="\t",
        )


if __name__ == "__main__":
    main()
