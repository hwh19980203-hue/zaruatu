from __future__ import annotations

from collections import Counter
from html import unescape
from pathlib import Path
import json
import re

import nbformat as nbf
import pandas as pd


OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
DATA = OUT / "data"


def has_any(text: str, words: list[str]) -> bool:
    return any(word in text for word in words)


def extract_pack_count(text: str) -> int | None:
    patterns = [
        r"\b(\d{1,4})\s*(?:pcs|pieces|pack|count|sets?|rolls?|pairs?)\b",
        r"\b(?:pack|set)\s+of\s+(\d{1,4})\b",
    ]
    values: list[int] = []
    for pattern in patterns:
        values.extend(int(v) for v in re.findall(pattern, text, flags=re.I))
    return max(values) if values else None


def classify_carrier(text: str) -> str:
    rules = [
        ("派对餐桌/食品接触", ["cup", "plate", "napkin", "straw", "charcuterie", "tableware", "utensil", "coffee"]),
        ("课堂/办公组织", ["classroom", "pencil", "folder", "calendar", "badge", "lanyard", "privacy", "card holder", "office"]),
        ("派对装饰/陈列", ["party", "wedding", "banner", "tablecloth", "runner", "decor", "centerpiece", "balloon", "garland"]),
        ("礼品/分享小物", ["favor", "gift", "token", "figurine", "keychain", "pin", "mirror"]),
        ("收纳/容器", ["storage", "organizer", "container", "jar", "box", "pouch", "zipper bag", "bag"]),
        ("手工/DIY", ["craft", "diy", "bead", "stencil", "wire", "ribbon", "flower"]),
        ("穿戴/美妆", ["headband", "wristband", "scrunch", "bralette", "sleeve", "gaiter", "makeup"]),
        ("工具/五金/电子", ["lock", "buzzer", "flashlight", "syringe", "holder", "pump", "light"]),
    ]
    for label, words in rules:
        if has_any(text, words):
            return label
    return "其他长尾载体"


scan = json.loads((DATA / "brand_scan_202607.json").read_text(encoding="utf-8"))
rows: list[dict] = []
for record in scan["rows"]:
    if record.get("code") != "OK" or not isinstance(record.get("first"), dict):
        continue
    item = record["first"]
    title = unescape(str(item.get("title") or ""))
    lower = title.lower()
    pack_count = extract_pack_count(lower)
    rows.append(
        {
            "brand": record["brand"],
            "asin": item.get("asin"),
            "title": title,
            "price": item.get("price"),
            "rating": item.get("rating"),
            "listing_records": record.get("total"),
            "carrier_cluster": classify_carrier(lower),
            "explicit_pack_quantity": pack_count is not None,
            "pack_count": pack_count,
            "theme_or_occasion": has_any(lower, ["party", "wedding", "birthday", "christmas", "halloween", "thanksgiving", "easter", "patriotic", "4th of july", "baby shower", "graduation", "valentine"]),
            "institutional_problem": has_any(lower, ["classroom", "school", "teacher", "office", "organization", "privacy", "display", "holder"]),
            "micro_community": has_any(lower, ["jesus", "religious", "faith", "baptism", "church", "team", "nurse", "teacher gift"]),
            "food_contact_flag": has_any(lower, ["cup", "plate", "straw", "charcuterie", "food", "drink", "baking", "coffee"]),
            "child_or_toy_flag": has_any(lower, ["kid", "child", "baby", "toddler", "toy", "school"]),
            "electrical_or_battery_flag": has_any(lower, ["electric", "battery", "led", "buzzer", "flashlight", "pump", "light up"]),
            "sizing_or_skin_contact_flag": has_any(lower, ["bralette", "sleeve", "gaiter", "headband", "wristband", "makeup", "wearable"]),
        }
    )

samples = pd.DataFrame(rows)
samples.to_csv(DATA / "phase2_title_coding.csv", index=False, encoding="utf-8-sig")

cluster_mix = (
    samples.groupby("carrier_cluster", dropna=False)
    .agg(samples=("brand", "size"), median_price=("price", "median"), explicit_pack_share=("explicit_pack_quantity", "mean"), target_price_share=("price", lambda s: s.between(15.90, 29.90).mean()))
    .reset_index()
    .sort_values(["samples", "carrier_cluster"], ascending=[False, True])
)
cluster_mix.to_csv(DATA / "phase2_cluster_mix.csv", index=False, encoding="utf-8-sig")

