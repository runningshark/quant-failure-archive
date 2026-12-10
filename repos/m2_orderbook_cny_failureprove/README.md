# m2_orderbook_cny_failureprove

**广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 104 到 109 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。事件类（信号出现就开一笔）和“随手进场”比；BTC 的满仓 / 空仓择时看择时超额和平移检验。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |
|---|---|---|---|---|---|---|---|---|
| 104 | B1 | 广度推力后做多 BTC | 确认失败（不如随手挑一天买） | 每笔 +2.04% | 0.63 | 超出随手进场 −0.84% | −0.32 | [详情](reports/104_B1_breadth_thrust_long_btc.md) |
| 105 | M4 | 美国 M2 增长时持有 BTC（滞后 70 天） | 确认失败（错过了 2023 年的上涨） | 择时超额 −2.9% | −0.64 | 平移检验 p | 0.60 | [详情](reports/105_M4_us_m2_lag_timing.md) |
| 106 | OB1 | 订单簿买盘比卖盘厚时持有 BTC | 确认失败（没有预测力，换仓太多） | 择时超额 −12.5% | −1.13 | 平移检验 p | 0.40 | [详情](reports/106_OB1_orderbook_bid_heavy_timing.md) |
| 107 | OB2 | 订单簿极端失衡的日子跟着做（BTC、ETH） | 确认失败（扣成本后接近 0） | 每笔 +0.15% | 0.38 | 超出随手进场 +0.23% | 0.54 | [详情](reports/107_OB2_orderbook_extreme_imbalance.md) |
| 108 | FS1 | 资金费高时结算前做空 | 确认失败（结算前后价格反而在涨） | 每笔 −0.30% | −3.17 | 超出随手进场 −0.13% | −1.70 | [详情](reports/108_FS1_short_before_funding.md) |
| 109 | CNY | 春节前两周空仓 | 确认失败（春节前多数年份在涨） | 择时超额 −5.4% | −1.31 | 平移检验 p | 0.88 | [详情](reports/109_CNY_flat_before_chinese_new_year.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十八轮.md](事先登记_第十八轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 4 分钟）；单条用 `py verify.py CNY`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（广度、订单簿、M2、春节、资金费结算、随手进场、择时超额、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_h1.py`、`download_bookdepth.py`、`download_more.py`、`download_cm.py` 重新下载，`build_data.py` 合成

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/m2_orderbook_cny_failureprove && cd repos/m2_orderbook_cny_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
- 美联储理事会 H.6（M2）：公开数据，注明来源（Board of Governors of the Federal Reserve System）。
- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/coinmetrics_btc_price.csv` 来自它。
- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（M4、CNY 同时署名 Coin Metrics，M4 注明美联储理事会）。细节见 [data/README.md](data/README.md)。这个仓库和币安、Coin Metrics、美联储都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
