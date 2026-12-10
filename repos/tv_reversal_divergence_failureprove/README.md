# tv_reversal_divergence_failureprove

**山寨币暴涨之后做空：TradingView 第二批热门脚本（背离、反转、见顶）**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 126 条，来自第二十六轮事先登记的研究。它是第 124 条（[pump_fade_tradingview_failureprove](../pump_fade_tradingview_failureprove/)）的第二批脚本。

## 测了什么

- 脚本：在 TradingView 社区脚本库搜 pump、divergence、reversal、overbought、volume spike、top 这 6 个词，取第一页收藏 ≥ 4,000、开源、有明确看跌信号的 6 个：
  - Divergence for Many Indicators v4 [LonesomeTheBlue]（30.8K）；
  - CM_Laguerre PPO PercentileRank Mkt Tops & Bottoms [ChrisMoody]（15.9K）；
  - Tops/Bottoms [LARP_Capital]（6K）；
  - Reversal Signals [AlgoAlpha]（5.7K）；
  - Reversal [TechnicalLab]（5.6K）；
  - Reversal and Breakout Signals [AlgoAlpha]（4.9K）。
- 用默认参数、按原算法重写成 9 个做空信号，加上"一涨就空"对照。
- 事件、交易：和第 124 条相同。币安 U 本位永续 268 次"24 小时翻倍"，按信号开空，持有 24 或 72 小时，一共 20 条规则。算了手续费、资金费，空单按 1 倍爆仓算。

## 结果：确认失败

t 最高的一条是"AlgoAlpha 反转，持有 72 小时"：

- 每次暴涨平均 +2.1%，t = 1.03；
- Reality Check 的 p = 0.70；
- 20 条里没有一条 t > 2。

PORTALUSDT 2026-11-27 那次（样板，不计入检验）：只有 Tops/Bottoms 的红星"抓到了"，中途还要扛 46% 的浮亏。它在 268 次暴涨里，持有 24 小时平均是 −0.8%。

| # | 结论 | 档案 |
|---|---|---|
| 126 | 确认失败（最好的一条和运气分不出来） | [126_tv_reversal_divergence.md](reports/126_tv_reversal_divergence.md) |

## 文件

- 测之前写下的规则清单：[事先登记_第二十六轮.md](事先登记_第二十六轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：`signals26.py`（9 个信号）、`run26.py`、`selftest26.py`、`portal_case26.py`。
- 第 124 条的代码原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据：`data/events.csv` 等派生文件，来源和许可见 [data/README.md](data/README.md)。原始 K 线约 800 MB，由下载脚本重新下载。
- 结果：
  - `results/trades26.csv`：逐笔；
  - `results/expected.json`：归档时的统计；
  - `results/portal_case26.json`：PORTAL 样板。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_reversal_divergence_failureprove && cd repos/tv_reversal_divergence_failureprove
pip install pandas numpy
py verify.py                                       # 用逐笔结果重算统计和判定
py dl_stage1.py && py dl_stage2.py && py verify.py --full   # 从原始 K 线全部重算
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