flag_defs = {
    "明确件数/套装": "explicit_pack_quantity",
    "节日/场景主题": "theme_or_occasion",
    "机构问题解决": "institutional_problem",
    "微社群主题": "micro_community",
    "食品接触风险": "food_contact_flag",
    "儿童/玩具风险": "child_or_toy_flag",
    "电子/电池风险": "electrical_or_battery_flag",
    "尺码/皮肤接触风险": "sizing_or_skin_contact_flag",
}
flag_mix = pd.DataFrame(
    [
        {"structure_or_risk": label, "samples": int(samples[col].sum()), "share": float(samples[col].mean())}
        for label, col in flag_defs.items()
    ]
).sort_values(["samples", "structure_or_risk"], ascending=[False, True])
flag_mix.to_csv(DATA / "phase2_structure_risk_mix.csv", index=False, encoding="utf-8-sig")

pack_counts = samples["pack_count"].dropna().astype(int)
pack_bands = pd.cut(pack_counts, bins=[0, 9, 24, 49, 99, 10000], labels=["1–9", "10–24", "25–49", "50–99", "100+"])
pack_distribution = pack_bands.value_counts(sort=False).rename_axis("pack_band").reset_index(name="samples")
pack_distribution.to_csv(DATA / "phase2_pack_distribution.csv", index=False, encoding="utf-8-sig")

store_matrix = pd.DataFrame(
    [
        {
            "priority": 1, "brand": "Whaline", "observed_product_structure": "餐桌/派对载体 × 50/60/80/100/200件 × 节日/婚礼/色系主题", "selection_logic": "先固定杯、餐巾、桌布等载体，再批量迁移图案和场景", "worth_learning": "主题—载体矩阵、配套陈列、同主题邻近载体扩展", "avoid": "食品接触合规、一次性塑料政策、强季节库存、图案版权", "our_use": "只借鉴非食品接触的桌旗、桌卡、展示和纸质装饰", "evidence_grade": "B：本地10价样本+3 ASIN+官网类目页"},
        {
            "priority": 1, "brand": "TecUnite", "observed_product_structure": "课堂/办公任务 × 工具或耗材 × 批量件数", "selection_logic": "围绕教师和机构的明确任务组织产品，而非围绕单一材质", "worth_learning": "问题定义清晰、机构买家、轻小耗材、组合式套装", "avoid": "低价同质化、儿童用品边界、尖锐/化学/实验用途", "our_use": "优先课堂展示、组织、隐私和桌面管理类非电子产品", "evidence_grade": "B-：本地10价样本+3代表 ASIN+公开采购记录"},
        {
            "priority": 2, "brand": "Jetec", "observed_product_structure": "通用小件 × 颜色/尺寸 × 20/24/32等数量梯度 × 多场景", "selection_logic": "用高件数和用途覆盖把普通载体变成可搜索的解决方案", "worth_learning": "件数梯度、尺寸梯度、颜色分组、场景关键词复用", "avoid": "无边界跨类目、低客单价格战、材质/拉链质量投诉", "our_use": "只筛组织、标签、展示、办公等全年小件，不复制全目录", "evidence_grade": "B：本地10价样本+3 ASIN+公开32件收纳袋页"},
        {
            "priority": 2, "brand": "SATINIOR", "observed_product_structure": "容器/穿戴配件 × 件数/尺寸/颜色梯度", "selection_logic": "同一通用结构快速复制规格，覆盖搜索中的数量和尺寸表达", "worth_learning": "规格梯度和变体命名纪律", "avoid": "服饰尺码退货、皮肤接触、容器材质声明、过度商品化", "our_use": "借鉴规格树，不优先服饰和皮肤接触品", "evidence_grade": "C+：本地10价样本+3代表 ASIN+公开单品页"},
        {
            "priority": 2, "brand": "Honoson", "observed_product_structure": "课堂/B2B/活动小件 × 批量装 × 跨用途", "selection_logic": "抓取教师、活动组织者、办公室等可批量采购人群", "worth_learning": "B2B人群定位、批量价值、全年与季节混合", "avoid": "电子蜂鸣器、手电等认证和售后；目录过宽", "our_use": "先做非电子证件、标签、桌卡、隐私隔板和组织件", "evidence_grade": "B-：本地10价样本+3代表 ASIN+公开蜂鸣器页"},
        {
            "priority": 3, "brand": "Bememo", "observed_product_structure": "信仰/团队微社群 × 25/50/100分享装 × 色系变体", "selection_logic": "窄人群强情绪价值，利用派对分享和礼赠放大件数", "worth_learning": "微社群聚焦、分享装、情绪用途和活动节点", "avoid": "人物造型版权/外观、宗教敏感、短语商标、热度衰退", "our_use": "只观察需求机制，不复制人物造型、短语和视觉表达", "evidence_grade": "B：本地10价样本+3 ASIN+公开25件商品页"},
    ]
)
store_matrix.to_csv(DATA / "竞品产品结构学习矩阵.csv", index=False, encoding="utf-8-sig")

