# h1_levels_divergence_failureprove

**支撑阻力和背离：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 60 到 65 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：斐波那契 0.618、整数关口、枢轴点、VWAP、RSI 背离、MACD 背离这些“在哪里开单”的说法，在同样的方向、同样的止损止盈下，比随手进场好不好，扣成本以后能不能赚钱。方法和数据与第十轮（[h1_price_action_failureprove](../h1_price_action_failureprove/)）相同。

| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 60 | F1 | 斐波那契 0.618 回撤 | 确认失败（和随手进场一样） | 9,125 | 33% | −0.143 | −7.76 | +0.002 | 0.11 | [详情](reports/60_F1_fibonacci_618.md) |
| 61 | F2 | 整数关口 | 确认失败（比随手进场还差） | 56,959 | 32% | −0.111 | −16.67 | −0.024 | −3.89 | [详情](reports/61_F2_round_numbers.md) |
| 62 | F3 | 枢轴点（S1、R1） | 确认失败（和随手进场一样） | 19,161 | 32% | −0.127 | −9.16 | +0.002 | 0.17 | [详情](reports/62_F3_pivot_points.md) |
| 63 | F4 | VWAP 回踩 | 确认失败（2024 年起不比随手进场好） | 33,193 | 34% | −0.078 | −6.07 | +0.025 | 2.08 | [详情](reports/63_F4_vwap_pullback.md) |
| 64 | F5 | RSI 背离 | 确认失败（好一点但不显著，付不起成本） | 9,064 | 37% | −0.102 | −5.06 | +0.033 | 1.70 | [详情](reports/64_F5_rsi_divergence.md) |
| 65 | F6 | MACD 背离 | 确认失败（好一点但不显著，付不起成本） | 7,318 | 36% | −0.121 | −5.14 | +0.029 | 1.26 | [详情](reports/65_F6_macd_divergence.md) |

R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十一轮.md](事先登记_第十一轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 2 分钟）；单条用 `py verify.py F1`；自检 `py selftest.py`
- 代码：`specs.py`（6 条规则、指标、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`
- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_levels_divergence_failureprove && cd repos/h1_levels_divergence_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
