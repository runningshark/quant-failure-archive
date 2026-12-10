# fed_fees_stables_failureprove

**美联储净流动性、链上手续费创新高、USDT 市占率、稳定币供给比率：登记的 4 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 110 到 113 条。

这 4 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。BTC 的满仓 / 空仓择时看择时超额和平移检验；事件类（信号出现就做空一笔）和“随手进场”比。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |
|---|---|---|---|---|---|---|---|---|
| 110 | NL1 | 美联储净流动性增加时持有 BTC | 确认失败（不显著，换个算法就变负） | 择时超额 +12.7% | 1.21 | 平移检验 p | 0.12 | [详情](reports/110_NL1_fed_net_liquidity_timing.md) |
| 111 | FE | 链上手续费创一年新高就做空（BTC、ETH） | 确认失败（做空亏钱，笔数太少） | 每笔 −2.30% | −0.55 | 超出随手进场 +12.02% | 2.16 | [详情](reports/111_FE_fee_spike_short.md) |
| 112 | UD1 | USDT 市占率低于 50 天平均时持有 BTC | 确认失败（其实是 BTC 的均线，验证段变弱） | 择时超额 +19.1% | 1.66 | 平移检验 p | 0.03 | [详情](reports/112_UD1_usdt_dominance_timing.md) |
| 113 | SSR1 | 稳定币供给比率低于 200 天平均时持有 BTC | 确认失败（低的时候买反而跑输） | 择时超额 −12.7% | −1.13 | 平移检验 p | 0.85 | [详情](reports/113_SSR1_stablecoin_supply_ratio_timing.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十九轮.md](事先登记_第十九轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 30 秒）；单条用 `py verify.py UD1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（净流动性、手续费、稳定币市占率和供给比率、随手进场、择时超额、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_more.py`、`download_cm.py`、`download_daily.py` 重新下载，`build_data.py` 合成

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/fed_fees_stables_failureprove && cd repos/fed_fees_stables_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

- 美联储理事会 H.4.1：公开数据，注明来源（Board of Governors of the Federal Reserve System）。
- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。手续费、市值、BTC 价格来自它。
- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics（NL1 注明美联储理事会）。细节见 [data/README.md](data/README.md)。这个仓库和美联储、Coin Metrics、币安都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
