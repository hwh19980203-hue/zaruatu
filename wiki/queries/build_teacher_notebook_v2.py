from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


OUT = Path(r"D:\选品\zaruatu\wiki\queries")
DETAIL = OUT / "2026-07-16-P1P2P3竞品数据质量明细.csv"
MONTHLY = OUT / "2026-07-16-P1P2P3竞品月度指标.csv"
REPORT = OUT / "2026-07-16-美国教师笔记本选品开发报告V2.md"
ARTIFACT = OUT / "2026-07-16-美国教师笔记本选品开发报告V2.artifact.json"


DIRECTIONS = {
    "课堂回忆/幽默记录本": ["B0FSC72KWB", "B0GLNX2XSK", "B0GRR6L2L6", "B0H2YFGT3G"],
    "教师直接感谢": ["B0F9PZ6WYG", "B0DS4JQ9N8"],
    "Difference Maker通用感谢": [
        "B0CKRG6N87", "B0D1Y1G5PK", "B0DD7JLZKY", "B0DSZJQ4CL",
        "B0FBF75B1T", "B0FHK3T89F", "B0GHR4RLLX",
    ],
}


def table(frame: pd.DataFrame) -> str:
    def clean(value: object) -> str:
        if pd.isna(value):
            return "—"
        return str(value).replace("|", "\\|").replace("\n", " ")

    header = "| " + " | ".join(map(str, frame.columns)) + " |"
    separator = "|" + "|".join(["---"] * len(frame.columns)) + "|"
    rows = ["| " + " | ".join(clean(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join([header, separator, *rows])


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    detail = pd.read_csv(DETAIL, encoding="utf-8-sig")
    monthly = pd.read_csv(MONTHLY, encoding="utf-8-sig")
    may = monthly[monthly["月份"] == "2026-05"].copy()
    may = may.merge(detail[["ASIN", "产品简述", "类目"]], on="ASIN", how="left")
    direction_rows = []
    for direction, asins in DIRECTIONS.items():
        part = may[may["ASIN"].isin(asins)].copy()
        part["方向"] = direction
        direction_rows.append(part)
    evidence = pd.concat(direction_rows, ignore_index=True)
    return detail, monthly, evidence


def build_report(detail: pd.DataFrame, monthly: pd.DataFrame, evidence: pd.DataFrame) -> str:
    evidence_view = evidence[[
        "方向", "ASIN", "产品简述", "有效售价中位数($)", "子体销量估值最大值", "BSR中位数", "BSR有效天数"
    ]].copy()
    evidence_view.columns = ["方向", "ASIN", "产品", "5月售价中位数($)", "5月销量估值快照最大值", "5月BSR中位数", "5月BSR有效天数"]
    evidence_view = evidence_view.sort_values(["方向", "5月销量估值快照最大值", "5月BSR中位数"], ascending=[True, False, True])

    strict = detail[detail["证据用途"] == "主Gate严格同类"]
    strict_cov = int(strict["4-5月有销量估值"].astype(str).str.lower().eq("true").sum())
    decision = pd.DataFrame([
        ["A 课堂回忆/幽默记录本", "优先独立立项", "B0FSC72KWB当前30天子体700+、父体903；促销价$11.99", "验证强，但不是感谢礼盒", "独立Listing；先做单本/本+笔"],
        ["B Difference Maker通用感谢", "第二优先", "B0F59WYZLS父体4月570、5月1,095；5月7个可见Difference Maker子体合计600", "29个导出子体混有Leader/Team，父体销量不能当单款销量", "黑色主款优先，粉/紫次选"],
        ["C Teacher Appreciation季节感谢", "小批量验证", "B0F9PZ6WYG当前30天父体13、售价$7.99；5月估值曾为100", "旺季后明显回落", "面向教师感谢周/学年末"],
        ["D 原笔记本礼盒主形态", "不批准大货", "完整覆盖4–5月的3个独立父体平均月销约130.7", "低于150；子体4月数据全部空白", "停止作为首发主项目"],
    ], columns=["方向", "当前决策", "关键证据", "边界", "开发定位"])

    language = pd.DataFrame([
        ["Funny Things My Students Said", "A 首发核心", "B0FSC72KWB", "5月估值5,000；BSR 1,429；$15.99", "封面主标题直接借鉴市场表达；内页做课堂趣事记录"],
        ["Things My Students Said", "A 变体", "B0GLNX2XSK", "5月估值50；BSR 49,492；$9.99", "作为更克制的变体，不与核心款混成同一结论"],
        ["Teacher / Teacher Appreciation", "C 核心场景词", "B0F9PZ6WYG", "当前30天13；teacher gifts for women流量占比64.52%", "截图证明的是Teacher人群与礼赠场景；不是对封面短句Thank You Teacher的直接验证"],
        ["Difference Maker", "B 核心", "B0D1Y1G5PK / B0D6YCG6ZQ / B0DD7JLZKY", "同父体B0F59WYZLS；5月可见子体黑200、粉100、紫100、鼠尾草绿50", "短句成立；首发颜色优先黑色，避免把父体1,095当成单色销量"],
        ["Never Forget the Difference You Make", "B 情感变体", "B0FBF75B1T", "5月BSR 180,261；未见销量估值", "只做副标题/卡片测试，不列为首发主文案"],
        ["Because of You", "暂缓", "B0GQ3ZV13Q", "5月缺有效销量与BSR证据", "不因语义通用就直接首发"],
    ], columns=["市场短句", "用途", "支持ASIN", "当前数据", "设计决策"])

    combo = pd.DataFrame([
        ["轻量平装款", "笔记本 + 笔 + 感谢卡/纸套", "A/B/C均可", "优先控制在小号标准尺寸；目标厚度≤1.75cm、发货重≤320g", "最低复杂度；先验证转化与配送费"],
        ["平衡礼赠款", "笔记本 + 金属笔 + 卡片 + 薄书签或替芯 + 折叠盒", "B/C", "工程目标≤22×16×3cm、≤320g；以实测为准", "礼赠感与体积折中"],
        ["增强礼赠款", "稍厚PU本 + 笔 + 单个扁平配件 + 礼盒", "仅B/C验证后", "工程目标≤22×16×4cm、≤431g；须先跑Revenue Calculator", "只有价格和转化能覆盖新增费率时才做"],
        ["不建议首发", "杯/随行杯 + 托特包 + 本 + 多配件硬盒", "暂不做", "体积、重量、破损、装配和质检同时上升", "P1边界样本不能证明该组合更优"],
    ], columns=["版本", "组合", "适用方向", "体积/重量控制", "判断"])

    gates = pd.DataFrame([
        ["市场容量", "同一细分、同一产品形态、去异常后，旺季平均月销>150", "父体级未通过", "3个完整独立父体4–5月平均约130.7；子体级因4月全空无法精算"],
        ["季节性", "4月与5月均有足够在售/BSR覆盖", "方向性通过", "P1严格同类可比3个，5月BSR中位改善约63%"],
        ["利润", "粗算利润率≥30%", "待样品尺寸与费用", "测包装后用美国站Revenue Calculator；广告、退货另做压力测试"],
        ["FBA体积", "落入预设尺寸/重量档且留包装公差", "待工程样", "必须称重、三边测量；不要用设计稿尺寸代替入仓尺寸"],
        ["文案", "来自同细分热销表达且无高风险侵权", "需求证据部分通过", "上线前做美国商标和版权排查；避免复制独特版式/插画"],
        ["首单", "容量、利润、交期均通过", "仅A可进入小单；B/C更谨慎", "任何一项未过都不批准大货"],
    ], columns=["Gate", "规则", "状态", "下一步"])

    return f"""# 美国教师笔记本选品开发报告 V2

## 一页结论

本项目应从“一个常规感谢礼盒”改成三条独立产品线，不再寻找一套通解。**优先级最高的是 `Funny Things My Students Said` 课堂回忆/幽默记录本**：新增页面截图显示B0FSC72KWB当前30天子体700+、父体903，促销价$11.99，说明它在旺季后仍能销售；但它不是感谢礼盒，必须独立核算。**`Difference Maker`的市场证据也显著增强**：B0D6YCG6ZQ历史文件确认父体B0F59WYZLS在2026年4月/5月估值570/1,095；29个导出子体中有12个Difference Maker，5月7个可见子体档位合计600，黑色款200最高。父体同时混有Leader和Team，仍不能把1,095当作单一款式销量。教师直接感谢款B0F9PZ6WYG当前30天仅13，更符合“旺季强、平季仍有尾部销量”的判断。**原多配件教师感谢礼盒不再作为首发主项目**：完整覆盖4–5月的3个独立父体平均月销约130.7，低于150标准；子体4月销量又全部空白，无法提供更强的通过证据。

{table(decision)}

## 决策口径与证据边界

- 市场：美国站；重点观察2026年4–5月教师感谢周和学年末窗口。
- P1只回答“单人教师感谢笔记本/Journal礼盒”的容量、形态与组合；P2只回答教师本型和文案；P3只回答通用感谢语言能否跨场景。
- 40个候选ASIN均已补齐文件，P3额外文件B0GHQZXNJ1因不在候选池而排除。
- `子体销量`按自然月内最大非空快照做方向筛选，不把重复日期相加，也不视为Amazon后台订单。
- 空白销量不是0；BSR只作相对需求代理，不能直接换算订单。
- 同一父体或近似曲线在未去重前不能作为多个独立成功样本。

## 三个方向的市场证据

下表保留所有相关样本，包括没有销量快照但有BSR/价格的行，避免只展示胜者。B0H2YFGT3G在5月没有可用行，因此未进入表内。

{table(evidence_view)}

### 解释

1. A方向有一个远强于其他样本的头部ASIN，说明题材成立，但也提示集中度风险；不能用单个5,000快照代表整个细分的平均销量。
2. B方向在多个Notebook/Journal形态上出现需求信号，$9.99附近最常见；B0D1Y1G5PK与B0DD7JLZKY曲线近似，去重前不能合计为两个独立成功。
3. C方向直接、明确，但现有两个样本的可见估值仅100和50，适合作为旺季小批量线，而不是全年均匀需求款。
4. 补充查竞品历史后，完整覆盖4–5月的独立父体只有3个：B0CZ98JRG3、B0CZ1146RK和B0GFGTB6K9。去重后两个月平均约130.7，低于150；即使错误地把同父体的两个B1ykin子体分开计算也只有143.5。子体4月销量全部空白，因此结论是“父体级未通过、子体级无法精算”，不支持大货。

## 补充页面截图及销售历史带来的更新

| ASIN | 方向 | 当前30天销量 | 当前售价 | FBA费 | 包装尺寸/重量 | 变体与判断 |
|---|---|---:|---:|---:|---|---|
| B0FSC72KWB | Funny Things My Students Said | 父体903；子体700+ | $11.99（页面显示典型价$14.99） | $4.05 | 7.9×4.7×1.0 in；0.44 lb | 1个变体；可直接证明该子体当前仍有强需求 |
| B0D6YCG6ZQ | Difference Maker | 父体648；子体N/A | $11.99 | $3.81 | 8.3×6.2×0.7 in；0.62 lb | 30个变体；只证明父体/主题成立，不能判定单色单文案销量 |
| B0F9PZ6WYG | Teacher Appreciation | 父体13；子体N/A | $7.99 | $3.24 | 7.9×4.8×0.9 in；0.44 lb | 1个变体；旺季后仍售但体量较低 |

截图为2026年7月16日前后页面快照，和自然月Keepa数据口径不同，不能直接相加。它们的价值在于补充当前页面状态、包装工程基准和旺季后销量：A方向获得强子体证据；B方向获得强父体证据但必须做变体拆分；C方向更明确地呈现季节回落。

页面流量词也修正了文案判断：B0FSC72KWB的主要自然流量来自`teacher gifts`、`teacher appreciation gifts`、`teacher gifts for women`和`teacher gift`，说明封面题材负责差异化，Listing场景词负责承接礼赠搜索；B0D6YCG6ZQ可见`you make a difference gifts`自然词；B0F9PZ6WYG主要来自`teacher gifts for women`和`back to school gifts for teachers`。因此不要把搜索词机械地全部印到封面上。

### B0D6YCG6ZQ变体拆分

- 父体：B0F59WYZLS；页面显示30个变体，导出包含29个子体，其中Difference Maker 12个、Leader 12个、Team 5个。
- 父体估值：2026年4月570、5月1,095、6月869、7月截至导出日434。
- Difference Maker可见子体档位：4月3个合计200；5月7个合计600；空白不按0。
- 5月颜色排序：黑色200；粉色100；紫色100；鼠尾草绿、棕色、海军蓝、绿松石各50。目标ASIN B0D6YCG6ZQ是鼠尾草绿，5月为50。
- B0D1Y1G5PK、B0D6YCG6ZQ和B0DD7JLZKY已确认属于同一父体与同一Difference Maker款型，今后容量统计必须去重；产品设计可借鉴题材与颜色结构，但不能把三个ASIN当三个独立爆款。

## 市场热词与短句设计

短句只从当前美国站候选样本中有可核对数据的表达升级，不凭主观造句。借鉴的是市场语义和使用场景，不复制独特字体、排版、插画或完整长文案。

{table(language)}

### 建议的封面层级

- A款：主标题 `Funny Things My Students Said`；副标题只说明用途，例如课堂趣事记录，不再叠加“感谢老师”长句。
- B款：主标题 `Difference Maker`；可在内卡或背面使用 `Never Forget the Difference You Make`，但首图保持短句清晰。
- C款：封面优先突出`Teacher`与一条简短感谢信息；`teacher gifts for women`、`back to school gifts for teachers`放在Listing承接，不印成封面句。
- 不建议首发：`Because of You`、自创长诗、同时塞入teacher/mentor/coworker/nurse等多人群词。人群混用会削弱点击和礼赠场景。

## 产品组合：先按市场核心，再倒推FBA

P1严格同类8个组合全部包含“笔记本+笔”；卡片2/8、便签2/8，吊饰、亚克力、替芯各1/8。市场共同核心是本+笔，其他组件只能作为轻量场景强化，不能默认越多越好。

{table(combo)}

### 推荐SKU组合

- A1（首发）：皮革或硬壳记录本单本，按$11.99促销价与$14.99常规价两档核算；是否加笔做A/B成本版本。新增截图已经给出可比包装7.9×4.7×1.0英寸、0.44磅和FBA费$4.05。
- B1（首发候选）：黑色A5螺旋本+笔+卡，主文案`Difference Maker`；先围绕$11.99单本市场锚点核算，再判断礼赠组合能否支撑$12.99–15.99。粉色/紫色作为第二批颜色，鼠尾草绿暂不作为首发主色。可比包装8.3×6.2×0.7英寸、0.62磅、FBA费$3.81。
- B2（通过后）：B1+薄书签或替芯+折叠盒，不加杯子和大亚克力。
- C1（旺季小单）：本+笔+Thank You卡，视觉突出teacher，避免把礼盒做成通用人群杂糅款。

## FBA与利润倒推

尺寸和重量目标是工程控制线，不是Amazon已确认费率。每个样品必须用最终包装实测三边和毛重，再放入美国站Revenue Calculator。测算时至少做售价、Coupon、广告、退货和入仓尺寸上浮的压力测试；粗算利润率低于30%直接过滤。

{table(gates)}

### 算价情景

1. 基准：目标售价、实测FBA费、当前采购/包装/头程，利润率≥30%。
2. 压力：售价下调10%或加Coupon，同时广告占比上升；若利润率跌破30%，先减组件/减体积，不用虚高售价救模型。
3. 包装上浮：三边和重量各留量产公差；一旦跨费率档，重新核价。

## 图案与视觉方向

- A课堂回忆款：黑板深绿/奶油白、手写粉笔感、小型引号或对话气泡；强调“有趣记录”，不做传统感谢花束。
- B Difference Maker款：深蓝/酒红/暖棕PU，低饱和金色点缀；可用星光、细线光芒、抽象上升路径，面向teacher/mentor/coach时用可替换小卡区分人群。
- C Thank You Teacher款：苹果红只作点缀，搭配米白、鼠尾草绿或海军蓝；图案选铅笔、书页、小苹果或花枝中的1–2种，避免元素堆满。
- 结构统一：首图先看清“本+笔+卡/盒”的数量关系；文字占封面主视觉，图案服务于场景，不抢短句。

## 上市节奏与止损

1. 先用A方向做独立小单，按$11.99促销价与$14.99常规价两档验证纸张、装订、封面工艺和转化；不与感谢礼盒共用父体。
2. 同步做B1与C1工程样，记录最终包装尺寸、重量、FBA估算和利润率；只保留≥30%的组合。
3. B方向完成父体去重和商标排查后再决定首单；C方向围绕下一次教师感谢周/学年末备货，平季只作为尾部销售，不按全年均匀销量下单。
4. 原礼盒主方向已按父体级初判未达150，停止作为首发项目；除非未来出现更多独立同类父体且重新计算后超过150，否则不恢复大货评审。
5. 上架后以点击率、转化率、广告后利润、退货原因和库存周转做两周/四周复盘；任何SKU不因“文案好听”自动补货。

## 当前最可能改变决策的缺口

- 原礼盒子体4月销量仍全部空白，但父体级结果已经不足以支持首发，不再继续投入大量时间补数。
- A方向仍需确认强势子体700+是否持续，并完成准确成本和商标排查。
- 最终包装尺寸、毛重与Revenue Calculator结果：可能使推荐组合从礼盒退回轻量平装款。
- A方向5,000估值的持续性：需看前后自然月、上架时长、评论增长和是否有促销/断货；若只是单一短期爆点，首单量必须下调。
- 美国商标与版权排查：热卖短句可作为市场信号，但不等于可无风险使用。

## 结论

当前最稳妥的开发方式不是把所有感谢词和配件塞进一个礼盒。**建议A课堂记录本进入供应商报价与打样，B Difference Maker黑色款同步打样，C教师直接感谢款暂缓，原多配件感谢礼盒不批准大货。** 下一决策点已经从继续找竞品转为样品尺寸重量、真实FBA费、知识产权排查和30%利润压力测试。

## 数据来源与限制

- 数据截至2026年7月16日；来源为用户提供的40个候选ASIN卖家精灵Keepa替代导出，另排除1个候选表未匹配文件。
- 月度BSR为自然月非空观察点中位数，缺失日不插值；销量为供应商估值快照，不是Amazon后台销量。
- 本报告用于选品方向、组合和补数优先级；不构成商标法律意见，也不替代最终Revenue Calculator结果。
"""


def artifact_payload(report: str, evidence: pd.DataFrame) -> dict:
    chart_data = evidence[evidence["子体销量估值最大值"].notna()].copy()
    chart_data = chart_data[chart_data["类目"].fillna("").str.contains("Notebook|Planner|Writing Pads|Personal Organizers", case=False, regex=True)]
    chart_data = chart_data[["方向", "ASIN", "子体销量估值最大值", "有效售价中位数($)", "BSR中位数"]].sort_values("子体销量估值最大值", ascending=False)
    decision_rows = [
        {"优先级": 1, "方向": "课堂回忆/幽默记录本", "决策": "独立小单", "证据状态": "当前子体700+，证据较强"},
        {"优先级": 2, "方向": "Difference Maker通用感谢", "决策": "黑色优先打样", "证据状态": "父体5月1,095；可见子体合计600"},
        {"优先级": 3, "方向": "Teacher Appreciation季节感谢", "决策": "旺季小批量", "证据状态": "当前30天13，季节回落"},
        {"优先级": 4, "方向": "原笔记本礼盒主形态", "决策": "不批大货", "证据状态": "容量Gate不可计算"},
    ]
    source = {
        "id": "teacher_notebook_p123",
        "label": "美国站教师笔记本P1/P2/P3本地数据集及3张页面补充截图",
        "path": str(MONTHLY),
        "query": {
            "description": "40个候选ASIN按自然月汇总BSR、销量估值快照和价格；另用3张2026-07-16页面截图补充当前30天销量、售价、FBA费、包装尺寸与变体数。",
            "engine": "Python pandas",
            "language": "python",
            "executed_at": "2026-07-16",
            "tables_used": ["local_csv.2026_07_16_p1_p2_p3_monthly_metrics"],
            "filters": ["Amazon US", "month=2026-05", "截图快照=2026-07-16", "P1/P2/P3不混算", "排除候选表未匹配文件", "销量快照不逐日求和", "父体销量不作为子体销量"],
            "metric_definitions": [
                "BSR中位数=自然月内非空BSR观察点中位数",
                "销量估值快照最大值=自然月内非空供应商估值最大值，不等于Amazon后台销量",
                "严格同类Gate=去异常同形态ASIN在4–5月的平均自然月销量大于150",
            ],
            "sql": "SELECT asin, evidence_tier, month, MEDIAN(bsr_rank) AS bsr_median, MAX(child_sales_estimate) AS sales_snapshot_max, MEDIAN(price_usd) AS price_median_usd FROM local_csv.p123_monthly_metrics WHERE month = '2026-05' GROUP BY asin, evidence_tier, month;",
        },
    }
    source2 = {
        "id": "difference_maker_history",
        "label": "B0D6YCG6ZQ查竞品历史销量导出",
        "path": r"C:\Users\Q\Desktop\选品参考\选品竞品库\补充资料1\B0D6YCG6ZQ-product-US-sales-20260716-486508.xlsx",
        "query": {
            "description": "按父体与子体历史月销量拆分Difference Maker、Leader和Team变体，并保留子体销量空白。",
            "engine": "SellerSprite export + Python pandas",
            "language": "python",
            "executed_at": "2026-07-16",
            "tables_used": ["产品历史月销量", "子体历史月销量", "历史月价格"],
            "filters": ["parent=B0F59WYZLS", "2026-04至2026-07", "空白子体销量不按0", "按Style拆分"],
            "metric_definitions": [
                "父体月销量=产品历史月销量中的估值，不能作为单个变体销量",
                "可见子体合计=子体历史月销量非空档位之和，空白不补0",
            ],
        },
    }
    sections = report.split("\n## ")
    blocks = [{"id": "title", "type": "markdown", "body": sections[0].strip()}]
    for index, section in enumerate(sections[1:], start=1):
        heading, body = section.split("\n", 1)
        blocks.append({"id": f"section_{index}", "type": "markdown", "body": f"## {heading}\n{body.strip()}"})
        if heading == "三个方向的市场证据":
            blocks.append({"id": "sales_chart_block", "type": "chart", "chartId": "sales_chart"})
        if heading == "一页结论":
            blocks.append({"id": "decision_table_block", "type": "table", "tableId": "decision_table"})
    return {
        "surface": "report",
        "manifest": {
            "version": 1,
            "surface": "report",
            "title": "美国教师笔记本选品开发报告 V2",
            "description": "基于40个美国站候选ASIN的分方向开发、市场短句、产品组合与FBA倒推方案。",
            "generatedAt": "2026-07-16T16:00:00-07:00",
            "blocks": blocks,
            "charts": [{
                "id": "sales_chart",
                "type": "bar",
                "title": "2026年5月非空销量估值快照",
                "subtitle": "只显示Notebook/Journal相邻类目；数值用于方向筛选，不逐日求和",
                "dataset": "may_direction_signals",
                "encodings": {
                    "x": {"field": "ASIN"},
                    "y": {"field": "子体销量估值最大值"},
                    "color": {"field": "方向"},
                },
                "options": {"orientation": "vertical", "legend": True},
                "sourceId": "teacher_notebook_p123",
            }],
            "tables": [{
                "id": "decision_table",
                "title": "开发方向与当前决策",
                "subtitle": "优先级不等于已批准大货",
                "dataset": "direction_decisions",
                "columns": [
                    {"field": "优先级", "label": "优先级", "type": "number"},
                    {"field": "方向", "label": "方向", "type": "text"},
                    {"field": "决策", "label": "决策", "type": "text"},
                    {"field": "证据状态", "label": "证据状态", "type": "text"},
                ],
                "defaultSort": {"field": "优先级", "direction": "asc"},
                "sourceId": "teacher_notebook_p123",
            }],
            "sources": [source, source2],
        },
        "snapshot": {
            "version": 1,
            "status": "ready",
            "generatedAt": "2026-07-16T16:00:00-07:00",
            "datasets": {
                "may_direction_signals": json.loads(chart_data.to_json(orient="records", force_ascii=False)),
                "direction_decisions": decision_rows,
            },
        },
        "sources": [source, source2],
    }


def main() -> None:
    detail, monthly, evidence = load()
    report = build_report(detail, monthly, evidence)
    REPORT.write_text(report, encoding="utf-8")
    ARTIFACT.write_text(json.dumps(artifact_payload(report, evidence), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(REPORT), "artifact": str(ARTIFACT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
