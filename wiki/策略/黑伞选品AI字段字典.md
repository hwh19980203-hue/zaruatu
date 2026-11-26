---
title: 黑伞选品 AI 字段字典
status: draft
tags:
  - 黑伞
  - 选品AI
  - 字段字典
  - 数据规范
related:
  - 黑伞选品AI产品初步方案
  - 黑伞选品AI候选品分析模板
---

# 黑伞选品 AI 字段字典

> 用途：统一候选 ASIN 导入、AI 分析、查重、利润测算和审核流中的字段口径。  
> 原则：字段名称尽量使用英文 `snake_case`，便于后续脚本、表格和系统处理；中文含义在本字典中解释。

---

## 1. 字段使用规则

### 1.1 字段命名

- 使用小写英文和下划线，例如 `target_asin`、`current_price`。
- 布尔字段用 `is_` / `has_` 开头，例如 `is_seasonal`、`has_variants`。
- 时间字段用 `_date` 或 `_time` 结尾，例如 `analysis_date`、`launch_date`。
- 金额字段默认保留币种字段，例如 `current_price` + `currency`。

### 1.2 数据状态

每个重要结论都应区分数据状态：

| 状态 | 含义 |
|---|---|
| raw | 原始数据，来自插件、前台、ERP、供应商 |
| ai_inferred | AI 推断，未经人工确认 |
| human_verified | 人工已确认 |
| missing | 缺失 |
| not_applicable | 不适用 |

### 1.3 决策状态

| 状态 | 含义 |
|---|---|
| new | 新建候选 |
| coarse_screening | 粗筛中 |
| coarse_passed | 粗筛通过 |
| fine_screening | 细筛中 |
| wait_supplier | 等待供应商报价 |
| wait_ip_check | 等待侵权检查 |
| wait_profit_check | 等待利润测算 |
| wait_review | 等待审核 |
| approved | 通过 |
| paused | 暂缓 |
| rejected | 放弃 |
| archived | 归档 |

---

## 2. 候选品基础字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| candidate_id | 候选品编号 | string | 是 | 人工 / 系统 | 例如 `HS-20260709-001` |
| analysis_date | 分析日期 | date | 是 | 系统 | YYYY-MM-DD |
| analyst | 分析人 | string | 是 | 人工 | 开发员或负责人 |
| status | 当前状态 | enum | 是 | 人工 / 系统 | 使用决策状态枚举 |
| source_type | 机会来源 | enum | 是 | 人工 | hot_new / store_tracking / keyword_search / cross_site / seasonal / manual |
| source_note | 来源说明 | string | 否 | 人工 | 记录来源链接、截图、榜单等 |
| marketplace | 站点 | enum | 是 | 人工 / 数据 | US / UK / CA / DE / FR |
| target_asin | 候选 ASIN | string | 是 | 插件 / 人工 | 子体 ASIN |
| parent_asin | 父体 ASIN | string | 否 | 插件 / 人工 | 多变体时使用 |
| product_url | 商品链接 | url | 否 | 人工 / 插件 | Amazon 前台链接 |
| product_title | 商品标题 | string | 是 | 前台 / 插件 | 原始标题 |
| brand | 品牌 | string | 否 | 前台 / 插件 | 用于品牌风险判断 |
| category_path | 类目路径 | string | 否 | 前台 / 插件 | 建议保留完整路径 |
| category_root | 一级类目 | string | 否 | 前台 / 插件 | 用于类目阈值 |
| image_url | 主图链接 | url | 否 | 前台 / 插件 | 可用于图片相似判断 |
| currency | 币种 | enum | 是 | 人工 / 数据 | USD / GBP / CAD / EUR |

---

## 3. 市场与粗筛字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| current_price | 当前售价 | number | 是 | 前台 / 插件 | 用于价格门槛 |
| list_price | 划线价 | number | 否 | 前台 / 插件 | 可判断折扣 |
| review_count | 评论数 | integer | 是 | 前台 / 插件 | 需尽量区分自然评论 |
| natural_review_count | 自然评论数 | integer | 否 | 人工 / 插件 | Vine 评论单独标注 |
| rating | 星级评分 | number | 否 | 前台 / 插件 | 例如 4.5 |
| qa_count | QA 数量 | integer | 否 | 前台 / 插件 | 可用于需求强度参考 |
| bsr | BSR 排名 | integer | 否 | 插件 | 需配合类目 |
| bsr_category | BSR 对应类目 | string | 否 | 插件 | 避免错用小类排名 |
| estimated_monthly_sales | 预估月销量 | integer | 否 | 卖家精灵 / 欧鹭 | 工具估算，不是精确销售 |
| launch_date | 上架日期 | date | 否 | Keepa / 插件 | 可换算上架天数 |
| days_since_launch | 上架天数 | integer | 否 | 系统计算 |  |
| variant_count | 变体数 | integer | 否 | 前台 / 插件 | 多变体需谨慎 |
| fulfillment_type | 配送方式 | enum | 否 | 前台 / 插件 | FBA / FBM / AMZ / mixed / unknown |
| seller_country | 卖家地区 | string | 否 | 插件 / 人工 | 中国卖家可作为参考 |
| keepa_price_trend | Keepa 价格趋势 | enum | 否 | Keepa | rising / stable / falling / unknown |
| keepa_bsr_trend | Keepa 排名趋势 | enum | 否 | Keepa | improving / stable / worsening / unknown |
| ad_density | 广告密度 | enum | 否 | 人工 / AI | high / medium / low / unknown |
| coarse_result | 粗筛结果 | enum | 是 | AI + 人工 | pass / pause / reject / missing_data |
| coarse_reason | 粗筛原因 | text | 否 | AI + 人工 | 解释通过或放弃原因 |

