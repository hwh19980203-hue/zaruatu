from pathlib import Path
import json

OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
datasets = json.loads((OUT / "data" / "report_datasets.json").read_text(encoding="utf-8"))

sources = [
    {
        "id": "src_competitor_list",
        "label": "产品开发知识库：0801店铺和品牌（竞品店铺参考）",
        "path": "raw/feishu/产品开发知识库/0801店铺和品牌（竞品店铺参考）.xlsx",
        "description": "User-provided brand and Amazon seller-page index; 145 rows, 143 unique brands."
    },
    {
        "id": "src_summary",
        "label": "SellerSprite scan summary, July 2026",
        "path": "outputs/competitor_store_research_20260804/data/analysis_summary.json",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "sql": "SELECT * FROM read_json_auto('outputs/competitor_store_research_20260804/data/analysis_summary.json');",
            "description": "Read the validated scan summary produced from the SellerSprite brand scan.",
            "executed_at": "2026-08-04",
            "tables_used": ["outputs/competitor_store_research_20260804/data/analysis_summary.json"],
            "filters": ["marketplace=US", "month=202607", "matchType=3", "variation=Y", "size=1 per brand"],
            "metric_definitions": {
                "successful_brands": "Brands returning code OK divided by 143 unique input brands.",
                "total": "Brand-level listing records reported by the API; may include variants/history and is not unit sales or unique parent ASIN count.",
                "share_in_15.90_29.90": "Share of first-returned discovery samples whose displayed price is between USD 15.90 and USD 29.90 inclusive.",
                "fba_share": "Share of first-returned successful discovery samples marked FBA."
            }
        }
    },
    {
        "id": "src_top_brands",
        "label": "Top retrieved record brands",
        "path": "outputs/competitor_store_research_20260804/data/top_retrieved_record_brands.csv",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/top_retrieved_record_brands.csv') ORDER BY total DESC LIMIT 15;",
            "description": "Read the ranked brand listing-record discovery table.",
            "executed_at": "2026-08-04",
            "tables_used": ["outputs/competitor_store_research_20260804/data/top_retrieved_record_brands.csv"],
            "filters": ["successful SellerSprite result only", "top 15 by retrieved listing-record count"],
            "metric_definitions": {
                "total": "Brand-level listing records reported by SellerSprite; may include variants/history and is not sales or unique parent ASIN count."
            }
        }
    },
    {
        "id": "src_category_mix",
        "label": "Discovery-sample category classification",
        "path": "outputs/competitor_store_research_20260804/data/sample_category_mix.csv",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/sample_category_mix.csv') ORDER BY brands DESC;",
            "description": "Read the keyword-classified theme of one discovery listing per successful brand.",
            "executed_at": "2026-08-04",
            "tables_used": ["outputs/competitor_store_research_20260804/data/sample_category_mix.csv"],
            "filters": ["one returned listing sample per successful brand", "keyword heuristic classification"]
        }
    },
    {
        "id": "src_strategic_samples",
        "label": "Six-store strategic comparison",
        "path": "outputs/competitor_store_research_20260804/data/strategic_store_comparison.csv",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/strategic_store_comparison.csv') ORDER BY share_in_15.90_29.90 DESC;",
            "description": "Read the six-store comparison based on ten returned listing samples per brand.",
            "executed_at": "2026-08-04",
            "tables_used": ["outputs/competitor_store_research_20260804/data/strategic_store_comparison.csv"],
            "filters": ["10 returned listings per selected brand", "discovery sample, not sales-ranked"],
            "metric_definitions": {
                "median_price": "Median displayed price among 10 returned listing samples for the selected brand.",
                "share_in_15.90_29.90": "Fraction of the 10 observed prices between USD 15.90 and USD 29.90 inclusive."
            }
        }
    },
    {
        "id": "src_recommendations",
        "label": "Competitor-store research queue",
        "path": "outputs/competitor_store_research_20260804/data/recommendations.csv",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "sql": "SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/recommendations.csv') ORDER BY priority ASC;",
            "description": "Read the prioritized G1 research queue derived from the validated competitor evidence.",
            "executed_at": "2026-08-04",
            "tables_used": ["outputs/competitor_store_research_20260804/data/recommendations.csv"]
        }
    },
    {
        "id": "src_amazon_business_bts",
        "label": "Amazon Business: Back-to-school procurement",
        "href": "https://business.amazon.com/en/blog/back-to-school-amazon-business",
        "description": "Official Amazon Business context on bulk purchasing and back-to-school supply demand."
    }
]

