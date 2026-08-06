#!/usr/bin/env python3
"""Read a Feishu .base snapshot and summarize the historical product table."""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import re
import statistics
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path


FIELDS = {
    "number": "fldydk8HF8",
    "created": "fld0nAYfvH",
    "developer": "fldgGRfYcv",
    "product": "fldb4oOLor",
    "site": "fld9KryE4F",
    "keyword": "flddMnMXp8",
    "safety": "fldCAr0gWQ",
    "supplier": "fldTnt7Nbp",
    "cost": "fldVwlKwMO",
    "size": "fld1HnmglY",
    "package_size": "fldVNyoYhm",
    "weight": "fldjtb0K0m",
    "package_weight": "fldzGC8xkn",
    "price": "fldKfJp8h0",
    "margin": "fldewhqfc8",
    "purchased": "flddXl2onm",
    "listed": "fldwNSYqvz",
    "asin": "fldgNdqKpN",
    "sku": "fldRCQscJB",
    "launch_date": "fldPfv15mX",
    "seasonal": "fldPSbE0JG",
    "material": "fldnba9EEN",
    "feature": "fldABxSFbR",
    "method": "fldE4UVUNA",
}

THEMES = {
    "party_event": ["派对", "婚礼", "生日", "baby shower", "party", "wedding", "birthday"],
    "christmas": ["圣诞", "christmas"],
    "halloween": ["万圣", "halloween"],
    "awareness": ["乳腺癌", "癌症", "awareness", "pink ribbon"],
    "school_graduation": ["返校", "毕业", "开学", "graduation", "back to school"],
    "thanksgiving": ["感恩节", "thanksgiving", "friendsgiving"],
    "easter": ["复活节", "easter"],
    "other_seasonal": ["节日", "犹太", "斋月", "情人节", "母亲节", "父亲节"],
}

CARRIERS = {
    "wood_craft": ["木质", "原木", "木制", "wood"],
    "tableware_display": ["餐盘", "杯", "桌旗", "桌布", "蛋糕架", "蛋糕桌", "餐垫", "托盘", "table", "plate", "cup", "cake stand"],
    "wearable_accessory": ["头巾", "发带", "手链", "胸针", "眼镜", "围兜", "帽", "丝巾", "bandana", "bracelet", "sunglasses"],
    "hanging_decor": ["挂件", "花环", "门挂", "蝴蝶结", "拉旗", "窗帘", "garland", "banner", "bow"],
    "sticker_sign": ["墙贴", "贴纸", "标志", "字母", "数字", "sticker", "sign", "letter"],
    "tool_cleaning": ["清洁", "工具", "刷", "百叶窗", "剃须刀", "cleaner", "brush", "tool"],
    "outdoor_pool": ["游泳圈", "泳池", "花园", "露营", "pool", "swimming", "garden", "camping"],
    "pet_animal": ["宠物", "鸡", "狗", "猫", "pet", "chicken", "dog", "cat"],
    "sensory_health": ["感官", "护理", "牙线", "医疗", "sensory", "dental", "medical"],
}


def load(path: Path) -> tuple[list[dict], dict]:
    outer = json.loads(path.read_text(encoding="utf-8"))
    snapshots = json.loads(gzip.decompress(base64.b64decode(outer["gzipSnapshot"])))
    schema = next(x["schema"] for x in snapshots if x["schema"]["data"]["table"]["meta"]["id"] == "tblFqoj2aR4uXtYR")
    options = {}
    for field in schema["data"]["table"]["fieldMap"].values():
        for option in (field.get("property") or {}).get("options", []) or []:
            options[option.get("id")] = option.get("name")

    def value(cell):
        if not cell:
            return ""
        raw = cell.get("value") if isinstance(cell, dict) else cell
        if raw is None or isinstance(raw, bool):
            return raw if raw is not None else ""
        if isinstance(raw, (int, float)):
            if raw > 10**11:
                return datetime.fromtimestamp(raw / 1000, timezone.utc).date().isoformat()
            return raw
        if isinstance(raw, str):
            return options.get(raw, raw)
        if isinstance(raw, list):
            result = []
            for item in raw:
                if isinstance(item, str):
                    result.append(str(options.get(item, item)))
                elif isinstance(item, dict):
                    result.append(str(item.get("text") or item.get("name") or item.get("link") or ""))
                else:
                    result.append(str(item))
            return "; ".join(result)
        if isinstance(raw, dict) and "users" in raw:
            return "; ".join(user.get("name", "") for user in raw["users"])
        return str(raw)

    rows = []
    for record_id, record in schema["data"]["recordMap"].items():
        raw_number = str(value(record.get(FIELDS["number"]))).replace(",", "")
        match = re.fullmatch(r"\s*(\d+)\s*", raw_number)
        if not match:
            continue
        number = int(match.group())
        if 1 <= number <= 923:
            row = {name: value(record.get(field_id)) for name, field_id in FIELDS.items()}
            row.update(number=number, record_id=record_id)
            rows.append(row)
    rows.sort(key=lambda row: row["number"])
    return rows, schema


def percent(part: int, total: int) -> float:
    return round(part / total * 100, 1) if total else 0.0


def classify(rows: list[dict], rules: dict[str, list[str]]) -> Counter:
    result = Counter()
    for row in rows:
        text = " ".join(str(row.get(key, "")) for key in ("product", "keyword", "feature", "method")).lower()
        matched = False
        for label, terms in rules.items():
            if any(term.lower() in text for term in terms):
                result[label] += 1
                matched = True
        if not matched:
            result["other"] += 1
    return result


def cohort(rows: list[dict], start: int, end: int) -> dict:
    items = [row for row in rows if start <= row["number"] <= end]
    total = len(items)
    return {
        "range": [start, end],
        "count": total,
        "date_range": [min((str(x["created"]) for x in items if x["created"]), default=""), max((str(x["created"]) for x in items if x["created"]), default="")],
        "purchased": sum(x["purchased"] is True for x in items),
        "listed": sum(x["listed"] is True for x in items),
        "asin": sum(bool(x["asin"]) for x in items),
        "purchase_rate": percent(sum(x["purchased"] is True for x in items), total),
        "listing_rate": percent(sum(x["listed"] is True for x in items), total),
        "sites": Counter(site.strip() for x in items for site in str(x["site"]).replace("；", ";").split(";") if site.strip()).most_common(),
        "developers": Counter(str(x["developer"]) for x in items if x["developer"]).most_common(),
        "themes": classify(items, THEMES).most_common(),
        "carriers": classify(items, CARRIERS).most_common(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows, schema = load(args.input)
    numbers = Counter(row["number"] for row in rows)
    result = {
        "table": "新品开发总表",
        "records": len(rows),
        "unique_numbers": len(numbers),
        "duplicate_numbers": {str(k): v for k, v in numbers.items() if v > 1},
        "missing_numbers": sorted(set(range(1, 924)) - set(numbers)),
        "cohorts": {
            "early": cohort(rows, 1, 523),
            "recent400": cohort(rows, 524, 923),
            "latest200": cohort(rows, 724, 923),
        },
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"records={result['records']} unique={result['unique_numbers']}")
        for name, data in result["cohorts"].items():
            print(name, json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
