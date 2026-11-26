#!/usr/bin/env python3
"""Audit raw Keepa/SellerSprite exports for the EU summer parent-ASIN set.

The auditor is deliberately conservative: it inventories and reads raw files,
but never modifies them. Blank sales cells remain missing values, exact file
duplicates are blocked, and a report is marked ready only when every requested
parent has enough dated price and demand evidence for the next analysis step.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Sequence


ASIN_RE = re.compile(r"(?<![A-Z0-9])(B0[A-Z0-9]{8})(?![A-Z0-9])", re.I)
MONTH_RE = re.compile(r"(?<!\d)(20\d{2})\s*[-/.年]\s*(1[0-2]|0?[1-9])(?!\d)(?:\s*月)?")
SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xlsm", ".json"}

SIGNAL_ALIASES = {
    "date": ("date", "month", "time", "日期", "月份", "时间"),
    "price": ("price", "buy box", "buybox", "价格", "售价"),
    "rank": ("bsr", "sales rank", "salesrank", "排名", "类目排名"),
    "sales": ("sales", "units", "unit sales", "销量", "销售量", "子体销量"),
    "revenue": ("revenue", "sales amount", "销售额", "营业额"),
    "stock": ("stock", "availability", "out of stock", "库存", "断货", "可售"),
    "rating": ("rating", "评分", "星级"),
    "reviews": ("review", "reviews", "评论", "评价数"),
    "seller": ("seller", "merchant", "卖家", "店铺"),
    "variant": ("parent asin", "child asin", "variant", "variation", "父asin", "子asin", "父体", "子体", "变体"),
    "site": ("marketplace", "market", "site", "站点", "国家"),
    "currency": ("currency", "币种", "货币"),
}


@dataclass
class RequestRow:
    priority: str
    direction: str
    parent_asin: str
    site: str
    history_period: str
    minimum_months_raw: str

    @property
    def minimum_months(self) -> int:
        match = re.search(r"\d+", self.minimum_months_raw or "")
        return int(match.group()) if match else 1


@dataclass
class FileProfile:
    path: str
    sha256: str
    size: int
    sheets: int = 0
    rows: int = 0
    columns: int = 0
    asins: list[str] = field(default_factory=list)
    months: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    blank_sales_cells: int = 0
    parse_errors: list[str] = field(default_factory=list)


def normalize(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def extract_asins(values: Iterable[object]) -> set[str]:
    found: set[str] = set()
    for value in values:
        found.update(match.upper() for match in ASIN_RE.findall(normalize(value).upper()))
    return found


def extract_months(values: Iterable[object]) -> set[str]:
    found: set[str] = set()
    for value in values:
        if isinstance(value, (datetime, date)):
            found.add(f"{value.year:04d}-{value.month:02d}")
            continue
        for year, month in MONTH_RE.findall(normalize(value)):
            found.add(f"{int(year):04d}-{int(month):02d}")
    return found


def detect_signals(headers: Sequence[object]) -> set[str]:
    normalized = [normalize(value).casefold().replace("_", " ") for value in headers]
    return {
        signal
        for signal, aliases in SIGNAL_ALIASES.items()
        if any(alias.casefold() in header for alias in aliases for header in normalized)
    }


def choose_header_row(rows: Sequence[Sequence[object]]) -> int:
    best_index = 0
    best_score = (-1, -1)
    for index, row in enumerate(rows[:25]):
        signals = len(detect_signals(row))
        populated = sum(bool(normalize(cell)) for cell in row)
        score = (signals, populated)
        if score > best_score:
            best_index, best_score = index, score
    return best_index


def profile_rows(rows: Sequence[Sequence[object]]) -> dict:
    if not rows:
        return {"rows": 0, "columns": 0, "asins": set(), "months": set(), "signals": set(), "blank_sales_cells": 0}
    header_index = choose_header_row(rows)
    headers = list(rows[header_index])
    signals = detect_signals(headers)
    sales_columns = [
        index
        for index, header in enumerate(headers)
        if detect_signals([header]) & {"sales", "revenue"}
    ]
    blank_sales = 0
    for row in rows[header_index + 1 :]:
        if not any(normalize(cell) for cell in row):
            continue
        for index in sales_columns:
            if index >= len(row) or not normalize(row[index]):
                blank_sales += 1
    flat = [cell for row in rows for cell in row]
    return {
        "rows": max(0, len(rows) - header_index - 1),
        "columns": max((len(row) for row in rows), default=0),
        "asins": extract_asins(flat),
        "months": extract_months(flat),
        "signals": signals,
        "blank_sales_cells": blank_sales,
    }


def read_csv_rows(path: Path) -> list[list[str]]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                return [list(row) for row in csv.reader(handle)]
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"CSV encoding is not UTF-8/GB18030: {last_error}")


def flatten_json(value: object, keys: set[str], values: list[object]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            flatten_json(child, keys, values)
    elif isinstance(value, list):
        for child in value:
            flatten_json(child, keys, values)
    else:
        values.append(value)


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def profile_file(path: Path) -> FileProfile:
    profile = FileProfile(path=str(path), sha256=file_hash(path), size=path.stat().st_size)
    try:
        if path.suffix.lower() == ".csv":
            result = profile_rows(read_csv_rows(path))
            profile.sheets = 1
            merge_profile(profile, result)
        elif path.suffix.lower() in {".xlsx", ".xlsm"}:
            try:
                from openpyxl import load_workbook
            except ImportError as exc:  # pragma: no cover - environment dependent
                raise ValueError("openpyxl is required to read Excel exports") from exc
            workbook = load_workbook(path, read_only=True, data_only=True)
            profile.sheets = len(workbook.worksheets)
            for sheet in workbook.worksheets:
                rows = [list(row) for row in sheet.iter_rows(values_only=True)]
                merge_profile(profile, profile_rows(rows))
            workbook.close()
        elif path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            keys: set[str] = set()
            values: list[object] = []
            flatten_json(data, keys, values)
            profile.sheets = 1
            profile.rows = len(values)
            profile.columns = len(keys)
            profile.asins = sorted(extract_asins([*keys, *values, path.name]))
            profile.months = sorted(extract_months([*keys, *values]))
            profile.signals = sorted(detect_signals(keys))
        else:
            profile.parse_errors.append(f"unsupported suffix: {path.suffix}")
    except Exception as exc:  # keep one bad export visible in the audit
        profile.parse_errors.append(f"{type(exc).__name__}: {exc}")
    profile.asins = sorted(set(profile.asins) | extract_asins([path.name]))
    profile.months = sorted(set(profile.months))
    profile.signals = sorted(set(profile.signals))
    return profile


def merge_profile(profile: FileProfile, result: dict) -> None:
    profile.rows += result["rows"]
    profile.columns = max(profile.columns, result["columns"])
    profile.asins = sorted(set(profile.asins) | set(result["asins"]))
    profile.months = sorted(set(profile.months) | set(result["months"]))
    profile.signals = sorted(set(profile.signals) | set(result["signals"]))
    profile.blank_sales_cells += result["blank_sales_cells"]


def load_requests(path: Path) -> list[RequestRow]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    requests = [
        RequestRow(
            priority=row["priority"].strip(),
            direction=row["direction"].strip(),
            parent_asin=row["parent_asin"].strip().upper(),
            site=row["site"].strip().upper(),
            history_period=row["history_period"].strip(),
            minimum_months_raw=row["minimum_months"].strip(),
        )
        for row in rows
    ]
    duplicates = sorted(asin for asin, count in _counts(r.parent_asin for r in requests).items() if count > 1)
    if duplicates:
        raise ValueError(f"duplicate parent ASINs in request: {', '.join(duplicates)}")
    return requests


def _counts(values: Iterable[str]) -> dict[str, int]:
    result: dict[str, int] = defaultdict(int)
    for value in values:
        result[value] += 1
    return dict(result)


def audit(input_dir: Path, request_path: Path) -> dict:
    requests = load_requests(request_path)
    request_resolved = request_path.resolve()
    all_files = sorted(
        path
        for path in input_dir.rglob("*")
        if path.is_file()
        and path.name.lower() != "readme.md"
        and path.resolve() != request_resolved
    )
    unsupported = [str(path) for path in all_files if path.suffix.lower() not in SUPPORTED_SUFFIXES]
    source_files = [path for path in all_files if path.suffix.lower() in SUPPORTED_SUFFIXES]
    profiles = [profile_file(path) for path in source_files]

    hashes: dict[str, list[str]] = defaultdict(list)
    for profile in profiles:
        hashes[profile.sha256].append(profile.path)
    duplicate_groups = [paths for paths in hashes.values() if len(paths) > 1]
    parse_errors = [f"{profile.path}: {error}" for profile in profiles for error in profile.parse_errors]

    parent_results = []
    for request in requests:
        matched = [profile for profile in profiles if request.parent_asin in profile.asins]
        months = sorted({month for profile in matched for month in profile.months})
        signals = sorted({signal for profile in matched for signal in profile.signals})
        blank_sales = sum(profile.blank_sales_cells for profile in matched)
        demand_signal = bool({"sales", "rank"} & set(signals))
        price_signal = "price" in signals
        issues = []
        if not matched:
            issues.append("父体未在任何原始文件中出现")
        if matched and len(months) < request.minimum_months:
            issues.append(f"月份覆盖{len(months)}，低于要求{request.minimum_months}")
        if matched and not price_signal:
            issues.append("缺少价格字段")
        if matched and not demand_signal:
            issues.append("缺少销量或BSR字段")
        parent_results.append(
            {
                "priority": request.priority,
                "direction": request.direction,
                "parent_asin": request.parent_asin,
                "site": request.site,
                "files": [profile.path for profile in matched],
                "months": months,
                "month_count": len(months),
                "minimum_months": request.minimum_months,
                "signals": signals,
                "blank_sales_cells": blank_sales,
                "issues": issues,
                "ready": not issues,
            }
        )

    blockers = []
    if not source_files:
        blockers.append("没有Keepa/SellerSprite原始CSV、XLSX、XLSM或JSON文件")
    if unsupported:
        blockers.append(f"存在不支持的文件格式：{len(unsupported)}个")
    if duplicate_groups:
        blockers.append(f"存在内容完全相同的重复文件组：{len(duplicate_groups)}组")
    if parse_errors:
        blockers.append(f"存在无法解析的原始文件：{len(parse_errors)}个错误")
    unready = [row for row in parent_results if not row["ready"]]
    if unready:
        blockers.append(f"父体证据未就绪：{len(unready)}/{len(parent_results)}")

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input_dir": str(input_dir),
        "request_file": str(request_path),
        "source_file_count": len(source_files),
        "unsupported_files": unsupported,
        "duplicate_file_groups": duplicate_groups,
        "parse_errors": parse_errors,
        "file_profiles": [asdict(profile) for profile in profiles],
        "parent_results": parent_results,
        "ready_for_history_analysis": not blockers,
        "blockers": blockers,
        "manual_action": (
            "请将未经修改的Keepa/SellerSprite原始导出放入input_dir后重新运行"
            if not source_files
            else "请按blockers修复或重新导出缺失证据后重新运行"
        ) if blockers else "无需人工补数据，可进入历史分析",
        "evidence_boundary": "ready仅表示输入足以分析历史，不代表G2、采购或IP通过",
    }


def render_markdown(report: dict) -> str:
    status = "READY" if report["ready_for_history_analysis"] else "BLOCKED"
    lines = [
        "---",
        'title: "欧洲夏季父体历史原始数据自动审计"',
        "tags: [query, Keepa, SellerSprite, 数据质量, 自动审计]",
        f'updated: "{report["generated_at"]}"',
        f'status: "{status}"',
        "---",
        "",
        "# 欧洲夏季父体历史原始数据自动审计",
        "",
        f"**总体状态：{status}。** 原始文件{report['source_file_count']}个；父体{len(report['parent_results'])}个。",
        "",
    ]
    if report["blockers"]:
        lines.extend(["## 阻塞项", ""] + [f"- {item}" for item in report["blockers"]] + [""])
    lines.extend([
        "## 父体覆盖",
        "",
        "| 优先级 | 方向 | 父体ASIN | 文件数 | 月份数 | 最低要求 | 信号字段 | 空白销量单元格 | 状态 |",
        "|---|---|---|---:|---:|---:|---|---:|---|",
    ])
    for row in report["parent_results"]:
        state = "就绪" if row["ready"] else "阻塞：" + "；".join(row["issues"])
        lines.append(
            f"| {row['priority']} | {row['direction']} | {row['parent_asin']} | {len(row['files'])} | "
            f"{row['month_count']} | {row['minimum_months']} | {', '.join(row['signals']) or '无'} | "
            f"{row['blank_sales_cells']} | {state} |"
        )
    lines.extend([
        "",
        "## 数据质量说明",
        "",
        "- 内容完全相同的文件按SHA-256识别为重复，重复组会阻塞分析。",
        "- 空白销量/销售额只计为缺失，不转换成0。",
        "- `READY`只表示输入足以进入历史分析，不表示选品、利润、质量或IP Gate通过。",
        "",
        "## 需要人工执行",
        "",
        f"{report['manual_action']}。",
        "",
    ])
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--markdown-output", type=Path)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args(argv)
    report = audit(args.input_dir, args.request)
    markdown = render_markdown(report)
    if args.markdown_output:
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"status={'ready' if report['ready_for_history_analysis'] else 'blocked'} "
        f"files={report['source_file_count']} "
        f"parents_ready={sum(row['ready'] for row in report['parent_results'])}/{len(report['parent_results'])}",
        file=sys.stderr,
    )
    return 0 if report["ready_for_history_analysis"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
