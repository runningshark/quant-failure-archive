# d1_indicator_zoo2_failureprove

**技术指标规则大全第二批**：属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 118、119 条（第二十一轮事先登记的研究）。

第三轮（合集第 30 条）没有测过的 40 种常见指标，展开成 145 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍，用 Reality Check 校正“试了 145 条”。两组都失败。

| # | 组 | 结论 | 档案 |
|---|---|---|---|
| 118 | BTC | 确认失败（最好的一条和运气分不出来） | [118_A_btc_indicator_zoo2.md](reports/118_A_btc_indicator_zoo2.md) |
| 119 | 每季度 10 个币（永续合约） | 确认失败（145 条里只有 1 条 t > 2） | [119_B_alt10_indicator_zoo2.md](reports/119_B_alt10_indicator_zoo2.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)
- 测之前写下的规则清单和通过标准：[事先登记_第二十一轮.md](事先登记_第二十一轮.md)，它和规则代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`zoo.py`（145 条规则）、`specs.py`（读数据、收益、Reality Check、判定）、`selftest.py`、`tools/diagnostics.py`、`tools/make_reports.py`（把归档数字填进档案）
- 数据：`data/`，Binance Vision 的 BTCUSDT 现货日线、48 个 U 本位永续合约的日线和资金费、每季度的币池（来源和许可见 [data/README.md](data/README.md)）；`download_data.py` 可以重新下载，`build_data.py` 从原始文件合成
- 每条规则一行的明细：`results/rules_A.csv`（BTC）、`results/rules_B.csv`（10 个币）

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/d1_indicator_zoo2_failureprove && cd repos/d1_indicator_zoo2_failureprove
pip install pandas numpy
py verify.py
```

这些都是回测统计，不构成任何投资建议。
