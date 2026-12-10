# tv_batch4_pump_fade_failureprove

**山寨币暴涨之后做空：TradingView 第四批热门脚本**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 128 条，来自第二十八轮事先登记的研究。它是第 124、126、127 条的续篇。

## 测了什么

- 脚本：和第 126、127 条同样的 6 个搜索词，取第一页收藏 2,000 到 2,900、开源、有明确看跌信号、只用 K 线就能复算的 5 个：
  - Reversal Indicator [StrategicalCharts]；
  - Top Bottom [ceyhun]；
  - Reversal Signals & Trailing Stop [AlgoAlpha]；
  - Reversal Indicator [Fun_Trades]；
  - Golden Ratio Fibonacci Multipliers Top Detector [UO]。
- 这个收藏范围里另外 3 个没收，原因写在事先登记里。
- 信号：用默认参数重写成 6 个做空信号，加上"一涨就空"对照。
- 事件和交易：和第 124 条相同。268 次"24 小时翻倍"，持有 24 或 72 小时，一共 14 条规则。

## 结果：确认失败

t 最高的一条是"AlgoAlpha 反转，持有 24 小时"：

- 每次暴涨平均 +1.5%，t = 1.33；
- Reality Check 的 p = 0.52。

PORTALUSDT 2026-11-27 那次（样板，不计入检验）：有 2 个信号"抓到了"，但中途要扛 46% 到 48% 的浮亏。这 2 个在 268 次暴涨里平均是亏的。268 次里最好的 2 个，在 PORTAL 上都没出信号。

| # | 结论 | 档案 |
|---|---|---|
| 128 | 确认失败（最好的一条和运气分不出来） | [128_tv_batch4.md](reports/128_tv_batch4.md) |

## 文件

- 事先登记：[事先登记_第二十八轮.md](事先登记_第二十八轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：`signals28.py`、`run28.py`、`selftest28.py`、`portal_case28.py`。
- 第 124 条的代码原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据见 [data/README.md](data/README.md)。结果在 `results/`。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_batch4_pump_fade_failureprove && cd repos/tv_batch4_pump_fade_failureprove
pip install pandas numpy
py verify.py
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
