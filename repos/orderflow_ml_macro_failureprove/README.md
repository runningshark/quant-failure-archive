# orderflow_ml_macro_failureprove

**订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率：登记的 12 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 84 到 95 条。

这 12 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。事件类（信号出现就开一笔）和“随手进场”比；周度多空组合和“随手选币”比；BTC 的满仓 / 空仓择时看择时超额和平移检验。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |
|---|---|---|---|---|---|---|---|---|
| 84 | OF1 | 主动买入占比高的做多（周度横截面） | 确认失败（2024 年起变弱） | 年化 +21.8% | 1.88 | 超出随手选币 +26.9% | 2.28 | [详情](reports/84_OF1_taker_share_weekly.md) |
| 85 | OF2 | 主动买入占比的极端日 | 确认失败（扣成本后是 0） | 每笔 +0.01% | 0.05 | 超出随手进场 +0.67% | 2.35 | [详情](reports/85_OF2_taker_share_extreme.md) |
| 86 | OF3 | 大单日跟随 | 确认失败（和随手进场差不多） | 每笔 +0.48% | 1.05 | 超出随手进场 +0.13% | 0.31 | [详情](reports/86_OF3_big_trade_days.md) |
| 87 | ML1 | 岭回归选币（周度） | 确认失败（排名有用，组合不显著） | 年化 +17.0% | 1.32 | 超出随手选币 +27.0% | 1.97 | [详情](reports/87_ML1_ridge_weekly.md) |
| 88 | ML2 | 梯度提升树选币（周度） | 确认失败（扣成本后接近 0） | 年化 +2.3% | 0.18 | 超出随手选币 +10.2% | 0.78 | [详情](reports/88_ML2_gbm_weekly.md) |
| 89 | V1 | 隐含波动率飙升后做多 BTC | 确认失败（样本太小，验证段为负） | 每笔 +1.05% | 0.97 | 超出随手进场 +1.02% | 0.90 | [详情](reports/89_V1_bvol_spike_long.md) |
| 90 | V2 | 波动率风险溢价为正时持有 BTC | 确认失败（没有择时超额） | 择时超额 +1.4% | 0.18 | 平移检验 p | 0.39 | [详情](reports/90_V2_vrp_timing.md) |
| 91 | M1 | 实际利率下降时持有 BTC | 确认失败（没有择时超额） | 择时超额 +1.3% | 0.12 | 平移检验 p | 0.35 | [详情](reports/91_M1_real_yield_timing.md) |
| 92 | M2 | 美元走弱时持有 BTC | 确认失败（没有择时超额） | 择时超额 +5.2% | 0.46 | 平移检验 p | 0.25 | [详情](reports/92_M2_dollar_timing.md) |
| 93 | M3 | FOMC 公布前 24 小时做多 BTC | 确认失败（只来自 2020 年） | 每笔 +0.49% | 1.31 | 超出随手进场 +0.63% | 1.66 | [详情](reports/93_M3_pre_fomc_drift.md) |
| 94 | S1 | 恐惧贪婪指数择时 | 确认失败（卖早了，跑输持有） | 择时超额 −17.1% | −1.84 | 平移检验 p | 0.96 | [详情](reports/94_S1_fear_greed_timing.md) |
| 95 | D1 | BTC 市占率趋势 | 确认失败（顺着市占率做是亏的） | 每笔 −0.50% | −0.81 | 超出随手进场 −0.17% | −0.27 | [详情](reports/95_D1_btc_dominance_trend.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十五轮.md](事先登记_第十五轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 3 分钟）；单条用 `py verify.py ML1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- S1（恐惧贪婪指数）的数据不随仓库公开：先 `py download_data.py fng`、`py build_data.py fng`，再 `py verify.py S1`
- 代码：`sim.py`（事件类、周度组合、岭回归和梯度提升树、择时规则、FOMC、随手进场、随手选币、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_data.py`、`download_coinmetrics.py` 重新下载，`build_data.py` 合成

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/orderflow_ml_macro_failureprove && cd repos/orderflow_ml_macro_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/dominance_daily.csv` 由它算出。
- 美国财政部（实际收益率）、美联储理事会（H.10 美元指数、FOMC 日期）：公开数据，注明来源（Board of Governors of the Federal Reserve System）。
- [alternative.me 的恐惧贪婪指数](https://alternative.me/crypto/fear-and-greed-index/)：条款要求注明来源，没有说可以转载，所以仓库里只放下载脚本，不放数据。
- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（D1 同时署名 Coin Metrics，S1 注明 alternative.me）。细节见 [data/README.md](data/README.md)。这个仓库和币安、Coin Metrics、alternative.me、美国财政部、美联储都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
