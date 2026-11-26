# 欧洲夏季父体历史原始数据审计器

用途：在不修改 `raw/` 原始文件的前提下，检查9个优先父体的 Keepa / SellerSprite 导出是否足以进入历史分析。

## 直接运行

在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\run_eu_summer_history_audit.ps1
```

输出：

- `wiki/queries/2026-08-12-欧洲夏季父体历史自动审计结果.md`
- `wiki/queries/2026-08-12-欧洲夏季父体历史自动审计结果.json`

退出码：

- `0`：9个父体输入全部达到历史分析最低要求。
- `2`：数据缺失、月份不足、缺价格/销量/BSR、重复文件或格式问题，必须先补数据。
- 其他：程序异常。

## 自动检查内容

- 父体ASIN覆盖和月份覆盖；
- CSV、XLSX、XLSM、JSON可读性；
- SHA-256完全重复文件；
- 价格、销量/BSR、库存、评分评论、父子变体、站点和币种字段；
- 空白销量/销售额单元格，只报告缺失，不填0；
- 每个父体能否进入下一步历史分析。

## 测试

```powershell
cd .\tools
python -m unittest test_validate_eu_summer_history.py -v
```

测试覆盖空目录阻塞、完整24个月通过、重复文件阻塞和空白销量处理。
