# d1_btc_cycle_seasonality_failureprove

**BTC 周期指标和月份季节性：登记的 6 个候选里失败的 3 个**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 96 到 98 条。

这 3 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：梅耶倍数、两年均线乘数、“五月卖出”能不能用来决定该不该持有比特币。

| # | 编号 | 做法 | 结论 | 择时超额 | t | 训练段 / 验证段 t | 平移检验 p | 1 块钱变成（规则 / 持有） | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 96 | P1 | 梅耶倍数（2.4 卖、1.0 买） | 确认失败（卖早了、买贵了） | +13.4% | 1.19 | 1.43 / 0.09 | 0.11 | 863 / 5,656 | [详情](reports/96_P1_mayer_multiple.md) |
| 97 | P3 | 两年均线乘数（5 倍卖、1 倍买） | 确认失败（2021 年没碰到线） | +12.8% | 1.12 | 1.53 / — | 0.11 | 679 / 5,656 | [详情](reports/97_P3_two_year_ma_multiplier.md) |
| 98 | S1 | 五月卖出（11 月到 4 月持有） | 确认失败（没有择时超额） | −0.2% | −0.02 | −0.49 / 0.67 | 0.37 | 303 / 5,656 | [详情](reports/98_S1_sell_in_may.md) |

择时超额：规则每天的净收益对 BTC 当天涨跌回归后的截距（年化）。1 块钱：从 2013 年初到 2026 年 5 月变成多少。
这一轮另外 3 个候选（Pi 周期、减半周期、十月必涨）没有被判为失败，不在这里。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十六轮.md](事先登记_第十六轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 10 秒）；单条用 `py verify.py P1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（均线、仓位、净收益、择时超额、平移检验）、`specs.py`（3 条规则、变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/coinmetrics_btc_price.csv`，Coin Metrics 社区数据的 BTC 每日价格，到 2026-05-23 为止；`download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/d1_btc_cycle_seasonality_failureprove && cd repos/d1_btc_cycle_seasonality_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

数据来自 [Coin Metrics](https://coinmetrics.io) 的社区数据（<https://github.com/coinmetrics/data>），许可是 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业使用）。`data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC 4.0 提供，署名 Coin Metrics；细节见 [data/README.md](data/README.md)。这个仓库和 Coin Metrics 没有关系，也没有得到它的认可。

不构成任何投资建议。