cards = [
    {
        "id": "card_coverage",
        "dataset": "summary",
        "metrics": [
            {"label": "coverage", "field": "coverage_rate", "format": "percent"},
            {"label": "successful brands", "field": "successful_brands", "format": "number"},
            {"label": "input brands", "field": "input_brands", "format": "number"}
        ],
        "description": "Successful SellerSprite results from the 143-brand input pool.",
        "sourceId": "src_summary"
    },
    {
        "id": "card_records",
        "dataset": "summary",
        "metrics": [
            {"label": "listing records", "field": "successful_total_records_median", "format": "number"},
            {"label": "90th percentile", "field": "successful_total_records_p90", "format": "number"}
        ],
        "description": "Discovery breadth, not sales or unique parent ASIN count.",
        "sourceId": "src_summary"
    },
    {
        "id": "card_target_price",
        "dataset": "summary",
        "metrics": [
            {"label": "USD 15.90–29.90", "field": "share_in_15.90_29.90", "format": "percent"},
            {"label": "sample rows", "field": "sample_n", "format": "number"}
        ],
        "description": "Price-fit share among one discovery sample per successful brand.",
        "sourceId": "src_summary"
    },
    {
        "id": "card_fba",
        "dataset": "summary",
        "metrics": [
            {"label": "FBA share", "field": "fba_share", "format": "percent"},
            {"label": "median rating", "field": "median_rating", "format": "number"}
        ],
        "description": "Observed fulfillment/rating only; not evidence of store-level quality.",
        "sourceId": "src_summary"
    }
]

charts = [
    {
        "id": "chart_top_records",
        "title": "Retrieved listing records by brand",
        "subtitle": "Top 15 among 85 successful brand scans; record count indicates catalog breadth, not sales",
        "type": "bar",
        "dataset": "top_brands",
        "encodings": {
            "x": {"field": "brand", "type": "nominal", "title": "Brand"},
            "y": {"field": "total", "type": "quantitative", "title": "Retrieved listing records"}
        },
        "options": {"orientation": "horizontal", "showLegend": False, "valueLabels": True},
        "sourceId": "src_top_brands"
    },
    {
        "id": "chart_category_mix",
        "title": "Discovery-sample theme mix",
        "subtitle": "Keyword classification of one returned listing per successful brand; directional only",
        "type": "bar",
        "dataset": "category_mix",
        "encodings": {
            "x": {"field": "category", "type": "nominal", "title": "Observed sample theme"},
            "y": {"field": "brands", "type": "quantitative", "title": "Brands"}
        },
        "options": {"orientation": "horizontal", "showLegend": False, "valueLabels": True},
        "sourceId": "src_category_mix"
    }
]