candidate_queue = pd.DataFrame(
    [
        {"priority": 1, "direction": "课堂展示与组织套装", "example_carriers": "磁性公告栏边条、桌卡/名牌夹、隐私隔板配件、分组收纳", "borrowed_mechanism": "明确任务 × 机构买家 × 件数梯度", "why_fit": "轻小/可平铺、非电子、全年基础需求并带返校旺季", "avoid_first": "儿童安全表述、尖锐小件、受保护教学图案和短语", "next_gate": "前48父ASIN去重；24个月词趋势；包装尺寸/FBA；学校采购复购证据"},
        {"priority": 2, "direction": "非食品接触主题桌面配件", "example_carriers": "桌旗卷、桌卡、座位牌、纸质中心装饰、展示配件", "borrowed_mechanism": "稳定载体 × 主题迁移 × 邻近配套", "why_fit": "可跨婚礼、圣诞、爱国、西部、海岸等主题复用", "avoid_first": "杯盘吸管等食品接触；授权角色；强季节单主题压货", "next_gate": "主题词24个月稳定性；同载体跨主题销量；图案IP；残货换主题能力"},
        {"priority": 3, "direction": "全年B2B标识与整理小件", "example_carriers": "证件/挂绳配件、标签、桌面展示五金、小型分类袋", "borrowed_mechanism": "通用小件 × 件数/尺寸/颜色梯度 × 多场景", "why_fit": "小体积可抬客单，减少单一节日依赖", "avoid_first": "纯价格战、低质五金/拉链、儿童与医疗场景暗示", "next_gate": "单位件成本和缺件投诉；B2B关键词；复购；$15.90–29.90利润模型"},
        {"priority": 4, "direction": "微社群分享礼物", "example_carriers": "鼓励卡、无人物通用代币、活动分享小物", "borrowed_mechanism": "窄人群 × 情绪用途 × 分享装", "why_fit": "搜索意图集中，件数能形成活动采购理由", "avoid_first": "具体人物/表情/文案复制，宗教和文化敏感", "next_gate": "短语商标+版权/外观初筛；趋势寿命；非侵权差异化概念"},
    ]
)
candidate_queue.to_csv(DATA / "phase2_candidate_queue.csv", index=False, encoding="utf-8-sig")

