from pathlib import Path
import json
import pandas as pd


OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
DATA = OUT / "data"

summary = json.loads((DATA / "phase2_summary.json").read_text(encoding="utf-8"))
clusters = pd.read_csv(DATA / "phase2_cluster_mix.csv").round(4).to_dict("records")
flags = pd.read_csv(DATA / "phase2_structure_risk_mix.csv").round(4).to_dict("records")
stores = pd.read_csv(DATA / "竞品产品结构学习矩阵.csv").to_dict("records")
queue = pd.read_csv(DATA / "phase2_candidate_queue.csv").to_dict("records")

sources = [
    {"id": "src_titles", "label": "SellerSprite 85-brand discovery samples", "path": "outputs/competitor_store_research_20260804/data/phase2_title_coding.csv", "description": "One returned listing per successful brand, marketplace US, month 202607; pattern-discovery sample only.", "query": {"engine": "DuckDB", "language": "sql", "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/phase2_title_coding.csv');", "description": "Read the product-title structure coding for 85 successful brand samples.", "executed_at": "2026-08-04", "tables_used": ["outputs/competitor_store_research_20260804/data/phase2_title_coding.csv"], "filters": ["marketplace=US", "month=202607", "one discovery listing per successful brand"]}},
    {"id": "src_stores", "label": "Six-store product-structure learning matrix", "path": "outputs/competitor_store_research_20260804/data/竞品产品结构学习矩阵.csv", "description": "Structured interpretation of six selected stores using local discovery samples and supplemental public product evidence.", "query": {"engine": "DuckDB", "language": "sql", "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/竞品产品结构学习矩阵.csv') ORDER BY priority ASC;", "description": "Read the six-store product-structure learning matrix.", "executed_at": "2026-08-04", "tables_used": ["outputs/competitor_store_research_20260804/data/竞品产品结构学习矩阵.csv"]}},
    {"id": "src_queue", "label": "Phase 2 candidate research queue", "path": "outputs/competitor_store_research_20260804/data/phase2_candidate_queue.csv", "description": "Prioritized G1 research directions; not a procurement or launch approval.", "query": {"engine": "DuckDB", "language": "sql", "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/phase2_candidate_queue.csv') ORDER BY priority ASC;", "description": "Read the prioritized phase 2 G1 research queue.", "executed_at": "2026-08-04", "tables_used": ["outputs/competitor_store_research_20260804/data/phase2_candidate_queue.csv"]}},
    {"id": "src_whaline", "label": "Whaline party-supplies catalog", "href": "https://thewhaline.com/party-supplies/whaline-cups.html", "description": "Public catalog evidence of 50-200+ piece cup packs and theme/occasion variants."},
    {"id": "src_amazon_business", "label": "Amazon Business education procurement", "href": "https://business.amazon.com/en/industries/education", "description": "Official Amazon Business context on bulk buying and classroom/education supplies."},
]

cards = [
    {"id": "card_pack", "dataset": "summary", "metrics": [{"label": "标题明确件数", "field": "explicit_pack_quantity_share", "format": "percent"}, {"label": "显式件数中位数", "field": "pack_count_median_when_explicit", "format": "number"}], "description": "85 个品牌各 1 条发现样本。", "sourceId": "src_titles"},
    {"id": "card_theme", "dataset": "summary", "metrics": [{"label": "节日/场景主题", "field": "theme_or_occasion_share", "format": "percent"}, {"label": "机构问题解决", "field": "institutional_problem_share", "format": "percent"}], "description": "标题关键词编码，用于识别扩品语言。", "sourceId": "src_titles"},
    {"id": "card_price", "dataset": "summary", "metrics": [{"label": "目标价格带", "field": "target_price_share", "format": "percent"}, {"label": "样本数", "field": "sample_n", "format": "number"}], "description": "USD 15.90–29.90，只代表发现样本。", "sourceId": "src_titles"},
    {"id": "card_risk", "dataset": "summary", "metrics": [{"label": "至少一项风险旗标", "field": "risk_any_share", "format": "percent"}], "description": "食品接触、儿童/玩具、电子/电池或尺码/皮肤接触。", "sourceId": "src_titles"},
]

