# holiday_session_macd_hmm_failureprove

**从 Quantpedia、QuantConnect 找来的四类说法（美国节假日前买入、21–23 点时段的条件版、日线加 1 小时的 MACD、隐马尔可夫状态切换），写成 8 条规则回测，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

同一轮另外两条（BTC 和黄金的双动量轮动、Metcalfe 定律估值）结果是“待观察”，按合集的规矩不公开；编号 264、265 留给它们。代码和登记文件里有这两条的规则，仓库里没有它们的结果。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 259 | HD1 | 美国节假日前买入 BTC（节前一个交易日收盘买，节后一个交易日收盘卖） | 确认失败（和随手挑日子没有分别） | 每笔净收益 +0.43%（t = 0.73），85 笔；不扣成本 +0.63%；比对照多 −0.11%（t = −0.18） | [详情](reports/259_HD1_us_preholiday_long.md) |
| 260 | HD2 | 美国节假日前买入 BTC，只在进场那天收盘创 5 天新高时做 | 确认失败（只有 20 笔，和随手挑日子没有分别） | 每笔净收益 +1.01%（t = 1.00），20 笔；不扣成本 +1.21%；比对照多 −0.19%（t = −0.20） | [详情](reports/260_HD2_us_preholiday_5d_high.md) |
| 261 | SE1 | 21–23 点做多，只在周五做 | 确认失败（周五不比别的日子好，付不起成本） | 每笔净收益 −0.109%（t = −2.65），422 笔；不扣成本 +0.091%；比对照多 +0.016%（t = 0.36） | [详情](reports/261_SE1_session_21_23_friday.md) |
| 262 | SE2 | 21–23 点做多，只在上升日做（00:00 时价格在 50 日均线上方） | 确认失败（上升日反而略差，付不起成本） | 每笔净收益 −0.136%（t = −6.48），1,594 笔；不扣成本 +0.064%；比对照多 −0.027%（t = −0.85） | [详情](reports/262_SE2_session_21_23_uptrend.md) |
| 263 | SE3 | 21–23 点做多，只在高波动日做（30 天波动率高于它一年的中位数） | 确认失败（高波动日确实厚一些，但仍付不起成本） | 每笔净收益 −0.083%（t = −3.10），1,320 笔；不扣成本 +0.117%；比对照多 +0.072%（t = 2.17） | [详情](reports/263_SE3_session_21_23_highvol.md) |
| 266 | MT1 | 日线 MACD 向上时做 1 小时 MACD 金叉，第一根非阳线收盘出 | 确认失败（每笔毛收益 0.04%，付不起成本） | 每笔净收益 −0.163%（t = −6.06），1,516 笔；不扣成本 +0.037%；比对照多 +0.035%（t = 1.28） | [详情](reports/266_MT1_macd_d1_h1_trailing.md) |
| 267 | HM1 | 隐马尔可夫两状态模型，均值高的状态概率过半就持有 BTC | 确认失败（没有择时超额） | 择时超额 −9.2%/年（t = −0.83）；训练段 / 验证段 t −0.98 / −0.07；平移检验 p = 0.68；换仓 670 次 | [详情](reports/267_HM1_hmm_high_mean_state.md) |
| 268 | HM2 | 隐马尔可夫两状态模型，方差小的状态概率过半就持有 BTC | 确认失败（没有择时超额） | 择时超额 −0.7%/年（t = −0.06）；训练段 / 验证段 t 0.40 / −0.96；平移检验 p = 0.32；换仓 670 次 | [详情](reports/268_HM2_hmm_low_var_state.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第七十轮.md](事先登记_第七十轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`r70.py`（全部规则、统计、判定）、`common.py`（统计）、`selftest70.py`（自检）、`verify.py`（复现）
- 数据：见 [data/README.md](data/README.md)

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/holiday_session_macd_hmm_failureprove && cd repos/holiday_session_macd_hmm_failureprove
pip install numpy pandas numba python-dateutil
py verify.py
```

不构成任何投资建议。
