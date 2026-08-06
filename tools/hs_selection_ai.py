#!/usr/bin/env python3
"""黑伞选品 AI 本地工作流。

只使用 Python 标准库。输入候选 CSV，输出校验结果、Gate 就绪度、报告骨架和索引。
默认不覆盖任何已有文件。
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable


REQUIRED_HEADERS = {
    "candidate_id", "analysis_date", "analyst", "status", "source_type",
    "marketplace", "target_asin", "product_title", "currency",
    "current_price", "review_count", "core_keywords",
}

ENUMS = {
    "marketplace": {"US", "UK", "CA", "DE", "FR"},
    "currency": {"USD", "GBP", "CAD", "EUR"},
    "status": {
        "new", "coarse_screening", "coarse_passed", "fine_screening",
        "wait_supplier", "wait_ip_check", "wait_profit_check", "wait_review",
        "approved", "paused", "rejected", "archived",
    },
}

NUMERIC_FIELDS = {
    "current_price", "review_count", "rating", "bsr",
    "estimated_monthly_sales", "variant_count", "unit_cost", "moq",
    "package_weight", "first_leg_cost", "fba_fee", "referral_fee",
    "ad_cost_estimate", "return_loss_reserve", "target_price", "target_margin",
}

FIELD_LABELS = {
    "candidate_id": "候选品编号", "analysis_date": "分析日期", "analyst": "分析人",
    "status": "状态", "source_type": "机会来源", "marketplace": "站点",
    "target_asin": "候选 ASIN", "product_url": "商品链接",
    "product_title": "商品标题", "category_root": "一级类目",
    "currency": "币种", "current_price": "当前售价", "review_count": "评论数",
    "core_keywords": "核心词", "selected_market_keyword": "最终市场关键词",
    "existing_sku_match": "已有 SKU 查重", "in_progress_match": "在途项目查重",
    "patent_risk": "专利风险", "trademark_risk": "商标风险",
    "copyright_risk": "版权风险", "compliance_risk": "合规风险",
    "restricted_category_risk": "限制类目风险", "risk_result": "风险线结论",
    "capacity_evidence": "市场容量证据", "competition_evidence": "竞争证据",
    "similar_product_rule": "类似品口径", "negative_review_themes": "差评主题",
    "user_scenarios": "用户场景", "unmet_needs": "未满足需求",
    "differentiation_plan": "差异化方案", "differentiation_evidence": "差异化证据",
    "supplier_links": "供应商链接", "unit_cost": "采购成本", "cost_currency": "成本币种",
    "moq": "MOQ", "package_size": "包装尺寸", "package_weight": "包装重量",
    "first_leg_cost": "头程", "fba_fee": "FBA 费", "referral_fee": "平台佣金",
    "ad_cost_estimate": "广告成本", "return_loss_reserve": "退货预留",
    "target_price": "目标售价", "target_margin": "目标利润率",
    "owner": "负责人", "deadline": "截止日期", "final_decision": "最终决策",
    "decision_reason": "决策原因", "next_action": "下一步动作",
}

# 某 Gate 的字段全部满足，才表示“具备进入该 Gate 评审的最小数据包”。
GATE_FIELDS = {
    "G0": ["candidate_id", "analysis_date", "analyst", "marketplace", "target_asin", "source_type", "core_keywords"],
    "G1": ["existing_sku_match", "in_progress_match", "patent_risk", "trademark_risk", "compliance_risk"],
    "G2": ["selected_market_keyword", "capacity_evidence", "competition_evidence", "similar_product_rule"],
    "G3": ["negative_review_themes", "user_scenarios", "unmet_needs", "differentiation_plan", "differentiation_evidence"],
    "G4": ["supplier_links", "unit_cost", "cost_currency", "moq", "package_size", "package_weight", "first_leg_cost", "fba_fee", "referral_fee", "ad_cost_estimate", "return_loss_reserve", "target_price", "target_margin"],
    "G5": ["risk_result", "final_decision", "decision_reason", "owner", "deadline", "next_action"],
}

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
ID_RE = re.compile(r"^HS-\d{8}-\d{3,}$")


@dataclass
class Candidate:
    row_number: int
    data: dict[str, str]

    def get(self, key: str) -> str:
        return (self.data.get(key) or "").strip()

    @property
    def candidate_id(self) -> str:
        return self.get("candidate_id") or f"ROW-{self.row_number}"

    @property
    def asin(self) -> str:
        return self.get("target_asin") or "NOASIN"

    def missing(self, fields: Iterable[str]) -> list[str]:
        return [field for field in fields if not self.get(field)]

    def gate_status(self) -> list[tuple[str, str, list[str]]]:
        result = []
        blocked = False
        for gate, fields in GATE_FIELDS.items():
            missing = self.missing(fields)
            if blocked:
                state = "未到达"
            elif missing:
                state = "阻塞"
                blocked = True
            else:
                state = "就绪"
            result.append((gate, state, missing))
        return result

    def current_gate(self) -> str:
        for gate, state, _ in self.gate_status():
            if state == "阻塞":
                return gate
        return "G5"


def read_csv(path: Path) -> tuple[list[str], list[Candidate]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        rows = [Candidate(i, {k: (v or "") for k, v in row.items() if k}) for i, row in enumerate(reader, 2)]
    return headers, rows


def validate(headers: list[str], rows: list[Candidate]) -> tuple[list[str], dict[str, list[str]]]:
    global_errors = []
    missing_headers = sorted(REQUIRED_HEADERS - set(headers))
    if missing_headers:
        global_errors.append("缺少列: " + ", ".join(missing_headers))
    if not rows:
        global_errors.append("CSV 没有候选数据")

    ids = Counter(row.get("candidate_id") for row in rows if row.get("candidate_id"))
    duplicate_ids = {key for key, count in ids.items() if count > 1}
    errors: dict[str, list[str]] = {}
    for row in rows:
        found = []
        missing = row.missing(REQUIRED_HEADERS)
        if missing:
            found.append("必填值缺失: " + ", ".join(sorted(missing)))
        if row.get("candidate_id") in duplicate_ids:
            found.append("candidate_id 重复")
        if row.get("candidate_id") and not ID_RE.fullmatch(row.get("candidate_id")):
            found.append("candidate_id 格式应为 HS-YYYYMMDD-NNN")
        if row.get("target_asin") and not ASIN_RE.fullmatch(row.get("target_asin")):
            found.append("target_asin 应为 10 位大写字母或数字")
        if row.get("analysis_date"):
            try:
                date.fromisoformat(row.get("analysis_date"))
            except ValueError:
                found.append("analysis_date 应为 YYYY-MM-DD")
        for field, choices in ENUMS.items():
            if row.get(field) and row.get(field) not in choices:
                found.append(f"{field} 非法值: {row.get(field)}")
        for field in NUMERIC_FIELDS:
            if row.get(field):
                try:
                    float(row.get(field))
                except ValueError:
                    found.append(f"{field} 应为数字")
        if found:
            errors[row.candidate_id] = found
    return global_errors, errors


def label(field: str) -> str:
    return FIELD_LABELS.get(field, field)


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def report_markdown(row: Candidate) -> str:
    gate_rows = []
    all_missing = []
    for gate, state, missing in row.gate_status():
        all_missing.extend(missing)
        detail = "、".join(label(x) for x in missing) if missing else "—"
        gate_rows.append(f"| {gate} | {state} | {detail} |")
    basics = [
        ("候选编号", row.candidate_id), ("ASIN", row.asin), ("站点", row.get("marketplace")),
        ("商品", row.get("product_title")), ("售价", f"{row.get('currency')} {row.get('current_price')}".strip()),
        ("评论数 / 评分", f"{row.get('review_count')} / {row.get('rating')}".strip(" /")),
        ("核心词", row.get("core_keywords")), ("来源", row.get("source_type")),
    ]
    basic_rows = "\n".join(f"| {k} | {v or '缺失'} |" for k, v in basics)
    missing_lines = "\n".join(f"- [ ] {label(x)} (`{x}`)" for x in dict.fromkeys(all_missing)) or "- 无"
    return f'''---
title: {yaml_quote(row.candidate_id + " " + row.asin + " 候选品分析")}
created: {yaml_quote(row.get("analysis_date") or date.today().isoformat())}
updated: {yaml_quote(date.today().isoformat())}
status: seedling
candidate_id: {yaml_quote(row.candidate_id)}
gate: {yaml_quote(row.current_gate())}
evidence_status: missing
owner: {yaml_quote(row.get("owner") or row.get("analyst"))}
decision: {yaml_quote(row.get("final_decision") or "补数据后再判断")}
marketplace: {yaml_quote(row.get("marketplace"))}
asin: {yaml_quote(row.asin)}
tags: [选品AI, 候选品, {row.get("marketplace") or "待确认"}]
---

# {row.candidate_id} {row.asin} 候选品分析

> 自动生成的决策骨架。事实、AI 推断与人工确认必须分开记录；本页不会被脚本默认覆盖。

## 我的判断

**补数据后再判断。** 当前数据包阻塞在 **{row.current_gate()}**，未满足后续 Gate 放行条件。

## 基础信息

| 字段 | 内容 |
|---|---|
{basic_rows}

商品链接：{row.get("product_url") or "缺失"}

## Gate 就绪度

| Gate | 状态 | 阻塞字段 |
|---|---|---|
{chr(10).join(gate_rows)}

> “就绪”只表示最小字段齐全，不代表已经人工批准通过。

## 证据与分析

### G1 硬筛、查重与风险预警

- 事实：待补
- AI 推断：待补
- 人工结论：待补

### G2 市场与竞争

- 最终市场关键词：{row.get("selected_market_keyword") or "待确认"}
- 容量证据：待补
- 竞争证据：待补

### G3 用户需求与差异化

- Review / QA 痛点：待补
- 差异化方案：待补
- 样品验证点：待补

### G4 供应链与单位经济

- 供应商：{row.get("supplier_links") or "待补"}
- 采购成本：{(row.get("cost_currency") + " " + row.get("unit_cost")).strip() or "待补"}
- MOQ：{row.get("moq") or "待补"}
- 包装尺寸 / 重量：{row.get("package_size") or "待补"} / {row.get("package_weight") or "待补"}
- 贡献利润与压力测试：待补

### 风险线 R

- 专利 / 商标 / 版权：待人工检索留档
- 合规 / 限制类目：待人工复核

## 缺失数据与人工待办

{missing_lines}

## 决策记录

| 日期 | Gate | 结论 | 证据等级 | 决策人 | 下一步 |
|---|---|---|---|---|---|
| {date.today().isoformat()} | {row.current_gate()} | 补数据后再判断 | 待确认 | {row.get("analyst") or "待定"} | 补齐本 Gate 阻塞字段 |

## 备注

{row.get("notes") or "无"}

---

本报告由 AI 工作流基于当前输入数据生成，用于辅助选品判断；市场、供应链、利润与风险结论须人工复核。
'''


def write_text(path: Path, content: str, overwrite: bool = False) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        return "skipped"
    path.write_text(content, encoding="utf-8", newline="\n")
    return "written"


def missing_report(rows: list[Candidate]) -> str:
    lines = [
        "---", 'title: "黑伞选品 AI 缺失字段报告"', f"updated: {date.today().isoformat()}",
        "tags: [选品AI, 数据完整性]", "---", "", "# 缺失字段报告", "",
        "> 自动生成。缺失项按统一 Gate 排列；它说明数据阻塞，不代表业务结论。", "",
        "| 候选编号 | 当前阻塞 Gate | 该 Gate 缺失数 | 缺失字段 |", "|---|---|---:|---|",
    ]
    for row in rows:
        current = next((x for x in row.gate_status() if x[1] == "阻塞"), ("G5", "就绪", []))
        fields = "、".join(label(x) for x in current[2]) or "无"
        lines.append(f"| {row.candidate_id} | {current[0]} | {len(current[2])} | {fields} |")
    lines.extend(["", "## 全 Gate 明细", ""])
    for row in rows:
        lines.append(f"### {row.candidate_id} / {row.asin}")
        for gate, state, missing in row.gate_status():
            details = "、".join(f"{label(x)} (`{x}`)" for x in missing) or "无"
            lines.append(f"- **{gate} · {state}**：{details}")
        lines.append("")
    return "\n".join(lines) + "\n"


def index_markdown(rows: list[Candidate]) -> str:
    status_counts = Counter(row.get("status") or "missing" for row in rows)
    lines = [
        "---", 'title: "黑伞选品 AI 候选品索引"', f"updated: {date.today().isoformat()}",
        "tags: [选品AI, 候选品]", "---", "", "# 候选品索引", "",
        f"> 共 {len(rows)} 个候选。状态：" + "；".join(f"{k} {v}" for k, v in sorted(status_counts.items())), "",
        "| candidate_id | ASIN | 标题 | 站点 | 业务状态 | 当前阻塞 Gate | 报告 |", "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        filename = f"{row.candidate_id}-{row.asin}.md"
        title = row.get("product_title").replace("|", "\\|")
        lines.append(f"| {row.candidate_id} | `{row.asin}` | {title} | {row.get('marketplace')} | {row.get('status')} | {row.current_gate()} | [[{filename[:-3]}|查看]] |")
    lines.extend(["", "- [[_missing_fields_report|查看缺失字段报告]]", ""])
    return "\n".join(lines)


def print_validation(path: Path, headers: list[str], rows: list[Candidate]) -> int:
    global_errors, row_errors = validate(headers, rows)
    print(f"输入: {path}")
    print(f"候选数: {len(rows)}")
    for error in global_errors:
        print(f"[ERROR] {error}")
    for row in rows:
        issues = row_errors.get(row.candidate_id, [])
        state = "FAIL" if issues else "OK"
        print(f"[{state}] {row.candidate_id} / {row.asin} / 阻塞于 {row.current_gate()}")
        for issue in issues:
            print(f"  - {issue}")
    return 1 if global_errors or row_errors else 0


def generate(rows: list[Candidate], output: Path, overwrite: bool) -> tuple[int, int]:
    written = skipped = 0
    for row in rows:
        target = output / f"{row.candidate_id}-{row.asin}.md"
        result = write_text(target, report_markdown(row), overwrite)
        written += result == "written"
        skipped += result == "skipped"
    write_text(output / "_missing_fields_report.md", missing_report(rows), True)
    write_text(output / "_index.md", index_markdown(rows), True)
    return written, skipped


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="黑伞选品 AI CSV → Gate 检查与 Markdown 报告")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "generate", "run"):
        command = sub.add_parser(name)
        command.add_argument("--input", required=True, type=Path)
        if name != "validate":
            command.add_argument("--output", required=True, type=Path)
            command.add_argument("--overwrite", action="store_true", help="覆盖已有单品报告（谨慎使用）")
    index = sub.add_parser("index")
    index.add_argument("--input", required=True, type=Path)
    index.add_argument("--output", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.exists():
        print(f"输入文件不存在: {args.input}", file=sys.stderr)
        return 2
    headers, rows = read_csv(args.input)
    if args.command == "validate":
        return print_validation(args.input, headers, rows)
    if args.command == "index":
        args.output.mkdir(parents=True, exist_ok=True)
        write_text(args.output / "_index.md", index_markdown(rows), True)
        write_text(args.output / "_missing_fields_report.md", missing_report(rows), True)
        print(f"已更新索引和缺失字段报告: {args.output}")
        return 0

    validation_code = print_validation(args.input, headers, rows)
    if validation_code and args.command == "run":
        print("校验失败，run 已停止生成。修正错误后重试；generate 可用于生成待补数据骨架。")
        return validation_code
    written, skipped = generate(rows, args.output, args.overwrite)
    print(f"已生成 {written} 个报告；跳过 {skipped} 个已有报告；已刷新索引与缺失字段报告。")
    return validation_code if args.command == "generate" else 0


if __name__ == "__main__":
    raise SystemExit(main())
