# onchain_timing_failureprove

**链上指标择时：登记的 6 个候选里失败的 5 个**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 49 到 53 条。

这 5 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：MVRV、交易所余额、活跃地址、哈希率带、Puell 倍数，能不能用来决定该不该持有比特币。

| # | 编号 | 策略 | 结论 | 择时超额 | t | 样本外 t | 平移检验 p | 累计（规则 / 持有） | 最大回撤（规则 / 持有） | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 49 | O1 | MVRV 估值择时 | 确认失败（不显著，14 年只离场 3 次） | +23.5% | 2.19 | 1.87 | 0.064 | 2,568 / 16,253 | −61.4% / −84.5% | [详情](reports/49_O1_mvrv_valuation.md) |
| 50 | O2 | 交易所余额下降 | 确认失败（没有信号） | +5.7% | 0.61 | −0.06 | 0.247 | 21.2 / 16,253 | −57.4% / −84.5% | [详情](reports/50_O2_exchange_balance.md) |
| 51 | O3 | 活跃地址上升 | 确认失败（2020 年以后失效） | +10.6% | 1.24 | 0.00 | 0.171 | 8,993 / 16,253 | −84.5% / −84.5% | [详情](reports/51_O3_active_addresses.md) |
| 52 | O4 | 哈希率带 | 确认失败（没有信号） | +2.4% | 0.37 | −0.12 | 0.359 | 8,870 / 16,253 | −84.4% / −84.5% | [详情](reports/52_O4_hash_ribbons.md) |
| 53 | O5 | Puell 倍数 | 确认失败（顶部线再也没碰到，2020 年以后没有交易） | +20.2% | 1.88 | — | 0.002 | 7,452 / 16,253 | −76.7% / −84.5% | [详情](reports/53_O5_puell_multiple.md) |

择时超额：规则每天的净收益对 BTC 当天涨跌回归后的截距（年化）。累计：1 块钱从 2012 年初到 2026 年 5 月变成多少。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第九轮.md](事先登记_第九轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py O1`
- 代码：`specs.py`（五条规则、判定）、`engine.py`（读数据、净收益、统计、平移检验）、`selftest.py`（自检）、`tools/make_reports.py`
- 数据：`data/coinmetrics_btc.csv`，Coin Metrics 社区数据的比特币日数据，到 2026-05-23 为止；`download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/onchain_timing_failureprove && cd repos/onchain_timing_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

数据来自 [Coin Metrics](https://coinmetrics.io) 的社区数据（<https://github.com/coinmetrics/data>），按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 许可使用：署名、非商业用途。这里只留了用到的列，数值没有改过；细节见 [data/README.md](data/README.md)。这个仓库和 Coin Metrics 没有关系。

不构成任何投资建议。
