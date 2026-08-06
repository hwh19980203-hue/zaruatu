from pathlib import Path
import json
import pandas as pd

OUT=Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
DATA=OUT/"data"
summary=json.loads((DATA/"phase3_summary.json").read_text(encoding="utf-8"))
evidence=pd.read_csv(DATA/"phase3_product_cluster_evidence.csv").fillna("").to_dict("records")
decisions=pd.read_csv(DATA/"phase3_gate_decisions.csv").fillna("").to_dict("records")
prices=pd.read_csv(DATA/"phase3_reference_prices.csv").fillna("").to_dict("records")

src_extract={"id":"src_phase3","label":"Phase 3 public evidence extraction","path":"outputs/competitor_store_research_20260804/data/phase3_product_cluster_evidence.csv","description":"Eight product-cluster evidence rows extracted from public Amazon trackers, product mirrors, and procurement records; SellerSprite keyword endpoints were unavailable.","query":{"engine":"DuckDB","language":"sql","sql":"SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/phase3_product_cluster_evidence.csv');","description":"Read the reviewed product-cluster evidence extraction.","executed_at":"2026-08-04","tables_used":["outputs/competitor_store_research_20260804/data/phase3_product_cluster_evidence.csv"],"filters":["Amazon US or US procurement evidence","target directions from Phase 2"]}}
src_decision={"id":"src_decisions","label":"Phase 3 Gate decisions","path":"outputs/competitor_store_research_20260804/data/phase3_gate_decisions.csv","description":"Gate decisions derived from reviewed public evidence and the USD 15.90–29.90 target band.","query":{"engine":"DuckDB","language":"sql","sql":"SELECT * FROM read_csv_auto('outputs/competitor_store_research_20260804/data/phase3_gate_decisions.csv') ORDER BY priority ASC;","description":"Read the Phase 3 Gate decision table.","executed_at":"2026-08-04","tables_used":["outputs/competitor_store_research_20260804/data/phase3_gate_decisions.csv"]}}
sources=[src_extract,src_decision,
 {"id":"src_lanyard","label":"ASInsight blue-lanyards Amazon US tracker","href":"https://www.asinsight.com/report/US/blue-lanyards","description":"July 2026 third-party search-result tracking used for directional units, price, rating, and product-count evidence."},
 {"id":"src_runner","label":"ASInsight wedding-table-runner Amazon US tracker","href":"https://www.asinsight.com/report/US/wedding-table-runner","description":"June 2026 third-party search-result tracking used for directional units, price, rating, and product-count evidence."},
 {"id":"src_privacy","label":"Public school procurement record","href":"https://campussuite-storage.s3.amazonaws.com/prod/1559069/7e89ec3e-a8eb-11eb-a0d4-0263a398246d/3023424/dbb48d8c-ade7-11f0-8037-0a58a9feac02/file/Agenda%20for%20Regular%20Meeting.pdf","description":"Public school expenditure evidence for classroom privacy folders."},
 {"id":"src_mesh","label":"24-pack mesh pouch public price evidence","href":"https://slickdeals.net/f/19231885-24-pack-jarlink-zipper-mesh-document-pouch-a4-12-8-9-2-11-98-free-shipping-w-prime-or-on-35","description":"February 2026 public price snapshot for a 24-pack A4 mesh pouch set."}
]

