# resid_mom_usdt_failureprove

**52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨：登记的 5 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 99 到 103 条。

这 5 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。周度多空组合和“随手选币”比；事件类（信号出现就开一笔）和“随手进场”比。

| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |
|---|---|---|---|---|---|---|---|---|
| 99 | X1 | 52 周高点（周度横截面） | 确认失败（这一轮最接近，但 t 不到 2） | 年化 +22.4% | 1.86 | 超出随手选币 +30.8% | 2.47 | [详情](reports/99_X1_52w_high_weekly.md) |
| 100 | X2 | 残差动量（周度横截面） | 确认失败（扣成本后接近 0） | 年化 +1.5% | 0.12 | 超出随手选币 +8.0% | 0.66 | [详情](reports/100_X2_residual_momentum_weekly.md) |
| 101 | X3 | 残差短期反转（周度横截面） | 确认失败（方向反了，反过来也付不起成本） | 年化 −15.6% | −1.26 | 超出随手选币 −11.3% | −0.91 | [详情](reports/101_X3_residual_reversal_weekly.md) |
| 102 | E1 | USDT 增发后做多 BTC | 确认失败（只是赶上了牛市） | 每笔 +1.79% | 2.39 | 超出随手进场 +0.62% | 0.87 | [详情](reports/102_E1_usdt_mint_long_btc.md) |
| 103 | E2 | 现货带动的大涨做多、合约带动的大涨做空 | 确认失败（两种大涨之后没有区别） | 每笔 +0.03% | 0.11 | 超出随手进场 +0.02% | 0.07 | [详情](reports/103_E2_spot_vs_perp_led_pumps.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十七轮.md](事先登记_第十七轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 30 秒）；单条用 `py verify.py X1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（周度组合、52 周高点、残差、USDT 增发、现货占比、随手进场、随手选币）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`
- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_coinmetrics.py` 重新下载，`build_data.py` 合成

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/resid_mom_usdt_failureprove && cd repos/resid_mom_usdt_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/coinmetrics_stable.csv`（USDT 流通量）来自它。
- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（E1 同时署名 Coin Metrics）。细节见 [data/README.md](data/README.md)。这个仓库和币安、Coin Metrics 都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
