# 欧洲夏季父体历史原始导出投放说明

原始文件可以直接放在上一级`raw/data/2026.08.12/`；审计器会扫描该日期目录及其子目录。现有3份Keepa文件已经位于上一级，不需要移动或复制。

- 站点：Amazon.fr；如补德国站，文件名和字段中必须明确 `DE`。
- 时间：2024-01-01 至 2026-07-31；新品导出上架以来全部历史。
- 父体：B0D3X64RC7、B07DP3F4B2、B0GWZHCBK2、B0D4KPX4ZY、B0H33N9LLG、B0GTVD1392、B08TH9L8XW、B0FD9VLVY9、B0F3XK3JNB。
- 不要截图、不要手工删列、不要把空白销量填0、不要合并父子体。
- 建议文件名：`source_site_parentasin_exportdate.ext`，例如 `keepa_FR_B0D3X64RC7_20260812.csv`。

导入后先做重复文件、父子粒度、月份完整性、币种、空值和断货检查，再生成分析结果。`raw/`内容视为不可变证据。

文件放入日期目录后，在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\run_eu_summer_history_audit.ps1
```

退出码`0`表示输入可以进入历史分析；退出码`2`表示仍需按自动审计报告补文件或字段。退出码`0`不代表选品或采购Gate通过。