charts = [
    {"id": "chart_clusters", "title": "发现样本的载体结构", "subtitle": "课堂/办公与派对装饰最常见；每品牌仅一条样本", "type": "bar", "dataset": "clusters", "encodings": {"x": {"field": "carrier_cluster", "type": "nominal", "title": "载体结构"}, "y": {"field": "samples", "type": "quantitative", "title": "样本数"}}, "options": {"orientation": "horizontal", "showLegend": False, "valueLabels": True}, "sourceId": "src_titles"},
    {"id": "chart_flags", "title": "扩品机制与风险旗标", "subtitle": "明确件数最普遍；风险旗标不是违规结论", "type": "bar", "dataset": "flags", "encodings": {"x": {"field": "structure_or_risk", "type": "nominal", "title": "结构或风险"}, "y": {"field": "samples", "type": "quantitative", "title": "样本数"}}, "options": {"orientation": "horizontal", "showLegend": False, "valueLabels": True}, "sourceId": "src_titles"},
]

tables = [
    {"id": "table_stores", "title": "六店产品结构学习矩阵", "subtitle": "学习扩品机制，不复制具体商品、图案或全目录", "dataset": "stores", "columns": [{"field": "priority", "label": "优先级"}, {"field": "brand", "label": "品牌"}, {"field": "observed_product_structure", "label": "观察到的结构"}, {"field": "selection_logic", "label": "选品逻辑"}, {"field": "worth_learning", "label": "可借鉴"}, {"field": "avoid", "label": "应避免"}, {"field": "our_use", "label": "我方用法"}, {"field": "evidence_grade", "label": "证据等级"}], "defaultSort": {"field": "priority", "direction": "asc"}, "sourceId": "src_stores"},
    {"id": "table_queue", "title": "下一轮 G1 研究队列", "subtitle": "所有方向仍需需求、父ASIN、单位经济和IP补证", "dataset": "queue", "columns": [{"field": "priority", "label": "优先级"}, {"field": "direction", "label": "方向"}, {"field": "example_carriers", "label": "载体示例"}, {"field": "borrowed_mechanism", "label": "借鉴机制"}, {"field": "why_fit", "label": "适配理由"}, {"field": "avoid_first", "label": "先避开"}, {"field": "next_gate", "label": "下一 Gate"}], "defaultSort": {"field": "priority", "direction": "asc"}, "sourceId": "src_queue"},
]

