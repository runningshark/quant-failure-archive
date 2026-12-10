# tv_batch6_pump_fade_failureprove

**山寨币暴涨之后做空：TradingView 第六批热门脚本**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 130 条，来自第三十轮事先登记的研究。它是第 124、126–129 条的续篇。

## 测了什么

- 搜索词和第 129 条相同：dump、short、sell signal、exhaustion、climax、parabolic。这一批是每个词第一页里收藏 1,000 到 1,999 的，共 13 个。
- 其中开源、有明确看跌信号、只用 K 线能复算、之前没测过的 4 个：
  - EWO,RSI advanced Signals Strategy - Exhaustion Filter [Pridarasx]；
  - Custom Buy and Sell Signal with Body Ratio and RSI；
  - Pump and Dump Candles；
  - Cointegration Buy and Sell Signals [EdgeTerminal]。
- 另外 9 个没收，原因写在事先登记里。
- 信号：用默认参数重写成 4 个做空信号，加上"一涨就空"对照。
- 事件和交易：和第 124 条相同。268 次"24 小时翻倍"，持有 24 或 72 小时，一共 10 条规则。

## 结果：确认失败

t 最高的一条是"实体比 + RSI 卖出，持有 24 小时"：

- 每次暴涨平均 +1.7%，t = 1.70；
- Reality Check 的 p = 0.20。

PORTALUSDT 2026-11-27 那次（样板，不计入检验）：只有 dump K 线在 0.039"抓到了顶"，中途要扛 46% 的浮亏。它在 268 次里持有 72 小时平均 +1.7%，t 0.70。

| # | 结论 | 档案 |
|---|---|---|
| 130 | 确认失败（最好的一条和运气分不出来） | [130_tv_batch6.md](reports/130_tv_batch6.md) |

## 文件

- 事先登记：[事先登记_第三十轮.md](事先登记_第三十轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：`signals30.py`、`run30.py`、`selftest30.py`、`portal_case30.py`。`signals29.py` 是第 129 条的文件，这一轮用它里面照 Pine 写的均线和交叉函数。
- 第 124 条的代码原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据见 [data/README.md](data/README.md)。结果在 `results/`。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_batch6_pump_fade_failureprove && cd repos/tv_batch6_pump_fade_failureprove
pip install pandas numpy
py verify.py
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
