# h1_calendar_failureprove

**日历和时段类的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 38 到 40 条。

这 3 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 不扣成本的 t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 38 | G1 | CME 缺口回补 | 确认失败（高胜率陷阱） | −19.5% | −0.53 | −1.60 | −0.01 | −88.0% | −1.15 | [详情](reports/38_G1_cme_gap.md) |
| 39 | F1 | 议息前 24 小时做多 | 确认失败（只有 2020 年有效） | +4.8% | 0.50 | 1.41 | −0.74 | −12.3% | 1.85 | [详情](reports/39_F1_pre_fomc.md) |
| 40 | T1 | 每天 21 点到 23 点做多 | 确认失败（被手续费吃光） | −47.4% | −2.96 | −8.05 | −6.62 | −96.5% | 4.35 | [详情](reports/40_T1_hours_21_23.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第七轮.md](事先登记_第七轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py G1`
- 代码：`specs.py`（三个候选的交易清单、判定）、`engine.py`（读小时线、按交易清单算每天的净收益、统计）、`selftest.py`（自检）、`tools/make_reports.py`
- 数据：`data/`，币安 BTCUSDT、ETHUSDT 永续的 1 小时 K 线和资金费率，截至 2026-11-25；`download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_calendar_failureprove && cd repos/h1_calendar_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
