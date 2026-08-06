# 黑伞选品 AI 本地工具

将候选 ASIN CSV 转成可追踪的 Gate 数据检查和 Markdown 决策骨架。工具只使用 Python 标准库，不访问 Amazon、不修改输入 CSV，默认不覆盖人工报告。

## 快速使用

在 `zaruatu` 目录执行：

```powershell
python .\tools\hs_selection_ai.py validate --input ".\wiki\策略\黑伞候选ASIN导入表-20260709-第一轮.csv"

python .\tools\hs_selection_ai.py run `
  --input ".\wiki\策略\黑伞候选ASIN导入表-20260709-第一轮.csv" `
  --output ".\wiki\选品AI\候选品"
```

命令说明：

- `validate`：检查表头、必填值、编号重复、日期、ASIN、枚举和数字格式，并显示当前阻塞 Gate。
- `generate`：即使存在校验错误也生成待补数据骨架；返回非零退出码，适合人工修表。
- `run`：校验通过才生成，适合固定流程或自动化任务。
- `index`：只刷新 `_index.md` 和 `_missing_fields_report.md`。

已有单品报告默认跳过。只有明确需要丢弃人工修改时才使用 `--overwrite`。

## Gate 口径

工具遵循 `[[选品决策操作系统]]`：G0 机会登记、G1 硬筛/查重、G2 市场竞争、G3 用户与差异化、G4 供应链与单位经济、G5 决策闭环，并把合规/IP 作为贯穿流程的风险字段。字段齐全只表示“具备评审数据”，不表示自动通过。

CSV 可以逐步增加 `[[黑伞选品AI字段字典]]` 中的字段。老模板缺少后续 Gate 列时，工具会把它们明确列为阻塞项，而不会自行猜测。
