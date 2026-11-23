# d1_funding_carry_failureprove

**资金费套息（现货多 + 永续空）** 的档案，属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

这一条**不是亏钱的失败**：回测里它从没亏过钱，逻辑也成立。收进合集，是因为它的收益已经衰减到不值得占用资金——2025 年以来年化不到 1%。判定为**"收益衰减"**。

- 结论和全部数字：[FAILURE_REPORT.md](FAILURE_REPORT.md)
- 复现：`python verify.py`（只需要 Python 3，不用装库），结果写到 `results/output.txt`
- 代码：`strategies/s06_carry.py`（策略原文件，未改动，自带记账函数）
- 数据：`data/`，币安现货日线 + U 本位永续合约资金费率快照，截至 2026-11-23

不构成任何投资建议。
