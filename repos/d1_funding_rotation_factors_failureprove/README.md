# d1_funding_rotation_factors_failureprove

**资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 78 到 83 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。前四个是事件（信号出现就开一笔），和“随手进场”比；后两个是每周调仓的多空组合，和“随手选币”比。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |
|---|---|---|---|---|---|---|---|---|
| 78 | H1 | 负资金费做多 | 确认失败（2024 年起没有了） | 每笔 +0.79% | 1.70 | 超出随手进场 +1.12% | 2.45 | [详情](reports/78_H1_negative_funding_long.md) |
| 79 | H2 | 升水过高做空 | 确认失败（牛市里做空，还是亏） | 每笔 −0.87% | −0.73 | 超出随手进场 +1.08% | 0.92 | [详情](reports/79_H2_high_basis_short.md) |
| 80 | H3 | BTC 领涨、山寨补涨 | 确认失败（落后的不补涨） | 每笔 −0.31% | −1.58 | 超出随手进场 −0.27% | −1.35 | [详情](reports/80_H3_btc_lead_alt_catchup.md) |
| 81 | H4 | BTC 强势之后换山寨 | 确认失败（没有规律） | 每笔 +0.05% | 0.07 | 超出随手进场 +0.71% | 0.91 | [详情](reports/81_H4_btc_alt_rotation.md) |
| 82 | H5 | 低贝塔 | 确认失败（主要是拿着 BTC） | 年化 +20.8% | 1.74 | 超出随手选币 +28.7% | 2.43 | [详情](reports/82_H5_low_beta_bab.md) |
| 83 | H6 | 偏度（彩票效应） | 确认失败（做空彩票币亏钱） | 年化 −15.2% | −1.20 | 超出随手选币 −6.8% | −0.55 | [详情](reports/83_H6_skewness_lottery.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十四轮.md](事先登记_第十四轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，不到 1 分钟）；单条用 `py verify.py H1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（日线的事件、1 小时的领涨补涨、周度组合、随手进场和随手选币）、`specs.py`（变体、压力测试、判定）、`pa_engine.py`（读 1 小时数据、统计）、`tools/make_reports.py`
- 数据：`data/daily/`（48 个合约和对应现货的日收盘价）、`data/funding_daily.csv`（日资金费）、`data/h1/`（1 小时 K 线）；`download_daily.py`、`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/d1_funding_rotation_factors_failureprove && cd repos/d1_funding_rotation_factors_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

数据来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节（包括资金费里有一次结算的来源）见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
