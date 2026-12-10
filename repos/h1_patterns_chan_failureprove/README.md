# h1_patterns_chan_failureprove

**图形和缠论：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 66 到 71 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：双底双顶、头肩、收敛三角形这些经典图形，和缠论的一买、二买、三买，在同样的方向、同样的止损止盈下，按信号进场比随手进场好不好，扣成本以后能不能赚钱。方法和数据与第十轮、第十一轮（[h1_price_action_failureprove](../h1_price_action_failureprove/)、[h1_levels_divergence_failureprove](../h1_levels_divergence_failureprove/)）相同。

| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 66 | G1 | 双底、双顶 | 确认失败（和随手进场一样） | 2,527 | 37% | −0.097 | −3.38 | −0.021 | −0.73 | [详情](reports/66_G1_double_top_bottom.md) |
| 67 | G2 | 头肩底、头肩顶 | 确认失败（好一点但不显著，样本少） | 981 | 37% | −0.058 | −1.18 | +0.058 | 1.16 | [详情](reports/67_G2_head_and_shoulders.md) |
| 68 | G3 | 收敛三角形突破 | 确认失败（和随手进场一样） | 4,585 | 37% | −0.081 | −3.54 | +0.021 | 0.94 | [详情](reports/68_G3_triangle_breakout.md) |
| 69 | C1 | 缠论一买、一卖（笔的背驰） | 确认失败（和随手进场一样） | 7,894 | 35% | −0.150 | −7.08 | −0.004 | −0.17 | [详情](reports/69_C1_chan_buy1.md) |
| 70 | C2 | 缠论二买、二卖 | 确认失败（和随手进场一样） | 4,733 | 34% | −0.193 | −7.59 | +0.022 | 0.90 | [详情](reports/70_C2_chan_buy2.md) |
| 71 | C3 | 缠论三买、三卖 | 确认失败（和随手进场一样） | 7,838 | 34% | −0.190 | −8.06 | +0.001 | 0.06 | [详情](reports/71_C3_chan_buy3.md) |

R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十二轮.md](事先登记_第十二轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py C3`；自检 `py selftest.py`
- 代码：`signals.py`（三种图形，缠论的包含处理、分型、笔和三类买卖点）、`specs.py`（进场、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`
- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_patterns_chan_failureprove && cd repos/h1_patterns_chan_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
