# tradingview_scripts_failureprove

**TradingView 社区热门脚本**：属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 120、121 条（第二十二轮事先登记的研究）。

TradingView 社区里流传最广的 14 个开源脚本，用默认参数、按原算法重写成 36 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍，用 Reality Check 校正“试了 36 条”。两组都失败。

| # | 组 | 结论 | 档案 |
|---|---|---|---|
| 120 | BTC | 确认失败（最好的一条和运气分不出来） | [120_A_btc_tradingview_scripts.md](reports/120_A_btc_tradingview_scripts.md) |
| 121 | 每季度 10 个币（永续合约） | 确认失败（没有一条 t > 2） | [121_B_alt10_tradingview_scripts.md](reports/121_B_alt10_tradingview_scripts.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)
- 测之前写下的规则清单和通过标准：[事先登记_第二十二轮.md](事先登记_第二十二轮.md)，它和规则代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；自检 `py selftest.py`
- 代码：`zoo.py`（36 条规则）、`zoo21.py`（通用函数，和第 118–119 条相同）、`specs.py`（读数据、收益、Reality Check、判定）、`selftest.py`、`tools/make_reports.py`（把归档数字填进档案）
- 数据：`data/`，和第 118–119 条的仓库相同（来源和许可见 [data/README.md](data/README.md)）；`download_data.py` 可以重新下载，`build_data.py` 从原始文件合成
- 每条规则一行的明细：`results/rules_A.csv`（BTC）、`results/rules_B.csv`（10 个币）

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tradingview_scripts_failureprove && cd repos/tradingview_scripts_failureprove
pip install pandas numpy
py verify.py
```

这些脚本的作者是 TradingView 上各自的发布者，这里只是按公开的算法重写、做统计检验；这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
