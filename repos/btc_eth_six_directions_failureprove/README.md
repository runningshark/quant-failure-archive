# btc_eth_six_directions_failureprove

**只做 BTC、ETH 的六个方向：登记的 22 个检验里 20 个失败**（顺势信号加低成本执行、期权的其他结构、期权到期日、CPI 和非农、纳指和黄金领先、ETH 的币本位期现套利）。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 179–191、193、195–200 条，来自第五十到五十五轮事先登记的研究。

另外两条（BTC 币本位季度合约的期现套利）结果是“待观察”，按合集的规矩不公开。

| # | 编号 | 方向 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|---|
| 179 | L1 | 顺势加低成本执行 | MAMA / FAMA 交叉，止损 3 个 ATR、最长拿 168 根（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.063R（t = −1.60）；和随手进场比 +0.005R（t = 0.13），不显著 | [详情](reports/179_L1_mama_wide_stop.md) |
| 180 | L2 | 顺势加低成本执行 | Even Better Sinewave，止损 3 个 ATR、最长拿 168 根（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.029R（t = −0.81）；和随手进场比 +0.042R（t = 1.14），不显著 | [详情](reports/180_L2_ebsw_wide_stop.md) |
| 181 | L3 | 顺势加低成本执行 | MAMA / FAMA 交叉，在信号收盘价挂限价单（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.077R（t = −3.00）；和随手进场比 +0.030R（t = 1.17），不显著 | [详情](reports/181_L3_mama_limit_entry.md) |
| 182 | L4 | 顺势加低成本执行 | Even Better Sinewave，在信号收盘价挂限价单（BTC、ETH） | 确认失败（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.057R（t = −2.49）；和随手进场比 +0.030R（t = 1.35），不显著 | [详情](reports/182_L4_ebsw_limit_entry.md) |
| 183 | E1 | 到期日 | 到期后做多 72 小时（周五 08:00 进，周一 08:00 出） | 确认失败（和对照日没有可靠的分别） | 78 次，每次净 +0.85%（t = 1.58）；比对照日多 +0.71%（t = 1.12） | [详情](reports/183_E1_long_after_monthly_expiry.md) |
| 184 | E2 | 到期日 | 到期前 48 小时做空（周三 08:00 进，周五 08:00 出） | 确认失败（和对照日没有可靠的分别） | 79 次，每次净 +0.24%（t = 0.49）；比对照日多 +0.73%（t = 1.24） | [详情](reports/184_E2_short_before_monthly_expiry.md) |
| 185 | M1 | CPI、非农 | CPI 公布后顺着头 30 分钟的方向拿到第二天 | 确认失败（和对照日没有可靠的分别） | 78 次，每次净 +0.09%（t = 0.25）；比对照日多 +0.20%（t = 0.54） | [详情](reports/185_M1_cpi_first_30min_momentum.md) |
| 186 | M2 | CPI、非农 | 非农公布后顺着头 30 分钟的方向拿到第二天 | 确认失败（和对照日没有可靠的分别） | 78 次，每次净 −0.27%（t = −0.70）；比对照日多 −0.17%（t = −0.42） | [详情](reports/186_M2_nfp_first_30min_momentum.md) |
| 187 | M3 | CPI、非农 | CPI 公布前 24 小时做多 | 确认失败（和对照日没有可靠的分别） | 78 次，每次净 +0.25%（t = 0.80）；比对照日多 +0.29%（t = 0.86） | [详情](reports/187_M3_long_before_cpi.md) |
| 188 | M4 | CPI、非农 | 非农公布前 24 小时做多 | 确认失败（和对照日没有可靠的分别） | 78 次，每次净 −0.56%（t = −1.45）；比对照日多 −0.52%（t = −1.28） | [详情](reports/188_M4_long_before_nfp.md) |
| 189 | N1 | 纳指、黄金领先 | 纳指上一个交易日收涨，就持有 BTC 一天 | 确认失败（比一直持有还差） | 择时超额每年 −25.9%（t = −2.30），平移检验 p = 0.879 | [详情](reports/189_N1_nasdaq_up_day_hold_btc.md) |
| 190 | N2 | 纳指、黄金领先 | 纳指在 50 日均线上方就持有 BTC | 确认失败（没有择时能力） | 择时超额每年 +12.1%（t = 1.08），平移检验 p = 0.102 | [详情](reports/190_N2_nasdaq_above_ma50_hold_btc.md) |
| 191 | G1 | 纳指、黄金领先 | 黄金 90 天前的 90 天涨幅为正就持有 BTC（黄金领先 3 个月） | 确认失败（没有择时能力） | 择时超额每年 +13.4%（t = 1.13），平移检验 p = 0.112 | [详情](reports/191_G1_gold_leads_btc_90d.md) |
| 193 | C4 | 期现套利 | ETH 币本位季度合约期现套利，每个季度都做 | 确认失败（超额不显著，成本翻倍就没了） | 25 个季度，每年比国债多 +2.84%，t = 1.98；成本翻倍后 t = 0.84 | [详情](reports/193_C4_eth_coin_margined_carry.md) |
| 195 | O1 | 期权结构 | BTC 每周卖 5% 虚值看涨（备兑的那条腿） | 确认失败（超额不显著） | 对标的涨跌回归后的超额每年 +8.4%（t = 1.36）；最差的一周 −24.9% | [详情](reports/195_O1_btc_short_otm_call.md) |
| 196 | O2 | 期权结构 | ETH 每周卖 5% 虚值看涨（备兑的那条腿） | 确认失败（超额不显著） | 对标的涨跌回归后的超额每年 −3.1%（t = −0.39）；最差的一周 −56.3% | [详情](reports/196_O2_eth_short_otm_call.md) |
| 197 | O3 | 期权结构 | BTC 每周卖 5% 虚值看跌 | 确认失败（超额不显著） | 对标的涨跌回归后的超额每年 −2.0%（t = −0.27）；最差的一周 −37.5% | [详情](reports/197_O3_btc_short_otm_put.md) |
| 198 | O4 | 期权结构 | ETH 每周卖 5% 虚值看跌 | 确认失败（超额不显著） | 对标的涨跌回归后的超额每年 −14.8%（t = −1.49）；最差的一周 −42.8% | [详情](reports/198_O4_eth_short_otm_put.md) |
| 199 | O5 | 期权结构 | BTC 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨） | 确认失败（超额显著为负） | 对标的涨跌回归后的超额每年 −17.4%（t = −2.94）；最差的一周 −38.8% | [详情](reports/199_O5_btc_risk_reversal.md) |
| 200 | O6 | 期权结构 | ETH 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨） | 确认失败（超额显著为负） | 对标的涨跌回归后的超额每年 −24.4%（t = −2.86）；最差的一周 −44.6% | [详情](reports/200_O6_eth_risk_reversal.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第五十到五十五轮.md](事先登记_第五十到五十五轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`specs50.py`、`signals49.py`、`base43.py`、`pa_engine.py`（第五十轮）；`r51.py`（期权）；`ev.py`、`r52.py`、`r53.py`（到期日、CPI、非农）；`r54.py`（纳指、黄金）；`r55.py`（ETH 期现套利）；`common.py`（统计）
- 数据：见 [data/README.md](data/README.md)。Deribit 的逐笔成交和 FRED 的纳斯达克指数不放在仓库里
- 复现：`py verify.py`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/btc_eth_six_directions_failureprove && cd repos/btc_eth_six_directions_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。`data/` 里的币安数据，以及由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision。其他来源见 [data/README.md](data/README.md)。这个仓库和币安、Deribit、FRED 都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
