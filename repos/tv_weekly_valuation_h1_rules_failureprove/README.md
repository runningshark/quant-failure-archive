# tv_weekly_valuation_h1_rules_failureprove

**TradingView 上剩下的 10 个方向（只做 BTC、ETH）：登记的 30 个检验里 26 个失败**（Coinbase 溢价、周线指标、长期估值带，以及 TD Sequential、Camarilla 和 CPR 枢轴、周一区间和周 / 月开盘价、隐藏背离和 OBV / 随机指标背离、十字星 / 晨星 / 三兵、Hurst / 卡尔曼 / Z 分数、杯柄 / 达瓦斯箱体 / 沃尔夫波浪 / 音叉）。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

另外 4 条（Coinbase 溢价的另外两种用法、周线 MACD、彩虹图）结果是“待观察”，按合集的规矩不公开；编号 202、203、206、207 留给它们，210–212 是空号（登记时数错了）。

| # | 编号 | 方向 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|---|
| 201 | CB1 | Coinbase 溢价 | Coinbase 溢价 7 天平均为正就持有 BTC | 确认失败（没有可靠的择时能力） | 择时超额每年 +15.1%（t = 1.38），平移检验 p = 0.074 | [详情](reports/201_CB1_coinbase_premium_7d_positive.md) |
| 204 | W1 | 周线指标 | 牛市支撑带（周线，20 周均线和 21 周指数均线） | 确认失败（没有可靠的择时能力） | 择时超额每年 +17.9%（t = 1.72），平移检验 p = 0.094，13 年里进出 42 次 | [详情](reports/204_W1_weekly_bull_market_support_band.md) |
| 205 | W2 | 周线指标 | 周线 RSI(14) 在 50 上方就持有 | 确认失败（没有可靠的择时能力） | 择时超额每年 +20.4%（t = 1.95），平移检验 p = 0.055，13 年里进出 43 次 | [详情](reports/205_W2_weekly_rsi_above_50.md) |
| 208 | V2 | 长期估值带 | 幂律通道（逐日重新回归，历史排名 20% 买、80% 卖） | 确认失败（没有可靠的择时能力） | 择时超额每年 +13.3%（t = 1.37），平移检验 p = 0.069，11 年里进出 2 次 | [详情](reports/208_V2_power_law_corridor_rank.md) |
| 209 | V3 | 长期估值带 | 200 周均线热力图（均线 30 天涨幅的历史排名 20% 买、80% 卖） | 确认失败（没有可靠的择时能力） | 择时超额每年 +10.1%（t = 0.97），平移检验 p = 0.311，11 年里进出 4 次 | [详情](reports/209_V3_200w_ma_heatmap_rank.md) |
| 213 | T1 | TD Sequential | TD 结构 9 反着做（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.202R（t = −6.83）；和随手进场比 −0.046R（t = −1.59） | [详情](reports/213_T1_td_setup_9.md) |
| 214 | T2 | TD Sequential | TD 计数 13 反着做（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.194R（t = −3.82）；和随手进场比 −0.029R（t = −0.59） | [详情](reports/214_T2_td_countdown_13.md) |
| 215 | P1 | 其他枢轴点 | Camarilla H3 / L3 反着做（BTC、ETH） | 确认失败（不扣成本比随手进场好一点，但不够付成本） | 扣成本后每笔亏 0.070R（t = −2.35）；和随手进场比 +0.084R（t = 2.93） | [详情](reports/215_P1_camarilla_h3_l3_fade.md) |
| 216 | P2 | 其他枢轴点 | Camarilla H4 / L4 突破（BTC、ETH） | 确认失败（不扣成本比随手进场好一点，但不够付成本） | 扣成本后每笔亏 0.050R（t = −1.52）；和随手进场比 +0.101R（t = 3.10） | [详情](reports/216_P2_camarilla_h4_l4_breakout.md) |
| 217 | P3 | 其他枢轴点 | 中枢区间 CPR 回踩（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.222R（t = −7.04）；和随手进场比 +0.024R（t = 0.86） | [详情](reports/217_P3_cpr_retest.md) |
| 218 | K1 | 周一区间、周开盘价、月开盘价 | 周一区间突破（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.183R（t = −2.94）；和随手进场比 −0.006R（t = −0.09） | [详情](reports/218_K1_monday_range_breakout.md) |
| 219 | K2 | 周一区间、周开盘价、月开盘价 | 周开盘价回踩（BTC、ETH） | 确认失败（比随手进场还差） | 扣成本后每笔亏 0.435R（t = −11.26）；和随手进场比 −0.093R（t = −2.86） | [详情](reports/219_K2_weekly_open_retest.md) |
| 220 | K3 | 周一区间、周开盘价、月开盘价 | 月开盘价回踩（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.390R（t = −7.18）；和随手进场比 −0.043R（t = −1.01） | [详情](reports/220_K3_monthly_open_retest.md) |
| 221 | D1 | 其他背离 | RSI 隐藏背离（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.197R（t = −4.72）；和随手进场比 +0.011R（t = 0.28） | [详情](reports/221_D1_rsi_hidden_divergence.md) |
| 222 | D2 | 其他背离 | OBV 背离（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.143R（t = −3.42）；和随手进场比 +0.037R（t = 0.91） | [详情](reports/222_D2_obv_divergence.md) |
| 223 | D3 | 其他背离 | 随机指标背离（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.125R（t = −3.58）；和随手进场比 +0.028R（t = 0.79） | [详情](reports/223_D3_stochastic_divergence.md) |
| 224 | C1 | 其他 K 线形态 | 十字星反转（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.152R（t = −2.91）；和随手进场比 +0.030R（t = 0.61） | [详情](reports/224_C1_doji_reversal.md) |
| 225 | C2 | 其他 K 线形态 | 晨星 / 暮星（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.195R（t = −3.81）；和随手进场比 −0.047R（t = −0.93） | [详情](reports/225_C2_morning_evening_star.md) |
| 226 | C3 | 其他 K 线形态 | 红三兵 / 三只乌鸦（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.007R（t = −0.08）；和随手进场比 +0.117R（t = 1.47） | [详情](reports/226_C3_three_soldiers_crows.md) |
| 227 | S1 | 统计类 | Hurst 指数过滤的 20 根突破（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.283R（t = −2.63）；和随手进场比 −0.155R（t = −1.51） | [详情](reports/227_S1_hurst_filtered_breakout.md) |
| 228 | S2 | 统计类 | 卡尔曼滤波速度变号（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.133R（t = −4.06）；和随手进场比 +0.034R（t = 1.12） | [详情](reports/228_S2_kalman_velocity_flip.md) |
| 229 | S3 | 统计类 | Z 分数回归（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.129R（t = −4.60）；和随手进场比 +0.025R（t = 0.91） | [详情](reports/229_S3_zscore_reversion.md) |
| 230 | G1 | 其他图形 | 杯柄（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.125R（t = −1.27）；和随手进场比 +0.002R（t = 0.02） | [详情](reports/230_G1_cup_and_handle.md) |
| 231 | G2 | 其他图形 | 达瓦斯箱体（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.102R（t = −1.28）；和随手进场比 −0.052R（t = −0.66） | [详情](reports/231_G2_darvas_box.md) |
| 232 | G3 | 其他图形 | 沃尔夫波浪（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.271R（t = −3.60）；和随手进场比 −0.125R（t = −1.67） | [详情](reports/232_G3_wolfe_wave.md) |
| 233 | G4 | 其他图形 | 安德鲁音叉回中线（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.161R（t = −6.96）；和随手进场比 −0.036R（t = −1.51） | [详情](reports/233_G4_andrews_pitchfork_median.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第五十六到五十九轮.md](事先登记_第五十六到五十九轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`r56.py`（Coinbase 溢价）；`long57.py`、`specs57.py`、`sim16.py`（周线指标、估值带）；`signals59.py`、`specs59.py`、`base43.py`、`pa_engine.py`（1 小时规则）；`common.py`（统计）
- 数据：见 [data/README.md](data/README.md)。Coinbase 的日线不放在仓库里
- 复现：`py verify.py`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_weekly_valuation_h1_rules_failureprove && cd repos/tv_weekly_valuation_h1_rules_failureprove
pip install pandas numpy
py verify.py
```

## 数据和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。BTC 的长历史价格来自 [Coin Metrics 社区数据](https://github.com/coinmetrics/data)，按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 提供。
其他见 [data/README.md](data/README.md)。这个仓库和币安、Coinbase、Coin Metrics 都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
