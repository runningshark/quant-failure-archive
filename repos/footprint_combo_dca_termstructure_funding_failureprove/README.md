# footprint_combo_dca_termstructure_funding_failureprove

**TradingView 剩下的零头和之前被数据卡住的方向：登记的 12 个检验全部失败**（Footprint 2 条、指标组合和多周期共振 4 条、定投加安全单的机器人 2 条、期权期限结构 2 条、币安和 Deribit 的资金费差 2 条）。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 239 | F1 | Footprint 堆叠失衡顺着做（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.125R（t = −4.22）；和随手进场比 −0.020R（t = −0.66） | [详情](reports/239_F1_footprint_stacked_imbalance.md) |
| 240 | F2 | Footprint 吸收（主动卖出多却收涨）反着做（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.219R（t = −4.83）；和随手进场比 −0.036R（t = −0.87） | [详情](reports/240_F2_footprint_absorption.md) |
| 241 | M1 | Camarilla H4 / L4 突破 + 4 小时方向一致（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.060R（t = −1.41）；和随手进场比 +0.070R（t = 1.64） | [详情](reports/241_M1_camarilla_h4_breakout_4h_bias.md) |
| 242 | M2 | MAMA 交叉 + 4 小时方向 + 200 均线同侧（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.163R（t = −4.15）；和随手进场比 −0.035R（t = −0.94） | [详情](reports/242_M2_mama_4h_bias_ema200.md) |
| 243 | M3 | RSI + 布林带 + 放量（BTC、ETH） | 确认失败（比随手进场还差） | 扣成本后每笔 −0.271R（t = −8.96）；和随手进场比 −0.119R（t = −4.13） | [详情](reports/243_M3_rsi_bollinger_volume.md) |
| 244 | M4 | 均线 + MACD + ADX 三重确认（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.137R（t = −2.91）；和随手进场比 +0.021R（t = 0.46） | [详情](reports/244_M4_ema_macd_adx_triple.md) |
| 245 | B1 | BTC：定投加安全单的机器人（偏离 2% 加仓、份数翻倍、最多 5 次、止盈 1.5%） | 确认失败（没有超额，回撤和一直持有一样深） | 按本金年化 +14.7%、最大回撤 −74%；对标的回归后的超额 −4.4%（t = −0.51） | [详情](reports/245_B1_dca_safety_order_bot_btc.md) |
| 246 | B2 | ETH：定投加安全单的机器人（同上） | 确认失败（没有超额，回撤和一直持有一样深） | 按本金年化 +22.6%、最大回撤 −73%；对标的回归后的超额 −5.1%（t = −0.50） | [详情](reports/246_B2_dca_safety_order_bot_eth.md) |
| 247 | T1 | BTC：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨 | 确认失败（做的周不比不做的周好） | 年化 +2.0%（t = 0.27）；做的周每周 +0.08%，不做的周 +0.11% | [详情](reports/247_T1_weekly_strangle_term_structure_btc.md) |
| 248 | T2 | ETH：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨 | 确认失败（做的周不比不做的周好） | 年化 −16.0%（t = −1.49）；做的周每周 −0.62%，不做的周 +0.56% | [详情](reports/248_T2_weekly_strangle_term_structure_eth.md) |
| 249 | X1 | BTC：币安和 Deribit 永续的资金费差，哪边高空哪边 | 确认失败（2024 年以后是负的） | 年化 +0.99%（t = 1.20）；训练段 +3.27%，验证段 −2.02%（t = −2.39） | [详情](reports/249_X1_funding_spread_binance_deribit_btc.md) |
| 250 | X2 | ETH：币安和 Deribit 永续的资金费差，哪边高空哪边 | 确认失败（2024 年以后是负的） | 年化 +4.32%（t = 4.70）；训练段 +8.01%，验证段 −0.58%（t = −0.66） | [详情](reports/250_X2_funding_spread_binance_deribit_eth.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第六十二到六十六轮.md](事先登记_第六十二到六十六轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`signals62.py`、`specs62.py`（Footprint、组合）；`r64.py`（机器人）；`r65.py`、`r51.py`（期限结构）；`r66.py`（资金费差）；`pa_engine.py`、`base43.py`、`signals49.py`、`signals59.py`、`common.py`
- 数据：见 [data/README.md](data/README.md)
- 复现：`py verify.py`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/footprint_combo_dca_termstructure_funding_failureprove && cd repos/footprint_combo_dca_termstructure_funding_failureprove
pip install pandas numpy
py verify.py
```

## 数据和许可

K 线和币安的资金费来自 [Binance Vision](https://data.binance.vision)，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。Deribit 的数据来自它的公开接口，原始数据不转发，仓库里只有派生的每周、每天的表。这个仓库和币安、Deribit 都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
