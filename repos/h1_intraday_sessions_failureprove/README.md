# h1_intraday_sessions_failureprove

**日内时段：周末做多、时段动量、开盘区间突破**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 134、135、136 条，来自第三十七轮事先登记的研究。

## 结果：全部失败

| # | 测了什么 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|
| 134 | 1 小时 · 周末做多（BTC） | **确认失败**（周末没有多涨） | 每笔净 **−0.12%**，年化 −6.3%，t -0.78；训练段 t -0.66，验证段 t -0.41；成本翻倍后 t -2.07；零成本也只有 t 0.52；周末两天平均 +0.13%，周一到周五五天 +0.85% | [134_D1_weekend_long.md](reports/134_D1_weekend_long.md) |
| 135 | 1 小时 · 时段动量：亚洲时段定方向，美国时段顺着做（BTC） | **确认失败**（方向猜对的只有一半） | 每笔净 **−0.19%**，t -4.66；方向猜对的占 49.9%；零成本年化 +3.6%（t 0.24），反过来做也是 0 | [135_D2_session_momentum.md](reports/135_D2_session_momentum.md) |
| 136 | 1 小时 · 开盘区间突破（BTC） | **确认失败**（不扣成本有一点，付不起成本） | 每笔净 **−0.11%**，t -2.11；不扣成本每笔 +0.10%（t 1.89），成本是它的两倍；2021 年以后每年都亏 | [136_D3_opening_range_breakout.md](reports/136_D3_opening_range_breakout.md) |

## 文件

- 测之前写下的规则和通过标准：[事先登记_第三十七轮.md](事先登记_第三十七轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`run37.py`、`selftest37.py`、`common.py`（统计工具）、`verify.py`（复现）。
- 数据：见 [data/README.md](data/README.md)。
- 结果：`results/expected.json`（归档时的全部数字）、运行记录和自检记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_intraday_sessions_failureprove && cd repos/h1_intraday_sessions_failureprove
pip install pandas numpy
py verify.py        # 用仓库里的数据重跑一遍，和归档的数字逐个比
py selftest37.py    # 自检
```

这些都是回测统计，不构成任何投资建议。
