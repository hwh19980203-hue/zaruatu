from __future__ import annotations

import calendar
import glob
import json
import os
import re
from pathlib import Path

import nbformat as nbf
import pandas as pd
from nbclient import NotebookClient


ROOT = Path(r"D:\选品")
SOURCE_DIR = Path(r"C:\Users\Q\Desktop\选品参考\选品竞品库\p1")
OUT_DIR = ROOT / "zaruatu" / "wiki" / "queries"
CANDIDATE_CSV = next(OUT_DIR.glob("*US*ASIN*.csv"))

DETAIL_CSV = OUT_DIR / "2026-07-16-P1竞品Keepa数据质量明细.csv"
MONTHLY_CSV = OUT_DIR / "2026-07-16-P1竞品旺季月度指标.csv"
REPORT_MD = OUT_DIR / "2026-07-16-P1教师感谢笔记本竞品初审报告.md"
NOTEBOOK = OUT_DIR / "2026-07-16-P1竞品Keepa数据质量与旺季审查.ipynb"
ARTIFACT_JSON = OUT_DIR / "2026-07-16-P1教师感谢笔记本竞品初审.artifact.json"


STRICT_CORE = {
    "B0G8QMX51V",
    "B0FHP1DQN4",
    "B0CZ94664X",
    "B0FHP4FW4J",
    "B0GT7GFR6M",
    "B0GYNW639K",
    "B0GTSTS4VT",
    "B0GLF75ZG2",
}

FORM_BOUNDARY = {"B0CM9W79ZX", "B0CTJ1MW3C"}
WRONG_PRODUCT = {"B0CH38ZXXS"}
COMBO_BOUNDARY = {
    "B0FRS5FQ92",
    "B0FN4D7KGT",
    "B0DYT9FT71",
    "B0G6BBH7ZZ",
    "B0FJBB773F",
}


def asin_from_filename(path: Path) -> str:
    match = re.search(r"B0[A-Z0-9]{8}", path.name)
    if not match:
        raise ValueError(f"Cannot find ASIN in {path.name}")
    return match.group(0)


def sample_group(asin: str) -> str:
    if asin in STRICT_CORE:
        return "严格同类"
    if asin in FORM_BOUNDARY:
        return "形态边界"
    if asin in WRONG_PRODUCT:
        return "产品错类"
    if asin in COMBO_BOUNDARY:
        return "组合/人群边界"
    return "未分类"


def read_workbook(path: Path) -> tuple[str, pd.DataFrame, list[str]]:
    asin = asin_from_filename(path)
    xl = pd.ExcelFile(path)
    sheet = next(name for name in xl.sheet_names if name != "Note")
    df = pd.read_excel(path, sheet_name=sheet)
    date_column = df.columns[0]
    df[date_column] = pd.to_datetime(df[date_column], errors="coerce")
    category_columns = list(df.columns[15:-3])
    categories = [
        str(column).replace("BSR[", "").rstrip("]")
        for column in category_columns
        if df[column].notna().any()
    ]
    return asin, df, categories