tables = [
    {
        "id": "table_strategic_stores",
        "title": "Six-store operating-model comparison",
        "subtitle": "Ten discovery listings reviewed per brand; prices are observed samples, not portfolio averages",
        "dataset": "strategic_stores",
        "columns": [
            {"field": "brand", "label": "Brand"},
            {"field": "model", "label": "Observed operating model"},
            {"field": "median_price", "label": "Median sample price", "format": "currency"},
            {"field": "price_min", "label": "Min", "format": "currency"},
            {"field": "price_max", "label": "Max", "format": "currency"},
            {"field": "share_in_15.90_29.90", "label": "In target band", "format": "percent"}
        ],
        "defaultSort": {"field": "share_in_15.90_29.90", "direction": "desc"},
        "sourceId": "src_strategic_samples"
    },
    {
        "id": "table_recommendations",
        "title": "Recommended research queue",
        "subtitle": "Prioritized for Amazon US selection; every direction remains pre-G2 until demand and economics are supplied",
        "dataset": "recommendations",
        "columns": [
            {"field": "priority", "label": "Priority"},
            {"field": "direction", "label": "Direction"},
            {"field": "reference_stores", "label": "Reference stores"},
            {"field": "example_carriers", "label": "Carrier examples"},
            {"field": "why_now", "label": "Why it may help"},
            {"field": "do_not_skip", "label": "Required checks"},
            {"field": "decision", "label": "Decision"}
        ],
        "defaultSort": {"field": "priority", "direction": "asc"},
        "sourceId": "src_recommendations"
    }
]

