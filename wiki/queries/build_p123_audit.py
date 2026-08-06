from __future__ import annotations

import calendar
import json
import re
from pathlib import Path

import nbformat as nbf
import pandas as pd
from nbclient import NotebookClient


ROOT = Path(r"D:\选品")
SOURCE_ROOT = Path(r"C:\Users\Q\Desktop\选品参考\选品竞品库")
OUT = ROOT / "zaruatu" / "wiki" / "queries"
CANDIDATES = next(OUT.glob("*US*ASIN*.csv"))

DETAIL_CSV = OUT / "2026-07-16-P1P2P3竞品数据质量明细.csv"
MONTHLY_CSV = OUT / "2026-07-16-P1P2P3竞品月度指标.csv"
REPORT_MD = OUT / "2026-07-16-教师感谢笔记本P1P2P3证据审查报告.md"
NOTEBOOK = OUT / "2026-07-16-P1P2P3竞品证据审查.ipynb"
ARTIFACT = OUT / "2026-07-16-教师感谢笔记本P1P2P3证据审查.artifact.json"


P1_STRICT = {
    "B0G8QMX51V", "B0FHP1DQN4", "B0CZ94664X", "B0FHP4FW4J",
    "B0GT7GFR6M", "B0GYNW639K", "B0GTSTS4VT", "B0GLF75ZG2",
}
P1_FORM_BOUNDARY = {"B0CM9W79ZX", "B0CTJ1MW3C"}
P1_WRONG_PRODUCT = {"B0CH38ZXXS"}
P1_COMBO = {"B0FRS5FQ92", "B0FN4D7KGT", "B0DYT9FT71", "B0G6BBH7ZZ", "B0FJBB773F"}


