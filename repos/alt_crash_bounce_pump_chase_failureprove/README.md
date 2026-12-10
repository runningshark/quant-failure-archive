# alt_crash_bounce_pump_chase_failureprove

**山寨币 24 小时腰斩之后接多；24 小时涨五成时追多**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 132、133 条，来自第三十六轮事先登记的研究。它们是第 124 条（[pump_fade_tradingview_failureprove](../pump_fade_tradingview_failureprove/)，山寨币翻倍之后做空）的镜像。

## 测了什么

- 数据：币安 U 本位 USDT 永续合约（含已下架的）2020 年到 2026-10-24 的 1 小时 K 线和资金费。
- A 组（第 132 条）：1 小时收盘价跌到 24 小时前的一半以下，之后接多。203 次事件，6 条规则。
- B 组（第 133 条）：1 小时收盘价涨到 24 小时前的 1.5 倍以上，追多。1,215 次事件，5 条规则。
- 只做多，1 倍，买卖各 0.10% 成本，计入资金费。每组用 Reality Check 校正“试了几条”。

## 结果：两组都失败

| # | 组 | 最好的一条 | 每次事件平均 | t | Reality Check p | 结论 | 档案 |
|---|---|---|---|---|---|---|---|
| 132 | A · 腰斩后接多 | A2 RSI 回到 30 以上 · 持有 24 小时 | +9.94% | 2.26 | 0.052 | 确认失败（平均数靠几笔极端反弹） | [132_alt_crash_bounce.md](reports/132_alt_crash_bounce.md) |
| 133 | B · 涨五成追多 | B1 触发就追，15% 止损 · 持有 72 小时 | -1.03% | -0.70 | 0.94 | 确认失败（5 条全负） | [133_alt_pump_chase.md](reports/133_alt_pump_chase.md) |

- 腰斩后接多：每次平均 +17%，但每笔中位数只有 +1.6%，最好的 5 笔占了全部收益的 53%；2026 年每次只有 +3.7%。LUNA、ANC 两次因为很快下架没有算进去。
- 涨五成追多：追进去以后 69% 的时候 24 小时后是亏的；只有 17% 会继续涨到翻倍。

## 文件

- 测之前写下的规则和通过标准：[事先登记_第三十六轮.md](事先登记_第三十六轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`events36.py`（找事件）、`run36.py`（入场、收益、Reality Check、判定）、`selftest36.py`（自检和附加数字）、`dl_stage1.py`（下载日线）、`dl36.py`（下载 1 小时 K 线和资金费）、`verify.py`（复现）。
- 数据：`data/` 里是事件清单和候选日，来源和许可见 [data/README.md](data/README.md)。原始文件约 500 MB，由下载脚本重新下载。
- 结果：`results/trades36_A.csv`、`results/trades36_B.csv`（每个事件、每条规则一行），`results/expected.json`（归档时的统计），`results/extra36.json`（附加数字）。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/alt_crash_bounce_pump_chase_failureprove && cd repos/alt_crash_bounce_pump_chase_failureprove
pip install pandas numpy
py verify.py                                        # 用逐笔结果重算统计和判定
py dl_stage1.py && py dl36.py && py verify.py --full   # 从原始数据全部重算
```

这些都是回测统计，不构成任何投资建议。