blocks = [
    {"id": "title", "type": "markdown", "body": "# Amazon US 竞品店铺研究：从铺货名单到可执行选品方向"},
    {"id": "exec", "type": "markdown", "body": "## Executive Summary\n\n- **真正值得学的不是某个 SKU，而是商品生成公式：标准载体 × 套装数量 × 人群/节日/场景换皮。** Whaline、TecUnite、Honoson、Jetec 等把相对标准化的杯具、桌面装饰、课堂用品、证件/标签和小型收纳件，通过 12/24/50/100 件装和不同主题扩成产品簇。\n- **建议优先进入两条研究线：课堂问题解决型套装，以及非食品接触的主题派对桌面配件。** 它们更符合轻小、可平铺、低认证、USD 15.90–29.90 和可跨季节复用的方向。\n- **不要复制这些店铺的无边界铺货。** 其优势依赖大量供应链、内容生产和账号运营；我方应只复制可验证的载体与变体逻辑，并在 G2 前补关键词需求、ASIN 销量、Review/BSR、供应链报价和 IP。\n- **本轮结论可用于排研究优先级，不能用于销量、利润或立项判断。** 结构化扫描覆盖 85/143 个品牌，销量、销售额、Review 和 BSR 字段均缺失。"},
    {"id": "metrics", "type": "metric-strip", "cardIds": ["card_coverage", "card_records", "card_target_price", "card_fba"]},
    {"id": "breadth", "type": "markdown", "body": "## 头部品牌呈现“目录工厂”特征\n\n**Jetec、Novabright、Suncalla、LemonRoad、SATINIOR 等拥有非常宽的检索记录覆盖。** 这更像高频上新和跨类目测试能力，而不是精品品牌依靠少量英雄 SKU。图中的数量只能解释为 SellerSprite 返回的 listing 记录广度，不能解释为销量或独立父 ASIN。\n\n**对我方的含义：** 用这些品牌发现载体和主题组合，但不要照搬它们的全目录策略；每个方向仍需父体去重和销量补证。", "sourceId": "src_top_brands"},
    {"id": "top_chart_block", "type": "chart", "chartId": "chart_top_records"},
    {"id": "pattern", "type": "markdown", "body": "## 主题与场景是最常见的扩品引擎\n\n**一品牌一条发现样本的关键词分类中，派对/婚礼/活动主题出现最频繁，课堂/办公/教育其次。** 这不是品牌完整类目占比，但它明确指向了这批竞品池的选品语言：bulk、pack、party、classroom、wedding、gift、decor。\n\n**对我方的含义：** 先选择稳定载体，再寻找可验证主题；优先能跨 wedding、back-to-school、Christmas、patriotic、western、coastal 等多个场景复用的结构。", "sourceId": "src_category_mix"},
    {"id": "category_chart_block", "type": "chart", "chartId": "chart_category_mix"},
    {"id": "models", "type": "markdown", "body": "## 六个重点店铺代表四种可复用模型\n\n**Whaline：主题驱动。** 同一杯具/桌面载体切换 lemon、coastal bachelorette、patriotic 等主题。\n\n**TecUnite：问题解决。** 围绕课堂、办公室与手作的明确任务做套装，例如日历板、铅笔、桌卡夹。\n\n**Jetec、SATINIOR、Honoson：批量装与数量梯度。** 用 24/50/100/150/240 件装抬高客单，但商品本身高度通用。\n\n**Bememo：微社群主题簇。** 围绕 faith / team spirit 等窄人群，通过数量和配色扩变体；值得学聚焦，不应复制具体造型。", "sourceId": "src_strategic_samples"},
    {"id": "strategic_table_block", "type": "table", "tableId": "table_strategic_stores"},
    {"id": "next", "type": "markdown", "body": "## 建议先做两个 G1 小池，不要继续扩竞品名单\n\n1. **课堂问题解决型套装：** 先研究磁性公告栏边条、桌卡/展示夹、课堂组织与隐私用品。它们通常轻小或可平铺，机构买家明确，数量梯度容易形成价值感。Amazon Business 也把 everyday school supplies、classroom organization 和 bulk/wholesale savings 作为当前返校采购重点。\n2. **非食品接触的主题派对桌面配件：** 先研究桌旗卷、桌卡、展示配件和纸质装饰，复用 wedding、Christmas、patriotic、western 等主题；暂不优先杯子等食品接触产品。\n3. **全年 B2B 小件批量装：** 证件/挂绳/标签/小型展示五金可作为去季节化备选，但需证明不只是价格战。\n4. **Faith 微主题：** 只做需求与 IP 观察，不复制具体人物造型或文案。"},
    {"id": "recommend_table_block", "type": "table", "tableId": "table_recommendations"},
    {"id": "questions", "type": "markdown", "body": "## Further Questions\n\n- 哪些方向的核心关键词在过去 24 个月具有稳定需求，而不是一次性节日峰值？\n- 每个方向前 48 个自然结果中，父 ASIN 去重后的销量、Review、上架时间、品牌和广告集中度如何？\n- 目标价 USD 15.90–29.90 下，包装后尺寸、FBA 费用、退货和广告成本能否保留正贡献毛利？\n- 主题图案、短语、人物造型和外观设计是否存在商标、版权或专利边界？"},
    {"id": "caveats", "type": "markdown", "body": "## Caveats and Assumptions\n\n- SellerSprite 结构化扫描仅成功覆盖 85/143 个品牌（59.4%）；33 个触发频率限制，25 个返回未授权。\n- `total` 是接口检索记录数，可能包含变体/历史记录，不是销量、销售额或独立父 ASIN。\n- 每品牌一条发现样本的价格和类目分类仅用于发现方向，不能代表店铺完整价格带或类目结构。\n- 六店对比每店仅检查 10 条返回 listing，且并非销量排序。\n- Amazon 卖家页在本环境返回 503，未用不可验证页面内容补结论。\n- 所有推荐仍停留在 G1 研究优先级；缺少销量、关键词趋势、供应链与 IP 时必须“补数据后再判断”。"}
]

artifact = {
    "surface": "report",
    "manifest": {
        "version": 1,
        "surface": "report",
        "title": "Amazon US 竞品店铺研究：从铺货名单到可执行选品方向",
        "description": "Competitor-store operating-model research for Amazon US product selection.",
        "generatedAt": "2026-08-04T00:00:00-07:00",
        "sources": sources,
        "cards": cards,
        "charts": charts,
        "tables": tables,
        "blocks": blocks
    },
    "snapshot": {
        "version": 1,
        "status": "ready",
        "generatedAt": "2026-08-04T00:00:00-07:00",
        "datasets": datasets
    },
    "sources": sources
}

(OUT / "artifact.json").write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
print(OUT / "artifact.json")
