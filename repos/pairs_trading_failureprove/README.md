# pairs_trading_failureprove

**配对交易的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 35 到 37 条。

这 3 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 35 | S1 | 距离法配对交易 | 确认失败（零成本也不赚） | −2.7% | −0.26 | −0.78 | −0.46 | −28.2% | [详情](reports/35_S1_distance_pairs.md) |
| 36 | S2 | 协整配对交易 | 确认失败（方向相反） | −16.7% | −1.23 | −3.24 | −2.71 | −71.3% | [详情](reports/36_S2_cointegration_pairs.md) |
| 37 | S3 | ETH/BTC 比值回归 | 确认失败（没有信号） | +0.7% | 0.04 | 0.09 | −0.16 | −31.7% | [详情](reports/37_S3_ethbtc_ratio.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第五轮.md](事先登记_第五轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py S1`
- 代码：`specs.py`（选对、仓位、判定）、`study.py`（读数据、回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`
- 数据：`data/`，币安现货日线（含已下架的币）和永续合约资金费率的快照，截至 2026-11-25；`download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/pairs_trading_failureprove && cd repos/pairs_trading_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
