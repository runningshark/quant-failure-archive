# volume_liquidity_failureprove

**成交量和流动性的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 46 到 48 条。

这 3 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 46 | L1 | 非流动性溢价 | 确认失败（方向相反） | −18.6% | −0.73 | −1.84 | −2.83 | −78.9% | [详情](reports/46_L1_illiquidity_premium.md) |
| 47 | L2 | 成交量冲击 | 确认失败（没有信号） | +6.1% | 0.25 | 0.64 | 0.59 | −35.9% | [详情](reports/47_L2_volume_shock.md) |
| 48 | L3 | 量价配合 | 指标无效（加了成交量条件反而更差） | +10.7% | 0.31 | 0.74 | 1.60 | −66.3% | [详情](reports/48_L3_volume_confirmed_momentum.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第八轮.md](事先登记_第八轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py L1`
- 代码：`specs.py`（三个信号、仓位、判定）、`study.py`（读数据、回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`
- 数据：`data/`，币安现货日线和成交额（含已下架的币）和永续合约资金费率的快照，截至 2026-11-25；`download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/volume_liquidity_failureprove && cd repos/volume_liquidity_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