summary = {
    "generated_at": "2026-08-04",
    "sample_n": int(len(samples)),
    "explicit_pack_quantity_share": float(samples["explicit_pack_quantity"].mean()),
    "theme_or_occasion_share": float(samples["theme_or_occasion"].mean()),
    "institutional_problem_share": float(samples["institutional_problem"].mean()),
    "target_price_share": float(samples["price"].between(15.90, 29.90).mean()),
    "risk_any_share": float(samples[["food_contact_flag", "child_or_toy_flag", "electrical_or_battery_flag", "sizing_or_skin_contact_flag"]].any(axis=1).mean()),
    "pack_count_median_when_explicit": float(pack_counts.median()) if len(pack_counts) else None,
    "scope_note": "One discovery listing per successful brand; supports pattern discovery, not store assortment share or sales conclusions.",
}
(DATA / "phase2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

report = f"""# 竞品店铺产品结构研究（二阶段）

## 直接结论

这批竞品最值得系统学习的不是具体 SKU，而是四种扩品机制：**主题迁移、件数/尺寸梯度、问题解决型套装、微社群分享装**。在 85 个成功品牌发现样本中，{summary['explicit_pack_quantity_share']:.1%} 的标题明确写出件数或套装数量，{summary['theme_or_occasion_share']:.1%} 带有节日或活动场景；这说明“为什么一次要买很多件”和“在哪个场景使用”是这批店铺最常用的商品价值表达。

建议继续优先研究：**课堂展示与组织套装、非食品接触主题桌面配件、全年 B2B 标识与整理小件**。Faith/微社群礼物只保留观察，不复制人物造型、短语或视觉表达。

## 可以借鉴的产品结构

1. **固定载体，迁移主题。** Whaline 的杯具、餐巾、桌面用品可迁移到婚礼、季节、色系和人群；我方只借鉴到非食品接触载体。
2. **固定结构，做规格树。** Jetec 与 SATINIOR 用件数、尺寸、颜色形成连续规格；这比随机上新更容易复用供应链和详情页逻辑。
3. **先定义任务，再组织套装。** TecUnite 与 Honoson 围绕课堂展示、组织、隐私、答题、证件等任务选品，采购理由比“某种材质小物”清楚。
4. **窄人群配分享数量。** Bememo 让微社群情绪价值与 25/50/100 件活动分享结合；机制可学，造型和文案不可抄。

## 应避免的结构

- **无边界铺货：** 跨太多类目会把供应链、内容、广告和售后复杂度同时放大。
- **低客单纯件数竞争：** 件数只是价值表达，不足以抵抗同质化；必须有任务、主题或质量差异。
- **先碰合规重品：** 杯盘吸管等食品接触、儿童/玩具、电子/电池、服饰尺码和皮肤接触品，均应排在非电子轻小件之后。
- **把季节主题当长期需求：** 单节日图案容易形成残货；优先能换插卡、标签、色系或包装而复用主体的载体。
- **复制具体视觉：** 人物造型、宗教元素、短语、图案和独特外观必须独立做 IP 审查。

## 下一步 Gate

当前结论只够进入 G1 研究队列，不能进入采购或立项。每个方向进入 G2 前至少补齐：前 48 自然结果父 ASIN 去重、24 个月关键词趋势、销量/Review/BSR、包装尺寸与 FBA、供应链报价和 IP 初筛。

## 证据边界

定量结构来自 85 个品牌各 1 条发现样本；6 个重点店铺另有每店 10 个价格样本和 3 个代表商品。本报告可以判断“常见扩品语言与产品结构”，不能判断完整店铺类目占比、销量、利润或爆款率。
"""
(OUT / "阶段2_竞品产品结构研究.md").write_text(report, encoding="utf-8")

nb = nbf.v4.new_notebook()
nb["cells"] = [
    nbf.v4.new_markdown_cell("# 竞品店铺产品结构研究（二阶段）\n\n## tl;dr\n本 notebook 对 85 个成功品牌的单条发现样本做标题结构编码，并输出 6 店学习矩阵。结论仅用于 G1 研究排序。"),
    nbf.v4.new_markdown_cell("## Context & Methods\n\n### Key Assumptions\n- 单品牌单条发现样本不能代表完整店铺结构。\n- 标题关键词编码用于发现模式，不等价于人工类目审计。\n- 价格带按 Amazon US USD 15.90–29.90 观察。"),
    nbf.v4.new_code_cell("from pathlib import Path\nimport json\nimport pandas as pd\nDATA = Path(r'D:\\选品\\zaruatu\\outputs\\competitor_store_research_20260804\\data')\nsamples = pd.read_csv(DATA / 'phase2_title_coding.csv')\nclusters = pd.read_csv(DATA / 'phase2_cluster_mix.csv')\nflags = pd.read_csv(DATA / 'phase2_structure_risk_mix.csv')\nsummary = json.loads((DATA / 'phase2_summary.json').read_text(encoding='utf-8'))\nsummary"),
    nbf.v4.new_markdown_cell("## Data\n\n### 1. 样本与字段质量"),
    nbf.v4.new_code_cell("quality = {\n    'rows': len(samples),\n    'unique_brands': samples['brand'].nunique(),\n    'unique_asins': samples['asin'].nunique(),\n    'missing_title': int(samples['title'].isna().sum()),\n    'missing_price': int(samples['price'].isna().sum()),\n    'duplicate_asins': int(samples['asin'].duplicated().sum()),\n}\nquality"),
    nbf.v4.new_markdown_cell("## Results\n\n### 2. 载体结构"),
    nbf.v4.new_code_cell("clusters.round(3)"),
    nbf.v4.new_markdown_cell("### 3. 扩品机制与风险暴露"),
    nbf.v4.new_code_cell("flags.assign(share_pct=(flags['share']*100).round(1))[['structure_or_risk','samples','share_pct']]"),
    nbf.v4.new_markdown_cell("### 4. 重点店铺学习矩阵"),
    nbf.v4.new_code_cell("pd.read_csv(DATA / '竞品产品结构学习矩阵.csv')"),
    nbf.v4.new_markdown_cell("## Takeaways\n\n- 学习四种机制：主题迁移、规格树、问题解决型套装、微社群分享装。\n- 优先非电子、非食品接触、轻小或可平铺载体。\n- 所有方向停留在 G1；销量、利润、父 ASIN 去重和 IP 未补齐前不进入采购。"),
]
nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nb["metadata"]["language_info"] = {"name": "python", "version": "3"}
nb_path = OUT / "阶段2_竞品产品结构分析.ipynb"
nbf.write(nb, nb_path)

print(json.dumps({"summary": summary, "outputs": [str(DATA / "竞品产品结构学习矩阵.csv"), str(OUT / "阶段2_竞品产品结构研究.md"), str(nb_path)]}, ensure_ascii=False, indent=2))