def build_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    candidates = pd.read_csv(CANDIDATE_CSV, encoding="utf-8-sig")
    candidate_map = candidates.set_index("ASIN").to_dict("index")
    detail_rows: list[dict] = []
    monthly_rows: list[dict] = []

    for raw_path in sorted(SOURCE_DIR.glob("*.xlsx")):
        asin, df, categories = read_workbook(raw_path)
        date_col = df.columns[0]
        buybox_col = df.columns[1]
        price_col = df.columns[2]
        sales_col = df.columns[13]
        bsr_col = df.columns[14]
        meta = candidate_map.get(asin, {})
        detail_rows.append(
            {
                "ASIN": asin,
                "候选层级": meta.get("候选层级", ""),
                "产品简述": meta.get("产品简述", ""),
                "审查分组": sample_group(asin),
                "类目": " / ".join(categories),
                "起始日期": df[date_col].min().date().isoformat(),
                "截止日期": df[date_col].max().date().isoformat(),
                "记录行数": len(df),
                "BSR有效点": int(df[bsr_col].notna().sum()),
                "子体销量有效点": int(df[sales_col].notna().sum()),
                "4-5月有销量估值": bool(
                    df.loc[
                        (df[date_col] >= "2026-04-01") & (df[date_col] <= "2026-05-31"),
                        sales_col,
                    ].notna().any()
                ),
                "初审用途": (
                    "主池"
                    if asin in STRICT_CORE
                    else "只作边界/价格组合参考"
                    if asin in FORM_BOUNDARY | COMBO_BOUNDARY
                    else "剔除"
                ),
            }
        )

        work = df.copy()
        work["month"] = work[date_col].dt.to_period("M").astype(str)
        for month, group in work.groupby("month"):
            if month not in {"2026-03", "2026-04", "2026-05", "2026-06", "2026-07"}:
                continue
            year, month_number = map(int, month.split("-"))
            days_in_month = calendar.monthrange(year, month_number)[1]
            buybox_median = pd.to_numeric(group[buybox_col], errors="coerce").median()
            price_median = pd.to_numeric(group[price_col], errors="coerce").median()
            effective_price = buybox_median if pd.notna(buybox_median) else price_median
            sales_values = pd.to_numeric(group[sales_col], errors="coerce")
            bsr_values = pd.to_numeric(group[bsr_col], errors="coerce")
            monthly_rows.append(
                {
                    "ASIN": asin,
                    "审查分组": sample_group(asin),
                    "月份": month,
                    "自然月天数": days_in_month,
                    "有记录日期数": int(group[date_col].nunique()),
                    "BSR有效天数": int(bsr_values.notna().sum()),
                    "BSR覆盖率": round(float(bsr_values.notna().sum() / days_in_month), 4),
                    "BSR中位数": None if bsr_values.dropna().empty else float(bsr_values.median()),
                    "BSR最好值": None if bsr_values.dropna().empty else float(bsr_values.min()),
                    "子体销量估值点数": int(sales_values.notna().sum()),
                    "子体销量估值中位数": None if sales_values.dropna().empty else float(sales_values.median()),
                    "子体销量估值最大值": None if sales_values.dropna().empty else float(sales_values.max()),
                    "有效售价中位数($)": None if pd.isna(effective_price) else float(effective_price),
                }
            )

    detail = pd.DataFrame(detail_rows).sort_values(["审查分组", "ASIN"])
    monthly = pd.DataFrame(monthly_rows).sort_values(["ASIN", "月份"])

    apr = monthly[monthly["月份"] == "2026-04"].set_index("ASIN")
    may = monthly[monthly["月份"] == "2026-05"].set_index("ASIN")
    eligible = sorted(
        asin
        for asin in STRICT_CORE
        if asin in apr.index
        and asin in may.index
        and apr.loc[asin, "BSR有效天数"] >= 15
        and may.loc[asin, "BSR有效天数"] >= 15
    )
    season_rows = []
    for asin in eligible:
        april_bsr = float(apr.loc[asin, "BSR中位数"])
        may_bsr = float(may.loc[asin, "BSR中位数"])
        season_rows.append(
            {
                "ASIN": asin,
                "4月BSR中位数": april_bsr,
                "5月BSR中位数": may_bsr,
                "5月相对4月BSR改善": round(1 - may_bsr / april_bsr, 4),
                "4月覆盖率": float(apr.loc[asin, "BSR覆盖率"]),
                "5月覆盖率": float(may.loc[asin, "BSR覆盖率"]),
            }
        )
    seasonality = pd.DataFrame(season_rows)
    return detail, monthly, seasonality


def write_notebook(detail: pd.DataFrame, monthly: pd.DataFrame, seasonality: pd.DataFrame) -> None:
    nb = nbf.v4.new_notebook()
    nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.cells = [
        nbf.v4.new_markdown_cell(
            "# P1竞品Keepa数据质量与旺季审查\n\n"
            "目标：审查16个美国站教师感谢笔记本/礼盒候选ASIN，判断现有导出是否足以计算2026年4–5月同类ASIN平均月销是否高于150。"
        ),
        nbf.v4.new_code_cell(
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "OUT_DIR = Path(r'D:\\\\选品\\\\zaruatu\\\\wiki\\\\queries')\n"
            "detail = pd.read_csv(OUT_DIR / '2026-07-16-P1竞品Keepa数据质量明细.csv', encoding='utf-8-sig')\n"
            "monthly = pd.read_csv(OUT_DIR / '2026-07-16-P1竞品旺季月度指标.csv', encoding='utf-8-sig')\n"
            "detail"
        ),
        nbf.v4.new_markdown_cell(
            "## 字段口径\n\n"
            "- `子体销量`按供应商算法估算的阶段/月度快照使用；同一数值在多天重复，不能逐日相加。\n"
            "- `BSR`只作相对需求和季节性代理，不能直接换算成订单数。\n"
            "- 主池要求Notebook/Journal/Planner为核心、单人教师感谢场景；杯子大礼盒、便签类和Padfolio边界样本不进入容量均值。"
        ),
        nbf.v4.new_code_cell(
            "monthly[(monthly['月份'].isin(['2026-04','2026-05']))\n"
            "        & (monthly['审查分组'] == '严格同类')].sort_values(['ASIN','月份'])"
        ),
        nbf.v4.new_code_cell(
            "eligible = monthly[(monthly['月份'].isin(['2026-04','2026-05']))\n"
            "                   & (monthly['审查分组'] == '严格同类')]\n"
            "eligible.pivot(index='ASIN', columns='月份', values=['BSR有效天数','BSR中位数','子体销量估值最大值'])"
        ),
        nbf.v4.new_markdown_cell(
            "## 结论\n\n"
            "现有P1数据能证明教师感谢旺季存在明显的BSR改善，但不能严格计算4–5月同类ASIN平均月销，也不能据此判定`>150` Gate通过。"
        ),
    ]
    nbf.write(nb, NOTEBOOK)
    NotebookClient(nb, timeout=120, kernel_name="python3").execute(cwd=str(ROOT))
    nbf.write(nb, NOTEBOOK)


