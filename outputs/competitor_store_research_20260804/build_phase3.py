from pathlib import Path
import json

import nbformat as nbf
import pandas as pd


OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
DATA = OUT / "data"


evidence = pd.DataFrame([
    {"cluster":"50套挂绳+防水证件套","reference_product":"4x3 badge holder with lanyard 50 pack","asin":"B0BYD9VRXR","reference_price":25.95,"monthly_units":800,"reviews":None,"rating":4.7,"market_products":137,"price_fit":"是","evidence_type":"第三方Amazon搜索结果追踪","source_url":"https://www.asinsight.com/report/US/blue-lanyards","source_date":"2026-07","confidence":"中","note":"目标价格带内；组合装优于单独挂绳，但仍是通用品。"},
    {"cluster":"50条基础挂绳","reference_product":"Beebel lanyard 50 pack","asin":"B07GBQMTW4","reference_price":15.98,"monthly_units":None,"reviews":None,"rating":None,"market_products":None,"price_fit":"边界","evidence_type":"第三方Amazon商品转售页","source_url":"https://www.reyzersystems.com/cgi-bin/shop.cgi?i=B07GBQMTW4","source_date":"2026-07-27","confidence":"低-中","note":"价格区间15.98–29.99取下限；仅说明价格，不支持销量。"},
    {"cluster":"多人份婚礼桌旗","reference_product":"6 pack sage green cheesecloth table runner","asin":"B0FRZY324Q","reference_price":16.99,"monthly_units":1000,"reviews":None,"rating":4.8,"market_products":136,"price_fit":"是","evidence_type":"第三方Amazon搜索结果追踪","source_url":"https://www.asinsight.com/report/US/wedding-table-runner","source_date":"2026-06","confidence":"中","note":"该关键词前10月销约1k–4k，但前10均价仅11.48美元，价格战明显。"},
    {"cluster":"课堂隐私隔板24件","reference_product":"24 pcs classroom privacy folders","asin":"B0CQM5VLKT","reference_price":36.20,"monthly_units":None,"reviews":None,"rating":None,"market_products":None,"price_fit":"高于","evidence_type":"公开学校采购记录+公开商品页","source_url":"https://campussuite-storage.s3.amazonaws.com/prod/1559069/7e89ec3e-a8eb-11eb-a0d4-0263a398246d/3023424/dbb48d8c-ade7-11f0-8037-0a58a9feac02/file/Agenda%20for%20Regular%20Meeting.pdf","source_date":"2025-2026","confidence":"中","note":"真实机构采购，但展开约100×33cm，体积重和返校季节性需先测。"},
    {"cluster":"A4网格拉链袋24件","reference_product":"JARLINK/EOOUT 24 pack mesh zipper pouches","asin":"B0821YFJJ9","reference_price":11.98,"monthly_units":None,"reviews":14317,"rating":4.7,"market_products":None,"price_fit":"否","evidence_type":"促销页+公开商品镜像","source_url":"https://slickdeals.net/f/19231885-24-pack-jarlink-zipper-mesh-document-pouch-a4-12-8-9-2-11-98-free-shipping-w-prime-or-on-35","source_date":"2026-02","confidence":"中","note":"成熟强品、评论壁垒高且售价低；不适合作为普通款新进入。"},
    {"cluster":"婚礼桌卡夹30件","reference_product":"30 pcs wire table number holders","asin":"B0F92DRN7J","reference_price":6.98,"monthly_units":None,"reviews":41,"rating":4.4,"market_products":138,"price_fit":"否","evidence_type":"价格追踪+搜索结果追踪","source_url":"https://pricehistory.app/p/30pcs-table-number-holders-wire-place-card-6PxnoFIm","source_date":"2026-07-22","confidence":"中","note":"平均价7.46美元；单独销售远低于目标价格带。"},
    {"cluster":"公告栏边条","reference_product":"60–70ft bulletin board borders","asin":None,"reference_price":8.43,"monthly_units":1652,"reviews":None,"rating":4.9,"market_products":None,"price_fit":"否","evidence_type":"第三方Amazon/批发汇总","source_url":"https://www.accio.com/biz-cheap/cheap-bulletin-board-borders","source_date":"2026-07","confidence":"低","note":"多数头部样本低于9美元；240ft/6卷样本约15.05美元才勉强入带。"},
    {"cluster":"课堂桌面姓名贴","reference_product":"512 pcs name tag stickers","asin":"B0FMQ4X9LL","reference_price":5.99,"monthly_units":1000,"reviews":105,"rating":4.8,"market_products":138,"price_fit":"否","evidence_type":"第三方Amazon搜索结果追踪","source_url":"https://www.asinsight.com/report/US/desk-name-tags","source_date":"2026-07","confidence":"中","note":"高件数仍只有5.99美元，独立SKU价值密度太低。"},
])
evidence.to_csv(DATA / "phase3_product_cluster_evidence.csv", index=False, encoding="utf-8-sig")

