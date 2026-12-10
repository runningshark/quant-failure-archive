# token_events_failureprove

**事件类的 5 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 41 到 45 条。

这 5 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 前段 t / 后段 t | 最大回撤 | 能否直接复现 | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 41 | U1 | 解锁前做空 | 确认失败（不显著，挑日子没有用） | +4.3% | 0.46 | 1.15 | 1.25 / 0.84 | −22.1% | 需要 DefiLlama 数据 | [详情](reports/41_U1_short_before_unlock.md) |
| 42 | U2 | 解锁后做空 | 确认失败（前段是亏的） | +3.4% | 0.37 | 0.95 | −1.43 / 1.56 | −20.9% | 需要 DefiLlama 数据 | [详情](reports/42_U2_short_after_unlock.md) |
| 43 | U3 | 稀释多空 | 确认失败（不显著） | +9.3% | 0.46 | 1.20 | 0.53 / 1.30 | −29.2% | 需要 DefiLlama 数据 | [详情](reports/43_U3_dilution_long_short.md) |
| 44 | D1 | 下架公告后做空 | 确认失败（样本不足，放宽后亏损） | +0.5% | 0.15 | 0.32 | 0.30 / 0.85 | −10.6% | 能 | [详情](reports/44_D1_short_after_delist_notice.md) |
| 45 | M1 | 观察标签后做空 | 确认失败（消息当天就消化完了） | +3.1% | 0.41 | 1.02 | 0.97 / 0.31 | −11.6% | 能 | [详情](reports/45_M1_short_after_monitoring_tag.md) |

**关于复现：** 第 44、45 条（下架公告、观察标签）clone 下来就能重算。第 41–43 条用到 DefiLlama 的代币解锁时间表，它的使用条款不允许转载，所以这份数据和下载脚本不在仓库里；`verify.py` 对这三条只显示归档时的数字。有数据授权的人按 [data/README.md](data/README.md) 的格式准备文件后可以重算。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第六轮.md](事先登记_第六轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py D1`
- 代码：`specs.py`（五个候选的仓位、判定）、`events.py`（公告标题怎么拆、币怎么对到合约、解锁时间表怎么整理）、`study.py`（回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`
- 数据：见 [data/README.md](data/README.md)；`download_data.py` 可以重新下载合约行情

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/token_events_failureprove && cd repos/token_events_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