def frame_to_markdown(frame: pd.DataFrame) -> str:
    def clean(value: object) -> str:
        if pd.isna(value):
            return "—"
        return str(value).replace("|", "\\|").replace("\n", " ")

    header = "| " + " | ".join(map(str, frame.columns)) + " |"
    separator = "|" + "|".join(["---"] * len(frame.columns)) + "|"
    body = ["| " + " | ".join(clean(value) for value in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join([header, separator, *body])


def build_report_text(detail: pd.DataFrame, monthly: pd.DataFrame, seasonality: pd.DataFrame) -> str:
    strict_with_peak_sales = detail[(detail["审查分组"] == "严格同类") & detail["4-5月有销量估值"]]
    median_lift = seasonality["5月相对4月BSR改善"].median()
    may_strict = monthly[(monthly["审查分组"] == "严格同类") & (monthly["月份"] == "2026-05")]
    prices = may_strict["有效售价中位数($)"].dropna()
    boundary_prices = monthly[(monthly["审查分组"] == "组合/人群边界") & (monthly["月份"] == "2026-05")]["有效售价中位数($)"].dropna()
    season_table = seasonality.copy()
    season_table["5月相对4月BSR改善"] = season_table["5月相对4月BSR改善"].map(lambda x: f"{x:.1%}")
    direct_sales_rows = monthly[(monthly["月份"].isin(["2026-04", "2026-05"])) & monthly["子体销量估值最大值"].notna()][
        ["ASIN", "审查分组", "月份", "子体销量估值最大值", "BSR中位数", "有效售价中位数($)"]
    ]
    exclusions = detail[detail["审查分组"] != "严格同类"][["ASIN", "产品简述", "审查分组", "类目", "初审用途"]]

    return f"""# P1教师感谢笔记本竞品初审报告

## Executive Summary

- **现有数据还不能让容量Gate通过。** 16个P1文件均已读取，但2026年4–5月只有3个ASIN出现`子体销量`估值，其中严格同类仅{len(strict_with_peak_sales)}个；无法计算过滤后全池的ASIN-月平均销量、月销≥150占比和Top 20%集中度。
- **教师感谢旺季信号明确。** 严格同类中只有{len(seasonality)}个ASIN同时满足4月、5月各至少15个BSR观测日，它们5月相对4月的BSR中位数改善分别为{', '.join(season_table['5月相对4月BSR改善'])}，中位改善约{median_lift:.1%}。这支持“季节增强型”，但BSR不能换算成订单数。
- **主池必须继续净化。** 11个P1核心候选中，B0CH38ZXXS实际落在Self-Stick Notes，B0CM9W79ZX无BSR，B0CTJ1MW3C仅4个BSR点且属于Padfolio；这3个不能进入笔记本礼盒容量均值。5个杯子/校长礼盒只作组合与价格边界。
- **价格证据只支持分层，不支持直接定价。** 2026年5月严格同类可见价格中位数约${prices.median():.2f}，范围${prices.min():.2f}–${prices.max():.2f}；组合/人群边界样本中位数约${boundary_prices.median():.2f}。由于缺尺寸、重量和实际FBA费，不能据此决定组合体积。

## 旺季BSR支持季节性，但不是销量Gate

以下只保留严格同类、且4月和5月各有至少15个BSR观测日的ASIN。BSR越低代表类目排名越好；“改善”是`1 - 5月BSR中位数 / 4月BSR中位数`。

{frame_to_markdown(season_table)}

三个可比样本在5月同步改善，方向一致，说明教师感谢周/学年结束前后确实有集中需求。但样本仅3个，且其中`子体销量`并不完整，所以只能确认季节性，不能确认旺季平均月销>150。

## 直接销量估值不足，当前能看到的点也未越过150

`子体销量`在导出中是稀疏、重复的供应商估值快照，不是每日销量。4–5月出现的全部非空记录如下；不能把重复天数相加。

{frame_to_markdown(direct_sales_rows)}

严格同类中，B0FHP4FW4J的5月可见估值为50，B0G8QMX51V最高为100；这两个可见值均低于150。但不能把其他ASIN的空白按0处理，因此当前结论是“未证实通过”，不是“已证实不通过”。

## 样本净化决定了后续均值是否可信

严格同类主池暂保留8个ASIN：{', '.join(sorted(STRICT_CORE))}。其中多款上架太晚或4–5月覆盖不足，仍不能作为完整旺季样本。以下边界样本不进入主容量均值：

{frame_to_markdown(exclusions)}

## 下一步只补能改变决策的数据

1. 为8个严格同类ASIN补“ASIN销量预测/月度销量历史”，至少包含2026年4月、5月各一个明确自然月值；字段必须注明对应自然月，而不是抓取日期。
2. 再补12–22个同一购买意图、在2026年4月1日前已经上架并旺季正常在售的美国站单人教师感谢Notebook/Journal礼盒，使有效样本达到20–30个。
3. 每个ASIN补父子体关系、上架日、4–5月在售/断货、尺寸、发货重量、FBA费和组件；否则无法完成去重、异常值剔除和FBA档位反向组合。
4. 取得月销后按预定公式计算：`Σ(有效ASIN 4月销量 + 5月销量) ÷ (有效ASIN数 × 2)`，同时报告中位数、≥150占比和Top 20%集中度；在此之前不批准大货。

## Further Questions

- B0FHP1DQN4等BSR旺季明显改善但销量字段空白，缺失是未收录、抓取失败，还是估值未展示？
- B0G8QMX51V从50到100的快照分别对应哪个自然月？若无法映射月份，不应进入月销均值。
- 8个严格同类中，哪些是同一父体变体或同一卖家高度同质款？父体去重可能显著降低有效样本数。

## Caveats and Assumptions

- 数据截至2026年7月16日，来源为用户补充的16份卖家精灵Keepa替代导出。
- BSR为观察点中位数；未对缺失自然日插值，也未将BSR转换为销量。
- 4–5月充分覆盖暂定义为每月BSR有效天数≥15。该阈值用于季节性比较，不代表销量字段完整。
- 价格使用Buybox中位数，缺失时回退到价格字段；不同组合形态不能直接按一个价格带比较。
"""


def build_artifact(detail: pd.DataFrame, monthly: pd.DataFrame, seasonality: pd.DataFrame, report_text: str) -> dict:
    season_chart = seasonality.melt(
        id_vars=["ASIN"],
        value_vars=["4月BSR中位数", "5月BSR中位数"],
        var_name="月份",
        value_name="BSR中位数",
    )
    season_chart["月份"] = season_chart["月份"].map({"4月BSR中位数": "2026-04", "5月BSR中位数": "2026-05"})
    direct_sales = monthly[(monthly["月份"].isin(["2026-04", "2026-05"])) & monthly["子体销量估值最大值"].notna()][
        ["ASIN", "审查分组", "月份", "子体销量估值最大值", "BSR中位数", "有效售价中位数($)"]
    ]
    sections = report_text.split("\n## ")
    title = sections[0].strip()
    blocks = [{"id": "title", "type": "markdown", "body": title}]
    section_id = 0
    for section in sections[1:]:
        heading, body = section.split("\n", 1)
        section_id += 1
        sid = f"section_{section_id}"
        blocks.append({"id": sid, "type": "markdown", "body": f"## {heading}\n{body.strip()}"})
        if heading.startswith("旺季BSR"):
            blocks.append({"id": "seasonality_chart_block", "type": "chart", "chartId": "seasonality_chart"})
        if heading.startswith("直接销量"):
            blocks.append({"id": "sales_table_block", "type": "table", "tableId": "sales_table"})

    source = {
        "id": "p1_keepa_exports",
        "label": "P1竞品卖家精灵Keepa替代导出（16个ASIN）",
        "href": "https://www.sellersprite.com/cn/help/chrome-guide",
        "query": {
            "description": "读取16份xlsx，按ASIN和自然月聚合非空BSR、销量估值快照与价格观察点。",
            "engine": "Python pandas",
            "language": "python",
            "executed_at": "2026-07-16",
            "tables_used": ["local_xlsx.p1_keepa_exports"],
            "filters": ["Amazon US", "2026-03至2026-07", "不填补缺失自然日", "BSR有效天数>=15用于4-5月季节性对比"],
            "metric_definitions": [
                "BSR中位数=ASIN自然月内非空BSR观察点的中位数",
                "5月相对4月BSR改善=1-5月BSR中位数/4月BSR中位数",
                "子体销量估值最大值=自然月内非空供应商估值快照最大值，不对重复日期求和",
            ],
            "sql": "SELECT asin, month, MEDIAN(bsr_rank) AS bsr_median, MAX(child_sales_estimate) AS child_sales_estimate_max FROM local_xlsx.p1_keepa_exports WHERE observed_date BETWEEN DATE '2026-03-01' AND DATE '2026-07-31' GROUP BY asin, month;",
        },
    }
    return {
        "surface": "report",
        "manifest": {
            "version": 1,
            "surface": "report",
            "title": "P1教师感谢笔记本竞品初审报告",
            "description": "16个P1美国站候选ASIN的旺季数据质量、季节性和容量Gate审查。",
            "generatedAt": "2026-07-16T12:00:00-07:00",
            "blocks": blocks,
            "charts": [
                {
                    "id": "seasonality_chart",
                    "type": "bar",
                    "title": "严格同类ASIN的4–5月BSR中位数",
                    "subtitle": "仅含4月和5月各至少15个BSR观测日的3个ASIN；数值越低排名越好",
                    "dataset": "seasonality_chart",
                    "encodings": {
                        "x": {"field": "ASIN"},
                        "y": {"field": "BSR中位数"},
                        "color": {"field": "月份"},
                    },
                    "options": {"orientation": "vertical", "grouping": "grouped", "legend": True},
                    "sourceId": "p1_keepa_exports",
                }
            ],
            "tables": [
                {
                    "id": "sales_table",
                    "title": "4–5月非空子体销量估值快照",
                    "subtitle": "重复日期不求和；空白不按0处理",
                    "dataset": "direct_sales",
                    "columns": [
                        {"field": "ASIN", "label": "ASIN", "type": "text"},
                        {"field": "审查分组", "label": "审查分组", "type": "text"},
                        {"field": "月份", "label": "月份", "type": "text"},
                        {"field": "子体销量估值最大值", "label": "销量估值最大值", "type": "number"},
                        {"field": "BSR中位数", "label": "BSR中位数", "type": "number"},
                        {"field": "有效售价中位数($)", "label": "售价中位数", "type": "currency", "unit": "$"},
                    ],
                    "defaultSort": {"field": "子体销量估值最大值", "direction": "desc"},
                    "sourceId": "p1_keepa_exports",
                }
            ],
            "sources": [source],
        },
        "snapshot": {
            "version": 1,
            "status": "ready",
            "generatedAt": "2026-07-16T12:00:00-07:00",
            "datasets": {
                "seasonality_chart": json.loads(season_chart.to_json(orient="records", force_ascii=False)),
                "direct_sales": json.loads(direct_sales.to_json(orient="records", force_ascii=False)),
            },
        },
        "sources": [source],
    }


def main() -> None:
    detail, monthly, seasonality = build_data()
    detail.to_csv(DETAIL_CSV, index=False, encoding="utf-8-sig")
    monthly.to_csv(MONTHLY_CSV, index=False, encoding="utf-8-sig")
    write_notebook(detail, monthly, seasonality)
    report_text = build_report_text(detail, monthly, seasonality)
    REPORT_MD.write_text(report_text, encoding="utf-8")
    artifact = build_artifact(detail, monthly, seasonality, report_text)
    ARTIFACT_JSON.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "detail": str(DETAIL_CSV),
                "monthly": str(MONTHLY_CSV),
                "notebook": str(NOTEBOOK),
                "report": str(REPORT_MD),
                "artifact": str(ARTIFACT_JSON),
                "strict_core": int((detail["审查分组"] == "严格同类").sum()),
                "seasonality_eligible": len(seasonality),
                "median_bsr_improvement": float(seasonality["5月相对4月BSR改善"].median()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