decisions = pd.DataFrame([
    {"priority":1,"cluster":"50套挂绳+防水证件套","decision":"条件继续 G1+","demand_evidence":"单样本约800件/月；搜索结果追踪137个商品","price_evidence":"25.95美元，落入目标带","borrow":"挂绳、证件套、插卡形成一站式会议/学校/活动套装","avoid":"单卖挂绳；薄塑料、断扣、异味和长度舒适度投诉","must_verify":"前48父ASIN销量集中度、机构/活动词24月趋势、拉力/扣件/袋厚测试、FBA利润","confidence":"中"},
    {"priority":2,"cluster":"多人份婚礼桌旗","decision":"条件继续 G1+","demand_evidence":"关键词前10约1k–4k/月；6件装样本约1k/月","price_evidence":"6件装16.99美元；前10均价仅11.48美元","borrow":"色系/长度/件数规格树，跨婚礼、生日、baby shower复用","avoid":"单条低价款、纯换色、材质薄透/色差、强季节压货","must_verify":"非婚礼词占比、淡旺季、颜色集中度、洗涤/掉色/尺寸差评、供应链毛利","confidence":"中"},
    {"priority":3,"cluster":"课堂隐私隔板24件","decision":"保留 G1，不升级","demand_evidence":"多份学校采购/报销记录出现privacy folders","price_evidence":"公开采购样本36.20美元，价格可承载","borrow":"明确课堂测试/专注任务，机构一次买全班数量","avoid":"大展开尺寸带来的体积重、纸板耐久、儿童安全文案、返校季库存","must_verify":"折叠包装尺寸、体积重、24月关键词、学校复购、材料/印刷合规","confidence":"中-低"},
    {"priority":4,"cluster":"50条基础挂绳","decision":"只作为组合部件","demand_evidence":"有稳定办公/会议/学校用途","price_evidence":"50件约15.98–29.99美元","borrow":"标准化件数和颜色梯度","avoid":"独立销售进入纯价格战","must_verify":"与防水证件套/插卡组合后的利润和差异点","confidence":"低-中"},
    {"priority":5,"cluster":"婚礼桌卡夹30件","decision":"暂停独立SKU","demand_evidence":"搜索结果多、用途清楚","price_evidence":"样本现价6.98美元、历史均价7.46美元","borrow":"可作为桌面主题套装中的配件","avoid":"独立30件装；金属夹松、底座不稳、刮花","must_verify":"仅在高价值组合包中重新测算","confidence":"中"},
    {"priority":6,"cluster":"公告栏边条","decision":"暂停普通款","demand_evidence":"公开汇总样本月销可达1k+","price_evidence":"多数头部样本低于9美元","borrow":"可作为课堂展示套装的耗材组件","avoid":"单卷/普通图案；低价、版权图案、卷曲和粘贴问题","must_verify":"只有240ft以上机构装或功能型磁性结构才值得复查","confidence":"低"},
    {"priority":7,"cluster":"A4网格拉链袋24件","decision":"避免普通款进入","demand_evidence":"头部公开样本14,317评论、Office Products BSR约728","price_evidence":"24件约11.98–12.59美元","borrow":"颜色分类、标签位、多尺寸组织逻辑","avoid":"普通PVC网格袋；成熟评论壁垒和促销价格战","must_verify":"除非出现专用场景结构创新，否则不再投入","confidence":"中"},
    {"priority":8,"cluster":"课堂桌面姓名贴","decision":"暂停独立SKU","demand_evidence":"样本约1k件/月","price_evidence":"512件仍仅5.99美元","borrow":"可作为课堂套装消耗件","avoid":"独立大量贴纸；低价值密度、图案/字体版权","must_verify":"仅随高客单课堂套装测试","confidence":"中"},
])
decisions.to_csv(DATA / "phase3_gate_decisions.csv", index=False, encoding="utf-8-sig")

