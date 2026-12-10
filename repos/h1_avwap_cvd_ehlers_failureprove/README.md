# h1_avwap_cvd_ehlers_failureprove

**1 小时图上的 14 条进场规则（锚定 VWAP、CVD 背离、高成交量节点、旗形、楔形、Nadaraya-Watson 包络、回归通道、NR7、内包线、Ehlers 滤波器、等高等低、溢价折价区）：全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 165 到 178 条，来自第四十九轮事先登记的研究。

检验的问题和第十到十二轮、第四十三到四十六轮一样：同样的方向、同样的止损，按信号进场比随手进场好不好，扣成本以后能不能赚钱。

**限制**：这些方向每一个在 TradingView 上都有很多脚本，写法各不相同，有些闭源。这里不是逐行移植某一个脚本，而是按最常见的教法各写一条明确的规则；结论只对这里写下的规则成立，不能说这个方向的所有脚本都没用。

| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 165 | X1 | 摆动点锚定 VWAP 收复 / 跌破 | 确认失败（好一点但不显著） | 21,716 | 35% | −0.108 | −8.29 | +0.027 | 2.25 | [详情](reports/165_X1_swing_anchored_vwap.md) |
| 166 | X2 | CVD 背离（摆动点） | 确认失败（好一点但不显著） | 7,928 | 37% | −0.109 | −5.42 | +0.023 | 1.21 | [详情](reports/166_X2_cvd_divergence.md) |
| 167 | X3 | 高成交量节点回踩 | 确认失败（比随手进场还差） | 7,138 | 33% | −0.188 | −9.47 | −0.078 | −4.08 | [详情](reports/167_X3_high_volume_node_retest.md) |
| 168 | X4 | 旗形突破 | 确认失败（和随手进场一样） | 2,289 | 35% | −0.114 | −3.00 | −0.053 | −1.42 | [详情](reports/168_X4_flag_breakout.md) |
| 169 | X5 | 楔形突破 | 确认失败（好一点但不显著） | 6,865 | 37% | −0.085 | −4.08 | +0.031 | 1.52 | [详情](reports/169_X5_wedge_breakout.md) |
| 170 | X6 | Nadaraya-Watson 包络回归（不重绘） | 确认失败（扣成本后亏） | 10,772 | 35% | −0.190 | −9.70 | −0.081 | −4.34 | [详情](reports/170_X6_nadaraya_watson_envelope.md) |
| 171 | X7 | 线性回归通道回归 | 确认失败（扣成本后亏） | 15,279 | 33% | −0.171 | −9.70 | −0.071 | −4.01 | [详情](reports/171_X7_regression_channel.md) |
| 172 | X8 | NR7 突破 | 确认失败（和随手进场一样） | 39,138 | 33% | −0.193 | −17.78 | −0.004 | −0.50 | [详情](reports/172_X8_nr7_breakout.md) |
| 173 | X9 | 内包线突破 | 确认失败（和随手进场一样） | 24,963 | 35% | −0.110 | −9.17 | +0.001 | 0.13 | [详情](reports/173_X9_inside_bar_breakout.md) |
| 174 | X10 | Ehlers MAMA / FAMA 交叉 | 确认失败（比随手进场好，但付不起成本） | 17,628 | 36% | −0.062 | −3.77 | +0.057 | 3.68 | [详情](reports/174_X10_ehlers_mama_fama.md) |
| 175 | X11 | Ehlers Even Better Sinewave | 确认失败（比随手进场好，但付不起成本） | 24,275 | 36% | −0.068 | −4.87 | +0.048 | 3.71 | [详情](reports/175_X11_ehlers_even_better_sinewave.md) |
| 176 | X12 | Ehlers Roofing 滤波器拐头 | 确认失败（和随手进场一样） | 32,499 | 35% | −0.112 | −9.15 | −0.006 | −0.50 | [详情](reports/176_X12_ehlers_roofing_filter.md) |
| 177 | X13 | 等高、等低被扫后反着做 | 确认失败（和随手进场一样） | 2,061 | 34% | −0.240 | −6.98 | +0.005 | 0.16 | [详情](reports/177_X13_equal_highs_lows_sweep.md) |
| 178 | X14 | 折价区顺势做多、溢价区顺势做空 | 确认失败（扣成本后亏） | 6,598 | 39% | −0.171 | −8.09 | −0.049 | −2.34 | [详情](reports/178_X14_premium_discount.md) |

R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损距离、在前后 30 天里随机进场的对照，两边毛 R 之差。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第四十七到四十九轮.md](事先登记_第四十七到四十九轮.md)（第 5、6 节），SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 4 分钟）；单条用 `py verify.py X10`；自检 `py selftest.py`
- 代码：`signals.py`（14 种信号）、`base43.py`（第四十三到四十六轮的信号文件，这里用它的结构突破和几个小函数）、`specs.py`（进场、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、成交、随手进场的对照、统计）
- 数据：`data/h1/`（48 个合约的 1 小时 K 线）、`data/h1tb/`（同一批文件，多一列主动买入成交额）；`download_data.py`、`dl_h1tb.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_avwap_cvd_ehlers_failureprove && cd repos/h1_avwap_cvd_ehlers_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