---

## 4. 关键词字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| core_keywords | 核心词 | list | 是 | 插件 / AI / 人工 | 用于看市场容量 |
| long_tail_keywords | 长尾词 | list | 否 | 插件 / AI / 人工 | 用于看竞争和 DD |
| seasonal_keywords | 季节 / 节日词 | list | 否 | AI / 人工 | 节日品使用 |
| cross_site_keywords | 跨站关键词 | list | 否 | AI / 人工 | 包含德语、法语等 |
| selected_market_keyword | 最终市场关键词 | string | 是 | 人工确认 | 本次分析口径 |
| keyword_search_volume | 关键词搜索量 | integer | 否 | 工具 | 如果有 |
| keyword_relevance_note | 关键词相关性说明 | text | 否 | AI + 人工 | 说明是否过宽/过窄 |

---

## 5. 细筛与竞争字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| capacity_level | 市场容量等级 | enum | 是 | AI + 人工 | high / medium / low / unknown |
| capacity_evidence | 容量证据 | text | 否 | AI + 人工 | 前4页评论、BSR、销量 |
| competition_level | 竞争等级 | enum | 是 | AI + 人工 | high / medium / low / unknown |
| competition_evidence | 竞争证据 | text | 否 | AI + 人工 | 类似品数量、广告密度 |
| similar_product_count | 类似品数量 | integer | 否 | AI + 人工 | 需口径稳定 |
| similar_product_rule | 类似品判定口径 | text | 否 | 人工 | 外观/功能/场景等 |
| high_sales_similar_count | 高销量类似品数量 | integer | 否 | 工具 + 人工 | DD 分子 |
| dd_value | DD 值 | number | 否 | 系统计算 | 常规品使用 |
| dd_threshold | DD 阈值 | number | 否 | 规则配置 | 例如 0.35 / 0.40 |
| dd_result | DD 结果 | enum | 否 | 系统 + 人工 | pass / fail / not_applicable / unknown |
| head_brand_dominance | 头部垄断程度 | enum | 否 | AI + 人工 | high / medium / low / unknown |
| fba_seller_ratio | FBA 卖家比例 | number | 否 | 插件 / 人工 | 跨站搬迁重要 |

---

## 6. Review、痛点与差异化字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| negative_review_themes | 差评主题 | list | 否 | AI | 从评论中提取 |
| positive_review_themes | 正评购买理由 | list | 否 | AI | 从评论中提取 |
| user_scenarios | 用户场景 | list | 否 | AI + 人工 | 派对、礼物、户外等 |
| unmet_needs | 未满足需求 | list | 否 | AI | 差异化依据 |
| differentiation_type | 差异化类型 | enum | 否 | AI + 人工 | quantity_color_size / storage / bundle / hot_element / listing / cost_value / variation |
| differentiation_plan | 差异化方案 | text | 否 | AI + 人工 | 具体开发做法 |
| differentiation_evidence | 差异化证据 | text | 否 | AI + 人工 | 必须来自市场证据 |
| differentiation_difficulty | 差异化难度 | enum | 否 | 人工 | high / medium / low |

---

## 7. 供应链与利润字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| supplier_links | 供应商链接 | list | 否 | 人工 | 1688 / 工厂 |
| supplier_count | 供应商数量 | integer | 否 | 人工 | 供应链成熟度参考 |
| unit_cost | 单件采购成本 | number | 否 | 供应商 | 人民币或本币需标注 |
| cost_currency | 成本币种 | enum | 否 | 人工 | CNY / USD |
| moq | MOQ | integer | 否 | 供应商 | 最小起订量 |
| sample_lead_time | 打样周期 | string | 否 | 供应商 | 例如 3 天 |
| production_lead_time | 大货周期 | string | 否 | 供应商 | 例如 7 天 |
| product_size | 产品尺寸 | string | 否 | 供应商 | 长宽高 |
| package_size | 包装尺寸 | string | 否 | 供应商 | FBA 计算用 |
| product_weight | 产品重量 | number | 否 | 供应商 | 克 |
| package_weight | 包装后重量 | number | 否 | 供应商 | 克 |
| first_leg_cost | 头程费用 | number | 否 | 物流 | 单件分摊 |
| fba_fee | FBA 派送费 | number | 否 | FBA / 工具 | 单件 |
| referral_fee | 平台佣金 | number | 否 | 规则 / 系统 | 单件 |
| ad_cost_estimate | 广告成本预估 | number | 否 | 运营 | 单件或占比 |
| return_loss_reserve | 退货损耗预留 | number | 否 | 运营 | 单件或占比 |
| target_price | 目标售价 | number | 否 | 系统 / 人工 | 倒推或人工 |
| target_margin | 目标利润率 | number | 否 | 规则 | 例如 0.25 |
| estimated_margin | 测算利润率 | number | 否 | 系统计算 |  |
| profit_result | 利润结果 | enum | 否 | 系统 + 人工 | pass / fail / missing_data |

