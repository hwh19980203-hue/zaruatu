---
title: 黑伞候选 ASIN 导入表模板
status: template
tags:
  - 黑伞
  - 选品AI
  - ASIN导入
  - 数据模板
related:
  - 黑伞选品AI字段字典
  - 黑伞选品AI候选品分析模板
---

# 黑伞候选 ASIN 导入表模板

> 用途：统一导入候选 ASIN、插件导出数据和人工补充字段，供 AI 生成候选品分析报告。  
> 配套 CSV 文件：[[黑伞候选ASIN导入表模板.csv]]

## 1. 使用方式

第一阶段建议用 Excel / 飞书表格维护，字段名保持英文 `snake_case`，中文解释参考 [[黑伞选品AI字段字典]]。

推荐流程：

```text
插件 / 人工发现候选 ASIN
→ 填入导入表
→ AI 读取导入表
→ 生成候选品分析报告
→ 人工补充缺失项
→ 决定推进 / 暂缓 / 放弃
```

## 2. 最小必填字段

如果只想快速试跑，至少填写：

| 字段名 | 中文含义 |
|---|---|
| candidate_id | 候选品编号 |
| analysis_date | 分析日期 |
| analyst | 分析人 |
| marketplace | 站点 |
| source_type | 来源类型 |
| target_asin | 候选 ASIN |
| product_url | 商品链接 |
| product_title | 商品标题 |
| current_price | 当前售价 |
| review_count | 评论数 |
| category_root | 一级类目 |
| core_keywords | 核心词 |

## 3. 推荐完整字段

| 字段名 | 中文含义 | 是否必填 | 填写说明 |
|---|---|---|---|
| candidate_id | 候选品编号 | 是 | 例如 HS-20260709-001 |
| analysis_date | 分析日期 | 是 | YYYY-MM-DD |
| analyst | 分析人 | 是 |  |
| status | 当前状态 | 是 | new / coarse_screening / approved 等 |
| source_type | 机会来源 | 是 | hot_new / keyword_search / cross_site / seasonal |
| source_note | 来源说明 | 否 | 榜单、店铺、截图、备注 |
| marketplace | 站点 | 是 | US / UK / CA / DE / FR |
| target_asin | 候选 ASIN | 是 | 子体 ASIN |
| parent_asin | 父体 ASIN | 否 | 有变体时填写 |
| product_url | 商品链接 | 是 | Amazon 前台链接 |
| product_title | 商品标题 | 是 | 原始标题 |
| brand | 品牌 | 否 |  |
| category_root | 一级类目 | 是 | 如 Home & Kitchen |
| category_path | 类目路径 | 否 | 完整类目 |
| image_url | 主图链接 | 否 |  |
| currency | 币种 | 是 | USD / GBP / CAD / EUR |
| current_price | 当前售价 | 是 |  |
| review_count | 评论数 | 是 |  |
| rating | 星级 | 否 |  |
| bsr | BSR | 否 |  |
| bsr_category | BSR 类目 | 否 |  |
| estimated_monthly_sales | 预估月销量 | 否 | 卖家精灵 / 欧鹭 |
| launch_date | 上架日期 | 否 |  |
| variant_count | 变体数 | 否 |  |
| fulfillment_type | 配送方式 | 否 | FBA / FBM / AMZ / unknown |
| seller_country | 卖家地区 | 否 |  |
| keepa_price_trend | Keepa 价格趋势 | 否 | rising / stable / falling |
| keepa_bsr_trend | Keepa 排名趋势 | 否 | improving / stable / worsening |
| core_keywords | 核心词 | 是 | 多个词用英文分号 `;` 分隔 |
| long_tail_keywords | 长尾词 | 否 | 多个词用英文分号 `;` 分隔 |
| selected_market_keyword | 最终市场关键词 | 否 | 人工确认 |
| supplier_links | 供应商链接 | 否 | 多个链接用英文分号分隔 |
| unit_cost | 单件采购成本 | 否 |  |
| cost_currency | 成本币种 | 否 | CNY / USD |
| moq | MOQ | 否 |  |
| product_size | 产品尺寸 | 否 |  |
| package_size | 包装尺寸 | 否 |  |
| package_weight | 包装后重量 | 否 | 克 |
| notes | 备注 | 否 |  |

## 4. CSV 表头

```csv
candidate_id,analysis_date,analyst,status,source_type,source_note,marketplace,target_asin,parent_asin,product_url,product_title,brand,category_root,category_path,image_url,currency,current_price,review_count,rating,bsr,bsr_category,estimated_monthly_sales,launch_date,variant_count,fulfillment_type,seller_country,keepa_price_trend,keepa_bsr_trend,core_keywords,long_tail_keywords,selected_market_keyword,supplier_links,unit_cost,cost_currency,moq,product_size,package_size,package_weight,notes
```

## 5. 示例行

```csv
HS-20260709-001,2026-07-09,黄文浩,new,hot_new,"US Hot New榜发现",US,B0EXAMPLE,,https://www.amazon.com/dp/B0EXAMPLE,"Example Product Title",ExampleBrand,Home & Kitchen,"Home & Kitchen > Kitchen & Dining",,USD,19.99,8,4.4,35000,Home & Kitchen,220,2026-06-01,1,FBA,CN,stable,improving,"party decorations;table decor","football breast cancer decorations;pink ribbon table decor","football breast cancer decorations",https://detail.1688.com/example,13.2,CNY,100,"10x8x2cm","17x11x10cm",230,"待补Keepa截图和专利初筛"
```