title = "竞品店铺产品结构研究（二阶段）"
blocks = [
    {"id": "title", "type": "markdown", "body": f"# {title}"},
    {"id": "summary_text", "type": "markdown", "body": "## Executive Summary\n\n- **建议学习四种扩品机制：主题迁移、件数/尺寸梯度、问题解决型套装、微社群分享装。** 这比照搬任何单一 SKU 更可复用。\n- **当前优先级：课堂展示与组织套装 > 非食品接触主题桌面配件 > 全年 B2B 标识与整理小件。** Faith/微社群只观察需求机制，不复制人物、短语或视觉。\n- **明确不做：无边界铺货、低客单纯件数竞争、优先进入食品接触/儿童/电子/尺码重品，以及把季节主题当全年需求。**\n- **本轮只能支持 G1 研究排序。** 85 个品牌各 1 条发现样本不能代表店铺完整结构，更不能支持销量、利润或采购结论。"},
    {"id": "metrics", "type": "metric-strip", "cardIds": ["card_pack", "card_theme", "card_price", "card_risk"]},
    {"id": "structure_text", "type": "markdown", "body": "## 件数和使用场景是这批店铺的共同产品语言\n\n**85 个发现样本中，84.7% 明确写出件数或套装数量，显式件数的中位数为 24；38.8% 带有节日或活动主题，40.0% 带有课堂、学校、办公、组织、隐私或展示等问题词。** 这说明产品价值并非只靠材质，而是靠‘一次为什么要买这么多’和‘在哪个任务中使用’来表达。\n\n**对我方的含义：** 新方向必须能说明目标买家、明确任务与合理件数；只把普通小件增加数量，不足以构成选品逻辑。", "sourceId": "src_titles"},
    {"id": "clusters_chart", "type": "chart", "chartId": "chart_clusters"},
    {"id": "risk_text", "type": "markdown", "body": "## 产品结构机会与合规负担同时出现\n\n**至少 43.5% 的发现样本命中食品接触、儿童/玩具、电子/电池或尺码/皮肤接触中的一项风险旗标。** 旗标不等于违规，但意味着不能只看销量和售价；它会改变测试成本、退货率、认证和供应商证据要求。\n\n**对我方的含义：** 优先保留非电子、非食品接触、无尺码、可平铺或轻小的载体，把杯盘吸管、玩具、蜂鸣器/灯具和服饰配件排到后面。", "sourceId": "src_titles"},
    {"id": "flags_chart", "type": "chart", "chartId": "chart_flags"},
    {"id": "stores_text", "type": "markdown", "body": "## 六家重点店铺提供了不同的扩品模板\n\n**Whaline** 的核心是主题—载体矩阵；**TecUnite** 是任务型课堂/办公套装；**Jetec 与 SATINIOR** 强在件数、尺寸、颜色规格树；**Honoson** 把课堂与 B2B 人群做成批量小件；**Bememo** 用微社群和分享装强化购买理由。\n\n应当复制的是这些结构化机制，而不是它们的具体图案、人物、短语或跨类目铺货规模。", "sourceId": "src_stores"},
    {"id": "stores_table", "type": "table", "tableId": "table_stores"},
    {"id": "queue_text", "type": "markdown", "body": "## 下一步只推进三个可控的小池\n\n1. **课堂展示与组织套装：** 机构买家和任务最清楚，优先非电子、非尖锐、可平铺。\n2. **非食品接触主题桌面配件：** 学习 Whaline 的主题迁移，但避开杯盘吸管和授权图案。\n3. **全年 B2B 标识与整理小件：** 学习件数/尺寸梯度，先证明不是纯价格战。\n\n微社群分享礼物排第四，仅做需求和 IP 观察。"},
    {"id": "queue_table", "type": "table", "tableId": "table_queue"},
    {"id": "gate", "type": "markdown", "body": "## G2 前必须补齐的证据\n\n- 前 48 自然结果父 ASIN 去重后的销量、Review、BSR、上架时间和品牌集中度。\n- 核心关键词 24 个月趋势，区分全年需求、返校旺季和一次性节日峰值。\n- 包装尺寸、FBA、退货、广告和供应链报价后的利润模型。\n- 图案、短语、人物造型、外观设计和专利的 IP 初筛。\n\n任何一项关键证据缺失，都维持‘补数据后再判断’，不进入采购。"},
    {"id": "caveats", "type": "markdown", "body": "## Caveats and Assumptions\n\n- 定量编码来自 85 个成功品牌各 1 条发现样本；只支持模式识别。\n- 六店深挖包含每店 10 个价格样本和 3 个代表商品，并辅以公开页面；并非销量排序或完整目录审计。\n- 标题关键词风险旗标用于排序核查，不代表违规、认证缺失或侵权结论。\n- SellerSprite 的 listing record 广度可能含变体/历史记录，不是销量或独立父 ASIN。"},
]

artifact = {
    "surface": "report",
    "manifest": {"version": 1, "surface": "report", "title": title, "description": "Competitor product-structure research for Amazon US selection.", "generatedAt": "2026-08-04T00:00:00-07:00", "sources": sources, "cards": cards, "charts": charts, "tables": tables, "blocks": blocks},
    "snapshot": {"version": 1, "status": "ready", "generatedAt": "2026-08-04T00:00:00-07:00", "datasets": {"summary": [summary], "clusters": clusters, "flags": flags, "stores": stores, "queue": queue}},
    "sources": sources,
}

(OUT / "phase2_artifact.json").write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
print(OUT / "phase2_artifact.json")
