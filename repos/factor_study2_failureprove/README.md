# factor_study2_failureprove

**第二轮事先登记的 5 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 25 到 29 条。

这 5 条来自同一次研究，共用一套代码和数据，所以放在同一个仓库里。门槛 t ≥ 3.1 是按两轮累计 19 个候选定的，拆开会丢掉这个前提。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 25 | N1 | 新上线永续做空（上线第 7–90 天） | 确认失败（新币会跌，但做空不赚钱） | −8.5% | −0.29 | −0.59 | −0.85 | −81.3% | [详情](reports/25_N1_new_listing_short_7_90.md) |
| 26 | N2 | 上线第 91–365 天做空 | 确认失败（牛市里被逼空） | −8.1% | −0.34 | −0.82 | −0.43 | −65.3% | [详情](reports/26_N2_new_listing_short_91_365.md) |
| 27 | P1 | 散户多空账户比（反向） | 确认失败（样本外反转） | +4.3% | 0.24 | 0.62 | −1.18 | −36.8% | [详情](reports/27_P1_retail_ls_ratio.md) |
| 28 | P2 | 大户持仓多空比（跟随） | 确认失败（跟着大户反而亏） | −8.5% | −0.59 | −1.49 | −0.98 | −52.7% | [详情](reports/28_P2_top_trader_ratio.md) |
| 29 | P3 | 持仓量增速（反向） | 确认失败（方向相反） | −20.5% | −1.22 | −3.12 | −1.53 | −74.3% | [详情](reports/29_P3_oi_growth.md) |

- 总览和共同的方法：[FAILURE_REPORT.md](FAILURE_REPORT.md)
- 每一条的档案（按合集模板）：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第二轮.md](事先登记_第二轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；单条用 `py verify.py N1`
- 代码：`study.py`（读数据、选币池、回测引擎、统计，和第一轮相同）、`specs.py`（5 个条目的定义和判定）、`selftest.py`（自检）、`tools/make_reports.py`（把归档数字填进各份档案）
- 数据：`data/`。第一轮的现货面板（币安现货日线，含已下架的币，截至 2026-11-25）；这一轮新增的 `perp2_*`（全部 U 本位永续上线后 14 个月的日线、成交额、资金费）和 `metrics_weekly`（持仓量、多空比）
- 重新下载：`download_data.py`（现货面板）和 `download2.py`（这一轮新增的数据）
- 归档时的原始输出：`results/`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/factor_study2_failureprove && cd repos/factor_study2_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