price_chart = evidence[["cluster","reference_price","price_fit","confidence","evidence_type","monthly_units","reviews","rating"]].copy()
price_chart["target_floor"] = 15.90
price_chart["target_ceiling"] = 29.90
price_chart.to_csv(DATA / "phase3_reference_prices.csv", index=False, encoding="utf-8-sig")

summary = {
    "generated_at":"2026-08-04",
    "clusters_reviewed":int(len(evidence)),
    "conditional_continue":int(decisions["decision"].str.contains("条件继续").sum()),
    "hold":int(decisions["decision"].str.contains("保留").sum()),
    "pause_or_avoid":int(decisions["decision"].str.contains("暂停|避免").sum()),
    "target_price_fit_count":int(evidence["price_fit"].isin(["是","边界"]).sum()),
    "seller_sprite_status":"keyword and trend endpoints returned ERROR_UNAUTHORIZED on 2026-08-04",
}
(DATA / "phase3_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

report = """# 竞品店铺产品簇下钻研究（三阶段）

## Executive Summary

- **真正值得继续的只剩两个产品簇：50套挂绳+防水证件套，以及多人份婚礼桌旗。** 两者都有可观察需求且能进入15.90–29.90美元价格带，但目前只到G1+，还不能采购。
- **课堂隐私隔板有真实机构采购场景，但因体积重、纸板耐久和返校季节性，暂不升级。** 必须先拿到折叠包装尺寸和运费。
- **独立桌卡夹、公告栏边条、网格拉链袋和桌面姓名贴应暂停。** 它们多数落在6–13美元，成熟强品评论壁垒或低价竞争明显；只能作为高价值套装组件。
- **SellerSprite关键词/趋势接口本轮返回未授权。** 因此第三方月销只能作为方向性信号，任何销量和趋势结论都不能视为正式Gate证据。

## 优先级发生了什么变化

第二阶段认为“课堂组织”和“主题桌面”整体值得研究；第三阶段下钻后发现，同一大方向内部差异很大。课堂用品中，姓名贴和公告栏边条价值密度过低，隐私隔板又受体积重限制；主题桌面中，桌卡夹价格过低，而多人份桌旗能以件数和色系进入目标价格带。

因此，后续不再以大类目推进，而以两个具体产品簇推进：**会议/活动证件套装**和**多人份色系桌旗**。

## 条件继续：50套挂绳+防水证件套

公开Amazon搜索结果追踪中，一个50套证件套+挂绳样本售价25.95美元、月销约800件、评分4.7；而单独50条基础挂绳约15.98美元起。组合装比单卖挂绳更能解释目标价格。

应借鉴一站式活动套装，而不是简单增加挂绳数量。下一步必须核查前48父ASIN、扣件拉力、塑料袋厚度与气味、挂绳舒适度、机构关键词和FBA利润。

## 条件继续：多人份婚礼桌旗

公开搜索结果追踪显示，“wedding table runner”约有136个被追踪商品，前10估算月销约1k–4k，前10均价仅11.48美元；其中6件装样本售价16.99美元、月销约1k。需求存在，但普通单条款已经进入低价竞争。

可研究6/8/10件装、色系组合和长度规格；不要做单条纯换色。必须验证淡旺季、非婚礼使用占比、颜色集中度、尺寸/掉色/薄透差评和供应链毛利。

## 保留观察：课堂隐私隔板24件

公开学校采购记录多次出现privacy folders，说明机构任务是真实的；24件产品公开采购样本约36.20美元。但商品展开尺寸约100×33厘米，体积重、纸板强度和折叠包装可能直接吞掉利润。

没有包装尺寸和报价前不升级。若折叠后仍然过大，直接停止；不因为机构采购场景而忽略物流。

## 暂停或降级为套装组件

- 婚礼桌卡夹30件：样本现价6.98美元，历史均价7.46美元。
- 公告栏边条：多数公开头部样本低于9美元，240英尺机构装才勉强进入价格带。
- A4网格拉链袋24件：约11.98–12.59美元，公开强品超过14k评论，成熟度高。
- 桌面姓名贴：512件样本仍只有5.99美元。

这些产品的用途并不差，但独立SKU价值密度不足。可以做套装组件，不能继续当主产品研究。

## 下一步 Gate

1. 为“50套挂绳+防水证件套”导出前48自然结果和24个月关键词趋势，完成父ASIN去重、销量集中度和评论门槛。
2. 为“6/8/10件婚礼桌旗”分别导出前48结果，比较件数、颜色、长度、月销、价格与Review。
3. 向供应链询价三个包装方案：证件套装、6件桌旗、24件隐私隔板；必须包含装箱尺寸、毛重、MOQ和质检标准。
4. SellerSprite授权恢复前，所有月销结论维持“第三方方向性证据”，不进入G2。

## Further Questions

- 证件套装的销量是否集中在少数强品，还是低Review新品也能出单？
- 桌旗需求能否跨婚礼、生日、baby shower和家居，而不只依赖婚礼旺季？
- 隐私隔板折叠包装后的体积重是否能支持目标毛利？

## Caveats and Assumptions

- 本轮数字来自公开搜索结果追踪、价格追踪、商品镜像和学校采购记录；来源权威性低于卖家精灵原始导出。
- 不同来源的“月销”口径可能不同，不能直接汇总或推算市场规模。
- 采购记录只能证明发生过机构购买，不能代表Amazon市场总体销量。
- 价格是公开页面快照，可能随优惠和变体变化。
"""
(OUT / "阶段3_竞品产品簇下钻研究.md").write_text(report, encoding="utf-8")

nb = nbf.v4.new_notebook()
nb["cells"] = [
    nbf.v4.new_markdown_cell("# 竞品店铺产品簇下钻研究（三阶段）\n\n## tl;dr\n条件继续两个产品簇：50套挂绳+防水证件套、多人份婚礼桌旗；隐私隔板保留G1；其余普通款暂停。"),
    nbf.v4.new_markdown_cell("## Context & Methods\n\n### Key Assumptions\n- Amazon US目标价带为USD 15.90–29.90。\n- SellerSprite关键词/趋势接口本轮未授权。\n- 第三方月销只作方向性信号，不作为正式市场规模。"),
    nbf.v4.new_code_cell("from pathlib import Path\nimport json\nimport pandas as pd\nDATA=Path(r'D:\\选品\\zaruatu\\outputs\\competitor_store_research_20260804\\data')\nevidence=pd.read_csv(DATA/'phase3_product_cluster_evidence.csv')\ndecisions=pd.read_csv(DATA/'phase3_gate_decisions.csv')\nsummary=json.loads((DATA/'phase3_summary.json').read_text(encoding='utf-8'))\nsummary"),
    nbf.v4.new_markdown_cell("## Data\n\n### 1. 证据粒度与完整性"),
    nbf.v4.new_code_cell("pd.DataFrame({\n 'rows':[len(evidence)], 'unique_clusters':[evidence.cluster.nunique()],\n 'price_complete':[evidence.reference_price.notna().mean()],\n 'monthly_units_complete':[evidence.monthly_units.notna().mean()],\n 'reviews_complete':[evidence.reviews.notna().mean()],\n 'medium_or_better_confidence':[evidence.confidence.isin(['中','中-低','中-高']).mean()]\n})"),
    nbf.v4.new_markdown_cell("## Results\n\n### 2. 参考价格与目标价格带"),
    nbf.v4.new_code_cell("evidence[['cluster','reference_price','price_fit','monthly_units','reviews','confidence']].sort_values('reference_price',ascending=False)"),
    nbf.v4.new_markdown_cell("### 3. Gate决策"),
    nbf.v4.new_code_cell("decisions[['priority','cluster','decision','price_evidence','must_verify','confidence']].sort_values('priority')"),
    nbf.v4.new_markdown_cell("## Takeaways\n\n- 继续：50套证件挂绳组合、多件桌旗。\n- 保留但不升级：24件课堂隐私隔板。\n- 暂停普通款：桌卡夹、公告栏边条、网格袋、姓名贴。\n- SellerSprite授权恢复并完成前48父ASIN与24个月趋势前，不进入G2。"),
]
nb["metadata"]["kernelspec"]={"display_name":"Python 3","language":"python","name":"python3"}
nb["metadata"]["language_info"]={"name":"python","version":"3"}
nb_path=OUT/"阶段3_竞品产品簇下钻分析.ipynb"
nbf.write(nb,nb_path)

print(json.dumps({"summary":summary,"files":[str(DATA/'phase3_product_cluster_evidence.csv'),str(DATA/'phase3_gate_decisions.csv'),str(OUT/'阶段3_竞品产品簇下钻研究.md'),str(nb_path)]},ensure_ascii=False,indent=2))
