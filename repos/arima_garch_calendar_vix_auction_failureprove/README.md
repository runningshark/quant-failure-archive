# arima_garch_calendar_vix_auction_failureprove

**ARIMA、SARIMA、GARCH、K 均值，加密货币的再平衡溢价，美股的动量因子、十二月、议息前漂移、期权到期周、发薪日、波动率突破、杠杆 ETF 损耗、加趋势过滤，VIX 期货期限结构和国债拍卖：第八十六到九十一轮的 23 条，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

同几轮里的第 309、310、321、326、334、335、339、340、341 条（通过或待观察）按合集的规矩不公开。编号 328、329 没有用。第八十六、八十九到九十一轮是美股、美国期货和国债，不是加密货币。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 308 | UMD | 动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的 | 确认失败（扣成本后不显著） | 扣成本后年化 +2.4%（t = 1.66）；训练段 / 验证段 t 0.94 / 1.40 | [详情](reports/308_UMD_us_momentum_factor_net.md) |
| 311 | RB1 | 论文原样：18 个币等权每天调仓做多，同样的币买入持有不调仓做空 70% | 确认失败（论文样本期也没有复现） | 择时超额 +7.3%/年（t = 0.79）；训练段 / 验证段 t −0.56 / 1.63 | [详情](reports/311_RB1_crypto_rebalancing_premium_paper.md) |
| 312 | RB2 | 市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池 | 确认失败（为零） | 择时超额 −0.8%/年（t = −0.49）；训练段 / 验证段 t −0.90 / 0.51 | [详情](reports/312_RB2_crypto_rebalancing_top50_neutral.md) |
| 313 | RB3 | 同 312，但多头每周调一次（少付成本） | 确认失败（为负） | 择时超额 −1.2%/年（t = −0.89）；训练段 / 验证段 t −1.01 / −0.06 | [详情](reports/313_RB3_crypto_rebalancing_weekly.md) |
| 314 | AR1 | ARIMA 预测 BTC 明天涨就持有（每周按 AIC 在 p、q ≤ 2 里选阶数，最近 730 天） | 确认失败（显著为负） | 择时超额 −28.2%/年（t = −2.57）；训练段 / 验证段 t −1.24 / −2.90；平移检验 p = 0.969 | [详情](reports/314_AR1_btc_arima_direction.md) |
| 315 | AR2 | 同上，ETH | 确认失败（为负） | 择时超额 −13.6%/年（t = −0.93）；训练段 / 验证段 t −0.33 / −1.20；平移检验 p = 0.538 | [详情](reports/315_AR2_eth_arima_direction.md) |
| 316 | GV1 | GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动) | 确认失败（没有择时超额） | 择时超额 +2.2%/年（t = 0.54）；训练段 / 验证段 t 0.20 / 0.86；平移检验 p = 0.263 | [详情](reports/316_GV1_btc_garch_vol_target.md) |
| 317 | GV2 | 同上，ETH | 确认失败（没有择时超额） | 择时超额 +0.4%/年（t = 0.10）；训练段 / 验证段 t −0.19 / 1.20；平移检验 p = 0.441 | [详情](reports/317_GV2_eth_garch_vol_target.md) |
| 318 | SA1 | SARIMA(1,0,0)(1,0,0)7 预测 BTC 明天涨就持有（周内季节性） | 确认失败（显著为负） | 择时超额 −25.9%/年（t = −2.99）；训练段 / 验证段 t −2.18 / −2.18；平移检验 p = 0.958 | [详情](reports/318_SA1_btc_sarima_weekly.md) |
| 319 | KM1 | K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有 | 确认失败（等于一直持有） | 择时超额 +0.4%/年（t = 1.00）；训练段 / 验证段 t 1.00 / −1.00；平移检验 p = 1.000 | [详情](reports/319_KM1_btc_kmeans_regime.md) |
| 320 | DEC | 十二月效应：只在 12 月持有美国股市，其余时间拿国债 | 确认失败（不显著） | 择时超额 +0.6%/年（t = 1.34）；训练段 / 验证段 t 1.20 / 0.65；平移检验 p = 0.078 | [详情](reports/320_DEC_us_december_effect.md) |
| 322 | PF1 | 议息前漂移：只在按计划的议息声明公布那天持有美国股市 | 确认失败（发表以后为负） | 择时超额 +0.1%/年（t = 0.13）；训练段 / 验证段 t 1.37 / −1.44；平移检验 p = 0.002 | [详情](reports/322_PF1_us_pre_fomc_drift.md) |
| 323 | OPX | 期权到期周：只在每月第三个星期五所在的那一周持有 | 确认失败（为负） | 择时超额 −2.4%/年（t = −2.48）；训练段 / 验证段 t −1.34 / −2.05；平移检验 p = 0.503 | [详情](reports/323_OPX_us_options_expiration_week.md) |
| 324 | PAY | 发薪日：只持有每月 15 日（或之前最后一个交易日）和之后 2 个交易日 | 确认失败（显著为负） | 择时超额 −2.3%/年（t = −3.72）；训练段 / 验证段 t −2.86 / −2.52；平移检验 p = 0.469 | [详情](reports/324_PAY_us_payday_effect.md) |
| 325 | VB1 | 波动率突破：收盘高于 20 日均线 + 1 个标准差就买入，跌回 20 日均线以下就卖 | 确认失败（验证段为负） | 择时超额 +2.7%/年（t = 3.21）；训练段 / 验证段 t 5.19 / −0.99；平移检验 p = 0.000 | [详情](reports/325_VB1_us_volatility_breakout.md) |
| 327 | LETF | 杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回 | 确认失败（爆仓） | 扣成本后年化 −5.2%（t = −0.58）；训练段 / 验证段 t −0.60 / 0.92 | [详情](reports/327_LETF_synthetic_leveraged_etf_decay.md) |
| 330 | VF1 | VIX 期货升水（每天的滚动收益 > 0.10 点）就做空前月 VIX 期货 | 确认失败（不显著） | 择时超额 +4.3%/年（t = 0.47）；训练段 / 验证段 t 0.90 / −0.21；平移检验 p = 0.202 | [详情](reports/330_VF1_short_vix_futures_contango.md) |
| 331 | VF2 | VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货 | 确认失败（不显著） | 择时超额 +13.4%/年（t = 1.03）；训练段 / 验证段 t 1.05 / 0.40；平移检验 p = 0.030 | [详情](reports/331_VF2_long_vix_futures_backwardation.md) |
| 332 | TA1 | 10 年期国债拍卖日收盘买入 10 年期国债，持有 5 个交易日 | 确认失败（为负） | 择时超额 −0.3%/年（t = −0.70）；训练段 / 验证段 t 0.76 / −1.27；平移检验 p = 0.210 | [详情](reports/332_TA1_treasury_post_auction_long.md) |
| 333 | TA2 | 一直持有 10 年期国债，只在 10 年期拍卖前 5 个交易日空仓 | 确认失败（不显著） | 择时超额 +0.4%/年（t = 0.84）；训练段 / 验证段 t −0.80 / 1.80；平移检验 p = 0.024 | [详情](reports/333_TA2_treasury_pre_auction_avoid.md) |
| 336 | PF1_F | PF1 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | 确认失败（为负） | 择时超额 −0.5%/年（t = −1.20）；训练段 / 验证段 t 0.84 / −2.40；平移检验 p = 0.064 | [详情](reports/336_PF1_F_us_pre_fomc_trend_filter.md) |
| 337 | OPX_F | OPX 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | 确认失败（为负） | 择时超额 −0.5%/年（t = −0.82）；训练段 / 验证段 t −0.76 / −0.56；平移检验 p = 0.068 | [详情](reports/337_OPX_F_us_opex_trend_filter.md) |
| 338 | PAY_F | PAY 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | 确认失败（显著为负） | 择时超额 −1.2%/年（t = −2.84）；训练段 / 验证段 t −1.68 / −2.34；平移检验 p = 0.156 | [详情](reports/338_PAY_F_us_payday_trend_filter.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；每一轮的登记和代码在 `r86/` 到 `r91/`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/arima_garch_calendar_vix_auction_failureprove && cd repos/arima_garch_calendar_vix_auction_failureprove
pip install numpy pandas statsmodels scipy scikit-learn arch openpyxl
py verify.py
```

不构成任何投资建议。