---

## 8. 风险与合规字段

2026-10-21 起采用 G0 前置否决门，下表旧有“否”仅说明历史导入允许缺列，不代表可以绕过 G0。当前 G0 必填项以本节新增说明与 v3 模板为准；旧表没有的数据保持缺失，禁止自动补为低风险。`low` 表示已针对相应站点和设计复核，不能只表示主观感觉风险低。

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| patent_risk | 专利风险 | enum | 否 | 智慧崖 / 人工 | low / medium / high / unchecked |
| trademark_risk | 商标风险 | enum | 否 | 工具 / 人工 | low / medium / high / unchecked |
| copyright_risk | 版权风险 | enum | 否 | AI + 人工 | 图案、文案、角色等 |
| compliance_risk | 合规风险 | enum | 否 | AI + 人工 | low / medium / high / unchecked |
| restricted_category_risk | 限制类目风险 | enum | 否 | AI + 人工 | 3C、儿童、汽配、危险品等 |
| risk_summary | 风险摘要 | text | 否 | AI + 人工 | 必须写下一步动作 |
| risk_result | 风险结果 | enum | 否 | 人工 | pass / manual_review / reject |

新增必填字段：

| 字段 | 含义与取值 |
|---|---|
| utility_patent_risk / design_patent_risk | 分别记录实用专利、外观专利；保留 patent_risk 汇总结论 |
| character_ip_risk / restricted_symbol_risk / religious_text_risk / supplier_rights_risk | 角色及名人/机构标识、受限制符号、宗教文本授权、供应商生产权 |
| risk_evidence_links | 检索记录、结果和反向图片检查的文件位置或链接；只填“已查”不是有效证据 |
| risk_checked_date / risk_reviewer | YYYY-MM-DD 检索日期与人工复核人 |
| risk_marketplace | 本次核查的目标站点代码，须与 marketplace 一致 |
| design_version / risk_design_version | 当前设计和已核查版本，须一致；变化后重新核查 |
| risk_scope_note | 检索关键词、范围、限制及不适用项理由；不适用项目仍须有针对性复核记录 |

十一类风险统一取 `low / medium / high / unchecked`，只有全部为 `low` 且 `risk_result=pass`、上述证据字段齐全才显示 G0 记录就绪。`medium`、`unchecked`、空值或 `manual_review` 阻塞，`high` 或 `reject` 拒绝开发。软件只做记录检查，不验证证据真伪或自动出具法律结论。

G1 查重为 `unchecked` 时阻塞；命中 `exact/similar` 时增加 `dedup_result=proceed/manual_review/reject`、`dedup_reason` 和 `dedup_reviewer`，只有 `proceed` 且原因/复核人齐全才可继续。G5 的 `reviewer/review_date` 现为必填，`final_decision=approve` 也不等于工具授权实际执行。

---

## 9. 查重与流程字段

| 字段名 | 中文含义 | 类型 | 必填 | 来源 | 说明 |
|---|---|---|---|---|---|
| existing_sku_match | 已有 SKU 命中 | enum | 是 | 系统 / 人工 | none / exact / similar / unchecked |
| existing_sku_match_note | 已有 SKU 说明 | text | 否 | 系统 / 人工 | 命中哪个 SKU |
| in_progress_match | 在途项目命中 | enum | 是 | 系统 / 人工 | none / exact / similar / unchecked |
| in_progress_match_note | 在途项目说明 | text | 否 | 系统 / 人工 | 命中哪个项目 |
| final_decision | 最终决策 | enum | 是 | 人工 | approve / pause / reject / rework |
| decision_reason | 决策原因 | text | 是 | 人工 | 必须写 |
| next_action | 下一步动作 | text | 否 | 人工 | 询价、打样、复查等 |
| owner | 负责人 | string | 否 | 人工 |  |
| deadline | 截止日期 | date | 否 | 人工 |  |
| reviewer | 审核人 | string | 否 | 人工 |  |
| review_date | 审核日期 | date | 否 | 系统 / 人工 |  |

---

## 10. AI 证据状态字段

| 字段名 | 中文含义 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| ai_confidence | AI 置信度 | enum | 否 | high / medium / low |
| missing_data | 缺失数据 | list | 否 | AI 必须列出 |
| ai_assumptions | AI 假设 | list | 否 | 哪些判断依赖假设 |
| human_confirmation_needed | 需人工确认事项 | list | 否 | 下一步待办 |
| evidence_links | 证据链接 | list | 否 | Amazon、Keepa、1688、专利等 |

