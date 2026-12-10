# tv_batch5_pump_fade_failureprove

**山寨币暴涨之后做空：TradingView 第五批热门脚本，换了一组搜索词**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 129 条，来自第二十九轮事先登记的研究。它是第 124、126–128 条的续篇。

## 测了什么

- 第二到第四批（第 126–128 条）用的是 pump、divergence、reversal、overbought、volume spike、top 这 6 个搜索词，第一批（第 124 条）用的是 pump dump、liquidation、exhaustion、altcoin、short squeeze。这一批换成更直接对着"出货、做空"的 6 个：dump、short、sell signal、exhaustion、climax、parabolic。
- 脚本：每个词搜索结果的第一页，收藏 ≥ 2,000，共 12 个。其中开源、有明确看跌信号、只用 K 线能复算、之前没测过的 6 个：
  - ENVELOPE RSI - Buy Sell Signals；
  - Parabolic SAR + EMA 200 + MACD Signals；
  - buy/sell signals with Support/Resistance (InvestYourAsset)；
  - Multi-Indicator Signals with Selectable Options by DiGet；
  - Parabolic SAR Deviation [BigBeluga]；
  - LOKEN (v4) BULLISH SMART MONEY。
- 另外 6 个没收，原因写在事先登记里。
- 信号：用默认参数重写成 7 个做空信号，加上"一涨就空"对照。
- 事件和交易：和第 124 条相同。268 次"24 小时翻倍"，持有 24 或 72 小时，一共 16 条规则。

## 结果：确认失败

t 最高的一条是"LOKEN Bearish，持有 24 小时"：

- 每次暴涨平均 +1.3%，t = 1.71；
- Reality Check 的 p = 0.32。

这是五批里最好的一批：16 条规则里 75% 的平均为正。但最好的一条离门槛还差得远。

PORTALUSDT 2026-11-27 那次（样板，不计入检验）：只有 LOKEN Sell 在 0.039"抓到了顶"，中途要扛 46% 的浮亏。

**更正。** 事先登记里说"前四批用的是同一组 6 个搜索词"，这不对，第一批用的是另一组 5 个词（见上）。exhaustion 两批都用了，所以这一批收藏 ≥ 2,000 的脚本里有两个是第一批测过的，按"之前没测过"这条排除了。选法和结论都不受影响。事先登记文件保持原样，没有改。

| # | 结论 | 档案 |
|---|---|---|
| 129 | 确认失败（最好的一条和运气分不出来） | [129_tv_batch5.md](reports/129_tv_batch5.md) |

## 文件

- 事先登记：[事先登记_第二十九轮.md](事先登记_第二十九轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：`signals29.py`、`run29.py`、`selftest29.py`、`portal_case29.py`。
- 第 124 条的代码原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据见 [data/README.md](data/README.md)。结果在 `results/`。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_batch5_pump_fade_failureprove && cd repos/tv_batch5_pump_fade_failureprove
pip install pandas numpy
py verify.py
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
