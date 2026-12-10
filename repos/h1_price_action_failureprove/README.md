# h1_price_action_failureprove

**价格行为（SMC 和 K 线形态）：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 54 到 59 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：扫流动性、挂单接针、FVG、订单块、锤子线、吞没这些“在哪里开单”的说法，在同样的方向、同样的止损止盈下，比随手进场好不好，扣成本以后能不能赚钱。

| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 54 | P1 | 扫前低（前高）后收回 | 确认失败（比随手进场还差） | 12,667 | 32% | −0.315 | −18.53 | −0.054 | −3.58 | [详情](reports/54_P1_liquidity_sweep.md) |
| 55 | P2 | 前低下方挂单接针 | 确认失败（比随手进场还差） | 16,798 | 31% | −0.174 | −12.38 | −0.065 | −4.65 | [详情](reports/55_P2_limit_below_swing_low.md) |
| 56 | P3 | FVG 回踩 | 确认失败（和随手进场一样） | 14,967 | 35% | −0.068 | −4.11 | +0.004 | 0.26 | [详情](reports/56_P3_fair_value_gap.md) |
| 57 | P4 | 订单块回踩 | 确认失败（比随手进场还差） | 13,350 | 32% | −0.162 | −10.40 | −0.042 | −2.70 | [详情](reports/57_P4_order_block.md) |
| 58 | P5 | 锤子线、射击之星 | 确认失败（比随手进场还差） | 10,281 | 32% | −0.217 | −10.51 | −0.070 | −3.49 | [详情](reports/58_P5_pin_bar.md) |
| 59 | P6 | 吞没形态 | 确认失败（和随手进场一样） | 7,187 | 36% | −0.100 | −4.99 | +0.021 | 1.08 | [详情](reports/59_P6_engulfing.md) |

R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十轮.md](事先登记_第十轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py P1`；自检 `py selftest.py`
- 代码：`specs.py`（6 条规则、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、4 小时方向、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`
- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_price_action_failureprove && cd repos/h1_price_action_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