cards=[
 {"id":"card_continue","dataset":"summary","metrics":[{"label":"条件继续","field":"conditional_continue","format":"number"}],"description":"进入G1+，尚未进入采购或G2。","sourceId":"src_decisions"},
 {"id":"card_hold","dataset":"summary","metrics":[{"label":"保留G1","field":"hold","format":"number"}],"description":"需求场景存在，但关键物流证据缺失。","sourceId":"src_decisions"},
 {"id":"card_pause","dataset":"summary","metrics":[{"label":"暂停/避免","field":"pause_or_avoid","format":"number"}],"description":"独立SKU价值密度或竞争结构不合适。","sourceId":"src_decisions"},
 {"id":"card_pricefit","dataset":"summary","metrics":[{"label":"价格带适配样本","field":"target_price_fit_count","format":"number"},{"label":"评估产品簇","field":"clusters_reviewed","format":"number"}],"description":"参考价落入或触及USD 15.90–29.90。","sourceId":"src_phase3"}
]
charts=[{"id":"chart_prices","title":"八个产品簇的公开参考价","subtitle":"公开页面快照；灰色目标带边界以数据列保留，价格不等于成交价或利润","type":"bar","dataset":"prices","encodings":{"x":{"field":"cluster","type":"nominal","title":"产品簇"},"y":{"field":"reference_price","type":"quantitative","title":"参考价（USD）"}},"options":{"orientation":"horizontal","showLegend":False,"valueLabels":True},"sourceId":"src_phase3"}]
tables=[
 {"id":"table_decisions","title":"产品簇Gate决策","subtitle":"按优先级排序；销量与趋势未获正式SellerSprite原始数据","dataset":"decisions","columns":[{"field":"priority","label":"优先级"},{"field":"cluster","label":"产品簇"},{"field":"decision","label":"判断"},{"field":"demand_evidence","label":"需求证据"},{"field":"price_evidence","label":"价格证据"},{"field":"borrow","label":"可借鉴"},{"field":"avoid","label":"应避免"},{"field":"must_verify","label":"升级前必须验证"},{"field":"confidence","label":"置信度"}],"defaultSort":{"field":"priority","direction":"asc"},"sourceId":"src_decisions"},
 {"id":"table_evidence","title":"公开证据明细","subtitle":"八个产品簇；空值表示公开页面未提供，不作推算","dataset":"evidence","columns":[{"field":"cluster","label":"产品簇"},{"field":"asin","label":"ASIN"},{"field":"reference_price","label":"参考价","format":"currency"},{"field":"monthly_units","label":"方向性月销"},{"field":"reviews","label":"Review"},{"field":"rating","label":"评分"},{"field":"market_products","label":"追踪商品数"},{"field":"evidence_type","label":"来源类型"},{"field":"confidence","label":"置信度"},{"field":"note","label":"解释"}],"defaultSort":{"field":"reference_price","direction":"desc"},"sourceId":"src_phase3"}
]
title="竞品产品簇下钻：两个条件继续，四个暂停"
blocks=[
 {"id":"title","type":"markdown","body":f"# {title}"},
 {"id":"exec","type":"markdown","body":"## Executive Summary\n\n- **条件继续两个产品簇：50套挂绳+防水证件套、多人份婚礼桌旗。** 两者有可观察需求且能进入目标价格带，但仍停留G1+。\n- **课堂隐私隔板只保留G1。** 机构采购场景真实，但体积重、耐久与返校季节性尚未验证。\n- **独立桌卡夹、公告栏边条、网格拉链袋和桌面姓名贴暂停。** 公开参考价多在6–13美元，或已有成熟强品壁垒。\n- **SellerSprite关键词和趋势接口返回未授权。** 第三方月销只能作为方向性信号，不允许据此进入G2或采购。"},
 {"id":"metricstrip","type":"metric-strip","cardIds":["card_continue","card_hold","card_pause","card_pricefit"]},
 {"id":"shift","type":"markdown","body":"## 大方向内部出现明显分化\n\n第二阶段的‘课堂组织’和‘主题桌面’只是研究方向。下钻到具体载体后，普通姓名贴、公告栏边条和桌卡夹的价值密度不足；网格袋虽有需求，但头部Review和促销价格形成成熟壁垒。真正保留下来的是能以**完整任务套装**或**多人份规格**抬升客单的产品。\n\n**对选品的含义：** 后续不再按大类目推进，只按具体产品簇推进。"},
 {"id":"price_text","type":"markdown","body":"## 价格带淘汰了大部分普通载体\n\n公开参考价中，50套证件挂绳组合为25.95美元，6件桌旗为16.99美元；课堂隐私隔板公开采购样本为36.20美元。其余普通桌卡夹、公告栏边条、网格袋和姓名贴多低于15.90美元。\n\n图中价格来自不同公开页面快照，只用于判断价值密度，不能解释为统一口径的成交价或利润。","sourceId":"src_phase3"},
 {"id":"price_chart","type":"chart","chartId":"chart_prices"},
 {"id":"lanyard","type":"markdown","body":"## 证件套装优于单卖挂绳\n\n50套挂绳+防水证件套样本售价25.95美元、方向性月销约800件、评分4.7；单独50条挂绳约15.98美元起。组合装更能说明会议、学校和活动买家的完整任务。\n\n**下一步：** 核查前48父ASIN集中度、扣件拉力、袋厚与气味、佩戴舒适度、机构关键词和FBA利润。","sourceId":"src_lanyard"},
 {"id":"runner","type":"markdown","body":"## 多人份桌旗有需求，但单条款已低价化\n\n第三方追踪显示wedding table runner约136个商品，前10方向性月销约1k–4k，前10均价仅11.48美元；其中6件装样本为16.99美元、约1k件/月。\n\n**下一步：** 只研究6/8/10件装、长度和色系组合；验证淡旺季、颜色集中度、薄透/掉色/尺寸差评及利润。","sourceId":"src_runner"},
 {"id":"privacy","type":"markdown","body":"## 隐私隔板的需求真实，但物流可能否决项目\n\n公开学校采购记录多次出现privacy folders；24件采购样本约36.20美元。与此同时，产品展开尺寸大，纸板强度与折叠包装会直接影响体积重和退货。\n\n**下一步：** 没有包装尺寸、毛重和报价前不升级；若体积重不支持利润，直接停止。","sourceId":"src_privacy"},
 {"id":"decision_text","type":"markdown","body":"## Gate判断把四个普通款降级为组件\n\n桌卡夹、公告栏边条、网格袋和姓名贴并非没有需求，而是独立SKU价格过低或成熟度过高。它们可以进入高价值套装BOM，不应继续作为主产品开发。"},
 {"id":"decision_table","type":"table","tableId":"table_decisions"},
 {"id":"next","type":"markdown","body":"## Recommended Next Steps\n\n1. 导出‘50套挂绳+防水证件套’前48自然结果与24个月关键词趋势。\n2. 分别导出6/8/10件桌旗前48结果，比较件数、颜色、长度、销量、价格和Review。\n3. 向供应链索取三套包装报价：证件套装、6件桌旗、24件隐私隔板；必须含装箱尺寸、毛重、MOQ与质检标准。\n4. SellerSprite授权恢复前，所有月销保持方向性标签，不进入G2。"},
 {"id":"questions","type":"markdown","body":"## Further Questions\n\n- 证件套装是否由少数头部ASIN垄断，低Review新品是否能出单？\n- 桌旗能否跨婚礼、生日、baby shower和家居场景，降低婚礼季节性？\n- 隐私隔板折叠后的体积重能否支持目标贡献毛利？"},
 {"id":"caveats","type":"markdown","body":"## Caveats and Assumptions\n\n- 月销来自第三方搜索追踪，不同来源口径不可汇总为市场规模。\n- 采购记录只能证明机构购买发生过，不能代表Amazon总体需求。\n- 价格为公开页面快照，可能受优惠、时间和变体影响。\n- 本轮缺少SellerSprite正式关键词、趋势和前48父ASIN数据，因此总体评估为‘可分享但必须带 caveat’。"},
 {"id":"evidence_text","type":"markdown","body":"## Supporting Evidence\n\n下表保留每个产品簇的ASIN、参考价、公开销量/Review字段、来源类型和置信度。空值表示来源未提供，未做推算。"},
 {"id":"evidence_table","type":"table","tableId":"table_evidence"}
]
artifact={"surface":"report","manifest":{"version":1,"surface":"report","title":title,"description":"Phase 3 product-cluster Gate research for Amazon US selection.","generatedAt":"2026-08-04T00:00:00-07:00","sources":sources,"cards":cards,"charts":charts,"tables":tables,"blocks":blocks},"snapshot":{"version":1,"status":"ready","generatedAt":"2026-08-04T00:00:00-07:00","datasets":{"summary":[summary],"prices":prices,"decisions":decisions,"evidence":evidence}},"sources":sources}
(OUT/"phase3_artifact.json").write_text(json.dumps(artifact,ensure_ascii=False,indent=2),encoding="utf-8")
print(OUT/"phase3_artifact.json")
