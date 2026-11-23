# d1_ma_baseline_failureprove

**均线择时（100 日均线，满仓）** 的档案，属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

这一条**不是失败**：它是"及格线"——最简单的趋势规则，任何更复杂的策略都应该先赢过它。2024 年后它在 6 个币里 5 个跑赢一直持有，按风险调整的收益和精心设计的突破策略相当。收进合集是因为它**还不能直接拿来用**：满仓、没有止损，2024 年后平均最大回撤 −51%，最深 −69%。判定为 **"基准·待改进"**。

- 结论和全部数字：[FAILURE_REPORT.md](FAILURE_REPORT.md)
- 复现：`python verify.py`（只需要 Python 3，不用装库），结果写到 `results/output.txt`
- 代码：`strategies/s01_ma_trend.py`（策略原文件，未改动）、`core/engine.py`（原项目回测引擎，未改动）
- 数据：`data/`，币安现货日线快照，截至 2026-11-23

不构成任何投资建议。
