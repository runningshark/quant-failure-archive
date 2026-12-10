# tv_batch3_pump_fade_failureprove

**山寨币暴涨之后做空：TradingView 第三批热门脚本**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 127 条，来自第二十七轮事先登记的研究。它是第 124、126 条的续篇。

## 测了什么

- 脚本：和第 126 条同样的 6 个搜索词，取第一页收藏 2,900 到 4,000、开源、有明确看跌信号的 3 个：
  - [NM] Reversal Candles v01；
  - Top G indicator [BigBeluga]；
  - RSI Overbought/Oversold + Divergence Indicator。
- 信号：用默认参数重写成 4 个做空信号，加上"一涨就空"对照。
- 事件和交易：和第 124 条相同。268 次"24 小时翻倍"，持有 24 或 72 小时，一共 10 条规则。

## 结果：确认失败

t 最高的一条是"反转 K 线，持有 72 小时"：

- 每次暴涨平均 +2.7%，t = 1.33；
- Reality Check 的 p = 0.39。

PORTALUSDT 2026-11-27 那次（样板，不计入检验）：有 3 个信号都"抓到了"，但中途要扛 46% 到 48% 的浮亏。

| # | 结论 | 档案 |
|---|---|---|
| 127 | 确认失败（最好的一条和运气分不出来） | [127_tv_batch3.md](reports/127_tv_batch3.md) |

## 文件

- 事先登记：[事先登记_第二十七轮.md](事先登记_第二十七轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：`signals27.py`、`run27.py`、`selftest27.py`、`portal_case27.py`。
- 第 124 条的代码原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据见 [data/README.md](data/README.md)。结果在 `results/`。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_batch3_pump_fade_failureprove && cd repos/tv_batch3_pump_fade_failureprove
pip install pandas numpy
py verify.py
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
