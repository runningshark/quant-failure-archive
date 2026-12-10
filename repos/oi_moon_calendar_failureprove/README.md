# oi_moon_calendar_failureprove

**持仓量骤降、月相、周一效应、月初效应：登记的 4 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 114 到 117 条。

这 4 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。BTC 的日历规则看择时超额和周期内的随机相位检验；事件类（信号出现就做多一笔）和“随手进场”比。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |
|---|---|---|---|---|---|---|---|---|
| 114 | OI1 | 持仓量一天跌 8% 以上、价格也跌，做多 7 天（BTC、ETH） | 确认失败（和随手进场差不多） | 每笔 +1.18% | 1.08 | 超出随手进场 +0.37% | 0.34 | [详情](reports/114_OI1_oi_flush_long.md) |
| 115 | MOON1 | 新月前后 15 天持有 BTC | 确认失败（新月满月没有差别） | 择时超额 −1.1% | −0.10 | 随机相位检验 p | 0.43 | [详情](reports/115_MOON1_lunar_new_moon_timing.md) |
| 116 | DOW1 | 只在周一持有 BTC | 确认失败（不扣成本还在，付不起成本） | 择时超额 +6.2% | 0.89 | 随机相位检验 p | 0.01 | [详情](reports/116_DOW1_monday_effect_timing.md) |
| 117 | TOM1 | 月末最后一天到月初第 3 天持有 BTC | 确认失败（2020 年以后没有了） | 择时超额 +7.0% | 1.04 | 随机相位检验 p | 0.10 | [详情](reports/117_TOM1_turn_of_month_timing.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第二十轮.md](事先登记_第二十轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 20 秒）；单条用 `py verify.py DOW1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（持仓量、日历和月相、随手进场、择时超额、随机相位检验）、`moon.py`（新月、满月的时刻）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_metrics.py`、`download_cm.py`、`download_daily.py` 重新下载，`moon.py` 重新算月相

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/oi_moon_calendar_failureprove && cd repos/oi_moon_calendar_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。持仓量、合约日线、资金费来自它。
- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。BTC、ETH 的每日价格来自它。
- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics。细节见 [data/README.md](data/README.md)。这个仓库和 Coin Metrics、币安都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
