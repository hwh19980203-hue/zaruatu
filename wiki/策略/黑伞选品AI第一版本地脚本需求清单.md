---
title: 黑伞选品 AI 第一版本地脚本需求清单
date: 2026-07-09
status: implemented
tags:
  - 黑伞
  - 选品AI
  - 本地脚本
  - 自动化
related:
  - 黑伞选品AI第一版需求清单
  - 黑伞候选ASIN导入表模板-v2
  - 黑伞选品AI候选品分析模板
---

# 黑伞选品 AI 第一版本地脚本需求清单

> **实施状态（2026-07-13）**：第一版已落地到 `tools/hs_selection_ai.py`，使用说明见 `tools/README.md`。除原需求外，已增加 G0-G5 就绪度、重复编号、日期/ASIN/枚举/数字校验和 `run` 安全模式。生成结果见 [[wiki/选品AI/候选品/_index|候选品索引]]。

> 用途：在不开发完整 Web 系统的前提下，用本地脚本把重复工作自动化。  
> 目标：让候选 ASIN 从 CSV 到 Markdown 分析报告的流程可批量执行。

## 1. 第一版脚本目标

第一版脚本只做五件事：

1. 读取候选 ASIN CSV；
2. 校验字段完整性；
3. 输出缺失数据清单；
4. 生成候选品分析 Markdown 报告骨架；
5. 生成候选品索引表。

不做：

- 不自动爬 Amazon；
- 不自动调用 Keepa / 卖家精灵；
- 不自动询价；
- 不自动判断最终结论；
- 不直接对接 ERP；
- 不做 Web 页面。

## 2. 输入文件

默认输入：

```text
D:\选品\zaruatu\wiki\策略\黑伞候选ASIN导入表模板-v2.csv
```

后续可扩展为：

```text
D:\选品\data\asin_candidates\*.csv
```

## 3. 输出文件

### 3.1 单品报告

每个候选品生成一个 Markdown 文件：

```text
D:\选品\zaruatu\wiki\选品AI\候选品\{candidate_id}-{target_asin}.md
```

文件内容基于：

```text
[[黑伞选品AI候选品分析模板]]
```

### 3.2 缺失字段报告

生成：

```text
D:\选品\zaruatu\wiki\选品AI\候选品\_missing_fields_report.md
```

内容包括：

- 每个候选品缺失字段；
- 缺失字段影响哪些判断；
- P0 必须补字段；
- 可后补字段。

### 3.3 候选品索引

生成：

```text
D:\选品\zaruatu\wiki\选品AI\候选品\_index.md
```

内容包括：

| candidate_id | ASIN | 标题 | 站点 | 来源 | 状态 | 缺失字段数 | 报告链接 |
|---|---|---|---|---|---|---:|---|

## 4. 字段校验规则

### 4.1 必填字段

| 字段 | 缺失后果 |
|---|---|
| candidate_id | 无法生成唯一报告 |
| analysis_date | 无法追踪分析时间 |
| analyst | 无法追踪负责人 |
| marketplace | 无法判断站点规则 |
| source_type | 无法判断机会来源 |
| target_asin | 无法关联候选品 |
| product_url | 无法回查商品 |
| product_title | 报告不可读 |
| category_root | 无法套用类目阈值 |
| current_price | 无法粗筛价格 |
| review_count | 无法粗筛评论 |
| core_keywords | 无法定义市场 |

### 4.2 强烈建议字段

| 字段 | 影响 |
|---|---|
| bsr | 影响市场容量 |
| bsr_category | 防止错用排名 |
| estimated_monthly_sales | 影响 DD 和容量判断 |
| launch_date | 影响新品判断 |
| variant_count | 影响粗筛 |
| fulfillment_type | 影响竞争判断 |
| keepa_price_trend | 影响真实需求判断 |
| keepa_bsr_trend | 影响趋势判断 |
| long_tail_keywords | 影响竞争和 DD |
| supplier_links | 影响供应链判断 |
| unit_cost | 影响利润测算 |
| package_size | 影响 FBA |
| package_weight | 影响 FBA |

## 5. 报告生成逻辑

### 5.1 Frontmatter

每个单品报告自动生成：

```yaml
---
title: "{candidate_id} {target_asin} 候选品分析"
date: "{analysis_date}"
status: "{status}"
marketplace: "{marketplace}"
asin: "{target_asin}"
source_type: "{source_type}"
analyst: "{analyst}"
tags:
  - 选品AI
  - 候选品
  - "{marketplace}"
---
```

### 5.2 自动填充字段

脚本自动填入：

- 基础信息表；
- 粗筛字段；
- 关键词；
- 供应商初始信息；
- 缺失字段清单；
- 下一步人工待办。

### 5.3 留空字段

以下字段先留空，等待 AI 或人工补充：

- 市场容量判断；
- 竞争程度判断；
- DD；
- Review 痛点；
- 差异化方案；
- 单位经济；
- 侵权风险；
- 查重结果；
- 最终建议。

## 6. 命令设计

建议脚本名：

```text
hs_selection_ai.py
```

命令：

```powershell
python hs_selection_ai.py validate --input .\黑伞候选ASIN导入表模板-v2.csv
python hs_selection_ai.py generate --input .\黑伞候选ASIN导入表模板-v2.csv --output D:\选品\zaruatu\wiki\选品AI\候选品
python hs_selection_ai.py index --output D:\选品\zaruatu\wiki\选品AI\候选品
```

## 7. 第一版功能清单

| 功能 | 优先级 | 说明 |
|---|---|---|
| CSV 读取 | P0 | 支持 UTF-8 |
| 必填字段校验 | P0 | 输出缺失字段 |
| 单品 Markdown 生成 | P0 | 按模板生成报告骨架 |
| 缺失字段报告 | P0 | 汇总所有候选品缺口 |
| 候选品索引 | P0 | 便于 Obsidian 查看 |
| 字段字典映射 | P1 | 缺字段时解释中文含义 |
| 状态统计 | P1 | new / pause / reject 等数量 |
| 批量更新 | P1 | 不覆盖人工已填写内容 |
| Review 文本导入 | P2 | 后续扩展 |
| AI API 调用 | P2 | 后续接入模型自动生成报告 |

## 8. 覆盖与安全规则

为了避免覆盖人工编辑内容：

- 如果报告文件不存在：创建；
- 如果报告文件已存在：默认不覆盖；
- 如需更新，生成 `.new.md` 或要求显式参数 `--overwrite`；
- 脚本必须保留原 CSV；
- 脚本运行前输出将要创建的文件数量。

## 9. 验收标准

- [x] 能读取模板 CSV；
- [x] 能识别缺失必填字段；
- [x] 能为每行生成一个 Markdown 报告；
- [x] 能生成 `_index.md`；
- [x] 能生成 `_missing_fields_report.md`；
- [x] 不覆盖已有人工编辑报告；
- [x] 输出路径可配置；
- [x] 中文字段内容使用 UTF-8；
- [x] 已有自动测试覆盖 Gate、重复编号和防覆盖规则。

### 已知数据缺口

旧版导入表只覆盖 G0 和部分市场字段，无法机器验证连续 Gate。新候选应改用 [[黑伞候选ASIN导入表模板-v2.csv]]；历史候选可逐步补列，不要求一次性重录。

## 10. 后续扩展

第二版可考虑：

- 自动读取 Review 导出文件；
- 自动调用 AI 生成报告正文；
- 自动把单位经济模型嵌入报告；
- 自动查本地知识库相似主题；
- 自动生成飞书文档；
- 自动生成审核清单。