def frame_to_markdown(frame: pd.DataFrame) -> str:
    def clean(value: object) -> str:
        if pd.isna(value):
            return "—"
        return str(value).replace("|", "\\|").replace("\n", " ")

    header = "| " + " | ".join(map(str, frame.columns)) + " |"
    separator = "|" + "|".join(["---"] * len(frame.columns)) + "|"
    body = ["| " + " | ".join(clean(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join([header, separator, *body])


def role_for(tier: str, asin: str, category: str) -> str:
    if tier == "P1":
        if asin in P1_STRICT:
            return "主Gate严格同类"
        if asin in P1_FORM_BOUNDARY:
            return "P1形态边界"
        if asin in P1_WRONG_PRODUCT:
            return "P1错类剔除"
        if asin in P1_COMBO:
            return "P1组合/人群边界"
    if tier == "P2":
        return "教师本型与文案验证"
    if tier == "P3":
        if "Drinking Jars" in category:
            return "感谢语言跨品类边界"
        return "感谢语言相邻验证"
    return "未分类"


def load_all() -> tuple[pd.DataFrame, pd.DataFrame]:
    candidates = pd.read_csv(CANDIDATES, encoding="utf-8-sig")
    cmap = candidates.set_index("ASIN").to_dict("index")
    detail_rows: list[dict] = []
    monthly_rows: list[dict] = []

    for folder in ["p1", "p2", "p3"]:
        tier = folder.upper()
        for path in sorted((SOURCE_ROOT / folder).glob("*.xlsx")):
            match = re.search(r"B0[A-Z0-9]{8}", path.name)
            if not match:
                continue
            asin = match.group(0)
            xl = pd.ExcelFile(path)
            sheet = next(s for s in xl.sheet_names if s != "Note")
            df = pd.read_excel(path, sheet_name=sheet)
            date_col, buybox_col, price_col, sales_col, bsr_col = df.columns[0], df.columns[1], df.columns[2], df.columns[13], df.columns[14]
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
            category = " / ".join(
                str(c).replace("BSR[", "").rstrip("]")
                for c in df.columns[15:-3]
                if df[c].notna().any()
            )
            meta = cmap.get(asin, {})
            role = "候选表未匹配-剔除" if not meta else role_for(tier, asin, category)
            peak = df[(df[date_col] >= "2026-04-01") & (df[date_col] <= "2026-05-31")]
            detail_rows.append({
                "ASIN": asin,
                "数据层": tier,
                "候选层级": meta.get("候选层级", "候选表未匹配"),
                "产品简述": meta.get("产品简述", "候选表未匹配"),
                "证据用途": role,
                "类目": category,
                "起始日期": df[date_col].min().date().isoformat(),
                "截止日期": df[date_col].max().date().isoformat(),
                "记录行数": len(df),
                "BSR有效点": int(df[bsr_col].notna().sum()),
                "子体销量有效点": int(df[sales_col].notna().sum()),
                "4-5月有销量估值": bool(peak[sales_col].notna().any()),
            })
            work = df.copy()
            work["月份"] = work[date_col].dt.to_period("M").astype(str)
            for month, group in work.groupby("月份"):
                if month not in {"2026-03", "2026-04", "2026-05", "2026-06", "2026-07"}:
                    continue
                year, month_number = map(int, month.split("-"))
                bsr = pd.to_numeric(group[bsr_col], errors="coerce")
                sales = pd.to_numeric(group[sales_col], errors="coerce")
                buybox = pd.to_numeric(group[buybox_col], errors="coerce").median()
                price = pd.to_numeric(group[price_col], errors="coerce").median()
                monthly_rows.append({
                    "ASIN": asin,
                    "数据层": tier,
                    "证据用途": role,
                    "月份": month,
                    "BSR有效天数": int(bsr.notna().sum()),
                    "BSR覆盖率": round(float(bsr.notna().sum() / calendar.monthrange(year, month_number)[1]), 4),
                    "BSR中位数": None if bsr.dropna().empty else float(bsr.median()),
                    "BSR最好值": None if bsr.dropna().empty else float(bsr.min()),
                    "子体销量估值点数": int(sales.notna().sum()),
                    "子体销量估值中位数": None if sales.dropna().empty else float(sales.median()),
                    "子体销量估值最大值": None if sales.dropna().empty else float(sales.max()),
                    "有效售价中位数($)": None if pd.isna(buybox) and pd.isna(price) else float(buybox if pd.notna(buybox) else price),
                })

    return pd.DataFrame(detail_rows).sort_values(["数据层", "ASIN"]), pd.DataFrame(monthly_rows).sort_values(["数据层", "ASIN", "月份"])


def seasonality(monthly: pd.DataFrame) -> pd.DataFrame:
    april = monthly[monthly["月份"] == "2026-04"].set_index("ASIN")
    may = monthly[monthly["月份"] == "2026-05"].set_index("ASIN")
    rows = []
    for asin in sorted(set(april.index) & set(may.index)):
        a, m = april.loc[asin], may.loc[asin]
        if a["证据用途"] == "候选表未匹配-剔除":
            continue
        if int(a["BSR有效天数"]) < 15 or int(m["BSR有效天数"]) < 15:
            continue
        if pd.isna(a["BSR中位数"]) or pd.isna(m["BSR中位数"]):
            continue
        rows.append({
            "ASIN": asin,
            "数据层": a["数据层"],
            "证据用途": a["证据用途"],
            "分析层": (
                "P1严格同类"
                if a["证据用途"] == "主Gate严格同类"
                else "P1边界/剔除"
                if a["数据层"] == "P1"
                else a["数据层"]
            ),
            "4月BSR中位数": float(a["BSR中位数"]),
            "5月BSR中位数": float(m["BSR中位数"]),
            "5月相对4月BSR改善": round(1 - float(m["BSR中位数"]) / float(a["BSR中位数"]), 4),
        })
    return pd.DataFrame(rows)


def build_report(detail: pd.DataFrame, monthly: pd.DataFrame, seas: pd.DataFrame) -> str:
    matched = detail[detail["候选层级"] != "候选表未匹配"]
    counts = matched.groupby("数据层")["ASIN"].nunique().to_dict()
    sales_cov = matched.groupby("数据层")["4-5月有销量估值"].sum().to_dict()
    med_lift = seas.groupby("分析层")["5月相对4月BSR改善"].median().to_dict()
    comp_n = seas.groupby("分析层")["ASIN"].nunique().to_dict()
    peak_sales = monthly[(monthly["月份"] == "2026-05") & monthly["子体销量估值最大值"].notna() & (monthly["证据用途"] != "候选表未匹配-剔除")].copy()
    peak_sales = peak_sales.merge(detail[["ASIN", "产品简述", "类目"]], on="ASIN", how="left")
    peak_sales = peak_sales[["ASIN", "数据层", "证据用途", "产品简述", "类目", "子体销量估值最大值", "BSR中位数", "有效售价中位数($)"]]
    top_signals = peak_sales.sort_values("子体销量估值最大值", ascending=False)
    mismatch = detail[detail["候选层级"] == "候选表未匹配"][["ASIN", "数据层", "类目"]]
    strict_may = peak_sales[peak_sales["证据用途"] == "主Gate严格同类"] if "证据用途" in peak_sales.columns else pd.DataFrame()

    return f"""# 教师感谢笔记本P1/P2/P3证据审查报告

## Executive Summary

- **候选池40个ASIN已经补齐，但主Gate仍不能判定通过。** P1有{counts.get('P1', 0)}个、P2有{counts.get('P2', 0)}个、P3有{counts.get('P3', 0)}个；另有1份未在候选表中的P3文件被排除。P1严格同类只有8个，其中4–5月出现销量估值的仅2个，不能计算全池平均月销、≥150占比和Top 20%集中度。
- **季节性证据已经变强。** 在4月、5月各至少15个BSR观测日的可比样本中，P1严格同类/P2/P3分别有{comp_n.get('P1严格同类', 0)}/{comp_n.get('P2', 0)}/{comp_n.get('P3', 0)}个，5月相对4月BSR中位改善分别约{med_lift.get('P1严格同类', float('nan')):.1%}/{med_lift.get('P2', float('nan')):.1%}/{med_lift.get('P3', float('nan')):.1%}。教师本型的旺季提升最一致，但BSR不能换算成订单数。
- **P2发现了一个明显更强的独立方向。** `Funny Things My Students Said`的B0FSC72KWB在5月导出中的销量估值快照最高达5,000，显著高于其他教师本型；它证明的是“教师课堂回忆/幽默记录本”需求，不是感谢礼盒需求，应该单独立项，不能拿来抬高感谢礼盒Gate。
- **P3支持Difference Maker语义，但存在错类和重复风险。** B0D1Y1G5PK的5月估值最高300，B0DD7JLZKY为100，B0FHK3T89F为50；B0DJCTHH21虽然显示400，但实际类目是Drinking Jars，不能作为笔记本销量。多组ASIN的BSR曲线高度近似，缺父ASIN时不能确认独立样本数。

## 三层数据必须回答三个不同问题

| 数据层 | 允许回答的问题 | 禁止用途 |
|---|---|---|
| P1 | 单人教师感谢笔记本/Journal礼盒的产品形态、组合和容量Gate | 不把杯子礼盒、便签或Padfolio混入均值 |
| P2 | 教师专属本型、题材和封面文案是否有真实需求 | 不替代礼盒容量，不用爆款单本抬高礼盒均值 |
| P3 | 通用感谢语言是否跨人群成立，能否延长售卖周期 | 不替代教师市场，不把跨品类商品当笔记本竞品 |

## 5月可见销量估值揭示了方向差异

`子体销量`是供应商算法估值快照；同一数值在多天重复，不能逐日相加。以下使用自然月内最大非空快照只做方向筛选，不视为Amazon后台销量。

{frame_to_markdown(top_signals)}

P1严格同类可见值只有B0FHP4FW4J=50、B0G8QMX51V=100，均未达到150；但其他严格同类为空白，空白不能按0，所以结论仍是“未证实通过”。P2的均值会被B0FSC72KWB单个5,000快照严重抬高，必须同时看中位数并按产品方向拆开。

## 旺季BSR对比支持季节增强，而非全年均匀需求

可比口径要求同一ASIN在2026年4月和5月各至少15个非空BSR观察日。P1严格同类可比{comp_n.get('P1严格同类', 0)}个、P2可比{comp_n.get('P2', 0)}个、P3可比{comp_n.get('P3', 0)}个。P1严格同类和P2的中位改善都在六成左右，说明教师感谢周与学年结束前后是主放量窗口；P3改善更弱且不一致，说明通用感谢语言能延长周期，但不能消除季节性。

{frame_to_markdown(seas.assign(**{'5月相对4月BSR改善': seas['5月相对4月BSR改善'].map(lambda x: f'{x:.1%}')}))}

## 可以进入设计池的市场语言

1. **独立方向A：`Funny Things My Students Said`。** B0FSC72KWB是当前最强数据点，适合做课堂趣事记录本/回忆本，不应伪装成通用感谢款。
2. **感谢方向B：`Thank You Teacher`。** B0F9PZ6WYG的5月快照最高100，需求存在但证据强度明显低于方向A；更适合直接礼赠和季末场景。
3. **跨场景方向C：`Difference Maker / The Difference You Make`。** P3多个Notebook/Journal ASIN有销量或较强BSR，但必须先做父体去重、排除Drinking Jars，再决定能否用于教师感谢礼盒。
4. **暂不升优先级：`Because of You`。** B0GQ3ZV13Q上架晚、5月无有效BSR/销量快照，当前证据不足，不能只因语义好听进入首发。

## 当前主Gate缺口与补数优先级

1. 优先给8个P1严格同类补2026年4月、5月“明确对应自然月”的销量预测历史；不能只补抓取日期上的快照。
2. P2的B0DS4JQ9N8和P3的B0GHR4RLLX已经补齐；P3目录额外存在B0GHQZXNJ1，但它不在40个候选池中，当前按额外文件剔除。
3. 全部候选补父ASIN；B0CKRDCVW6/B0CKRDCKY6，以及B0D1Y1G5PK/B0DD7JLZKY的曲线高度相似，未去重前不得按多个独立成功样本计数。
4. P1补标题、品牌、上架日、4–5月在售率、尺寸、重量、FBA费与组件，完成异常价格、断货和组合边界剔除后，再计算`Σ(4月+5月销量)/(有效ASIN数×2)`。

## 数据映射异常

{frame_to_markdown(mismatch) if not mismatch.empty else '无。'}

候选池40个ASIN均已有对应文件。P3目录额外存在B0GHQZXNJ1，它未匹配候选表，未进入任何容量、季节性或文案结论；如它本来应替换某个候选，再单独修改候选表。

## Caveats and Assumptions

- 数据截至2026年7月16日，来源为用户提供的P1/P2/P3共41份卖家精灵Keepa替代导出；其中40份匹配候选池，1份额外文件被剔除。
- BSR按自然月非空观察点取中位数，缺失自然日不插值；BSR只作相对需求代理。
- 销量字段按估值快照使用，不将同一数值重复出现的日期求和；快照与自然月的映射仍需卖家精灵销量预测历史确认。
- P2/P3是文案、题材和相邻市场证据，不进入P1感谢礼盒主容量Gate。
"""


def write_notebook(detail: pd.DataFrame, monthly: pd.DataFrame, seas: pd.DataFrame) -> None:
    nb = nbf.v4.new_notebook()
    nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.cells = [
        nbf.v4.new_markdown_cell("# P1/P2/P3竞品证据审查\n\n40个美国站候选ASIN按产品容量、教师本型、感谢语言三层分开分析；额外未匹配文件单列剔除。"),
        nbf.v4.new_code_cell(
            "from pathlib import Path\nimport pandas as pd\n"
            "p=Path(r'D:\\\\选品\\\\zaruatu\\\\wiki\\\\queries')\n"
            "detail=pd.read_csv(p/'2026-07-16-P1P2P3竞品数据质量明细.csv',encoding='utf-8-sig')\n"
            "monthly=pd.read_csv(p/'2026-07-16-P1P2P3竞品月度指标.csv',encoding='utf-8-sig')\n"
            "detail.groupby('数据层').agg(ASIN数=('ASIN','nunique'),有4至5月销量估值=('4-5月有销量估值','sum'))"
        ),
        nbf.v4.new_code_cell(
            "(monthly[(monthly['月份']=='2026-05') & monthly['子体销量估值最大值'].notna()]\n"
            " .sort_values('子体销量估值最大值',ascending=False))"
        ),
        nbf.v4.new_markdown_cell("## 结论\n\nP2/P3增强了题材和语言证据，但不能替代P1礼盒容量Gate。"),
    ]
    nbf.write(nb, NOTEBOOK)
    NotebookClient(nb, timeout=120, kernel_name="python3").execute(cwd=str(ROOT))
    nbf.write(nb, NOTEBOOK)


def artifact_payload(monthly: pd.DataFrame, seas: pd.DataFrame, report: str) -> dict:
    sales = monthly[(monthly["月份"] == "2026-05") & monthly["子体销量估值最大值"].notna() & (monthly["证据用途"] != "候选表未匹配-剔除")][
        ["ASIN", "数据层", "证据用途", "子体销量估值最大值", "BSR中位数", "有效售价中位数($)"]
    ].sort_values("子体销量估值最大值", ascending=False)
    season_summary = seas.groupby("分析层").agg(
        可比ASIN数=("ASIN", "nunique"),
        BSR改善中位数=("5月相对4月BSR改善", "median"),
    ).reset_index()
    source = {
        "id": "p123_exports",
        "label": "P1/P2/P3卖家精灵Keepa替代导出（40个候选ASIN，另排除1个额外文件）",
        "href": "https://www.sellersprite.com/cn/help/chrome-guide",
        "query": {
            "description": "读取41份xlsx，匹配40个候选ASIN后按ASIN、自然月聚合非空BSR、销量估值快照和价格；1个未匹配文件剔除。",
            "engine": "Python pandas",
            "language": "python",
            "executed_at": "2026-07-16",
            "tables_used": ["local_xlsx.amazon_us_teacher_notebook_p1_p2_p3"],
            "filters": ["Amazon US", "2026-03至2026-07", "缺失日不插值", "P1/P2/P3分层不混算", "排除候选表未匹配ASIN B0GHQZXNJ1"],
            "metric_definitions": [
                "BSR中位数=ASIN自然月内非空BSR观察点中位数",
                "BSR改善=1-5月BSR中位数/4月BSR中位数",
                "销量估值最大值=自然月内非空供应商估值快照最大值，不对重复日期求和",
            ],
            "sql": "SELECT asin, evidence_tier, month, MEDIAN(bsr_rank) AS bsr_median, MAX(child_sales_estimate) AS sales_snapshot_max FROM local_xlsx.amazon_us_teacher_notebook_p1_p2_p3 WHERE asin <> 'B0GHQZXNJ1' GROUP BY asin, evidence_tier, month;",
        },
    }
    sections = report.split("\n## ")
    blocks = [{"id": "title", "type": "markdown", "body": sections[0].strip()}]
    for i, section in enumerate(sections[1:], 1):
        heading, body = section.split("\n", 1)
        blocks.append({"id": f"section_{i}", "type": "markdown", "body": f"## {heading}\n{body.strip()}"})
        if heading.startswith("5月可见销量"):
            blocks.append({"id": "sales_chart_block", "type": "chart", "chartId": "sales_chart"})
        if heading.startswith("旺季BSR"):
            blocks.append({"id": "season_table_block", "type": "table", "tableId": "season_table"})
    return {
        "surface": "report",
        "manifest": {
            "version": 1, "surface": "report", "title": "教师感谢笔记本P1/P2/P3证据审查报告",
            "description": "40个候选ASIN的容量、教师本型和感谢语言分层审查。", "generatedAt": "2026-07-16T13:00:00-07:00",
            "blocks": blocks,
            "charts": [{
                "id": "sales_chart", "type": "bar", "title": "2026年5月非空销量估值快照",
                "subtitle": "按ASIN显示自然月内最大非空快照；不把重复日期求和",
                "dataset": "may_sales", "encodings": {"x": {"field": "ASIN"}, "y": {"field": "子体销量估值最大值"}, "color": {"field": "数据层"}},
                "options": {"orientation": "vertical", "legend": True}, "sourceId": "p123_exports",
            }],
            "tables": [{
                "id": "season_table", "title": "4–5月BSR可比样本汇总",
                "subtitle": "每月各至少15个BSR观测日；改善为正代表5月排名更好",
                "dataset": "season_summary",
                "columns": [
                    {"field": "分析层", "label": "分析层", "type": "text"},
                    {"field": "可比ASIN数", "label": "可比ASIN数", "type": "number"},
                    {"field": "BSR改善中位数", "label": "BSR改善中位数", "type": "percent"},
                ],
                "defaultSort": {"field": "分析层", "direction": "asc"}, "sourceId": "p123_exports",
            }],
            "sources": [source],
        },
        "snapshot": {"version": 1, "status": "ready", "generatedAt": "2026-07-16T13:00:00-07:00", "datasets": {
            "may_sales": json.loads(sales.to_json(orient="records", force_ascii=False)),
            "season_summary": json.loads(season_summary.to_json(orient="records", force_ascii=False)),
        }},
        "sources": [source],
    }


def main() -> None:
    detail, monthly = load_all()
    seas = seasonality(monthly)
    detail.to_csv(DETAIL_CSV, index=False, encoding="utf-8-sig")
    monthly.to_csv(MONTHLY_CSV, index=False, encoding="utf-8-sig")
    write_notebook(detail, monthly, seas)
    report = build_report(detail, monthly, seas)
    REPORT_MD.write_text(report, encoding="utf-8")
    ARTIFACT.write_text(json.dumps(artifact_payload(monthly, seas, report), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "files": int(detail["ASIN"].nunique()),
        "matched_candidates": int((detail["候选层级"] != "候选表未匹配").sum()),
        "by_tier": detail[detail["候选层级"] != "候选表未匹配"].groupby("数据层")["ASIN"].nunique().to_dict(),
        "sales_coverage": detail[detail["候选层级"] != "候选表未匹配"].groupby("数据层")["4-5月有销量估值"].sum().to_dict(),
        "seasonality_comparable": seas.groupby("分析层")["ASIN"].nunique().to_dict(),
        "seasonality_median": seas.groupby("分析层")["5月相对4月BSR改善"].median().round(4).to_dict(),
        "report": str(REPORT_MD), "notebook": str(NOTEBOOK), "artifact": str(ARTIFACT),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
