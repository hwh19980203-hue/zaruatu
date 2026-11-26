---
title: 黑伞选品 AI 结果回填机制
status: draft
updated: 2026-08-20
tags:
  - 黑伞
  - 选品AI
  - 结果回填
  - 闭环
  - 长期主义
related:
  - 黑伞选品AI产品初步方案
  - 长期主义经营
---

# 黑伞选品 AI 结果回填机制

> 用途：让选品 AI 从真实商业结果中学习，而不是只生成分析报告。  
> 核心原则：没有结果回填，就没有选品闭环。

## 1. 状态流转

```text
候选
→ 粗筛中
→ 细筛中
→ 待询价
→ 待打样
→ 待审核
→ 已立项
→ 已上架
→ 观察期
→ 成功 / 一般 / 失败 / 清货 / 暂停
```

## 2. 必须回填的节点

| 节点 | 必填内容 |
|---|---|
| 放弃时 | 放弃原因、责任维度、是否可复用经验 |
| 打样后 | 样品质感、成本变化、供应商问题 |
| 上架后 7 天 | 初始曝光、点击、订单、广告花费 |
| 上架后 14 天 | 转化、广告、评论、退货信号 |
| 上架后 30 天 | 是否达到初步验证目标 |
| 上架后 60 天 | 库存周转和补货判断 |
| 上架后 90 天 | 成功 / 失败归因 |

## 3. 结果回填字段

| 字段 | 含义 |
|---|---|
| launched | 是否上架 |
| launch_date | 上架日期 |
| initial_inventory | 首批库存 |
| initial_investment | 首批投入 |
| orders_7d / 14d / 30d / 60d / 90d | 各周期订单 |
| revenue_7d / 14d / 30d / 60d / 90d | 各周期销售额 |
| ad_spend_7d / 14d / 30d / 60d / 90d | 各周期广告花费 |
| acos_7d / 14d / 30d / 60d / 90d | ACOS |
| impressions / ctr / cvr | 各周期曝光、点击率和转化率 |
| coupon_claim_rate / coupon_redemption_rate | Coupon 领取率与核销率 |
| organic_orders / ad_orders | 自然订单与广告订单，避免把流量结构混为一体 |
| tacos_7d / 14d / 30d / 60d / 90d | 广告花费占总销售额比例 |
| cancellation_rate / true_refund_rate | 取消率与真实退款率 |
| return_rate | 退货率 |
| actual_contribution_profit / actual_margin | 扣除广告、Coupon、退货、仓储后的实际贡献利润与利润率 |
| inventory_status | 库存状态 |
| cash_exposure / replenishment_lead_time | 资金暴露与补货周期 |
| final_outcome | 成功 / 一般 / 失败 / 清货 / 暂停 |
| outcome_reason | 结果原因 |
| rule_feedback | 应反哺的规则 |

## 4. 放弃原因分类

放弃不能只写“不合适”，必须分类。

| 放弃原因 | 说明 |
|---|---|
| market_too_small | 市场容量不足 |
| competition_too_high | 竞争过高 |
| dd_too_low | DD 不达标 |
| no_differentiation | 无有效差异化 |
| supplier_failed | 供应链不可行 |
| margin_failed | 利润不成立 |
| cashflow_risk | 资金占用过高 |
| ip_risk | 侵权风险 |
| compliance_risk | 合规风险 |
| seasonal_missed | 错过季节窗口 |
| duplicated | 已有或在途重复 |
| strategic_pause | 战略性暂缓 |

## 5. 复盘输出

每个上架产品 90 天后必须输出：

```text
这个产品是否验证成功：
最初判断中哪些是对的：
最初判断中哪些是错的：
是否需要调整粗筛规则：
是否需要调整 DD / 类似品规则：
是否需要调整利润模型：
是否加入成功案例库或失败案例库：
```

## 6. 强制规则

- 不回填放弃原因，不允许归档；
- 不回填上架 30 天结果，不允许进入“已验证成功”；
- 不回填 90 天复盘，不允许作为 AI 正样本；
- 失败案例必须保留，不能删除；
- 清货案例必须记录真实损失。
- 首个 SKU 未证明正贡献利润、可控退货、稳定补货和安全现金暴露，不允许仅凭销量扩 SKU。
- 到达 30/60/90 天决策点必须记录 `继续 / 修复 / 暂停 / 放量 / Pivot / 清货 / 退出`，不得以“继续观察”无限延期。

