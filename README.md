# 量化失败合集 / Quant Failure Archive

做过、跑过、最后没赚到钱的策略，在这里留一份可复现的档案。

不写"经验总结"，只写能重跑的数字：原始声称是什么、用什么数据复核、扣完成本和样本外之后还剩多少。每一条的代码、数据、验证脚本都在 [`repos/`](repos/) 下自己的文件夹里，下载下来就能自己跑一遍看我有没有骗人；每条的复现命令只下载那一个文件夹，不用拉整个仓库。（14–24、25–29、31–34、35–37、38–40、41–45、46–48、49–53、54–59、60–65、66–71、72–77、78–83、84–95、96–98、99–103、104–109、110–113、114–117、118–119、120–121、132–133、134–136、137–138、139–141、142–143 各来自一次事先登记的研究，每次研究共用一个文件夹。）

> 2026-12-10：原先每条一个独立仓库（`runningshark/xxx_failureprove`），已连同完整提交历史合并到本仓库的 `repos/xxx_failureprove/`，内容逐字节核对一致。以后新条目直接加在 `repos/` 下。

---

## 条目

| # | 策略 | 结论 | 关键数字 | 仓库 |
|---|------|------|----------|------|
| 01 | ETH 择时 · 遗传规划（GP） | **确认失败**（外部复核，不是原作者自评） | 样本外 **−5.3%**，最大回撤 **−58.4%** | [gp_eth_failureprove](repos/gp_eth_failureprove/) |
| 02 | ETH 择时 · 1 小时（趋势 + 动量） | **确认失败**（且「参数寻优」是假的；1d 分支亦为顺风） | 1h 全区间 **−85.5%**，回撤 **−90.5%**，612 笔；零成本仍 **−50.7%**。2026-11 复验 1d：计资金费后样本外 +228.7%，胜率 95.7% 那档 **−69.3%** | [eth_1h_failureprove](repos/eth_1h_failureprove/) |
| 03 | 1 小时 · 超卖接多（带止损） | **确认失败**（零成本也亏） | 样本外 BTC **−51%** / ETH **−83%**；零成本 BTC 全期 **−64%** | [h1_dip_stop_failureprove](repos/h1_dip_stop_failureprove/) |
| 04 | 1 小时 · 超卖接多（不止损） | **确认失败**（高胜率陷阱） | 胜率 89%–94%，样本外 BTC **−31%** / ETH **−56%**，单笔扛单 **−12.7%** | [h1_dip_nostop_failureprove](repos/h1_dip_nostop_failureprove/) |
| 05 | 1 小时 · 反转（跌了就买） | **确认失败**（被手续费吃光） | 样本外 BTC **−65%** / ETH **−62%**；零成本 **+213%**，约 3,500 笔换手 | [h1_reversal_failureprove](repos/h1_reversal_failureprove/) |
| 06 | 日线 · 均值回归（连跌接多） | **不值得交易**（没亏，但赚得太少） | 7 年 BTC **+1.8%** / ETH **+5.5%**；样本外六币 −1.9%～+2.4%，同期持有 BTC +39%；81 组参数夏普全部 < 0.5 | [d1_meanrev_failureprove](repos/d1_meanrev_failureprove/) |
| 07 | 1 小时 · 突破（48 小时，海龟式） | **确认失败**（样本外衰减，做空版亏损） | 只做多样本外夏普中位 **0.27**（训练段约 1.0），BTC +11% vs 持有 +42%；允许做空后全期 BTC **−27%**、XRP **−86%** | [h1_breakout_failureprove](repos/h1_breakout_failureprove/) |
| 08 | 1 小时 · 动量（168 小时） | **确认失败**（手续费吃掉全部优势） | 只做多样本外 BTC **−4%**（持有 +48%），六币三亏；最近一年六币全亏；零成本样本外全正，扣成本后一半变负；允许做空 BNB **−65%** | [h1_momentum_failureprove](repos/h1_momentum_failureprove/) |
| 09 | 日线 · 突破 + 订单流过滤 | **指标无效**（加上后没有变好） | 订单流和未来 1/7/30 日收益相关系数 ≈ 0；6 币合计样本外 **+84R → +72R**（不加过滤 → 加过滤）；10 组参数训练段无一组超过不加过滤 | [d1_flow_filter_failureprove](repos/d1_flow_filter_failureprove/) |
| 10 | 日线 · 资金费套息（现货多 + 永续空） | **收益衰减**（不亏钱，但已不值得占用资金） | 6 币全期都为正（+20%～+54%），但年化 2024 年前 5.6% → 2024 年后 2.1% → 2025 年后 **0.4%**；105 组参数最好一组 2025 年后也只有 1.1% | [d1_funding_carry_failureprove](repos/d1_funding_carry_failureprove/) |
| 11 | 日线 · 布林带收缩突破（squeeze） | **指标无效**（收缩条件越严越差） | 收缩分位 10% → 25% → 60% → 不要求收缩：样本外 +23R → +76R → +105R → +101R；默认版两段都输给普通 20 日突破（+159R vs +223R / +76R vs +84R），BTC 样本外亏损 | [d1_squeeze_failureprove](repos/d1_squeeze_failureprove/) |
| 12 | 日线 · 均线择时（100 日，满仓） | **基准·待改进**（不是失败） | 2024 年后 6 币 5 个跑赢持有（ETH +43% vs −27%），夏普 0.56，和突破策略相当；但满仓无止损，平均最大回撤 **−51%**（最深 −69%） | [d1_ma_baseline_failureprove](repos/d1_ma_baseline_failureprove/) |
| 13 | 4H · 维纳斯通道引擎（Vegas 隧道 + 主区 + MACD + 斐位） | **确认失败**（前视偏差 + 参数过拟合） | 看板原声称 **+87.4%**；前视 **+19.0%** vs 实时 **−1.0%**；参数样本内最优 **+76.3% → 样本外 −4.1%**，样本外 36 组全负 | [vegas_channel_failureprove](repos/vegas_channel_failureprove/) |
| 14 | 周线 · 横截面动量（7 天） | **确认失败**（零成本勉强，扣成本后不显著） | 零成本 t 2.48，扣成本后 t **1.75**；年换手 73 倍；成本翻倍 t 1.03 | [factor_study_failureprove · X1](repos/factor_study_failureprove/reports/14_X1_xs_momentum_7d.md) |
| 15 | 周线 · 横截面动量（28 天） | **确认失败**（没有信号） | 年化 +9.0%，t **0.85**；样本外年化 +3.6%（t 0.28） | [factor_study_failureprove · X2](repos/factor_study_failureprove/reports/15_X2_xs_momentum_28d.md) |
| 16 | 周线 · 横截面动量（90 天） | **确认失败**（方向相反） | 年化 **−14.0%**，回撤 **−76.9%**；样本外年化 −28.2%（t −2.19）；5 个变体全负 | [factor_study_failureprove · X3](repos/factor_study_failureprove/reports/16_X3_xs_momentum_90d.md) |
| 17 | 周线 · 资金费 30 天多空 | **确认失败**（信号被平均掉） | 年化 +4.0%，t **0.44**；晚一天执行 −0.6%；样本外累计 −3.7% | [factor_study_failureprove · X5](repos/factor_study_failureprove/reports/17_X5_funding_30d.md) |
| 18 | 日线 · 横截面一日反转 | **确认失败**（零成本也亏） | 零成本年化 **−5.0%**；年换手 495 倍，净年化 **−54.5%**，回撤 −97.8% | [factor_study_failureprove · X8](repos/factor_study_failureprove/reports/18_X8_xs_reversal_1d.md) |
| 19 | 周线 · 30 币分散趋势（现货） | **确认失败**（对 BTC 没有超额） | 夏普 0.53，对 BTC 超额 t **0.20**（贝塔 0.30）；样本外累计 **−13.5%** | [factor_study_failureprove · T1](repos/factor_study_failureprove/reports/19_T1_trend_spot.md) |
| 20 | 周线 · 30 币分散趋势（永续多空） | **确认失败**（样本外转负） | 训练段 t 2.01 → 样本外 t **−0.32**；2024–2026 年 +0.0% / −3.7% / −15.1% | [factor_study_failureprove · T2](repos/factor_study_failureprove/reports/20_T2_trend_perp.md) |
| 21 | 周线 · 波动率管理的 BTC | **指标无效**（没有超额） | 夏普 0.57 vs 持有 0.59；对 BTC 超额 t **0.20**；回撤 −64.9% vs −81.2% | [factor_study_failureprove · T3](repos/factor_study_failureprove/reports/21_T3_btc_vol_managed.md) |
| 22 | 周线 · 跨资产趋势（25 个市场） | **确认失败**（成本吃掉一半，仍不显著） | 19.9 年：零成本夏普 0.47 → 扣成本 **0.25**（t 1.21）；成本翻倍 0.04；2023–2025 连亏 | [factor_study_failureprove · T5](repos/factor_study_failureprove/reports/22_T5_cross_asset_trend.md) |
| 23 | 周线 · 资金费篮子（挑费率最高的币） | **收益衰减** | 超过国债利率：训练段每年 +8.7% → 样本外每年 **−3.5%**；2022 年起年年为负 | [factor_study_failureprove · C1](repos/factor_study_failureprove/reports/23_C1_funding_basket.md) |
| 24 | 周线 · 多 BTC 空山寨 | **确认失败**（不显著，山寨季巨亏） | t **0.76**；2021 年 **−51.4%**，回撤 −56.1%；训练段年化 −2.7% | [factor_study_failureprove · S1](repos/factor_study_failureprove/reports/24_S1_btc_vs_alts.md) |
| 25 | 周线 · 做空新上线的币（第 7–90 天） | **确认失败**（新币会跌，但做空不赚钱） | 新币第 7–90 天 76% 下跌（中位数 −39.0%），做空却年化 **−8.5%**、回撤 **−81.3%**；做空一年要付约 11.6% 资金费 | [factor_study2_failureprove · N1](repos/factor_study2_failureprove/reports/25_N1_new_listing_short_7_90.md) |
| 26 | 周线 · 做空新上线的币（第 91–365 天） | **确认失败**（牛市里被逼空） | 年化 **−8.1%**，t −0.82；2021 年 **−44.1%**；5 个变体全负 | [factor_study2_failureprove · N2](repos/factor_study2_failureprove/reports/26_N2_new_listing_short_91_365.md) |
| 27 | 周线 · 散户多空比（反向） | **确认失败**（样本外反转） | 训练段 t 2.10 → 验证段 **−12.0%**（t −1.18）；全区间 t **0.62**；收益主要是资金费 | [factor_study2_failureprove · P1](repos/factor_study2_failureprove/reports/27_P1_retail_ls_ratio.md) |
| 28 | 周线 · 大户持仓多空比（跟随） | **确认失败**（跟着大户反而亏） | 年化 **−8.5%**，t **−1.49**；两段都亏，4 个变体全负 | [factor_study2_failureprove · P2](repos/factor_study2_failureprove/reports/28_P2_top_trader_ratio.md) |
| 29 | 周线 · 持仓量增速（反向） | **确认失败**（方向相反） | 年化 **−20.5%**，t **−3.12**（方向相反）；反过来扣成本后 t 1.23，验证段 +0.3% | [factor_study2_failureprove · P3](repos/factor_study2_failureprove/reports/29_P3_oi_growth.md) |
| 30 | 日线 · 技术指标规则大全（467 条，30 币等权） | **确认失败**（最好的一条和运气分不出来） | 最大 t 2.85，校正“试了 467 条”后 p **0.16**；成本翻倍 p 0.34；训练段最好的规则验证段 t **0.48**；KD 12 条全负 | [d1_indicator_zoo_failureprove](repos/d1_indicator_zoo_failureprove/) |
| 31 | 周 · 每周卖出 BTC 平值跨式（不对冲） | **确认失败**（权利金刚好抵掉赔付） | 年化 **+1.9%**，t 0.12，回撤 **−77.3%**；每周收权利金 5.94%、赔 5.83%；最差一周亏 38.8% | [w1_short_straddle_failureprove · V1](repos/w1_short_straddle_failureprove/reports/31_V1_btc_short_straddle.md) |
| 32 | 周 · 每周卖出 ETH 平值跨式（不对冲） | **确认失败**（权利金抵不掉赔付） | 年化 **−3.8%**，t −0.24，回撤 **−86.9%**；每周收 7.26%、赔 7.27% | [w1_short_straddle_failureprove · V2](repos/w1_short_straddle_failureprove/reports/32_V2_eth_short_straddle.md) |
| 33 | 周 · 每周卖出 BTC 平值跨式（每天对冲） | **确认失败**（对冲后仍不显著） | 年化 +6.8%，t **0.98**；对冲成本每年 5.5%；权利金打 95 折 → **−8.5%** | [w1_short_straddle_failureprove · V3](repos/w1_short_straddle_failureprove/reports/33_V3_btc_short_straddle_hedged.md) |
| 34 | 周 · 每周卖出 ETH 平值跨式（每天对冲） | **确认失败**（对冲后仍为负） | 年化 **−5.0%**，t −0.59；训练段、验证段都为负 | [w1_short_straddle_failureprove · V4](repos/w1_short_straddle_failureprove/reports/34_V4_eth_short_straddle_hedged.md) |
| 35 | 日线 · 距离法配对交易 | **确认失败**（零成本也不赚） | 年化 **−2.7%**，t −0.78；零成本也是 −1.0%；4 个变体全负 | [pairs_trading_failureprove · S1](repos/pairs_trading_failureprove/reports/35_S1_distance_pairs.md) |
| 36 | 日线 · 协整配对交易 | **确认失败**（方向相反） | 年化 **−16.7%**，t **−3.24**（方向相反），每年都亏；反过来扣成本后 t 2.44，没到门槛 | [pairs_trading_failureprove · S2](repos/pairs_trading_failureprove/reports/36_S2_cointegration_pairs.md) |
| 37 | 日线 · ETH/BTC 比值回归 | **确认失败**（没有信号） | 年化 +0.7%，t **0.09**；验证段 −1.4%；六年多只开仓 36 次 | [pairs_trading_failureprove · S3](repos/pairs_trading_failureprove/reports/37_S3_ethbtc_ratio.md) |
| 38 | 1 小时 · CME 缺口回补 | **确认失败**（高胜率陷阱） | 赚钱的占 72%，年化 **−19.5%**，回撤 −88.0%；回补的平均赚 2.4%，没回补的平均亏 7.9%；零成本也是 −14.0% | [h1_calendar_failureprove · G1](repos/h1_calendar_failureprove/reports/38_G1_cme_gap.md) |
| 39 | 1 小时 · 议息前 24 小时做多 | **确认失败**（只有 2020 年有效） | 年化 +4.8%，t **1.41**；验证段 −2.6%；去掉 2020 年只剩 +0.3% | [h1_calendar_failureprove · F1](repos/h1_calendar_failureprove/reports/39_F1_pre_fomc.md) |
| 40 | 1 小时 · 每天 21–23 点（UTC）做多 | **确认失败**（被手续费吃光） | 年化 **−47.4%**（成本一年 73%）；零成本 +25.6%（t 4.35），但每笔只有 +0.07% | [h1_calendar_failureprove · T1](repos/h1_calendar_failureprove/reports/40_T1_hours_21_23.md) |
| 41 | 日线 · 解锁前 14 天做空 | **确认失败**（不显著，挑日子没有用） | 年化 +4.3%，t **1.15**；解锁前下跌的占 63%（不是 90%），相对大盘平均只跑输 1.5%；随机日期的 t 平均 0.96 | [token_events_failureprove · U1](repos/token_events_failureprove/reports/41_U1_short_before_unlock.md) |
| 42 | 日线 · 解锁后 14 天做空 | **确认失败**（前段是亏的） | 年化 +3.4%，t **0.95**；前段 −3.3%；随机日期的 t 平均 1.29，比真实日期高 | [token_events_failureprove · U2](repos/token_events_failureprove/reports/42_U2_short_after_unlock.md) |
| 43 | 周线 · 稀释多空（空临近解锁的，多已经放完的） | **确认失败**（不显著） | 年化 +9.3%，t **1.20**，回撤 −29.2%；多头换成普通篮子变成 −2.2% | [token_events_failureprove · U3](repos/token_events_failureprove/reports/43_U3_dilution_long_short.md) |
| 44 | 日线 · 下架公告后做空 | **确认失败**（样本不足，放宽后亏损） | 合格事件只有 **17** 个；公告当天中位数 −21.3%（吃不到），之后平均 +21.1%（逼空）；门槛放宽后年化 −10.2% | [token_events_failureprove · D1](repos/token_events_failureprove/reports/44_D1_short_after_delist_notice.md) |
| 45 | 日线 · 观察标签后做空 | **确认失败**（消息当天就消化完了） | 年化 +3.1%，t **1.02**；公告当天中位数 −12.0%（吃不到），之后相对大盘平均 +0.4% | [token_events_failureprove · M1](repos/token_events_failureprove/reports/45_M1_short_after_monitoring_tag.md) |
| 46 | 周线 · 非流动性溢价 | **确认失败**（方向相反） | 年化 **−18.6%**，t −1.84（方向相反）；验证段 t −2.83；4 个变体全负 | [volume_liquidity_failureprove · L1](repos/volume_liquidity_failureprove/reports/46_L1_illiquidity_premium.md) |
| 47 | 周线 · 成交量冲击 | **确认失败**（没有信号） | 年化 +6.1%，t **0.64**；零成本 t 1.15；变体有正有负 | [volume_liquidity_failureprove · L2](repos/volume_liquidity_failureprove/reports/47_L2_volume_shock.md) |
| 48 | 周线 · 量价配合 | **指标无效**（加了成交量条件反而更差） | 年化 +10.7%，t **0.74**；不加成交量条件是 +27.3%（t 1.91），缩量的那一半是 +20.1%（t 1.70） | [volume_liquidity_failureprove · L3](repos/volume_liquidity_failureprove/reports/48_L3_volume_confirmed_momentum.md) |
| 49 | 日线 · MVRV 估值择时 | **确认失败**（不显著，14 年只离场 3 次） | 择时超额 +23.5%，t **2.19**，平移检验 p 0.064；14 年只离场 3 次，钱比一直持有少（2,568 倍对 16,253 倍）；原文的 3.7 事后重算 t 3.14，也没过 3.3 | [onchain_timing_failureprove · O1](repos/onchain_timing_failureprove/reports/49_O1_mvrv_valuation.md) |
| 50 | 日线 · 交易所余额下降就持有 | **确认失败**（没有信号） | 择时超额 +5.7%，t **0.61**；验证段 −0.7%；余额上升的日子 BTC 反而涨得多（+109.5% 对 +77.3%） | [onchain_timing_failureprove · O2](repos/onchain_timing_failureprove/reports/50_O2_exchange_balance.md) |
| 51 | 日线 · 活跃地址上升就持有 | **确认失败**（2020 年以后失效） | 择时超额 +10.6%，t **1.24**；训练段 t 1.72，验证段 **0.0%**；2024 年 BTC 涨 121%，它只有 15% 的时间在场 | [onchain_timing_failureprove · O3](repos/onchain_timing_failureprove/reports/51_O3_active_addresses.md) |
| 52 | 日线 · 哈希率带 | **确认失败**（没有信号） | 择时超额 +2.4%，t **0.37**；验证段 −1.3%；变体有正有负 | [onchain_timing_failureprove · O4](repos/onchain_timing_failureprove/reports/52_O4_hash_ribbons.md) |
| 53 | 日线 · Puell 倍数择时 | **确认失败**（顶部线再也没碰到，2020 年以后没有交易） | 择时超额 +20.2%，t **1.88**；顶部线 4 在 2018-01-06 之后再没碰到，2020 年以后 **0 次交易** | [onchain_timing_failureprove · O5](repos/onchain_timing_failureprove/reports/53_O5_puell_multiple.md) |
| 54 | 1 小时 · 扫前低（前高）后收回 | **确认失败**（比随手进场还差） | 每笔净 R **−0.315**（其中成本 0.253R），t −18.53；比随手进场差 0.054R（t −3.58） | [h1_price_action_failureprove · P1](repos/h1_price_action_failureprove/reports/54_P1_liquidity_sweep.md) |
| 55 | 1 小时 · 前低下方挂单接针 | **确认失败**（比随手进场还差） | 每笔净 R **−0.174**，t −12.38；比随手进场差 0.065R（t −4.65）；“K 线里先算止盈”时随手挂单也赚钱 | [h1_price_action_failureprove · P2](repos/h1_price_action_failureprove/reports/55_P2_limit_below_swing_low.md) |
| 56 | 1 小时 · FVG（失衡缺口）回踩 | **确认失败**（和随手进场一样） | 每笔净 R **−0.068**，t −4.11；和随手进场比 +0.004R（t 0.26） | [h1_price_action_failureprove · P3](repos/h1_price_action_failureprove/reports/56_P3_fair_value_gap.md) |
| 57 | 1 小时 · 订单块回踩 | **确认失败**（比随手进场还差） | 每笔净 R **−0.162**，t −10.40；比随手进场差 0.042R（t −2.70）；“K 线里先算止盈”时随手挂单也赚钱 | [h1_price_action_failureprove · P4](repos/h1_price_action_failureprove/reports/57_P4_order_block.md) |
| 58 | 1 小时 · 锤子线、射击之星 | **确认失败**（比随手进场还差） | 每笔净 R **−0.217**，t −10.51；比随手进场差 0.070R（t −3.49） | [h1_price_action_failureprove · P5](repos/h1_price_action_failureprove/reports/58_P5_pin_bar.md) |
| 59 | 1 小时 · 吞没形态 | **确认失败**（和随手进场一样） | 每笔净 R **−0.100**，t −4.99；和随手进场比 +0.021R（t 1.08） | [h1_price_action_failureprove · P6](repos/h1_price_action_failureprove/reports/59_P6_engulfing.md) |
| 60 | 1 小时 · 斐波那契 0.618 回撤挂单 | **确认失败**（和随手进场一样） | 每笔净 R **−0.143**，t −7.76；和随手挂单比 +0.002R（t 0.11）；“K 线里先算止盈”时随手挂单也赚钱 | [h1_levels_divergence_failureprove · F1](repos/h1_levels_divergence_failureprove/reports/60_F1_fibonacci_618.md) |
| 61 | 1 小时 · 整数关口挂单 | **确认失败**（比随手进场还差） | 每笔净 R **−0.111**，t −16.67；比随手挂单差 0.024R（t −3.89），每一年都差 | [h1_levels_divergence_failureprove · F2](repos/h1_levels_divergence_failureprove/reports/61_F2_round_numbers.md) |
| 62 | 1 小时 · 枢轴点 S1、R1 挂单 | **确认失败**（和随手进场一样） | 每笔净 R **−0.127**，t −9.16；和随手挂单比 +0.002R（t 0.17）；“K 线里先算止盈”时 t 12.14，但随手挂单赚得更多 | [h1_levels_divergence_failureprove · F3](repos/h1_levels_divergence_failureprove/reports/62_F3_pivot_points.md) |
| 63 | 1 小时 · VWAP 回踩 | **确认失败**（2024 年起不比随手进场好） | 每笔净 R **−0.078**，t −6.07；比随手挂单好 +0.025R（t 2.08），2024 年起没有了 | [h1_levels_divergence_failureprove · F4](repos/h1_levels_divergence_failureprove/reports/63_F4_vwap_pullback.md) |
| 64 | 1 小时 · RSI 背离 | **确认失败**（好一点但不显著，付不起成本） | 每笔净 R **−0.102**，t −5.06；比随手进场好 +0.033R（t 1.70），成本是它的 4 倍 | [h1_levels_divergence_failureprove · F5](repos/h1_levels_divergence_failureprove/reports/64_F5_rsi_divergence.md) |
| 65 | 1 小时 · MACD 背离 | **确认失败**（好一点但不显著，付不起成本） | 每笔净 R **−0.121**，t −5.14；比随手进场好 +0.029R（t 1.26），成本是它的 5 倍 | [h1_levels_divergence_failureprove · F6](repos/h1_levels_divergence_failureprove/reports/65_F6_macd_divergence.md) |
| 66 | 1 小时 · 双底、双顶 | **确认失败**（和随手进场一样） | 每笔净 R **−0.097**，t −3.38；和随手进场比 −0.021R（t −0.73） | [h1_patterns_chan_failureprove · G1](repos/h1_patterns_chan_failureprove/reports/66_G1_double_top_bottom.md) |
| 67 | 1 小时 · 头肩底、头肩顶 | **确认失败**（好一点但不显著，样本少） | 每笔净 R **−0.058**，t −1.18；比随手进场好 +0.058R（t 1.16），只有 981 笔 | [h1_patterns_chan_failureprove · G2](repos/h1_patterns_chan_failureprove/reports/67_G2_head_and_shoulders.md) |
| 68 | 1 小时 · 收敛三角形突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.081**，t −3.54；和随手进场比 +0.021R（t 0.94） | [h1_patterns_chan_failureprove · G3](repos/h1_patterns_chan_failureprove/reports/68_G3_triangle_breakout.md) |
| 69 | 1 小时 · 缠论一买、一卖（笔的背驰） | **确认失败**（和随手进场一样） | 每笔净 R **−0.150**，t −7.08；和随手进场比 −0.004R（t −0.17）；每笔成本 0.151R | [h1_patterns_chan_failureprove · C1](repos/h1_patterns_chan_failureprove/reports/69_C1_chan_buy1.md) |
| 70 | 1 小时 · 缠论二买、二卖 | **确认失败**（和随手进场一样） | 每笔净 R **−0.193**，t −7.59；和随手进场比 +0.022R（t 0.90）；每笔成本 0.203R | [h1_patterns_chan_failureprove · C2](repos/h1_patterns_chan_failureprove/reports/70_C2_chan_buy2.md) |
| 71 | 1 小时 · 缠论三买、三卖 | **确认失败**（和随手进场一样） | 每笔净 R **−0.190**，t −8.06；和随手进场比 +0.001R（t 0.06）；每笔成本 0.193R | [h1_patterns_chan_failureprove · C3](repos/h1_patterns_chan_failureprove/reports/71_C3_chan_buy3.md) |
| 72 | 1 小时 · 网格（合约中性网格） | **确认失败**（单边行情里大亏） | 年化 **−74.7%**，t −2.60；打乱顺序也亏（−58.1%）；涨超过 50% 的季度平均 −103% | [h1_position_mgmt_failureprove · E1](repos/h1_position_mgmt_failureprove/reports/72_E1_grid_neutral.md) |
| 73 | 1 小时 · 马丁格尔（摊平加仓） | **确认失败**（赚的是上涨，不是摊平） | 年化 **+15.0%**，t 1.09；打乱以后 +18.9%（更高）；每轮止盈 99.3%，但 84% 的机器人季度末亏着平仓 | [h1_position_mgmt_failureprove · E2](repos/h1_position_mgmt_failureprove/reports/73_E2_martingale_dca.md) |
| 74 | 1 小时 · 随机进场加移动止损（Van Tharp） | **确认失败**（有一点趋势，付不起成本） | 每笔净 R **−0.042**，t −2.93；比打乱多 +0.048R（t 3.42），付不起每笔 0.070R 的成本 | [h1_position_mgmt_failureprove · E3](repos/h1_position_mgmt_failureprove/reports/74_E3_random_entry_trailing_stop.md) |
| 75 | 1 小时 · 保本止损 | **确认失败**（没有改进） | 改进 **−0.004**R，t −1.20；胜率 34% → 30% | [h1_position_mgmt_failureprove · E4](repos/h1_position_mgmt_failureprove/reports/75_E4_breakeven_stop.md) |
| 76 | 1 小时 · 分批止盈 | **确认失败**（胜率变高，赚的一样） | 改进 **−0.001**R，t −0.13；胜率 34% → 50%，赚的一样 | [h1_position_mgmt_failureprove · E5](repos/h1_position_mgmt_failureprove/reports/76_E5_partial_take_profit.md) |
| 77 | 1 小时 · 浮盈加仓 | **确认失败**（多赚的被成本吃光） | 改进 **−0.001**R，t −0.02；不扣成本多 +0.147R（t 3.18），被成本吃光 | [h1_position_mgmt_failureprove · E6](repos/h1_position_mgmt_failureprove/reports/77_E6_pyramiding.md) |
| 78 | 日线 · 负资金费做多 | **确认失败**（2024 年起没有了） | 每笔净 **+0.79%**，t 1.70；超出随手进场 +1.12%（t 2.45），验证段只有 +0.20% | [d1_funding_rotation_factors_failureprove · H1](repos/d1_funding_rotation_factors_failureprove/reports/78_H1_negative_funding_long.md) |
| 79 | 日线 · 升水过高做空 | **确认失败**（牛市里做空，还是亏） | 每笔净 **−0.87%**，t −0.73；随手做空更亏（−1.75%）；拿掉 LUNA 那一笔是 −1.13% | [d1_funding_rotation_factors_failureprove · H2](repos/d1_funding_rotation_factors_failureprove/reports/79_H2_high_basis_short.md) |
| 80 | 1 小时 · BTC 领涨、山寨补涨 | **确认失败**（落后的不补涨） | 每笔净 **−0.31%**，t −1.58；超出随手进场 −0.27%（t −1.35），落后的没有补涨 | [d1_funding_rotation_factors_failureprove · H3](repos/d1_funding_rotation_factors_failureprove/reports/80_H3_btc_lead_alt_catchup.md) |
| 81 | 日线 · BTC 强势之后换山寨 | **确认失败**（没有规律） | 每笔净 **+0.05%**，t 0.07；做多篮子 +1.60%，反过来 −1.36% | [d1_funding_rotation_factors_failureprove · H4](repos/d1_funding_rotation_factors_failureprove/reports/81_H4_btc_alt_rotation.md) |
| 82 | 周度 · 低贝塔（Betting Against Beta） | **确认失败**（主要是拿着 BTC） | 年化 **+20.8%**，t 1.74；平均净多头 40%，对市场和 BTC 回归后截距 +8.4%（t 0.82） | [d1_funding_rotation_factors_failureprove · H5](repos/d1_funding_rotation_factors_failureprove/reports/82_H5_low_beta_bab.md) |
| 83 | 周度 · 偏度（彩票效应） | **确认失败**（做空彩票币亏钱） | 年化 **−15.2%**，t −1.20；超出随手选币 −6.8%（t −0.55） | [d1_funding_rotation_factors_failureprove · H6](repos/d1_funding_rotation_factors_failureprove/reports/83_H6_skewness_lottery.md) |
| 84 | 周度 · 主动买入占比（订单流） | **确认失败**（2024 年起变弱） | 年化 **+21.8%**，t 1.88；验证段 +6.8%（t 0.43） | [orderflow_ml_macro_failureprove · OF1](repos/orderflow_ml_macro_failureprove/reports/84_OF1_taker_share_weekly.md) |
| 85 | 日线 · 主动买入占比的极端日 | **确认失败**（扣成本后是 0） | 每笔净 **+0.01%**，t 0.05；超出随手进场 +0.67% 是因为随手进场亏（−0.45%） | [orderflow_ml_macro_failureprove · OF2](repos/orderflow_ml_macro_failureprove/reports/85_OF2_taker_share_extreme.md) |
| 86 | 日线 · 大单日跟随 | **确认失败**（和随手进场差不多） | 每笔净 **+0.48%**，t 1.05；超出随手进场 +0.13%（t 0.31） | [orderflow_ml_macro_failureprove · OF3](repos/orderflow_ml_macro_failureprove/reports/86_OF3_big_trade_days.md) |
| 87 | 周度 · 岭回归选币（机器学习） | **确认失败**（排名有用，组合不显著） | 年化 **+17.0%**，t 1.32；排名相关 0.132（t 5.27），多空 3 个币被几周大亏拖住 | [orderflow_ml_macro_failureprove · ML1](repos/orderflow_ml_macro_failureprove/reports/87_ML1_ridge_weekly.md) |
| 88 | 周度 · 梯度提升树选币（机器学习） | **确认失败**（扣成本后接近 0） | 年化 **+2.3%**，t 0.18；排名相关 0.126（t 5.33） | [orderflow_ml_macro_failureprove · ML2](repos/orderflow_ml_macro_failureprove/reports/88_ML2_gbm_weekly.md) |
| 89 | 日线 · BTC 隐含波动率飙升后做多 | **确认失败**（样本太小，验证段为负） | 32 笔每笔 **+1.05%**，t 0.97；验证段 −0.97% | [orderflow_ml_macro_failureprove · V1](repos/orderflow_ml_macro_failureprove/reports/89_V1_bvol_spike_long.md) |
| 90 | 择时 · 波动率风险溢价为正时持有 BTC | **确认失败**（没有择时超额） | 择时超额 **+1.4%**，t 0.18；平移检验 p 0.39 | [orderflow_ml_macro_failureprove · V2](repos/orderflow_ml_macro_failureprove/reports/90_V2_vrp_timing.md) |
| 91 | 择时 · 实际利率下降时持有 BTC | **确认失败**（没有择时超额） | 择时超额 **+1.3%**，t 0.12；1 → 4.25（持有 16.42） | [orderflow_ml_macro_failureprove · M1](repos/orderflow_ml_macro_failureprove/reports/91_M1_real_yield_timing.md) |
| 92 | 择时 · 美元走弱时持有 BTC | **确认失败**（没有择时超额） | 择时超额 **+5.2%**，t 0.46；1 → 6.41（持有 16.42） | [orderflow_ml_macro_failureprove · M2](repos/orderflow_ml_macro_failureprove/reports/92_M2_dollar_timing.md) |
| 93 | 1 小时 · FOMC 公布前 24 小时做多 BTC | **确认失败**（只来自 2020 年） | 每笔净 **+0.49%**，t 1.31；去掉 2020 年 +0.06%；和第 39 条是同一个说法 | [orderflow_ml_macro_failureprove · M3](repos/orderflow_ml_macro_failureprove/reports/93_M3_pre_fomc_drift.md) |
| 94 | 择时 · 恐惧贪婪指数 | **确认失败**（卖早了，跑输持有） | 择时超额 **−17.1%**，t −1.84；1 → 0.94（持有 7.54） | [orderflow_ml_macro_failureprove · S1](repos/orderflow_ml_macro_failureprove/reports/94_S1_fear_greed_timing.md) |
| 95 | 日线 · BTC 市占率趋势 | **确认失败**（顺着市占率做是亏的） | 每笔净 **−0.50%**，t −0.81；做多 BTC 那边 −1.30% | [orderflow_ml_macro_failureprove · D1](repos/orderflow_ml_macro_failureprove/reports/95_D1_btc_dominance_trend.md) |
| 96 | 择时 · 梅耶倍数（BTC） | **确认失败**（卖早了、买贵了） | 择时超额 **+13.4%**，t 1.19；验证段 +0.8%；1 → 863（持有 5,656） | [d1_btc_cycle_seasonality_failureprove · P1](repos/d1_btc_cycle_seasonality_failureprove/reports/96_P1_mayer_multiple.md) |
| 97 | 择时 · 两年均线乘数（BTC） | **确认失败**（2021 年没碰到线） | 择时超额 **+12.8%**，t 1.12；2018 年以后一直满仓 | [d1_btc_cycle_seasonality_failureprove · P3](repos/d1_btc_cycle_seasonality_failureprove/reports/97_P3_two_year_ma_multiplier.md) |
| 98 | 择时 · 五月卖出（Sell in May，BTC） | **确认失败**（没有择时超额） | 择时超额 **−0.2%**，t −0.02；平移检验 p 0.37 | [d1_btc_cycle_seasonality_failureprove · S1](repos/d1_btc_cycle_seasonality_failureprove/reports/98_S1_sell_in_may.md) |
| 99 | 周度 · 52 周高点 | **确认失败**（这一轮最接近，但 t 不到 2） | 年化 **+22.4%**，t 1.86；超出随手选币 +30.8%（t 2.47），训练段 t 0.74 | [resid_mom_usdt_failureprove · X1](repos/resid_mom_usdt_failureprove/reports/99_X1_52w_high_weekly.md) |
| 100 | 周度 · 残差动量（去掉大盘） | **确认失败**（扣成本后接近 0） | 年化 **+1.5%**，t 0.12；验证段 −3.4% | [resid_mom_usdt_failureprove · X2](repos/resid_mom_usdt_failureprove/reports/100_X2_residual_momentum_weekly.md) |
| 101 | 周度 · 残差短期反转（去掉大盘） | **确认失败**（方向反了，反过来也付不起成本） | 年化 **−15.6%**，t −1.26；反过来也付不起成本 | [resid_mom_usdt_failureprove · X3](repos/resid_mom_usdt_failureprove/reports/101_X3_residual_reversal_weekly.md) |
| 102 | 日线 · USDT 增发后做多 BTC | **确认失败**（只是赶上了牛市） | 每笔净 **+1.79%**，t 2.39；超出随手进场 +0.62%（t 0.87） | [resid_mom_usdt_failureprove · E1](repos/resid_mom_usdt_failureprove/reports/102_E1_usdt_mint_long_btc.md) |
| 103 | 日线 · 现货带动还是合约带动的大涨 | **确认失败**（两种大涨之后没有区别） | 每笔净 **+0.03%**，t 0.11；现货带动做多 +0.66%，合约带动做空 −0.68% | [resid_mom_usdt_failureprove · E2](repos/resid_mom_usdt_failureprove/reports/103_E2_spot_vs_perp_led_pumps.md) |
| 104 | 日线 · 广度推力后做多 BTC | **确认失败**（不如随手挑一天买） | 每笔净 **+2.04%**，t 0.63；随手进场 +3.08% | [m2_orderbook_cny_failureprove · B1](repos/m2_orderbook_cny_failureprove/reports/104_B1_breadth_thrust_long_btc.md) |
| 105 | 择时 · 美国 M2 增长时持有 BTC（滞后 70 天） | **确认失败**（错过了 2023 年的上涨） | 择时超额 **−2.9%**，t −0.64；1 → 2,559（持有 5,656） | [m2_orderbook_cny_failureprove · M4](repos/m2_orderbook_cny_failureprove/reports/105_M4_us_m2_lag_timing.md) |
| 106 | 择时 · 订单簿买盘厚时持有 BTC | **确认失败**（没有预测力，换仓太多） | 择时超额 **−12.5%**，t −1.13；不扣成本 +2.8% | [m2_orderbook_cny_failureprove · OB1](repos/m2_orderbook_cny_failureprove/reports/106_OB1_orderbook_bid_heavy_timing.md) |
| 107 | 日线 · 订单簿极端失衡跟着做 | **确认失败**（扣成本后接近 0） | 每笔净 **+0.15%**，t 0.38；超出随手进场 +0.23% | [m2_orderbook_cny_failureprove · OB2](repos/m2_orderbook_cny_failureprove/reports/107_OB2_orderbook_extreme_imbalance.md) |
| 108 | 1 小时 · 资金费高时结算前做空 | **确认失败**（结算前后价格反而在涨） | 每笔净 **−0.30%**，t −3.17；结算后 1 小时反而涨 0.159% | [m2_orderbook_cny_failureprove · FS1](repos/m2_orderbook_cny_failureprove/reports/108_FS1_short_before_funding.md) |
| 109 | 择时 · 春节前两周空仓（BTC） | **确认失败**（春节前多数年份在涨） | 择时超额 **−5.4%**，t −1.31；春节前 14 天 14 年里涨了 9 年 | [m2_orderbook_cny_failureprove · CNY](repos/m2_orderbook_cny_failureprove/reports/109_CNY_flat_before_chinese_new_year.md) |
| 110 | 择时 · 美联储净流动性增加时持有 BTC | **确认失败**（不显著，换个算法就变负） | 择时超额 **+12.7%**，t 1.21；1 → 1,462（持有 5,656） | [fed_fees_stables_failureprove · NL1](repos/fed_fees_stables_failureprove/reports/110_NL1_fed_net_liquidity_timing.md) |
| 111 | 日线 · 链上手续费创一年新高就做空 | **确认失败**（做空亏钱，笔数太少） | 每笔净 **−2.30%**，t −0.55；17 笔 | [fed_fees_stables_failureprove · FE](repos/fed_fees_stables_failureprove/reports/111_FE_fee_spike_short.md) |
| 112 | 择时 · USDT 市占率低于 50 天平均时持有 BTC | **确认失败**（其实是 BTC 的均线，验证段变弱） | 择时超额 **+19.1%**，t 1.66；验证段 +4.2%，和 BTC 50 天均线 86% 相同 | [fed_fees_stables_failureprove · UD1](repos/fed_fees_stables_failureprove/reports/112_UD1_usdt_dominance_timing.md) |
| 113 | 择时 · 稳定币供给比率低时持有 BTC | **确认失败**（低的时候买反而跑输） | 择时超额 **−12.7%**，t −1.13；1 → 1.51（持有 7.27） | [fed_fees_stables_failureprove · SSR1](repos/fed_fees_stables_failureprove/reports/113_SSR1_stablecoin_supply_ratio_timing.md) |
| 114 | 日线 · 持仓量骤降后做多 BTC、ETH | **确认失败**（和随手进场差不多） | 每笔净 **+1.18%**，t 1.08；超出随手进场 +0.37%（t 0.34） | [oi_moon_calendar_failureprove · OI1](repos/oi_moon_calendar_failureprove/reports/114_OI1_oi_flush_long.md) |
| 115 | 日历 · 新月前后持有 BTC | **确认失败**（新月满月没有差别） | 择时超额 **−1.1%**，t −0.10；随机相位 p = 0.43 | [oi_moon_calendar_failureprove · MOON1](repos/oi_moon_calendar_failureprove/reports/115_MOON1_lunar_new_moon_timing.md) |
| 116 | 日历 · 只在周一持有 BTC | **确认失败**（不扣成本还在，付不起成本） | 择时超额 **+6.2%**，t 0.89；不扣成本 +16.6%（t 2.39） | [oi_moon_calendar_failureprove · DOW1](repos/oi_moon_calendar_failureprove/reports/116_DOW1_monday_effect_timing.md) |
| 117 | 日历 · 月末到月初持有 BTC | **确认失败**（2020 年以后没有了） | 择时超额 **+7.0%**，t 1.04；验证段 −2.3% | [oi_moon_calendar_failureprove · TOM1](repos/oi_moon_calendar_failureprove/reports/117_TOM1_turn_of_month_timing.md) |
| 118 | 日线 · 技术指标规则大全第二批（145 条，BTC） | **确认失败**（最好的一条和运气分不出来） | 最大 t 2.93，校正“试了 145 条”后 p **0.087**；训练段最好的规则验证段 t **−0.09** | [d1_indicator_zoo2_failureprove · A](repos/d1_indicator_zoo2_failureprove/reports/118_A_btc_indicator_zoo2.md) |
| 119 | 日线 · 技术指标规则大全第二批（145 条，每季度 10 个币） | **确认失败**（145 条里只有 1 条 t > 2） | 最大 t 2.58，校正后 p **0.166**；145 条里 t > 2 的只有 1 条 | [d1_indicator_zoo2_failureprove · B](repos/d1_indicator_zoo2_failureprove/reports/119_B_alt10_indicator_zoo2.md) |
| 120 | 日线 · TradingView 社区热门脚本（36 条，BTC） | **确认失败**（最好的一条和运气分不出来） | 最大 t 2.59，校正“试了 36 条”后 p **0.073**；训练段最好的规则验证段 t **0.31** | [tradingview_scripts_failureprove · A](repos/tradingview_scripts_failureprove/reports/120_A_btc_tradingview_scripts.md) |
| 121 | 日线 · TradingView 社区热门脚本（36 条，每季度 10 个币） | **确认失败**（没有一条 t > 2） | 最大 t 1.64，校正后 p **0.383**；36 条里没有一条 t > 2 | [tradingview_scripts_failureprove · B](repos/tradingview_scripts_failureprove/reports/121_B_alt10_tradingview_scripts.md) |
| 122 | 4 小时 · 指标大全换到 4 小时图（631 条，BTC） | **确认失败**（最好的一条和运气分不出来） | 最大 t 3.16，校正“试了 631 条”后 p **0.125**；训练段最好的规则验证段 t **0.87** | [h4_indicator_zoo_failureprove](repos/h4_indicator_zoo_failureprove/reports/122_A_btc_4h_indicator_zoo.md) |
| 124 | 1 小时 · 山寨币暴涨之后做空：TradingView 热门见顶脚本（20 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.08，校正“试了 20 条”后 p **0.66**；一涨就空每次平均 **−5.6%**，34 次 1 倍空单爆仓 | [pump_fade_tradingview_failureprove](repos/pump_fade_tradingview_failureprove/reports/124_pump_fade_tradingview.md) |
| 125 | 1 小时 · 山寨币暴涨之后：持仓量骤降、多空人数比做空（14 条，235 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.74，校正后 p **0.24**；训练段最好的规则 2026 年 **−1.4%**；空头扎堆时做空每笔 **−16.8%** | [oi_ls_pump_fade_failureprove](repos/oi_ls_pump_fade_failureprove/reports/125_oi_ls_pump_fade.md) |
| 126 | 1 小时 · 山寨币暴涨之后做空：TradingView 第二批热门脚本（背离、反转、见顶，20 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.03，校正后 p **0.70**；PORTAL 上"抓到顶"的 Tops/Bottoms 红星，268 次里持有 24 小时平均 **−0.8%** | [tv_reversal_divergence_failureprove](repos/tv_reversal_divergence_failureprove/reports/126_tv_reversal_divergence.md) |
| 127 | 1 小时 · 山寨币暴涨之后做空：TradingView 第三批热门脚本（10 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.33，校正后 p **0.39**；PORTAL 上"抓到顶"的 3 个信号，中途都要扛 46%–48% 的浮亏 | [tv_batch3_pump_fade_failureprove](repos/tv_batch3_pump_fade_failureprove/reports/127_tv_batch3.md) |
| 128 | 1 小时 · 山寨币暴涨之后做空：TradingView 第四批热门脚本（14 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.33，校正后 p **0.52**；PORTAL 上"抓到顶"的 2 个信号，放到 268 次里平均是亏的 | [tv_batch4_pump_fade_failureprove](repos/tv_batch4_pump_fade_failureprove/reports/128_tv_batch4.md) |
| 129 | 1 小时 · 山寨币暴涨之后做空：TradingView 第五批热门脚本，换了一组搜索词（16 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.71，校正后 p **0.32**；五批里最好的一批（75% 的规则平均为正），但离门槛差得远 | [tv_batch5_pump_fade_failureprove](repos/tv_batch5_pump_fade_failureprove/reports/129_tv_batch5.md) |
| 130 | 1 小时 · 山寨币暴涨之后做空：TradingView 第六批热门脚本（10 条，268 次暴涨） | **确认失败**（最好的一条和运气分不出来） | 最大 t 1.70，校正后 p **0.20**；PORTAL 上"抓到顶"的 dump K 线，放到 268 次里 t 0.70 | [tv_batch6_pump_fade_failureprove](repos/tv_batch6_pump_fade_failureprove/reports/130_tv_batch6.md) |
| 131 | 1 小时 · 山寨币暴涨之后：见顶信号出现后再拉高 20% 才做空（65 个信号 × 4 种出场，268 次暴涨） | **确认失败**（训练段选出的组合 2026 年是亏的） | 最大 t 4.63，校正后 p **0.001**（门槛 0.000194）；训练段选出的组合 2026 年每次 **−1.3%**；等拉高再空，24 小时 1 倍爆仓率 **9.1%**（信号一出就空 5.6%） | [signal_pump20_short_failureprove](repos/signal_pump20_short_failureprove/reports/131_signal_pump20_short.md) |
| 132 | 1 小时 · 山寨币 24 小时腰斩之后接多（6 条，203 次暴跌） | **确认失败**（平均数靠几笔极端反弹，和运气分不出来） | 最大 t 2.26，校正后 p **0.052**；触发就买 24 小时平均 +17%，但中位数只有 +1.6%，最好的 5 笔占全部收益的 53%；2026 年每次 +3.7%（t 0.69） | [alt_crash_bounce_pump_chase_failureprove · A](repos/alt_crash_bounce_pump_chase_failureprove/reports/132_alt_crash_bounce.md) |
| 133 | 1 小时 · 山寨币 24 小时涨五成时追多（5 条，1,215 次） | **确认失败**（5 条全负） | 追进去拿 6 小时每次 **−1.7%**（t -3.87），24 小时 −1.9%，赚钱的只占 31%；之后真的翻倍的只有 17%；15% 止损没有改善 | [alt_crash_bounce_pump_chase_failureprove · B](repos/alt_crash_bounce_pump_chase_failureprove/reports/133_alt_pump_chase.md) |
| 134 | 1 小时 · 周末做多（BTC） | **确认失败**（周末没有多涨） | 每笔净 **−0.12%**，年化 −6.3%，t -0.78；训练段 t -0.66，验证段 t -0.41；成本翻倍后 t -2.07；零成本也只有 t 0.52；周末两天平均 +0.13%，周一到周五五天 +0.85% | [h1_intraday_sessions_failureprove · D1](repos/h1_intraday_sessions_failureprove/reports/134_D1_weekend_long.md) |
| 135 | 1 小时 · 时段动量：亚洲时段定方向，美国时段顺着做（BTC） | **确认失败**（方向猜对的只有一半） | 每笔净 **−0.19%**，t -4.66；方向猜对的占 49.9%；零成本年化 +3.6%（t 0.24），反过来做也是 0 | [h1_intraday_sessions_failureprove · D2](repos/h1_intraday_sessions_failureprove/reports/135_D2_session_momentum.md) |
| 136 | 1 小时 · 开盘区间突破（BTC） | **确认失败**（不扣成本有一点，付不起成本） | 每笔净 **−0.11%**，t -2.11；不扣成本每笔 +0.10%（t 1.89），成本是它的两倍；2021 年以后每年都亏 | [h1_intraday_sessions_failureprove · D3](repos/h1_intraday_sessions_failureprove/reports/136_D3_opening_range_breakout.md) |
| 137 | 1 小时 · 多头爆仓瀑布之后做多（BTC，真实强平记录） | **确认失败**（和随手进场一样） | 74 次，每次净 **−0.01%**（t -0.04），和随手进场差 −0.03%；验证段 −0.51%；只有 16 个月数据 | [liquidation_cascade_failureprove · L1](repos/liquidation_cascade_failureprove/reports/137_L1_long_after_long_liquidations.md) |
| 138 | 1 小时 · 空头爆仓瀑布之后做空（BTC，真实强平记录） | **确认失败**（做空是亏的） | 76 次，每次净 **−0.37%**（t -1.40）；空头爆完以后价格平均还在涨；只有 16 个月数据 | [liquidation_cascade_failureprove · L2](repos/liquidation_cascade_failureprove/reports/138_L2_short_after_short_liquidations.md) |
| 139 | 择时 · 交易所流入激增就离场（BTC） | **确认失败**（激增之后反而涨得多） | 择时超额 −3.0%，t -0.30；训练段 t -0.73，验证段 t 0.75；平移检验 p 0.55；流入激增后 7 天 BTC 平均 **+3.0%**，平时 +1.9%；1 块钱变成 451，一直持有 16,253 | [onchain_flows_holders_failureprove · N1](repos/onchain_flows_holders_failureprove/reports/139_N1_exchange_inflow_spike.md) |
| 140 | 择时 · 交易所流出激增就进场（BTC） | **确认失败**（不显著） | 择时超额 +3.7%，t 0.37；训练段 t 0.30，验证段 t 0.20；平移检验 p 0.26；流出激增后 7 天平均 +4.6%（平时 +1.9%），但只有 16% 的时间在场 | [onchain_flows_holders_failureprove · N2](repos/onchain_flows_holders_failureprove/reports/140_N2_exchange_outflow_spike.md) |
| 141 | 择时 · 持币地址数增长就持有（BTC） | **确认失败**（没有择时能力） | 择时超额 −4.5%，t -0.72；训练段 t -0.12，验证段 t -0.98；平移检验 p 0.67；89% 的时间地址数都在增长，离场的那些时候反而错过上涨 | [onchain_flows_holders_failureprove · N3](repos/onchain_flows_holders_failureprove/reports/141_N3_holder_address_growth.md) |
| 142 | 择时 · 维基百科“Bitcoin”浏览量回升就持有 | **确认失败**（没有信号） | 择时超额 −1.5%，t -0.14；训练段 t -0.28，验证段 t 0.08；平移检验 p 0.47；1 块钱变成 13，一直持有 324 | [wikipedia_attention_failureprove · W1](repos/wikipedia_attention_failureprove/reports/142_W1_attention_rising.md) |
| 143 | 择时 · 维基百科“Bitcoin”浏览量暴增就离场 | **确认失败**（离场多半卖早了） | 择时超额 −6.2%，t -1.15；训练段 t -0.97，验证段 t -0.63；平移检验 p 0.93；11 次离场里 8 次期间 BTC 是涨的，2017 年两次分别错过 +43%、+57% | [wikipedia_attention_failureprove · W2](repos/wikipedia_attention_failureprove/reports/143_W2_attention_spike_exit.md) |
| 144 | 周度 · 规模因子：多小市值、空大市值 | **确认失败**（没有小市值溢价，2024 年起是反的） | 年化 **−13.0%**，t -0.72；训练段 +1.8%，验证段 −34.5%（t -1.50）；回撤 −78%；只有 56 个老币 | [size_factor_failureprove · Z1](repos/size_factor_failureprove/reports/144_Z1_size_factor.md) |
| 145 | 1 小时 · AMD / Power of Three（亚洲时段区间被扫以后反着做） | **确认失败**（比随手进场还差一点） | 每笔净 R **−0.256**，t −15.17；和随手进场比 −0.030R（t −1.96）；每笔成本 0.225R | [tv_ict_harmonic_ml_failureprove · I1](repos/tv_ict_harmonic_ml_failureprove/reports/145_I1_amd_power_of_three.md) |
| 146 | 1 小时 · 前一天高低点突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.139**，t −8.09；和随手进场比 +0.009R（t 0.53）；每笔成本 0.145R | [tv_ict_harmonic_ml_failureprove · I2](repos/tv_ict_harmonic_ml_failureprove/reports/146_I2_prev_day_high_low_breakout.md) |
| 147 | 1 小时 · Killzone（伦敦、纽约开盘时段突破） | **确认失败**（和随手进场一样） | 每笔净 R **−0.161**，t −9.62；和随手进场比 +0.015R（t 0.96）；每笔成本 0.176R | [tv_ict_harmonic_ml_failureprove · I3](repos/tv_ict_harmonic_ml_failureprove/reports/147_I3_killzone_breakout.md) |
| 148 | 1 小时 · 结构突破 BOS（顺势） | **确认失败**（和随手进场一样） | 每笔净 R **−0.086**，t −3.80；和随手进场比 −0.008R（t −0.36）；每笔成本 0.083R | [tv_ict_harmonic_ml_failureprove · I4](repos/tv_ict_harmonic_ml_failureprove/reports/148_I4_bos.md) |
| 149 | 1 小时 · 结构转变 CHoCH（反转） | **确认失败**（好一点但不显著） | 每笔净 R **−0.052**，t −3.07；和随手进场比 +0.026R（t 1.54）；每笔成本 0.085R | [tv_ict_harmonic_ml_failureprove · I5](repos/tv_ict_harmonic_ml_failureprove/reports/149_I5_choch.md) |
| 150 | 1 小时 · OTE 最佳入场区（回撤 0.62–0.79） | **确认失败**（扣成本后亏） | 每笔净 R **−0.157**，t −11.75；和随手进场比 −0.046R（t −3.60）；每笔成本 0.118R | [tv_ict_harmonic_ml_failureprove · I6](repos/tv_ict_harmonic_ml_failureprove/reports/150_I6_ote.md) |
| 151 | 1 小时 · SMT 背离（BTC 和 ETH） | **确认失败**（和随手进场一样） | 每笔净 R **−0.182**，t −3.85；和随手进场比 +0.021R（t 0.45）；每笔成本 0.198R | [tv_ict_harmonic_ml_failureprove · S1](repos/tv_ict_harmonic_ml_failureprove/reports/151_S1_smt_divergence_btc_eth.md) |
| 152 | 1 小时 · 成交量分布：POC 回踩 | **确认失败**（比随手进场还差一点） | 每笔净 R **−0.159**，t −9.24；和随手进场比 −0.031R（t −1.95）；每笔成本 0.138R | [tv_ict_harmonic_ml_failureprove · V1](repos/tv_ict_harmonic_ml_failureprove/reports/152_V1_poc_retest.md) |
| 153 | 1 小时 · 成交量分布：收回价值区 | **确认失败**（扣成本后亏） | 每笔净 R **−0.218**，t −12.27；和随手进场比 −0.015R（t −0.89）；每笔成本 0.193R | [tv_ict_harmonic_ml_failureprove · V2](repos/tv_ict_harmonic_ml_failureprove/reports/153_V2_value_area_reentry.md) |
| 154 | 1 小时 · 谐波形态（Gartley、蝙蝠、蝴蝶） | **确认失败**（和随手进场一样） | 每笔净 R **−0.072**，t −1.30；和随手进场比 +0.055R（t 0.97）；每笔成本 0.138R | [tv_ict_harmonic_ml_failureprove · H1](repos/tv_ict_harmonic_ml_failureprove/reports/154_H1_harmonic_patterns.md) |
| 155 | 1 小时 · 自动趋势线突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.123**，t −7.40；和随手进场比 +0.007R（t 0.44）；每笔成本 0.134R | [tv_ict_harmonic_ml_failureprove · T1](repos/tv_ict_harmonic_ml_failureprove/reports/155_T1_auto_trendline_break.md) |
| 156 | 1 小时 · 威科夫弹簧、上冲回落 | **确认失败**（和随手进场一样） | 每笔净 R **−0.203**，t −10.47；和随手进场比 −0.020R（t −1.09）；每笔成本 0.182R | [tv_ict_harmonic_ml_failureprove · W1](repos/tv_ict_harmonic_ml_failureprove/reports/156_W1_wyckoff_spring_upthrust.md) |
| 157 | 1 小时 · 艾略特波浪（买第 5 浪） | **确认失败**（和随手进场一样） | 每笔净 R **−0.146**，t −3.74；和随手进场比 −0.016R（t −0.43）；每笔成本 0.139R | [tv_ict_harmonic_ml_failureprove · E1](repos/tv_ict_harmonic_ml_failureprove/reports/157_E1_elliott_wave5.md) |
| 158 | 1 小时 · 砖形图转向 | **确认失败**（好一点但不显著） | 每笔净 R **−0.050**，t −2.79；和随手进场比 +0.021R（t 1.18）；每笔成本 0.072R | [tv_ict_harmonic_ml_failureprove · R1](repos/tv_ict_harmonic_ml_failureprove/reports/158_R1_renko_reversal.md) |
| 159 | 1 小时 · 三线反转图转向 | **确认失败**（和随手进场一样） | 每笔净 R **−0.105**，t −7.33；和随手进场比 −0.003R（t −0.21）；每笔成本 0.108R | [tv_ict_harmonic_ml_failureprove · R2](repos/tv_ict_harmonic_ml_failureprove/reports/159_R2_three_line_break.md) |
| 160 | 1 小时 · Lorentzian 近邻分类 | **确认失败**（和随手进场一样） | 每笔净 R **−0.106**，t −13.88；和随手进场比 0.000R（t 0.04）；每笔成本 0.112R | [tv_ict_harmonic_ml_failureprove · M1](repos/tv_ict_harmonic_ml_failureprove/reports/160_M1_lorentzian_knn.md) |
| 161 | 1 小时 · K 均值自适应 SuperTrend | **确认失败**（好一点但不显著） | 每笔净 R **−0.109**，t −7.66；和随手进场比 +0.016R（t 1.19）；每笔成本 0.122R | [tv_ict_harmonic_ml_failureprove · M2](repos/tv_ict_harmonic_ml_failureprove/reports/161_M2_kmeans_supertrend.md) |
| 162 | 1 小时 · 江恩 1×1 角度线回踩 | **确认失败**（和随手进场一样） | 每笔净 R **−0.139**，t −6.87；和随手进场比 −0.014R（t −0.72）；每笔成本 0.125R | [tv_ict_harmonic_ml_failureprove · N1](repos/tv_ict_harmonic_ml_failureprove/reports/162_N1_gann_1x1.md) |
| 163 | 山寨币暴涨后做空 · 锚定 VWAP、CVD 背离、一分钟 Footprint 近似 | **确认失败**（最好的一条和运气分不出来） | 18 条规则，最好的每次 **+1.14%**，t 1.84；Reality Check p 0.291；训练段选出的规则 2026 年 t 1.26 | [avwap_cvd_oi_pump_fade_failureprove](repos/avwap_cvd_oi_pump_fade_failureprove/reports/163_avwap_cvd_footprint_pump_fade.md) |
| 164 | 山寨币暴涨后做空 · 持仓量四象限 | **确认失败**（最好的一条和运气分不出来） | 12 条规则，最好的每次 **+3.40%**，t 1.23；Reality Check p 0.474；训练段选出的规则 2026 年 t 0.29 | [avwap_cvd_oi_pump_fade_failureprove](repos/avwap_cvd_oi_pump_fade_failureprove/reports/164_oi_quadrants_pump_fade.md) |
| 165 | 1 小时 · 摆动点锚定 VWAP 收复 / 跌破 | **确认失败**（好一点但不显著） | 每笔净 R **−0.108**，t −8.29；和随手进场比 +0.027R（t 2.25）；每笔成本 0.135R | [h1_avwap_cvd_ehlers_failureprove · X1](repos/h1_avwap_cvd_ehlers_failureprove/reports/165_X1_swing_anchored_vwap.md) |
| 166 | 1 小时 · CVD 背离（摆动点） | **确认失败**（好一点但不显著） | 每笔净 R **−0.109**，t −5.42；和随手进场比 +0.023R（t 1.21）；每笔成本 0.120R | [h1_avwap_cvd_ehlers_failureprove · X2](repos/h1_avwap_cvd_ehlers_failureprove/reports/166_X2_cvd_divergence.md) |
| 167 | 1 小时 · 高成交量节点回踩 | **确认失败**（比随手进场还差） | 每笔净 R **−0.188**，t −9.47；和随手进场比 −0.078R（t −4.08）；每笔成本 0.116R | [h1_avwap_cvd_ehlers_failureprove · X3](repos/h1_avwap_cvd_ehlers_failureprove/reports/167_X3_high_volume_node_retest.md) |
| 168 | 1 小时 · 旗形突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.114**，t −3.00；和随手进场比 −0.053R（t −1.42）；每笔成本 0.071R | [h1_avwap_cvd_ehlers_failureprove · X4](repos/h1_avwap_cvd_ehlers_failureprove/reports/168_X4_flag_breakout.md) |
| 169 | 1 小时 · 楔形突破 | **确认失败**（好一点但不显著） | 每笔净 R **−0.085**，t −4.08；和随手进场比 +0.031R（t 1.52）；每笔成本 0.118R | [h1_avwap_cvd_ehlers_failureprove · X5](repos/h1_avwap_cvd_ehlers_failureprove/reports/169_X5_wedge_breakout.md) |
| 170 | 1 小时 · Nadaraya-Watson 包络回归（不重绘） | **确认失败**（扣成本后亏） | 每笔净 R **−0.190**，t −9.70；和随手进场比 −0.081R（t −4.34）；每笔成本 0.105R | [h1_avwap_cvd_ehlers_failureprove · X6](repos/h1_avwap_cvd_ehlers_failureprove/reports/170_X6_nadaraya_watson_envelope.md) |
| 171 | 1 小时 · 线性回归通道回归 | **确认失败**（扣成本后亏） | 每笔净 R **−0.171**，t −9.70；和随手进场比 −0.071R（t −4.01）；每笔成本 0.110R | [h1_avwap_cvd_ehlers_failureprove · X7](repos/h1_avwap_cvd_ehlers_failureprove/reports/171_X7_regression_channel.md) |
| 172 | 1 小时 · NR7 突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.193**，t −17.78；和随手进场比 −0.004R（t −0.50）；每笔成本 0.186R | [h1_avwap_cvd_ehlers_failureprove · X8](repos/h1_avwap_cvd_ehlers_failureprove/reports/172_X8_nr7_breakout.md) |
| 173 | 1 小时 · 内包线突破 | **确认失败**（和随手进场一样） | 每笔净 R **−0.110**，t −9.17；和随手进场比 +0.001R（t 0.13）；每笔成本 0.118R | [h1_avwap_cvd_ehlers_failureprove · X9](repos/h1_avwap_cvd_ehlers_failureprove/reports/173_X9_inside_bar_breakout.md) |
| 174 | 1 小时 · Ehlers MAMA / FAMA 交叉 | **确认失败**（比随手进场好，但付不起成本） | 每笔净 R **−0.062**，t −3.77；和随手进场比 +0.057R（t 3.68）；每笔成本 0.118R | [h1_avwap_cvd_ehlers_failureprove · X10](repos/h1_avwap_cvd_ehlers_failureprove/reports/174_X10_ehlers_mama_fama.md) |
| 175 | 1 小时 · Ehlers Even Better Sinewave | **确认失败**（比随手进场好，但付不起成本） | 每笔净 R **−0.068**，t −4.87；和随手进场比 +0.048R（t 3.71）；每笔成本 0.115R | [h1_avwap_cvd_ehlers_failureprove · X11](repos/h1_avwap_cvd_ehlers_failureprove/reports/175_X11_ehlers_even_better_sinewave.md) |
| 176 | 1 小时 · Ehlers Roofing 滤波器拐头 | **确认失败**（和随手进场一样） | 每笔净 R **−0.112**，t −9.15；和随手进场比 −0.006R（t −0.50）；每笔成本 0.111R | [h1_avwap_cvd_ehlers_failureprove · X12](repos/h1_avwap_cvd_ehlers_failureprove/reports/176_X12_ehlers_roofing_filter.md) |
| 177 | 1 小时 · 等高、等低被扫后反着做 | **确认失败**（和随手进场一样） | 每笔净 R **−0.240**，t −6.98；和随手进场比 +0.005R（t 0.16）；每笔成本 0.245R | [h1_avwap_cvd_ehlers_failureprove · X13](repos/h1_avwap_cvd_ehlers_failureprove/reports/177_X13_equal_highs_lows_sweep.md) |
| 178 | 1 小时 · 折价区顺势做多、溢价区顺势做空 | **确认失败**（扣成本后亏） | 每笔净 R **−0.171**，t −8.09；和随手进场比 −0.049R（t −2.34）；每笔成本 0.126R | [h1_avwap_cvd_ehlers_failureprove · X14](repos/h1_avwap_cvd_ehlers_failureprove/reports/178_X14_premium_discount.md) |
| 179 | 1 小时 · MAMA / FAMA 交叉，止损 3 个 ATR、最长拿 168 根（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.063R（t = −1.60）；和随手进场比 +0.005R（t = 0.13），不显著 | [btc_eth_six_directions_failureprove · L1](repos/btc_eth_six_directions_failureprove/reports/179_L1_mama_wide_stop.md) |
| 180 | 1 小时 · Even Better Sinewave，止损 3 个 ATR、最长拿 168 根（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.029R（t = −0.81）；和随手进场比 +0.042R（t = 1.14），不显著 | [btc_eth_six_directions_failureprove · L2](repos/btc_eth_six_directions_failureprove/reports/180_L2_ebsw_wide_stop.md) |
| 181 | 1 小时 · MAMA / FAMA 交叉，在信号收盘价挂限价单（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.077R（t = −3.00）；和随手进场比 +0.030R（t = 1.17），不显著 | [btc_eth_six_directions_failureprove · L3](repos/btc_eth_six_directions_failureprove/reports/181_L3_mama_limit_entry.md) |
| 182 | 1 小时 · Even Better Sinewave，在信号收盘价挂限价单（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.057R（t = −2.49）；和随手进场比 +0.030R（t = 1.35），不显著 | [btc_eth_six_directions_failureprove · L4](repos/btc_eth_six_directions_failureprove/reports/182_L4_ebsw_limit_entry.md) |
| 183 | 事件 · 到期后做多 72 小时（周五 08:00 进，周一 08:00 出） | **确认失败**（和对照日没有可靠的分别） | 78 次，每次净 +0.85%（t = 1.58）；比对照日多 +0.71%（t = 1.12） | [btc_eth_six_directions_failureprove · E1](repos/btc_eth_six_directions_failureprove/reports/183_E1_long_after_monthly_expiry.md) |
| 184 | 事件 · 到期前 48 小时做空（周三 08:00 进，周五 08:00 出） | **确认失败**（和对照日没有可靠的分别） | 79 次，每次净 +0.24%（t = 0.49）；比对照日多 +0.73%（t = 1.24） | [btc_eth_six_directions_failureprove · E2](repos/btc_eth_six_directions_failureprove/reports/184_E2_short_before_monthly_expiry.md) |
| 185 | 事件 · CPI 公布后顺着头 30 分钟的方向拿到第二天 | **确认失败**（和对照日没有可靠的分别） | 78 次，每次净 +0.09%（t = 0.25）；比对照日多 +0.20%（t = 0.54） | [btc_eth_six_directions_failureprove · M1](repos/btc_eth_six_directions_failureprove/reports/185_M1_cpi_first_30min_momentum.md) |
| 186 | 事件 · 非农公布后顺着头 30 分钟的方向拿到第二天 | **确认失败**（和对照日没有可靠的分别） | 78 次，每次净 −0.27%（t = −0.70）；比对照日多 −0.17%（t = −0.42） | [btc_eth_six_directions_failureprove · M2](repos/btc_eth_six_directions_failureprove/reports/186_M2_nfp_first_30min_momentum.md) |
| 187 | 事件 · CPI 公布前 24 小时做多 | **确认失败**（和对照日没有可靠的分别） | 78 次，每次净 +0.25%（t = 0.80）；比对照日多 +0.29%（t = 0.86） | [btc_eth_six_directions_failureprove · M3](repos/btc_eth_six_directions_failureprove/reports/187_M3_long_before_cpi.md) |
| 188 | 事件 · 非农公布前 24 小时做多 | **确认失败**（和对照日没有可靠的分别） | 78 次，每次净 −0.56%（t = −1.45）；比对照日多 −0.52%（t = −1.28） | [btc_eth_six_directions_failureprove · M4](repos/btc_eth_six_directions_failureprove/reports/188_M4_long_before_nfp.md) |
| 189 | 择时 · 纳指上一个交易日收涨，就持有 BTC 一天 | **确认失败**（比一直持有还差） | 择时超额每年 −25.9%（t = −2.30），平移检验 p = 0.879 | [btc_eth_six_directions_failureprove · N1](repos/btc_eth_six_directions_failureprove/reports/189_N1_nasdaq_up_day_hold_btc.md) |
| 190 | 择时 · 纳指在 50 日均线上方就持有 BTC | **确认失败**（没有择时能力） | 择时超额每年 +12.1%（t = 1.08），平移检验 p = 0.102 | [btc_eth_six_directions_failureprove · N2](repos/btc_eth_six_directions_failureprove/reports/190_N2_nasdaq_above_ma50_hold_btc.md) |
| 191 | 择时 · 黄金 90 天前的 90 天涨幅为正就持有 BTC（黄金领先 3 个月） | **确认失败**（没有择时能力） | 择时超额每年 +13.4%（t = 1.13），平移检验 p = 0.112 | [btc_eth_six_directions_failureprove · G1](repos/btc_eth_six_directions_failureprove/reports/191_G1_gold_leads_btc_90d.md) |
| 193 | 套利 · ETH 币本位季度合约期现套利，每个季度都做 | **确认失败**（超额不显著，成本翻倍就没了） | 25 个季度，每年比国债多 +2.84%，t = 1.98；成本翻倍后 t = 0.84 | [btc_eth_six_directions_failureprove · C4](repos/btc_eth_six_directions_failureprove/reports/193_C4_eth_coin_margined_carry.md) |
| 195 | 期权 · BTC 每周卖 5% 虚值看涨（备兑的那条腿） | **确认失败**（超额不显著） | 对标的涨跌回归后的超额每年 +8.4%（t = 1.36）；最差的一周 −24.9% | [btc_eth_six_directions_failureprove · O1](repos/btc_eth_six_directions_failureprove/reports/195_O1_btc_short_otm_call.md) |
| 196 | 期权 · ETH 每周卖 5% 虚值看涨（备兑的那条腿） | **确认失败**（超额不显著） | 对标的涨跌回归后的超额每年 −3.1%（t = −0.39）；最差的一周 −56.3% | [btc_eth_six_directions_failureprove · O2](repos/btc_eth_six_directions_failureprove/reports/196_O2_eth_short_otm_call.md) |
| 197 | 期权 · BTC 每周卖 5% 虚值看跌 | **确认失败**（超额不显著） | 对标的涨跌回归后的超额每年 −2.0%（t = −0.27）；最差的一周 −37.5% | [btc_eth_six_directions_failureprove · O3](repos/btc_eth_six_directions_failureprove/reports/197_O3_btc_short_otm_put.md) |
| 198 | 期权 · ETH 每周卖 5% 虚值看跌 | **确认失败**（超额不显著） | 对标的涨跌回归后的超额每年 −14.8%（t = −1.49）；最差的一周 −42.8% | [btc_eth_six_directions_failureprove · O4](repos/btc_eth_six_directions_failureprove/reports/198_O4_eth_short_otm_put.md) |
| 199 | 期权 · BTC 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨） | **确认失败**（超额显著为负） | 对标的涨跌回归后的超额每年 −17.4%（t = −2.94）；最差的一周 −38.8% | [btc_eth_six_directions_failureprove · O5](repos/btc_eth_six_directions_failureprove/reports/199_O5_btc_risk_reversal.md) |
| 200 | 期权 · ETH 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨） | **确认失败**（超额显著为负） | 对标的涨跌回归后的超额每年 −24.4%（t = −2.86）；最差的一周 −44.6% | [btc_eth_six_directions_failureprove · O6](repos/btc_eth_six_directions_failureprove/reports/200_O6_eth_risk_reversal.md) |
| 201 | 日线择时 · Coinbase 溢价 7 天平均为正就持有 BTC | **确认失败**（没有可靠的择时能力） | 择时超额每年 +15.1%（t = 1.38），平移检验 p = 0.074 | [tv_weekly_valuation_h1_rules_failureprove · CB1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/201_CB1_coinbase_premium_7d_positive.md) |
| 204 | 周线 · 牛市支撑带（周线，20 周均线和 21 周指数均线） | **确认失败**（没有可靠的择时能力） | 择时超额每年 +17.9%（t = 1.72），平移检验 p = 0.094，13 年里进出 42 次 | [tv_weekly_valuation_h1_rules_failureprove · W1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/204_W1_weekly_bull_market_support_band.md) |
| 205 | 周线 · 周线 RSI(14) 在 50 上方就持有 | **确认失败**（没有可靠的择时能力） | 择时超额每年 +20.4%（t = 1.95），平移检验 p = 0.055，13 年里进出 43 次 | [tv_weekly_valuation_h1_rules_failureprove · W2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/205_W2_weekly_rsi_above_50.md) |
| 208 | 估值带 · 幂律通道（逐日重新回归，历史排名 20% 买、80% 卖） | **确认失败**（没有可靠的择时能力） | 择时超额每年 +13.3%（t = 1.37），平移检验 p = 0.069，11 年里进出 2 次 | [tv_weekly_valuation_h1_rules_failureprove · V2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/208_V2_power_law_corridor_rank.md) |
| 209 | 估值带 · 200 周均线热力图（均线 30 天涨幅的历史排名 20% 买、80% 卖） | **确认失败**（没有可靠的择时能力） | 择时超额每年 +10.1%（t = 0.97），平移检验 p = 0.311，11 年里进出 4 次 | [tv_weekly_valuation_h1_rules_failureprove · V3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/209_V3_200w_ma_heatmap_rank.md) |
| 213 | 1 小时 · TD 结构 9 反着做（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.202R（t = −6.83）；和随手进场比 −0.046R（t = −1.59） | [tv_weekly_valuation_h1_rules_failureprove · T1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/213_T1_td_setup_9.md) |
| 214 | 1 小时 · TD 计数 13 反着做（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.194R（t = −3.82）；和随手进场比 −0.029R（t = −0.59） | [tv_weekly_valuation_h1_rules_failureprove · T2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/214_T2_td_countdown_13.md) |
| 215 | 1 小时 · Camarilla H3 / L3 反着做（BTC、ETH） | **确认失败**（不扣成本比随手进场好一点，但不够付成本） | 扣成本后每笔亏 0.070R（t = −2.35）；和随手进场比 +0.084R（t = 2.93） | [tv_weekly_valuation_h1_rules_failureprove · P1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/215_P1_camarilla_h3_l3_fade.md) |
| 216 | 1 小时 · Camarilla H4 / L4 突破（BTC、ETH） | **确认失败**（不扣成本比随手进场好一点，但不够付成本） | 扣成本后每笔亏 0.050R（t = −1.52）；和随手进场比 +0.101R（t = 3.10） | [tv_weekly_valuation_h1_rules_failureprove · P2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/216_P2_camarilla_h4_l4_breakout.md) |
| 217 | 1 小时 · 中枢区间 CPR 回踩（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.222R（t = −7.04）；和随手进场比 +0.024R（t = 0.86） | [tv_weekly_valuation_h1_rules_failureprove · P3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/217_P3_cpr_retest.md) |
| 218 | 1 小时 · 周一区间突破（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.183R（t = −2.94）；和随手进场比 −0.006R（t = −0.09） | [tv_weekly_valuation_h1_rules_failureprove · K1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/218_K1_monday_range_breakout.md) |
| 219 | 1 小时 · 周开盘价回踩（BTC、ETH） | **确认失败**（比随手进场还差） | 扣成本后每笔亏 0.435R（t = −11.26）；和随手进场比 −0.093R（t = −2.86） | [tv_weekly_valuation_h1_rules_failureprove · K2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/219_K2_weekly_open_retest.md) |
| 220 | 1 小时 · 月开盘价回踩（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.390R（t = −7.18）；和随手进场比 −0.043R（t = −1.01） | [tv_weekly_valuation_h1_rules_failureprove · K3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/220_K3_monthly_open_retest.md) |
| 221 | 1 小时 · RSI 隐藏背离（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.197R（t = −4.72）；和随手进场比 +0.011R（t = 0.28） | [tv_weekly_valuation_h1_rules_failureprove · D1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/221_D1_rsi_hidden_divergence.md) |
| 222 | 1 小时 · OBV 背离（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.143R（t = −3.42）；和随手进场比 +0.037R（t = 0.91） | [tv_weekly_valuation_h1_rules_failureprove · D2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/222_D2_obv_divergence.md) |
| 223 | 1 小时 · 随机指标背离（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.125R（t = −3.58）；和随手进场比 +0.028R（t = 0.79） | [tv_weekly_valuation_h1_rules_failureprove · D3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/223_D3_stochastic_divergence.md) |
| 224 | 1 小时 · 十字星反转（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.152R（t = −2.91）；和随手进场比 +0.030R（t = 0.61） | [tv_weekly_valuation_h1_rules_failureprove · C1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/224_C1_doji_reversal.md) |
| 225 | 1 小时 · 晨星 / 暮星（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.195R（t = −3.81）；和随手进场比 −0.047R（t = −0.93） | [tv_weekly_valuation_h1_rules_failureprove · C2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/225_C2_morning_evening_star.md) |
| 226 | 1 小时 · 红三兵 / 三只乌鸦（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.007R（t = −0.08）；和随手进场比 +0.117R（t = 1.47） | [tv_weekly_valuation_h1_rules_failureprove · C3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/226_C3_three_soldiers_crows.md) |
| 227 | 1 小时 · Hurst 指数过滤的 20 根突破（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.283R（t = −2.63）；和随手进场比 −0.155R（t = −1.51） | [tv_weekly_valuation_h1_rules_failureprove · S1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/227_S1_hurst_filtered_breakout.md) |
| 228 | 1 小时 · 卡尔曼滤波速度变号（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.133R（t = −4.06）；和随手进场比 +0.034R（t = 1.12） | [tv_weekly_valuation_h1_rules_failureprove · S2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/228_S2_kalman_velocity_flip.md) |
| 229 | 1 小时 · Z 分数回归（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.129R（t = −4.60）；和随手进场比 +0.025R（t = 0.91） | [tv_weekly_valuation_h1_rules_failureprove · S3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/229_S3_zscore_reversion.md) |
| 230 | 1 小时 · 杯柄（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.125R（t = −1.27）；和随手进场比 +0.002R（t = 0.02） | [tv_weekly_valuation_h1_rules_failureprove · G1](repos/tv_weekly_valuation_h1_rules_failureprove/reports/230_G1_cup_and_handle.md) |
| 231 | 1 小时 · 达瓦斯箱体（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.102R（t = −1.28）；和随手进场比 −0.052R（t = −0.66） | [tv_weekly_valuation_h1_rules_failureprove · G2](repos/tv_weekly_valuation_h1_rules_failureprove/reports/231_G2_darvas_box.md) |
| 232 | 1 小时 · 沃尔夫波浪（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.271R（t = −3.60）；和随手进场比 −0.125R（t = −1.67） | [tv_weekly_valuation_h1_rules_failureprove · G3](repos/tv_weekly_valuation_h1_rules_failureprove/reports/232_G3_wolfe_wave.md) |
| 233 | 1 小时 · 安德鲁音叉回中线（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔亏 0.161R（t = −6.96）；和随手进场比 −0.036R（t = −1.51） | [tv_weekly_valuation_h1_rules_failureprove · G4](repos/tv_weekly_valuation_h1_rules_failureprove/reports/233_G4_andrews_pitchfork_median.md) |
| 234 | 1 小时 · Camarilla H3 / L3 挂限价单反着做（BTC、ETH） | **确认失败**（扣成本后亏，和随手挂单没有可靠的分别） | 扣成本后每笔 −0.087R（t = −4.41）；和随手挂单比 +0.032R（t = 1.68） | [camarilla_limit_coinbase_hourly_failureprove · Q1](repos/camarilla_limit_coinbase_hourly_failureprove/reports/234_Q1_camarilla_h3_l3_limit_fade.md) |
| 235 | 1 小时 · Camarilla H4 / L4 突破后在 H4 / L4 挂限价单等回踩（BTC、ETH） | **确认失败**（不扣成本比随手挂单好一点，刚够付成本） | 扣成本后每笔 +0.005R（t = 0.13）；和随手挂单比 +0.124R（t = 3.18） | [camarilla_limit_coinbase_hourly_failureprove · Q2](repos/camarilla_limit_coinbase_hourly_failureprove/reports/235_Q2_camarilla_h4_l4_limit_retest.md) |
| 236 | 日线择时 · BTC：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | **确认失败**（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +13.6%（t = 1.26），训练段 −1.8%、验证段 +27.2%，平移检验 p = 0.023 | [camarilla_limit_coinbase_hourly_failureprove · R1](repos/camarilla_limit_coinbase_hourly_failureprove/reports/236_R1_coinbase_premium_btc_23h_snapshot.md) |
| 238 | 日线择时 · ETH：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | **确认失败**（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +18.0%（t = 1.22），训练段 −18.7%、验证段 +49.4%，平移检验 p = 0.025 | [camarilla_limit_coinbase_hourly_failureprove · R3](repos/camarilla_limit_coinbase_hourly_failureprove/reports/238_R3_coinbase_premium_eth_23h_snapshot.md) |
| 239 | 1 小时 · Footprint 堆叠失衡顺着做（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.125R（t = −4.22）；和随手进场比 −0.020R（t = −0.66） | [footprint_combo_dca_termstructure_funding_failureprove · F1](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/239_F1_footprint_stacked_imbalance.md) |
| 240 | 1 小时 · Footprint 吸收（主动卖出多却收涨）反着做（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.219R（t = −4.83）；和随手进场比 −0.036R（t = −0.87） | [footprint_combo_dca_termstructure_funding_failureprove · F2](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/240_F2_footprint_absorption.md) |
| 241 | 1 小时 · Camarilla H4 / L4 突破 + 4 小时方向一致（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.060R（t = −1.41）；和随手进场比 +0.070R（t = 1.64） | [footprint_combo_dca_termstructure_funding_failureprove · M1](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/241_M1_camarilla_h4_breakout_4h_bias.md) |
| 242 | 1 小时 · MAMA 交叉 + 4 小时方向 + 200 均线同侧（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.163R（t = −4.15）；和随手进场比 −0.035R（t = −0.94） | [footprint_combo_dca_termstructure_funding_failureprove · M2](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/242_M2_mama_4h_bias_ema200.md) |
| 243 | 1 小时 · RSI + 布林带 + 放量（BTC、ETH） | **确认失败**（比随手进场还差） | 扣成本后每笔 −0.271R（t = −8.96）；和随手进场比 −0.119R（t = −4.13） | [footprint_combo_dca_termstructure_funding_failureprove · M3](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/243_M3_rsi_bollinger_volume.md) |
| 244 | 1 小时 · 均线 + MACD + ADX 三重确认（BTC、ETH） | **确认失败**（扣成本后亏，和随手进场没有可靠的分别） | 扣成本后每笔 −0.137R（t = −2.91）；和随手进场比 +0.021R（t = 0.46） | [footprint_combo_dca_termstructure_funding_failureprove · M4](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/244_M4_ema_macd_adx_triple.md) |
| 245 | 机器人 · BTC：定投加安全单的机器人（偏离 2% 加仓、份数翻倍、最多 5 次、止盈 1.5%） | **确认失败**（没有超额，回撤和一直持有一样深） | 按本金年化 +14.7%、最大回撤 −74%；对标的回归后的超额 −4.4%（t = −0.51） | [footprint_combo_dca_termstructure_funding_failureprove · B1](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/245_B1_dca_safety_order_bot_btc.md) |
| 246 | 机器人 · ETH：定投加安全单的机器人（同上） | **确认失败**（没有超额，回撤和一直持有一样深） | 按本金年化 +22.6%、最大回撤 −73%；对标的回归后的超额 −5.1%（t = −0.50） | [footprint_combo_dca_termstructure_funding_failureprove · B2](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/246_B2_dca_safety_order_bot_eth.md) |
| 247 | 期权 · BTC：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨 | **确认失败**（做的周不比不做的周好） | 年化 +2.0%（t = 0.27）；做的周每周 +0.08%，不做的周 +0.11% | [footprint_combo_dca_termstructure_funding_failureprove · T1](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/247_T1_weekly_strangle_term_structure_btc.md) |
| 248 | 期权 · ETH：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨 | **确认失败**（做的周不比不做的周好） | 年化 −16.0%（t = −1.49）；做的周每周 −0.62%，不做的周 +0.56% | [footprint_combo_dca_termstructure_funding_failureprove · T2](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/248_T2_weekly_strangle_term_structure_eth.md) |
| 249 | 资金费 · BTC：币安和 Deribit 永续的资金费差，哪边高空哪边 | **确认失败**（2024 年以后是负的） | 年化 +0.99%（t = 1.20）；训练段 +3.27%，验证段 −2.02%（t = −2.39） | [footprint_combo_dca_termstructure_funding_failureprove · X1](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/249_X1_funding_spread_binance_deribit_btc.md) |
| 250 | 资金费 · ETH：币安和 Deribit 永续的资金费差，哪边高空哪边 | **确认失败**（2024 年以后是负的） | 年化 +4.32%（t = 4.70）；训练段 +8.01%，验证段 −0.58%（t = −0.66） | [footprint_combo_dca_termstructure_funding_failureprove · X2](repos/footprint_combo_dca_termstructure_funding_failureprove/reports/250_X2_funding_spread_binance_deribit_eth.md) |
| 252 | 负费率 · 极端负费率：结算前 1 分钟开多收资金费，拿 4 小时 | **确认失败**（平均为正但不显著，中位数是亏的） | 每笔净收益 +0.11%（t = 0.47），中位数 −0.37%，胜率 46% | [negative_funding_eul_type_failureprove · N2](repos/negative_funding_eul_type_failureprove/reports/252_N2_long_before_settlement_4h.md) |
| 253 | 负费率 · 极端负费率（每段第一次）：结算后开空，拿 24 小时（出货说） | **确认失败**（平均是亏的） | 每笔净收益 −2.54%（t = −2.52），中位数 +1.48%，胜率 57% | [negative_funding_eul_type_failureprove · N3](repos/negative_funding_eul_type_failureprove/reports/253_N3_short_after_settlement_24h.md) |
| 254 | 负费率 · EUL 型（之前 24 小时涨 ≥ 30% 后第一次极端负费率）：结算前 1 分钟开多，拿 24 小时（逼空说） | **确认失败**（平均为正但不显著，中位数是亏的） | 每笔净收益 +6.25%（t = 1.89），中位数 −3.90%，胜率 41% | [negative_funding_eul_type_failureprove · N4](repos/negative_funding_eul_type_failureprove/reports/254_N4_eul_type_long_24h.md) |
| 255 | 负费率 · EUL 型：结算后开空，拿 24 小时（出货说） | **确认失败**（平均是亏的） | 每笔净收益 −5.47%（t = −1.65），中位数 +4.65%，胜率 61% | [negative_funding_eul_type_failureprove · N5](repos/negative_funding_eul_type_failureprove/reports/255_N5_eul_type_short_24h.md) |
| 256 | 剥头皮 · Multi-Factor Scalping System v2.3（VPIN + OFI + CVD + RSI + 盘口） | **确认失败**（扣成本后亏，和随机进场没有分别） | 每笔净收益 −0.183%（t = −4.01），和同一天随机时刻进场比 +0.023%（t = 1.04） | [multifactor_scalping_v23_failureprove · S1](repos/multifactor_scalping_v23_failureprove/reports/256_S1_multifactor_scalping_v23.md) |
| 257 | 订单流 · CVD 方向和订单簿失衡一致就顺着做，拿 15 分钟 | **确认失败**（不扣成本就比随机进场差） | 每笔净收益 −0.127%（t = −22.06）；不扣成本 −0.017%；和随机时刻进场比 −0.014%（t = −2.70） | [cvd_obi_two_signals_failureprove · O1](repos/cvd_obi_two_signals_failureprove/reports/257_O1_cvd_obi_agree_follow.md) |
| 258 | 订单流 · CVD 背离、订单簿失衡同方向就反着做，拿 15 分钟 | **确认失败**（和随机进场没有分别） | 每笔净收益 −0.119%（t = −5.05）；不扣成本 −0.009%；和随机时刻进场比 −0.005%（t = −0.24） | [cvd_obi_two_signals_failureprove · O2](repos/cvd_obi_two_signals_failureprove/reports/258_O2_cvd_divergence_obi.md) |
| 259 | 日历 · 美国节假日前买入 BTC（节前一个交易日收盘买，节后一个交易日收盘卖） | **确认失败**（和随手挑日子没有分别） | 每笔净收益 +0.43%（t = 0.73），85 笔；不扣成本 +0.63%；比对照多 −0.11%（t = −0.18） | [holiday_session_macd_hmm_failureprove · HD1](repos/holiday_session_macd_hmm_failureprove/reports/259_HD1_us_preholiday_long.md) |
| 260 | 日历 · 美国节假日前买入 BTC，只在进场那天收盘创 5 天新高时做 | **确认失败**（只有 20 笔，和随手挑日子没有分别） | 每笔净收益 +1.01%（t = 1.00），20 笔；不扣成本 +1.21%；比对照多 −0.19%（t = −0.20） | [holiday_session_macd_hmm_failureprove · HD2](repos/holiday_session_macd_hmm_failureprove/reports/260_HD2_us_preholiday_5d_high.md) |
| 261 | 时段 · 21–23 点做多，只在周五做 | **确认失败**（周五不比别的日子好，付不起成本） | 每笔净收益 −0.109%（t = −2.65），422 笔；不扣成本 +0.091%；比对照多 +0.016%（t = 0.36） | [holiday_session_macd_hmm_failureprove · SE1](repos/holiday_session_macd_hmm_failureprove/reports/261_SE1_session_21_23_friday.md) |
| 262 | 时段 · 21–23 点做多，只在上升日做（00:00 时价格在 50 日均线上方） | **确认失败**（上升日反而略差，付不起成本） | 每笔净收益 −0.136%（t = −6.48），1,594 笔；不扣成本 +0.064%；比对照多 −0.027%（t = −0.85） | [holiday_session_macd_hmm_failureprove · SE2](repos/holiday_session_macd_hmm_failureprove/reports/262_SE2_session_21_23_uptrend.md) |
| 263 | 时段 · 21–23 点做多，只在高波动日做（30 天波动率高于它一年的中位数） | **确认失败**（高波动日确实厚一些，但仍付不起成本） | 每笔净收益 −0.083%（t = −3.10），1,320 笔；不扣成本 +0.117%；比对照多 +0.072%（t = 2.17） | [holiday_session_macd_hmm_failureprove · SE3](repos/holiday_session_macd_hmm_failureprove/reports/263_SE3_session_21_23_highvol.md) |
| 266 | 指标 · 日线 MACD 向上时做 1 小时 MACD 金叉，第一根非阳线收盘出 | **确认失败**（每笔毛收益 0.04%，付不起成本） | 每笔净收益 −0.163%（t = −6.06），1,516 笔；不扣成本 +0.037%；比对照多 +0.035%（t = 1.28） | [holiday_session_macd_hmm_failureprove · MT1](repos/holiday_session_macd_hmm_failureprove/reports/266_MT1_macd_d1_h1_trailing.md) |
| 267 | 状态切换 · 隐马尔可夫两状态模型，均值高的状态概率过半就持有 BTC | **确认失败**（没有择时超额） | 择时超额 −9.2%/年（t = −0.83）；训练段 / 验证段 t −0.98 / −0.07；平移检验 p = 0.68；换仓 670 次 | [holiday_session_macd_hmm_failureprove · HM1](repos/holiday_session_macd_hmm_failureprove/reports/267_HM1_hmm_high_mean_state.md) |
| 268 | 状态切换 · 隐马尔可夫两状态模型，方差小的状态概率过半就持有 BTC | **确认失败**（没有择时超额） | 择时超额 −0.7%/年（t = −0.06）；训练段 / 验证段 t 0.40 / −0.96；平移检验 p = 0.32；换仓 670 次 | [holiday_session_macd_hmm_failureprove · HM2](repos/holiday_session_macd_hmm_failureprove/reports/268_HM2_hmm_low_var_state.md) |
| 270 | 跨资产 · BTC 跌破 30 天布林下轨（1 小时线，2 个标准差）就把纳指换成现金 | **确认失败**（没有择时超额） | 择时超额 −1.4%/年（t = −0.57）；训练段 / 验证段 t −1.89 / −0.26；平移检验 p = 0.51 | [nasdaq_cot_kimchi_maker_failureprove · NQ2](repos/nasdaq_cot_kimchi_maker_failureprove/reports/270_NQ2_btc_bollinger_exit_nasdaq.md) |
| 271 | 时段 · BTC 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出 | **确认失败**（挂单也付不起成本） | 每笔净收益 −0.016%（t = −0.94），2,404 笔；不扣成本 +0.064%；成本一进一出 0.08% | [nasdaq_cot_kimchi_maker_failureprove · MK1](repos/nasdaq_cot_kimchi_maker_failureprove/reports/271_MK1_btc_21_23_maker_entry.md) |
| 272 | 时段 · ETH 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出 | **确认失败**（挂单也付不起成本） | 每笔净收益 +0.002%（t = 0.09），2,410 笔；不扣成本 +0.082%；成本一进一出 0.08% | [nasdaq_cot_kimchi_maker_failureprove · MK2](repos/nasdaq_cot_kimchi_maker_failureprove/reports/272_MK2_eth_21_23_maker_entry.md) |
| 273 | 机构仓位 · CME 比特币期货里资产管理人的净多占比高于之前 26 周的中位数，就持有 BTC | **确认失败**（没有择时超额） | 择时超额 +0.6%/年（t = 0.06）；训练段 / 验证段 t 1.10 / −1.11；平移检验 p = 0.43 | [nasdaq_cot_kimchi_maker_failureprove · CT1](repos/nasdaq_cot_kimchi_maker_failureprove/reports/273_CT1_cot_asset_mgr_net_long.md) |
| 274 | 机构仓位 · CME 比特币期货里杠杆基金净空得比之前 26 周的中位数多，就持有 BTC | **确认失败**（不显著，验证段很弱） | 择时超额 +20.5%/年（t = 1.86）；训练段 / 验证段 t 1.82 / 0.55；平移检验 p = 0.06 | [nasdaq_cot_kimchi_maker_failureprove · CT2](repos/nasdaq_cot_kimchi_maker_failureprove/reports/274_CT2_cot_lev_funds_net_short.md) |
| 275 | 机构仓位 · CME 比特币期货里散户（不用申报的小户）净多占比低于之前 26 周的中位数，就持有 BTC | **确认失败**（方向相反） | 择时超额 −11.5%/年（t = −1.08）；训练段 / 验证段 t −1.29 / −0.03；平移检验 p = 0.81 | [nasdaq_cot_kimchi_maker_failureprove · CT3](repos/nasdaq_cot_kimchi_maker_failureprove/reports/275_CT3_cot_small_traders_contrarian.md) |
| 276 | 机构仓位 · CME 比特币期货里资产管理人的净多张数比 4 周前多，就持有 BTC | **确认失败**（方向相反） | 择时超额 −17.9%/年（t = −1.62）；训练段 / 验证段 t −1.08 / −1.34；平移检验 p = 0.89 | [nasdaq_cot_kimchi_maker_failureprove · CT4](repos/nasdaq_cot_kimchi_maker_failureprove/reports/276_CT4_cot_asset_mgr_4w_change.md) |
| 277 | 溢价 · 泡菜溢价（7 天平均）低于之前一年的中位数就持有 BTC（反着韩国散户） | **确认失败**（方向相反） | 择时超额 −8.4%/年（t = −0.72）；训练段 / 验证段 t −0.27 / −0.75；平移检验 p = 0.74 | [nasdaq_cot_kimchi_maker_failureprove · KP1_BTC](repos/nasdaq_cot_kimchi_maker_failureprove/reports/277_KP1_kimchi_premium_btc_contrarian.md) |
| 278 | 溢价 · 泡菜溢价（7 天平均）到了之前一年的 90% 分位就卖 BTC，回到中位数以下再买 | **确认失败**（卖早了） | 择时超额 −11.2%/年（t = −1.06）；训练段 / 验证段 t −0.70 / −0.79；平移检验 p = 0.89 | [nasdaq_cot_kimchi_maker_failureprove · KP2_BTC](repos/nasdaq_cot_kimchi_maker_failureprove/reports/278_KP2_kimchi_premium_btc_froth_exit.md) |
| 279 | 溢价 · 泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH | **确认失败**（方向相反） | 择时超额 −7.7%/年（t = −0.51）；训练段 / 验证段 t 0.19 / −0.65；平移检验 p = 0.71 | [nasdaq_cot_kimchi_maker_failureprove · KP1_ETH](repos/nasdaq_cot_kimchi_maker_failureprove/reports/279_KP1_ETH_kimchi_premium_eth_contrarian.md) |
| 280 | 仓位 · Bitfinex 的 BTC 保证金多头仓位比 30 天前多，就持有 BTC（跟着“Bitfinex 鲸鱼”） | **确认失败**（方向相反） | 择时超额 −19.3%/年（t = −1.81）；训练段 / 验证段 t −1.43 / −1.11；平移检验 p = 0.94 | [bitfinex_margin_positions_failureprove · BF1](repos/bitfinex_margin_positions_failureprove/reports/280_BF1_bitfinex_longs_follow.md) |
| 281 | 仓位 · Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC | **确认失败**（没有择时超额） | 择时超额 −1.9%/年（t = −0.18）；训练段 / 验证段 t 0.03 / −0.41；平移检验 p = 0.47 | [bitfinex_margin_positions_failureprove · BF2](repos/bitfinex_margin_positions_failureprove/reports/281_BF2_bitfinex_long_share.md) |
| 282 | 仓位 · Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空） | **确认失败**（只有 6 个事件，不比随手挑日子好） | 6 个事件，每笔净收益 +2.3%（t = 0.54）；随手挑日子 +6.7%，差 −4.2% | [bitfinex_margin_positions_failureprove · BF3](repos/bitfinex_margin_positions_failureprove/reports/282_BF3_bitfinex_shorts_squeeze.md) |
| 286 | 趋势 · 12 个月动量：月末收盘比 12 个月前高就持有 BTC 一个月 | **确认失败**（没有择时超额） | 择时超额 +7.1%/年（t = 0.82）；训练段 / 验证段 t 0.11 / 1.24；平移检验 p = 0.34 | [trend_session_dip_limit_failureprove · TS1](repos/trend_session_dip_limit_failureprove/reports/286_TS1_btc_12m_tsmom.md) |
| 288 | 趋势 · 200 日均线：每天收盘高于 200 日均线就持有 BTC | **确认失败**（不显著，验证段很弱） | 择时超额 +16.2%/年（t = 1.63）；训练段 / 验证段 t 1.39 / 0.89；平移检验 p = 0.15 | [trend_session_dip_limit_failureprove · TS3](repos/trend_session_dip_limit_failureprove/reports/288_TS3_btc_200d_sma.md) |
| 289 | 时段 · 21–23 点（UTC）在开盘价挂买单、23 点市价出，41 个山寨币永续每天等权 | **确认失败**（付不起成本） | 每天组合净收益 −0.006%（t = −0.22）；不扣成本 +0.074%；比对照多 +0.069%（t = 2.61） | [trend_session_dip_limit_failureprove · AS1](repos/trend_session_dip_limit_failureprove/reports/289_AS1_alts_21_23_maker.md) |
| 290 | 挂单 · 0 点到 19 点开始的每个整点，在开盘价下方 0.20% 挂买单，2 小时后市价卖（43 个永续，每天等权） | **确认失败**（反弹是真的，但远小于成本） | 每天组合净收益 −0.053%（t = −8.00）；不扣成本 +0.027%；比对照多 +0.018%（t = 8.57） | [trend_session_dip_limit_failureprove · DL1](repos/trend_session_dip_limit_failureprove/reports/290_DL1_dip_limit_2h_43_perps.md) |
| 291 | 宏观 · VIX 低于它之前一年的中位数就持有 BTC | **确认失败**（验证段为负） | 择时超额 +20.2%/年（t = 1.72）；训练段 / 验证段 t 2.44 / −0.69；平移检验 p = 0.036 | [vix_funding_lowvol_nasdaq_failureprove · VX1](repos/vix_funding_lowvol_nasdaq_failureprove/reports/291_VX1_vix_below_median_btc.md) |
| 293 | 宏观 · VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC | **确认失败**（没有择时超额） | 择时超额 +2.3%/年（t = 0.35）；训练段 / 验证段 t 0.01 / 0.47；平移检验 p = 0.252 | [vix_funding_lowvol_nasdaq_failureprove · VX3](repos/vix_funding_lowvol_nasdaq_failureprove/reports/293_VX3_vix_term_structure_btc.md) |
| 294 | 资金费 · BTC 资金费 7 天年化到了之前一年的 80% 分位（多头拥挤）就卖 BTC，回到中位数以下再买 | **确认失败**（方向相反） | 择时超额 −13.8%/年（t = −1.22）；训练段 / 验证段 t −0.78 / −1.03；平移检验 p = 0.938 | [vix_funding_lowvol_nasdaq_failureprove · FD1](repos/vix_funding_lowvol_nasdaq_failureprove/reports/294_FD1_btc_funding_crowded_exit.md) |
| 295 | 资金费 · BTC 资金费 7 天年化为正就持有 BTC | **确认失败**（显著为负） | 择时超额 −16.9%/年（t = −2.46）；训练段 / 验证段 t −1.74 / −2.21；平移检验 p = 0.987 | [vix_funding_lowvol_nasdaq_failureprove · FD2](repos/vix_funding_lowvol_nasdaq_failureprove/reports/295_FD2_btc_funding_positive_hold.md) |
| 297 | 资金费 · ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓 | **确认失败**（验证段为负） | 择时超额 +11.9%/年（t = 1.32）；训练段 / 验证段 t 1.45 / −0.12；平移检验 p = 0.114 | [vix_funding_lowvol_nasdaq_failureprove · NF1](repos/vix_funding_lowvol_nasdaq_failureprove/reports/297_NF1_eth_negative_funding.md) |
| 298 | 资金费 · 41 个山寨币各自资金费 7 天年化 ≤ 0 就持有这个币，等权组合 | **确认失败**（不显著） | 择时超额 +6.4%/年（t = 0.93）；训练段 / 验证段 t 0.66 / 0.52；平移检验 p = 0.293 | [vix_funding_lowvol_nasdaq_failureprove · NF2](repos/vix_funding_lowvol_nasdaq_failureprove/reports/298_NF2_alts_negative_funding.md) |
| 299 | 因子 · 每周从市值前 50 的币里挑 30 天波动率最低的 10 个，等权只做多 | **确认失败**（没有超额） | 对币池的超额 +4.0%/年（t = 0.53）；训练段 / 验证段 t −0.29 / 1.06；比随机选 10 个多 +7.8%（t 1.00） | [vix_funding_lowvol_nasdaq_failureprove · LV1](repos/vix_funding_lowvol_nasdaq_failureprove/reports/299_LV1_crypto_low_volatility.md) |
| 300 | 因子 · 每周挑 30 天最大单日涨幅最小的 10 个（反彩票），等权只做多 | **确认失败**（为负） | 对币池的超额 −5.7%/年（t = −0.73）；训练段 / 验证段 t −0.92 / −0.18；比随机选 10 个多 −1.9%（t −0.23） | [vix_funding_lowvol_nasdaq_failureprove · LV2](repos/vix_funding_lowvol_nasdaq_failureprove/reports/300_LV2_crypto_anti_lottery.md) |
| 301 | 因子 · 每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多 | **确认失败**（没有超额） | 对币池的超额 −0.1%/年（t = −0.02）；训练段 / 验证段 t −0.57 / 0.32；比随机选 10 个多 +3.7%（t 0.40） | [vix_funding_lowvol_nasdaq_failureprove · LV3](repos/vix_funding_lowvol_nasdaq_failureprove/reports/301_LV3_crypto_low_beta.md) |
| 302 | 日历 · 月末效应：只持有每个月最后 1 个交易日和下个月头 3 个交易日的纳指，其余时间拿现金 | **确认失败**（付不起成本） | 择时超额 +1.2%/年（t = 1.06）；训练段 / 验证段 t 1.70 / 0.11；平移检验 p = 0.001 | [vix_funding_lowvol_nasdaq_failureprove · TM1](repos/vix_funding_lowvol_nasdaq_failureprove/reports/302_TM1_nasdaq_turn_of_month.md) |
| 303 | 趋势 · Faber 10 个月均线：月末收盘高于 10 个月平均就持有纳指一个月 | **确认失败**（不显著） | 择时超额 +2.7%/年（t = 1.85）；训练段 / 验证段 t 0.80 / 1.67；平移检验 p = 0.040 | [vix_funding_lowvol_nasdaq_failureprove · TM2](repos/vix_funding_lowvol_nasdaq_failureprove/reports/303_TM2_nasdaq_faber_10m.md) |
| 308 | 因子 · 动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的 | **确认失败**（扣成本后不显著） | 扣成本后年化 +2.4%（t = 1.66）；训练段 / 验证段 t 0.94 / 1.40 | [arima_garch_calendar_vix_auction_failureprove · UMD](repos/arima_garch_calendar_vix_auction_failureprove/reports/308_UMD_us_momentum_factor_net.md) |
| 311 | 组合 · 论文原样：18 个币等权每天调仓做多，同样的币买入持有不调仓做空 70% | **确认失败**（论文样本期也没有复现） | 择时超额 +7.3%/年（t = 0.79）；训练段 / 验证段 t −0.56 / 1.63 | [arima_garch_calendar_vix_auction_failureprove · RB1](repos/arima_garch_calendar_vix_auction_failureprove/reports/311_RB1_crypto_rebalancing_premium_paper.md) |
| 312 | 组合 · 市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池 | **确认失败**（为零） | 择时超额 −0.8%/年（t = −0.49）；训练段 / 验证段 t −0.90 / 0.51 | [arima_garch_calendar_vix_auction_failureprove · RB2](repos/arima_garch_calendar_vix_auction_failureprove/reports/312_RB2_crypto_rebalancing_top50_neutral.md) |
| 313 | 组合 · 同 312，但多头每周调一次（少付成本） | **确认失败**（为负） | 择时超额 −1.2%/年（t = −0.89）；训练段 / 验证段 t −1.01 / −0.06 | [arima_garch_calendar_vix_auction_failureprove · RB3](repos/arima_garch_calendar_vix_auction_failureprove/reports/313_RB3_crypto_rebalancing_weekly.md) |
| 314 | 时间序列 · ARIMA 预测 BTC 明天涨就持有（每周按 AIC 在 p、q ≤ 2 里选阶数，最近 730 天） | **确认失败**（显著为负） | 择时超额 −28.2%/年（t = −2.57）；训练段 / 验证段 t −1.24 / −2.90；平移检验 p = 0.969 | [arima_garch_calendar_vix_auction_failureprove · AR1](repos/arima_garch_calendar_vix_auction_failureprove/reports/314_AR1_btc_arima_direction.md) |
| 315 | 时间序列 · 同上，ETH | **确认失败**（为负） | 择时超额 −13.6%/年（t = −0.93）；训练段 / 验证段 t −0.33 / −1.20；平移检验 p = 0.538 | [arima_garch_calendar_vix_auction_failureprove · AR2](repos/arima_garch_calendar_vix_auction_failureprove/reports/315_AR2_eth_arima_direction.md) |
| 316 | 时间序列 · GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动) | **确认失败**（没有择时超额） | 择时超额 +2.2%/年（t = 0.54）；训练段 / 验证段 t 0.20 / 0.86；平移检验 p = 0.263 | [arima_garch_calendar_vix_auction_failureprove · GV1](repos/arima_garch_calendar_vix_auction_failureprove/reports/316_GV1_btc_garch_vol_target.md) |
| 317 | 时间序列 · 同上，ETH | **确认失败**（没有择时超额） | 择时超额 +0.4%/年（t = 0.10）；训练段 / 验证段 t −0.19 / 1.20；平移检验 p = 0.441 | [arima_garch_calendar_vix_auction_failureprove · GV2](repos/arima_garch_calendar_vix_auction_failureprove/reports/317_GV2_eth_garch_vol_target.md) |
| 318 | 时间序列 · SARIMA(1,0,0)(1,0,0)7 预测 BTC 明天涨就持有（周内季节性） | **确认失败**（显著为负） | 择时超额 −25.9%/年（t = −2.99）；训练段 / 验证段 t −2.18 / −2.18；平移检验 p = 0.958 | [arima_garch_calendar_vix_auction_failureprove · SA1](repos/arima_garch_calendar_vix_auction_failureprove/reports/318_SA1_btc_sarima_weekly.md) |
| 319 | 机器学习 · K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有 | **确认失败**（等于一直持有） | 择时超额 +0.4%/年（t = 1.00）；训练段 / 验证段 t 1.00 / −1.00；平移检验 p = 1.000 | [arima_garch_calendar_vix_auction_failureprove · KM1](repos/arima_garch_calendar_vix_auction_failureprove/reports/319_KM1_btc_kmeans_regime.md) |
| 320 | 日历 · 十二月效应：只在 12 月持有美国股市，其余时间拿国债 | **确认失败**（不显著） | 择时超额 +0.6%/年（t = 1.34）；训练段 / 验证段 t 1.20 / 0.65；平移检验 p = 0.078 | [arima_garch_calendar_vix_auction_failureprove · DEC](repos/arima_garch_calendar_vix_auction_failureprove/reports/320_DEC_us_december_effect.md) |
| 322 | 事件 · 议息前漂移：只在按计划的议息声明公布那天持有美国股市 | **确认失败**（发表以后为负） | 择时超额 +0.1%/年（t = 0.13）；训练段 / 验证段 t 1.37 / −1.44；平移检验 p = 0.002 | [arima_garch_calendar_vix_auction_failureprove · PF1](repos/arima_garch_calendar_vix_auction_failureprove/reports/322_PF1_us_pre_fomc_drift.md) |
| 323 | 事件 · 期权到期周：只在每月第三个星期五所在的那一周持有 | **确认失败**（为负） | 择时超额 −2.4%/年（t = −2.48）；训练段 / 验证段 t −1.34 / −2.05；平移检验 p = 0.503 | [arima_garch_calendar_vix_auction_failureprove · OPX](repos/arima_garch_calendar_vix_auction_failureprove/reports/323_OPX_us_options_expiration_week.md) |
| 324 | 日历 · 发薪日：只持有每月 15 日（或之前最后一个交易日）和之后 2 个交易日 | **确认失败**（显著为负） | 择时超额 −2.3%/年（t = −3.72）；训练段 / 验证段 t −2.86 / −2.52；平移检验 p = 0.469 | [arima_garch_calendar_vix_auction_failureprove · PAY](repos/arima_garch_calendar_vix_auction_failureprove/reports/324_PAY_us_payday_effect.md) |
| 325 | 趋势 · 波动率突破：收盘高于 20 日均线 + 1 个标准差就买入，跌回 20 日均线以下就卖 | **确认失败**（验证段为负） | 择时超额 +2.7%/年（t = 3.21）；训练段 / 验证段 t 5.19 / −0.99；平移检验 p = 0.000 | [arima_garch_calendar_vix_auction_failureprove · VB1](repos/arima_garch_calendar_vix_auction_failureprove/reports/325_VB1_us_volatility_breakout.md) |
| 327 | 组合 · 杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回 | **确认失败**（爆仓） | 扣成本后年化 −5.2%（t = −0.58）；训练段 / 验证段 t −0.60 / 0.92 | [arima_garch_calendar_vix_auction_failureprove · LETF](repos/arima_garch_calendar_vix_auction_failureprove/reports/327_LETF_synthetic_leveraged_etf_decay.md) |
| 330 | 波动率 · VIX 期货升水（每天的滚动收益 > 0.10 点）就做空前月 VIX 期货 | **确认失败**（不显著） | 择时超额 +4.3%/年（t = 0.47）；训练段 / 验证段 t 0.90 / −0.21；平移检验 p = 0.202 | [arima_garch_calendar_vix_auction_failureprove · VF1](repos/arima_garch_calendar_vix_auction_failureprove/reports/330_VF1_short_vix_futures_contango.md) |
| 331 | 波动率 · VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货 | **确认失败**（不显著） | 择时超额 +13.4%/年（t = 1.03）；训练段 / 验证段 t 1.05 / 0.40；平移检验 p = 0.030 | [arima_garch_calendar_vix_auction_failureprove · VF2](repos/arima_garch_calendar_vix_auction_failureprove/reports/331_VF2_long_vix_futures_backwardation.md) |
| 332 | 事件 · 10 年期国债拍卖日收盘买入 10 年期国债，持有 5 个交易日 | **确认失败**（为负） | 择时超额 −0.3%/年（t = −0.70）；训练段 / 验证段 t 0.76 / −1.27；平移检验 p = 0.210 | [arima_garch_calendar_vix_auction_failureprove · TA1](repos/arima_garch_calendar_vix_auction_failureprove/reports/332_TA1_treasury_post_auction_long.md) |
| 333 | 事件 · 一直持有 10 年期国债，只在 10 年期拍卖前 5 个交易日空仓 | **确认失败**（不显著） | 择时超额 +0.4%/年（t = 0.84）；训练段 / 验证段 t −0.80 / 1.80；平移检验 p = 0.024 | [arima_garch_calendar_vix_auction_failureprove · TA2](repos/arima_garch_calendar_vix_auction_failureprove/reports/333_TA2_treasury_pre_auction_avoid.md) |
| 336 | 事件 · PF1 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | **确认失败**（为负） | 择时超额 −0.5%/年（t = −1.20）；训练段 / 验证段 t 0.84 / −2.40；平移检验 p = 0.064 | [arima_garch_calendar_vix_auction_failureprove · PF1_F](repos/arima_garch_calendar_vix_auction_failureprove/reports/336_PF1_F_us_pre_fomc_trend_filter.md) |
| 337 | 事件 · OPX 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | **确认失败**（为负） | 择时超额 −0.5%/年（t = −0.82）；训练段 / 验证段 t −0.76 / −0.56；平移检验 p = 0.068 | [arima_garch_calendar_vix_auction_failureprove · OPX_F](repos/arima_garch_calendar_vix_auction_failureprove/reports/337_OPX_F_us_opex_trend_filter.md) |
| 338 | 日历 · PAY 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有 | **确认失败**（显著为负） | 择时超额 −1.2%/年（t = −2.84）；训练段 / 验证段 t −1.68 / −2.34；平移检验 p = 0.156 | [arima_garch_calendar_vix_auction_failureprove · PAY_F](repos/arima_garch_calendar_vix_auction_failureprove/reports/338_PAY_F_us_payday_trend_filter.md) |
| 342 | 预测盘 · predict.fun BTC 5 分钟涨跌：公允价（币安价相对开盘价、开盘前 30 分钟波动率），只买 45–55¢，拿到结算 | **确认失败**（为负） | 1,903 笔，每笔净 −4.54%（t = −2.04） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 343 | 预测盘 · 同上 + 每 15 秒重算、没把握就卖掉（刮单） | **确认失败**（显著为负） | 1,903 笔，每笔净 −5.08%（t = −5.03） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 344 | 预测盘 · 逻辑回归（偏离、10/30/60 秒动量、主动买卖差、时点），逐日向前训练 + 刮单 | **确认失败**（显著为负） | 1,489 笔，每笔净 −5.65%（t = −4.90） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 345 | 预测盘 · 顺方向买 50–70¢ 的热门方 | **确认失败**（为负） | 2,525 笔，每笔净 −2.55%（t = −1.83） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 346 | 预测盘 · 低于公允价 2¢ 以上就买（扫单） | **确认失败**（为负） | 3,828 笔，每笔净 −3.04%（t = −2.16） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 347 | 预测盘 · 最后 30 秒按快照狙击 | **确认失败**（不显著） | 1,337 笔，每笔净 −0.60%（t = −0.31） | [predictfun_btc5m_failureprove · r92](repos/predictfun_btc5m_failureprove/r92) |
| 348 | 预测盘 · 开盘前两边挂单做市，训练段 81 组参数里选最好的 | **确认失败**（验证段不显著） | 验证段 2,016 期，每期 +$0.064（t = 0.32） | [predictfun_btc5m_failureprove · r93](repos/predictfun_btc5m_failureprove/r93) |
| 349 | 预测盘 · 开盘前两边挂单做市，照博客的价位（买 0.50、卖 0.52） | **确认失败**（为负） | 4,032 期，每期 −$0.412（t = −2.11） | [predictfun_btc5m_failureprove · r93](repos/predictfun_btc5m_failureprove/r93) |
| 350 | 预测盘 · 按开盘前吃单的净方向只挂一边 | **确认失败**（为负） | 4,032 期，每期 −$0.149（t = −1.08） | [predictfun_btc5m_failureprove · r94](repos/predictfun_btc5m_failureprove/r94) |
| 351 | 预测盘 · 按前 5 分钟 BTC 涨跌的反方向只挂一边 | **确认失败**（为负） | 4,032 期，每期 −$0.102（t = −0.58） | [predictfun_btc5m_failureprove · r94](repos/predictfun_btc5m_failureprove/r94) |
| 352 | 预测盘 · 按开盘前吃单的净方向吃单 | **确认失败**（为负） | 1,883 笔，每笔净 −4.0%（t = −1.80） | [predictfun_btc5m_failureprove · r94](repos/predictfun_btc5m_failureprove/r94) |
| 353 | 预测盘 · 按前 5 分钟反方向吃单 | **确认失败**（为负） | 2,186 笔，每笔净 −1.7%（t = −0.84） | [predictfun_btc5m_failureprove · r94](repos/predictfun_btc5m_failureprove/r94) |
| 354 | 预测盘 · 最后 5 秒买比公允价便宜 10¢ 以上的一边，假设延迟 250 毫秒 | **确认失败**（乐观假设下也不显著） | 422 笔，每笔净 +23.1%（t = 1.73） | [predictfun_btc5m_failureprove · r95](repos/predictfun_btc5m_failureprove/r95) |
| 355 | 预测盘 · 同上，延迟 1 秒 | **确认失败**（乐观假设下也不显著） | 458 笔，每笔净 +35.7%（t = 2.00） | [predictfun_btc5m_failureprove · r95](repos/predictfun_btc5m_failureprove/r95) |
| 356 | 预测盘 · 结束前 35 到 6 秒进场，10¢ 止盈 / 止损 | **确认失败**（为负） | 1,181 笔，每笔净 −4.3%（t = −1.49） | [predictfun_btc5m_failureprove · r95](repos/predictfun_btc5m_failureprove/r95) |
| 357 | 预测盘 · 到期后 250 毫秒起买币安判断的赢家 | **确认失败**（不显著） | 41 笔，每笔净 +1.4%（t = 0.28） | [predictfun_btc5m_failureprove · r96](repos/predictfun_btc5m_failureprove/r96) |
| 358 | 预测盘 · 到期后 1 秒起买币安判断的赢家 | **确认失败**（为负） | 18 笔，每笔净 −6.4%（t = −0.77） | [predictfun_btc5m_failureprove · r96](repos/predictfun_btc5m_failureprove/r96) |
| 366 | 趋势 · ETH 日线：200 日均线 + 20 日新高突破 + 2 倍 ATR 止损，资金费或持仓量过热时仓位减半 | **确认失败**（不显著） | 择时超额 +1.4%/年（t = 0.98）；训练段 / 验证段 t 0.91 / 0.55 | [trend_listing_expiry_failureprove · r98](repos/trend_listing_expiry_failureprove/r98) |
| 368 | 趋势 · ETH 日线同上（不减半），进场再要求成交量大于之前 20 天平均 | **确认失败**（验证段弱） | 择时超额 +3.2%/年（t = 2.00）；训练段 / 验证段 t 1.77 / 0.83 | [trend_listing_expiry_failureprove · r98](repos/trend_listing_expiry_failureprove/r98) |
| 371 | 趋势 · 同一套突破规则用在每天成交额第 11 到 40 名的币上 | **确认失败**（不显著） | 超额 +21%/年（t = 1.69）；训练段 / 验证段 t 0.63 / 1.69；最大回撤 −53% | [trend_listing_expiry_failureprove · r100](repos/trend_listing_expiry_failureprove/r100) |
| 373 | 趋势 · 同一套突破规则用在 49 个美股行业组合上（1928 年起） | **确认失败**（验证段为负） | 超额 +2.6%/年（t = 2.79）；训练段 / 验证段 t 4.46 / −0.68 | [trend_listing_expiry_failureprove · r101](repos/trend_listing_expiry_failureprove/r101) |
| 375 | 上币 · 币安现货上线 7 天后做空同名永续，持有 7 天 | **确认失败**（不显著） | 54 次，每次净 +5.6%（t = 1.08）；训练段 t −0.94 | [trend_listing_expiry_failureprove · r102](repos/trend_listing_expiry_failureprove/r102) |
| 376 | 上币 · 新永续上线第 2 天到第 7 天做空 | **确认失败**（不显著） | 901 次，每次净 +1.7%（t = 1.60）；训练段 / 验证段 t 1.95 / 0.59 | [trend_listing_expiry_failureprove · r102](repos/trend_listing_expiry_failureprove/r102) |
| 377 | 到期 · CME 比特币期货到期日伦敦 15:00–16:00 做空 BTC | **确认失败**（为负） | 82 次，每次净 −0.15%（t = −1.42） | [trend_listing_expiry_failureprove · r103](repos/trend_listing_expiry_failureprove/r103) |
| 378 | 到期 · 币安季度合约交割日 07:00–08:00 UTC 做空 BTC | **确认失败**（为负） | 25 次，每次净 −0.10%（t = −0.64） | [trend_listing_expiry_failureprove · r103](repos/trend_listing_expiry_failureprove/r103) |
| 379 | 爆仓 · Hyperliquid 上一个币 5 分钟内多头被强平 ≥ 25 万美元，之后在币安永续做多，持有 60 分钟 | **确认失败**（方向反了） | 456 次，每次净 −0.40%（t = −1.88），胜率 44% | [hl_liq_basis_featurepool_failureprove · r104](repos/hl_liq_basis_featurepool_failureprove/r104) |
| 380 | 爆仓 · 空头被强平 ≥ 25 万美元之后做空，持有 60 分钟 | **确认失败**（方向反了） | 359 次，每次净 −0.40%（t = −2.13），胜率 39% | [hl_liq_basis_featurepool_failureprove · r104](repos/hl_liq_basis_featurepool_failureprove/r104) |
| 381 | 基差 · BTC 期现套利：季度合约年化基差 ≥ 10% 买现货卖季度，< 3% 或临近到期平 | **确认失败**（不显著） | 相对无风险利率年化超额 +3.3%（t = 1.72）；前后两段 t 0.95 / 1.96 | [hl_liq_basis_featurepool_failureprove · r105](repos/hl_liq_basis_featurepool_failureprove/r105) |
| 382 | 基差 · ETH 期现套利，同上 | **确认失败**（不显著） | 年化超额 +3.0%（t = 1.46）；前后两段 t 0.65 / 2.12 | [hl_liq_basis_featurepool_failureprove · r105](repos/hl_liq_basis_featurepool_failureprove/r105) |
| 383 | 基差 · BTC 基差升到之前一年 90% 分位以上就做空 7 天 | **确认失败**（方向反了） | 13 次，每次净 −2.7%（t = −1.54） | [hl_liq_basis_featurepool_failureprove · r105](repos/hl_liq_basis_featurepool_failureprove/r105) |
| 384 | 基差 · ETH，同上 | **确认失败**（方向反了） | 9 次，每次净 −3.3%（t = −1.24） | [hl_liq_basis_featurepool_failureprove · r105](repos/hl_liq_basis_featurepool_failureprove/r105) |
| 385 | 模型 · 16 个 K 线和"聪明钱代理"特征，单变量 AUC + 去相关 + L1 逻辑回归，每季度滚动重训，概率前 10% 做多（10 个大币 1 小时线） | **确认失败**（显著为负） | 样本外 18,324 笔，每笔净 −0.21%（t = −9.12）；AUC 0.514 | [hl_liq_basis_featurepool_failureprove · r106](repos/hl_liq_basis_featurepool_failureprove/r106) |
| 386 | 模型 · 同上，做空模型、做空 | **确认失败**（显著为负） | 14,271 笔，每笔净 −0.15%（t = −6.55）；AUC 0.515 | [hl_liq_basis_featurepool_failureprove · r106](repos/hl_liq_basis_featurepool_failureprove/r106) |
| 387 | 美股波段 · 纳指100 成分股趋势回调：200 日线上、50 日线向上、回踩 20 日 EMA 收强阳，突破信号 K 线高点买，止损信号低点、目标 2R、最长 10 天 | **确认失败**（跑输 QQQ） | 6,922 笔，每笔净 +0.19%，减同期 QQQ −0.17%（t = −2.88） | [ndx_price_action_swing_failureprove · r107](repos/ndx_price_action_swing_failureprove/r107) |
| 388 | 美股波段 · 纳指100 成分股突破 55 日新高后回踩突破位收阳，次日开盘买 | **确认失败**（跑输 QQQ） | 8,449 笔，每笔净 +0.05%，超额 −0.08%（t = −1.89） | [ndx_price_action_swing_failureprove · r107](repos/ndx_price_action_swing_failureprove/r107) |
| 389 | 美股波段 · 纳指100 成分股上升趋势里的内包线，突破母线高点买 | **确认失败**（显著跑输 QQQ） | 8,509 笔，每笔净 +0.02%，超额 −0.33%（t = −6.62） | [ndx_price_action_swing_failureprove · r107](repos/ndx_price_action_swing_failureprove/r107) |
| 390 | 美股波段 · 387 的规则用在 QQQ、SPY 本身 | **确认失败**（跑输同期持有） | 207 笔，每笔净 +0.15%，超额 −0.26%（t = −5.14） | [ndx_price_action_swing_failureprove · r107](repos/ndx_price_action_swing_failureprove/r107) |
| 391 | 美股波段 · 387 + 大盘缓慢上涨（QQQ 在 200 日线上、50 日线向上、20 天波动低于一年中位数） | **确认失败**（跑输 QQQ） | 3,637 笔，超额 −0.24%（t = −3.64） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 392 | 美股波段 · 388 + 大盘缓慢上涨 | **确认失败**（跑输 QQQ） | 4,973 笔，超额 −0.10%（t = −2.20） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 393 | 美股波段 · 389 + 大盘缓慢上涨 | **确认失败**（显著跑输 QQQ） | 4,774 笔，超额 −0.37%（t = −5.82） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 394 | 美股波段 · 391，止损放宽到 1.5 倍 ATR14 | **确认失败**（不显著） | 3,425 笔，每笔净 +0.23%，超额 −0.15%（t = −1.78） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 395 | 美股波段 · 392，止损放宽到 1.5 倍 ATR14 | **确认失败**（和 QQQ 打平） | 4,572 笔，每笔净 +0.17%，超额 −0.03%（t = −0.48） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 396 | 美股波段 · 393，止损放宽到 1.5 倍 ATR14 | **确认失败**（显著跑输 QQQ） | 4,534 笔，超额 −0.32%（t = −4.30） | [ndx_price_action_swing_failureprove · r108](repos/ndx_price_action_swing_failureprove/r108) |
| 397 | 订单流 · 现货带动的大波动顺着做（现货主动买卖净额 ≥ 合约的 1.5 倍、方向和这一小时涨跌相同），持有 24 小时，10 个大币 | **确认失败**（不显著） | 3,180 笔，每笔净 −0.05%（t = −0.26） | [spot_perp_flow_leader_failureprove · r109](repos/spot_perp_flow_leader_failureprove/r109) |
| 398 | 订单流 · 合约带动的大波动反着做，持有 24 小时 | **确认失败**（为负） | 13,096 笔，每笔净 −0.17%（t = −2.38） | [spot_perp_flow_leader_failureprove · r109](repos/spot_perp_flow_leader_failureprove/r109) |
| 399 | 订单流 · 现货和合约净额方向相反时跟现货，持有 24 小时 | **确认失败**（显著为负） | 12,600 笔，每笔净 −0.20%（t = −3.41） | [spot_perp_flow_leader_failureprove · r109](repos/spot_perp_flow_leader_failureprove/r109) |
| 400 | 做空 · 每月按 7 天成交额选币安 USDT 永续前 20 名，全部 1 倍做空、等权、不调仓不止损，拿 12 个月（2020-05 到 2026-11，79 批重叠持有） | **确认失败**（为负） | 月均 −3.1%（t = −0.67）；79 批里 21 批途中净值跌破 −100%，最差一批期末 −630% | [short_top20_perps_hold_failureprove · r110](repos/short_top20_perps_hold_failureprove/r110) |
| 401 | 做空 · 同上，不含 BTC、ETH | **确认失败**（为负） | 月均 −2.4%（t = −0.51） | [short_top20_perps_hold_failureprove · r110](repos/short_top20_perps_hold_failureprove/r110) |
| 405 | 区间触碰 · MQL5 文章 19459《基于波动率的突破交易系统》：每天 UTC 10:00–12:00 记区间，之后第一次碰高点做空、碰低点做多（代码实际是反着做），止损 1.5、止盈 2 倍区间宽度，BTC 永续 1 分钟线 2020-01 到 2026-11 | **确认失败**（为负） | 3,031 笔，每笔净 −0.12%（t = −2.46） | [mql5_range_fade_failureprove · r113](repos/mql5_range_fade_failureprove/r113) |
| 406 | 区间触碰 · 同上，ETH 永续 | **确认失败**（为负） | 3,002 笔，每笔净 −0.11%（t = −2.25） | [mql5_range_fade_failureprove · r113](repos/mql5_range_fade_failureprove/r113) |
| 407 | SMC · MQL5 文章 16340：顺趋势订单块回踩，且已从最近 20 根高点回撤 61.8% 才进场，止损区域外 0.2 ATR、止盈 2R，BTC/ETH/SOL/BNB/XRP/DOGE 永续 1 小时（1 分钟判先后）2020-01 到 2026-11 | **确认失败**（显著为负） | 5,827 笔，每笔净 −0.161R（t = −7.64） | [mql5_smc_ob_fvg_bos_failureprove · r117](repos/mql5_smc_ob_fvg_bos_failureprove/r117) |
| 408 | SMC · 同上，顺趋势公允价值缺口一形成就在中点挂限价单 | **确认失败**（显著为负） | 31,629 笔，每笔净 −0.231R（t = −20.36） | [mql5_smc_ob_fvg_bos_failureprove · r117](repos/mql5_smc_ob_fvg_bos_failureprove/r117) |
| 409 | SMC · 同上，收盘越过最近摆动高点（低点）就追，止损在最近摆动低点（高点）外 | **确认失败**（为负） | 24,088 笔，每笔净 −0.017R（t = −1.05） | [mql5_smc_ob_fvg_bos_failureprove · r117](repos/mql5_smc_ob_fvg_bos_failureprove/r117) |
| 410 | MQL5 代码库 EA · DayTrading（下载 51,660）：抛物线翻转 + 动量 + MACD + 随机指标同时满足进场，止盈 20 点、无止损、移动止损 15 点，1 小时（1 分钟判先后），BTC/ETH/SOL/BNB/XRP/DOGE 永续 2020-01 到 2026-11，点数按 ATR 换算，来回 0.14% | **确认失败**（为负） | 601 笔，每笔净 −1.31%（t = −1.09） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 411 | MQL5 代码库 EA · EMA CROSS（下载 38,988）：EMA5/EMA60 交叉（源码实际反着做），止损 30 点、止盈 20 点，同上 | **确认失败**（显著为负） | 7,537 笔，每笔净 −0.18%（t = −4.15） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 412 | MQL5 代码库 EA · MACD Sample（官方样例，下载 32,830）：零轴下方金叉且 EMA26 上升做多（反之做空），止盈 50 点、移动止损 30 点，同上 | **确认失败**（为负） | 1,957 笔，每笔净 −0.71%（t = −2.22） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 413 | MQL5 代码库 EA · Moving Average（官方样例，下载 31,870）：K 线穿过右移 6 根的 SMA12 进场、反穿平仓，同上 | **确认失败**（为负） | 29,039 笔，每笔净 −0.05%（t = −1.44） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 414 | MQL5 代码库 EA · PROphet（下载 26,113）：前三根 5 分钟高低点加权组合 > 0、服务器 10–18 点开仓 19 点平，5 分钟，同上 | **确认失败**（显著为负） | 15,242 笔，每笔净 −0.11%（t = −4.36） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 415 | MQL5 代码库 EA · ADX System（下载 23,449）：ADX 上升时 +DI/−DI 上穿 ADX，止损 30 点、止盈 100 点，同上 | **确认失败**（为负） | 4,594 笔，每笔净 −0.10%（t = −0.94） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 416 | MQL5 代码库 EA · MA2CCI（下载 22,435）：SMA4/8 交叉且 CCI(4) 同时过零，止损 1 倍 ATR(4)，反向交叉平仓，同上 | **确认失败**（为负） | 4,976 笔，每笔净 −0.07%（t = −1.93） | [mql5_codebase_top_ea_failureprove · r118](repos/mql5_codebase_top_ea_failureprove/r118) |
| 417 | MQL5 代码库 EA · RobotPowerM5（下载 39,013）：5 分钟 BullsPower+BearsPower 正负定多空，止损 45、止盈 150、移动 15 点，BTC/ETH/SOL/BNB/XRP/DOGE 永续 2020-01 到 2026-11，点数按 ATR 换算 | **确认失败**（为负） | 9,655 笔，每笔净 −0.17%（t = −2.59） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 418 | MQL5 代码库 EA · OpenTiks（35,926）：开盘价越过上一根最高且前几根高点、开盘价逐根同向，只有移动止损 30 点，同上 | **确认失败**（为负） | 1,728 笔，每笔净 −2.72%（t = −2.59） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 419 | MQL5 代码库 EA · CrossMA（28,506）：SMA4/SMA12 交叉，止损 1 倍 ATR(6)，反向交叉平仓，同上 | **确认失败**（显著为负） | 35,558 笔，每笔净 −0.11%（t = −5.43） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 420 | MQL5 代码库 EA · Stoch（25,100）：每天在前一日收盘 ±0.55 倍振幅挂反向限价单，止损 40、止盈 20 点，当天有效，同上 | **确认失败**（为负） | 12,607 笔，每笔净 −0.16%（t = −3.69） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 421 | MQL5 代码库 EA · MA Cross（23,821）：SMA3 与 LWMA13（中价）交叉反手，同上 | **确认失败**（显著为负） | 40,164 笔，每笔净 −0.11%（t = −4.75） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 422 | MQL5 代码库 EA · 布林带 EA（MT5，26,863）：30 分钟收回布林下轨且日线 DEMA20 连升做多（反之做空），反向穿轨平仓，同上 | **确认失败**（为负） | 5,614 笔，每笔净 −0.09%（t = −0.83） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 423 | MQL5 代码库 EA · 10 pips（21,791）：多空两边一直各开一单，止盈 10、止损 50、移动 50 点，同上 | **确认失败**（显著为负） | 60,866 笔，每笔净 −0.13%（t = −18.60） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 424 | MQL5 代码库 EA · EMA（20,868）：EMA5/EMA10（中价）交叉后顺新方向进场，止盈 5、止损 20 点，同上 | **确认失败**（显著为负） | 18,907 笔，每笔净 −0.12%（t = −11.35） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 425 | MQL5 代码库 EA · Universum 3.0（19,875）：DeMarker(10)>0.5 做多否则做空，止损止盈各 50 点，同上 | **确认失败**（不显著） | 5,540 笔，每笔净 +0.19%（t = 1.37） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 426 | MQL5 代码库 EA · SHE kanskigor（18,345）：每天 00:05 反着做前一天日线方向，止盈 35、止损 55 点，同上 | **确认失败**（为负） | 14,635 笔，每笔净 −0.11%（t = −1.39） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 427 | MQL5 代码库 EA · MACD signal（20,798）：MACD(9,15,8) 柱上穿小阈值做多（反之做空），止盈 10、移动 25 点，同上 | **确认失败**（显著为负） | 37,375 笔，每笔净 −0.12%（t = −9.68） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 428 | MQL5 代码库 EA · TrendCapture（17,046）：上笔赚同向、亏反向，抛物线方向一致且 ADX<20 才进，止损 50、止盈 180，浮盈 5 点保本，同上 | **确认失败**（为负） | 7,576 笔，每笔净 −0.10%（t = −2.40） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 429 | MQL5 代码库 EA · JK BullP（16,957）：BullsPower(13) 回落且为正做空、为负做多，止损 20、止盈 500、移动 10 点，同上 | **确认失败**（显著为负） | 53,483 笔，每笔净 −0.20%（t = −16.77） | [mql5_codebase_batch1_failureprove · r119](repos/mql5_codebase_batch1_failureprove/r119) |
| 430 | MQL5 代码库 EA · The MasterMind 2 (Version2.0)（MT4 8215，下载 46,210）：Stoch(100)信号线+WPR(100)极值进场、反向信号平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 40 笔，每笔净 −17.01%（t = −2.10） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 431 | MQL5 代码库 EA · Fractal ZigZag Expert（MT4 8995，下载 42,196）：分形折线状态机，规则清楚，固定止损止盈加移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 66,125 笔，每笔净 −0.16%（t = −15.74） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 432 | MQL5 代码库 EA · 一个使用抛物线和斐波那契线的优秀EA（MT4 8666，下载 37,555）：抛物线快慢线 + 斐波那契 50% 限价单，规则清楚，可按 1 分钟线模拟挂单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,880 笔，每笔净 −0.17%（t = −1.16） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 433 | MQL5 代码库 EA · AK47_A1（MT4 7718，下载 29,463）：鳄鱼线+分形+DeMarker+WPR 过滤，规则清楚（r119 留到后面的那个）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,054 笔，每笔净 +0.13%（t = 0.19） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 434 | MQL5 代码库 EA · The MasterMind（MT4 8207，下载 25,405）：Stoch(100) 信号线极端 + WPR(100) 极端开仓、反向信号平仓反手，规则明确；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 40 笔，每笔净 −17.01%（t = −2.10） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 435 | MQL5 代码库 EA · The MasterMind 3 (Championship Edition)（MT4 8458，下载 22,951）：实际只是 WPR 26–30 同时到极值（开盘 5 分钟内创 30 根新高/新低）反手，逻辑简单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,591 笔，每笔净 −0.82%（t = −2.77） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 436 | MQL5 代码库 EA · TREND_alexcud v_2（MT4 8004，下载 21,995）：三周期均线方向+AC 投票，开仓明确；平仓条件永远达不到，只剩止盈 10 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,203 笔，每笔净 −0.28%（t = −1.40） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 437 | MQL5 代码库 EA · gpfTCPivotLimit（MT4 8068，下载 21,508）：日枢轴点 R1/S1 假突破回收进场，止损止盈在枢轴位，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,024 笔，每笔净 −0.17%（t = −2.44） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 438 | MQL5 代码库 EA · MacdPatternTraderv01. &#x2B;300点/月（MT4 8188，下载 21,198）：MACD(5,13) 拐头形态，4 小时，止损止盈按前高前低算；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 41 笔，每笔净 +0.07%（t = 0.05） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 439 | MQL5 代码库 EA · Bill Williams. 混沌理论. 市场的第一维度（MT4 8465，下载 20,154）：5 根分形突破 + 鳄鱼线过滤/平仓/移动止损，可逐根翻译；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,387 笔，每笔净 −0.09%（t = −2.63） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 440 | MQL5 代码库 EA · MACDCCI（MT4 7867，下载 19,100）：CCI+MACD 信号独立，只是手数亏损后加倍，按 GUIDE 测信号不管手数；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,447 笔，每笔净 −0.34%（t = −1.31） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 441 | MQL5 代码库 EA · The Puncher 1:10 M15（MT4 8216，下载 18,937）：Stoch(100,3,3) 信号线和 RSI14 同时超买超卖进场、反向信号平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,923 笔，每笔净 −0.41%（t = −2.22） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 442 | MQL5 代码库 EA · Expert_RSI_Stochastic_MA（MT4 13960，下载 17,823）：MA150 方向 + RSI3/Stoch 超买超卖进场，Stoch 管理出场，规则明确（多空两本账）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,863 笔，每笔净 +0.19%（t = 1.76） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 443 | MQL5 代码库 EA · Hercules A.T.C. 2006 EA（MT4 8104，下载 17,324）：均线交叉后突破触发价并加 RSI、包络线过滤，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 112 笔，每笔净 +1.67%（t = 1.96） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 444 | MQL5 代码库 EA · 简单的均线EA（MT4 18936，下载 17,183）：EMA10/20 交叉顺 EMA50/60 方向，固定止损止盈；倍投只是手数，忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,936 笔，每笔净 −0.09%（t = −3.29） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 445 | MQL5 代码库 EA · Gandalf_PRO（MT4 8779，下载 17,141）：Holt 双指数平滑预测值离现价超过15点进场，止盈设在预测值，多空两本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 11,221 笔，每笔净 −0.31%（t = −5.56） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 446 | MQL5 代码库 EA · Altarius_RSI&amp;Stoh（MT4 8311，下载 16,473）：两组随机指标进场、RSI3+随机指标平仓，规则清楚；亏损按保证金比例平仓需假设杠杆；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,460 笔，每笔净 −0.10%（t = −1.32） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 447 | MQL5 代码库 EA · gazonkos（MT4 8247，下载 16,282）：大阳/大阴线后同一小时内回撤 16 点进场，状态机可用 1 分钟线还原；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 89 笔，每笔净 −0.54%（t = −1.21） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 448 | MQL5 代码库 EA · &quot;Forex Profit&quot;系统（MT4 8117，下载 16,279）：EMA10/25/50+抛物线进场，固定止损止盈移动止损，EMA10拐头且有浮盈平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,131 笔，每笔净 −0.10%（t = −3.05） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 449 | MQL5 代码库 EA · Universal Investor（MT4 8079，下载 16,115）：EMA23 与 LWMA23 同向且相对位置进场、交叉平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,649 笔，每笔净 +0.09%（t = 0.76） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 450 | MQL5 代码库 EA · ytg_2MA_4Level.（MT4 8783，下载 15,902）：SMMA14 穿 SMMA180 及其 ±平移线即开仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,323 笔，每笔净 −0.15%（t = −1.67） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 451 | MQL5 代码库 EA · 21hour（MT4 8610，下载 15,560）：每天服务器 10:00 上下各挂 15 点突破单（OCO），22:00 平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,837 笔，每笔净 −0.11%（t = −3.11） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 452 | MQL5 代码库 EA · SimpleTrade - high profit!（MT4 8462，下载 15,136）：每根开盘按 开盘>3根前开盘 定方向，持有一根；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 351,514 笔，每笔净 −0.14%（t = −59.73） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 453 | MQL5 代码库 EA · MACD EA（MT4 7259，下载 14,979）：MACD(2300,4000,800) 交叉进出，止损 80、分批止盈点 70，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 191 笔，每笔净 +0.21%（t = 0.26） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 454 | MQL5 代码库 EA · gpfTCPivotStop（MT4 8060，下载 14,716）：前一日枢轴点，每天 01:00 收盘穿越枢轴开仓，止损止盈 R1/S1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,933 笔，每笔净 −0.07%（t = −0.67） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 455 | MQL5 代码库 EA · e-TurboFx（MT4 7262，下载 14,707）：三根同向且实体递增的K线后逆向进场，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,533 笔，每笔净 −0.29%（t = −0.85） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 456 | MQL5 代码库 EA · True Scalper Profit Lock（MT4 7801，下载 14,668）：EMA3/EMA7+RSI(2)，止盈止损、保本和满 101 根反手都清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,346 笔，每笔净 +0.02%（t = 0.21） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 457 | MQL5 代码库 EA · 智能交易 Robot_MACD_12.26.9（MT4 8452，下载 14,165）：MACD 零轴下金叉买、零轴上死叉卖，反向交叉平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,392 笔，每笔净 −0.15%（t = −3.75） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 458 | MQL5 代码库 EA · SilverTrend v3（MT4 7876，下载 14,162）：SilverTrend 方向翻转 + J_TPO 确认进场、反向平仓；源码把 OldSignal 赋值写反导致永不平仓，按原意修正后测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,614 笔，每笔净 −0.05%（t = −1.06） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 459 | MQL5 代码库 EA · AIS1 Trading Robot（MT4 8700，下载 14,071）：昨日中点方向 + 突破昨日高/低，止损对侧、止盈 0.8 倍振幅、H4 振幅移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,879 笔，每笔净 −0.01%（t = −0.05） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 460 | MQL5 代码库 EA · Bull vs Medved（MT4 8490，下载 14,015）：H4 蜡烛组合挂限价单，止损止盈按前一根实体比例；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 65 笔，每笔净 −1.03%（t = −1.14） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 461 | MQL5 代码库 EA · 移动平均数交易系统(Moving Average Trade System)（MT4 8040，下载 13,974）：4 条中价 SMA 排列和交叉，30 分钟，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 121 笔，每笔净 −0.55%（t = −1.50） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 462 | MQL5 代码库 EA · up3x1（MT4 8097，下载 13,972）：三条平移 6 根的 SMA(24/60/120) 交叉进场，止损 100 止盈 150，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,015 笔，每笔净 −0.92%（t = −1.58） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 463 | MQL5 代码库 EA · TDSGlobal（MT4 9532，下载 13,972）：日线 MACD 方向 + WPR 过滤，突破昨日高低的止损挂单，规则明确；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,239 笔，每笔净 −0.09%（t = −1.50） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 464 | MQL5 代码库 EA · A 系统: 2008年自动交易锦标赛修改版（MT4 8586，下载 13,869）：前一天日线突破，止损前日另一端、止盈 0.8 倍振幅，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,057 笔，每笔净 +0.27%（t = 1.45） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 465 | MQL5 代码库 EA · 与昨日趋势相反, 一天十个点（MT4 8468，下载 13,617）：每天服务器7点逆最近30小时走势开单，止损50止盈10；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,641 笔，每笔净 −0.15%（t = −4.83） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 466 | MQL5 代码库 EA · 5_8 MACross（MT4 7712，下载 13,555）：EMA5/EMA8(开盘价) 交叉反手，固定止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 17,812 笔，每笔净 −0.18%（t = −4.84） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 467 | MQL5 代码库 EA · SupportResistTrade（MT4 8453，下载 13,453）：M1 上 55 根高低点突破 + EMA500 趋势过滤，止损放对侧，阶梯保本；M1 按规定改 M5；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,775 笔，每笔净 +0.18%（t = 1.45） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 468 | MQL5 代码库 EA · MARE5.1（MT4 9643，下载 13,446）：M1 均线最近交叉 + 阴阳线，服务器 8–14 点，固定止损止盈（按 M5 测）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 352 笔，每笔净 −0.76%（t = −1.52） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 469 | MQL5 代码库 EA · 简单 EA,  基于简单均线和 ADX（MT5 123，下载 13,266）：MQL5 入门示例：EMA8 方向+ADX>22+DI 方向；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 31,467 笔，每笔净 −0.09%（t = −3.67） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 470 | MQL5 代码库 EA · 20/200 点 - 简单可盈利 EA（MT5 214，下载 12,954）：每天服务器 18 点比较 H1 开盘价 7 根前与 2 根前，反向开仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,496 笔，每笔净 −0.10%（t = −0.56） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 471 | MQL5 代码库 EA · Disaster（MT4 7704，下载 12,828）：1 分钟 SMA590 远离 20 点后在均线挂止损单，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,111 笔，每笔净 −0.19%（t = −2.64） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 472 | MQL5 代码库 EA · ADX &amp; MA（MT4 8088，下载 12,650）：收盘穿 SMMA21 且 ADX>16 开仓，反穿平仓，多空参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 24,400 笔，每笔净 −0.12%（t = −4.75） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 473 | MQL5 代码库 EA · MA2CCI（MT4 7750，下载 12,643）：SMA4/8 交叉+CCI(4)穿零进场、ATR止损、反向交叉平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,674 笔，每笔净 −0.07%（t = −1.79） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 474 | MQL5 代码库 EA · Rabbit3   £100 start   Zero to Hero    Updated（MT4 8540，下载 12,253）：WPR 穿越+CCI+EMA33/70 方向，Donchian 410 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,601 笔，每笔净 +0.06%（t = 0.39） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 475 | MQL5 代码库 EA · Eugene（MT4 7873，下载 12,152）：前一根内包/高低点突破的 K 线内逻辑，可用 1 分钟线逐分钟还原；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 99,132 笔，每笔净 −0.16%（t = −17.00） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 476 | MQL5 代码库 EA · 短期趋势（MT4 8031，下载 12,119）：M15/H1 SMMA200 位置+Stoch 超买超卖交叉，固定止损止盈移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 33,934 笔，每笔净 −0.14%（t = −0.72） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 477 | MQL5 代码库 EA · Jolly Roger EA 版（MT5 919，下载 12,022）：RSI14 超买超卖挂突破单，止损 50 止盈 150，浮盈即保本再跟踪 50 点；挂单按止损位 0 当市价进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 122,411 笔，每笔净 −0.14%（t = −29.63） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 478 | MQL5 代码库 EA · MACD 趋势继续形态的实现。完美结果。（MT4 8249，下载 11,896）：MACD(13,5) 绝对阈值的状态机（换算成点），每个信号都开单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 370 笔，每笔净 −1.81%（t = −2.15） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 479 | MQL5 代码库 EA · MySystem（MT4 9601，下载 11,855）：Bulls/Bears 平均值进场，止损止盈出场（源码指标平仓代码写错实际不生效）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 2,338 笔，每笔净 −1.47%（t = −4.30） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 480 | MQL5 代码库 EA · MACD 样本（MT5 2154，下载 11,330）：MetaQuotes 官方 MACD 样本：MACD 交叉 + EMA26 方向，止盈+移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,952 笔，每笔净 −0.71%（t = −2.21） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 481 | MQL5 代码库 EA · 移动平均(Moving Average)（MT5 1921，下载 11,299）：MetaQuotes 官方示例：K 线穿越右移 SMA12 开仓/平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,398 笔，每笔净 −0.09%（t = −3.62） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 482 | MQL5 代码库 EA · Elli（MT4 8959，下载 11,043）：H1 一目均衡排列+DI 跳升进场，固定止损止盈（ADX 由 M1 改 M5）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 300 笔，每笔净 −0.82%（t = −2.07） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 483 | MQL5 代码库 EA · RSI trader v0.15（MT4 7617，下载 10,928）：价格 SMA9/LWMA45 与 RSI 的 SMA9/SMA45 同向进场、方向分歧平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,130 笔，每笔净 −0.01%（t = −0.13） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 484 | MQL5 代码库 EA · DoubleMA Crossover EA（MT4 7669，下载 10,915）：SMA2/5 方向，服务器 11–16 点挂 45 点突破止损单，均线翻转平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,739 笔，每笔净 −0.19%（t = −1.67） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 485 | MQL5 代码库 EA · Sidus_v.1（MT4 8324，下载 10,885）：RSI(67)/RSI(97) 阈值进场，多空两本账固定止损止盈（均线差条件按恒成立）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,438 笔，每笔净 +0.15%（t = 0.42） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 486 | MQL5 代码库 EA · Bill Willams. 混沌理论. 买入/卖出的&quot;杯托&quot;信号（MT4 8466，下载 10,771）：分形+AO 杯托+鳄鱼线平仓和跟踪止损，状态机清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,655 笔，每笔净 +0.14%（t = 1.05） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 487 | MQL5 代码库 EA · Trade on qualified RSI（MT4 7641，下载 10,392）：RSI(28) 连续12根在55上/45下进场，按上一根收盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 21,493 笔，每笔净 −0.21%（t = −5.89） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 488 | MQL5 代码库 EA · OzFx（MT4 7994，下载 10,352）：随机指标+AC 过零，分批止盈按第一个止盈整单平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 33,516 笔，每笔净 −0.15%（t = −6.68） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 489 | MQL5 代码库 EA · Contrarian trade MA（MT4 10247，下载 10,336）：周线：每周一按前 4 周高低点突破或 MA7 与本周开盘比较开单，止损 300，持有 7 天平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,058 笔，每笔净 −0.06%（t = −0.17） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 490 | MQL5 代码库 EA · 在通道中交易（MT4 7948，下载 10,247）：20 根价格通道 + 枢轴，逆势开单、通道等高平仓、移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 9,882 笔，每笔净 −0.32%（t = −4.93） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 491 | MQL5 代码库 EA · 一款 EA, 基于 &quot;Puria 方法&quot; 外汇交易策略（MT5 138，下载 10,195）：EMA5 与 LWMA75/85 位置+MACD 主线符号，多空交替，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,000 笔，每笔净 −0.12%（t = −5.53） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 492 | MQL5 代码库 EA · Steve Cartwright Trader Camel CCI MACD（MT4 7606，下载 10,016）：CCI20>100 + MACD 方向 + EMA34(高/低) 过滤开仓，MACD 交叉/CCI 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,103 笔，每笔净 −0.09%（t = −3.59） | [mql5_codebase_batch2_failureprove · r120](repos/mql5_codebase_batch2_failureprove/r120) |
| 493 | MQL5 代码库 EA · EA 模板（MT4 8159，下载 9,864）：Stoch(5,3,3)信号线回穿10/90进场、反向信号平仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,440 笔，每笔净 −0.27%（t = −0.91） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 494 | MQL5 代码库 EA · 简单均线 EA（MT5 103，下载 9,853）：EMA17/EMA19 交叉、固定止损止盈、反向交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,409 笔，每笔净 −0.01%（t = −0.34） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 495 | MQL5 代码库 EA · VLT_TRADER（MT4 8006，下载 9,695）：振幅收缩（NR9 类）后在前根高低点外挂双向止损单，固定 10 点止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 736 笔，每笔净 −0.12%（t = −1.29） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 496 | MQL5 代码库 EA · 从底层开始 - GBP100 开始的 RabbitM2（MT4 8537，下载 9,666）：H1 EMA40/80 定方向 + WPR(50) 穿出超买超卖 + CCI 过滤，唐奇安/趋势翻转出场；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 69,796 笔，每笔净 −0.14%（t = −44.19） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 497 | MQL5 代码库 EA · Dodgy Backtest Example（MT4 9500，下载 9,595）：前 6 根新高后回撤 25 点、EMA14 斜率定方向的 K 线内回调进场，止盈 20 止损 50，分钟级状态机；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,422 笔，每笔净 −0.38%（t = −2.78） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 498 | MQL5 代码库 EA · MAMACD（MT4 8356，下载 9,472）：EMA5与两条LWMA上膛后回穿+MACD条件进场，固定止损止盈，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,987 笔，每笔净 −0.12%（t = −5.43） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 499 | MQL5 代码库 EA · EURUSD breakout v0.30（MT4 7612，下载 9,294）：欧盘窄幅区间、美盘突破进场，每天多空各一次；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 1,662 笔，每笔净 −0.26%（t = −4.37） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 500 | MQL5 代码库 EA · Starter_v6mod.（MT4 7605，下载 9,276）：Laguerre RSI 极值 + EMA 方向 + CCI + EMA34 角度进场，Laguerre 反向极值平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 536 笔，每笔净 −0.10%（t = −1.15） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 501 | MQL5 代码库 EA · 随机振荡器 EA（MT5 20881，下载 9,223）：Stoch(5,3,3) 主线超卖买/超买卖，止损止盈+移动止损（多空同时成立的对冲情形不开）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 13,865 笔，每笔净 −0.21%（t = −4.90） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 502 | MQL5 代码库 EA · up3x1 Krohabor D（MT4 8101，下载 9,214）：三条右移SMA排列进场，止损110止盈5点，平仓条件按MQL4布尔比较字面翻；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,052 笔，每笔净 −0.07%（t = −1.21） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 503 | MQL5 代码库 EA · HarVesteR（MT4 8158，下载 9,169）：MACD 回到零上+价格在均线上方进场，近 6 根极值止损、2R 平仓（半仓平当整单）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,665 笔，每笔净 +0.02%（t = 0.19） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 504 | MQL5 代码库 EA · up3x1 投资者（MT4 8155，下载 9,072）：上一根大阴线（振幅>60点、实体>50点）进场做空（买入条件字面不可能），固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 37 笔，每笔净 +0.15%（t = 0.12） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 505 | MQL5 代码库 EA · Get Rich or Die Trying GBP（MT4 7690，下载 9,051）：每天服务器 21 点按前 17 根阴阳线多寡逆势开单，止盈 40 止损 100 移动 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,426 笔，每笔净 −0.19%（t = −1.98） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 506 | MQL5 代码库 EA · RSI_Expert（MT4 13809，下载 8,840）：RSI(14)回穿30/70进场、反向信号平仓，每个信号都开单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,168 笔，每笔净 −2.66%（t = −3.49） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 507 | MQL5 代码库 EA · ytg_Multi_Stoch（MT4 8942，下载 8,799）：多品种 EA 但各品种独立；Stoch(5,3,3) 超买超卖区交叉，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,919 笔，每笔净 −0.15%（t = −4.31） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 508 | MQL5 代码库 EA · Anubis（MT4 7643，下载 8,797）：H4 CCI 超买超卖 + M15 MACD 交叉，每边最多 2 单，保本和 MACD 拐头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,946 笔，每笔净 −0.67%（t = −3.47） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 509 | MQL5 代码库 EA · Kloss_（MT4 8192，下载 8,711）：CCI(10)/Stoch(5) 极值+收盘站上 EMA5 反转进场，反向信号平仓，同向最多 3 单；6 个币永续 2020-01 到 2026-11 | **确认失败**（笔数太少） | 1 笔，每笔净 −2.30%（t = —） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 510 | MQL5 代码库 EA · TC TradeChannel（MT4 7756，下载 8,682）：20根价格通道顶/底不变时按收盘位置反向进场，止损通道外加ATR(4)，移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 9,871 笔，每笔净 −0.32%（t = −4.79） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 511 | MQL5 代码库 EA · 汇率规律性策略（MT4 8573，下载 8,523）：每天服务器 9 点开盘价 ±20 点双向止损挂单，止盈 20，服务器 2 点平仓撤单；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 15,506 笔，每笔净 −0.13%（t = −5.10） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 512 | MQL5 代码库 EA · RSI EA v2（MT5 23152，下载 8,511）：RSI(14)穿越30/70进场、反向穿越平仓，时间过滤，带步长的移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 5,966 笔，每笔净 −0.33%（t = −4.80） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 513 | MQL5 代码库 EA · Binario（MT4 7658，下载 8,196）：EMA144 高/低通道 ±25 点突破挂单，止损跟随另一条轨，多空两本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,573 笔，每笔净 +0.46%（t = 1.37） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 514 | MQL5 代码库 EA · 简单 EA（MT5 2200，下载 8,050）：永远持仓：止盈后同向再开、止损后反向再开，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,139 笔，每笔净 −0.11%（t = −2.23） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 515 | MQL5 代码库 EA · DojiTrader（MT4 7667，下载 7,798）：十字星后收盘突破其高低点进场，收回十字星区间平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,689 笔，每笔净 −0.13%（t = −3.83） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 516 | MQL5 代码库 EA · Momo_trades（MT4 8239，下载 7,701）：MACD 单调穿零 + 价格离 EMA22 进场，固定止损、日终平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,474 笔，每笔净 −0.13%（t = −1.66） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 517 | MQL5 代码库 EA · Trend RDS（MT4 8322，下载 7,594）：每天服务器08:00按最近三根高低点趋势开仓，止损30点，00:00平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,623 笔，每笔净 −0.12%（t = −2.76） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 518 | MQL5 代码库 EA · ichimok2005（MT4 7882，下载 7,511）：先行 B 突破+两根阳线的一目信号，信号翻转反手，止损 30 止盈 60；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,913 笔，每笔净 −0.09%（t = −0.72） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 519 | MQL5 代码库 EA · Channels（MT4 7662，下载 7,433）：EMA2 穿越 EMA220 包络线进场，只有 30 点移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,518 笔，每笔净 −2.55%（t = −3.26） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 520 | MQL5 代码库 EA · RSI EA（MT5 17284，下载 7,422）：RSI(14) 穿 30/70 进场、反向穿越平仓，多空两本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,554 笔，每笔净 −1.77%（t = −3.14） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 521 | MQL5 代码库 EA · Bollinger（MT5 17992，下载 7,395）：布林(80,3) 触轨逆势开单，反向信号且浮盈时反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,094 笔，每笔净 −3.98%（t = −3.57） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 522 | MQL5 代码库 EA · 云之交易 2（MT4 7255，下载 7,000）：Stoch交叉+最近两个分形同向进场，价格止损和移动止损，当天平仓后不再开；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,280 笔，每笔净 −2.43%（t = −2.62） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 523 | MQL5 代码库 EA · Alexav SpeedUp M1（MT4 7648，下载 6,962）：上一根实体超过 10 点顺势开，固定止损止盈+移动止损，可叠加；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 9,799 笔，每笔净 −0.25%（t = −4.99） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 524 | MQL5 代码库 EA · UniversalMACrossEA（MT4 7595，下载 6,704）：EMA10/EMA80 交叉、止损止盈移动止损、反向交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,140 笔，每笔净 −0.05%（t = −0.75） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 525 | MQL5 代码库 EA · &quot;Bobsley&quot; EA（MT5 275，下载 6,675）：SMA76 斜率+Stoch(5,收盘/收盘) 超买超卖（数组下标按字面），止损 35 止盈 70；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,490 笔，每笔净 +0.01%（t = 0.04） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 526 | MQL5 代码库 EA · MacdPatternTraderv02（MT4 8194，下载 6,463）：MACD(5,13) 穿零后回撤再转向的延续形态，止损止盈按前高低和逐段极值；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,745 笔，每笔净 −0.12%（t = −8.38） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 527 | MQL5 代码库 EA · MA（MT5 1814，下载 6,451）：EMA57 与 LWMA3 同向连升/连降的新 K 线开盘信号，止损止盈 100，净额账户反向信号只平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,959 笔，每笔净 −0.08%（t = −0.46） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 528 | MQL5 代码库 EA · Envelope 2（MT4 7657，下载 6,434）：布林带(144,4)外轨挂止损单突破进场，止损另一轨并跟随，止盈21点（分批按第一档）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,187 笔，每笔净 +0.19%（t = 0.98） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 529 | MQL5 代码库 EA · Surefirething（MT4 7602，下载 6,402）：每天前日收盘±0.55 倍振幅挂双向限价单，23:59 全平（按 D1 理解）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 10,905 笔，每笔净 −0.09%（t = −5.59） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 530 | MQL5 代码库 EA · 波动行为（MT4 13901，下载 6,366）：H4 鳄鱼排列 + H1 波幅超过 3 倍 ATR 的突破 K 线，止损止盈按该根波幅；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 886 笔，每笔净 +0.22%（t = 1.14） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 531 | MQL5 代码库 EA · TST（MT4 8936，下载 6,141）：K 线内从高点回撤 50 点且低于开盘就买（对称卖），止损 50 止盈 10，按 5 位报价 ÷10；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,709 笔，每笔净 −0.01%（t = −0.18） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 532 | MQL5 代码库 EA · Original Turtle Rules Trader（MT5 16866，下载 6,128）：20根唐奇安突破进场、1ATR止损止盈、10根通道反向平仓；默认参数下加仓不触发，忽略加仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 51,828 笔，每笔净 −0.11%（t = −14.95） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 533 | MQL5 代码库 EA · 更新的Updated Nevalyashka（MT4 14181，下载 6,052）：始终持仓、平仓后反向再开（不倒翁），手数马丁忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 118,283 笔，每笔净 −0.15%（t = −32.44） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 534 | MQL5 代码库 EA · Support and Resistance Trader（MT5 22304，下载 5,958）：500 根收盘价密集区当支撑阻力 + SMA25/30 方向，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,824 笔，每笔净 +0.08%（t = 0.51） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 535 | MQL5 代码库 EA · 3MA Bunny Cross Expert（MT4 7638，下载 5,924）：LWMA5/LWMA20交叉开仓，2根内反向交叉反手，其余单只靠30天上限平（照字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 31,638 笔，每笔净 +0.12%（t = 0.63） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 536 | MQL5 代码库 EA · MostasHaR15 Pivot（MT4 7817，下载 5,913）：日枢轴区间定止盈 + ADX/EMA/OsMA 过滤，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,432 笔，每笔净 −0.13%（t = −3.38） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 537 | MQL5 代码库 EA · Abovebelowma（MT4 7645，下载 5,910）：开收盘相对典型价位置 + 典型价方向，一单反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 74,304 笔，每笔净 −0.13%（t = −14.22） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 538 | MQL5 代码库 EA · Parabolic SAR EA（MT5 23039，下载 5,862）：M30抛物线SAR在价格下方开多、上方开空，反手+固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 57,952 笔，每笔净 −0.16%（t = −12.34） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 539 | MQL5 代码库 EA · 3sma（MT4 7639，下载 5,837）：SMA9/14/29 排列进场、SMA9/14 交叉平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,778 笔，每笔净 −0.02%（t = −0.41） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 540 | MQL5 代码库 EA · FullDump（MT4 8174，下载 5,814）：碰 BB3 倍轨 + RSI 极值后收回 BB2 倍轨进场，BB2 对侧轨平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 5,064 笔，每笔净 −0.38%（t = −5.58） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 541 | MQL5 代码库 EA · JK sinkhro（MT4 7828，下载 5,808）：服务器 21 点按前 17 根阴阳线多数逆势开单，止损 82、浮盈 36 平、移动 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,426 笔，每笔净 −0.16%（t = −1.98） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 542 | MQL5 代码库 EA · 3 Screens（MT4 7637，下载 5,699）：H1 MACD+M15 Stoch+M1(改M5)突破三屏进场，止损+移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,558 笔，每笔净 −0.46%（t = −2.27） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 543 | MQL5 代码库 EA · 20_200 expert_v4.2_AntS（MT5 1160，下载 5,694）：每天 14 点比较 Open[2] 与 Open[6] 开单，固定止损止盈，手数马丁忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,708 笔，每笔净 −0.12%（t = −0.43） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 544 | MQL5 代码库 EA · AOCCI（MT4 7649，下载 5,658）：AO>0、CCI(55)≥0、价格在日枢轴上方刚同时满足 → 买（源码卖条件写错只会买）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,145 笔，每笔净 −0.00%（t = −0.02） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 545 | MQL5 代码库 EA · GBP9AM（MT4 7687，下载 5,617）：伦敦 9 点双向止损挂单 OCO，18 点平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 10,575 笔，每笔净 −0.18%（t = −6.81） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 546 | MQL5 代码库 EA · Alexav D1 Profit GBPUSD（MT4 7647，下载 5,605）：日线 EMA6(高/低) 突破 + RSI10 + MACD 信号线状态机，ATR 止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,212 笔，每笔净 +0.35%（t = 1.04） | [mql5_codebase_batch3_failureprove · r121](repos/mql5_codebase_batch3_failureprove/r121) |
| 547 | MQL5 代码库 EA · 基于指标 SAR e ADX e sma 100 的 EA（MT5 1812，下载 5,573）：收盘相对 SMA100、DI 方向、SAR 三者一致开仓，收盘穿 SAR 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,904 笔，每笔净 −0.01%（t = −0.24） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 548 | MQL5 代码库 EA · 2_Otkat Sys v1.1（MT4 7863，下载 5,552）：周五服务器 00:00 按过去 24 根 H1 涨跌反向开仓，固定止损止盈，22:46 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,639 笔，每笔净 −0.25%（t = −2.41） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 549 | MQL5 代码库 EA · 智能系统 Ichimoku（MT5 21661，下载 5,521）：Ichimoku 转换/基准线交叉或迟行线条件 + 价格在云上，最多 5 单，固定止损止盈加移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,468 笔，每笔净 −0.11%（t = −2.96） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 550 | MQL5 代码库 EA · Graal-Crossmuvingi（MT4 7856，下载 5,502）：EMA13(收盘)穿 EMA34(开盘)+动量过滤，反向信号平仓，止盈 200 点无止损，可多单并存；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,797 笔，每笔净 −0.03%（t = −0.27） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 551 | MQL5 代码库 EA · Arttrader_v1_5（MT4 7654，下载 5,476）：EMA11(开盘) 斜率 5–8 点时、H1 第 26 分钟后创本根新低买/新高卖，止损 50 止盈 25 加「聪明止损」，分钟级状态机；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,697 笔，每笔净 +0.10%（t = 1.23） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 552 | MQL5 代码库 EA · SimplePivot（MT4 7610，下载 5,469）：开盘价相对上一根中点/最高定多空，方向变就反手，始终在场；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 186,819 笔，每笔净 −0.13%（t = −26.80） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 553 | MQL5 代码库 EA · 1_Otkat Sys.（MT4 7862，下载 5,383）：服务器 00:00 按前 24 根涨跌和离高低点距离开仓，固定止损止盈，22:46 平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,045 笔，每笔净 −0.07%（t = −1.96） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 554 | MQL5 代码库 EA · 日交易 PAMXA（MT5 23201，下载 5,352）：日线 AO 刚穿零当天配合 H1 Stoch 超买超卖进场，止损止盈 50 点、开盘移动止损，AO 反穿平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 592 笔，每笔净 +0.10%（t = 0.44） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 555 | MQL5 代码库 EA · ytg_ADX_V1（MT5 197，下载 5,341）：ADX Wilder(28) 的 +DI/−DI 上穿 5 开仓，止损止盈各 50 点（合成数据上字面 0 笔，门槛参数保留）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 94 笔，每笔净 −3.01%（t = −1.29） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 556 | MQL5 代码库 EA · Multibreakout（MT4 7631，下载 5,334）：每 6 小时在上一根 H1 高低点外挂突破单，止损 20、止盈取第一档 5 点，窗口末平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 63,455 笔，每笔净 −0.16%（t = −28.92） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 557 | MQL5 代码库 EA · LBS V 1.0（MT4 7823，下载 5,328）：照字面：每天 09 点买入止损单（M15 高点+ATR3，不过期）+ 一张市价空单；卖出止损单因止盈方向错被拒（源码 bug，照字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,270 笔，每笔净 −0.47%（t = −1.69） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 558 | MQL5 代码库 EA · 基于交通灯趋势策略的 EA（MT4 13802，下载 5,275）：四条均线「交通灯」排列 + 价格回到 SMA55/120 之间的两个记忆标记都满足就开仓，EMA5 穿 SMA55 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,947 笔，每笔净 +0.04%（t = 0.54） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 559 | MQL5 代码库 EA · 影线反转开仓Demo（MT4 28337，下载 5,180）：长影线 K 线后在影线中点反向开仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 37,860 笔，每笔净 +0.03%（t = 0.27） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 560 | MQL5 代码库 EA · open_close&amp;stochastic_strategy（MT4 8456，下载 5,156）：新 K 线开盘的 Stoch(9,3,3) 方向 + 开盘相对上一根开盘/收盘的跳空方向，反向条件平仓，0.3% 浮亏平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 18,027 笔，每笔净 −0.13%（t = −5.81） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 561 | MQL5 代码库 EA · Farhad（MT4 7680，下载 5,154）：MACD(开盘)/Stoch/SAR 翻转/动量 四个条件同时满足开仓，止盈 20、移动 15；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 581 笔，每笔净 −1.26%（t = −1.02） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 562 | MQL5 代码库 EA · EMA CROSS（MT5 16849，下载 5,122）：EMA9/EMA45 交叉顺势开仓，止损止盈+移动止损（参数和方向都与已测 8394 不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,674 笔，每笔净 −0.23%（t = −1.78） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 563 | MQL5 代码库 EA · Daydream01（MT4 7664，下载 5,082）：跌破/涨破 25 根通道逆势开仓，从极值反弹 15 点隐藏止盈，无止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 20,087 笔，每笔净 −0.14%（t = −5.38） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 564 | MQL5 代码库 EA · Nextbar（MT4 7872，下载 5,067）：8 根收盘涨跌 ≥77 点顺势进场，上一根收盘浮盈/浮亏 ≥115 点或持满 10 根开盘平；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 124 笔，每笔净 +0.24%（t = 0.39） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 565 | MQL5 代码库 EA · Russian20-hp1（MT4 7616，下载 5,010）：M30 收盘>SMA20+动量>100+收盘上涨买入，止盈 20，动量反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 121,878 笔，每笔净 −0.14%（t = −25.20） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 566 | MQL5 代码库 EA · Elder（MT4 7674，下载 5,002）：H1 MACD 拐头 + M15 Stoch + M5 突破前根高低（M1 换 M5），止损加移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,476 笔，每笔净 −0.15%（t = −2.55） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 567 | MQL5 代码库 EA · Tunnelmethod（MT4 7596，下载 4,928）：EMA12 上穿 EMA169 买、下穿 EMA144 卖，止损 25 止盈 230，浮盈 20 后移动 35；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,904 笔，每笔净 −0.25%（t = −3.67） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 568 | MQL5 代码库 EA · SilverTrend v3（MT5 17439，下载 4,883）：SilverTrend + J_TPO 同向开仓；源码 bug 使每根都开新单、只靠止盈，照字面；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 262,645 笔，每笔净 −1.69%（t = −4.25） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 569 | MQL5 代码库 EA · Sweet_Spot_Extreme（MT4 7601，下载 4,873）：M15 EMA85/EMA70 同向 + M30 CCI(12) 超买超卖逆向进场，EMA85 拐头平仓、浮盈 10 点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,450 笔，每笔净 −0.08%（t = −3.60） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 570 | MQL5 代码库 EA · &quot;Night&quot; EA（MT5 147，下载 4,824）：夜间时段 M15 Stoch 超卖买超买卖，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,981 笔，每笔净 −0.11%（t = −2.37） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 571 | MQL5 代码库 EA · Semilong（MT4 7615，下载 4,819）：100 根内先涨后反向大跌就反向开仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,722 笔，每笔净 −0.27%（t = −1.04） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 572 | MQL5 代码库 EA · Breadandbutter2（MT4 7710，下载 4,814）：照字面永不开单（连写比较 bug），按注释原意修：LWMA5/10/15（开盘价）排列翻转进场，止损止盈 20 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,003 笔，每笔净 −0.05%（t = −0.95） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 573 | MQL5 代码库 EA · Larry Conners RSI 2（MT5 19503，下载 4,768）：RSI(2) 极值 + SMA200 方向进场、收盘过 SMA5 平仓，止损 30 止盈 60 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,440 笔，每笔净 −0.07%（t = −3.11） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 574 | MQL5 代码库 EA · MultiIndicatorOptimizer（MT4 8217，下载 4,722）：H1 上 MACD/AO/OsMA/WPR/Stoch 五个信号加总定方向，多空两本账，止损止盈各 50；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,061 笔，每笔净 −0.12%（t = −2.09） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 575 | MQL5 代码库 EA · e.2.12 5 min（MT4 7671，下载 4,705）：EMA144 包络线内在均线挂限价单，止损另一侧包络，止盈包络外 8 点，17 点撤单；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 103,760 笔，每笔净 −0.09%（t = −155.20） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 576 | MQL5 代码库 EA · L3_H3_Expert（MT4 7642，下载 4,672）：每个时段在前 24 根 H1 区间低点挂买、高点挂卖，止盈到枢轴点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 23,447 笔，每笔净 −0.18%（t = −8.19） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 577 | MQL5 代码库 EA · Probe（MT4 7877，下载 4,623）：H4 CCI(73) 穿 ±120 后挂 30 点外的止损单（回撤就跟着重挂），止损 95、保本 60、移动 110，反向交叉平仓反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 986 笔，每笔净 −0.56%（t = −1.43） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 578 | MQL5 代码库 EA · NRTR_Revers（MT4 7624，下载 4,567）：NRTR 式止损反手，始终持仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,515 笔，每笔净 +0.04%（t = 0.35） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 579 | MQL5 代码库 EA · 简单威廉姆斯（MT4 13859，下载 4,535）：鳄鱼线 + 分形突破（张口/未张口两套条件）逐分钟进场，止损按分形/齿线逐 tick 移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,589 笔，每笔净 −0.08%（t = −1.44） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 580 | MQL5 代码库 EA · Bruno v1（MT4 7661，下载 4,496）：ADX/均线/Stoch/MACD/SAR 五重过滤只做多（M30），收盘跌破 SAR 平仓，止损 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,263 笔，每笔净 −0.10%（t = −4.29） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 581 | MQL5 代码库 EA · Breakout Strategy with Prop Firm Helper Functions（MT5 49713，下载 4,487）：唐奇安 20 突破挂止损单，止损跟随 20 根最低最高；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,446 笔，每笔净 +0.08%（t = 0.91） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 582 | MQL5 代码库 EA · 图表上的 Open_close EA（MT4 8441，下载 4,481）：新 K 线开盘相对上一根开盘/收盘的位置决定买卖和平仓，0.3% 浮亏平仓（8456 去掉 Stoch 的版本）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 44,541 笔，每笔净 −0.14%（t = −11.48） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 583 | MQL5 代码库 EA · SupportResistTrade（MT5 17568，下载 4,474）：前 55 根高低点突破 + EMA500 定方向，阶梯止损；源码把 K 线下标当价格用，按原意改成价格（M1 改 M5）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,374 笔，每笔净 −0.09%（t = −3.11） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 584 | MQL5 代码库 EA · Previous Candle Breakdown 3（MT5 22145，下载 4,413）：交易时段内突破上一根 H4 高低点 ±10 点、SMA10/30 过滤，每方向最多 10 单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,003 笔，每笔净 −0.17%（t = −2.89） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 585 | MQL5 代码库 EA · MACDWaterlineCrossExpectator, MACD 指标体系的有效性（MT5 1431，下载 4,406）：MACD 信号线穿零轮流买卖，净额账户反向信号只平不反手，止损 30 止盈 60 点（M15）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 20,903 笔，每笔净 −0.12%（t = −5.28） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 586 | MQL5 代码库 EA · Vlado（MT4 7593，下载 4,401）：WPR(100) 在 −50 上下翻转就反手，一直在市；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,094 笔，每笔净 −0.02%（t = −0.30） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 587 | MQL5 代码库 EA · E-Friday（MT4 7703，下载 4,398）：周五 07 点按周四日线阴阳反向开仓，止损+移动止损，19 点平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,089 笔，每笔净 −0.13%（t = −1.07） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 588 | MQL5 代码库 EA · Noah10pips2006（MT4 7626，下载 4,377）：前一天区间中点/通过线挂 OCO 止损单，16 点后锁 10 点利润，23:00 平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 499 笔，每笔净 −0.21%（t = −1.35） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 589 | MQL5 代码库 EA · SMC MaxMin at 1200（MT4 7609，下载 4,374）：每天 15 点在上一根 H1 高低点外挂双向止损单，17 点撤单，止损 30 止盈 500 点、移动止损 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,042 笔，每笔净 −0.22%（t = −3.16） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 590 | MQL5 代码库 EA · MA.S.R_Trading（MT4 8105，下载 4,338）：SMA5 拐点开仓，止损放在拐点时 10 根最高/最低并随新拐点改；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,977 笔，每笔净 −0.04%（t = −1.28） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 591 | MQL5 代码库 EA · Simple Yet Effective Breakout Strategy（MT5 49272，下载 4,337）：20 根唐奇安通道突破挂止损单，通道中线做止损并跟随，多空两本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 19,068 笔，每笔净 −0.02%（t = −0.58） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 592 | MQL5 代码库 EA · Get_Rich_or_Die_Trying_GBP（MT5 18710，下载 4,315）：服务器 21 点头 5 分钟按前 18 根 1 分钟线阴阳多少逆势开仓，止损 100、40 点平仓、移动 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 62,310 笔，每笔净 −0.13%（t = −1.46） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 593 | MQL5 代码库 EA · 10 点值 EURUSD（MT5 17178，下载 4,239）：日线：前一天高低点挂突破止损单，当天有效，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,424 笔，每笔净 +0.20%（t = 1.17） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 594 | MQL5 代码库 EA · FitFul 13（MT4 7681，下载 4,224）：上周周线枢轴各级，H1/M15 穿越级别后开仓，止损止盈在相邻级别，阶梯移动止损和定时平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,027 笔，每笔净 −0.09%（t = −1.47） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 595 | MQL5 代码库 EA · Expert_RSI_Stochastic_MA（MT5 18671，下载 4,215）：SMA150 方向 + RSI3/Stoch 超买超卖回调开仓，亏损 30 点按 Stoch 平、盈利后移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,502 笔，每笔净 +0.06%（t = 0.73） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 596 | MQL5 代码库 EA · e-TurboFx（MT5 1105，下载 4,163）：连续 3 根同色且实体递增的 K 线后逆势开仓，止损 70 止盈 120（5 位 ÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,533 笔，每笔净 −0.29%（t = −0.85） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 597 | MQL5 代码库 EA · 双均线交叉智能系统（MT5 16783，下载 4,112）：SMA5/SMA20(右移3) 加权价交叉反手，始终在场（与已测 7638 3MA 版不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 19,701 笔，每笔净 +0.06%（t = 1.29） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 598 | MQL5 代码库 EA · TTT（MT4 7597，下载 4,092）：08:00 用早盘区间 ± 半个平均日振幅做突破，按半个日振幅止盈止损，次日 08:00 平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,948 笔，每笔净 −0.08%（t = −0.88） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 599 | MQL5 代码库 EA · FX10EA（MT4 7686，下载 4,038）：LWMA/SMA、Stoch 方向、RSI、MACD 四重条件 + 美东时段过滤，止损 20 止盈 50，条件失效平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,350 笔，每笔净 −0.07%（t = −2.73） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 600 | MQL5 代码库 EA · 以布林带作为支撑和阻力线（MT5 14992，下载 3,830）：M15 布林带上下轨挂限价单逆势，回到中轨平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 315,073 笔，每笔净 −0.07%（t = −7.44） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 601 | MQL5 代码库 EA · Suffic369（MT4 7603，下载 3,748）：SMA3 穿 SMA5(高/低) 且开盘价在布林(156,1) 轨外开仓，反向信号平仓，止损 30 止盈 60 移动 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,441 笔，每笔净 −0.30%（t = −2.80） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 602 | MQL5 代码库 EA · Plan x（MT4 7619，下载 3,746）：M15 相对当天 11:00 收盘突破 25/20 点开仓，止损 25 点+保本后阶梯移动（tsl 全局变量 bug 按原意修）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,030 笔，每笔净 −0.22%（t = −2.71） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 603 | MQL5 代码库 EA · EURUSD breakout（MT5 18704，下载 3,698）：周二到周五 02 点前 6 小时区间窄（≤72 点）时，11–14 点 M15 收在区间外就顺势进场，止损 12 止盈 15 点（MT5 改写版，参数与已测 7612 不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,355 笔，每笔净 −0.11%（t = −3.42） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 604 | MQL5 代码库 EA · up3x1（MT5 1077，下载 3,691）：三条右移 6 根的 SMA(24/60/120) 交叉排列开仓，止损 10 止盈 15 移动 10（5 位 ÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 4,499 笔，每笔净 −0.11%（t = −4.74） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 605 | MQL5 代码库 EA · MACD（MT5 17773，下载 3,671）：MACD 深跌/深涨后回到零轴附近再拐头的趋势延续形态，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 90 笔，每笔净 −0.47%（t = −0.60） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 606 | MQL5 代码库 EA · TradeChannel（MT5 1049，下载 3,603）：20 根价格通道上下沿未变时按收盘相对 Pivot 进场、触沿平仓，止损在通道另一侧、移动止损 30 点（MT5 改写版，方向与已测 7756 相反）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,475 笔，每笔净 +0.08%（t = 0.79） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 607 | MQL5 代码库 EA · gpfTCPivotLimit（MT5 1054，下载 3,577）：日枢轴 S2/R2 假突破回收进场，止损 S3/R3、止盈 R2/S2（TgtProfit=4，与已测 8068 参数和移动止损不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,408 笔，每笔净 −0.05%（t = −0.28） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 608 | MQL5 代码库 EA · XIT 三条移动平均交叉（MT5 21697，下载 3,565）：SMA4/14/60 排列 + MACD 同向，止损止盈 = 1 倍 H4 ATR，SMA4/14 反穿平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 22,201 笔，每笔净 −0.05%（t = −2.37） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 609 | MQL5 代码库 EA · EA 移动平均。（MT5 20626，下载 3,539）：上一根穿越平移 EMA 开仓、穿越另一条 EMA 平仓，参考上次平仓价；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,381 笔，每笔净 −0.09%（t = −1.91） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 610 | MQL5 代码库 EA · Adjustable Moving Average EA（MT4 58250，下载 3,497）：EMA3/EMA9 差距超过 3 点翻转方向就反手，永远在场；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,562 笔，每笔净 −0.05%（t = −1.22） | [mql5_codebase_batch4_failureprove · r122](repos/mql5_codebase_batch4_failureprove/r122) |
| 611 | MQL5 代码库 EA · Wss_trader（MT4 7591，下载 3,496）：前一日轴点±20点穿越进场，止损在另一条线、止盈按昨日振幅，8–16点交易17点全平，移动止损20点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 12,976 笔，每笔净 −0.14%（t = −6.40） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 612 | MQL5 代码库 EA · ADX Trend Pullback EA（MT5 73958，下载 3,484）：ADX>25 且上升、价格刚回调到 EMA20 半个 ATR 内，按 DI 方向开仓，止损 1.5ATR 止盈 3ATR；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,548 笔，每笔净 −0.12%（t = −1.76） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 613 | MQL5 代码库 EA · 10棒之前60棒内高低点为支撑压力位。（MT4 8484，下载 3,450）：近3根回到50根高点附近+SMMA3拐头卖/（bug版）低点条件买，多单止盈50止损30移动30，空单字面上一开就平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,972 笔，每笔净 −0.16%（t = −2.74） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 614 | MQL5 代码库 EA · 基于 WPR、布林带和 ATR 指标的简单专家顾问工具（MT5 63916，下载 3,427）：WPR(32) 从超卖/超买拐头 + 开盘价在布林(58,2) 中轨±1σ 之外同向才开，止损 2.6×布林半宽、止盈 1.3×ATR64，同向只在更优价格加仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 31,357 笔，每笔净 −0.29%（t = −3.56） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 615 | MQL5 代码库 EA · ytg_Parabolic_exp（MT4 8926，下载 3,396）：每根H4开盘在SAR(0.009,0.2)挂限价单并跟随移动，止损止盈各50点，每笔成交独立持有；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,790 笔，每笔净 −0.15%（t = −1.24） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 616 | MQL5 代码库 EA · 交易系统 MACD EURUSD 1 小时（MT5 16967，下载 3,383）：MACD(5,15,3) 主线和信号线的 V 形反转且主线从 −2 点下方跳到 +2 点上方开仓，主线拐头平仓，移动止损 25；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 51 笔，每笔净 −0.01%（t = −0.03） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 617 | MQL5 代码库 EA · gpfTCPivotStop（MT5 1053，下载 3,379）：收盘穿越前一日轴点开仓，止损S3/R3止盈R3/S3；和已测mt4 8060同名但默认TgtProfit和轴点算法不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,351 笔，每笔净 −0.80%（t = −1.88） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 618 | MQL5 代码库 EA · Alligator Simple v1.0（MT5 22778，下载 3,366）：鳄鱼三线多头/空头排列开仓，止损止盈各 100 点，新 K 线开盘时移动 5/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,757 笔，每笔净 +0.19%（t = 1.54） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 619 | MQL5 代码库 EA · MA2CCI（MT5 1048，下载 3,356）：SMA4/SMA8 交叉且 CCI(4) 同根穿 0 开仓，止损 ATR4，均线反向交叉平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 6,038 笔，每笔净 −0.14%（t = −4.50） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 620 | MQL5 代码库 EA · Eugene（MT5 1136，下载 3,335）：内包线形态 + 突破上一根高低点，逐分钟判断，信号平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 99,228 笔，每笔净 −0.16%（t = −16.56） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 621 | MQL5 代码库 EA · Moving Average x Relative Strength Indicator EA（MT5 60730，下载 3,321）：上一根 RSI14<30 时价格升过 SMA14 买、RSI>70 时跌破 SMA14 卖，止损 100 止盈 300；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 441 笔，每笔净 −1.72%（t = −1.88） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 622 | MQL5 代码库 EA · gpfTCPivotLimit（MT4 8164，下载 3,302）：前一日轴点 R1/S1 假突破收回时反向开仓，止损 R2/S2、止盈 S1/R1，H1 开盘移动止损 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,597 笔，每笔净 −0.18%（t = −2.26） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 623 | MQL5 代码库 EA · Bruno（MT5 22933，下载 3,275）：四个指标子信号投票，任一方向有信号就开新单并平反向单；手数放大忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 303,352 笔，每笔净 −0.07%（t = −1.70） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 624 | MQL5 代码库 EA · Simple FX（MT5 16877，下载 3,256）：EMA50/200(中价)两根同向定趋势、与上次开仓方向相反才开，反向趋势平，止损30止盈50；和mt4 7653同策略但默认参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,998 笔，每笔净 +0.02%（t = 0.18） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 625 | MQL5 代码库 EA · Candle（MT5 17988，下载 3,246）：上一根阳线做多阴线做空、反向即反手，止盈 50、移动止损 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 193,323 笔，每笔净 −0.14%（t = −34.52） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 626 | MQL5 代码库 EA · up3x1_Krohabor_D（MT5 1079，下载 3,241）：三条右移 6 根的 SMA(24/60/120) 顺势金叉/死叉开仓，止损 110、止盈 5、移动 10（5 位 ÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,024 笔，每笔净 −0.09%（t = −1.26） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 627 | MQL5 代码库 EA · MeanReversionTrendEA（MT5 57020，下载 3,222）：SMA20/50 交叉（字面是反向）或偏离 SMA50 超 2 倍 ATR 的均值回归，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 2,603 笔，每笔净 −1.43%（t = −4.73） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 628 | MQL5 代码库 EA · TrendCapture（MT5 1075，下载 3,189）：收盘在SAR上/下且ADX<20开仓，赚了同向亏了换向，止损180止盈50保本5；和mt4 8146同名但止损止盈对调；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,263 笔，每笔净 −0.17%（t = −3.52） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 629 | MQL5 代码库 EA · Kloss（MT5 1161，下载 3,166）：CCI10、Stoch(5,3,3) 超买超卖加价格与典型价比较，反向信号反手，止损止盈各 55 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,205 笔，每笔净 −0.11%（t = −0.53） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 630 | MQL5 代码库 EA · Fractured Fractals（MT5 20127，下载 3,157）：上分形抬高时在最新上分形挂买入止损（下分形对称），止损放在对侧分形并逐根跟随分形移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,118 笔，每笔净 +0.01%（t = 0.23） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 631 | MQL5 代码库 EA · 昨天今天（MT5 23155，下载 3,133）：价格突破昨日高/低点就顺势进场，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,744 笔，每笔净 −0.02%（t = −0.21） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 632 | MQL5 代码库 EA · GO（MT5 1106，下载 3,117）：EMA174(收)与EMA174(开)之差的符号，一直在市反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,696 笔，每笔净 +0.09%（t = 0.87） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 633 | MQL5 代码库 EA · Alligator（MT5 19172，下载 3,070）：鳄鱼三线排列开仓，止损 45 止盈 145，新 K 线开盘保本和移动止损（字面含快照 bug）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,093 笔，每笔净 +0.04%（t = 0.25） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 634 | MQL5 代码库 EA · EMA（MT5 17741，下载 3,043）：EMA5/10(中价)交叉后等拉开2点+3点回撤开仓，虚拟止盈5止损20；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 17,680 笔，每笔净 −0.11%（t = −11.09） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 635 | MQL5 代码库 EA · YY_Cross_2_Ma（MT5 48961，下载 3,016）：SMA72/150 交叉开仓，每次交叉都开，只有止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,614 笔，每笔净 −0.91%（t = −2.18） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 636 | MQL5 代码库 EA · DojiTrader（MT5 19603，下载 3,009）：前2–3根十字星被最近收盘突破则顺势开仓（8–17点），止损止盈各50，持空遇买反手；和mt4 7667参数逻辑不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,444 笔，每笔净 −0.25%（t = −2.13） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 637 | MQL5 代码库 EA · 简单 MACD（MT5 17425，下载 2,987）：MACD 主线方向：上升开多平空、下降开空平多，每根都加开；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 351,394 笔，每笔净 −0.15%（t = −8.83） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 638 | MQL5 代码库 EA · 简单的三内图案_EA（MT5 49448，下载 2,947）：三内升/三内降形态开仓，空仓即可再进，止损止盈各50点（第三根开盘条件放宽成≤）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,081 笔，每笔净 −0.18%（t = −1.44） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 639 | MQL5 代码库 EA · 突破（MT5 21457，下载 2,927）：前一天高低 ±25 点挂突破止损单，止损止盈 50、移动 5/5，成交后重挂；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 12,273 笔，每笔净 −0.18%（t = −4.30） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 640 | MQL5 代码库 EA · Smatf（MT5 1162，下载 2,915）：M15/H1/H4三个周期5条SMA方向+AC打分，三周期一致开仓、反向平仓，止损止盈各55；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,596 笔，每笔净 +0.01%（t = 0.15） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 641 | MQL5 代码库 EA · 夺宝奇兵均值回复 EA（MT5 58135，下载 2,901）：当前根创 200 根新低买/新高卖，止盈 200 根区间中点、止损对称；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,534 笔，每笔净 −0.76%（t = −2.61） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 642 | MQL5 代码库 EA · OHLC 随机振荡（MT5 22274，下载 2,895）：H12 随机指标(5,3,3) 在 30 以下金叉买、70 以上死叉卖，反向信号平仓反手，移动止损 5 点，空仓有信号就立即重开；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 9,956 笔，每笔净 −0.39%（t = −4.15） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 643 | MQL5 代码库 EA · RSI trader v0.15（MT5 17833，下载 2,889）：均线和 RSI 均线同向开仓、方向矛盾时平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,130 笔，每笔净 −0.01%（t = −0.13） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 644 | MQL5 代码库 EA · 按照时间挂单 2（MT5 21939，下载 2,880）：服务器 11 点在价格 ±10 点挂双向止损单，止损 35 止盈 85 移动 5/5，23 点全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 21,015 笔，每笔净 −0.17%（t = −10.92） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 645 | MQL5 代码库 EA · Open Close（MT5 23090，下载 2,876）：上一根开盘高于前一根而收盘低于前一根买（反之卖），开收都同向走就平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 61,344 笔，每笔净 −0.15%（t = −10.40） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 646 | MQL5 代码库 EA · VR Breakdown level - 基于突破前期高点或低点的交易策略（MT5 69545，下载 2,834）：碰到上一根最高买、碰到上一根最低卖，止损 20 止盈 40，多单并存；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 325,033 笔，每笔净 −0.13%（t = −9.48） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 647 | MQL5 代码库 EA · 大师观念（MT5 16995，下载 2,818）：Stoch(100) 信号线 <3 且 WPR(100) < −99.9 买、>97 且 > −0.1 卖，反向信号平仓，止损 15 止盈 45；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 48 笔，每笔净 +0.80%（t = 1.28） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 648 | MQL5 代码库 EA · 2MA_4Level（MT5 17239，下载 2,811）：SMMA50/130(中价)交叉或穿越慢线±25/±50点平行线开仓，止盈55止损260；和mt4 8783参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,094 笔，每笔净 +0.40%（t = 0.89） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 649 | MQL5 代码库 EA · OHLCMTF Scalper EA - Multi-Timeframe Price Action（MT5 70796，下载 2,782）：H1/H4 和 M5/H1 两套：上一根创新高且高过大周期上一根最高，在该根最低挂买入限价，止损 1% 止盈 2%；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 850,488 笔，每笔净 −0.08%（t = −20.59） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 650 | MQL5 代码库 EA · 根据时间挂单（MT5 19070，下载 2,772）：服务器 9 点在价格 ±20 点挂双向止损单（止损 20），次日 2 点全部平仓删单；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 15,506 笔，每笔净 −0.14%（t = −4.19） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 651 | MQL5 代码库 EA · MARE5.1（MT5 17428，下载 2,730）：M1→M5：SMA14/79 右移 4 的交叉加上一根阴阳线，服务器 2–3 点开仓，止损 55 止盈 35；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,449 笔，每笔净 −0.17%（t = −1.35） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 652 | MQL5 代码库 EA · AIS2 交易机器人（MT5 20779，下载 2,721）：上一根 M15 收在中点上方且突破其最高价买入（下方对称卖），止损止盈按振幅倍数；移动止损代码执行不到；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 58,361 笔，每笔净 −0.16%（t = −12.39） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 653 | MQL5 代码库 EA · EXSR（MT5 60413，下载 2,701）：倒数第二根RSI极值+破布林带+反转K线逆势开仓，止损15止盈30（合成数据上字面0笔）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 390 笔，每笔净 −0.47%（t = −1.67） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 654 | MQL5 代码库 EA · Bollinger Bands N positions v2（MT5 20353，下载 2,684）：新 K 线开盘价突破布林(20,2) 上轨买、跌破下轨卖并平反向单，最多 2 单，止损 30 止盈 60，开盘移动止损 5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,758 笔，每笔净 −0.11%（t = −3.77） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 655 | MQL5 代码库 EA · JS-Chaos（MT5 19378，下载 2,671）：AO+鳄鱼线定方向、在最近分形挂止损单，止损唇线止盈1.618倍，移动到SMMA21，唇线越过前开盘价平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,550 笔，每笔净 −0.03%（t = −0.87） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 656 | MQL5 代码库 EA · TimeEA（MT5 19916，下载 2,670）：服务器 01:00 买入、00:00 平仓的定时单；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,653 笔，每笔净 +0.05%（t = 0.63） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 657 | MQL5 代码库 EA · Fibo iSAR（MT5 16851，下载 2,654）：双 SAR 定方向，在摆动区间 50% 回撤挂限价单、止损区间外 30 点、止盈 161% 扩展，挂单 3 分钟重挂，移动止损 10；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 25,616 笔，每笔净 −0.07%（t = −3.85） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 658 | MQL5 代码库 EA · Multi Stochastic（MT5 19119，下载 2,653）：多品种但各品种独立，单品种测 Stoch(5,3,3) 超买超卖区交叉，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,919 笔，每笔净 −0.15%（t = −4.31） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 659 | MQL5 代码库 EA · VR Rsi Robot - 多时间框架交易策略（MT5 70465，下载 2,617）：H1 RSI(12) 和 D1 RSI(18) 同时上升（≥20）买、同时下降（≤80）卖，信号反手，一直在市；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,613 笔，每笔净 −0.08%（t = −0.61） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 660 | MQL5 代码库 EA · N Candles v2（MT5 18219，下载 2,591）：连续3根同色顺势开仓（每个信号都开），止损止盈各50，每根开盘10点移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 76,468 笔，每笔净 −0.18%（t = −12.79） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 661 | MQL5 代码库 EA · GoldLondonBreakout（MT5 75586，下载 2,552）：亚洲区间（日ATR过滤）外0.15ATR挂OCO突破单，止损1.2ATR止盈1.8R，11点撤单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,460 笔，每笔净 −0.07%（t = −1.70） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 662 | MQL5 代码库 EA · BreakdownLevelDay（MT5 17058，下载 2,526）：服务器 07:32 在当天高低 ±6 点挂双向突破单（一张成交删另一张），止损 120 止盈 90；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,622 笔，每笔净 −0.15%（t = −1.23） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 663 | MQL5 代码库 EA · Small_Inside_Bar_Strategy（MT5 20497，下载 2,514）：小内包线形态，同向每个信号都开、反向信号平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,996 笔，每笔净 −1.15%（t = −2.69） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 664 | MQL5 代码库 EA · 在有效RSI上交易（MT5 17849，下载 2,506）：RSI(28) 连续 7 根 ≥55 卖、≤45 买（逆势），止损 21，空单跟上一根收盘移动止损，止损后条件仍在立即重开；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,040 笔，每笔净 +0.34%（t = 1.05） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 665 | MQL5 代码库 EA · Robot_MACD（MT5 17359，下载 2,502）：MACD 零轴下方金叉买、上方死叉卖，反向交叉平仓，大止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,392 笔，每笔净 −0.15%（t = −3.75） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 666 | MQL5 代码库 EA · Intersection 2 iMA（MT5 18576，下载 2,494）：EMA4/18隔两根交叉（字面方向：下穿买、上穿卖），反向信号只平不开，可叠加，20点移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 34,324 笔，每笔净 −0.16%（t = −10.52） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 667 | MQL5 代码库 EA · Autotrader Momentum（MT5 22409，下载 2,486）：开盘价高于 15 根前收盘就平空并加开一张多单（反之），止损止盈 50、移动 5/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 350,977 笔，每笔净 −0.09%（t = −8.82） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 668 | MQL5 代码库 EA · ADX &amp; MA（MT5 17506，下载 2,483）：收盘穿越 SMMA15 且 ADX>16 开仓，收盘回到均线另一侧平仓，每根开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 39,849 笔，每笔净 −0.11%（t = −5.08） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 669 | MQL5 代码库 EA · Indices Testing（MT5 48139，下载 2,474）：每天服务器01:30买入、23:30平仓，只做多无止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,647 笔，每笔净 +0.04%（t = 0.47） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 670 | MQL5 代码库 EA · 移动均线交易系统（MT5 17400，下载 2,412）：SMA(中价)5>20>40 且 SMA40 刚上穿 SMA60 买（镜像卖），每个信号都开，SMA40/60 反向平仓，止损止盈 50、开盘移动止损 11；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,135 笔，每笔净 +0.10%（t = 0.66） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 671 | MQL5 代码库 EA · Forex Profit(外汇交易利润)（MT5 17210，下载 2,405）：EMA10 穿越 EMA50 + EMA25 + SAR 确认，小止损止盈，EMA10 拐头且有浮盈平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,798 笔，每笔净 −0.11%（t = −11.34） | [mql5_codebase_batch5_failureprove · r123](repos/mql5_codebase_batch5_failureprove/r123) |
| 672 | MQL5 代码库 EA · RSI Expert Advisor - Automated Trading Tool Based on RSI（MT5 59303，下载 2,399）：RSI14上穿20买、下穿80卖，反向信号平仓反手，默认无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 669 笔，每笔净 −5.79%（t = −2.60） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 673 | MQL5 代码库 EA · AO 闪电（MT5 20672，下载 2,383）：AO下降平空加多、上升平多加空（逆势），每根加一张最多10张，反向信号全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 317,530 笔，每笔净 −0.12%（t = −9.14） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 674 | MQL5 代码库 EA · Dominance EA（MT5 71195，下载 2,365）：每个新服务器日按昨天24根H1阳阴线个数+最后一根相对SMA14定方向开一单，止损昨日末根高低点±2.5ATR、止盈2倍止损距离；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,200 笔，每笔净 +0.36%（t = 1.97） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 675 | MQL5 代码库 EA · 根据时间建仓和平仓，版本2（MT5 16885，下载 2,364）：服务器05:00按EMA50/200(中价)方向开仓，止损30止盈50点，21:01平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,598 笔，每笔净 −0.06%（t = −1.50） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 676 | MQL5 代码库 EA · 分形最小距离（MT5 18326，下载 2,359）：shift3 分形：上分形平多、与上次下分形距离≥15点则开空（可叠加），下分形对称，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 86,901 笔，每笔净 −0.16%（t = −12.96） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 677 | MQL5 代码库 EA · 10pipsOnceADayOppositeLastNHourTrend（MT5 17474，下载 2,355）：服务器7点按过去30小时反方向开一单，止损50止盈10点、21小时强平；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,641 笔，每笔净 −0.15%（t = −4.83） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 678 | MQL5 代码库 EA · Expotest（MT5 20676，下载 2,355）：SAR(0.02,0.2) 在价下买、价上卖，空仓随时进，止损15止盈20点（5位÷10），马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 78,105 笔，每笔净 −0.14%（t = −13.28） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 679 | MQL5 代码库 EA · Aeron JJN Scalper EA（MT5 20195，下载 2,350）：阳线+前一根大阴线→在前一根开盘挂买入止损10分钟有效，止损止盈各ATR8，开盘阶梯移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 2,160 笔，每笔净 −0.17%（t = −4.30） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 680 | MQL5 代码库 EA · ichimok2005（MT5 19563，下载 2,333）：云内阳线买/阴线卖并平反向单，每信号一单，止损30止盈60点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,315 笔，每笔净 −0.03%（t = −0.45） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 681 | MQL5 代码库 EA · EMA_WMA（MT5 17056，下载 2,324）：EMA28(开)/LWMA8(开) 交叉反手，止损止盈各50点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,556 笔，每笔净 −0.05%（t = −1.57） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 682 | MQL5 代码库 EA · ADX 系统System（MT5 17030，下载 2,310）：ADX上升且+DI/−DI穿过ADX开仓、反向形态平仓，止损100止盈15移动20；和mt4 8830同逻辑但默认参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,428 笔，每笔净 −0.12%（t = −3.78） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 683 | MQL5 代码库 EA · Tuyul GAP（MT5 60347，下载 2,287）：周五23点在前11根H1高低点挂双向止损单，周一删，买单止损6点，盈利5美元（按5点）平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,330 笔，每笔净 −0.21%（t = −1.46） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 684 | MQL5 代码库 EA · MostasHaR15 Pivot（MT5 21394，下载 2,228）：前日轴点分区+ADX/EMA/OsMA过滤，止盈到区边、止损20移动5+5；和mt4 7817同策略但移动止损和取值shift不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 48,598 笔，每笔净 −0.14%（t = −19.29） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 685 | MQL5 代码库 EA · RobotPowerM5 meta4V12（MT5 16741，下载 2,210）：Bulls+Bears(5) 正负方向，空仓即开，M5，止损10.5止盈15点，1点PROphet式移动（参数和MT4 9348不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 6,883,769 笔，每笔净 −0.13%（t = −844.57） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 686 | MQL5 代码库 EA · 55 MA（MT5 21743，下载 2,196）：8–20点每根开盘按EMA55(中价)当前根与上一根之差开多/否则开空，每根一张，止损30止盈50点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 190,267 笔，每笔净 −0.11%（t = −1.64） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 687 | MQL5 代码库 EA · Rabbit3（MT5 17511，下载 2,191）：WPR62两根同在超买/超卖+CCI15超±80反向开，最多2张，止损45止盈110；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,311 笔，每笔净 −0.89%（t = −3.11） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 688 | MQL5 代码库 EA · N Candles v4（MT5 18609，下载 2,190）：连续3根同色顺势开仓，每方向最多2笔，止损止盈50，K线开盘移动10点步长4；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 57,051 笔，每笔净 −0.18%（t = −12.84） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 689 | MQL5 代码库 EA · VR Breakdown level - 基于突破前期高点或低点的交易策略（MT4 69562，下载 2,188）：前一根高低点突破即市价进场，每根每方向一次，止损20止盈40点（5位÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 325,012 笔，每笔净 −0.13%（t = −9.47） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 690 | MQL5 代码库 EA · Simple EMA Cross EA with SL/TP and Magic Number（MT5 74135，下载 2,188）：EMA9/21交叉，空仓才开，止损30止盈60点（5位点÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,874 笔，每笔净 −0.12%（t = −1.21） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 691 | MQL5 代码库 EA · Get trend（MT5 17562，下载 2,187）：M15/H1 双SMMA位置+M15随机指标超卖金叉/超买死叉，止损90止盈540，开盘移动20点（参数和MT4 8031不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,774 笔，每笔净 −0.40%（t = −1.68） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 692 | MQL5 代码库 EA · 开仓时间 2（MT5 20087，下载 2,186）：周四09:30–14:00、14:30–19:00两段空仓就买，各自止损止盈，19:50/23:20平，移动30点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,828 笔，每笔净 −0.21%（t = −3.85） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 693 | MQL5 代码库 EA · N Candles v6（MT5 20000，下载 2,159）：3根同向K线顺势开（每方向最多2张），出现杂色K线全平，止损止盈50，开盘阶梯移动10点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 63,202 笔，每笔净 −0.18%（t = −23.01） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 694 | MQL5 代码库 EA · 十字星箭头（MT5 20585，下载 2,146）：十字星后收盘突破其高/低点顺势开仓，可叠加，止损30止盈90，K线开盘移动15/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 23,134 笔，每笔净 −0.20%（t = −5.70） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 695 | MQL5 代码库 EA · FT BillWillams 交易者（MT5 17113，下载 2,138）：鳄鱼线(SMA)+分形突破，止损止盈50点，收盘穿颚线平，唇/齿线移动止损；MT5版与已测MT4 8465的斜率均线和持仓遍历顺序不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 18,490 笔，每笔净 −0.12%（t = −4.06） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 696 | MQL5 代码库 EA · VR Rsi Robot - 多时间框架交易策略（MT4 70467，下载 2,120）：（bug版）只用H1 RSI12：上升且≥20翻多、下降且≤80翻空，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 182,676 笔，每笔净 −0.14%（t = −31.56） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 697 | MQL5 代码库 EA · 吸收 (Absorption)（MT5 20565，下载 2,120）：外包线且为10根最低→两边挂止损单OCO，8小时有效，止损在另一端，止盈10点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 21,134 笔，每笔净 −0.14%（t = −6.03） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 698 | MQL5 代码库 EA · 前根蜡烛突破（MT5 20879，下载 2,118）：突破上一根H4高低点±10点且SMA10(移3)/SMA30同向开仓，每H4每方向一次，止损50止盈150移动15/5；按金额全平省略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 17,858 笔，每笔净 −0.19%（t = −4.15） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 699 | MQL5 代码库 EA · EveningStar（MT5 18507，下载 2,075）：黄昏之星三根K线形态卖出，止损50止盈150点；加密货币无跳空，按InpGap=false测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,301 笔，每笔净 −0.44%（t = −1.62） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 700 | MQL5 代码库 EA · 执行者蜡烛（MT5 20824，下载 2,073）：默认关掉主周期趋势后只剩5个看涨形态买、2个星形看跌形态卖，空仓随时进，止损止盈50移动15/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,393 笔，每笔净 −0.11%（t = −1.43） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 701 | MQL5 代码库 EA · e-Skoch 挂单（MT5 19207，下载 2,059）：日线和H1高点都下降时在上一根高点+70点挂买入止损，止损10止盈60；卖侧源码bug永不触发；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 2,390 笔，每笔净 −0.20%（t = −3.92） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 702 | MQL5 代码库 EA · N-_Candles_v7（MT5 20500，下载 2,038）：3根同向K线顺势开（每方向≤2单），黑羊K线全平、合计浮盈30点全平，止损止盈50点+开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 66,336 笔，每笔净 −0.18%（t = −23.53） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 703 | MQL5 代码库 EA · AO 执行者（MT5 22613，下载 2,028）：AO 在零下谷底拐头买/零上顶部拐头卖（离零≥10点），AO反号平仓，止损止盈50，逐tick移动5点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 15,888 笔，每笔净 −0.17%（t = −5.98） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 704 | MQL5 代码库 EA · 日线级突破点（MT5 19498，下载 2,014）：前一日开盘+20点被阳线实体穿过→反向开空（阴线对称开多），止盈30无止损移动2/2，同向叠加；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 13,162 笔，每笔净 −0.19%（t = −5.83） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 705 | MQL5 代码库 EA · Nextbar（MT5 21774，下载 1,998）：两根收盘差>15点顺势开仓，止损30止盈50移动1/5，持有2根平；和mt4 7872只是同名、规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 19,017 笔，每笔净 −0.07%（t = −5.19） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 706 | MQL5 代码库 EA · NUp1Down（MT5 17794，下载 1,996）：3根走高阳线后1根阴线卖；源码移动止损把止盈清零并立即把止损拉到价格+10点，10点移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 21,321 笔，每笔净 −0.16%（t = −10.65） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 707 | MQL5 代码库 EA · 打孔机(The Puncher)（MT5 17194，下载 1,994）：随机指标(100,收盘)信号线和RSI14同时<30买/>70卖，反向信号平仓，补满3张，止损20止盈50移动10（和MT4 8216不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 34,806 笔，每笔净 −0.25%（t = −7.42） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 708 | MQL5 代码库 EA · 三个周期的随机振荡（MT5 16987，下载 1,985）：M5/M15/M30三周期随机指标同向+M5交叉入场，只做与上一笔相反方向，止损10止盈30点，M5随机反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 110,479 笔，每笔净 −0.14%（t = −57.80） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 709 | MQL5 代码库 EA · Secwenta（MT5 22977，下载 1,975）：默认只做多：连续2根阳线买，出现阴线平，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 45,890 笔，每笔净 −0.15%（t = −15.32） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 710 | MQL5 代码库 EA · 价格回滚（MT5 17066，下载 1,974）：周五0点按24根涨跌反向开仓，止损止盈50移动5/5，22:46平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,043 笔，每笔净 −0.32%（t = −3.19） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 711 | MQL5 代码库 EA · TST（MT5 20721，下载 1,972）：本根开盘价下方且从本根高点回落15点买、上方且从低点反弹15点卖，每根一单，止损30止盈90，台阶移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 82,640 笔，每笔净 −0.13%（t = −10.72） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 712 | MQL5 代码库 EA · Nevalyashka3_1（MT5 17774，下载 1,950）：一直在场：权益创新高则同向、否则反手，止损70止盈94，浮盈25后70点阶梯移动（和MT4 14181不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,371 笔，每笔净 −0.24%（t = −1.54） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 713 | MQL5 代码库 EA · MoneyRain（MT5 17564，下载 1,942）：DeMarker(31)>0.5买否则卖，止盈5止损20点，马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 126,572 笔，每笔净 −0.12%（t = −24.33） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 714 | MQL5 代码库 EA · ChannelEA1（MT5 20346，下载 1,934）：11点在1–10点区间低点挂买限、高点挂卖限，止盈对侧，无止损，次日1点全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,222 笔，每笔净 −0.12%（t = −3.70） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 715 | MQL5 代码库 EA · GBP9AM（MT5 21595，下载 1,927）：服务器10点在现价+18/−22点挂止损单OCO，止损止盈相对挂单时现价，18点全平；与已测MT4 7687止损止盈算法不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 10,575 笔，每笔净 −0.18%（t = −7.31） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 716 | MQL5 代码库 EA · Universal Breakout Study（MT5 73711，下载 1,925）：服务器02:00前48根H1箱体上下挂止损单OCO，止损0.61/止盈1.0箱高，移动12点，70分钟后不亏即平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,762 笔，每笔净 −0.08%（t = −1.64） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 717 | MQL5 代码库 EA · 大狗(BIG DOG)（MT5 17250，下载 1,924）：14–16点区间<50点时17–24点在区间两端挂止损单，止损对侧、止盈50点，换日删单；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,265 笔，每笔净 +0.08%（t = 0.88） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 718 | MQL5 代码库 EA · 缺口（MT5 21617，下载 1,894）：字面（非序列数组）：上一根开盘比当前开盘低/高超过1点则买/卖，每信号开一张，止损止盈50，移动5点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 306,229 笔，每笔净 −0.15%（t = −18.08） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 719 | MQL5 代码库 EA · 摩斯代码（MT5 18066，下载 1,882）：默认掩码"0"+买：刚收盘K线不是阳线就买一笔（可叠加），止损止盈50；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 174,349 笔，每笔净 −0.08%（t = −0.66） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 720 | MQL5 代码库 EA · Steve Cartwright Trader Camel CCI MACD（MT5 17841，下载 1,880）：CCI30+MACD+EMA高低价骆驼通道顺势入场，止盈40点无止损，MACD/CCI反向平仓，平仓后冷却1小时；参数与已测7606不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 24,507 笔，每笔净 −0.06%（t = −2.55） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 721 | MQL5 代码库 EA · OHLC 检查（MT5 21653，下载 1,874）：上一根收阳买/收阴卖，空仓才开，有仓时反向信号只平，止损50止盈100；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 123,048 笔，每笔净 −0.15%（t = −27.38） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 722 | MQL5 代码库 EA · 蜡烛阴影 v1（MT5 21147，下载 1,873）：每根H1前7分钟内无上影且跌15点→逆势买（反之卖），止损止盈50移动15/5，第3根起不亏即平、第5根强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 934 笔，每笔净 −0.16%（t = −1.58） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 723 | MQL5 代码库 EA · 21hour（MT5 17279，下载 1,866）：服务器8点和22点在现价±5点挂止损单OCO，止盈40点无止损，21/23点全平；与已测MT4 8610参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 26,132 笔，每笔净 −0.12%（t = −4.77） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 724 | MQL5 代码库 EA · ChannelEA2（MT5 20495，下载 1,850）：01–10点10根H1通道上下沿挂止损单、止损在另一沿，次日01点全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,220 笔，每笔净 −0.10%（t = −3.24） | [mql5_codebase_batch6_failureprove · r124](repos/mql5_codebase_batch6_failureprove/r124) |
| 725 | MQL5 代码库 EA · Eugene（MT5 17544，下载 1,810）：Eugene MT5 移植（open/close 错写，和 7873 规则不同），形态信号反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 80,945 笔，每笔净 −0.14%（t = −14.53） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 726 | MQL5 代码库 EA · 模糊逻辑（MT5 17502，下载 1,773）：Gator/WPR/AC/DeMarker 模糊打分，<0.25 买 >0.75 卖，止损60止盈20；照字面几个 bug 使它永远只买；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,856 笔，每笔净 +0.03%（t = 0.46） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 727 | MQL5 代码库 EA · MACDCCI（MT5 17115，下载 1,760）：CCI+MACD 状态机反手；MACD×86000 换成点数；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,633 笔，每笔净 −0.80%（t = −2.25） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 728 | MQL5 代码库 EA · 趋势 RDS（MT5 20194，下载 1,758）：09–11 点每根新K线按最近3根低点抬高/高点降低开仓并平反向单，止损30止盈65；和mt4 8322同名但规则参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 24,883 笔，每笔净 −0.07%（t = −1.27） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 729 | MQL5 代码库 EA · escape（MT5 17009，下载 1,755）：M5 收盘相对 SMA4/5(开盘) 开仓，固定止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 51,368 笔，每笔净 −0.10%（t = −7.37） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 730 | MQL5 代码库 EA · 投资系统 4.5（MT5 19968，下载 1,740）：H4 开盘空仓时按上一根H4阴阳开仓，止损240止盈40（H4点），马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,442 笔，每笔净 +0.40%（t = 1.39） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 731 | MQL5 代码库 EA · Exp_RSI（MT5 16855，下载 1,738）：H4 RSI 穿 40/60 反手，止损止盈 100/200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,869 笔，每笔净 −0.30%（t = −1.32） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 732 | MQL5 代码库 EA · DayTrading（MT5 16686，下载 1,736）：SAR+动量+MACD+随机组合信号，规则清楚；和已测 mt4 8544 同名但默认参数不同（移动 25/止盈 50 vs 15/20），照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,913 笔，每笔净 −0.78%（t = −2.71） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 733 | MQL5 代码库 EA · Bull vs Medved（MT5 17348，下载 1,725）：H4 蜡烛形态挂限价单（和 8490 参数/写法不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 302 笔，每笔净 −0.81%（t = −1.83） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 734 | MQL5 代码库 EA · Anubis（MT5 19095，下载 1,719）：H4 CCI超买超卖+M15 MACD交叉开仓，止损100、止盈2.9倍H4标准差、65点保本、信号平多；和mt4 7643细节不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,535 笔，每笔净 −0.61%（t = −2.98） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 735 | MQL5 代码库 EA · 简单待处理订单时间（MT5 47664，下载 1,697）：每天15点现价±10点挂双向止损单、止损20点，16点全平全撤；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 7,838 笔，每笔净 −0.19%（t = −8.21） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 736 | MQL5 代码库 EA · Rollback 系统（MT5 22142，下载 1,686）：每天服务器 0 点看过去 24 根的涨跌幅和回撤开仓，止损止盈固定，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,918 笔，每笔净 −0.27%（t = −1.45） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 737 | MQL5 代码库 EA · VLT_TRADER（MT5 18455，下载 1,666）：波动收缩后挂突破止损单（和 8006 规则不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 33,985 笔，每笔净 −0.17%（t = −21.98） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 738 | MQL5 代码库 EA · Aegis Quantum Lite（MT5 75002，下载 1,663）：已收盘 EMA9/21 方向 + RSI14 过滤（买>48 卖<52），新 K 线开盘空仓才开，止损止盈各50点（500÷10）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,525 笔，每笔净 +0.11%（t = 0.77） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 739 | MQL5 代码库 EA · BARS Alligator（MT5 22384，下载 1,657）：Alligator 嘴唇穿下颚开仓、穿牙齿且不亏平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,722 笔，每笔净 −0.24%（t = −3.15） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 740 | MQL5 代码库 EA · BHS 系统（MT5 20132，下载 1,654）：开盘价相对 AMA(15,2,30) 在上/下方 → 在上/下一个50点整数位挂止损单，1 小时过期，止损30，开盘移动10/1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 2,096 笔，每笔净 −0.50%（t = −4.31） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 741 | MQL5 代码库 EA · Diff_TF_MA_EA（MT5 19906，下载 1,648）：H4 SMA10 与 H1 SMA40 交叉反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,676 笔，每笔净 +0.12%（t = 1.07） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 742 | MQL5 代码库 EA · Billy 交易系统（MT5 19467，下载 1,641）：H1 连续 4 根高点和开盘价走低 + M5/M6 随机指标金叉 → 买，止盈 32 点，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,834 笔，每笔净 +0.11%（t = 0.30） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 743 | MQL5 代码库 EA · 布林带的 N 个仓位（MT5 18311，下载 1,631）：布林带开盘价出轨开仓（照字面平同向旧单）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,716 笔，每笔净 −0.15%（t = −4.60） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 744 | MQL5 代码库 EA · UmnickTrader（MT5 17561，下载 1,625）：按价格变动触发、亏损翻方向、止盈止损按最近 8 笔自适应，规则清楚，可以逐笔复现；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 715 笔，每笔净 −0.07%（t = −0.13） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 745 | MQL5 代码库 EA · Daydream（MT5 22021，下载 1,622）：跌破/涨破前25根通道就逆向开仓（每根最多一笔、可叠加），虚拟止盈50点；和已测 mt4 7664 止盈与持仓规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 45,926 笔，每笔净 −0.28%（t = −1.56） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 746 | MQL5 代码库 EA · Nevalyashka（MT5 18841，下载 1,613）：每次平仓后反方向再开，止损止盈 50 点（和 14181/17774 不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,620 笔，每笔净 −0.26%（t = −3.20） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 747 | MQL5 代码库 EA · E-Skoch-Open（MT5 17475，下载 1,601）：三根收盘价形态开仓，多空各一笔，止损止盈固定；亏损后手数 ×1.6 忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,796 笔，每笔净 −0.09%（t = −0.27） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 748 | MQL5 代码库 EA · 20 Pips Opposite Last N Hour Trend（MT5 19500，下载 1,547）：照字面：23 小时涨跌顺势开仓，止盈 20 点、隔日平；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,764 笔，每笔净 −0.12%（t = −3.75） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 749 | MQL5 代码库 EA · MA2CCI（MT5 17510，下载 1,544）：EMA10/37 交叉且 CCI39 过零开仓、止损max(ATR3,15点)、反向交叉平；和已测 MA2CCI 各版本参数指标不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,997 笔，每笔净 +0.23%（t = 1.34） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 750 | MQL5 代码库 EA · OpenTicks（MT5 16787，下载 1,540）：4 根最高/开盘逐根上升开仓（和 8578 规则不同），止损 30、半仓平 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,380 笔，每笔净 −0.07%（t = −1.41） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 751 | MQL5 代码库 EA · 改编版移动平均线（MT5 20847，下载 1,539）：标准移动平均 EA 加了止损止盈（105/285），和已测的标准版 mt4 7927 / mt5 1921 规则不同，照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 27,922 笔，每笔净 −0.11%（t = −8.43） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 752 | MQL5 代码库 EA · Stoch（MT5 16983，下载 1,533）：Camarilla H4/L4 日内限价单，止损 7 止盈 57（和 9562 参数不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 10,904 笔，每笔净 −0.10%（t = −4.68） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 753 | MQL5 代码库 EA · TDSGlobal（MT5 17423，下载 1,533）：D1 MACD(12,23)方向+WPR过滤在昨日高/低挂止损单，每小时移动止损10点；和mt4 9532参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 940 笔，每笔净 +0.08%（t = 0.72） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 754 | MQL5 代码库 EA · Ketty（MT5 22098，下载 1,529）：每天早盘 2 根 H1 作通道，价格反向突破后在通道另一侧挂止损单，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 264 笔，每笔净 −0.72%（t = −1.51） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 755 | MQL5 代码库 EA · 夜间横盘交易（MT5 20815，下载 1,507）：服务器0–1点三根H1窄幅区间下1/4买、上1/4卖，止盈50，移动15/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,626 笔，每笔净 −0.13%（t = −4.29） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 756 | MQL5 代码库 EA · 痉挛 (Spasm)（MT5 20671，下载 1,505）：波动门槛的摆动反转（转向即反手）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,338 笔，每笔净 −0.05%（t = −0.33） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 757 | MQL5 代码库 EA · SimpleTrade（MT5 17274，下载 1,493）：开盘[0] 和 开盘[3] 比较决定方向，持有一根；和已测 mt4 8462 不同（MT4 平仓后同一根立刻反手，MT5 版平仓后这一根不开），照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 175,767 笔，每笔净 −0.14%（t = −41.47） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 758 | MQL5 代码库 EA · Pipso（MT5 18333，下载 1,492）：36根H1通道碰上沿开空碰下沿开多（反手），止损4倍通道宽；时段照字面只在0–9点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,378 笔，每笔净 −0.52%（t = −2.84） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 759 | MQL5 代码库 EA · Executer AC（MT5 23086，下载 1,492）：AC 指标正负区间连续升降开仓，AC 反向平仓，止损止盈各50点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 67,445 笔，每笔净 −0.16%（t = −14.11） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 760 | MQL5 代码库 EA · TREND_alexcud v_2（MT5 17038，下载 1,490）：三个周期 15 条均线方向 + 两个 AC 打分；和已测 mt4 8004 默认参数不同（MT5 版止损 20 止盈 30、OpenLevel=1），照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 24,458 笔，每笔净 −0.18%（t = −4.90） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 761 | MQL5 代码库 EA · MacdPatternTraderAll（MT5 17136，下载 1,489）：6组MACD主线过零尖点开仓，止损止盈按近期极值，浮盈>5点且越过均线整单平（源码分批平）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 46,377 笔，每笔净 −0.16%（t = −7.68） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 762 | MQL5 代码库 EA · Surefirething（MT5 20679，下载 1,486）：每根H1在上一根收±0.55振幅挂限价单、成交后撤其余挂单，止损止盈50、移动25/1、23:50全平；和mt4 7602规则参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 242,972 笔，每笔净 −0.11%（t = −9.37） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 763 | MQL5 代码库 EA · 云交易 2（MT5 21348，下载 1,486）：随机指标(5,3,3)超买超卖交叉或连续两个同向分形开仓，每天一笔，止损50、浮盈10点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 12,399 笔，每笔净 −0.20%（t = −6.19） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 764 | MQL5 代码库 EA · 后踢（MT5 23628，下载 1,486）：空仓时同时开一多一空、各自固定止损止盈，两笔都平才再开；两条腿可以精确逐笔模拟，照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,612 笔，每笔净 +0.10%（t = 0.50） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 765 | MQL5 代码库 EA · Hans123_Trader v2（MT5 20397，下载 1,471）：早盘在 80 根高低点挂突破止损单、一张成交就撤其余，带移动止损，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,262 笔，每笔净 −0.05%（t = −0.72） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 766 | MQL5 代码库 EA · TwoBarsComparison（MT5 20635，下载 1,464）：开盘价比前两根开盘价高就开多并平空（反之开空），每根都开可叠加，止损40止盈140，保本10/5，移动10/10；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 350,128 笔，每笔净 −0.15%（t = −35.33） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 767 | MQL5 代码库 EA · JK Synchro（MT5 2415，下载 1,450）：3–6点逐分钟按18根H1阴阳线多少逆势开仓（最多10笔、间隔9分钟），止损50止盈150移动15/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 81,653 笔，每笔净 −0.27%（t = −3.98） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 768 | MQL5 代码库 EA · 001 - Turnaround Tuesday（MT5 73674，下载 1,385）：周一阴阳决定周二反向开仓，ATR 止损止盈，22 点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,084 笔，每笔净 −0.17%（t = −1.42） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 769 | MQL5 代码库 EA · RideAlligator（MT5 17116，下载 1,371）：鳄鱼线唇线穿下颚线开仓，止损跟随下颚线、无止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 24,065 笔，每笔净 −0.12%（t = −4.69） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 770 | MQL5 代码库 EA · up3x1 Investor（MT5 18893，下载 1,365）：大实体 K 线顺势开仓（和 8155 门槛/写法不同），止损 50 止盈 20、移动 30；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 653 笔，每笔净 +0.05%（t = 0.18） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 771 | MQL5 代码库 EA · E-Friday（MT5 23108，下载 1,357）：和已测 mt4 7703 e-Friday 规则完全不同（MT5 版周五禁止交易、5–10 点按当前 K 线颜色反向开、止损止盈 50），照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 16,056 笔，每笔净 −0.19%（t = −5.72） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 772 | MQL5 代码库 EA · Hans123_Trader（MT5 20149，下载 1,344）：6–9点每根H1在80根高低点挂双向止损单、成交后撤其余，止损止盈50、移动10/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,297 笔，每笔净 −0.04%（t = −0.57） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 773 | MQL5 代码库 EA · MACDSimpleReshetov（MT5 19977，下载 1,316）：MACD(11,13,10) 主线和信号线同号开仓、主线变号平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,053 笔，每笔净 +0.07%（t = 0.99） | [mql5_codebase_batch7_failureprove · r125](repos/mql5_codebase_batch7_failureprove/r125) |
| 774 | MQL5 代码库 EA · 大师观念 3（MT5 17002，下载 1,285）：和已测 mt4 8458 同一策略，但 MT5 版默认 TradeAtCloseBar=false（逐 tick 都可开/平，MT4 版只在每根前 5 分钟），规则不同，照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 145 笔，每笔净 −13.32%（t = −2.89） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 775 | MQL5 代码库 EA · JK BullP AutoTrader（MT5 17185，下载 1,275）：Bulls(13) 正且下降卖（可叠2笔）、负则买，止损100止盈350，MT5式移动100/40；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,419 笔，每笔净 −2.53%（t = −3.69） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 776 | MQL5 代码库 EA · 002 - Inside Bar（MT5 73884，下载 1,207）：内包线形态，沿主K线方向挂止损单，止损0.62倍主振幅、止盈2.5倍风险，3根失效；源码没写周期按H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 526 笔，每笔净 +0.04%（t = 0.25） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 777 | MQL5 代码库 EA · MasterMind 2（MT5 16726，下载 1,196）：和已测 mt4 8215 同一策略，但 MT5 版默认参数不同（止损止盈 500、移动 50/100、保本 150，MT4 是止损 2000 无止盈无移动），且平仓逻辑有 bug，照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 47 笔，每笔净 −0.23%（t = −0.66） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 778 | MQL5 代码库 EA · OzFx（MT5 18827，下载 1,167）：Stoch>50 且 AC 由负翻正买、对称卖，反向条件平；5笔分批按整单止损100止盈50；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 33,519 笔，每笔净 −0.15%（t = −6.66） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 779 | MQL5 代码库 EA · 003 - Weekly Day Reversal（MT5 74137，下载 1,157）：周一阴阳决定周二 00:00 反向开仓，止损 0.5×日线ATR、止盈 2.5R、22:00 平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,084 笔，每笔净 −0.17%（t = −1.42） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 780 | MQL5 代码库 EA · Exp_WPR（MT5 16867，下载 1,153）：H4 WPR14 穿越 −60/−40 开平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,018 笔，每笔净 −0.15%（t = −2.02） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 781 | MQL5 代码库 EA · Exp_Sar_Tm_Plus（MT5 20629，下载 1,112）：H4 抛物线 SAR 翻转开仓、固定持有 240 分钟，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,686 笔，每笔净 −0.10%（t = −3.64） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 782 | MQL5 代码库 EA · Exp_3STO（MT5 16732，下载 1,052）：M30/M15 Stoch 定趋势、M5 Stoch 上穿进场，任一周期反向平仓，止损100止盈200；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 254,749 笔，每笔净 −0.14%（t = −98.95） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 783 | MQL5 代码库 EA · up3x1（MT5 17352，下载 998）：三条 EMA 右移 6 排列转换进场，止损 100 止盈 150、移动 40；和已测 8097/1077（SMA、移动 100）参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,593 笔，每笔净 −0.15%（t = −0.46） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 784 | MQL5 代码库 EA · EA资金管理（MT5 74208，下载 962）：开盘价 Foster–Stuart 记录数趋势判断，6 组参数，止损止盈由价格极差算出，可以翻；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 157,647 笔，每笔净 −0.29%（t = −2.77） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 785 | MQL5 代码库 EA · Exp_3RVI（MT5 16733，下载 934）：同 3STO 框架换成 RVI(13)：M30/M15 定趋势、M5 上穿进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 193,917 笔，每笔净 −0.15%（t = −73.81） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 786 | MQL5 代码库 EA · EMA 跨周期短线交易策略 M15（XAUUSD，WIB时段过滤器）（MT5 77180，下载 913）：M15 EMA10/30 交叉加时段过滤，规则清楚（照字面数组下标方向相反，见规则）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,009 笔，每笔净 −0.14%（t = −6.12） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 787 | MQL5 代码库 EA · Long-Only Trend Breakout with Dynamic Risk Management（MT5 73638，下载 875）：只做多：收盘突破前一根最高买，止损前一根最低，止盈1倍风险；最小风险5000点按BTC报价理解；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 45,803 笔，每笔净 −0.13%（t = −9.87） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 788 | MQL5 代码库 EA · Stormbreaker ADX - Supertrend and DMI Trend EA（MT5 77718，下载 867）：H4 SuperTrend 方向 + ADX≥23 且 DI 同向进场，止损 2×ATR10，ADX<18 或反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,096 笔，每笔净 +0.49%（t = 1.70） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 789 | MQL5 代码库 EA · AAPL cfd - ORB strategy（MT5 76333，下载 859）：开盘区间突破（ORB），挂止损单、R 倍数止盈、保本移动、时间平仓，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,107 笔，每笔净 −0.10%（t = −5.82） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 790 | MQL5 代码库 EA · RSI超买反转 - 欧元兑美元（MT5 77738，下载 710）：M5 服务器14–17点 RSI14 上穿65做空，止损止盈各4 ATR，96根超时平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 10,919 笔，每笔净 −0.11%（t = −4.75） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 791 | MQL5 代码库 EA · 黄金（XAUUSD）H4突破回测自动交易策略（MT5 78537，下载 696）：首个 H4 区间突破后回踩确认进场，止损止盈按价格百分比，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,541 笔，每笔净 −0.11%（t = −2.83） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 792 | MQL5 代码库 EA · FxCraft 示例 EA——带挂单的区间突破策略（MT5 78688，下载 621）：00–07点区间突破，07:00双向止损挂单，止损区间外2点，1倍风险止盈，20点撤单22点平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,581 笔，每笔净 −0.06%（t = −1.25） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 793 | MQL5 代码库 EA · ORB Risk Managed - Opening Range Breakout with Account Protection（MT5 77967，下载 612）：16:30 开盘 15 分钟区间突破，OCO 止损单，止损=区间宽、止盈 2R，22:45 平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,276 笔，每笔净 −0.09%（t = −3.03） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 794 | MQL5 代码库 EA · EMA Cross Demo EA with ATR Stops（MT5 77653，下载 557）：EMA12/26交叉反手，止损2 ATR止盈3 ATR；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,430 笔，每笔净 −0.06%（t = −1.86） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 795 | MQL5 代码库 EA · Monday Dip EA- Index Mean Reversion D1（MT5 78343，下载 535）：周一日线收跌且 IBS≤0.25 → 周二开盘买，止损 10%，周三收盘后平，只做多；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 304 笔，每笔净 −0.19%（t = −0.31） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 796 | MQL5 代码库 EA · ZoneUS30 — US30中的反转与对您有利的掉期（MT5 77748，下载 495）：昨日高点区间二次触碰做空，止损止盈按价格百分比，规则清楚；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,240 笔，每笔净 −0.13%（t = −2.56） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 797 | MQL5 代码库 EA · RiskGuard Lite - Percent-Risk EMA/ATR EA（MT5 77470，下载 492）：空仓时EMA20/50交叉开仓，止损2 ATR止盈3 ATR，不反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,283 笔，每笔净 −0.06%（t = −0.89） | [mql5_codebase_batch8_failureprove · r126](repos/mql5_codebase_batch8_failureprove/r126) |
| 798 | MQL5 代码库 EA · Metatrader Expert Advisor e-Regr  and Metatrader  Indicator i-Regr（MT4 8417，下载 54,354）：i-Regr 三次多项式回归通道（250 根、1 倍标准差）：最低碰下轨买、最高碰上轨卖，收盘回到中线平；交易时段和前日振幅过滤；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 11,097 笔，每笔净 −0.31%（t = −4.01） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 799 | MQL5 代码库 EA · ZigAndZag_V2（MT4 8304，下载 18,322）：D1 的 ZigAndZag 第 1 根买卖箭头开仓（每天最多一次），反向箭头平仓/反手；Autolot 递增加仓按单仓近似；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 342 笔，每笔净 −2.65%（t = −1.19） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 800 | MQL5 代码库 EA · MQL5 向导 - 基于 早晨之星 / 黄昏之星形态的交易信号 &#x2B; RSI（MT5 324，下载 18,322）：向导：早晨/黄昏之星+RSI(47)确认，RSI穿越30/70本身也达到开仓阈值40，信号反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,475 笔，每笔净 −1.58%（t = −3.58） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 801 | MQL5 代码库 EA · Volatility Quality EA（MT4 8160，下载 17,171）：VQ 指标方向翻转箭头反手，止损60点，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,519 笔，每笔净 +0.86%（t = 1.93） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 802 | MQL5 代码库 EA · MQL5向导 - 基于反转 K 线形态的交易信号（MT5 268，下载 13,164）：向导 SignalCandles：2–3 根组合锤子/流星线（组合振幅>50点）反手，止损2倍/止盈1倍组合振幅；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,727 笔，每笔净 −0.03%（t = −0.12） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 803 | MQL5 代码库 EA · EA_MARSI（MT5 913，下载 12,810）：两条 EMA_RSI_VA（RSI 自适应周期 EMA，310/40 与 200/50）交叉反手，慢线上穿快线卖，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,340 笔，每笔净 −0.14%（t = −0.61） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 804 | MQL5 代码库 EA · MQL5向导-基于两个指数平滑移动平均线交叉的交易信号（MT5 261，下载 11,216）：向导老版 CSignalCrossEMA：EMA12/EMA24 交叉反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,113 笔，每笔净 +0.06%（t = 0.79） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 805 | MQL5 代码库 EA · 20_Pips（MT4 8326，下载 10,548）：典型价对SMA20+开盘回撤进场、止盈20点无止损，Price Channel(20)破位后止损移到前低外10点；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,744 笔，每笔净 −0.30%（t = −0.87） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 806 | MQL5 代码库 EA · ZigAndZag_trader（MT4 8211，下载 9,994）：ZigAndZag 第 3 根买卖箭头开仓、限价箭头置平仓标志；指标源码取自 8304 页面同名文件；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,219 笔，每笔净 −0.22%（t = −2.96） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 807 | MQL5 代码库 EA · Natuseko Protrader 4H 策略（MT4 8297，下载 9,886）：H4 EMA13/21/55+RSI21+MACD(5,200)布林中线+PSAR 顺势进场，止损EMA55，RSI/PSAR条件下浮盈5点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,523 笔，每笔净 −0.15%（t = −1.22） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 808 | MQL5 代码库 EA · Trix EA（MT4 8273，下载 9,836）：TRIX(13,8) 与信号线交叉箭头反手，止损50点，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,335 笔，每笔净 +0.09%（t = 1.20） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 809 | MQL5 代码库 EA · 一个EA交易 - 索引移动平均（MT5 149，下载 9,516）：自带 ima 指标（价/SMA5−1）的相对变化 ≥0.5 开仓，移动止损 5 点、亏损 100 点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 25,165 笔，每笔净 −0.20%（t = −8.35） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 810 | MQL5 代码库 EA · 3MaCross EA（MT4 8250，下载 9,440）：EMA2/4/30 三均线交叉指标箭头反手，止损40点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,252 笔，每笔净 −0.01%（t = −0.17） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 811 | MQL5 代码库 EA · 两条均线差异（MT5 1554，下载 8,954）：SMA26加权价−EMA51中价 放大立方后滞回，状态翻转就反手，一直在场无止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,130 笔，每笔净 +1.76%（t = 1.59） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 812 | MQL5 代码库 EA · MQL5向导 - 基于MACD指标主线和信号线交叉的交易信号（MT5 262，下载 8,873）：向导老版 CSignalMACD：MACD(12,24,9) 主线穿信号线反手，止损 90 止盈 110 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 29,689 笔，每笔净 −0.10%（t = −3.66） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 813 | MQL5 代码库 EA · 背离（MT4 14277，下载 7,736）：EMA2−EMA8000 与收盘价的背离（逐行照搬，含悬空else bug：实际只出看涨背离），止损极值下1点、止盈2倍风险；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,504 笔，每笔净 −0.13%（t = −3.25） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 814 | MQL5 代码库 EA · MQL5向导 - 基于价格交叉移动平均线指标的交易信号（MT5 248，下载 7,673）：向导 SignalMA：K线开盘在SMA12下、收盘在上且均线上升做多（对称做空），反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,018 笔，每笔净 −0.04%（t = −1.01） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 815 | MQL5 代码库 EA · MQL5 向导 -  基于Morning（启明星）/Evening Stars（黄昏之星）和 Stochastic 的交易信号。（MT5 301，下载 7,628）：向导：启明星/黄昏之星 + Stoch 信号线投票，开 40 平 20，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,163 笔，每笔净 −2.23%（t = −2.86） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 816 | MQL5 代码库 EA · MQL5向导 - 基于价格交叉移动平均线并由ADX确认的交易信号（MT5 258，下载 7,519）：向导老式信号：EMA39 连续两根上升+收盘在上+ADX33>22+DI多头买，对称卖，反手，止损400止盈900点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,154 笔，每笔净 +0.29%（t = 1.04） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 817 | MQL5 代码库 EA · Heiken Ashi 为基础的 EA（MT5 114，下载 7,462）：连续3根HA阳线且HA开盘加速→开多，止损=4根前HA开，离止损≥30点才开，反向信号平；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,038 笔，每笔净 +0.25%（t = 1.49） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 818 | MQL5 代码库 EA · MQL5向导 - 基于两条移动平均线带日内时间过滤的交易信号（MT5 264，下载 7,240）：向导 2EMA-ITF：EMA5/30交叉后在慢线±1.2ATR7挂限价单（4根失效、每根移动），止损5ATR止盈8ATR；做多那边止损止盈写反被拒，照字面只做空；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 905 笔，每笔净 −0.35%（t = −1.30） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 819 | MQL5 代码库 EA · MQL5 向导 - 基于Alligator(鳄鱼)指标交叉线的交易信号（MT5 267，下载 6,756）：向导老式信号：鳄鱼线（右移线的未来值，全来自已收盘K线）同向收敛开仓、嘴唇穿牙齿平仓，带 m_crossed 状态，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,101 笔，每笔净 +0.07%（t = 0.92） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 820 | MQL5 代码库 EA · MQL5 向导 - 基于 K 线形态的交易信号 &#x2B; Stochastic（MT5 327，下载 6,241）：向导：全部 K 线形态 或 Stoch 信号线穿 20/80 投票，开 10 平 10，止损止盈 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 15,964 笔，每笔净 −0.18%（t = −4.87） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 821 | MQL5 代码库 EA · MQL5向导 - 基于三条移动平均线的交易信号（MT5 250，下载 6,118）：EMA5/12/24 排列，多头排列开多、空头排列平多反手，止损400止盈900点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,716 笔，每笔净 +0.07%（t = 0.90） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 822 | MQL5 代码库 EA · 1-2-3（MT4 8131，下载 5,825）：1-2-3 形态突破（实体谷-峰-谷，价格到点2附近5点内）+MACD金叉+凸包趋势长度比>4，逐分钟判断，移动止损30点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 133 笔，每笔净 +0.23%（t = 1.12） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 823 | MQL5 代码库 EA · Ravi&#x2B;AO（MT4 8323，下载 5,756）：AC 同向加速且 RAVI(12,72) 同向越过±0.3% 进场，止损止盈各50点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,594 笔，每笔净 +0.10%（t = 0.76） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 824 | MQL5 代码库 EA · 一款简单 RKD EA, 基于指定的自定义 RKD 指标（MT5 126，下载 5,412）：自带 RKD(30,3,6) 指标 K 穿 D 开仓/反手，止损 31 止盈 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 58,800 笔，每笔净 −0.14%（t = −10.67） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 825 | MQL5 代码库 EA · MQL5 向导 - 基于 锤头 / 上吊线形态的交易信号 &#x2B; RSI（MT5 317，下载 5,248）：向导：锤头/上吊线（上吊线括号写错照字面）+RSI(33)，RSI穿越也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,179 笔，每笔净 −0.94%（t = −3.03） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 826 | MQL5 代码库 EA · MQL5 向导 -  基于Bullish Engulfing（牛市吞烛）/Bearish Engulfing（熊市吞烛）和 Stochastic 的交易信号。（MT5 305，下载 4,906）：向导：看涨/看跌吞没+Stoch(47,9,13)信号线，Direction≥40开、反向≥20平并反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,042 笔，每笔净 +0.07%（t = 0.55） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 827 | MQL5 代码库 EA · DT RSI EXP1（MT4 7670，下载 4,588）：M15 RSI(47) 顶底趋势线突破 + H4 RFTL 过滤，RSI>70/<30 平，止损26止盈76点；RFTL 用 smooth.rftl；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,977 笔，每笔净 +0.06%（t = 0.53） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 828 | MQL5 代码库 EA · MQL5 向导 -  基于Dark Cloud Cover/Piercing Line 和 Stochastic 的交易信号。（MT5 297，下载 4,577）：向导：刺穿线/乌云盖顶+Stoch(47,9,13)信号线，阈值40开20平，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,465 笔，每笔净 −0.00%（t = −0.02） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 829 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市/ 熊市 吞噬形态的交易信号 &#x2B; RSI（MT5 308，下载 4,199）：向导：看涨/看跌吞没+RSI(11)，RSI穿越也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 25,758 笔，每笔净 −0.18%（t = −5.45） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 830 | MQL5 代码库 EA · EA_CCIT3（MT5 992，下载 3,964）：CCIT3_Simple(285,60) 过零开仓，只空仓时开，止盈175点无止损不反手；指标按实盘每根推两次；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 452 笔，每笔净 −4.34%（t = −2.67） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 831 | MQL5 代码库 EA · MQL5 向导 - 基于 3 乌鸦/3 白兵 &#x2B; Stochastic（MT5 283，下载 3,937）：向导：三白兵/三乌鸦+Stoch(47,9,13)信号线，阈值40开20平，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,547 笔，每笔净 −0.02%（t = −0.14） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 832 | MQL5 代码库 EA · MQL5 向导 - 基于 锤头 / 上吊线形态的交易信号 &#x2B; Stochastic（MT5 314，下载 3,789）：向导：锤头/上吊线 + Stoch 信号线投票，开 40 平 20，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 390 笔，每笔净 −6.87%（t = −3.48） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 833 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市约会线 / 熊市约会线形态的交易信号 &#x2B; RSI（MT5 321，下载 3,764）：向导：约会线+RSI(11)，RSI穿越也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 25,668 笔，每笔净 −0.18%（t = −5.40） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 834 | MQL5 代码库 EA · IREA（MT5 1805，下载 3,742）：刚收盘那根实体异常大（>1.618倍近3根均值、30~200点）且前根不是 → 逆向开仓，止损100止盈25点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,559 笔，每笔净 −0.56%（t = −2.80） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 835 | MQL5 代码库 EA · VLT_TRADER（MT5 1163，下载 3,704）：iVLT 振幅收缩信号后在前一根高低点外10点挂双向止损单（OCO、不过期），止损止盈各55点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,714 笔，每笔净 +0.01%（t = 0.03） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 836 | MQL5 代码库 EA · Exp_SuperTrend（MT5 15239，下载 3,503）：Exp_SuperTrend(CCI50,ATR5) 买卖点开仓、趋势线反向平仓，止损100止盈200点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,782 笔，每笔净 −0.07%（t = −2.05） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 837 | MQL5 代码库 EA · MQL5 向导 - 基于 早晨之星 / 黄昏之星形态的交易信号 &#x2B; CCI（MT5 322，下载 3,386）：向导：早晨/黄昏之星+CCI(25)，CCI穿越±80也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 37,229 笔，每笔净 −0.09%（t = −4.01） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 838 | MQL5 代码库 EA · 两个iMA的交叉（MT5 18440，下载 3,373）：SMMA5/8 交叉 + SMMA13 过滤，可多单，止损止盈50点，开仓即10点跟踪止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 20,299 笔，每笔净 −0.16%（t = −13.98） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 839 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市孕育/ 熊市孕育形态的交易信号 &#x2B; Stochastic（MT5 310，下载 3,348）：向导：牛/熊孕线+Stoch(47,9,13)信号线，阈值40开20平，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,231 笔，每笔净 −0.12%（t = −1.24） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 840 | MQL5 代码库 EA · EA_AML（MT5 1031，下载 3,293）：AML 自适应均线落在上一根阳/阴线实体内则买/卖，反手，止损50止盈350点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,889 笔，每笔净 −0.11%（t = −0.96） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 841 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市孕育/ 熊市孕育形态的交易信号 &#x2B; RSI（MT5 313，下载 3,250）：向导：看涨/看跌孕线+RSI(37)，Direction≥40开、反向≥20平并反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,974 笔，每笔净 −0.66%（t = −2.45） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 842 | MQL5 代码库 EA · MQL5 向导 - 基于 3 乌鸦/3 白兵 &#x2B; RSI 的交易信号（MT5 288，下载 3,215）：向导：三白兵/三乌鸦 + RSI(37) 投票，开 40 平 20，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,452 笔，每笔净 −1.09%（t = −3.49） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 843 | MQL5 代码库 EA · MQL5 向导 -  基于乌云盖顶/刺穿线和CCI的交易信号。（MT5 298，下载 3,193）：向导：刺透/乌云盖顶（刺透定义照字面）+CCI(49)，CCI穿越也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 24,961 笔，每笔净 +0.03%（t = 0.59） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 844 | MQL5 代码库 EA · MQL5 向导 - 基于 3 乌鸦/3 白兵 &#x2B; CCI 的交易信号（MT5 286，下载 3,169）：向导：三白兵/三乌鸦+CCI(37)，Direction≥40开、反向≥20平并反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 29,869 笔，每笔净 −0.02%（t = −0.50） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 845 | MQL5 代码库 EA · MQL5 向导 -  基于Bullish Engulfing（牛市吞烛）/Bearish Engulfing（熊市吞烛）和 CCI 的交易信号。（MT5 306，下载 3,122）：向导：牛/熊吞没+CCI(49)，阈值40开20平，反手，无止损止盈；CCI价格源码未初始化按收盘价；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 24,987 笔，每笔净 −0.11%（t = −3.36） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 846 | MQL5 代码库 EA · MQL5 向导 -  基于乌云盖顶(Dark Cloud Cover)/刺穿线(PiercingLine)和RSI的交易信号。（MT5 300，下载 3,000）：向导：刺透/乌云盖顶+RSI(20)，RSI穿越也开仓，反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,276 笔，每笔净 −0.28%（t = −2.90） | [mql5_codebase_p2batch1_failureprove · r127](repos/mql5_codebase_p2batch1_failureprove/r127) |
| 847 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市孕育/ 熊市孕育形态的交易信号 &#x2B; CCI（MT5 311，下载 2,772）：向导 牛孕线/熊孕线 + CCI(11)（收盘价），开 40 / 平 20，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 55,938 笔，每笔净 −0.14%（t = −9.40） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 848 | MQL5 代码库 EA · 智能交易以Laptrend 和其他一些指标为基础（MT4 8460，下载 2,756）：MT4 2008：H1/M15 LabTrend 方向 + M15 Fisher_Yur4ik 穿 0 + M15 ADX 开仓，止损100/止盈40/开仓即跟踪100点，ADX 三线靠拢全平；在 M15 收盘逐根判断；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 32,836 笔，每笔净 −0.13%（t = −11.80） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 849 | MQL5 代码库 EA · Renko Level EA（MT5 20984，下载 2,674）：Renko Level 网格（30 点）上沿抬高 → 反手做多、降低 → 反手做空，一直在场、无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,112 笔，每笔净 +0.15%（t = 0.98） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 850 | MQL5 代码库 EA · MQL5 向导 - 基于 锤头 / 上吊线形态的交易信号 &#x2B; CCI（MT5 315，下载 2,672）：锤头/上吊线（A 版形态库，MA 5）+ CCI(11, 收盘) 向导投票，开 40 / 平 20，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 67,288 笔，每笔净 −0.16%（t = −12.14） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 851 | MQL5 代码库 EA · MQL5 向导 - 基于 牛市约会线 / 熊市约会线形态的交易信号 &#x2B; CCI（MT5 319，下载 2,563）：MQL5 向导：约会线 + CCI(18)，开 40 / 平 20，无止损止盈；形态库和打分照 out_28 写法；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 43,871 笔，每笔净 −0.10%（t = −4.46） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 852 | MQL5 代码库 EA · e-Regr（MT5 16709，下载 2,493）：e-Regr MT5 移植：传参和缓冲号错位，实际是 2 次回归、3 倍宽、碰下轨买碰中线卖、上轨平；和 8417 规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 89,506 笔，每笔净 −0.15%（t = −19.24） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 853 | MQL5 代码库 EA · 箭头和曲线 EA（MT5 19643，下载 2,452）：Arrows&Curves 箭头开仓、反向箭头只平仓；EA 读缓冲 0（Sell 箭头）开多，照字面是反着做；止损止盈 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,487 笔，每笔净 −0.17%（t = −2.15） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 854 | MQL5 代码库 EA · Exp_TotalPowerIndicatorX（MT5 18314，下载 2,400）：Exp_：TotalPowerIndicatorX 多头强度线由 ≤ 空头线变 > 开多/反之开空（H4），每天服务器 23:59 强平；uint 回绕照字面；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,702 笔，每笔净 −0.18%（t = −2.53） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 855 | MQL5 代码库 EA · Exp_Heiken_Ashi_Smoothed（MT5 15214，下载 2,377）：Heiken Ashi Smoothed（JJMA 30）颜色翻转开仓、颜色状态平仓，H1，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 18,444 笔，每笔净 +0.02%（t = 0.56） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 856 | MQL5 代码库 EA · 多时段交易工具（MT5 19110，下载 2,356）：i-Regr(线性,2σ,250) 在 M1/M5/H1：H1 斜率定方向，M5 和 M1 同时碰轨逆向进，止盈 M5 中线、止损半个通道；指标源码取自 16709 页面同名文件；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 41,615 笔，每笔净 −0.13%（t = −12.66） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 857 | MQL5 代码库 EA · EA Trix（MT5 19067，下载 2,326）：TRIX ARROWS（周期 14 / 8 的三重 EMA 变化率交叉）箭头反手，SL 50 / TP 150 点 + 2 点保本 + 10 点移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 21,207 笔，每笔净 −0.12%（t = −15.08） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 858 | MQL5 代码库 EA · 收盘价分形 EA（MT5 19829，下载 2,315）：收盘价分形：最近两个下分形抬高做多、上分形降低做空，10–22 点交易，止损 30 止盈 50 点 + 开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 24,632 笔，每笔净 −0.12%（t = −5.97） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 859 | MQL5 代码库 EA · 横盘趋势 EA（MT5 21929，下载 2,280）：FlatTrend（SAR+MT5 ADX 的 ±DI）四态：Buy 开多、Sell 开空、其余状态平仓；服务器 10–19 点开仓，止损止盈 50 点，移动止损 5 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 42,838 笔，每笔净 −0.11%（t = −11.19） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 860 | MQL5 代码库 EA · Exp_StochasticDiff（MT5 16255，下载 2,278）：StochasticDiff（T3 平滑的随机指标主线−信号线）由降转升开多、由升转降开空，H6，止损止盈 100/200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,704 笔，每笔净 +0.01%（t = 0.09） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 861 | MQL5 代码库 EA · KDJ 智能交易系统（MT5 19487，下载 2,251）：KDJ(3,6,30)：KDC 转正或 K 上升做多、对称做空，只靠止损 25 / 止盈 45 点出场；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,444 笔，每笔净 −0.14%（t = −3.46） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 862 | MQL5 代码库 EA · Exp_ColorMaRsi-Trigger_MMRec_Duplex（MT5 23292，下载 2,234）：ColorMaRsi-Trigger（EMA5/10 与 RSI3/13 合成 ±1）翻正开多、翻负开空，H4，多空两套独立；MMRec 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,798 笔，每笔净 +0.17%（t = 1.60） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 863 | MQL5 代码库 EA · Popular MACD Strategy from Viral YouTube Video (3.5M&#x2B; Views)（MT5 61998，下载 2,104）：MACD 交叉 + SupportResistance 触碰（各 7 根有效）+ EMA200 过滤，止损在 EMA200 外 5 点、止盈 1.5 倍；每信号开新单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 735 笔，每笔净 −0.20%（t = −1.10） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 864 | MQL5 代码库 EA · Exp_SpearmanRankCorrelation_Histogram（MT5 23279，下载 2,102）：Spearman 秩相关(14) 穿零轴开仓/平仓，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,843 笔，每笔净 +0.12%（t = 1.06） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 865 | MQL5 代码库 EA · Exp_CandlesticksBW（MT5 16081，下载 2,051）：CandlesticksBW（AO、AC 同升/同降的蜡烛颜色）转色开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,614 笔，每笔净 +0.03%（t = 0.51） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 866 | MQL5 代码库 EA · Exp_FineTuningMACandle（MT5 22881，下载 2,043）：Exp_：FineTuningMACandle（默认参数 = 10 根等权平滑蜡烛）颜色由非涨转涨开多、由非跌转跌开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,207 笔，每笔净 +0.02%（t = 0.26） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 867 | MQL5 代码库 EA · Exp_ColorMETRO_MMRec_Duplex（MT5 23203，下载 2,035）：ColorMETRO(7,5,15) 快慢 StepRSI 线交叉，多空两套独立，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,113 笔，每笔净 +0.05%（t = 0.68） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 868 | MQL5 代码库 EA · Exp_ChandelExitSign_ReOpen（MT5 17639，下载 2,003）：Exp_ 系列：ChandelExitSign 箭头开仓/反向平仓（H4）；顺势加仓按单仓忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,827 笔，每笔净 +0.47%（t = 1.39） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 869 | MQL5 代码库 EA · Exp_Slow-Stoch_Duplex（MT5 23141，下载 1,977）：Slow-Stoch（JJMA 平滑的随机指标）主线穿信号线，H8，多空两套独立；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,364 笔，每笔净 −0.17%（t = −1.59） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 870 | MQL5 代码库 EA · Exp_Ozymandias（MT5 12543，下载 1,965）：Exp_：Ozymandias 趋势颜色翻转开仓/反手（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,966 笔，每笔净 +0.10%（t = 0.54） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 871 | MQL5 代码库 EA · Exp_LeManTrend（MT5 14358，下载 1,954）：LeManTrend(13,21,34,3) Bulls/Bears 交叉，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,497 笔，每笔净 +0.17%（t = 1.30） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 872 | MQL5 代码库 EA · Exp_Fractal_ADX_Cloud（MT5 17027，下载 1,928）：Exp_ 系列：Fractal_ADX_Cloud 自适应周期 +DI/−DI 交叉（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 19,278 笔，每笔净 −0.04%（t = −1.14） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 873 | MQL5 代码库 EA · ExpPinBar - 针形柱状价格行动模式的智能交易系统（MT5 63971，下载 1,923）：iPinBars 针形柱：下一根开盘进场，止损在影线外 60 点、止盈 50 点，每个信号单独开单（对冲账户）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,301 笔，每笔净 −0.19%（t = −2.86） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 874 | MQL5 代码库 EA · Exp_AMkA（MT5 1064，下载 1,915）：Exp_：AMkA（Kaufman AMA 的变化超过 1 倍标准差出点）方向翻转开仓，按最近点方向平仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,235 笔，每笔净 +0.12%（t = 0.76） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 875 | MQL5 代码库 EA · 一个关于KDJ指标及KDJ自动交易系统的代码（MT4 7967，下载 1,843）：KDJ(30,3,6) 的 K−D 和 K 斜率，新 K 线第一笔判断开平（D1，描述写日线最佳），止损 100 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,913 笔，每笔净 −0.07%（t = −0.39） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 876 | MQL5 代码库 EA · Exp_PPO_Cloud（MT5 16066，下载 1,788）：PPO_Cloud：PPO 穿信号线开仓/反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,846 笔，每笔净 +0.03%（t = 0.31） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 877 | MQL5 代码库 EA · Exp_TimeZonePivotsOpenSystem（MT5 22429，下载 1,697）：TimeZonePivotsOpenSystem：服务器 0 点开盘价 ±10 点通道，收盘首次突破开仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,167 笔，每笔净 −0.08%（t = −1.32） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 878 | MQL5 代码库 EA · FX-CHAOS_SCALP（MT5 20527，下载 1,686）：前 H1 高点突破 + AO<0 + D1 ZigZag on Fractals 过滤做多；卖出分支源码误调 OpenBuy 被拒，照字面只做多；SL/TP 各 5 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 4,145 笔，每笔净 −0.17%（t = −17.29） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 879 | MQL5 代码库 EA · Exp_PFE_Extr（MT5 16044，下载 1,675）：Exp_ 系列：PFE（JJMA 平滑）突破 ±0.5 开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,845 笔，每笔净 −0.15%（t = −1.15） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 880 | MQL5 代码库 EA · Exp_VortexIndicator_MMRec_Duplex（MT5 23180，下载 1,672）：VortexIndicator：VI+ / VI− 交叉，H4，多空两套独立；MMRec 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,409 笔，每笔净 +0.05%（t = 0.69） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 881 | MQL5 代码库 EA · Exp_Elliott_Wave_Oscillator（MT5 15262，下载 1,663）：Exp_：Elliott Wave Oscillator（SMA5 − JJMA35 中价）斜率转折开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 16,723 笔，每笔净 +0.04%（t = 0.77） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 882 | MQL5 代码库 EA · Percentage_Crossover_Channel_EA（MT5 19913，下载 1,661）：百分比交叉通道（±0.5%）：碰下轨买、碰上轨卖，反向信号平仓，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 49,640 笔，每笔净 −0.15%（t = −8.91） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 883 | MQL5 代码库 EA · Exp_AdaptiveRenko_Duplex（MT5 22499，下载 1,660）：Exp_ 系列 Duplex：AdaptiveRenko 趋势翻转，多空两本独立（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,256 笔，每笔净 +0.31%（t = 1.18） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 884 | MQL5 代码库 EA · Exp_ADXDMI（MT5 15947，下载 1,654）：Exp_：ADXDMI 的 +DI/−DI 交叉开仓/反手（H8）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,314 笔，每笔净 +0.25%（t = 1.35） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 885 | MQL5 代码库 EA · Exp_ICHI_OSC（MT5 17713，下载 1,648）：ICHI_OSC（Ichimoku 振荡 + JJMA）颜色组合开平仓，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,951 笔，每笔净 −0.09%（t = −2.63） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 886 | MQL5 代码库 EA · Exp_TrendManager_Tm_Plus（MT5 21998，下载 1,623）：Exp_ 系列：TrendManager（SMA23−SMA84 超过 7 点）颜色翻转（H4），止损 200 止盈 600 点，持仓上限 12000 分钟；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,164 笔，每笔净 +0.53%（t = 1.20） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 887 | MQL5 代码库 EA · Exp_FineTuningMACandle_Duplex（MT5 22898，下载 1,620）：FineTuningMACandle（默认参数等于 SMA10 收盘的升降）转向开仓，H4，多空两套独立；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,361 笔，每笔净 −0.00%（t = −0.06） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 888 | MQL5 代码库 EA · ExFractals（MT5 21086，下载 1,586）：分形突破（最近两个上/下分形均值）+ exvol（价格实体和，反向过滤）开仓，可同向多单，SL 40 / TP 100 / 移动 30 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,920 笔，每笔净 +0.03%（t = 0.20） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 889 | MQL5 代码库 EA · Exp_SilverTrend_Duplex（MT5 20943，下载 1,571）：SilverTrend(9,3) 彩色 K 线，多空两套独立，H4，止损 100 / 止盈 200 点（开空条件 >0 照字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,921 笔，每笔净 +0.06%（t = 0.54） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 890 | MQL5 代码库 EA · T3MA（MT5 17581，下载 1,570）：T3MA-ALARM（双重 EMA4 拐点）箭头开仓，对冲账户每个箭头一单，止损 20 止盈 125 点；指标源码取自 1150 页面同名文件；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 56,399 笔，每笔净 −0.05%（t = −1.05） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 891 | MQL5 代码库 EA · SerialMA_EA（MT5 20089，下载 1,551）：SerialMA（从上次穿越起算的累计均值）穿越后下一根收盘在均线哪边就开哪边，每信号加一张，反向信号平；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 38,852 笔，每笔净 +0.05%（t = 0.72） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 892 | MQL5 代码库 EA · Exp_RJTX_Matches_Smoothed_Duplex（MT5 22882，下载 1,549）：RJTX：SMA12(收) 对 10 根前 SMA12(开) 的多空状态，多空两套独立，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,091 笔，每笔净 +0.34%（t = 1.92） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 893 | MQL5 代码库 EA · Exp_The_20s_v020（MT5 2192，下载 1,547）：Exp_ 系列：The_20s_v020（前一根开收在两端 20% + 突破 10 点）箭头（H1）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,108 笔，每笔净 +0.34%（t = 1.88） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 894 | MQL5 代码库 EA · Exp_PFE（MT5 16037，下载 1,542）：Exp_：PFE（分形效率）的 JJMA 斜率转折开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 19,549 笔，每笔净 +0.07%（t = 1.62） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 895 | MQL5 代码库 EA · PivotHeiken 3（MT5 16764，下载 1,542）：Heiken ashi smoothed oscillator + pivot-2：振荡值与枢轴位置组合开仓、反向条件平仓，止损50/止盈350/第2类跟踪50点（只在新K线开盘挪），H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 28,904 笔，每笔净 −0.23%（t = −7.77） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 896 | MQL5 代码库 EA · Exp_RSIOMA（MT5 17054，下载 1,519）：RSIOMA(14)：源码把颜色缓冲当信号线（照字面，约等于穿 3），H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,812 笔，每笔净 +0.69%（t = 1.97） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 897 | MQL5 代码库 EA · Exp_Omni_Trend（MT5 18749，下载 1,497）：Omni_Trend：EMA13±1.3ATR11 趋势线转向箭头开仓，趋势线存在时平反向仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,576 笔，每笔净 +0.17%（t = 1.09） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 898 | MQL5 代码库 EA · Exp_Super_Trend（MT5 14269，下载 1,495）：Exp_：Super_Trend（CCI 穿 −70 换趋势线）信号开仓/反手，无信号按最近趋势线方向平仓（H1）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 44,785 笔，每笔净 −0.11%（t = −5.92） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 899 | MQL5 代码库 EA · Exp_BrakeParb（MT5 1101，下载 1,492）：BrakeParb(1.5,1,10) 抛物线刹车线转向开仓、状态平仓，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,716 笔，每笔净 −0.02%（t = −0.38） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 900 | MQL5 代码库 EA · Exp_Waddah_Attar_Trend（MT5 16409，下载 1,487）：Waddah_Attar_Trend：(T3 MACD)×JJMA 柱子转升开多、转降开空（DIRECT），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,970 笔，每笔净 +0.12%（t = 1.42） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 901 | MQL5 代码库 EA · Exp_wajdyss_Ichimoku_Candle_MMRec（MT5 21612，下载 1,487）：Exp_ 系列：wajdyss_Ichimoku_Candle 收盘穿越 kijun 颜色翻转，多空两个魔术号（H1）；按亏损减手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 35,955 笔，每笔净 −0.08%（t = −3.82） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 902 | MQL5 代码库 EA · Exp_FRASMAv2（MT5 15817，下载 1,485）：Exp_：FRASMAv2（分形维数自适应均线）方向翻转开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,175 笔，每笔净 −0.05%（t = −1.02） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 903 | MQL5 代码库 EA · Exp_XDPO_Histogram（MT5 15294，下载 1,463）：Exp_ 系列：XDPO_Histogram（收盘−SMA12 再 JJMA5）拐点（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,672 笔，每笔净 −0.04%（t = −0.92） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 904 | MQL5 代码库 EA · Exp_XOSignal_ReOpen（MT5 17684，下载 1,436）：Exp_：XOSignal 点数图翻转箭头开仓/反手（H4）；顺势加仓（ReOpen）忽略，只测信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 39,732 笔，每笔净 −0.15%（t = −7.53） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 905 | MQL5 代码库 EA · Exp_BrakeExp（MT5 1100，下载 1,432）：BrakeExp(3,1) 指数刹车线转向开仓、状态平仓，H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,419 笔，每笔净 −0.08%（t = −0.59） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 906 | MQL5 代码库 EA · Exp_BykovTrend_ColorX2MA（MT5 21216，下载 1,430）：Exp_ 系列：BykovTrend_V2 和 ColorX2MA 两套独立系统合在一个 EA（H4，四个魔术号）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,056 笔，每笔净 +0.12%（t = 1.22） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 907 | MQL5 代码库 EA · Exp_SSL（MT5 17844，下载 1,421）：SSL（本版只看收盘是否低于 SMA12(最低)）转色开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,016 笔，每笔净 −0.04%（t = −0.60） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 908 | MQL5 代码库 EA · Exp_AFStar（MT5 18783，下载 1,400）：Exp_ 系列：AFStar 箭头（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,514 笔，每笔净 +0.01%（t = 0.17） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 909 | MQL5 代码库 EA · Exp_SilverTrend_Signal_ReOpen（MT5 17065，下载 1,395）：SilverTrend_Signal(9,3) 箭头开仓、最近箭头方向平仓，H4，止损 100 / 止盈 200 点；ReOpen 盈利加仓省略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,738 笔，每笔净 +0.10%（t = 1.01） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 910 | MQL5 代码库 EA · Exp_Color_PEMA_Envelopes_Digit_System（MT5 18748，下载 1,389）：Exp_ 系列：PEMA 包络（0.1%）收盘突破（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,451 笔，每笔净 −0.05%（t = −0.99） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 911 | MQL5 代码库 EA · Exp_WPR_Slowdown（MT5 16560，下载 1,387）：WPR_Slowdown：WPR(12) 在 −20 以上且放缓买、−80 以下且放缓卖，箭头型，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 878 笔，每笔净 +0.04%（t = 0.09） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 912 | MQL5 代码库 EA · Exp_Fast2（MT5 13620，下载 1,384）：Exp_：Fast2（三根实体加权和的 LWMA3/LWMA9）交叉开仓/反手（H8）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,999 笔，每笔净 −0.06%（t = −0.72） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 913 | MQL5 代码库 EA · Exp_Zonal_Trading（MT5 16993，下载 1,380）：AO 和 AC 颜色同绿做多、同红做空、任一反色平仓（Bill Williams 区间交易），H4，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 17,714 笔，每笔净 +0.06%（t = 1.40） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 914 | MQL5 代码库 EA · Exp_Bezier_ReOpen（MT5 16883，下载 1,377）：Exp_ 系列：Bezier 线拐点（H4）；顺势加仓按单仓忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,176 笔，每笔净 −0.22%（t = −3.13） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 915 | MQL5 代码库 EA · Exp_BrainTrend2_AbsolutelyNoLagLwma_MMRec（MT5 21363，下载 1,364）：BrainTrend2_V2 颜色转向 + AbsolutelyNoLagLwma 转向两套信号，各自多空独立（4 个 magic），H6，止损止盈 200/500 点；MMRec 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,887 笔，每笔净 +0.19%（t = 1.58） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 916 | MQL5 代码库 EA · Exp_trend_arrows（MT5 15545，下载 1,352）：trend_arrows(15)：收盘突破前 15 个 4 小时块高点均值/低点均值转向，H1，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,528 笔，每笔净 +0.15%（t = 1.38） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 917 | MQL5 代码库 EA · Exp_X2MA_JJRSX（MT5 16673，下载 1,343）：Exp_ 系列：H4 ColorX2MA 定趋势 + M30 ColorJJRSX 转向进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,499 笔，每笔净 +0.26%（t = 1.80） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 918 | MQL5 代码库 EA · Vlado（MT5 22971，下载 1,342）：WPR Custom(14)：< −75 做多、> −25 做空，反向信号先平再开，无止损止盈，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 19,159 笔，每笔净 −0.30%（t = −6.04） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 919 | MQL5 代码库 EA · ZeroLagEA-AIP v0.0.4（MT5 17114，下载 1,338）：零滞后 MACD 与「信号线」（实为缓冲 1 上升段）刚交叉才动作，服务器 9–15 点交易；照字面只会出卖出信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,029 笔，每笔净 −0.10%（t = −1.96） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 920 | MQL5 代码库 EA · Exp_NRTR_ATR_STOP（MT5 18448，下载 1,318）：NRTR_ATR_STOP(20,2) 箭头开仓、反向线平仓，H1，止损 100 / 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,401 笔，每笔净 +0.11%（t = 1.08） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 921 | MQL5 代码库 EA · Exp_Fractal_WPR（MT5 17006，下载 1,310）：Exp_ 系列：Fractal_WPR 上穿 −70 买、下穿 −30 卖（H1，DIRECT）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 12,544 笔，每笔净 −0.30%（t = −4.68） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 922 | MQL5 代码库 EA · Exp_ElderImpulseSystem（MT5 12548，下载 1,304）：ElderImpulseSystem 颜色变绿开多、变红开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,625 笔，每笔净 +0.10%（t = 0.84） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 923 | MQL5 代码库 EA · Exp_Hans_Indicator_Cloud_System（MT5 22477，下载 1,301）：Exp_：Hans 区间突破（偏移时间 04–08 点区间 ±10 点）颜色进入多/空区开仓（M30）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,314 笔，每笔净 −0.12%（t = −0.84） | [mql5_codebase_p2batch2_failureprove · r128](repos/mql5_codebase_p2batch2_failureprove/r128) |
| 924 | MQL5 代码库 EA · Exp_TimeZonePivotsOpenSystem_Tm_Plus（MT5 22479，下载 1,286）：TimeZonePivots 通道（每天 0 点开盘价 ±20 点）收盘突破转色开仓、反色平仓，持仓 720 分钟强平；和已测 22429 区别是 Offset 200 和持仓时限；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,826 笔，每笔净 −0.10%（t = −2.24） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 925 | MQL5 代码库 EA · Exp_CMO_Duplex（MT5 19502，下载 1,270）：CMO(14) 上穿/下穿 0 轴开仓、反向状态平仓，H4，多空两个 magic 独立管理；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,555 笔，每笔净 −0.00%（t = −0.02） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 926 | MQL5 代码库 EA · Exp_ADXCrossing（MT5 12830，下载 1,269）：ADXCrossing：MT5 iADX(50) 的 +DI/−DI 交叉箭头开仓、最近箭头反向平仓（H1），止损 100 止盈 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,055 笔，每笔净 −0.07%（t = −2.77） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 927 | MQL5 代码库 EA · Exp_i-AnyRangeCldTail_System_Tm_Plus（MT5 21861，下载 1,269）：M30 上 2:00–7:00 区间突破颜色（含源码「区间前 K 线一律卖方色」缺陷，照字面）开平仓，持仓 1500 分钟强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,031 笔，每笔净 −0.13%（t = −3.21） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 928 | MQL5 代码库 EA · Ravi AO（MT5 21956，下载 1,268）：AO 和 RAVI(EMA7/EMA65) 同一根一起过零开仓，止损 15 止盈 45 点 + 5/5 移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,109 笔，每笔净 −0.13%（t = −2.97） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 929 | MQL5 代码库 EA · Exp_FiboCandles（MT5 15189，下载 1,260）：FiboCandles 颜色 1→0 开多、0→1 开空，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 25,623 笔，每笔净 −0.10%（t = −3.32） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 930 | MQL5 代码库 EA · Exp_Trigger_Line（MT5 16615，下载 1,258）：线性回归终点 WT 与 LSMA 触发线交叉（等价于 WT 转向），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,499 笔，每笔净 −0.04%（t = −0.58） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 931 | MQL5 代码库 EA · Exp_JSatlCandle（MT5 16427，下载 1,253）：JSatlCandle：开盘价/收盘价各做 SATL→JJMA(5,100)，颜色翻转开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,038 笔，每笔净 +0.14%（t = 0.93） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 932 | MQL5 代码库 EA · Exp_STLMCandle（MT5 16245，下载 1,251）：STLMCandle（SATL−RSTL 再 JJMA 的开/收蜡烛）H4 转色开仓、反色平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,799 笔，每笔净 +0.08%（t = 0.54） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 933 | MQL5 代码库 EA · Exp_BrainTrend2_AbsolutelyNoLagLwma_X2MACandle_MMRec（MT5 22392，下载 1,250）：三套 H6 系统（BrainTrend2、AbsolutelyNoLagLwma、X2MACandle 颜色翻转），每套多空各一个 magic；比已测 21363 多了 X2MACandle 和分 magic；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 18,034 笔，每笔净 +0.15%（t = 1.20） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 934 | MQL5 代码库 EA · Exp_2pbIdealMA_ReOpen（MT5 16958，下载 1,248）：2pbIdeal1MA 上穿/下穿 2pbIdeal3MA（H4）；盈利加仓（每 300 个 5 位点、最多 10 次）省略，按单仓只测信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,353 笔，每笔净 +0.35%（t = 1.29） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 935 | MQL5 代码库 EA · Exp_XPeriodCandle（MT5 21119，下载 1,248）：JJMA 平滑的 5 周期蜡烛颜色转多/转空开仓、反色平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,237 笔，每笔净 +0.03%（t = 0.45） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 936 | MQL5 代码库 EA · Exp_Hans_Indicator_Cloud_System_Tm_Plus（MT5 22478，下载 1,244）：Hans 云：服务器 0–4 点区间 ±10 点突破转色开仓（M30），持仓 1500 分钟强平；和已测 22477 区别是持仓时限；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,192 笔，每笔净 −0.17%（t = −2.21） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 937 | MQL5 代码库 EA · Exp_FrAMACandle（MT5 14103，下载 1,242）：FrAMACandle：MT5 内置 iFrAMA(14) 开盘价版 vs 收盘价版颜色翻转（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,571 笔，每笔净 −0.02%（t = −0.30） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 938 | MQL5 代码库 EA · Exp_Iin_MA_Signal（MT5 21886，下载 1,242）：EMA10/SMA22 交叉箭头开仓并平反向，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 18,612 笔，每笔净 +0.05%（t = 1.18） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 939 | MQL5 代码库 EA · Exp_Karacatica（MT5 15215，下载 1,236）：Karacatica 箭头（70 根动量 + DI 方向，交替出现），H1，无箭头时按最近箭头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,043 笔，每笔净 +0.06%（t = 0.68） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 940 | MQL5 代码库 EA · Exp_FractalAMA_MBK（MT5 13644，下载 1,231）：分形自适应均线 FRAMA 与其触发线交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,245 笔，每笔净 −0.03%（t = −0.33） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 941 | MQL5 代码库 EA · Exp_XFisher_org_v1（MT5 22909，下载 1,230）：XFisher_org_v1（Fisher→JJMA 5）由降转升开多、由升转降开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,663 笔，每笔净 +0.01%（t = 0.23） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 942 | MQL5 代码库 EA · Exp_ForceTrend（MT5 18817，下载 1,226）：ForceTrend（Fisher 变换）颜色翻转开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,934 笔，每笔净 +0.09%（t = 0.67） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 943 | MQL5 代码库 EA · Exp_Stopreversal（MT5 18942，下载 1,224）：Stopreversal（0.4% 价格跟踪线翻转）箭头开仓、最近箭头反向平仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 31,932 笔，每笔净 −0.14%（t = −5.65） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 944 | MQL5 代码库 EA · Exp_UltraFatl_Duplex（MT5 22516，下载 1,224）：UltraFatl（11 条 JJMA 平滑 FATL 的多空计数）Bulls/Bears 交叉，多空两本账独立，H12；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,751 笔，每笔净 +0.24%（t = 0.70） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 945 | MQL5 代码库 EA · Exp_SilverTrend（MT5 15228，下载 1,218）：SilverTrend_Signal 箭头（9 根区间 30% 阈值的状态翻转），H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 32,096 笔，每笔净 −0.11%（t = −4.78） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 946 | MQL5 代码库 EA · Exp_DEMA_Range_Channel_Tm_Plus（MT5 21558，下载 1,203）：收盘突破 DEMA(高,14)/DEMA(低,14) 通道的颜色翻转开仓（H8），持仓最多 1920 分钟；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,453 笔，每笔净 +0.10%（t = 1.12） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 947 | MQL5 代码库 EA · Exp_X2MA_Digit_DM_361（MT5 16681，下载 1,196）：H4 ColorX2MA_Digit 定趋势，M30 ColorDM_361 颜色翻转进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,094 笔，每笔净 +0.28%（t = 1.41） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 948 | MQL5 代码库 EA · Exp_Simple_Trading_System（MT5 12581，下载 1,193）：EMA2 与收盘位置的反转箭头开仓并平反向，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 483 笔，每笔净 −0.36%（t = −0.57） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 949 | MQL5 代码库 EA · Exp_Stochastic_Histogram（MT5 14981，下载 1,190）：Stochastic_Histogram 默认 TMode=Cross：Stoch(5,3,3) 主线/信号线交叉反手（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 22,430 笔，每笔净 −0.03%（t = −0.68） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 950 | MQL5 代码库 EA · Exp_MACD-2（MT5 14400，下载 1,184）：MACD-2 云（MACD 主线/SMA 信号线）H4 交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,367 笔，每笔净 −0.01%（t = −0.09） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 951 | MQL5 代码库 EA · Exp_Sinewave2_X2（MT5 20953，下载 1,180）：Ehlers Sinewave：H6 定趋势、M30 LeadSine/Sine 交叉顺势进场；源码 0.001 价格阈值换成 10 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,265 笔，每笔净 −0.37%（t = −2.19） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 952 | MQL5 代码库 EA · Exp_Stochastic_Chaikins_Volatility（MT5 18040，下载 1,179）：Stochastic_Chaikins_Volatility（SMA10 振幅的 5 根随机值→JJMA5）由降转升开多（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,131 笔，每笔净 −0.08%（t = −2.27） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 953 | MQL5 代码库 EA · Exp_CandlesticksBW_Tm（MT5 20905，下载 1,175）：CandlesticksBW（AO、AC 同向）H4 转色开仓，每天服务器 23:59 强平；和已测 16081 区别是 23:59 强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,682 笔，每笔净 −0.03%（t = −0.86） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 954 | MQL5 代码库 EA · Exp_TDI-2_ReOpen（MT5 17455，下载 1,174）：TDI-2 的 Direct 线穿越 TDI 线，H4；同向加仓部分按单仓不做；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,841 笔，每笔净 +0.20%（t = 0.63） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 955 | MQL5 代码库 EA · Exp_BrainTrend2_AbsolutelyNoLagLwma（MT5 21210，下载 1,168）：BrainTrend2 颜色 + LWMA(LWMA) 颜色两套、4 个 magic；与已测 21363 规则相同但周期 H4、止损止盈 100/200（21363 是 H6、200/500）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 20,990 笔，每笔净 +0.00%（t = 0.03） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 956 | MQL5 代码库 EA · Exp_NRTR_extr（MT5 15248，下载 1,167）：NRTR_extr（10 根平均振幅比例的跟踪线）H1 翻转箭头反手；dK 按振幅÷价格换算；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 39,574 笔，每笔净 −0.14%（t = −6.79） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 957 | MQL5 代码库 EA · Exp_SilverTrend_CrazyChart（MT5 20885，下载 1,167）：SilverTrend_CrazyChart：A 线上穿自身滞后 8 根的值开多，反之开空（H1）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,745 笔，每笔净 −0.07%（t = −2.55） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 958 | MQL5 代码库 EA · Exp_AroonOscillatorSignAlert（MT5 15950，下载 1,162）：Aroon 振荡器上穿 −50 买、下穿 +50 卖（箭头型），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,356 笔，每笔净 −0.09%（t = −0.77） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 959 | MQL5 代码库 EA · Exp_Fractal_RSI（MT5 16938，下载 1,159）：Fractal_RSI（分形维数调节周期的 RSI）上穿 40 开多、下穿 60 开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,430 笔，每笔净 −0.35%（t = −1.47） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 960 | MQL5 代码库 EA · Exp_CGOscillator_X2（MT5 17666，下载 1,158）：H6 CG 振荡器定趋势，M30 CG 穿越信号线进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,376 笔，每笔净 +0.00%（t = 0.05） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 961 | MQL5 代码库 EA · Exp_PercentageCrossover（MT5 18323，下载 1,158）：PercentageCrossover(1%) H4 转色反手，每天服务器 23:59 强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 11,703 笔，每笔净 −0.20%（t = −4.61） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 962 | MQL5 代码库 EA · Exp_BykovTrend（MT5 15187，下载 1,145）：BykovTrend（WPR9 过 −30/−70 的状态翻转箭头）H1 反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 32,104 笔，每笔净 −0.11%（t = −4.79） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 963 | MQL5 代码库 EA · Exp_ttm-trend_ReOpen（MT5 17654，下载 1,145）：ttm-trend（Heikin-Ashi + 实体内含继承颜色）颜色翻转开仓（H4）；盈利加仓省略，按单仓只测信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 25,073 笔，每笔净 −0.10%（t = −3.50） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 964 | MQL5 代码库 EA · Exp_Skyscraper_Fix_Duplex（MT5 22298，下载 1,145）：Skyscraper_Fix 买卖箭头开仓、反向趋势线出现平仓，多空两本账，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,032 笔，每笔净 −0.14%（t = −1.37） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 965 | MQL5 代码库 EA · Exp_Instantaneous_TrendFilter（MT5 13823，下载 1,139）：Ehlers 瞬时趋势线与 Trigger 交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,585 笔，每笔净 +0.17%（t = 1.78） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 966 | MQL5 代码库 EA · Exp_Rj_SlidingRangeRj_Digit_System_Tm_Plus（MT5 21557，下载 1,138）：收盘突破滑动高低区间（取整 10 点）颜色转多/转空开仓，持仓 1920 分钟强平，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,197 笔，每笔净 −0.07%（t = −0.54） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 967 | MQL5 代码库 EA · Exp_Daniella（MT5 19501，下载 1,135）：Daniella：ATR15 局部低点拐头时按 K 线阴阳出箭头，最近箭头反向平仓（H1）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 32,680 笔，每笔净 −0.19%（t = −7.98） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 968 | MQL5 代码库 EA · Exp_WPRSIsignal（MT5 15240，下载 1,130）：WPR27 穿 −20/−80 加 RSI27 过滤的箭头开仓并平反向，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,450 笔，每笔净 +0.11%（t = 1.11） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 969 | MQL5 代码库 EA · Exp_XFatlXSatlCloud（MT5 18134，下载 1,130）：XFATL / XSATL（JJMA 平滑）交叉，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,702 笔，每笔净 +0.10%（t = 0.53） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 970 | MQL5 代码库 EA · Exp_ColorZeroLAG_MA（MT5 13194，下载 1,124）：ZeroLAG MA（SMA12/JJMA5）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,873 笔，每笔净 −0.02%（t = −0.56） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 971 | MQL5 代码库 EA · Exp_XHullTrend_Digit（MT5 22117，下载 1,124）：XHullTrend_Digit（LWMA Hull 线和其平滑线，按 10 点取整）H8 交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,130 笔，每笔净 +0.05%（t = 0.26） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 972 | MQL5 代码库 EA · Exp_BalanceOfPower_Histogram（MT5 16214，下载 1,118）：T3 平滑的 Balance of Power 转向，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,500 笔，每笔净 −0.00%（t = −0.03） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 973 | MQL5 代码库 EA · Exp_X2MA_JFatl（MT5 16665，下载 1,112）：双周期：H4 ColorX2MA(SMA12→JJMA5) 定趋势，M30 ColorJFatl(5,100) 颜色翻转进场；趋势反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,434 笔，每笔净 +0.25%（t = 1.71） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 974 | MQL5 代码库 EA · Exp_Stalin（MT5 15234，下载 1,109）：Stalin（EMA14/21 交叉 + RSI17 过 50，5 位报价下 1 点确认）H1 箭头反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,036 笔，每笔净 +0.03%（t = 0.50） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 975 | MQL5 代码库 EA · Exp_ColorHMA（MT5 13715，下载 1,108）：HMA(13) 斜率转折，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,291 笔，每笔净 +0.02%（t = 0.14） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 976 | MQL5 代码库 EA · Exp_SlopeDirectionLine（MT5 11254，下载 1,106）：SlopeDirectionLine（Hull 式 LWMA12/6 → SMA3）颜色翻转开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,470 笔，每笔净 +0.08%（t = 1.24） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 977 | MQL5 代码库 EA · Exp_RVIDiff（MT5 16222，下载 1,106）：T3 平滑的 RVI 主线减信号线转向，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,271 笔，每笔净 −0.23%（t = −1.79） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 978 | MQL5 代码库 EA · Exp_EMA-Crossover_Signal（MT5 13588，下载 1,105）：EMA-Crossover_Signal（LWMA5/6 交叉后再确认一根）H4 箭头反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,220 笔，每笔净 −0.04%（t = −0.56） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 979 | MQL5 代码库 EA · Exp_iRSISign（MT5 15764，下载 1,104）：RSI14 上穿 30 / 下穿 70 箭头开仓并平反向，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,611 笔，每笔净 −0.93%（t = −3.80） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 980 | MQL5 代码库 EA · Exp_XAng_Zad_C_Tm_MMRec（MT5 21654，下载 1,104）：XAng_Zad_C 两条 JJMA 线交叉，H4，多空分 magic，服务器 23:59 强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,253 笔，每笔净 −0.10%（t = −1.84） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 981 | MQL5 代码库 EA · Exp_HLRSign（MT5 12573，下载 1,101）：HLRSign MODE_OUT：HLR(40) 跌出 80 / 升出 20 的箭头开仓，最近箭头反向平仓（H1）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 7,656 笔，每笔净 −0.50%（t = −4.60） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 982 | MQL5 代码库 EA · Exp_Ichimoku_Osc（MT5 13788，下载 1,095）：JJMA 平滑的一目振荡器（收盘−SpanB−(Tenkan−Kijun)）转向，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,747 笔，每笔净 +0.02%（t = 0.20） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 983 | MQL5 代码库 EA · Exp_Dots（MT5 14270，下载 1,092）：Dots（NonLagMA，长度 10）颜色翻转开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 20,138 笔，每笔净 +0.02%（t = 0.48） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 984 | MQL5 代码库 EA · Exp_ExchangePrice（MT5 11372，下载 1,084）：ExchangePrice（96 根和 288 根动量比较）H8 交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,166 笔，每笔净 −0.38%（t = −1.61） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 985 | MQL5 代码库 EA · Exp_CandleStop_System_Tm_Plus（MT5 21541，下载 1,078）：CandleStop_System：收盘突破前 5~9 根最高/最低的颜色翻转开仓（H8），持仓最多 1920 分钟；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,257 笔，每笔净 −0.09%（t = −0.66） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 986 | MQL5 代码库 EA · Exp_Skyscraper_Fix_ColorAML（MT5 22346，下载 1,078）：Skyscraper 颜色线 + ColorAML 颜色两套、4 个 magic，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,262 笔，每笔净 −0.11%（t = −1.19） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 987 | MQL5 代码库 EA · Exp_ColorX2MA_X2（MT5 21001，下载 1,077）：ColorX2MA 双周期：H6 斜率定趋势平反向，M30 转色顺趋势开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,227 笔，每笔净 +0.30%（t = 1.27） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 988 | MQL5 代码库 EA · Exp_WAMI_Cloud_X2（MT5 21092，下载 1,076）：H6 WAMI 定趋势，M30 WAMI 穿越信号线进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,762 笔，每笔净 +0.03%（t = 0.19） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 989 | MQL5 代码库 EA · Exp_BykovTrend_ColorX2MA_MMRec（MT5 21359，下载 1,073）：与已测 21216 同指标同规则，但周期 H2、止盈 250 点（21216 是 H4、200），参数不同按规则要测；MMRec 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,326 笔，每笔净 −0.01%（t = −0.15） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 990 | MQL5 代码库 EA · Exp_ForexProfitBoost_2nb（MT5 12711，下载 1,070）：ForexProfitBoost_2nb 云 = H6 上 EMA7/SMA21 交叉反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,301 笔，每笔净 +0.18%（t = 0.86） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 991 | MQL5 代码库 EA · Exp_ColorRsiMACD（MT5 15753，下载 1,070）：ColorRsiMACD 默认 MACDdisposition：RSI 的 T3 MACD 穿 JJMA 信号线反手（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,140 笔，每笔净 −0.01%（t = −0.12） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 992 | MQL5 代码库 EA · Exp_PChannel_System（MT5 15906，下载 1,066）：价格通道（20 根，右移 2）突破颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,229 笔，每笔净 +0.21%（t = 0.61） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 993 | MQL5 代码库 EA · Exp_CenterOfGravityCandle（MT5 16786，下载 1,062）：重心蜡烛（SMA×LWMA 再 SMA3）颜色转多/转空，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,444 笔，每笔净 +0.17%（t = 1.30） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 994 | MQL5 代码库 EA · Exp_ColorXDerivative（MT5 21054，下载 1,060）：ColorXDerivative（34 根价格导数 JJMA 平滑）H12 变色开仓/平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,746 笔，每笔净 −0.04%（t = −0.25） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 995 | MQL5 代码库 EA · Exp_Ang_Zad_C_Tm_MMRec（MT5 21439，下载 1,060）：Ang_Zad_C(4) 两条线交叉开仓（H12），多空两个魔术号；交易时段到 23:59 → 每天服务器 23:59 平仓；MMRec 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,937 笔，每笔净 +0.02%（t = 0.26） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 996 | MQL5 代码库 EA · Exp_PA_Oscillator（MT5 14344，下载 1,056）：PA 振荡器（MACD 的一阶差分）变号，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,606 笔，每笔净 +0.09%（t = 1.07） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 997 | MQL5 代码库 EA · Exp_Donchian_Channels_System（MT5 15900，下载 1,055）：唐奇安 20（外扩 2%、右移 2 根）收盘突破颜色开仓、反向突破平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,151 笔，每笔净 +0.24%（t = 0.69） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 998 | MQL5 代码库 EA · Exp_FisherTransform_X2（MT5 16947，下载 1,050）：FisherTransform 双周期：H6 Fisher/信号线定趋势平反向，M30 交叉顺趋势开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,183 笔，每笔净 +0.08%（t = 1.16） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 999 | MQL5 代码库 EA · Exp_Trend_Intensity_Index（MT5 21828，下载 1,050）：Trend_Intensity_Index(60,30) 进入 >80 开多、进入 <20 开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,098 笔，每笔净 +0.17%（t = 0.34） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1000 | MQL5 代码库 EA · Exp_Sidus（MT5 15227，下载 1,049）：Sidus：LWMA5/LWMA8 交叉或 LWMA8/EMA28 交叉箭头，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 51,461 笔，每笔净 −0.14%（t = −9.64） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1001 | MQL5 代码库 EA · Exp_ASCtrend（MT5 15186，下载 1,036）：ASCtrend（WPR 自适应周期）反转箭头开仓并平反向，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,407 笔，每笔净 −0.08%（t = −2.74） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1002 | MQL5 代码库 EA · Exp_FatlMacd（MT5 13626，下载 1,034）：FatlMacd（收盘−FATL 再 T3）H12 斜率转折反手；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,633 笔，每笔净 +0.03%（t = 0.25） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1003 | MQL5 代码库 EA · Exp_Color_QEMA_Envelopes_Digit_System（MT5 18746，下载 1,034）：收盘突破上一根 QEMA(50) ±0.1% 包络的颜色翻转开仓（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,700 笔，每笔净 −0.01%（t = −0.25） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1004 | MQL5 代码库 EA · Exp_XPeriodCandle_X2（MT5 21144，下载 1,025）：XPeriodCandle：H6 颜色定趋势、M30 颜色转向顺势进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,447 笔，每笔净 +0.01%（t = 0.12） | [mql5_codebase_p2batch3_failureprove · r129](https://github.com/runningshark/mql5_codebase_p2batch3_failureprove/tree/master/r129/) |
| 1005 | MQL5 代码库 EA · Exp_Karpenko（MT5 11247，下载 1,022）：Karpenko 通道：H4 最高价是否高于 SMA144 定多空，转向时开仓、反向状态平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,900 笔，每笔净 +0.07%（t = 0.47） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1006 | MQL5 代码库 EA · Exp_TrendlessAG_Hist（MT5 12586，下载 1,016）：TrendlessAG_Hist（DiNapoli 无趋势振荡器，600 根分位数归一化 + JJMA）斜率转折，H12；EA 的 OnInit 误写 INIT_FAILED，按原意修复；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,895 笔，每笔净 +0.07%（t = 0.72） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1007 | MQL5 代码库 EA · Exp_Skyscraper_Fix_ColorAML_X2MACandle_MMRec（MT5 22391，下载 1,013）：Skyscraper_Fix、ColorAML、X2MACandle 三套颜色系统各自多空两本账，H4（A/B 同 22346，C 同 22392 的 C 但周期不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 19,572 笔，每笔净 −0.03%（t = −0.34） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1008 | MQL5 代码库 EA · Exp_AbsolutelyNoLagLwma_Digit_NN3_MMRec（MT5 21420，下载 1,009）：AbsolutelyNoLagLwma_Digit 颜色翻转，三套系统 H12/H4/H2 各自止损止盈，多空各一个 magic；MMRec 忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 29,868 笔，每笔净 +0.09%（t = 1.26） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1009 | MQL5 代码库 EA · Exp_Trading_Channel_Index（MT5 21829，下载 1,009）：Trading_Channel_Index（源码 bug 使 TCI = SMA30(±66.7)）：H4 颜色进入 >50 开多、<−50 开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 954 笔，每笔净 −0.07%（t = −0.13） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1010 | MQL5 代码库 EA · Exp_ColorZerolagMomentum_X2（MT5 16981，下载 1,008）：ColorZerolagMomentum 五周期动量加权：H6 快慢线定趋势，M30 快慢线交叉顺势进场；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,192 笔，每笔净 +0.14%（t = 0.95） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1011 | MQL5 代码库 EA · Exp_XRSIDeMarker_Histogram（MT5 20741，下载 1,008）：XRSIDeMarker（RSI 与 DeMarker 平均再 SMA5）斜率转折开平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,587 笔，每笔净 +0.03%（t = 0.60） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1012 | MQL5 代码库 EA · Exp_JFatlCandle_MMRec（MT5 22300，下载 1,008）：JFatlCandle（开/收两条 JJMA 平滑 FATL）颜色切换开平，多空两本账，H12；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,987 笔，每笔净 +0.05%（t = 0.35） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1013 | MQL5 代码库 EA · Exp_EMA_Prediction（MT5 13589，下载 1,005）：EMA_Prediction 箭头（收盘穿 EMA2 且同向 K 线），H6，反向箭头/最近箭头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,121 笔，每笔净 −0.05%（t = −1.39） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1014 | MQL5 代码库 EA · Exp_MA_Rounding_Candle_MMRec（MT5 22116，下载 1,003）：MA_Rounding_Candle（取整 SMA12 蜡烛）颜色变多/变空开仓，多空两个 magic 独立，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,301 笔，每笔净 +0.09%（t = 1.64） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1015 | MQL5 代码库 EA · Exp_BlauErgodicMDI_Tm（MT5 21013，下载 1,002）：BlauErgodicMDI（EMA 三级平滑）H4 柱转向开仓，服务器 23:59 全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,363 笔，每笔净 −0.05%（t = −1.51） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1016 | MQL5 代码库 EA · Exp_AverageChangeCandle（MT5 20751，下载 1,001）：AverageChangeCandle（(价/LWMA12)^5 再 JJMA）颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 20,650 笔，每笔净 +0.01%（t = 0.28） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1017 | MQL5 代码库 EA · Exp_ColorSchaffJCCXTrendCycle_MMRec_Duplex（MT5 22219，下载 997）：ColorSchaffJCCXTrendCycle：STC 穿越 0 开仓、反号平仓，多空两套独立，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,621 笔，每笔净 −0.18%（t = −1.00） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1018 | MQL5 代码库 EA · Exp_i-CAi（MT5 15979，下载 996）：i-CAi（Corrected Average）H4 线转向开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,744 笔，每笔净 +0.33%（t = 1.10） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1019 | MQL5 代码库 EA · Exp_BrainTrend2_V2_Duplex（MT5 20866，下载 994）：BrainTrend2_V2 颜色，多空两本账，H4；开空条件 >0 照字面；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,353 笔，每笔净 −0.02%（t = −0.37） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1020 | MQL5 代码库 EA · Exp_2XMA_Ichimoku_Oscillator（MT5 20739，下载 986）：2XMA_Ichimoku_Oscillator 方向由降转升/由升转降开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,375 笔，每笔净 +0.12%（t = 0.76） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1021 | MQL5 代码库 EA · Exp_ColorZerolagRVI（MT5 13195，下载 985）：ColorZerolagRVI 五周期 RVI 加权：H4 快线穿慢线；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,298 笔，每笔净 +0.14%（t = 1.17） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1022 | MQL5 代码库 EA · Exp_JBrainTrend1Stop_ReOpen（MT5 16894，下载 979）：JBrainTrend1Stop 多空止损线切换，H4；ReOpen 同向加仓省略，只测信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,589 笔，每笔净 −0.05%（t = −0.39） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1023 | MQL5 代码库 EA · Exp_XROC2_VG_X2（MT5 18526，下载 976）：H6 XROC2_VG 快慢线定趋势 + M30 快慢线交叉顺势开仓（X2 型）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,185 笔，每笔净 −0.19%（t = −1.58） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1024 | MQL5 代码库 EA · Exp_ColorXTRIX_Histogram（MT5 15491，下载 974）：ColorXTRIX（JJMA 三重平滑的对数 TRIX）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 17,787 笔，每笔净 +0.04%（t = 0.67） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1025 | MQL5 代码库 EA · Exp_ColorMETRO_XRSX（MT5 14546，下载 973）：ColorMETRO_XRSX 快慢阶梯线交叉，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,978 笔，每笔净 +0.17%（t = 1.08） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1026 | MQL5 代码库 EA · Exp_SilverTrend_ColorJFatl_Digit_MMRec（MT5 21361，下载 973）：SilverTrend（H6）+ ColorJFatl_Digit（H6）两套信号各自多空 magic 四本账；MMRec 手数管理忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,315 笔，每笔净 +0.09%（t = 0.77） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1027 | MQL5 代码库 EA · Exp_ColorXvaMA_Digit（MT5 16341，下载 972）：ColorXvaMA_Digit（EMA15 外推 + JJMA，按 10 点取整）颜色切换，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,570 笔，每笔净 −0.14%（t = −1.03） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1028 | MQL5 代码库 EA · Exp_ForecastOscilator（MT5 13636，下载 968）：Forecast Oscillator 与其 T3 信号线交叉箭头（H12），反向箭头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,443 笔，每笔净 −0.25%（t = −1.45） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1029 | MQL5 代码库 EA · Exp_MomentumCandleSign（MT5 14250，下载 967）：MomentumCandleSign 开/收动量交叉箭头，H12；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,621 笔，每笔净 −0.09%（t = −1.56） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1030 | MQL5 代码库 EA · Exp_RSI_Histogram（MT5 14951，下载 965）：RSI14 升破 60 开多、跌破 40 开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,326 笔，每笔净 +0.33%（t = 1.02） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1031 | MQL5 代码库 EA · Exp_XMA_Range_Channel（MT5 14234，下载 964）：XMA_Range_Channel：收盘刚站上 SMA7(高) 开多、刚跌破 SMA7(低) 开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,642 笔，每笔净 −0.04%（t = −0.38） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1032 | MQL5 代码库 EA · Exp_XDidi_Index_Cloud_Duplex（MT5 19647，下载 964）：XDidi 指数（SMA3/SMA8 与 SMA20/SMA8）交叉，多空两本账，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,524 笔，每笔净 +0.20%（t = 1.77） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1033 | MQL5 代码库 EA · Exp_SilverTrend_ColorJFatl_Digit（MT5 21214，下载 964）：SilverTrend 颜色 + ColorJFatl_Digit 颜色两套系统，各自多空两本账，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,490 笔，每笔净 −0.00%（t = −0.05） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1034 | MQL5 代码库 EA · Exp_ColorJSatl_Digit（MT5 16408，下载 962）：ColorJSatl_Digit（SATL→JJMA 取整）H4 颜色转向开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,341 笔，每笔净 −0.05%（t = −0.22） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1035 | MQL5 代码库 EA · Exp_MaChannel（MT5 15619，下载 961）：MaChannel（T3 高低价通道，源码下轨也 +Renge，照字面）箭头开仓、趋势线平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 9,254 笔，每笔净 −0.39%（t = −4.08） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1036 | MQL5 代码库 EA · Exp_PercentageCrossoverChannel_System（MT5 18422，下载 961）：PercentageCrossoverChannel_System（1% 棘轮通道突破颜色），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,866 笔，每笔净 −0.06%（t = −0.92） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1037 | MQL5 代码库 EA · Exp_Delta_WPR（MT5 16512，下载 958）：Delta_WPR（WPR14 与 WPR30 相对 −50）颜色变化开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,076 笔，每笔净 +0.15%（t = 0.94） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1038 | MQL5 代码库 EA · Exp_SSL_NRTR_Tm_Plus（MT5 22118，下载 957）：SSL_NRTR（T3 高低价通道）H8 颜色转向开仓，持仓满 1920 分钟平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,939 笔，每笔净 −0.06%（t = −0.56） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1039 | MQL5 代码库 EA · Exp_ATR_Normalize_Histogram（MT5 20830，下载 955）：ATR_Normalize_Histogram 进入 >60 / <40 区开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,885 笔，每笔净 +0.48%（t = 1.26） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1040 | MQL5 代码库 EA · Exp_XROC2_VG_Tm（MT5 18524，下载 953）：XROC2_VG 两条平滑动量线交叉（H4），服务器 23:59 全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,327 笔，每笔净 −0.16%（t = −3.70） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1041 | MQL5 代码库 EA · Exp_UltraAbsolutelyNoLagLwma（MT5 21048，下载 952）：UltraAbsolutelyNoLagLwma（11 条 JJMA 上升条数的多空力量）颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,158 笔，每笔净 +0.02%（t = 0.12） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1042 | MQL5 代码库 EA · Exp_VolatilityQuality（MT5 14312，下载 950）：VolatilityQuality（LWMA5 累计 VQ）颜色翻转开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,470 笔，每笔净 −0.02%（t = −0.24） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1043 | MQL5 代码库 EA · 一个用Dxdcn的EA模板改编的EA  仅供参考（MT4 7810，下载 949）：GMMA 长短均线组排列顺势 + 回调进场（H1），40/400 点止损止盈 + 50 点移动止损；最多 3 单加仓按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,928 笔，每笔净 +0.02%（t = 0.28） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1044 | MQL5 代码库 EA · Exp_X2MACandle_MMRec（MT5 22311，下载 947）：X2MACandle 颜色翻转，H6，Buy/Sell 两个 magic；与已测 22392 组合版不同（单系统、止损 100/200）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,162 笔，每笔净 +0.04%（t = 0.20） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1045 | MQL5 代码库 EA · Exp_AbsolutelyNoLagLwma（MT5 20794，下载 946）：AbsolutelyNoLagLwma（LWMA7 两次）颜色切换，单周期 H4（20976 是 X2 版）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,763 笔，每笔净 +0.02%（t = 0.17） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1046 | MQL5 代码库 EA · Exp_ColorSchaffJJRSXTrendCycle_MMRec_Duplex（MT5 22221，下载 945）：ColorSchaffJJRSXTrendCycle：STC 穿越 0 开仓、反号平仓，多空两套独立，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,832 笔，每笔净 +0.13%（t = 0.53） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1047 | MQL5 代码库 EA · Exp_Open_Oscillator_Cloud_MMRec（MT5 21610，下载 943）：Open_Oscillator_Cloud 云转色（H1），多空 magic 两本账；MMRec 忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,386 笔，每笔净 +0.05%（t = 0.86） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1048 | MQL5 代码库 EA · Exp_ColorZerolagTriXOSMA（MT5 13221，下载 940）：ColorZerolagTriXOSMA（5 条 TRIX 加权 + 两级指数平滑）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,434 笔，每笔净 +0.05%（t = 0.35） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1049 | MQL5 代码库 EA · Exp_ColorMETRO_Stochastic（MT5 14463，下载 937）：随机指标信号线的 METRO 快慢阶梯线交叉，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,987 笔，每笔净 −0.16%（t = −1.27） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1050 | MQL5 代码库 EA · Exp_Fisher_org_v1_Sign（MT5 15887，下载 932）：Fisher_org_v1_Sign：Fisher 上穿 −1.5 买箭头、下穿 +1.5 卖箭头，箭头型，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,634 笔，每笔净 −0.29%（t = −1.58） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1051 | MQL5 代码库 EA · Exp_ColorZerolagDeMarker（MT5 14065，下载 927）：ZerolagDeMarker 快线（5 个 DeMarker 加权）与慢线（递推平滑）交叉，H3；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,075 笔，每笔净 −0.04%（t = −0.75） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1052 | MQL5 代码库 EA · Exp_PriceChannel_Stop（MT5 15222，下载 927）：PriceChannel_Stop 趋势翻转信号点开仓、趋势状态平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 31,969 笔，每笔净 −0.16%（t = −7.31） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1053 | MQL5 代码库 EA · Exp_LSMA_Angle（MT5 14046，下载 926）：LSMA_Angle 角度超阈值颜色，H1；1/_Point 换成 10/P；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,099 笔，每笔净 +0.07%（t = 0.96） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1054 | MQL5 代码库 EA · Exp_XWAMI_NN3_MMRec（MT5 21660，下载 926）：XWAMI 主线/信号线交叉，H8/H4/H1 三套参数各自多空 magic 六本账；MMRec 忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 49,387 笔，每笔净 −0.20%（t = −6.32） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1055 | MQL5 代码库 EA · Exp_FisherCyberCycle（MT5 12528，下载 925）：FisherCyberCycle 与触发线（上一根）交叉，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,826 笔，每笔净 −0.23%（t = −2.07） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1056 | MQL5 代码库 EA · Exp_iStochKomposter（MT5 15781，下载 925）：随机指标主线上穿 30 / 下穿 70 箭头开仓，回溯最近箭头平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 30,354 笔，每笔净 −0.23%（t = −7.40） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1057 | MQL5 代码库 EA · Exp_CenterOfGravityOSMA（MT5 13215，下载 924）：CenterOfGravityOSMA 斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,549 笔，每笔净 −0.03%（t = −0.58） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1058 | MQL5 代码库 EA · Exp_ColorMETRO_WPR（MT5 14495，下载 923）：ColorMETRO_WPR（StepWPR 快慢线）交叉，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,783 笔，每笔净 +0.03%（t = 0.51） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1059 | MQL5 代码库 EA · Exp_ColorXPWMA_Digit_NN3_MMRec（MT5 21794，下载 923）：ColorXPWMA_Digit（收盘 SMA5 取整）颜色三套系统：H8/H4/H1，止损止盈各不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 38,050 笔，每笔净 −0.02%（t = −0.30） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1060 | MQL5 代码库 EA · Exp_Delta_RSI（MT5 16487，下载 921）：Delta_RSI：RSI50>50 且 RSI14>RSI50 开多，对称开空（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,260 笔，每笔净 +0.31%（t = 1.39） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1061 | MQL5 代码库 EA · Exp_FineTuningMA（MT5 13628，下载 920）：FineTuningMA（默认等于典型价 SMA10）转向开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,008 笔，每笔净 +0.04%（t = 0.56） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1062 | MQL5 代码库 EA · Exp_BinaryWave_StDev（MT5 15327，下载 920）：BinaryWave_StDev：7 指标投票 JJMA 平滑，差分超 1.5σ 开仓、wave 方向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,919 笔，每笔净 −0.03%（t = −0.51） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1063 | MQL5 代码库 EA · Exp_XWAMI_MMRec（MT5 21627，下载 918）：XWAMI（T3+三级 JJMA 平滑的动量）两条线交叉，多空两个 magic 独立，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 36,010 笔，每笔净 −0.23%（t = −8.52） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1064 | MQL5 代码库 EA · Exp_3LineBreak（MT5 15185，下载 917）：3LineBreak 三线突破转向（H12）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,051 笔，每笔净 +0.08%（t = 0.53） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1065 | MQL5 代码库 EA · Exp_MA_Rounding_Candle（MT5 14095，下载 916）：MA_Rounding_Candle 颜色翻转，H4；MaRound 50 points 换成 5×P；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,156 笔，每笔净 +0.15%（t = 1.41） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1066 | MQL5 代码库 EA · Exp_DiNapoliStochastic（MT5 13547，下载 912）：DiNapoli 随机指标主线/信号线交叉（H6）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,162 笔，每笔净 +0.14%（t = 1.84） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1067 | MQL5 代码库 EA · Exp_i-CAi_StDev（MT5 16015，下载 910）：i-CAi_StDev 线增量超过 1.5 倍标准差开仓、线转向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,761 笔，每笔净 +0.41%（t = 1.40） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1068 | MQL5 代码库 EA · Exp_DarvasBoxes_System（MT5 15907，下载 909）：DarvasBoxes_System：收盘突破 2 根前箱顶/箱底的颜色变化开仓（箱体 5 根一循环），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,616 笔，每笔净 −0.02%（t = −0.29） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1069 | MQL5 代码库 EA · Exp_TSICloud（MT5 15657，下载 908）：TSICloud（TSI 与上一根 TSI 交叉）翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,637 笔，每笔净 −0.13%（t = −2.14） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1070 | MQL5 代码库 EA · Exp_NRTR_ATR_STOP_Tm（MT5 19343，下载 908）：NRTR_ATR_STOP 箭头（H1）；和已测 18448 同指标同规则，但多了 TimeTrade（服务器 23:59 全平），按规定照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,401 笔，每笔净 −0.04%（t = −0.69） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1071 | MQL5 代码库 EA · Exp_ColorXMACDCandle（MT5 14980，下载 904）：ColorXMACDCandle（开、收各自 T3 MACD 蜡烛）颜色 2/0 开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,952 笔，每笔净 +0.10%（t = 1.16） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1072 | MQL5 代码库 EA · Exp_ColorX2MA_Digit（MT5 15792，下载 902）：ColorX2MA_Digit 单独 H4 颜色转向开仓（16681 里只当 H4 趋势过滤，规则不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,684 笔，每笔净 +0.02%（t = 0.12） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1073 | MQL5 代码库 EA · Exp_NRTR（MT5 15245，下载 899）：NRTR（收盘版）翻转箭头开仓、趋势线平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 44,121 笔，每笔净 −0.16%（t = −9.22） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1074 | MQL5 代码库 EA · Exp_Bear_Bulls_Power（MT5 16428，下载 899）：Bear_Bulls_Power（中价−SMA12 再 JJMA）斜率颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,232 笔，每笔净 −0.02%（t = −0.48） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1075 | MQL5 代码库 EA · Exp_i_Trend（MT5 13777，下载 897）：i_Trend（收−布林中线 与 −(H+L−2EMA13)）交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,336 笔，每笔净 +0.05%（t = 0.74） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1076 | MQL5 代码库 EA · Exp_MACDCandle（MT5 14383，下载 896）：MACDCandle（开/收的 MACD 信号线比较）颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,069 笔，每笔净 +0.00%（t = 0.01） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1077 | MQL5 代码库 EA · Exp_AbsolutelyNoLagLwma_Range_Channel_Tm_Plus（MT5 21540，下载 895）：LWMA 双重平滑高低价通道突破颜色开仓，持仓 960 分钟强平，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,158 笔，每笔净 −0.00%（t = −0.09） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1078 | MQL5 代码库 EA · Exp_i-SpectrAnalysis_WPR（MT5 16117，下载 894）：i-SpectrAnalysis_WPR（129 根 WPR 的 DCT 低通，每根重算）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,113 笔，每笔净 −0.19%（t = −1.04） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1079 | MQL5 代码库 EA · Exp_KalmanFilterCandle（MT5 14384，下载 893）：KalmanFilterCandle（开收两条卡尔曼滤波）颜色转向（H4）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,602 笔，每笔净 +0.09%（t = 1.10） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1080 | MQL5 代码库 EA · Exp_NonLagDot（MT5 15221，下载 892）：NonLagDot 趋势颜色翻转，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 31,863 笔，每笔净 −0.11%（t = −4.42） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1081 | MQL5 代码库 EA · Exp_Loco（MT5 14425，下载 891）：Loco（0.1% 阶梯线）颜色切换，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,018 笔，每笔净 −0.04%（t = −1.00） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1082 | MQL5 代码库 EA · Exp_ColorJJRSX_Tm_Plus（MT5 19666，下载 882）：ColorJJRSX 转向（H4），持仓满 240 分钟平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 16,299 笔，每笔净 −0.16%（t = −7.74） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1083 | MQL5 代码库 EA · Exp_KWAN_NRP（MT5 20667，下载 882）：KWAN_NRP（Stoch×RSI/Momentum 再 SMA3）颜色升/降变化开仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 68,753 笔，每笔净 −0.18%（t = −14.15） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1084 | MQL5 代码库 EA · Exp_derivative（MT5 13916，下载 880）：derivative（加权价 34 根差分）穿越 0 开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,986 笔，每笔净 +0.09%（t = 0.80） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1085 | MQL5 代码库 EA · Exp_Chaikin_Volatility_Stochastic（MT5 15780，下载 880）：Chaikin 波动率随机值的 LWMA 由降转升/由升转降开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 25,094 笔，每笔净 −0.12%（t = −3.66） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1086 | MQL5 代码库 EA · Exp_CaudateXPeriodCandle_Tm_Plus（MT5 21118，下载 880）：CaudateXPeriodCandle 影线颜色状态型开平仓 + 持仓 480 分钟平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,189 笔，每笔净 −0.06%（t = −1.84） | [mql5_codebase_p2batch4_failureprove · r130](https://github.com/runningshark/mql5_codebase_p2batch4_failureprove/tree/master/r130/) |
| 1087 | MQL5 代码库 EA · Exp_FatlSatlOsma（MT5 12579，下载 876）：FatlSatlOsma（FATL39−SATL65）H12 拐点：由降转升开多、由升转降开空，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,632 笔，每笔净 +0.02%（t = 0.21） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1088 | MQL5 代码库 EA · Exp_Stopreversal_Tm（MT5 19425，下载 875）：Stopreversal（0.4% 价格跟踪线翻转）箭头开仓、最近箭头反向平仓，H1；TimeTrade 默认 0:00–23:59 → 服务器 23:59 强平（和已测 18942 的 H4、无时段不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 95,056 笔，每笔净 −0.14%（t = −16.65） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1089 | MQL5 代码库 EA · Exp_KalmanFilter（MT5 13895，下载 874）：KalmanFilter（H3）速度 V 的正负颜色：转正开多/转负开空（源码 CopyBuffer 下标错位，用第 j−1、j−2 根颜色，照字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,744 笔，每笔净 +0.15%（t = 0.76） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1090 | MQL5 代码库 EA · Exp_RangeExpansionIndex（MT5 12529，下载 873）：REI(8) H8；Dn_Indicator_level 为 uint 的 bug 照字面：只剩 REI 从≥60 跌破 60 开空、≥60 平空，没有多单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 994 笔，每笔净 −0.47%（t = −0.97） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1091 | MQL5 代码库 EA · Exp_Laguerre（MT5 15165，下载 873）：ColorLaguerre（γ0.7，85/50/15）颜色 2→1 开多、1→2 开空，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 39,855 笔，每笔净 −0.09%（t = −4.73） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1092 | MQL5 代码库 EA · Exp_ColorXCCXCandle（MT5 14260，下载 872）：ColorXCCXCandle（开/收两条 JJMA+T3 的 XCCX）颜色变 2 开多、变 0 开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,428 笔，每笔净 −0.03%（t = −0.27） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1093 | MQL5 代码库 EA · Exp_iCCI_NR（MT5 14475，下载 871）：iCCI_NR（JJMA 平滑 CCI，±100）颜色进入 0/4 开仓，前一根颜色平反向（照字面），H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,428 笔，每笔净 −0.02%（t = −0.13） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1094 | MQL5 代码库 EA · Exp_ColorJFatl_Digit_Tm_Plus（MT5 19653，下载 871）：ColorJFatl_Digit（H4）取整后 JFATL 转升开多/转降开空，持仓满 240 分钟平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 8,751 笔，每笔净 −0.11%（t = −4.82） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1095 | MQL5 代码库 EA · Exp_XDPOCandle（MT5 15513，下载 867）：XDPOCandle（开/收各 SMA12→T3 平滑）颜色翻转开仓，H4；和已测 15294 XDPO_Histogram 指标不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,173 笔，每笔净 +0.16%（t = 1.11） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1096 | MQL5 代码库 EA · Exp_Fisher_org_v1（MT5 15873，下载 867）：Fisher_org_v1（H8）Fish 与触发线（前一根 Fish）交叉开仓/反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,953 笔，每笔净 +0.09%（t = 1.34） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1097 | MQL5 代码库 EA · Exp_LaguerreFilter（MT5 13971，下载 866）：LaguerreFilter：FIR 线与 Laguerre 线交叉开仓、反向状态平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,978 笔，每笔净 +0.18%（t = 1.41） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1098 | MQL5 代码库 EA · Exp_Candles_Smoothed（MT5 15188，下载 866）：Candles_Smoothed（LWMA30 平滑开/收）H1 颜色翻转开仓、当前颜色平反向；源码按保证金复利开仓，这里固定单位；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 34,330 笔，每笔净 −0.09%（t = −4.01） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1099 | MQL5 代码库 EA · Exp_XFatlXSatlCloud_Duplex（MT5 19628，下载 864）：XFatlXSatlCloud（H4）XFATL 与 XSATL 交叉，多空两个 magic 独立两本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,624 笔，每笔净 −0.05%（t = −0.47） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1100 | MQL5 代码库 EA · Exp_i-AMMA（MT5 13798，下载 862）：i-AMMA（25 期修正均线）斜率转折反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,966 笔，每笔净 +0.02%（t = 0.27） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1101 | MQL5 代码库 EA · Exp_WPR_Histogram（MT5 14953，下载 861）：WPR14 H4 进入 >−30 区开多、进入 <−70 区开空（顺势），反向区平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,735 笔，每笔净 +0.26%（t = 1.78） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1102 | MQL5 代码库 EA · Exp_Directed_Movement（MT5 15575，下载 860）：Directed_Movement（H4）SMA12(RSI14) 与其 JJMA5 平滑线交叉；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,473 笔，每笔净 +0.03%（t = 0.41） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1103 | MQL5 代码库 EA · Exp_ColorX2MA_Digit_NN3_MMRec（MT5 21410，下载 860）：ColorX2MA_Digit 三套（H12/H6/H3，各自止损止盈）颜色转向，每套多空各一个 magic 六本账；MMRec 忽略（和已测 15792 单 H4 不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,193 笔，每笔净 +0.33%（t = 1.89） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1104 | MQL5 代码库 EA · Exp_Leading（MT5 12560，下载 859）：Leading（Ehlers 领先指标）NetLead 与 EMA 交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,214 笔，每笔净 +0.14%（t = 1.23） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1105 | MQL5 代码库 EA · Exp_CCI_Woodies（MT5 15581，下载 858）：CCI Woodies：CCI6(中价) 上穿/下穿 CCI14(中价) H4 开仓，当前强弱平反向；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,878 笔，每笔净 −0.13%（t = −2.86） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1106 | MQL5 代码库 EA · Exp_ColorZerolagTriX（MT5 13214，下载 857）：ColorZerolagTriX 快线（5 条 TRIX 加权）与慢线交叉，H4；和已测 13221 ZerolagTriXOSMA（OSMA 斜率）规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,541 笔，每笔净 +0.35%（t = 1.40） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1107 | MQL5 代码库 EA · Exp_Laguerre_ADX（MT5 13997，下载 857）：Laguerre_ADX（H4）Laguerre 滤波后的 +DI 与 −DI 交叉；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,864 笔，每笔净 +0.00%（t = 0.01） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1108 | MQL5 代码库 EA · Exp_StepMA_NRTR（MT5 15237，下载 857）：StepMA_NRTR 趋势翻转箭头开仓、趋势状态平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,173 笔，每笔净 +0.00%（t = 0.06） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1109 | MQL5 代码库 EA · Exp_AroonHornSign（MT5 15336，下载 856）：AroonHornSign(9) H4 趋势翻转箭头开仓，无箭头按最近箭头平反向；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,449 笔，每笔净 +0.02%（t = 0.24） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1110 | MQL5 代码库 EA · Exp_iWPRSign（MT5 15771，下载 854）：iWPRSign（H1）WPR 上穿 −70 买箭头、下穿 −30 卖箭头，反向箭头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 23,209 笔，每笔净 −0.29%（t = −8.52） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1111 | MQL5 代码库 EA · Exp_Directed_Movement_Candle（MT5 15761，下载 852）：Directed_Movement_Candle（开/收 RSI14→SMA12→JJMA5）颜色翻转，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,072 笔，每笔净 +0.05%（t = 0.42） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1112 | MQL5 代码库 EA · Exp_RVI_Histogram（MT5 14972，下载 849）：RVI_Histogram 默认 TMode=Cross：RVI(14) 主线穿信号线，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,333 笔，每笔净 +0.06%（t = 1.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1113 | MQL5 代码库 EA · Exp_ColorXMUV_Tm（MT5 18434，下载 849）：ColorXMUV（SMA14 的 DeMark 价）H4 拐点开仓，服务器 23:59 强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（显著为负） | 14,308 笔，每笔净 −0.11%（t = −3.93） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1114 | MQL5 代码库 EA · Exp_RAVI_Histogram（MT5 16100，下载 848）：RAVI_Histogram（H4）RAVI 上穿 +0.1% 开多、下穿 −0.1% 开空，越过对面阈值平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,038 笔，每笔净 +0.36%（t = 1.33） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1115 | MQL5 代码库 EA · Exp_iDeMarkerSign（MT5 15801，下载 846）：iDeMarkerSign：DeMarker(14) 上穿 0.3 / 下穿 0.7 箭头开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,513 笔，每笔净 −0.40%（t = −2.25） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1116 | MQL5 代码库 EA · Exp_Modified_Optimum_Elliptic_Filter（MT5 12549，下载 845）：Ehlers Modified Optimum Elliptic Filter H4 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 16,948 笔，每笔净 +0.05%（t = 1.05） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1117 | MQL5 代码库 EA · Exp_LeManTrendHist（MT5 14375，下载 843）：LeManTrendHist（Bulls−Bears 再 JJMA 平滑）斜率转折，H4（和已测 14358 LeManTrend 的线交叉不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,608 笔，每笔净 +0.05%（t = 0.89） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1118 | MQL5 代码库 EA · Exp_JSatl_Digit_System（MT5 16371，下载 842）：JSatl_Digit_System：收盘突破 2 根前的 JSATL(高/低) 取整通道，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,495 笔，每笔净 +0.01%（t = 0.11） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1119 | MQL5 代码库 EA · Exp_ColorJFatl_Digit_ReOpen（MT5 16872，下载 842）：ColorJFatl_Digit（H4）同 19653 的信号，无持仓时间限制；盈利加仓（每 30 点、最多 10 次）按单仓忽略，等于基础版；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,751 笔，每笔净 −0.10%（t = −1.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1120 | MQL5 代码库 EA · Exp_DigVariation（MT5 13554，下载 841）：DigVariation(12, SMA, dig_1) H8 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,966 笔，每笔净 −0.07%（t = −0.73） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1121 | MQL5 代码库 EA · Exp_wlxBW5Zone（MT5 16122，下载 839）：wlxBW5Zone：AO、AC 连续 5 根同向的箭头开仓，最近箭头反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,052 笔，每笔净 −0.24%（t = −1.96） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1122 | MQL5 代码库 EA · Exp_NRatioSign（MT5 12594，下载 838）：NRatioSign（1% NRTR 距离比率）上穿 20 / 下穿 80 箭头，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,099 笔，每笔净 −0.43%（t = −2.63） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1123 | MQL5 代码库 EA · Exp_TriXCandle（MT5 14107，下载 838）：TriXCandle（H4）开盘价 TriX 与收盘价 TriX 的颜色翻转开仓/反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,577 笔，每笔净 +0.03%（t = 0.27） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1124 | MQL5 代码库 EA · Exp_SMI_Correct（MT5 15996，下载 834）：SMI_Correct（EMA25+JJMA3）与 JJMA5 信号线 H4 交叉开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,513 笔，每笔净 +0.14%（t = 1.75） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1125 | MQL5 代码库 EA · Exp_Laguerre_ROC（MT5 14380，下载 830）：Laguerre_ROC（H8）LROC 上穿 0.75 开多、下穿 0.25 开空，越过 0.5 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,994 笔，每笔净 −0.10%（t = −0.76） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1126 | MQL5 代码库 EA · Exp_ColorJFatl_Digit（MT5 15790，下载 830）：ColorJFatl_Digit 单独 H4 颜色转向开仓（已测 21409 是 D1/H8/H3 三套、21214/21361 带 SilverTrend）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,751 笔，每笔净 −0.10%（t = −1.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1127 | MQL5 代码库 EA · Exp_ColorJFatl_Digit_Tm（MT5 18424，下载 829）：ColorJFatl_Digit 颜色翻转（H4），Tm：每天服务器 23:59 强制平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,751 笔，每笔净 −0.15%（t = −3.13） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1128 | MQL5 代码库 EA · Exp_ColorSchaffDeMarkerTrendCycle（MT5 14064，下载 824）：ColorSchaffDeMarkerTrendCycle（DeMarker23−50 的 STC）进入 ±60 区开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,450 笔，每笔净 −0.01%（t = −0.13） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1129 | MQL5 代码库 EA · Exp_i4_DRF_v2（MT5 16418，下载 824）：i4_DRF_v2（H4）11 根涨跌计数的正负颜色翻转（DIRECT）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,818 笔，每笔净 −0.07%（t = −1.16） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1130 | MQL5 代码库 EA · Exp_TEMA_CUSTOM（MT5 13943，下载 820）：TEMA_CUSTOM（三级 EMA 组合）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,370 笔，每笔净 −0.03%（t = −0.72） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1131 | MQL5 代码库 EA · Exp_ColorXvaMA_Digit_StDev（MT5 16478，下载 818）：ColorXvaMA_Digit_StDev（H4）XvaMA 逐根差超过 1.5 倍标准差的点开仓，颜色反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,826 笔，每笔净 +0.12%（t = 1.06） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1132 | MQL5 代码库 EA · Exp_ColorJFatl_Digit_Duplex（MT5 19344，下载 816）：ColorJFatl_Digit 颜色翻转，多空两本账（Duplex），H4；和 18424（净额+每日平仓）及已测 21214/21361/21409 组合规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,751 笔，每笔净 −0.10%（t = −1.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1133 | MQL5 代码库 EA · Exp_ROC2_VG（MT5 15640，下载 814）：ROC2_VG（H4）MOM8 与 MOM14 交叉；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,360 笔，每笔净 −0.19%（t = −3.88） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1134 | MQL5 代码库 EA · Exp_JFatl_Digit_System（MT5 15888，下载 812）：JFatl_Digit_System：收盘突破 2 根前的 JFATL(高/低) 取整通道，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,549 笔，每笔净 −0.02%（t = −0.20） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1135 | MQL5 代码库 EA · Exp_ColorSchaffRSITrendCycle（MT5 13464，下载 811）：Schaff Trend Cycle（RSI23−RSI50, Cycle 10）H4 进入 >60 开多、进入 <−60 开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,736 笔，每笔净 +0.02%（t = 0.21） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1136 | MQL5 代码库 EA · Exp_XMACandles（MT5 16649，下载 809）：XMACandles：T3 平滑开/收的颜色切换，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,775 笔，每笔净 +0.19%（t = 1.48） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1137 | MQL5 代码库 EA · Exp_ColorXdinMA（MT5 13526，下载 808）：ColorXdinMA（2·SMA10−SMA20）斜率转折，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,398 笔，每笔净 +0.04%（t = 0.45） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1138 | MQL5 代码库 EA · Exp_i4_DRF_v3（MT5 16438，下载 808）：i4_DRF_v3（H4）11 根高低点计数的正负颜色翻转（DIRECT）；指标和 16418 不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,023 笔，每笔净 −0.07%（t = −1.00） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1139 | MQL5 代码库 EA · Exp_AnchoredMomentumCandle（MT5 14392，下载 807）：AnchoredMomentumCandle（EMA8/SMA8 动量蜡烛，源码 SmoothPeriod 没用上照字面）H4 颜色翻转开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,792 笔，每笔净 −0.00%（t = −0.09） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1140 | MQL5 代码库 EA · Exp_ColorSchaffWPRTrendCycle（MT5 13489，下载 806）：ColorSchaffWPRTrendCycle：STC 进入 >60 上升/下降区开多、<−60 开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,061 笔，每笔净 +0.05%（t = 0.50） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1141 | MQL5 代码库 EA · Exp_ColorZerolagHLR（MT5 13796，下载 799）：ColorZerolagHLR：五周期 HLR 加权快线穿递推慢线，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,203 笔，每笔净 +0.04%（t = 0.53） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1142 | MQL5 代码库 EA · Exp_ColorBulls（MT5 14317，下载 799）：ColorBulls（JJMA5 平滑的 H−SMA12）H8 颜色由降变升开多、由升变降开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,133 笔，每笔净 −0.11%（t = −1.18） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1143 | MQL5 代码库 EA · SuperTrend TV EA（MT5 77009，下载 799）：SuperTrendTV(10,3) 方向翻转反手，止损放在 SuperTrend 线上，无止盈，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,600 笔，每笔净 +0.04%（t = 0.30） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1144 | MQL5 代码库 EA · Exp_LeManSignal（MT5 15219，下载 798）：LeManSignal（H4）前后两段 12 根高低点突破箭头，单独箭头开仓/反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,796 笔，每笔净 −0.07%（t = −0.37） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1145 | MQL5 代码库 EA · Exp_Digital_CCI_Woodies（MT5 14492，下载 795）：Digital_CCI_Woodies（数字滤波 CCI 6/14）快线穿慢线，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,240 笔，每笔净 +0.02%（t = 0.17） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1146 | MQL5 代码库 EA · Exp_KPrmSt（MT5 13928，下载 792）：KPrmSt（H6）18 根随机值的 EMA3 与再 EMA3 交叉（取整值）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,711 笔，每笔净 +0.05%（t = 0.83） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1147 | MQL5 代码库 EA · Exp_LinearRegSlope_V1（MT5 14009，下载 792）：LinearRegSlope_V1：SMA12 的 12 根回归斜率与前一根斜率交叉（斜率转折），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,371 笔，每笔净 −0.08%（t = −0.75） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1148 | MQL5 代码库 EA · Exp_Bezier_StDev（MT5 15322，下载 792）：Bezier_StDev H4：斜率超过 2 倍标准差的点开仓，Bezier 反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,917 笔，每笔净 −0.18%（t = −1.42） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1149 | MQL5 代码库 EA · Exp_iAnchMom（MT5 13787，下载 790）：iAnchMom（100·(EMA20/SMA34−1)）H8 拐点开仓（非严格）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,242 笔，每笔净 +0.17%（t = 1.50） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1150 | MQL5 代码库 EA · Exp_JMACandleSign（MT5 14229，下载 790）：JMACandleSign：JMA(开) 与 JMA(收) 交叉箭头，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,953 笔，每笔净 +0.04%（t = 0.80） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1151 | MQL5 代码库 EA · Exp_ColorHMA_StDev（MT5 15328，下载 787）：ColorHMA_StDev：HMA 变化超过 1.5 倍标准差的点开仓，HMA 反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,143 笔，每笔净 +0.14%（t = 1.41） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1152 | MQL5 代码库 EA · Exp_Go（MT5 15190，下载 785）：Go（H1）SMA174(收−开) 正负翻转开仓/反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,864 笔，每笔净 +0.01%（t = 0.22） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1153 | MQL5 代码库 EA · Exp_ColorMETRO_DeMarker（MT5 14452，下载 784）：ColorMETRO_DeMarker（DeMarker7 快慢阶梯线）交叉，H8；和已测 METRO 系列振荡器不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,452 笔，每笔净 −0.07%（t = −0.61） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1154 | MQL5 代码库 EA · Exp_MAOscillatorHist（MT5 14965，下载 783）：MAOscillatorHist（SMA13−SMA24）H4 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,638 笔，每笔净 −0.09%（t = −1.59） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1155 | MQL5 代码库 EA · Exp_DecEMA（MT5 13720，下载 780）：DecEMA（十级 EMA 组合）斜率转折，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,259 笔，每笔净 +0.05%（t = 0.67） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1156 | MQL5 代码库 EA · Exp_ColorJMomentum（MT5 13357，下载 776）：ColorJMomentum（动量 8 → JJMA8）斜率转折，H8；iCustom 少传参数导致相位=1，照字面；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,649 笔，每笔净 −0.17%（t = −1.55） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1157 | MQL5 代码库 EA · Exp_i-BandsPrice（MT5 13729，下载 776）：i-BandsPrice（H1）布林位置振荡器 JJMA 平滑后上穿 25 开多、下穿 −25 开空，过 0 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,153 笔，每笔净 +0.29%（t = 1.92） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1158 | MQL5 代码库 EA · Exp_DigitalF-T01（MT5 14136，下载 775）：DigitalF-T01 H3：24 抽头 FIR 与「前日收盘±2.5 点」触发线交叉开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,747 笔，每笔净 −0.12%（t = −3.09） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1159 | MQL5 代码库 EA · Exp_HullTrendOSMA（MT5 13793，下载 773）：HullTrendOSMA（Hull 线减其平滑再 JJMA）斜率转折，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,904 笔，每笔净 −0.06%（t = −0.64） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1160 | MQL5 代码库 EA · Exp_ColorXdinMA_StDev（MT5 15304，下载 772）：ColorXdinMA_StDev（H4）2·SMA10−SMA20 逐根差超过 1.5 倍标准差的点开仓，线反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,034 笔，每笔净 +0.12%（t = 1.25） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1161 | MQL5 代码库 EA · Exp_CyclePeriod（MT5 13538，下载 771）：CyclePeriod（Ehlers 主导周期）斜率转折，H6；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,724 笔，每笔净 −0.12%（t = −1.35） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1162 | MQL5 代码库 EA · Exp_Q2MA（MT5 15618，下载 769）：Q2MA：T3(收,8) 与 T3(开,8) H4 交叉开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,664 笔，每笔净 +0.09%（t = 0.95） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1163 | MQL5 代码库 EA · Exp_ColorZerolagX10MA（MT5 13353，下载 764）：ColorZerolagX10MA（十条 JJMA 加权再 SMA3）斜率转折，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,056 笔，每笔净 +0.09%（t = 1.11） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1164 | MQL5 代码库 EA · Exp_ColorZerolagMomentumOSMA（MT5 13340，下载 762）：ColorZerolagMomentumOSMA（H4）多周期动量 OSMA 的转折；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,294 笔，每笔净 −0.12%（t = −2.35） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1165 | MQL5 代码库 EA · Exp_Extrem_N（MT5 14890，下载 752）：Extrem_N（9 根前高低点突破）只出现新高且前一根有新低开多，反之开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,078 笔，每笔净 +0.06%（t = 0.60） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1166 | MQL5 代码库 EA · Exp_ColorSchaffTriXTrendCycle（MT5 13488，下载 750）：ColorSchaffTriXTrendCycle（H4）TriX MACD 的 Schaff 周期上穿 60 开多、下穿 −60 开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,370 笔，每笔净 +0.09%（t = 0.45） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1167 | MQL5 代码库 EA · Exp_i-KlPrice（MT5 13736，下载 750）：i-KlPrice（无成交量版）颜色进入 4（>50）开多、0（<−50）开空，越过 0 平仓，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,682 笔，每笔净 +0.07%（t = 1.14） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1168 | MQL5 代码库 EA · Exp_XDerivative（MT5 13944，下载 750）：XDerivative（JJMA7 平滑的 34 根加权价变化率）H4 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,522 笔，每笔净 +0.00%（t = 0.02） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1169 | MQL5 代码库 EA · Exp_ColorZerolagRSIOSMA（MT5 13239，下载 746）：ColorZerolagRSIOSMA（五周期 RSI 加权 + 递推 OSMA，Factor 误用照字面）H4 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,008 笔，每笔净 −0.05%（t = −1.25） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1170 | MQL5 代码库 EA · Exp_ColorZerolagJCCX（MT5 13875，下载 744）：ColorZerolagJCCX：五周期 JCCX 加权快线穿递推慢线，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,939 笔，每笔净 −0.03%（t = −0.20） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1171 | MQL5 代码库 EA · Exp_CronexCCI（MT5 13535，下载 742）：CronexCCI（CCI25 的 SMA14 / SMA25）交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,197 笔，每笔净 +0.00%（t = 0.02） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1172 | MQL5 代码库 EA · Exp_ColorSchaffMomentumTrendCycle（MT5 13463，下载 737）：Schaff Trend Cycle（Momentum23−Momentum50）H4 进入 >60 开多、进入 <−60 开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,664 笔，每笔净 −0.07%（t = −0.62） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1173 | MQL5 代码库 EA · Exp_ColorBears（MT5 14314，下载 735）：ColorBears（JJMA 平滑的 Bears）颜色由降转升开多、由升转降开空，H12；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,379 笔，每笔净 −0.10%（t = −0.88） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1174 | MQL5 代码库 EA · Exp_ColorJ2JMAStDev（MT5 15331，下载 734）：ColorJ2JMAStDev（H4）双 JJMA 逐根差超过 1.5 倍标准差的点开仓，线反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,377 笔，每笔净 +0.09%（t = 1.00） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1175 | MQL5 代码库 EA · Exp_ColorSchaffJJRSXTrendCycle（MT5 13850，下载 731）：ColorSchaffJJRSXTrendCycle：STC 进入 ±60 区开仓，净额 H4；已测 22221 是 Duplex、H8、穿 0 开仓，规则不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,543 笔，每笔净 −0.40%（t = −2.87） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1176 | MQL5 代码库 EA · Exp_ColorSchaffRVITrendCycle（MT5 13487，下载 728）：Schaff Trend Cycle（RVI23−RVI50）H4 进入 >60 开多、进入 <−60 开空；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,378 笔，每笔净 +0.02%（t = 0.18） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1177 | MQL5 代码库 EA · Exp_ColorJFatl_StDev（MT5 15334，下载 719）：ColorJFatl_StDev：JFatl 变化超过 1.5 倍标准差的点开仓，线反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,934 笔，每笔净 +0.09%（t = 0.84） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1178 | MQL5 代码库 EA · Exp_ColorXXDPO（MT5 13525，下载 715）：ColorXXDPO（H6）T3 去趋势后 JJMA 平滑线的转折；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,534 笔，每笔净 −0.00%（t = −0.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1179 | MQL5 代码库 EA · Exp_CoppockHist（MT5 13533，下载 714）：CoppockHist（ROC14+ROC11 再 SMA3）斜率转折，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,580 笔，每笔净 −0.07%（t = −1.06） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1180 | MQL5 代码库 EA · Exp_ColorSchaffJCCXTrendCycle（MT5 13879，下载 711）：ColorSchaffJCCXTrendCycle：STC 进入 >60 区开多、<−60 区开空，H4（和已测 22219 的 H8 穿 0、多空分开不同）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,807 笔，每笔净 −0.20%（t = −1.83） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1181 | MQL5 代码库 EA · Exp_ColorBullsGap（MT5 14434，下载 711）：ColorBullsGap（JJMA 平滑的 H−SMA(开) 减上一根 H−SMA(收)）H8 正负翻转开仓；非纯跳空信号；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,355 笔，每笔净 +0.06%（t = 0.69） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1182 | MQL5 代码库 EA · Exp_ColorZerolagJJRSX（MT5 13854，下载 706）：ColorZerolagJJRSX（H4）五周期 JJRSX 加权快线与其平滑慢线交叉；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,531 笔，每笔净 +0.37%（t = 1.90） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1183 | MQL5 代码库 EA · Exp_ColorBearsGap（MT5 14433，下载 705）：ColorBearsGap（JJMA 平滑的 最高−SMA12(开) 与上一根 最高−SMA12(收) 之差）正负翻转，H8；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,355 笔，每笔净 +0.06%（t = 0.69） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1184 | MQL5 代码库 EA · Exp_XKRI_Histogram（MT5 13962，下载 703）：XKRI（JJMA7 平滑的 Kairi 20）H4 拐点开仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,986 笔，每笔净 −0.00%（t = −0.07） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1185 | MQL5 代码库 EA · Exp_ColorJLaguerre（MT5 13358，下载 696）：ColorJLaguerre（Laguerre RSI 再 JJMA）颜色 2→1 开多、1→2 开空，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,981 笔，每笔净 −0.07%（t = −2.50） | [mql5_codebase_p2batch5_failureprove · r131](https://github.com/runningshark/mql5_codebase_p2batch5_failureprove/tree/master/r131/) |
| 1186 | MQL5 代码库 EA · 自动交易系统 "合集"（MT4 7917，下载 41290）：默认 pass=1 只用基础系统：每根新 K 线空仓时 CCI(10,开盘价)>0 买、否则卖，SL/TP 各 50 点；感知器权重默认全 0 且默认不启用；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,546 笔，每笔净 +0.17%（t = 1.26） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1187 | MQL5 代码库 EA · Demark Lines EA（MT4 8296，下载 24530）：DeMark lines 指标翻成函数：最近两个 TD 高/低点连趋势线，第一根有效突破的箭头（shift 1）开仓并反手，止损 30 点（4 张分批单按第一档）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 30,438 笔，每笔净 −0.12%（t = −4.53） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1188 | MQL5 代码库 EA · Straddle&Trail（MT4 8366，下载 18357）：每天服务器 12:00–12:30 起在现价±30 点挂双向止损单，字面上挂单全天每分钟跟随价格（只在 12:28–12:30 冻结），一张成交删另一张；SL30/TP60、5 点保本+15 点移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,045 笔，每笔净 −2.29%（t = −28.07） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1189 | MQL5 代码库 EA · CashMachine | 5 min | Hidden Stop Loss & Hidden Take Profit thresholds || EURUSD（MT4 8246，下载 17607）：M5：DeMarker(14) 上穿 0.30 且 Stoch(5,3,3) 主线上穿 20 买，对称卖；隐藏 SL30/TP60 点 + 三档移损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,791 笔，每笔净 −0.17%（t = −3.62） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1190 | MQL5 代码库 EA · Dual Trix EA 交易（MT5 165，下载 15017）：TRIX(9,中价) 拐点、空仓才开，SL 50/TP 150 点；马丁只改手数，忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,642 笔，每笔净 −0.44%（t = −1.20） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1191 | MQL5 代码库 EA · BollTrade（MT4 7636，下载 13829）：BB(4,2,开盘价) 收盘越过上/下轨 3 点反向开仓，单仓；浮盈 3 点平、浮亏 20 点平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 56,745 笔，每笔净 −0.10%（t = −20.32） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1192 | MQL5 代码库 EA · 移动均线仓位系统（MT4 8313，下载 13626）：收盘穿 LWMA240 开仓、收盘回到另一侧平仓；默认开着的马丁模块（累计点数触发翻倍并全平）按关掉测；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,845 笔，每笔净 +0.06%（t = 0.68） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1193 | MQL5 代码库 EA · MacdPatternTraderAll0.01. 时间+马丁格尔（MT4 8294，下载 12496）：六组 MACD 形态状态机（07–17 点处理），SL/TP 取近 N 根高低点，首次分批平仓当整单平；慢马丁忽略，每个信号独立一笔；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,591 笔，每笔净 −0.20%（t = −5.30） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1194 | MQL5 代码库 EA · Polish Layer Expert Advisor System Efficient  - at a glance: "PLEASE"（MT4 8214，下载 12402）：M15：均线和 RSI 均线定趋势，Stoch/DeMarker/WPR 同时上穿开仓，单仓，TP 17 点、SL 7777 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 257 笔，每笔净 −0.06%（t = −0.11） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1195 | MQL5 代码库 EA · Currencyprofits_01.1（MT4 7708，下载 10905）：EMA6>SMA12 且收盘跌到前 6 根最低买，反之卖；碰前 6 根反向极值平仓，SL50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,429 笔，每笔净 −0.11%（t = −3.14） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1196 | MQL5 代码库 EA · JPAlonso-modoki（MT5 1288，下载 10185）：向导 + 改版 Envelopes(SMA200,0.35%)：开盘价在下轨下或中轨与上轨之间买、反之卖，空仓就进，SL77/TP127 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,533 笔，每笔净 −2.24%（t = −4.53） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1197 | MQL5 代码库 EA · CCI 和马丁（MT5 21511，下载 9692）：CCI(27) 拐头 + 三根 K 线形态，单仓，SL 20/TP 50 点 + 移动止损；马丁只改手数；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,785 笔，每笔净 −0.11%（t = −3.53） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1198 | MQL5 代码库 EA · Multik（MT5 158，下载 8293）：单品种 SMA50 连续两段斜率同向顺势开仓、斜率反向平仓（局部数组非时间序列，按字面下标）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,927 笔，每笔净 −0.00%（t = −0.07） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1199 | MQL5 代码库 EA · 移动平均线交叉（MT5 21515，下载 8048）：EMA13(移1)/EMA34(移3) 交叉 + Momentum 过滤，对冲账户每个信号一单，止损止盈 50、移动止损 5/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,300 笔，每笔净 −0.04%（t = −1.38） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1200 | MQL5 代码库 EA · EMA Cross Contest Hedged（MT4 7700，下载 8044）：EMA4/24 收盘交叉 + MACD(4,24,12) 信号线过滤，反向交叉平仓，SL/TP150 + 移动 40；同向 4 张追加止损挂单不测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,278 笔，每笔净 −0.03%（t = −0.75） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1201 | MQL5 代码库 EA · RSI 和布林带（MT5 18255，下载 7950）：RSI 上的布林带 + 分形挂突破止损单（RSI 越 30/70 删单），SAR 移动止损；H4（源码注释 set 文件）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,480 笔，每笔净 −0.25%（t = −1.01） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1202 | MQL5 代码库 EA · MACD 清洁工（MT5 23325，下载 7912）：H1 图上看 D1 MACD(15,33,11) 主线连续 3 根下降做多/上升做空，反向先平；SL35/TP30 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,238 笔，每笔净 −0.27%（t = −4.91） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1203 | MQL5 代码库 EA · EMA 6.12（MT4 7702，下载 7705）：EMA6/12 交叉开仓、反向交叉平仓反手，移动止损 40；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,103 笔，每笔净 −0.09%（t = −3.67） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1204 | MQL5 代码库 EA · KA-Gold Bot MT5（MT5 48251，下载 7468）：M15：收盘破 Keltner(EMA50±平均振幅50) 且在 EMA200 同侧、EMA10 刚穿轨；SL/TP/追踪按黄金点数换算成 ATR（见 rules）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,030 笔，每笔净 −0.10%（t = −9.06） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1205 | MQL5 代码库 EA · ScalpWiz 9001（MT5 22678，下载 7378）：布林带外 20 点后挂反向止损单（只测第一档 10 点），15 分钟过期，SL/TP 50 点 + 移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 237 笔，每笔净 −0.37%（t = −0.85） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1206 | MQL5 代码库 EA · MACD Stochastic（MT5 19233，下载 7184）：MACD 零下金叉买/零上死叉卖，只在三个服务器时段内开，最多同时 5 单；SL/TP 100 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 689 笔，每笔净 −0.16%（t = −0.33） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1207 | MQL5 代码库 EA · Price Action Intraday Trading - Expert for MT5（MT5 68704，下载 6800）：Pin bar/吞没/内包线 + EMA20/50 趋势，服务器 2–20 点，止损 40 止盈 80、保本和移动止损，20 点平仓，日亏 3% 停；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,924 笔，每笔净 −0.15%（t = −3.74） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1208 | MQL5 代码库 EA · 2MA_RSI（MT5 202，下载 6750）：EMA5/20(中价) 交叉 + RSI14(中价) 过滤；照字面是「下穿且 RSI<30 买、上穿且 RSI>70 卖」，SL50/TP150 点；合成数据上 0 笔（条件罕见）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 101 笔，每笔净 +1.39%（t = 1.00） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1209 | MQL5 代码库 EA · 布林带 RSI（MT5 19459，下载 6487）：BB(140) 1.5 倍带逆势进场 + Stoch(20) 95/5 过滤，2.5 倍带平仓，多空各一单，SL/TP 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 560 笔，每笔净 −0.33%（t = −0.40） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1210 | MQL5 代码库 EA · 五指标感知（MT5 193，下载 6378）：调权重函数从未被调用，权重恒为 1：五个指标投票总分定方向，多空必须交替；SL100/TP40 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,740 笔，每笔净 −0.50%（t = −2.05） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1211 | MQL5 代码库 EA · e-News-Lucky$（MT4 7672，下载 6281）：每天 10:30 价格 ±20 点双向突破挂单（OCO、每根 H1 重挂），止损 15、移动止损 25/5，22:30 平仓；无新闻日历；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,507 笔，每笔净 −0.18%（t = −5.90） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1212 | MQL5 代码库 EA · Blockbuster EA（MT4 7659，下载 6166）：BB(4,2,开盘价) 外 3 点逆势进场，TP3/SL20 点，单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 56,745 笔，每笔净 −0.10%（t = −20.32） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1213 | MQL5 代码库 EA · ArtificialIntelligence（MT5 1104，下载 5906）：AC 四点感知器（默认权重非零），每根开盘判断，85 点止损，盈利够大时反手或抬止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,137 笔，每笔净 +0.48%（t = 1.55） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1214 | MQL5 代码库 EA · BreakOut15（MT4 7660，下载 5818）：M15 EMA10/80 定方向，7–16 点在当前价 ±35 点设虚拟突破价，触及开仓，止损 60、移动止损 45，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,403 笔，每笔净 −0.14%（t = −1.30） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1215 | MQL5 代码库 EA · EMA LWMA RSI（MT5 23239，下载 5426）：LWMA8 上穿 EMA28（加权价）且 RSI14>50 买，反之卖，反向信号先平再开，SL/TP150 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,575 笔，每笔净 −0.02%（t = −0.44） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1216 | MQL5 代码库 EA · MartGreg（MT5 155，下载 5262）：双 MACD(中价) 形态：MACD1 局部低点且 MACD2 上升做多，反之做空，新 K 线空仓才开；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,775 笔，每笔净 +0.36%（t = 1.02） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1217 | MQL5 代码库 EA · RSI 布林带 EA（MT5 20705，下载 5222）：M15 Trigger 1：M15/H1/H4 RSI 超买超卖 + 布林带宽/ATR/随机指标过滤，固定止损止盈；外汇绝对点数阈值按 ×P 换算；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,475 笔，每笔净 −0.13%（t = −0.94） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1218 | MQL5 代码库 EA · EA_MALR（MT5 1198，下载 5105）：MALR(120,1.1,1.1) 外轨回归：收盘从外轨外回到轨内反向开仓，反手；SL255/TP257.8 点；加仓/翻倍手数关闭或忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,500 笔，每笔净 −2.51%（t = −4.60） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1219 | MQL5 代码库 EA · Well Martin（MT5 13315，下载 4914）：BB(84,1.8) 逆势 + ADX(40)<45 过滤，多空与上一单交替，SL 140/TP 120 点；马丁只改手数；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 854 笔，每笔净 −0.56%（t = −0.89） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1220 | MQL5 代码库 EA · ProMart（MT5 186，下载 4789）：MACD(5,20) 拐点 + MACD(10,15) 方向开仓，上一笔亏损则直接反向开仓；马丁加倍手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,973 笔，每笔净 +0.70%（t = 2.00） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1221 | MQL5 代码库 EA · RRS Impulse（MT4 58462，下载 4654）：测 V1：RSI14 >80 卖 / <20 买（逆势），多空各至多一单，SL20/TP10 点；V2、Plus 是多周期轮换版不测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,505 笔，每笔净 −0.20%（t = −2.88） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1222 | MQL5 代码库 EA · RSI_Expert_v2.0（MT5 22458，下载 4604）：RSI(21) 穿 30/70 + SMA50/200 方向，每个信号各开一笔，SL/TP 50 点（移动止损函数未被调用）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,003 笔，每笔净 −0.71%（t = −1.78） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1223 | MQL5 代码库 EA · Cidomo（MT5 23288，下载 4421）：H4 前 15 根高低点外 3 点挂双向止损单，当日有效，一边成交删另一边；SL/TP 50 点、H4 开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,482 笔，每笔净 +0.04%（t = 0.38） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1224 | MQL5 代码库 EA · Simple EA MA plus MACD（MT5 23040，下载 4392）：MACD 穿零 + LWMA100 位置确定信号 K 线，价格突破其高/低点进场，止损止盈 50、移动止损 5/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,056 笔，每笔净 −0.07%（t = −1.39） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1225 | MQL5 代码库 EA · EMA 6.12（MT5 19546，下载 4320）：SMA6/SMA54 开盘交叉，反向交叉平仓（不同根反手），TP 10 点 + 每根开盘移动止损 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,975 笔，每笔净 −0.20%（t = −3.76） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1226 | MQL5 代码库 EA · MACD EA（MT5 20010，下载 4310）：MACD(120,260,90) 开盘看 shift2/shift4 金叉死叉开仓、反向平仓；浮盈 70 点整单平，SL80/TP500 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,686 笔，每笔净 +0.31%（t = 1.68） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1227 | MQL5 代码库 EA · The RSI Engine（MT5 63698，下载 4272）：RSI14：(底背离 或 上穿30) 且 同一根上穿 50 买，对称卖；SL/TP30 点，追踪门槛 300 点等于不起作用；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,761 笔，每笔净 −0.26%（t = −2.65） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1228 | MQL5 代码库 EA · EMA 交叉竞争对冲（MT5 19945，下载 4140）：EMA4/24 交叉、空仓才开，止损 140 止盈 120，开盘移动止损 30/1；4 张同向加码挂单按规则只测第一档；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,060 笔，每笔净 −1.26%（t = −3.48） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1229 | MQL5 代码库 EA · Martingale Pulse EA（MT5 63569，下载 4140）：默认 EMA15 收盘穿越开仓，反向只平不反手，每天服务器 23:00 强平、周末不交易；马丁和资金风控忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 20,713 笔，每笔净 −0.12%（t = −5.59） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1230 | MQL5 代码库 EA · 人工智能(Artificial Intelligence)（MT5 16727，下载 4134）：固定权重感知器(76,47,153,135) × AC(0/7/14/21)，空仓按符号开，浮盈超 1 倍止损距离时按符号反手或把止损跟到 价−835.5 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 660 笔，每笔净 −0.01%（t = −0.01） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1231 | MQL5 代码库 EA · MACD Stochastic 2（MT5 16918，下载 4063）：D1 MACD（含当天未完成）零下/零上拐头 + H1 Stoch 20/80，每根都开，SL/TP 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,212 笔，每笔净 +0.50%（t = 1.29） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1232 | MQL5 代码库 EA · BollingerBandsEA（MT5 54612，下载 3952）：按 Ver3.0：收在布林带外的阴/阳线且价在 D1 SMA100 另一侧逆势开仓，止盈当日极值，30 分钟后浮亏平，按浮盈比例移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,199 笔，每笔净 −0.15%（t = −3.85） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1233 | MQL5 代码库 EA · Extreme EA（MT5 22703，下载 3749）：H1 图表：M15 EMA75(中价) 与 EMA15 同向且 M30 CCI12 超 ±50 开仓，慢均线转向平仓；同向最多 3 仓按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,579 笔，每笔净 −0.10%（t = −1.19） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1234 | MQL5 代码库 EA · 马丁格尔 (Martingale)（MT5 20762，下载 3716）：M6→M5：开盘价离 SMA12(加权价,右移3) 超过 5 点顺势开，单仓，SL/TP 50 点 + 每根开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,395 笔，每笔净 −0.09%（t = −1.95） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1235 | MQL5 代码库 EA · EMA_RSI_RISK-EA（MT5 62732，下载 3660）：EMA12/26 交叉 + RSI 确认，01–23 点开仓，SL30/TP60、15 点保本、20 点移动；字面交叉写反导致 0 笔，按原意修；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,850 笔，每笔净 −0.13%（t = −3.07） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1236 | MQL5 代码库 EA · 普里亚（Puria）方法（MT5 23250，下载 3563）：Puria：SMMA69/74(高) 与 EMA19(开) 排列 + 开盘价 MACD 连续 9 值单调，止损 150、开盘移动止损 45/5、浮盈 100 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 898 笔，每笔净 −0.42%（t = −0.81） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1237 | MQL5 代码库 EA · Easy Range Breakout EA - MT5（MT5 68764，下载 3557）：服务器 01:00–06:00 的 M1 高低点为区间，06:15 后 M15 收盘破区间开仓（每天一次），SL=区间另一侧、TP=1 倍区间，22:00 全平；71460 是同一份源码；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,830 笔，每笔净 −0.11%（t = −3.58） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1238 | MQL5 代码库 EA · MACD 无样品（MT5 23210，下载 3550）：LWMA12 方向 + MACD 零下金叉/零上死叉反手，无止损止盈，每根开盘移动止损 25 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,065 笔，每笔净 −0.43%（t = −3.27） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1239 | MQL5 代码库 EA · Exp_TEMA（MT5 450，下载 3546）：单品种 TEMA(15) 拐点开仓（静态数组非时间序列，按字面下标，平仓方向与原意相反），SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,873 笔，每笔净 −0.15%（t = −4.79） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1240 | MQL5 代码库 EA · BullsBearsEyes EA（MT5 23234，下载 3425）：BullsBearsEyes 指标（源码在文件里，已翻）恰为 0 买、恰为 1 卖并反手，止损止盈 150、开盘移动止损 25/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 17,139 笔，每笔净 −0.29%（t = −5.13） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1241 | MQL5 代码库 EA · 三个指标（MT5 22550，下载 3398）：M1→M5：开盘价、MACD 斜率、Stoch 信号线、RSI 四项同向反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,428 笔，每笔净 −0.20%（t = −5.44） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1242 | MQL5 代码库 EA · 3sma（MT5 21495，下载 3391）：SMA9/14/29（位移 0/1/2）间距 10 点多头/空头排列开仓、MA9 回穿 MA14 半个间距平仓；与已测 7639 参数不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,361 笔，每笔净 +0.16%（t = 1.09） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1243 | MQL5 代码库 EA · Bago EA（MT5 22870，下载 3309）：EMA5/12 交叉 + RSI 穿 50 + Vegas 隧道位置开仓，隧道分档止损；分批平仓按整单在第一档平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,515 笔，每笔净 −0.07%（t = −1.65） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1244 | MQL5 代码库 EA · 均线上下（MT5 21733，下载 3306）：开盘和收盘都在上升的 EMA6(典型价) 下方 → 平空做多，反之平多做空，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,731 笔，每笔净 −0.44%（t = −1.43） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1245 | MQL5 代码库 EA · Liquidity Sweep H4 - M15 (Swing Highs and Lows) / MQL5（MT5 68951，下载 3272）：H4 左右各 21 根的摆动高低点，M15 刺破后收回反向开仓，止损止盈各 10 点，可多单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,088 笔，每笔净 −0.15%（t = −1.16） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1246 | MQL5 代码库 EA · Raymond Cloudy Day For EA（MT5 50850，下载 3271）：上一根 K 线最低价低于昨日 TPS1 且收盘高于它就买（卖出条件不可能成立），每根 K 线可再开一单，SL/TP 以收盘价为基准各 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,057 笔，每笔净 +0.01%（t = 0.04） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1247 | MQL5 代码库 EA · Trend_Catcher（MT5 17386，下载 3260）：SAR 翻转 + EMA50/200 + EMA25 过滤，止损=到 SAR 距离(10–200 点)、TP=1×SL，反向信号平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,098 笔，每笔净 +0.15%（t = 0.79） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1248 | MQL5 代码库 EA · DoubleMA Crossover EA（MT5 17752，下载 3249）：SMA2>SMA5 时在现价上 45 点挂 Buy Stop（反之 Sell Stop），SL25 点，11–16 点挂单，MA 反向删单平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,823 笔，每笔净 −0.30%（t = −2.74） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1249 | MQL5 代码库 EA · 自动 ADX（MT5 21299，下载 3107）：ADX(14)/DI 趋势开仓、DI 反向或 ADX 转向平仓，SL/TP 50 点 + 移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 54,512 笔，每笔净 −0.14%（t = −24.00） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1250 | MQL5 代码库 EA · Exp_TrendEnvelopes（MT5 1424，下载 3105）：H4 TrendEnvelopes 信号点开仓、趋势线反向平仓（指标已翻译），SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,878 笔，每笔净 −0.02%（t = −0.33） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1251 | MQL5 代码库 EA · Lego EA（MT5 22900，下载 3087）：Lego 默认只开 MA 模块：SMA14/67(移1) 位置开仓、反向位置平仓（下一根再开），止损止盈 200；亏损加倍忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,505 笔，每笔净 +0.23%（t = 1.83） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1252 | MQL5 代码库 EA · 一款均线 EA（MT5 21499，下载 3074）：EMA44(右移4)：K 线开在均线上方 14 点外、最低价回踩到 均线~均线+14 点 之间买，空单对称(3 点)，多空各一单，SL100/TP50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,078 笔，每笔净 −0.13%（t = −0.98） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1253 | MQL5 代码库 EA · Exp_TMA（MT5 1456，下载 3050）：Exp_TMA：H4 收盘突破 TMA(30)±30 点开仓并平反向，SL 100/TP 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,256 笔，每笔净 +0.09%（t = 0.38） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1254 | MQL5 代码库 EA · 交易者的MQL5编程(MQL5 Programming for Traders) - 源代码第六部分（MT5 45595，下载 2989）：合集只测 BandOsMA：OsMA 回到自身布林带内定方向、穿回 SMA10 清零，方向变就平仓/反手；100 点止损按开盘移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,654 笔，每笔净 −0.42%（t = −6.54） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1255 | MQL5 代码库 EA · BADX（MT5 23029，下载 2910）：新 K 线空仓时 ADX(30)<20 且价格在 BB(10,1.5) 下轨下买、上轨上卖，SL/TP50 点（移动止损代码只在空仓时调用，等于不起作用）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,860 笔，每笔净 −0.34%（t = −3.42） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1256 | MQL5 代码库 EA · Gordago EA（MT5 21878，下载 2884）：M3 工作周期：M12 MACD 零下拐头 + H1 Stoch 低位上升开多（对称开空），按单仓，移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,874 笔，每笔净 −0.16%（t = −7.52） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1257 | MQL5 代码库 EA · 扁平通道（MT5 23139，下载 2817）：平滑标准差连续下降判横盘，通道高低点挂突破止损单，止损止盈按通道高度，最多 5 单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 31,868 笔，每笔净 −0.11%（t = −6.98） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1258 | MQL5 代码库 EA · SilviosEAbest26（MT5 68934，下载 2800）：照字面：iRSI 句柄当 RSI 值，只做多；收盘接近 48 根低点买，SL25/TP75，5 点保本、15 点移动止损从开仓就生效；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,160 笔，每笔净 −0.18%（t = −10.16） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1259 | MQL5 代码库 EA · SAR trading v2.0（MT5 19608，下载 2797）：空仓即开：SAR<MA 或 收盘(2)<MA 买否则卖，止损止盈 50、移动止损 15/5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,772 笔，每笔净 −0.18%（t = −3.30） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1260 | MQL5 代码库 EA · Butterfly Strategy Expert Advisor with Multiple TimeFrames（MT5 59529，下载 2784）：默认只开 M2（改用 M5）：左右各 1 根的枢轴取最近 5 个 XABCD，Cypher/蝴蝶比例成立且连续两根确认后在 D 反向开仓，TP1=到 C 的 1/3、SL=2 倍距离；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,015 笔，每笔净 −0.14%（t = −9.35） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1261 | MQL5 代码库 EA · Exp_Digital_MACD（MT5 2159，下载 2716）：H4 Digital_MACD（FIR 指标已翻译）MACDtwist：主线由降转升做多、由升转降做空，反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,999 笔，每笔净 +0.08%（t = 1.18） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1262 | MQL5 代码库 EA · MA 趋势 2（MT5 23632，下载 2715）：新 K 线开盘价在 LWMA12(移3) 上方买、下方卖，止损 50 止盈 140、开盘移动止损 15/5；每根加仓按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,554 笔，每笔净 +0.11%（t = 1.14） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1263 | MQL5 代码库 EA · MTC Сombo（MT5 16762，下载 2697）：默认 pass=10 只用基础系统：每根新 K 线空仓时 SMA(2) 的 bar0−bar1 >0 买、否则卖，SL/TP 各 50 点；感知器权重默认全 0；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,546 笔，每笔净 +0.10%（t = 0.79） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1264 | MQL5 代码库 EA · Exp_CandleTrend（MT5 1640，下载 2666）：Exp_CandleTrend：H4 连续 3 根同色开仓并平反向，SL 100/TP 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,271 笔，每笔净 +0.12%（t = 0.88） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1265 | MQL5 代码库 EA · Exp_MAMA（MT5 1203，下载 2658）：H4 MAMA_Optim（已翻译）MAMA 上穿 FAMA 做多、下穿做空，反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,894 笔，每笔净 +0.24%（t = 1.40） | [mql5_codebase_p3batch1_failureprove · r132](https://github.com/runningshark/mql5_codebase_p3batch1_failureprove/tree/master/r132/) |
| 1266 | MQL5 代码库 EA · KSQ Fair Value Gap EA FVG with Regime Detection and Dual SL TP Mode（MT5 71467，下载 2648）：FVG 回踩（扫描 200 根、最多 50 个、按开盘价判回补）+ H4 EMA50/200 与 ADX 环境过滤；止损 1.5ATR、止盈 3ATR，开盘保本/中点平仓/ATR 移动；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,422 笔，每笔净 −0.04%（t = −0.74） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1267 | MQL5 代码库 EA · RNN（MT5 22573，下载 2620）：Reshetov 概率网络：RSI9(开盘价) 三个时点按 8 个默认权重组合，空仓每根开盘按概率买/卖，SL=TP=100 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,535 笔，每笔净 −1.38%（t = −2.09） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1268 | MQL5 代码库 EA · Peceptron_Mult（MT5 22693，下载 2609）：感知器权重是输入、默认 0/−80/−40/−60 不全为 0：AC 第 7/14/21 根加权和定方向，无仓开，SL40/TP95；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,517 笔，每笔净 −0.19%（t = −0.89） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1269 | MQL5 代码库 EA · 鳄鱼（MT5 17156，下载 2582）：鳄鱼(加权价)唇颚张口状态由 0 变 1 开仓，多空各一本账；止损止盈 80 点、逐 tick 移动止损；马丁梯子按关掉测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,764 笔，每笔净 −0.33%（t = −2.33） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1270 | MQL5 代码库 EA · FullDump（MT5 21032，下载 2582）：BB(20,2)+RSI14：近 6 根 RSI<30 且碰过下轨、开盘回到中轨上方买，止损近 6 根最低−10 点、止盈上轨+10 点、到上轨保本；空对称；字面「现价≤旧下轨」0 次成立，按原意改成该根价格碰轨；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,491 笔，每笔净 −0.13%（t = −0.69） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1271 | MQL5 代码库 EA · 唐奇安 (Donchain) 顺势交易（MT5 20444，下载 2556）：H1 唐奇安(20，不含当根) 上轨抬升买/下轨下移卖，止损放对侧轨并跟随，24 小时最多开一次，逐分钟；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,113 笔，每笔净 +0.01%（t = 0.12） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1272 | MQL5 代码库 EA · T3MA(MTC)（MT5 1150，下载 2522）：T3MA-ALARM（EMA19 的 EMA19）转向箭头开仓、反向箭头平仓，TP 30 点无止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,688 笔，每笔净 −0.05%（t = −1.57） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1273 | MQL5 代码库 EA · 独立交易（MT5 21523，下载 2506）：EMA14/65 位置 + ATR26/StdDev54 低波动过滤（外汇绝对阈值换成点数），SL/TP 50 点+移动止损，按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 28,409 笔，每笔净 −0.08%（t = −2.87） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1274 | MQL5 代码库 EA · Exp_MultiTrend_Signal_KVN（MT5 1392，下载 2504）：MultiTrend_Signal_KVN（ADX 自适应窗口的高低区间突破箭头）反向箭头开仓、反向平仓，H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 18,931 笔，每笔净 −0.02%（t = −0.51） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1275 | MQL5 代码库 EA · Exp_SimpleBars（MT5 11429，下载 2443）：H6 SimpleBars 颜色翻转开仓、颜色反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,238 笔，每笔净 −0.05%（t = −0.27） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1276 | MQL5 代码库 EA · 基础 CCI RSI（MT5 21976，下载 2439）：RSI15 与 CCI12 连续两根超阈值顺势开仓，每信号独立一笔（对冲写法），SL125/TP60+移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,173 笔，每笔净 +0.11%（t = 1.12） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1277 | MQL5 代码库 EA · Exp_AltrTrend_Signal_v2_2（MT5 2164，下载 2430）：AltrTrend_Signal_v2_2 指标翻成函数：自适应窗口(150/ADX)通道翻转箭头开仓并反手，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 45,501 笔，每笔净 −0.16%（t = −9.71） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1278 | MQL5 代码库 EA · RSI_Expert（MT5 21759，下载 2425）：RSI14 上穿 20 买、下穿 60 卖并平反向；TP60 点、移动止损 15/5 点，每个信号各一单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,723 笔，每笔净 −2.64%（t = −3.61） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1279 | MQL5 代码库 EA · Exp_TrendMagic（MT5 6981，下载 2384）：H4 TrendMagic 颜色（CCI50 中价正负）翻转开仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,245 笔，每笔净 +0.16%（t = 1.31） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1280 | MQL5 代码库 EA · AlliHeik（MT5 20680，下载 2380）：Heiken ashi 平滑振荡器（同 16764 的指标，EA 规则不同）val 过零开仓，SL/TP 50；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,541 笔，每笔净 −0.24%（t = −1.37） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1281 | MQL5 代码库 EA · 两条均线一条 RSI（MT5 20886，下载 2370）：SMA10(右移3)/SMA20 交叉 + RSI10 >70/<30 顺势，多空各单仓，SL50/TP150+移动止损；总浮盈平仓忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,719 笔，每笔净 +0.10%（t = 0.81） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1282 | MQL5 代码库 EA · Freeman（MT5 21616，下载 2359）：RSI15/20 + SMA5/9（shift 0/1 数组方向照字面反过来）超卖超买开仓，SL14×ATR5、TP2×ATR5（空单误用 14×），移动止损 5/5 点；多空各单仓，加仓省略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,948 笔，每笔净 −0.39%（t = −3.14） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1283 | MQL5 代码库 EA · BreakOut15（MT5 17057，下载 2352）：M15 SMA10/80 + 开盘价突破 10 点进多，快<慢或周五 20 点平；源码空单函数首行 return，只做多；SL/TP50、移动 15；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,001 笔，每笔净 −0.11%（t = −2.94） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1284 | MQL5 代码库 EA · Nevalyashka_BreakdownLevel（MT5 18645，下载 2318）：08:00–09:59（H1 图）区间突破，止损后反手（加倍手数忽略）直到盈利，1 分钟线模拟；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 21,280 笔，每笔净 −0.10%（t = −5.71） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1285 | MQL5 代码库 EA · Breakthrough_BB（MT5 18222，下载 2241）：收盘上破 BB(28,1.6) 且 SMA9 上升买、下破卖，收盘回到中轨另一侧平仓，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,186 笔，每笔净 +0.04%（t = 0.55） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1286 | MQL5 代码库 EA · 外汇 Fraus M1（MT5 21679，下载 2224）：M1：WPR360 开盘值 <−99.9 买、>−0.1 卖并平反向，7–17 点，SL50/TP150、移动止损 1/1 点，每个信号各一单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,213 笔，每笔净 −0.13%（t = −16.75） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1287 | MQL5 代码库 EA · MA Envelopes（MT5 22353，下载 2218）：H1 服务器 20–21 点在 EMA109 挂回调限价单，SL=对侧包络、TP=包络+8 点，22 点删单；三档只测第一档；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 397 笔，每笔净 −0.10%（t = −12.27） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1288 | MQL5 代码库 EA · RSI RFTL EA（MT5 22662，下载 2214）：RSI30 高低点趋势线突破 + RFTL 过滤（静态数组不清零照字面），RSI>70/<30 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,891 笔，每笔净 −0.15%（t = −3.47） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1289 | MQL5 代码库 EA · Gold Breakout EA for XAUUSD H4 +90 Percent in a 2020 to 2026 Backtest（MT5 77691，下载 2207）：H4 唐奇安 20 根突破 + EMA200，只做多（默认关空），止损 2ATR20、止盈 2R；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,339 笔，每笔净 +0.56%（t = 1.99） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1290 | MQL5 代码库 EA · 1H EUR_USD（MT5 21672，下载 2188）：MACD 零下拐头 + SMA10>SMA100 + 开盘价突破前一/前二根高点买（对称卖），SL/TP150、移动 5/5 点，每个信号各一单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,098 笔，每笔净 −0.23%（t = −2.76） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1291 | MQL5 代码库 EA · VR---ZVER v.2（MT5 19781，下载 2187）：三 EMA + Stoch + RSI 共振，SL33/TP70、20 点保本、15 点移动止损；锁仓挂单按关掉测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 589 笔，每笔净 −0.34%（t = −1.68） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1292 | MQL5 代码库 EA · Exp_BuySell（MT5 1109，下载 2167）：BuySell 指标 = SMA14 斜率翻转：由降转升开多平空、由升转降开空平多，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,101 笔，每笔净 −0.05%（t = −0.67） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1293 | MQL5 代码库 EA · NRTR_Revers（MT5 22718，下载 2159）：NRTR 状态翻转：空仓时按新方向开、持仓时只平；SL50/TP1000、移动 15；参数与已测 mt4 7624 不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 23,397 笔，每笔净 −0.14%（t = −7.49） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1294 | MQL5 代码库 EA · Exp_BBands_Stop（MT5 1070，下载 2143）：BBands_Stop_v1 趋势翻转开仓、反向趋势平仓（H4，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,448 笔，每笔净 +0.17%（t = 0.64） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1295 | MQL5 代码库 EA · FT CCI MA（MT5 23061，下载 2123）：收盘与 LWMA200 位置 + CCI14 阈值开仓，SL/TP150 点，5–10 点全平；VOLUME_LIMIT 判断按不限处理；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 45,553 笔，每笔净 −0.20%（t = −4.97） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1296 | MQL5 代码库 EA · DoubleUp 建仓和平仓（MT5 16886，下载 2052）：CCI8>230 且 MACD>2.3 点逆势卖（反之买），反向信号平仓；浮盈平仓代码因 bug 不执行，手数翻倍忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,180 笔，每笔净 −2.57%（t = −3.17） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1297 | MQL5 代码库 EA · LBS（MT5 22884，下载 2050）：服务器 10/11/12 点在前一根高低点(至少离开盘 10 点)挂双向止损单，止损 50 点+移动止损，先成交删其余；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,938 笔，每笔净 −0.18%（t = −3.10） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1298 | MQL5 代码库 EA · Exp_SuperWoodiesCCI（MT5 1448，下载 2040）：H4 SuperWoodiesCCI 直方图（CCI50 典型价）过零开仓/反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,032 笔，每笔净 +0.17%（t = 1.35） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1299 | MQL5 代码库 EA · BollTrade（MT5 17390，下载 2035）：布林(4,2,开盘价) 外 3 点逆势进，TP3/SL20（M30，tick 级改收盘判断）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 55,194 笔，每笔净 −0.12%（t = −16.65） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1300 | MQL5 代码库 EA · SAR RSI MTS（MT5 19940，下载 2031）：SAR(0.05,0.5) 在价下且上升 + RSI14>50 且上升（开盘那一刻的 shift 0）买，对称卖；SL10/TP40，开盘移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 30,818 笔，每笔净 −0.13%（t = −7.80） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1301 | MQL5 代码库 EA · Exp_JBrainSig1_UltraRSI（MT5 1189，下载 2015）：Composition 模式：JBrainTrend1Sig 箭头 + UltraRSI 交叉互相确认开仓，两者都反向才平，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,964 笔，每笔净 −0.10%（t = −0.65） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1302 | MQL5 代码库 EA · Beginner Programming: Moving Average Crossover with and without Martingale functionality（MT5 50198，下载 1986）：收盘穿 SMA50 开仓，SL/TP 15 点；测无马丁的 MovingAverage.mq5；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,359 笔，每笔净 −0.14%（t = −8.61） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1303 | MQL5 代码库 EA · 波带 2（MT5 20752，下载 1982）：时段内开盘价在 BB(15,2) 内时在上/下轨挂突破单（只测第一档），止损另一侧轨、止盈 21 点，每次成交独立一笔；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 58,465 笔，每笔净 −0.10%（t = −3.88） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1304 | MQL5 代码库 EA · Trend Me Leave Me（MT5 19951，下载 1978）：空仓时 SAR 方向 + ADX<20 开仓，止盈后同向、止损后换向，SL50/TP180、新 K 线保本 5 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,827 笔，每笔净 −0.04%（t = −0.51） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1305 | MQL5 代码库 EA · 区域 MACD（MT5 21124，下载 1958）：60 根 MACD 正负面积比较定方向，每根新 K 线开一单（overlap），SL100/TP150+移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 351,034 笔，每笔净 −0.14%（t = −3.50） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1306 | MQL5 代码库 EA · Exp_MA_Rounding_Channel（MT5 1216，下载 1954）：MA_Rounding_Channel 通道（MaRound=500）收盘突破上/下轨开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,023 笔，每笔净 −0.02%（t = −0.11） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1307 | MQL5 代码库 EA · HarVesteR（MT5 19166，下载 1954）：MACD 刚翻负 + 收盘贴近 SMA50/100 做空（ADX 关时源码 adxbuy 恒假，只做空），止损近 6 根最高，2R 分批平仓按整单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,726 笔，每笔净 −0.14%（t = −1.00） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1308 | MQL5 代码库 EA · Exp_JMASlope（MT5 1524，下载 1940）：H4 JMA(14) 斜率过零开仓（breakdown 模式），反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,711 笔，每笔净 +0.11%（t = 1.08） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1309 | MQL5 代码库 EA · Exp_Kolier_SuperTrend（MT5 1209，下载 1923）：Kolier SuperTrend 翻转开仓、趋势线反向平仓（H4，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,043 笔，每笔净 +0.02%（t = 0.08） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1310 | MQL5 代码库 EA · EMA_WMA v2（MT5 20493，下载 1897）：开盘价 EMA28/LWMA8 交叉反手，SL/TP50 点；移动止损源码单位错永不生效；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,552 笔，每笔净 −0.05%（t = −1.56） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1311 | MQL5 代码库 EA · MACD 和 SAR（MT5 20827，下载 1878）：H1 MACD 主线>信号线且信号线<0 且 SAR 在价下 → 平空开多，对称；同向加仓按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,921 笔，每笔净 −0.24%（t = −2.38） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1312 | MQL5 代码库 EA · Exp_Beginner（MT5 1443，下载 1864）：Beginner 箭头开仓、最近箭头方向平反向仓（H4，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,742 笔，每笔净 +0.11%（t = 1.05） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1313 | MQL5 代码库 EA · Exp_XMACD（MT5 1096，下载 1861）：XMACD（EMA12/26、信号 SMA9，Kositsin 平滑库）主线穿信号线开仓反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,381 笔，每笔净 −0.00%（t = −0.04） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1314 | MQL5 代码库 EA · Exp_AdaptiveRenko（MT5 1188，下载 1852）：AdaptiveRenko（ATR 砖块 NRTR）趋势线翻转开仓、反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,265 笔，每笔净 +0.31%（t = 1.14） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1315 | MQL5 代码库 EA · Exp_ADX_Smoothed（MT5 1294，下载 1851）：H4 ADX_Smoothed 的 +DI/−DI 交叉开仓、反向状态平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,390 笔，每笔净 +0.04%（t = 0.52） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1316 | MQL5 代码库 EA · Exp_KaufWMAcross（MT5 11418，下载 1849）：AMA(9,2,30) 与 LWMA13 交叉箭头（买在 AMA 下穿）开仓（H6，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,313 笔，每笔净 −0.03%（t = −0.21） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1317 | MQL5 代码库 EA · Exp_3Parabolic（MT5 1068，下载 1830）：H6、H3 SAR 同向 + H1 SAR 刚翻转开仓，H1 SAR 反向平仓（H6/H3 平仓标志被清零不生效）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,625 笔，每笔净 −0.03%（t = −0.57） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1318 | MQL5 代码库 EA · Exp_GG-RSI-CCI（MT5 1253，下载 1823）：GG-RSI-CCI（RSI8/CCI8 各 SMMA14 对 SMMA20）颜色翻转开仓、中性色全平，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,451 笔，每笔净 +0.20%（t = 1.53） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1319 | MQL5 代码库 EA · Ivan（MT5 17706，下载 1819）：CCI100 穿 ±100 定全局方向开仓、穿回全平，止损放 SMMA36 并跟随、5 点保本；加仓（CCI13）和权益保护省略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 457 笔，每笔净 −0.31%（t = −2.94） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1320 | MQL5 代码库 EA · Exp_VolatilityPivot（MT5 2277，下载 1819）：H4 VolatilityPivot（3×EMA10(ATR100) 止损线）翻转开仓、所在段反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,310 笔，每笔净 +0.10%（t = 0.35） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1321 | MQL5 代码库 EA · Sidus（MT5 21629，下载 1818）：源码括号错误字面 0 笔，按原意：RSI 穿 50 + 鳄鱼三线同向，SL=前根高低±3 点，TP75+移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,740 笔，每笔净 −0.11%（t = −3.22） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1322 | MQL5 代码库 EA · TrueSort_1100（MT5 20492，下载 1817）：EMA10/20/50/100/200 完全多/空排列（开盘那一刻 shift0 与 shift1）且 ADX24>20 开仓，排列破坏平仓；SL50/TP150；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,391 笔，每笔净 −0.08%（t = −2.28） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1323 | MQL5 代码库 EA · Exp_AsimmetricStochNR（MT5 1279，下载 1815）：AsimmetricStochNR 主线/信号线交叉（EA iCustom 参数错位照字面：Sens=80、窗口固定 12/5），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,869 笔，每笔净 +0.11%（t = 1.99） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1324 | MQL5 代码库 EA · ma-shift Puria method（MT5 19578，下载 1814）：EMA14/80 + MACD(11,102) 过零，多空各一单，SL45/TP75+移动止损（阈值单位 bug 按外汇字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,867 笔，每笔净 −0.13%（t = −1.22） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1325 | MQL5 代码库 EA · UniversalMACrossEA（MT5 20621，下载 1814）：H1 EMA10/80 交叉反手，SL100/TP200、移动 40 步长 5；与已测 mt4 7595 只差移动止损步长，照测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,140 笔，每笔净 −0.05%（t = −0.69） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1326 | MQL5 代码库 EA · EA Close（MT5 22138，下载 1796）：CCI14±120 + Stoch(5,3,3) 30/70 + 开/收盘相对加权价，平反向并开仓，每个信号一笔，SL35/TP75；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 37,233 笔，每笔净 −0.15%（t = −2.93） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1327 | MQL5 代码库 EA · Exp_Slow-Stoch（MT5 2183，下载 1795）：Slow-Stoch（JJMA 平滑随机）twist 拐头开仓、反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 17,364 笔，每笔净 +0.06%（t = 1.13） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1328 | MQL5 代码库 EA · Exp_BvsB（MT5 11415，下载 1790）：H4 BvsB（中价相对 SMA12）交叉开仓、反向状态平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,594 笔，每笔净 +0.02%（t = 0.28） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1329 | MQL5 代码库 EA · Exp_3XMA_Ishimoku（MT5 1290，下载 1787）：XMA1 穿越 XMA2/XMA3 云带开仓、回到另一侧平仓（H4，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,966 笔，每笔净 +0.42%（t = 1.27） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1330 | MQL5 代码库 EA · Exp_MBKAsctrend3（MT5 1459，下载 1787）：MBKAsctrend3（三条 WPR 加权）趋势翻转箭头开仓并反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,633 笔，每笔净 +0.28%（t = 0.79） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1331 | MQL5 代码库 EA · Exp_F2a_AO（MT5 1654，下载 1780）：H12 F2a_AO 箭头开仓（D1 上一根阴阳过滤）、反向箭头平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,481 笔，每笔净 +0.12%（t = 0.56） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1332 | MQL5 代码库 EA · Exp_MovingAverage_FN（MT5 1317，下载 1772）：MovingAverage_FN（N44 FIR + JJMA12）转向开仓（H4，100/200 点）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,716 笔，每笔净 −0.03%（t = −0.12） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1333 | MQL5 代码库 EA · Exp_BlauTSStochastic（MT5 2035，下载 1771）：BlauTSStochastic 直方图拐头开仓反手（默认 twist 模式），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,792 笔，每笔净 +0.13%（t = 1.90） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1334 | MQL5 代码库 EA · Exp_TSI_MACD（MT5 11214，下载 1764）：TSI_MACD 主线/信号线交叉开仓平反向，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,311 笔，每笔净 +0.08%（t = 0.93） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1335 | MQL5 代码库 EA · Exp_TrendValue（MT5 1223，下载 1762）：H4 TrendValue（LWMA13 高低线 ± 1.5 ATR15）翻转开仓、所在段反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,208 笔，每笔净 +0.17%（t = 0.59） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1336 | MQL5 代码库 EA · GlamTrader（MT5 22906，下载 1759）：LWMA14(右移1) vs 收盘 + Laguerre + AO 方向，无仓开，SL/TP 50 + 新 K 线移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,870 笔，每笔净 −0.12%（t = −1.55） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1337 | MQL5 代码库 EA · Exp_BBSqueeze（MT5 1071，下载 1758）：BBSqueeze 回归柱状线正负翻转开仓、反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,336 笔，每笔净 +0.19%（t = 1.13） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1338 | MQL5 代码库 EA · VR---ZVER（MT5 19541，下载 1749）：VR---ZVER 旧版：同 19781 信号和保本，但无移动止损（默认参数不同，照测）；锁仓按关掉；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 586 笔，每笔净 −0.47%（t = −2.05） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1339 | MQL5 代码库 EA · Exp_HullTrend（MT5 11213，下载 1748）：HullTrend（2·LWMA10−LWMA20 与其 LWMA4）交叉开仓反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,379 笔，每笔净 +0.02%（t = 0.34） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1340 | MQL5 代码库 EA · Trade in Channel（MT5 18824，下载 1745）：20 根价格通道上沿持平时碰上沿/在枢轴与上沿间开空（下沿对称开多），SL=通道外 ATR4，碰另一侧平仓，新 K 线移动止损 30 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,184 笔，每笔净 −0.39%（t = −4.89） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1341 | MQL5 代码库 EA · Exp_ADX_Cross_Hull_Style（MT5 1469，下载 1742）：H4 ADX_Cross_Hull_Style 箭头开仓，UltraXMA（11 条 JJMA 升降计数）方向平仓并禁止逆向开仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,362 笔，每笔净 −0.00%（t = −0.03） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1342 | MQL5 代码库 EA · Exp_FigurelliSeries（MT5 1641，下载 1739）：FigurelliSeries（36 条 EMA 多空计数）每天 08:00 按符号开仓，反号或 23:59 平仓（M30）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,487 笔，每笔净 −0.10%（t = −2.16） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1343 | MQL5 代码库 EA · Exp_CorrectedAverage（MT5 1363，下载 1735）：收盘上穿/下穿 CorrectedAverage(SMA12 自适应修正) ±30 点开仓反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,971 笔，每笔净 +0.16%（t = 0.65） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1344 | MQL5 代码库 EA · Exp_AFIRMA（MT5 2288，下载 1734）：AFIRMA 的 ARMA 线（开盘时重算 shift1–3）拐头开仓、反向平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,534 笔，每笔净 +0.00%（t = 0.03） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1345 | MQL5 代码库 EA · Exp_MUV_NorDIFF_Cloud（MT5 1676，下载 1733）：H4 MUV_NorDIFF_Cloud（SMA/EMA 版 XMUV 动量归一到 ±100）箭头开仓、最近箭头反向平仓，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,046 笔，每笔净 +0.03%（t = 0.25） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1346 | MQL5 代码库 EA · Contrarian trade MA（MT5 22914，下载 1732）：周一按上周 W1 LWMA7 与本周开盘价比较开仓，SL300 点，持仓满 7 天平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,946 笔，每笔净 −1.06%（t = −2.32） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1347 | MQL5 代码库 EA · Exp_ColorNonLagDotMACD（MT5 1296，下载 1717）：ColorNonLagDotMACD（NonLagDot12−NonLagDot26 与 EMA9 信号线）交叉开仓反手，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,019 笔，每笔净 −0.09%（t = −0.64） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1348 | MQL5 代码库 EA · Exp_ColorX2MA-Parabolic（MT5 1204，下载 1711）：ColorX2MA-Parabolic（X2MA 上的 SAR）翻转箭头开仓、反向箭头平仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,894 笔，每笔净 +0.01%（t = 0.06） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1349 | MQL5 代码库 EA · e-News-Lucky（MT5 20637，下载 1710）：每天服务器 10:30 现价 ±20 点双向止损挂单，成交删另一张，SL50/TP150、移动 5，22:30 平仓；参数与已测 mt4 7672 不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,290 笔，每笔净 −0.16%（t = −8.20） | [mql5_codebase_p3batch2_failureprove · r133](https://github.com/runningshark/mql5_codebase_p3batch2_failureprove/tree/master/r133/) |
| 1350 | MQL5 代码库 EA · Tunnel 方法（MT5 22122，下载 1707）：三条 SMA（160/80/20，后两条水平平移 1、2 根）：SMA20 上穿 SMA160 做多、下穿 SMA80 做空，止损止盈 50 点 + 5/5 点移动止损，单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,617 笔，每笔净 −0.08%（t = −1.18） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1351 | MQL5 代码库 EA · Exp_HighsLowsSignal（MT5 2314，下载 1698）：HighsLowsSignal：连续 3 根高低点同时抬高/降低出买/卖箭头，开仓并平反向；无箭头时按最近箭头方向平仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,550 笔，每笔净 +0.35%（t = 1.80） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1352 | MQL5 代码库 EA · Exp_Color3rdGenXMA（MT5 1648，下载 1696）：Color3rdGenXMA（EMA100/EMA50 三代均线）H4 颜色定方向，每天服务器 08:00 开仓，持仓 720 分钟平；SL 100/TP 200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,539 笔，每笔净 −0.09%（t = −1.91） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1353 | MQL5 代码库 EA · Exp_AroonSignal（MT5 1066，下载 1695）：AroonSignal(9) 箭头（最高价在当根且最低价在 8 根前、上一趋势为空 → 买箭头），反向箭头/最近箭头平仓，H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,348 笔，每笔净 +0.29%（t = 1.04） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1354 | MQL5 代码库 EA · Exp_QQECloud（MT5 1645，下载 1695）：QQECloud（RSI14 → SMA5 平滑 + 跟踪线）M30：快线在跟踪线上方时只在服务器 08:00 开多、下方开空，反向平仓，23:59 强平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,641 笔，每笔净 −0.15%（t = −5.10） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1355 | MQL5 代码库 EA · Exp_VininI_Trend（MT5 1365，下载 1694）：VininI_Trend（10 条 SMA 上下计数再 JJMA）H4 上穿 +10 开多、下穿 −10 开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,823 笔，每笔净 +0.16%（t = 0.71） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1356 | MQL5 代码库 EA · Exp_StochasticCGOscillator（MT5 2312，下载 1694）：StochasticCG(10) 主线与触发线交叉开仓、反向状态平仓；H8，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,758 笔，每笔净 −0.18%（t = −1.57） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1357 | MQL5 代码库 EA · Exp_VininI_Trend_LRMA（MT5 1366，下载 1685）：VininI_Trend_LRMA（10 条 SMA 投票 + JJMA）H4：上穿 +10 且 ChangeOfVolatility > 60 开多、下穿 −10 开空，越过阈值平反向仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,956 笔，每笔净 +0.37%（t = 1.32） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1358 | MQL5 代码库 EA · Alexav D1 Profit GBPUSD（MT5 21196，下载 1685）：D1：开在 EMA6(高) 下收在其上 + RSI10 在 60–80 + MACD(5,21) 条件买，空对称；SL 1.6ATR28，四单分批止盈按第一档 1ATR 整单；对冲每信号一笔；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 301 笔，每笔净 +0.87%（t = 1.67） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1359 | MQL5 代码库 EA · Exp_EF_distance（MT5 1389，下载 1659）：EF_distance 线 H4 拐头开仓，加 Flat-Trend（ATR 与 StdDev 同向变化）过滤；测带过滤的主 EA；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,472 笔，每笔净 −0.02%（t = −0.40） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1360 | MQL5 代码库 EA · Exp_TrendContinuation（MT5 1596，下载 1658）：TrendContinuation（环形 20 根涨跌累计，T3 平滑；源码把 XMethod=7 误当长度）两线交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,994 笔，每笔净 +0.08%（t = 0.40） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1361 | MQL5 代码库 EA · SMC Liquidity Sweep Scalper (Order Block EA with Live Win-Rate Tracking)（MT5 77094，下载 1658）：自算摆动高低点（左右各 5 根）被刺破后收回 → 3 根内收盘突破刺破那根实体确认反向进场，止损 = 刺破极值 ± 0.1 ATR、止盈 2R，H1 EMA50 顺势过滤；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,807 笔，每笔净 +0.28%（t = 1.32） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1362 | MQL5 代码库 EA · Exp_StepSto_v1（MT5 1414，下载 1646）：StepSto_v1：慢线 >50 时快线上穿慢线开多、<50 时下穿开空，慢线在 50 哪侧决定平仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 651 笔，每笔净 −0.39%（t = −0.63） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1363 | MQL5 代码库 EA · 跨越&尾随（MT5 17147，下载 1634）：每天服务器 12:00 在现价 ±30 点挂双向止损单（固定时刻，不读新闻），一张成交删另一张；SL 30/TP 60、5 点保本、15 点跟踪；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,248 笔，每笔净 −0.24%（t = −10.02） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1364 | MQL5 代码库 EA · Exp_BinaryWave（MT5 1095，下载 1631）：BinaryWave 7 指标投票 JJMA 平滑，穿 0 开仓（breakdown），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,090 笔，每笔净 +0.12%（t = 1.19） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1365 | MQL5 代码库 EA · Momo_trades（MT5 19573，下载 1627）：MACD 主线连续上升并在第 8/7 根之间由负转正 + 第 6 根收盘高于 SMA22 5 点以上做多（空对称），止损 25 点、浮盈 10 点保本，日终平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,541 笔，每笔净 −0.15%（t = −3.12） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1366 | MQL5 代码库 EA · 探索（MT5 22471，下载 1627）：H4 CCI60 由外向内穿 ±120 后在现价外 30 点挂突破止损单，反向离开 45 点删单；止损 50 点、移动止损 5/5 点，各单独立；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 1,177 笔，每笔净 −0.26%（t = −2.37） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1367 | MQL5 代码库 EA · Exp_RSIOMA_V2（MT5 2158，下载 1622）：RSIOMA_V2（EMA14 动量的 RSI）上穿 60 买、下穿 40 卖（breakdown），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,985 笔，每笔净 +0.41%（t = 1.38） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1368 | MQL5 代码库 EA · Exp_MaRsi-Trigger（MT5 1129，下载 1614）：EMA5/10 与 RSI3/13 两项打分之和由负转正开多、由正转负开空（EA 内用 iMA/iRSI 自算），反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,415 笔，每笔净 +0.15%（t = 1.43） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1369 | MQL5 代码库 EA · Exp_CenterOfGravity（MT5 1140，下载 1611）：CenterOfGravity：SMA×LWMA 线与其 SMA3 信号线交叉（颜色 2→1 开多、1→2 开空）；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,389 笔，每笔净 +0.06%（t = 0.76） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1370 | MQL5 代码库 EA · Exp_RD-TrendTrigger（MT5 1409，下载 1610）：RD-TrendTrigger（TTF 再 T3）H4 拐头（twist）开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,077 笔，每笔净 −0.09%（t = −1.37） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1371 | MQL5 代码库 EA · Exp_ColorTrend_CF（MT5 1355，下载 1597）：ColorTrend_CF（30 根内上涨/下跌幅度与连涨连跌累计之差）上线上穿下线开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,795 笔，每笔净 +0.07%（t = 0.58） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1372 | MQL5 代码库 EA · Exp_ColorCoppock（MT5 1483，下载 1592）：ColorCoppock（ROC14+ROC10 再 LWMA12）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,289 笔，每笔净 −0.02%（t = −0.31） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1373 | MQL5 代码库 EA · Binario（MT5 20844，下载 1590）：SMA144(高/低) 通道内时在上轨+25 点挂买入止损、下轨−25 点挂卖出止损，一侧成交删另一侧；TP50 点、移动止损 15/5 点；对冲；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,618 笔，每笔净 −0.20%（t = −2.80） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1374 | MQL5 代码库 EA · Exp_LinearRegSlopeV2（MT5 1232，下载 1588）：ColorLinearRegSlope_V2（SMA12 的 12 根回归拟合值与触发线）触发线上穿开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,738 笔，每笔净 +0.08%（t = 0.60） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1375 | MQL5 代码库 EA · Exp_ColorBBCandles（MT5 1152，下载 1585）：ColorBBCandles：收盘进入 EMA100±1σ 之外区域时顺势开仓，回到带内平仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,198 笔，每笔净 +0.21%（t = 1.76） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1376 | MQL5 代码库 EA · Exp_T3_TRIX（MT5 2156，下载 1584）：T3_TRIX 快线 H4 拐头（twist）开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 22,185 笔，每笔净 −0.03%（t = −0.64） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1377 | MQL5 代码库 EA · Exp_ColorSchaffTrendCycle（MT5 1426，下载 1583）：ColorSchaffTrendCycle(EMA23/50, Cycle 10) 颜色：7 且前一根 ≥6 开多，<2 且前一根 ≥2 开空，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,059 笔，每笔净 +0.20%（t = 1.33） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1378 | MQL5 代码库 EA · Exp_3rdGenerationXMA（MT5 1069，下载 1577）：3rdGenXMA（EMA100 与 EMA50(EMA100) 的第三代均线，典型价）由降转升开多、由升转降开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,385 笔，每笔净 +0.05%（t = 0.53） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1379 | MQL5 代码库 EA · Brandy（MT5 20548，下载 1573）：EMA70 开盘斜率 + EMA20（源码句柄笔误照字面）开仓，EMA70 斜率反向平仓；H1，SL50/TP150 点，开盘时移动止损 5/5 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 13,991 笔，每笔净 −0.16%（t = −7.14） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1380 | MQL5 代码库 EA · Exp_ColorXADX（MT5 1384，下载 1566）：ColorXADX（T3 平滑 DI/ADX）+DI 上穿 −DI 且 ADX>30 买，反之卖，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,363 笔，每笔净 −0.13%（t = −1.10） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1381 | MQL5 代码库 EA · MySystem（MT5 22016，下载 1566）：(Bulls5+Bears5)/2 在 0 下方回升开多、0 上方回落开空，空仓才开；SL 15/TP 95 点，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,028 笔，每笔净 −0.26%（t = −2.72） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1382 | MQL5 代码库 EA · MAMACD（MT5 19334，下载 1558）：EMA5 先跌到 LWMA85/75(最低价) 两者下方、再升到两者上方且 MACD(15,26)>0 或上升时做多（空对称），止损止盈各 15 点，多空各一本账；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,054 笔，每笔净 −0.11%（t = −5.27） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1383 | MQL5 代码库 EA · Exp_Arrows_Curves（MT5 1097，下载 1549）：Arrows_Curves：错开 10 根的 20 根通道突破箭头开仓平反向，无箭头时按最近 Stop 点平仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,732 笔，每笔净 +0.21%（t = 0.95） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1384 | MQL5 代码库 EA · Exp_XD-RangeSwitch（MT5 2274，下载 1535）：XD-RangeSwitch(4) 区间突破线起点，默认 FalshDirect 逆向开仓，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,752 笔，每笔净 −0.14%（t = −1.46） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1385 | MQL5 代码库 EA · Exp_ColorFisher_m11（MT5 18785，下载 1528）：ColorFisher_m11（Fisher 变换）进入 >+1.01 区开多、进入 <−1.01 区开空，越过 0 轴平反向仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,547 笔，每笔净 +0.11%（t = 0.90） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1386 | MQL5 代码库 EA · Exp_BullsBearsEyes（MT5 1103，下载 1524）：ColorBullsBearsEyes(breakdown2)：Laguerre 平滑的多空力量进入 >75 / <25 区并翻转状态时开仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,638 笔，每笔净 −0.25%（t = −1.82） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1387 | MQL5 代码库 EA · Exp_ColorStochNR（MT5 1338，下载 1519）：ColorStochNR(5,3,3) 主线相对信号线的颜色（OscDisposition），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 22,708 笔，每笔净 −0.03%（t = −0.74） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1388 | MQL5 代码库 EA · Master_MM_Droid（MT5 17209，下载 1519）：四套子系统合集（对冲账户）：测 RSI 30/70 穿越、定时箱体突破挂单、周一区间突破挂单三套；周一跳空那套加密货币无信号；手数管理忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 48,279 笔，每笔净 −0.22%（t = −9.56） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1389 | MQL5 代码库 EA · Exp_CMO（MT5 1141，下载 1514）：CMO(14，基于 SMA14 的涨跌) 上穿 0 开多、下穿 0 开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,550 笔，每笔净 −0.00%（t = −0.01） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1390 | MQL5 代码库 EA · MacdPatternTraderAll0.01（MT5 17545，下载 1512）：六个 MACD 形态中只有形态 6 买入在默认参数下能触发（其余条件自相矛盾），只测它；前 26 根低点止损、分段高点止盈，首次分批平仓按整单平；马丁手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 20 笔，每笔净 +0.54%（t = 0.63） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1391 | MQL5 代码库 EA · Exp_ColorMomentum_AMA（MT5 1348，下载 1511）：ColorMomentum_AMA（动量 8 再 AMA9）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,400 笔，每笔净 −0.10%（t = −1.91） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1392 | MQL5 代码库 EA · RSI 橡皮（MT5 19414，下载 1509）：H1 RSI14>50 且价格在昨日最低+40 点以内买（<50 且在昨日最高−40 点以内卖），SL50/TP150 点、浮盈 50 点保本；每方向当天的单未平不再开；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 21,099 笔，每笔净 +0.03%（t = 0.26） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1393 | MQL5 代码库 EA · Exp_Extremum（MT5 1235，下载 1505）：Extremum(20)：本根出现正值柱且上一根是负值柱开多、反之开空，有柱即平反向仓（m 的循环源码写错，照字面）；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,846 笔，每笔净 +0.03%（t = 0.35） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1394 | MQL5 代码库 EA · Exp_BlauCMomentum（MT5 1935，下载 1502）：BlauCMomentum（收−开的三重 EMA）H4 拐头（源码默认 twist）开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,382 笔，每笔净 −0.00%（t = −0.07） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1395 | MQL5 代码库 EA · Statistics(统计)（MT5 18164，下载 1500）：每根 H1 开盘平旧开新：过去 10 天同一时刻 K 线（实体≥1 点）阳线实体和 > 阴线实体和买，反之卖；SL15 点；马丁 1.618 手数忽略；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 349,843 笔，每笔净 −0.14%（t = −58.44） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1396 | MQL5 代码库 EA · Exp_XRVI（MT5 1305，下载 1494）：XRVI（RVI 的 JurX10 平滑）主线上穿信号线开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,733 笔，每笔净 +0.04%（t = 0.58） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1397 | MQL5 代码库 EA · Exp_ColorJVariation（MT5 1315，下载 1486）：ColorJVariation：三级 SMA12 残差的 JJMA 线拐头开仓、反向斜率平仓；D1，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,627 笔，每笔净 +0.57%（t = 1.52） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1398 | MQL5 代码库 EA · Exp_TSI_CCI（MT5 11216，下载 1481）：TSI_CCI（CCI15 动量的 TSI）H4 与 EMA10 信号线交叉开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,319 笔，每笔净 +0.06%（t = 1.00） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1399 | MQL5 代码库 EA · Exp_VortexIndicator（MT5 1234，下载 1479）：VortexIndicator(14) VI+ 与 VI− 交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 9,410 笔，每笔净 +0.05%（t = 0.69） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1400 | MQL5 代码库 EA · Exp_2MoHLC（MT5 1159，下载 1473）：2MoHLC（24/48 根 HL 中线云）Breakdown：收盘向上突破云开多、向下跌破开空，在云外平反向仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 4,338 笔，每笔净 +0.12%（t = 0.76） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1401 | MQL5 代码库 EA · Exp_DynamicRS_C（MT5 2334，下载 1470）：DynamicRS_C：阶梯支撑阻力线颜色离开 0 开多、离开 2 开空（同时平反向）；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,880 笔，每笔净 +0.02%（t = 0.18） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1402 | MQL5 代码库 EA · Exp_OsHMA（MT5 1335，下载 1467）：OsHMA（HMA13−HMA26）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 14,552 笔，每笔净 +0.05%（t = 0.84） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1403 | MQL5 代码库 EA · Currencyprofits_01.1（MT5 17641，下载 1465）：SMA32>SMA86 时价格碰前 6 根最低开多、碰前 6 根最高平多，空对称；SL170 点；逐分钟模拟碰价（源码 iHighest/iLowest 是自写的返回价格，不是 bug）；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 19,807 笔，每笔净 −0.13%（t = −5.09） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1404 | MQL5 代码库 EA · JS_SISTEM_2（MT5 19633，下载 1464）：EMA55>89>144 且差距 <28 点、OsMA>0、RVI44 主线>信号且信号 ≥0.04 → 平空开多（空对称），止损 35 止盈 40 点，按 M5 影线移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,408 笔，每笔净 +0.03%（t = 0.50） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1405 | MQL5 代码库 EA · Exp_BlauCMI（MT5 1933，下载 1456）：BlauCMI（收−开的三重 EMA 比值）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,725 笔，每笔净 +0.01%（t = 0.17） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1406 | MQL5 代码库 EA · Exp_AnchoredMomentum（MT5 1245，下载 1451）：AnchoredMomentum（100·(EMA8/SMA8−1)）上穿 0.025 买；开空条件照字面为当根和前一根都 ≤−0.025，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 12,744 笔，每笔净 +0.01%（t = 0.19） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1407 | MQL5 代码库 EA · Exp_FisherCGOscillator（MT5 2236，下载 1449）：FisherCGOscillator(10) H8：主线上穿触发线（上一根的值）开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,152 笔，每笔净 −0.19%（t = −1.70） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1408 | MQL5 代码库 EA · Momentum-M15（MT5 20545，下载 1447）：M15 新 K 线：开盘价动量(23) 偏离 100 且价格在 SMMA26(低) 同侧、动量单调 6 根时逆势开仓，动量单调 10 根或收盘穿 MA 平仓；跳空计时照写；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 25,818 笔，每笔净 −0.13%（t = −18.30） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1409 | MQL5 代码库 EA · Exp_X2MA（MT5 1062，下载 1441）：X2MA（SMA12 再 JJMA5）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 6,313 笔，每笔净 +0.14%（t = 1.14） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1410 | MQL5 代码库 EA · Exp_AML（MT5 1295，下载 1439）：ColorAML 颜色转升开多、转降开空（指标同已测 22346 的 B 部分，但 EA 不同），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,234 笔，每笔净 −0.06%（t = −0.46） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1411 | MQL5 代码库 EA · AOCCI（MT5 21345，下载 1436）：AO>0、CCI55≥0、价格在上一根典型价之上且上一根尚未全部满足时做多；卖出条件源码写成与买入相同 ⇒ 只做多；止损止盈 50 点 + 5/5 移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 14,756 笔，每笔净 −0.09%（t = −2.45） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1412 | MQL5 代码库 EA · Exp_BlauCSI（MT5 1954，下载 1429）：BlauCSI（收−开 与 高−低 的三级 EMA 比值）拐头开仓（twist）；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,748 笔，每笔净 −0.00%（t = −0.06） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1413 | MQL5 代码库 EA · Exp_2pbIdealXOSMA（MT5 1167，下载 1428）：2pbIdealXOSMA（IdealMA 快慢差再 JJMA9）斜率转折，H4；dS² 项按 4 位点换算保持外汇量纲；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,255 笔，每笔净 −0.07%（t = −0.55） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1414 | MQL5 代码库 EA · MAMy 智能系统（MT5 22578，下载 1428）：MAMy v3（LWMA3 收/开/加权价组合）开仓缓冲过零开仓、平仓缓冲过零平仓，新 K 线开盘读 shift 0；H1，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,967 笔，每笔净 −0.15%（t = −3.14） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1415 | MQL5 代码库 EA · Exp_Oracle（MT5 1179，下载 1427）：Oracle(55，CCI 与 RSI 差的组合，会重画)的 8 根平均信号线由降转升开多、由升转降开空（按决策时刻重算），反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,656 笔，每笔净 −0.02%（t = −0.38） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1416 | MQL5 代码库 EA · 抛光层（MT5 17484，下载 1425）：EMA9/45 + RSI 斜率定方向，Stoch/DeMarker/WPR 同一根同时穿越阈值开仓；H1，单仓，SL77/TP17 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 69 笔，每笔净 −0.13%（t = −0.23） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1417 | MQL5 代码库 EA · Exp_UltraFatl（MT5 1256，下载 1418）：UltraFatl（11 条 JJMA 平滑 FATL 的多空计数）颜色由空翻多开多、由多翻空开空，H4 单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,741 笔，每笔净 −0.06%（t = −0.43） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1418 | MQL5 代码库 EA · Exp_UltraWPR（MT5 1238，下载 1415）：UltraWPR（WPR13 的 11 条 JJMA 计数）Bulls/Bears 交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 7,191 笔，每笔净 +0.09%（t = 0.86） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1419 | MQL5 代码库 EA · Exp_CoeffofLine_true（MT5 1151，下载 1409）：CoeffofLine_true（中价与平移 3 根的 SMMA5 的 5 点回归比较）过零开仓，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 9,009 笔，每笔净 −0.13%（t = −2.59） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1420 | MQL5 代码库 EA · Exp_BlauErgodicMDI（MT5 1987，下载 1408）：BlauErgodicMDI 柱线拐头开仓（twist）；H4，SL100/TP200 点；与已测 21013（_Tm 版）不同：没有每日 23:59 平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,348 笔，每笔净 −0.00%（t = −0.01） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1421 | MQL5 代码库 EA · Exp_BW-wiseMan-1（MT5 2171，下载 1406）：BW-wiseMan-1（鳄鱼线外的反转 K 线）箭头反着用（retrogradely），开仓并平反向，无箭头按最近箭头平，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,374 笔，每笔净 +0.17%（t = 1.84） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1422 | MQL5 代码库 EA · RabbitM2（MT5 18663，下载 1398）：EMA40/80(H1) 定方向，M1 WPR50 穿 −20/−80 + CCI14(H1) 过滤入场；均线反转或破 100 根高低平仓；SL/TP50 点；按 M1 收盘判断；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 11,564 笔，每笔净 −0.00%（t = −0.05） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1423 | MQL5 代码库 EA · BSS 1_0（MT5 20591，下载 1398）：逆势均线排列：EMA125−EMA25 和 EMA25−EMA5 都 ≥5 点（空头排列）做多并平空，多头排列做空并平多；无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,584 笔，每笔净 −1.50%（t = −2.69） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1424 | MQL5 代码库 EA · Exp_DSSBressert（MT5 1255，下载 1395）：DSS Bressert 双重平滑随机：DSS 与 MIT 交叉开仓、反向状态平仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,091 笔，每笔净 −0.19%（t = −1.66） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1425 | MQL5 代码库 EA · Exp_BlauTStochI（MT5 2009，下载 1382）：BlauTStochI（三重 EMA 随机指标，EA 传 5/8/3）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 8,097 笔，每笔净 +0.07%（t = 0.70） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1426 | MQL5 代码库 EA · iCCI iMA（MT5 18776，下载 1375）：H1 新 K 线开盘：CCI14(典型价) 上穿/下穿其 EMA15 开仓，CCI 回落过 ±100 或反穿平仓；SL50/TP40 点；对冲每信号一笔；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 91,493 笔，每笔净 −0.17%（t = −12.97） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1427 | MQL5 代码库 EA · Exp_ColorJJRSX（MT5 2220，下载 1351）：ColorJJRSX（JurX 版 RSX 再 JJMA）由降转升开多、由升转降开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 16,299 笔，每笔净 +0.05%（t = 0.91） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1428 | MQL5 代码库 EA · Exp_ColorStepXCCX（MT5 1312，下载 1350）：StepXCCX：JJMA 偏离的 T3 比值做阶梯快慢线，交叉开仓；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,308 笔，每笔净 −0.04%（t = −0.34） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1429 | MQL5 代码库 EA · VR---BUCH（MT5 21962，下载 1348）：SMA33(加权,右移3) 与 SMA90(右移1) 方向 + 收盘位置开仓，反向条件平仓，H1，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,819 笔，每笔净 +0.57%（t = 1.84） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1430 | MQL5 代码库 EA · Breadandbutter2（MT5 22003，下载 1330）：H1 新 K 线开盘：ADX14 下降且 AMA(9,2,30) 上升买并平空，ADX 上升且 AMA 下降卖并平多；SL/TP50 点；对冲每信号一笔；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 174,587 笔，每笔净 −0.14%（t = −4.87） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1431 | MQL5 代码库 EA · Exp_CronexDeMarker（MT5 2398，下载 1328）：CronexDeMarker：DeMarker25 的 SMA14 快线上穿其 SMA25 慢线开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 3,183 笔，每笔净 −0.08%（t = −0.35） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1432 | MQL5 代码库 EA · Session Opening Range Breakout EA（MT5 76153，下载 1328）：服务器 08:00–08:30 开盘区间，10:30 前 H1 收盘突破 ±2 点顺势开仓，每天 1 笔；止损区间另一侧 ∓3 点、止盈 2 倍风险；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,698 笔，每笔净 −0.09%（t = −1.71） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1433 | MQL5 代码库 EA · Exp_CronexAC（MT5 2396，下载 1325）：CronexAC（AC 的 SMA14 / SMA25）H8 交叉开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 2,366 笔，每笔净 +0.26%（t = 0.90） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1434 | MQL5 代码库 EA · Exp_BlauErgodic（MT5 2056，下载 1324）：BlauErgodic（EMA20/5/3 三重平滑动量比）直方图拐头（twist），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 15,750 笔，每笔净 +0.00%（t = 0.11） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1435 | MQL5 代码库 EA · Starter_v6mod（MT5 19550，下载 1303）：Laguerre RSI <0.15、两条 EMA(中价)下行、CCI<0、EMA34 6 根跌幅 >3 点/根时做多（逆势，空对称），Laguerre >0.85 平多；止损 35 止盈 10 点；周五 18 点停开 20 点全平、当日亏损 3 次停手；同向加仓按单仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 333 笔，每笔净 −0.23%（t = −1.57） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1436 | MQL5 代码库 EA · Exp_CronexAO（MT5 2397，下载 1286）：CronexAO（AO 的 SMA14 / SMA25）H8 交叉开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 1,623 笔，每笔净 +0.36%（t = 0.93） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1437 | MQL5 代码库 EA · BeerGodEA（MT5 19512，下载 1271）：每根 H1 开盘后第 3 分钟：价格低于上一根 EMA60 和上一根收盘 → 平空做多，高于两者 → 平多做空；无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 19,387 笔，每笔净 −0.22%（t = −4.14） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1438 | MQL5 代码库 EA · FT_CCI（MT5 22033，下载 1261）：新 K 线 CCI14(shift 0) < −210 开多并平空、> 210 开空并平多，对冲账户每根都可加一单；H1，SL/TP 各 50 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,773 笔，每笔净 −0.27%（t = −2.85） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1439 | MQL5 代码库 EA · FarhadCrab1（MT5 20184，下载 1222）：上一根 K 线整根在 EMA15 上/下方开多/空，D1 收盘穿越 D1 EMA15 平仓；SL/TP 50 点+跟踪 10 点；D1 均线周期源码写错，按原意 EMA15；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 16,786 笔，每笔净 −0.10%（t = −2.85） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1440 | MQL5 代码库 EA · SessionReopenEA（MT5 77060，下载 1191）：纯时间规则：服务器 01:00 开多（跳过周一），持有 2 小时，SL = 2×前 480 根 H1 平均振幅；原为黄金 CME 重开；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 12,455 笔，每笔净 −0.14%（t = −7.02） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1441 | MQL5 代码库 EA · Exp_IBS_RSI_CCI_v4（MT5 17527，下载 1177）：IBS_RSI_CCI_v4（IBS/RSI/CCI 合成、±50 台阶跟随线与 25 根包络中线）主线上穿信号线开多、下穿开空，反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 5,997 笔，每笔净 +0.14%（t = 1.12） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1442 | MQL5 代码库 EA · OsMaSter v0（MT5 19407，下载 1135）：OsMA(9,26,5) 连续三根 V 形/倒 V 形开仓，空仓才开；SL 30/TP 50 点，H1；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,050 笔，每笔净 −0.13%（t = −1.47） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1443 | MQL5 代码库 EA · JS-MA-Day（MT5 16952，下载 1111）：D1 SMA3(中价) 连两天下降且两天开盘都在 MA 下方时买（MA 上升且开在上方卖），H1 检查；SL50/TP300、移动止损 15/5 点，服务器 23 点全平；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 10,117 笔，每笔净 −0.17%（t = −3.13） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1444 | MQL5 代码库 EA · Sensitive（MT5 22087，下载 1085）：新 K 线开盘：MACD 主线在 0 下方上穿信号线且 /主线/ >0.3 点 → 平空开多（空对称），对冲账户每个信号各开一单，止损 35 止盈 75 点 + 5/5 移动止损；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 15,107 笔，每笔净 −0.21%（t = −7.40） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1445 | MQL5 代码库 EA · Gold  MT5 Fractal Breakout EA（MT5 78308，下载 1076）：H1 最近 5/5 分形高低点内侧 0.10% 挂突破止损单（每向最多 3 张、GTC），成交即撤其余；止损 2%、止盈 1%、保本/移动/救援止盈按百分比；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 57,039 笔，每笔净 −0.12%（t = −45.99） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1446 | MQL5 代码库 EA · Exp_CronexRSI（MT5 2384，下载 1050）：CronexRSI（RSI25 的 SMA14 / SMA25）H4 交叉开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,477 笔，每笔净 +0.01%（t = 0.04） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1447 | MQL5 代码库 EA · Exp_BlauSMStochastic（MT5 2014，下载 1043）：BlauSMStochastic（5 根随机动量三重 EMA）直方图拐头（twist），H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 10,792 笔，每笔净 +0.13%（t = 1.90） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1448 | MQL5 代码库 EA · Relative Moving Average EA（MT5 75473，下载 1043）：RMA 框架：106 根窗口里收盘价分位 f_w 在 0.1 以下/0.9 以上武装，分位跨档拐头进场；按收缩/扩张 regime、逆向移动 D_k、分位回归等规则平仓或反手，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 8,035 笔，每笔净 −0.12%（t = −1.24） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1449 | MQL5 代码库 EA · Exp_TSI_DeMarker（MT5 11256，下载 1016）：TSI(DeMarker25) 主线与信号线交叉（EA 默认 SMA、信号线 20）；H8，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,384 笔，每笔净 +0.33%（t = 1.51） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1450 | MQL5 代码库 EA · Exp_MaByMa（MT5 11345，下载 1003）：MaByMa（SMA7 与其 JJMA7）H12 交叉开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 3,389 笔，每笔净 +0.20%（t = 0.89） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1451 | MQL5 代码库 EA · Exp_i-SpectrAnalysis_RVI（MT5 16109，下载 935）：i-SpectrAnalysis_RVI：RVI14 主线/信号线各做 129 根 DCT 低通（每根重算），两线交叉，H4；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,392 笔，每笔净 −0.01%（t = −0.08） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1452 | MQL5 代码库 EA · Exp_ColorXPWMA_Digit_MMRec（MT5 21723，下载 901）：ColorXPWMA_Digit(PWMA14 + SMA5，按 10 点取整) 颜色转升开多、转降开空，反向颜色平仓，多空按 magic 分两本账；与已测 21794 同指标但 EA 是单周期 H1、iPeriod=14、止损止盈 100/200，不同；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,233 笔，每笔净 +0.01%（t = 0.11） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1453 | MQL5 代码库 EA · Exp_TSI_WPR（MT5 11246，下载 884）：TSI(WPR25) 主线与信号线交叉（EMA、信号线 20）；H4，SL100/TP200 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 11,565 笔，每笔净 +0.05%（t = 0.74） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1454 | MQL5 代码库 EA · Exp_BlauHLM（MT5 2423，下载 883）：BlauHLM（高低点动量三重 EMA）H4 拐头开仓、反向平仓；6 个币永续 2020-01 到 2026-11 | **确认失败**（不显著） | 13,205 笔，每笔净 +0.01%（t = 0.15） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1455 | MQL5 代码库 EA · London Breakout EA：简单且透明/London Breakout 自动交易程序：简单且透明（MT5 78293，下载 874）：伦敦突破：服务器 0–7 点区间，7–11 点 H1 收盘破区间 ±1 点开仓，SL 区间对侧（超 3×ATR 当天放弃），TP 1.5R，20 点平仓，每天一单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 2,547 笔，每笔净 −0.05%（t = −0.61） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1456 | MQL5 代码库 EA · RegimeRouter — 基于每种策略胜率记录的趋势/区间分类器（MT5 77535，下载 834）：ADX14/Hurst(256)/一阶自相关(120) 三票：≥2 票趋势 → EMA12/34 同向且收盘突破前 20 根高低开仓（1.5/3 ATR，趋势单每根开盘 2 ATR 移动止损）；≥2 票区间 → 20 根 z 分数 ≤−2 买、≥2 卖（1.5/1.2 ATR）；每日 10 单、日亏 3% 停；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 7,421 笔，每笔净 −0.16%（t = −4.24） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1457 | MQL5 代码库 EA · MACrossoverEA（MT5 77414，下载 743）：SMA5/SMA21 交叉，源码数组方向写反照字面（下穿买、上穿卖）；H1，单仓，SL30/TP60 点；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 5,466 笔，每笔净 −0.28%（t = −2.61） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1458 | MQL5 代码库 EA · WaveMaster Pro EA（MT5 77918，下载 627）：SAR(0.02,0.2) 收盘在上持多、在下持空，服务器 2–22 点内翻转平仓反手，H1，无止损止盈；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 26,694 笔，每笔净 −0.07%（t = −2.38） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1459 | MQL5 代码库 EA · Session Range Desk MT5（MT5 76927，下载 569）：01:15 取前 8 根 H1 高低为区间，宽度在 D1 ATR 的 0.1–0.4 倍才有效；H1 收盘突破开仓，SL 区间对侧，TP 2R、1R 保本，23 点平仓，每天一单；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 4,550 笔，每笔净 −0.14%（t = −2.57） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |
| 1460 | MQL5 代码库 EA · 纽约开盘K线基础（MT5 78392，下载 451）：服务器 16:30 那根 M5 K 线实体大于上下影线之和时按其方向开仓，止损 30 / 止盈 120 价格单位（价格 <5000 时按 价格/20000 缩放），19:00 强平，每天一笔；成交量过滤按关闭测；6 个币永续 2020-01 到 2026-11 | **确认失败**（为负） | 6,642 笔，每笔净 −0.13%（t = −23.66） | [mql5_codebase_p3batch3_failureprove · r134](https://github.com/runningshark/mql5_codebase_p3batch3_failureprove/tree/master/r134/) |

### 01 · ETH 择时（遗传规划）

原策略声称样本外能稳定盈利。逐位复现后确认失败：**样本外 −5.3%**，最大回撤 −58.4%，同期买入持有并不是这个数量级。

复核里顺带量化了三件事，比"策略挂了"更有用：

- **趋势跟踪是真的，但很弱。** 16 个币种的日线面板，等权组合年化 **+17.0%**，最大回撤 **30.1%**，t 值 **1.63** —— 统计上站不住"显著"，只能算一个弱的正期望。
- **4h + 杠杆的分支是杠杆 beta，不是 alpha。** 收益好看的回撤全在 **73%–86%**，本质是放大方向暴露。
- **横盘突破从没工作过。** 默认参数跑出来 **0 笔交易**（报告里没提）；参数修好之后是 +10.3% / 夏普 0.45 / 回撤 68.1%，仍然不值得上线。

复现：

```bash
git clone repos/gp_eth_failureprove/
cd gp_eth_failureprove
py main.py tests          # 27/27
py verify/01_gp_holdout.py
```

### 02 · ETH 择时（1 小时）

报告写着「1h 参数寻优后 −85.4%」。复核发现这句话本身是空的：

- **训练区间 64 组参数，0 组是正的**（中位 −79.6%，最好 −41.5%）。优化器只保留正收益 + 正夏普，返回空列表后代码静默回退 `DEFAULT_PARAMS`，报告把这个默认值写成了「最佳参数」。
- **不是手续费的问题。** 零成本仍然 **−50.7%**，平均每笔 −0.050%；多头腿 −33.9%、空头腿 −25.3%，两个方向都在亏。10 bps 只是把 −51% 放大成 −85%。
- **训练区间就已经 −72.7%**，报告只披露了「样本外 −46.4%」。

同一份信号在 1 天上是 +2331%（买入持有 +1858%），样本外 +283% vs 买入持有 −32.9%，216 组参数样本外全正——但那段样本外是 ETH 单边下跌，趋势策略顺风，单品种单区间，只能算「值得再验」，不能算 edge。

```bash
git clone repos/eth_1h_failureprove/
cd eth_1h_failureprove
py verify/01_reproduce.py        # 8/8：−85.5% / −90.5% / 612 笔
py verify/02_grid_and_costs.py   # 1h 参数面 0/64、成本阶梯
```

### 03 · 1 小时超卖接多（带止损）

急跌到 24 小时低点、RSI < 35 就接多，+1% 止盈、−2% 止损。

- **胜率 62%–65%，但盈亏比 1:2 要 66.7% 以上才打平**，所以零成本也是亏的。
- 六个币 × 九组参数，扣成本后**全部为负**。
- 2026-11-21 暴跌时连续三个小时接刀、连续止损，纸面账户一周 **−12.9%**。

```bash
git clone repos/h1_dip_stop_failureprove/
cd h1_dip_stop_failureprove
py verify.py
```

### 04 · 1 小时超卖接多（不止损）

和 03 一样，只是不止损、亏了就扛。

- **胜率接近 90%**，带单页面一片绿，但少数大亏吃掉全部小赚：2026-11-13 买入的 BTC 扛到 11-20，这一笔 **−12.7%**。
- 六个币四个亏。BNB 样本外 +30%，但同一套规则在其他五个币都亏——对品种和参数敏感，判为过拟合。

```bash
git clone repos/h1_dip_nostop_failureprove/
cd h1_dip_nostop_failureprove
py verify.py
```

### 05 · 1 小时反转

收盘价低于 24 小时前就持多，否则空仓。

- **零成本 BTC 全期 +213%、ETH +182%**——小时级短期反转确实有一点统计倾向。
- 但七年多换手约 **3,500 次**，单边 0.05% 成本后六个币**全部亏损**（BTC −91%）。
- 回看窗口 6 到 336 小时**全部为负**，不是参数没调好。

```bash
git clone repos/h1_reversal_failureprove/
cd h1_reversal_failureprove
py verify.py
```

### 06 · 日线均值回归（连跌接多）

上升趋势（收盘在 200 日均线上方）里，连跌 3 天后次日开盘买入；回到 5 日均线上方或持满 5 天卖出；3 倍 ATR 止损，每笔风险 1%。

- **胜率 64%–76%，回撤只有 1%–4%，但几乎不赚钱**：平均每笔约 +0.25R，7 年合计约 +5R；BTC 全期 +1.8%，同期一直持有 +470%。
- 一年只出手 8～10 次、持仓时间占 6%–9%，仓位只有账户的几个百分点，钱大部分时间闲着。
- **唯一有用的是趋势过滤**：81 组参数里，去掉 200 / 100 日均线过滤的 27 组**全部为负**；连跌天数、出场均线、持有天数怎么调都差不多，最好的夏普只有 0.27。
- 不算"亏损失败"，算"性价比失败"：在系统里占一个位置，却几乎不产生收益。

```bash
git clone repos/d1_meanrev_failureprove/
cd d1_meanrev_failureprove
py verify.py
```

### 07 · 1 小时突破（48 小时）

小时收盘创 48 小时新高、且在 200 小时均线上方就买，跌破 24 小时新低就卖；可选对称做空。

- **训练段夏普约 1.0，2024 年后中位数只剩 0.27**：BTC +11%（同期持有 +42%），SOL −23%、BNB −9%。全期的大收益主要来自 2019–2021 年牛市。
- **做空部分六个币全部亏损**：200 小时均线只有 8 天，牛市回调也被当成下跌；创新低时跌势往往已近尾声，随后的轧空打掉离场线；交易次数和手续费翻倍。打开做空后 BTC 全期 −27%、XRP −86%，回撤 −84% 到 −99%。
- 手续费吃掉约一半：零成本 BTC 样本外 +29%，扣成本后 +11%。
- 剩下的线索：窗口拉长到 7～14 天明显更好（但那已是日线突破）；做空只在日线下跌趋势里做，空单从全亏变成接近不亏——这一条是事后挑出来的，需要新数据再确认。

```bash
git clone repos/h1_breakout_failureprove/
cd h1_breakout_failureprove
py verify.py
```

### 08 · 1 小时动量（168 小时）

当前小时收盘高于 168 小时（7 天）前就持有，低于就平仓；可选做空。每小时判断一次。

- **"手续费决定生死"的标准案例**：样本外每年约 150 次换仓，不扣成本六个币全是正的（BTC +47%、ETH +84%），扣单边 0.05% 后 BTC −4%、BNB −9%、DOGE −8%。平均夏普从训练段约 1.05 掉到 0.26。
- 最近一年六个币全亏（−10% 到 −51%），只是比买入持有亏得少。
- 做空版样本外六个币五个亏（BTC −49%、BNB −65%）：小时级下跌常被很快拉回，交易次数和手续费翻倍。
- 回看越短越差（24 小时 BTC −65%、ETH −84%）。336 小时样本外很好，但是孤立尖峰：312 小时做空版六币全亏，属于幸运参数。360～720 小时较稳，但那已经等于日线动量。

```bash
git clone repos/h1_momentum_failureprove/
cd h1_momentum_failureprove
py verify.py
```

### 09 · 日线突破 + 订单流过滤

在日线趋势突破（200 日均线上方、创 20 日新高买入）上加一个条件：最近 7 天主动买入多于主动卖出才做多。这一条**不是亏钱**，而是"加了一个听起来有道理的指标，结果没有用"。

- 指标本身没有预测力：订单流 z 值和未来 1 / 7 / 30 日收益的相关系数几乎都在 ±0.05 以内，训练段和样本外常常符号相反；BNB 2024 年后甚至反向。
- 对照不加过滤的同一策略：6 币合计 2024 年前 +223R → +218R，2024 年后 +84R → +72R。SOL、BNB 变差，ETH、DOGE 略好，合计略差。
- 过滤器主要是在"推迟进场"：被拦下的突破日占 11%–35%，但交易笔数几乎不变，真趋势里订单流过一两天也会转正，只是进场价更差。
- 10 组参数里没有一组在训练段超过不加过滤的版本；累计天数越长越差（30 天版本样本外只剩 +27R～+36R）。
- 教训：给现成策略加指标，要和"不加"的版本逐笔对照，而不是只看加了以后赚不赚钱。

```bash
git clone repos/d1_flow_filter_failureprove/
cd d1_flow_filter_failureprove
py verify.py
```

### 10 · 资金费套息（现货多 + 永续空）

买入现货、做空等量永续合约，价格风险对冲掉，只收多头付给空头的资金费；近 7 天平均资金费年化 > 10% 建仓，< 0% 平仓。这一条**没有亏钱**，收进来是因为它的收益已经没了。

- 回测里 6 个币全期都是正的、从未亏损——门槛机制让它在资金费低时自动停下（2022 年 SOL 资金费 −38%，它没进场）。
- 但收益几乎全来自 2020–2021 年：资金费本身 2021 年 30%–50%，2024 年 12%–14%，2025–2026 年只剩 0–5%，BNB、SOL 多年为负。按账户算（一半现货、一半保证金）只吃到一半：2025 年以来 6 币平均年化 0.4%，2026 年 BTC 只有 5% 的时间在持仓。
- 调参上限很低：最稳的改进是"早进晚出"（建仓 5%、平仓 −5%），前十几组结果挤在一起、不是过拟合，但 2025 年后也只有 1.1%。平仓门槛高于建仓门槛的组合会反复开平仓，每年被手续费吃掉 15%–24%。
- 回测没算强平、基差和交易所风险，真实结果只会更差。可以当"市场狂热度"指标用：资金费年化重新上到 10% 以上时才值得开。

```bash
git clone repos/d1_funding_carry_failureprove/
cd d1_funding_carry_failureprove
py verify.py
```

### 11 · 布林带收缩突破（squeeze）

布林带宽度处在过去 120 天最窄的 25% 时，收盘站上上轨就做多，跌回中轨离场，止损 2 倍 ATR。卖点是"先蓄力再突破，假信号更少"。

- **关键检验**：只改"收缩分位"一个参数。条件越严越差：最窄 10% 时 6 币合计 2024 年后只有 +23R，默认 25% 是 +76R，放宽到 60% 是 +105R，**完全不要求收缩**是 +101R——起作用的是"站上上轨"这个突破，不是收缩。
- 和普通 20 日突破相比，默认版本两段都更差：2024 年前 +159R vs +223R，2024 年后 +76R vs +84R；BTC 2024 年后 16 笔胜率 25%、−1.1R。样本外合计的一半多来自 XRP 一两段行情。
- 原因：低波动之后确实更可能出现大波动，但向上、向下差不多；方向已经由"站上上轨"给出了，收缩条件只是在减少交易次数，错过趋势启动。
- 教训和 09 一样：给突破加一个"听起来有道理"的过滤条件，要和不加的版本对照，并且把这个条件从严到松扫一遍。

```bash
git clone repos/d1_squeeze_failureprove/
cd d1_squeeze_failureprove
py verify.py
```

### 12 · 均线择时（基准·待改进）

收盘在 100 日均线之上满仓持有，之下空仓。这是"及格线"：任何更复杂的策略都应该先赢过它。**它不是失败**，收进来是因为它还不能直接拿真钱用，需要改进。

- 信号不差：2024 年后 6 个币里 5 个跑赢一直持有（BTC +67% vs +39%，ETH +43% vs −27%，DOGE +70% vs −40%），平均夏普 0.56，和精心设计的 20 日突破（约 0.50）相当；平均最大回撤从持有的 −70% 降到 −51%。
- 问题在仓位：满仓、无止损，跌破均线时往往已经回撤 20%–40%；SOL 2024 年后 −69%。震荡市贴着均线来回打脸（XRP 2024 年前 54 笔、−79%）。牛市跑输持有是这类规则的固有代价。
- 改进探测：均线 20–150 日差别不大（50 日两段都最好）；打开做空回撤更深（−63%）；加 200 日方向过滤几乎没变化；改成 2 倍 ATR 止损 + 每笔 1% 风险，回撤降到 −11% 但收益也几乎没了。**方向是按波动率定仓位、多条均线投票**，介于满仓和 1% 风险之间。

```bash
git clone repos/d1_ma_baseline_failureprove/
cd d1_ma_baseline_failureprove
py verify.py
```

### 13 · 维纳斯通道引擎

Vegas 隧道 EMA144/169 + EMA12 过滤 + 主区 EMA576/676 + MACD + 斐波那契打分定仓位，执行层后改用 S1 日线 EMA20/60 主区作开关。

- **+87.4% 是前视偏差**：用「当天日线最终收盘」判断主区，08:00 的 4H bar 偷看到 23:59 的收盘。同一窗口前视 **+19.0%**，当天进行中（看板口径）**−1.0%**，昨日已收盘 −2.5%。
- **参数调不出 edge**：36 组网格样本内最优 **+76.3%** 到样本外 **−4.1%**；样本外 36 组全负，最好也只有 −0.9%，样本内/外收益相关系数 0.507。
- **不是某个指标没用**：消融里去掉主区 / 隧道 / 过滤 / MACD / 斐位任一项都更差（去龙虾 −15.4% → −18.1%～−22.8%），失败来自整套信号在该窗口没有 edge；旧 4H 主区作开关（−15.7%）明显差于 S1 日线开关（−1.0%）。
- **5% 龙虾撑场**：去龙虾短窗口 −1.0%，含龙虾 +3.8%；项目看板同口径 +1.2% → +8.8%。去掉个别币就基本不赚钱。
- 剩下的线索：S1 日线 EMA20/60 作为「该不该空仓」的风控开关确实有效（回撤 −9.3% vs 旧主区 −22.7%、买入持有 −38.1%），可以拆出来单独当风控条件用，但不能当收益引擎。

```bash
git clone repos/vegas_channel_failureprove/
cd vegas_channel_failureprove
py verify.py
```

### 14–24 · 同一次事先登记的研究（共用一个仓库）

14 到 24 这 11 条来自同一次研究：把量化机构和学术界公开的几类做法（横截面动量、套息、趋势跟随、波动率管理、多空配对）搬到币安上，测之前把 14 个候选的规则、参数和通过标准写死（[事先登记.md](repos/factor_study_failureprove/事先登记.md)），之后不改、不调参。14 个里**没有一个通过，11 个失败**，下面逐条列出；另外 3 个没有被判为失败，属于“待观察”，不在这里。

- **不用幸存者。** 数据包含已下架的币（588 个品种里 194 个已下架）；每个调仓日只用当时的成交额取前 30。成本单边 0.10%，永续合约持仓计入资金费；训练段到 2023 年底，验证段从 2024 年起。
- **门槛是 t ≥ 3，不是 2。** 同时测 14 个，碰巧有一个 t 超过 2 的概率接近一半。下面每一条的 t 都按这个门槛读。
- **共用一个仓库。** 这 11 条共用一套代码和数据，拆开会丢掉“同时测了 14 个”这个前提，所以放在 [factor_study_failureprove](repos/factor_study_failureprove/) 一个仓库里，每条用自己的编号单独复现（需要 pandas、numpy）。总览和三个共同的死法（成本、样本外衰减、收益来自大盘而不是信号）见 [FAILURE_REPORT.md](repos/factor_study_failureprove/FAILURE_REPORT.md)。

### 14 · 横截面动量（7 天）

每周日收盘，在成交额最高的 30 个有永续合约的币里，做多过去 7 天涨得最多的 10 个、做空涨得最少的 10 个，等权，持有一周。（[档案](repos/factor_study_failureprove/reports/14_X1_xs_momentum_7d.md)）

- **成本。** 零成本年化 +25.1%（t = 2.48）；年换手 73 倍，单边 0.10% 一年吃掉约 7.3%，净 t 只剩 1.75；成本翻倍后 t = 1.03。
- **信号衰减得快。** 晚一天执行，年化从 +17.8% 掉到 +11.8%。
- **邻近变体不稳。** 池子 20 个 t = 0.89、按波动率倒数加权 t = 0.90、每天调仓 t = 1.18，只有“每边 6 个”接近 2（1.95）。
- **两段都不显著，分年很不均匀。** 训练段 t = 1.11，验证段 t = 1.52；2020 下半年 +58.5%，2021–2023 三年分别是 +5.5%、−8.2%、+4.1%。
- 剩下的线索：一周动量在零成本下是有的（t = 2.48），方向和文献一致。要让它在扣成本后接近显著，单边成本大约要压到这里假设的一半以下；能不能做到没有验证。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py X1
```

### 15 · 横截面动量（28 天）

和 14 一样，排序换成过去 28 天的涨幅。（[档案](repos/factor_study_failureprove/reports/15_X2_xs_momentum_28d.md)）

- **没有信号。** 全区间 t = 0.85，零成本也只有 1.25。
- **验证段几乎为零。** 年化 +3.6%（t = 0.28），累计 +1.7%，期间最大回撤 −32.7%。
- **变体里没有一个 t 到 2。** 从 0.50 到 1.58。2021、2022、2024、2026 四年为负（−13.4%、−5.2%、−3.0%、−22.0%）。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py X2
```

### 16 · 横截面动量（90 天）

和 14 一样，排序换成过去 90 天的涨幅，也就是“强者恒强”轮动的依据。（[档案](repos/factor_study_failureprove/reports/16_X3_xs_momentum_90d.md)）

- **方向和声称相反。** 做多过去 90 天涨得多的、做空涨得少的：年化 −14.0%，累计 −67.8%，最大回撤 −76.9%。
- **怎么改都是负的。** 5 个邻近变体、3 项压力测试全部为负，零成本也是 −11.1%。
- **越近越差。** 训练段年化 −2.2%（t = −0.13），验证段 −28.2%（t = −2.19）；2021 年以后只有 2023 年勉强为正（+1.0%）。
- **不是成本问题。** 年换手只有 29 倍。
- 剩下的线索：在 90 天这个周期上，大币更像反转而不是延续（验证段 t = −2.19）。但这是事后看到的方向，反过来用需要新数据确认，不能当成结论。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py X3
```

### 17 · 资金费 30 天多空

每周日收盘，在成交额最高的 30 个有永续合约的币里，做多过去 30 天平均资金费率最低的 10 个、做空最高的 10 个，等权，持有一周。（[档案](repos/factor_study_failureprove/reports/17_X5_funding_30d.md)）

- **没有信号。** 年化 +4.0%，t = 0.44；零成本 t = 0.75。
- **晚一天执行就转负。** 年化 −0.6%。
- **验证段没有收益。** 年化 +0.8%（t = 0.06），累计 −3.7%，期间最大回撤 −41.7%；2022、2023、2025、2026 四年为负。
- **变体也不显著。** 最好的是池子 50 个（t = 1.80），其余都在 1.4 以下。
- 剩下的线索：资金费率的信息集中在最近几天，30 天的平均把它抹平了。同一研究里更短回看期的版本没有被判为失败，仍在纸面观察，不属于本档案。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py X5
```

### 18 · 横截面一日反转

每天收盘，在成交额最高的 30 个有永续合约的币里，做多当天跌得最多的 10 个、做空涨得最多的 10 个，等权，持有一天。（[档案](repos/factor_study_failureprove/reports/18_X8_xs_reversal_1d.md)）

- **信号本身就是负的。** 零成本年化 −5.0%（t = −0.56）。在流动性最高的 30 个币上，当天跌得多的第二天并不反弹。
- **每天调仓的成本压垮一切。** 年换手 495 倍，单边 0.10% 一年约 49%；净年化 −54.5%，累计 −97.5%。
- **降低换手也没用。** 改成每周调仓，年化 −4.9%（t = −0.49）。
- **每一年都亏。** 从 −30.7% 到 −64.8%。
- 和第 05 条对照：小时级的反转在零成本下是正的；到了日线、换成大币的横截面，连零成本都不成立。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py X8
```

### 19 · 30 币分散趋势（现货）

每周日收盘，对成交额最高的 30 个币（现货）各看 30 / 90 / 180 / 365 天四个回看期：现价高于其中几个回看期之前的价格，趋势分就是几分之几；仓位按趋势分和波动率定，只做多，不加杠杆。（[档案](repos/factor_study_failureprove/reports/19_T1_trend_spot.md)）

- **没有超过 BTC 的部分。** 对 BTC 回归：贝塔 0.30，超额年化 +1.4%，t = 0.20。收益来自对大盘的敞口，不是趋势信号。
- **验证段亏损。** 年化 −1.9%，累计 −13.5%；同期一直持有 BTC 年化 +23.3%。相对 BTC 的超额是每年 −10.5%（t = −1.04）。
- **对回看期敏感。** 只用 30 天时超额 t = 1.63，只用 90 天、180 天时超额为负（−2.5%、−7.2%）。
- **夏普不如持有 BTC。** 这里 0.53，同期一直持有 BTC 是 0.70，BTC 100 日均线择时（2018 起）是 0.92。
- 剩下的线索：作为风控是有用的，最大回撤 −38.6%，而等权持有同一批币是 −96.3%。但同样的事，只对 BTC 一个币做均线择时（第 12 条）就能做到，分散到 30 个币没有多出东西。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py T1
```

### 20 · 30 币分散趋势（永续多空）

和 19 一样，换成永续合约：四个回看期按涨跌方向投票，趋势向下就做空，计入资金费。（[档案](repos/factor_study_failureprove/reports/20_T2_trend_perp.md)）

- **样本外没有了。** 训练段年化 +26.0%（t = 2.01），验证段 −4.1%（t = −0.32）；2024、2025、2026 年分别是 +0.0%、−3.7%、−15.1%。
- **对回看期敏感。** 只用 30 天 t = 2.52，只用 180 天为负（−3.5%）。四个回看期平均以后，全区间 t = 1.33。
- **对 BTC 回归后的超额不显著。** 超额年化 +10.5%，t = 1.09。
- 剩下的线索：2020 到 2023 年是赚钱的（训练段夏普 1.02）。只用 30 天回看的变体 t = 2.52，但这是事后挑出来的。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py T2
```

### 21 · 波动率管理的 BTC

BTC 现货仓位 = min(1, 40% ÷ 过去 30 天的年化波动率)，每周日收盘调一次，不加杠杆。检验的是“按波动率管理仓位，相对一直持有有超额”。（[档案](repos/factor_study_failureprove/reports/21_T3_btc_vol_managed.md)）

- **没有超额。** 对 BTC 回归：贝塔 0.64，超额年化 +1.1%，t = 0.20。夏普 0.57，一直持有是 0.59。
- **只是把仓位缩小了。** 最大回撤从 −81.2% 降到 −64.9%，年化收益也从 +37.7% 降到 +24.9%，风险和收益同比例下降。
- **怎么调都一样。** 目标波动率 30% / 50%、窗口 14 天 / 60 天，超额的 t 都在 0.3 以下。
- 剩下的线索：可以当成降低回撤的旋钮，不能当成收益来源。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py T3
```

### 22 · 跨资产趋势（25 个市场）

25 个市场（股指、贵金属、能源、农产品、外汇，加上 BTC、ETH，用 ETF 日线作代理），每周按 21 / 63 / 126 / 252 个交易日四个回看期的涨跌方向定多空、按波动率定仓位，也就是管理期货基金最经典的做法。（[档案](repos/factor_study_failureprove/reports/22_T5_cross_asset_trend.md)）

- **成本吃掉一半。** 零成本年化 +1.7%（夏普 0.47，t = 2.26）；组合波动只有 3.6%，年换手 7.8 倍，单边 0.10% 一年约 0.78%，净夏普 0.25；成本翻倍后夏普 0.04。
- **快的回看期是负的。** 只用 21 天年化 −0.4%；只用 126 天、252 天 t = 1.45、1.73，也没到 2。
- **近年是亏的。** 验证段年化 −0.4%；2023、2024、2025 年分别是 −1.7%、−2.1%、−0.8%。
- **19.9 年的 t 只有 1.21。** 加上 BTC 和 ETH 并没有改变结论：去掉加密后 t = 0.87。
- 剩下的线索：慢的趋势（半年、一年）在零成本下是一个真实但很弱的溢价，而且危机年份为正（2008 年 +7.2%、2020 年 +3.7%、2022 年 +2.6%）。对交易成本只有这里十分之一的机构，它仍然成立；对按零售成本交易的个人，不成立。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py download_data.py --yahoo   # ETF 日线不随仓库分发，先下载一次
py verify.py T5
```

### 23 · 资金费篮子（挑费率最高的币）

每周日收盘，在成交额最高的 30 个有永续合约的币里，挑过去 7 天平均资金费率最高的 5 个（年化超过 10% 才持有），买现货、做空等量永续，只收资金费。检验的是“每周挑费率最高的币”能不能把第 10 条里衰减掉的收益找回来。（[档案](repos/factor_study_failureprove/reports/23_C1_funding_basket.md)）

- **收益衰减。** 超过国债利率的部分：2020 下半年 +10.6%、2021 年 +32.9%，2022 年起每年都是负的（−4.5%、−3.6%、−0.7%、−4.3%、−5.1%）。
- **成本。** 零成本年化 +8.4%，两条腿的换仓成本一年约 5.3%；成本翻倍后全区间为负（−2.1%）。
- **挑币救不回来。** 选 3 个、5 个、10 个差别不大（+3.0%、+3.1%、+3.6%）；门槛从 10% 提到 20% 是 +4.0%，降到 0% 是 +0.6%。训练段每年 +8.7%，验证段每年 −3.5%。
- **回测还偏乐观。** 没有算基差变动、空头一侧被强平、交易所本身的风险。
- 剩下的线索：和第 10 条一样，可以当成“市场热度”的指标，资金费重新回到高位时才值得看。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py C1
```

### 24 · 多 BTC 空山寨

每周日收盘，BTC 永续多单占资金的 50%，成交额前 30 里其余 29 个币等权做空，合计也占 50%。检验的是“山寨币长期跑输比特币”。（[档案](repos/factor_study_failureprove/reports/24_S1_btc_vs_alts.md)）

- **不显著。** 全区间 t = 0.76，训练段年化 −2.7%（t = −0.19）。
- **山寨季的尾部风险。** 2021 年一年 −51.4%，最大回撤 −56.1%。
- **收益都来自 2024 年以后。** 训练段（到 2023 年底）合计是亏的，全区间的收益都来自 2024 年以后（年化 +19.9%，t = 1.51）；3 个变体的 t 都在 0.8 以下。
- 剩下的线索：山寨币相对 BTC 的弱势在 2022 年以后确实存在（2022 到 2025 年每年为正），但一次山寨季就能亏掉几年的积累，而且统计上不显著。

```bash
git clone repos/factor_study_failureprove/
cd factor_study_failureprove
py verify.py S1
```

### 25–29 · 第二轮事先登记的研究（共用一个仓库）

14–24 的失败集中在成本、样本外衰减、收益来自大盘三种，所以第二轮只挑换手低、说得出是谁在付钱、多空对冲的做法：做空新上线的币，以及三个持仓拥挤度指标。测之前同样把规则、参数和通过标准写死（[事先登记_第二轮.md](repos/factor_study2_failureprove/事先登记_第二轮.md)，并记下文件的 SHA-256）。**5 个全部失败**，没有一个进入“待观察”。

- **门槛随累计个数提高到 t ≥ 3.1。** 两轮累计 19 个候选。下面每一条的 t 都按这个门槛读。
- 数据是币安全部 U 本位永续（含已下架的）的日线、成交额、资金费，加上官方归档的持仓量和多空比；成本单边 0.10%，计入资金费；训练段到 2023 年底，验证段从 2024 年起。
- 这 5 条共用一个仓库 [factor_study2_failureprove](repos/factor_study2_failureprove/)（需要 pandas、numpy），每条用自己的编号单独复现。总览见 [FAILURE_REPORT.md](repos/factor_study2_failureprove/FAILURE_REPORT.md)。

### 25 · 做空新上线的币（第 7–90 天）

每周日收盘，做空上线第 7 到 90 天、日成交额不低于 1000 万美元的新币永续（每个最多占资金的 5%，合计最多 50%），同时等额做多 20 个最活跃的老币对冲。检验的是“新币上线后都会跌，所以做空它”。（[档案](repos/factor_study2_failureprove/reports/25_N1_new_listing_short_7_90.md)）

- **新币确实跌，但做空吃不到这个跌幅。** 不经过回测直接统计：442 个新币从上线第 7 天持有到第 90 天，76% 下跌，中位数 −39.0%，平均却是 +12.3%，因为少数暴涨的币把平均数拉成了正的。做空吃的是平均数，不是中位数：空头一侧的价格盈亏是每年 −9.1%。
- **牛市里被逼空。** 2021 年和 2024 年，空头一侧在价格上分别亏掉 56.9% 和 34.5%（按日盈亏相加，占资金的比例）；最差的一周组合亏 37.9%，最大回撤 −81.3%。
- **新币下跌的年份，资金费把利润吃掉。** 2025、2026 年空头一侧在价格上赚了 5.7%、34.7%，但付出的资金费是 41.2%、23.3%（同样按日相加）。窗口内做空平均每年要付约 11.6% 的资金费，说明做空新币的人已经很多了。
- **对冲和变体都救不了。** 全区间年化 −8.5%（t = −0.59），训练段 +3.8%，验证段 −23.3%；只用 BTC 对冲是 −2.2%；5 个邻近变体全部为负。
- 剩下的线索：新币会跌这件事是真的：上线第 7 天买入、持有到第 90 天，76% 的币是亏的，中位数 −39.0%。能用的结论是“别在上线头几个月买新币”，而不是“做空它”。负的资金费说明做空这个方向已经很拥挤。

```bash
git clone repos/factor_study2_failureprove/
cd factor_study2_failureprove
py verify.py N1
```

### 26 · 做空新上线的币（第 91–365 天）

和 25 一样，换成上线第 91 到 365 天的币，避开刚上线时的炒作。（[档案](repos/factor_study2_failureprove/reports/26_N2_new_listing_short_91_365.md)）

- **同样是少数暴涨拉高平均。** 380 个新币从上线第 91 天持有到第 365 天，74% 下跌，中位数 −51.2%，平均却是 +58.7%。空头一侧的价格盈亏是每年 −17.7%。
- **2021 年一年亏掉近一半。** 组合 2021 年 −44.1%：上线不到一年的币在牛市里涨得比老币多得多，空头一侧的亏损远大于多头一侧的盈利。
- **两段都是负的。** 训练段年化 −9.3%（t = −0.72），验证段 −6.6%（t = −0.43）；5 个邻近变体、3 项压力测试全部为负。
- **这个窗口里资金费不是问题**（空头一侧每年 +0.3%），亏在价格上。
- 剩下的线索：和第 25 条一样：上线第 91 天买入、持有到第 365 天，74% 下跌，中位数 −51.2%。结论同样是不要买，而不是做空。

```bash
git clone repos/factor_study2_failureprove/
cd factor_study2_failureprove
py verify.py N2
```

### 27 · 散户多空比（反向）

每周日收盘，在成交额最高的 30 个有永续合约的币里，做多“全部账户多空人数比”最低的 10 个、做空最高的 10 个，等权，持有一周。检验的是“多空比是反向指标”。（[档案](repos/factor_study2_failureprove/reports/27_P1_retail_ls_ratio.md)）

- **样本外反过来了。** 训练段（到 2023 年底）年化 +18.8%（t = 2.10），验证段 −12.0%（t = −1.18）；2023 年一年 +71.2%，之后三年是 −8.7%、−9.5%、−19.2%。
- **赚的主要是资金费，不是指标。** 拆开看：两侧的资金费合计约每年 +4.7%，价格盈亏合计约 +2.6%，成本 2.8%。散户扎堆做多的币正好是资金费高的币，这个指标大体上是资金费的另一种读法。
- **换一种算法就变号。** 信号改成一周的变化，年化 −12.6%（t = −1.96）；每边 6 个时 t = 0.57。
- **全区间不显著。** t = 0.62，零成本也只有 1.04。

```bash
git clone repos/factor_study2_failureprove/
cd factor_study2_failureprove
py verify.py P1
```

### 28 · 大户持仓多空比（跟随）

和 27 一样，信号换成“大户持仓多空比”，方向是跟随：做多大户最偏多的 10 个、做空最偏空的 10 个。（[档案](repos/factor_study2_failureprove/reports/28_P2_top_trader_ratio.md)）

- **方向是负的。** 年化 −8.5%（t = −1.49），训练段 −7.0%、验证段 −10.2% 都亏；4 个邻近变体全部为负（t 从 −2.43 到 −1.25）。
- **跟着大户还要倒贴资金费。** 两侧资金费合计每年约 −4.4%：大户持仓偏多的币资金费更高，做多它们要付钱。
- **可用的数据很短。** 归档里这个字段 2022 年几乎是空的，321 周里实际有仓位的只有 216 周，主要在 2023 年以后，训练段只有一年左右。

```bash
git clone repos/factor_study2_failureprove/
cd factor_study2_failureprove
py verify.py P2
```

### 29 · 持仓量增速（反向）

和 27 一样，信号换成持仓量一周的增速：做多增长最慢的 10 个、做空增长最快的 10 个。检验的是“持仓量暴增说明杠杆过热”。（[档案](repos/factor_study2_failureprove/reports/29_P3_oi_growth.md)）

- **方向和流行说法相反。** 做空持仓量增长最快的、做多最慢的：年化 −20.5%（t = −3.12），零成本也是 −14.2%（t = −2.18）；有仓位以来每一年都亏。
- **亏在多头一侧。** 持仓量增长最慢（常常是在减少）的币之后继续走弱：多头一侧的价格盈亏每年 −16.9%，空头一侧 +2.6%。
- **换手高。** 年换手 63 倍，成本每年 6.3%。
- **反过来做也不够。** 把方向反过来（不是登记的候选，只作说明）：零成本年化 +14.1%（t = 2.20），扣成本后 +7.9%（t = 1.23），验证段 +0.3%（t = 0.03）。
- 剩下的线索：持仓量增长快的币之后表现更好，方向和商品期货上的文献（Hong、Yogo）一致。但扣成本后不显著，验证段接近零，而且这是事后看到的方向，不能当成结论。

```bash
git clone repos/factor_study2_failureprove/
cd factor_study2_failureprove
py verify.py P3
```

### 30 · 技术指标规则大全（467 条，30 币等权）

把常见技术指标（均线、MACD、RSI、布林带、KD、通道突破、一目均衡表、SuperTrend 等 21 类）展开成 467 条只做多的日线规则，每周日选成交额最高的 30 个币，每条规则在每个币上各自给信号。规则清单和通过标准同样是事先登记的。问的不是“哪一条好”，而是“最好的那一条，扣掉试了 467 条的运气之后还剩不剩”。

- **最好的一条经不起“试了 467 条”的校正。** 超额 t 最高的是“距 50 日低点涨 5% 买 距高点跌 5% 卖”，t = 2.85。如果 467 条全都没有择时能力，光靠运气，最大 t 的 95% 分位就有 3.28。Reality Check 的 p = 0.16，离登记的门槛 0.0024 很远。
- **成本。** 零成本时 p = 0.065（最大 t 3.20）；扣单边 0.10% 后 p = 0.16；成本翻倍后 p = 0.34（最大 t 2.50）。
- **样本外。** 只看训练段，最好的规则是“30 日涨幅 >5% 持有”（训练段 t 2.63），它在验证段的超额 t 只有 0.48。训练段前 10% 的 46 条规则合在一起，验证段 t 也只有 0.90。均线两类在验证段的 t 中位数是 0.00 和 −0.19。
- **逆势、摆动类没有择时能力。** 随机指标 KD 的 12 条规则超额全部为负（t 中位数 −2.05）。布林带回归、RSI 超卖买入、连跌接多、日历这几类，在类内部做同样的检验，p 都在 0.33 以上。
- 剩下的线索：趋势类规则（均线、MACD、布林带突破、SuperTrend、一目均衡表等）超额为正的占 89% 到 100%，方向一致，但没有一条单独显著。它们实在的作用是降回撤：一直持有这 30 个币，夏普 0.43、最大回撤 −94.9%；467 条里夏普超过持有的占 58%，夏普最高的一条（距 50 日低点涨 5% 买 距高点跌 5% 卖）夏普 1.18、最大回撤 −21.1%。可以当风控，不能当成稳定的超额来源。

```bash
git clone repos/d1_indicator_zoo_failureprove/
cd d1_indicator_zoo_failureprove
py verify.py
```

### 31–34 · 第四轮事先登记的研究：卖波动率（共用一个仓库）

前三轮没有一个通过，这一轮测机构里最经典的“有人付钱给你”的收益：期权的波动率溢价。数据是 Deribit 期权的历史逐笔成交，成交价用“主动卖出”的成交（卖给买一价）。规则和通过标准同样是事先登记的（[事先登记_第四轮.md](repos/w1_short_straddle_failureprove/事先登记_第四轮.md)）。**4 个全部失败。**

- 累计 25 个候选，门槛是 t ≥ 3.1。
- 这 4 条共用一个仓库 [w1_short_straddle_failureprove](repos/w1_short_straddle_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/w1_short_straddle_failureprove/FAILURE_REPORT.md)。

### 31 · 每周卖出 BTC 平值跨式（不对冲）

每个周五在 Deribit 上卖出下周五到期的 BTC 平值看涨和看跌各一张（按买一侧的真实成交价），持有到期，每周的名义金额等于全部资金。检验的是“卖期权收波动率溢价”。（[档案](repos/w1_short_straddle_failureprove/reports/31_V1_btc_short_straddle.md)）

- **收到的权利金和赔出去的几乎一样多。** 平均每周收权利金 5.94%，到期平均赔付 5.83%（都按进场时的现货价计）。按买一价卖出时，成交的隐含波动率平均 55%，而之后一周实际走出来的波动率是 60%：在周度平值期权上，“隐含高于实现”这个前提在这段样本里不成立。
- **亏损集中在少数几周。** 385 周里赚钱的周占 63%，但全部加起来只有 +14%，其中最差的 5 周合计 −134%。最差的一周（2020-03-13 到期）亏 38.8%，最大回撤 −77.3%。
- **对成交价极其敏感。** 权利金打 95 折（成交价再差 5%），年化变成 −13.4%；打 90 折是 −28.7%；费用翻倍是 −2.0%。
- **全区间 t = 0.12。** 训练段年化 +0.7%（t = 0.03），验证段 +3.7%（t = 0.21）；2020、2021、2023、2024 年为负。
- 剩下的线索：卖方的优势如果存在，也薄到被买卖价差吃掉：用全部成交的均价（接近中间价）再打 97 折是 −6.4%，按买一价是 +1.9%，差别就在这几个点的成交价上。对做市商（挂单、赚价差）和对散户（吃单、付价差）来说，这是两个不同的策略。

```bash
git clone repos/w1_short_straddle_failureprove/
cd w1_short_straddle_failureprove
py verify.py V1
```

### 32 · 每周卖出 ETH 平值跨式（不对冲）

和 31 一样，换成 ETH。（[档案](repos/w1_short_straddle_failureprove/reports/32_V2_eth_short_straddle.md)）

- **权利金抵不掉赔付。** 平均每周收权利金 7.26%，到期平均赔付 7.27%。成交的隐含波动率平均 67%，之后一周实际的波动率是 71%。
- **两段都是负的。** 全区间年化 −3.8%（t = −0.24），训练段 −3.2%，验证段 −4.8%；2020、2021、2022、2023、2024、2025 年为负，最大回撤 −86.9%。
- **变体全部为负。** 下午进场 −5.0%，全部成交均价打 97 折 −23.5%，宽跨式 −14.1%。
- **成交稀疏。** 382 周里只有 332 周找得到两条腿都有主动卖出成交的行权价，每周用到的成交笔数中位数只有 18 笔。

```bash
git clone repos/w1_short_straddle_failureprove/
cd w1_short_straddle_failureprove
py verify.py V2
```

### 33 · 每周卖出 BTC 平值跨式（每天对冲）

和 31 一样，另外每天用永续合约把 delta 对冲掉，只留下波动率的敞口。（[档案](repos/w1_short_straddle_failureprove/reports/33_V3_btc_short_straddle_hedged.md)）

- **对冲把风险降下来了，收益仍然不显著。** 每天对冲之后，最差的一周从 38.8% 降到 17.8%，最大回撤从 −77.3% 降到 −38.5%，年化 +6.8%，但 t 只有 0.98（训练段 0.65，验证段 0.97）。
- **对冲本身要花钱。** 每天调一次，对冲成本每年约 5.5%。
- **对成交价同样敏感。** 权利金打 95 折，年化变成 −8.5%；打 90 折 −23.8%；费用翻倍 −2.5%。
- **变体不稳。** 下午进场 +14.4%（t = 2.21），全部成交均价打 97 折 +0.8%，宽跨式 +3.8%（t = 0.88）：同一个策略换个进场时间差一倍，说明结果很依赖成交价的细节。
- 剩下的线索：每天对冲的 BTC 版本是四个里唯一为正的（年化 +6.8%，下午进场的变体 t = 2.21），但没有过任何一条门槛，而且下午进场是事后看到的。要判断它需要更细的数据（挂单价、盘口深度），日线级别的回测判断不了。

```bash
git clone repos/w1_short_straddle_failureprove/
cd w1_short_straddle_failureprove
py verify.py V3
```

### 34 · 每周卖出 ETH 平值跨式（每天对冲）

和 33 一样，换成 ETH。（[档案](repos/w1_short_straddle_failureprove/reports/34_V4_eth_short_straddle_hedged.md)）

- **对冲之后还是负的。** 年化 −5.0%（t = −0.59），训练段 −1.9%，验证段 −9.9%；最大回撤 −62.0%。
- **权利金本来就不够。** 平均每周收 7.26%，赔 7.27%；对冲成本每年还要约 5.7%。
- **压力测试和多数变体为负。** 权利金打 95 折 −21.4%，费用翻倍 −13.4%；全部成交均价打 97 折 −13.0%，宽跨式 −10.5%。

```bash
git clone repos/w1_short_straddle_failureprove/
cd w1_short_straddle_failureprove
py verify.py V4
```

### 35–37 · 第五轮事先登记的研究：配对交易（共用一个仓库）

前面测的都是单个币的择时、按指标排队的多空，或者卖期权。这一轮测“两个币之间的价差会收回来”这一类。规则和通过标准同样是事先登记的（[事先登记_第五轮.md](repos/pairs_trading_failureprove/事先登记_第五轮.md)）。**3 个全部失败。**

- 累计 28 个候选，门槛是 t ≥ 3.2。成本单边 0.10%，多空都用永续合约并计入资金费。
- 这 3 条共用一个仓库 [pairs_trading_failureprove](repos/pairs_trading_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/pairs_trading_failureprove/FAILURE_REPORT.md)。

### 35 · 距离法配对交易

每 4 周在成交额最高的 30 个币里，挑过去 180 天走势最贴近的 10 对；之后 4 周里，一对的价差超过 2 倍标准差就做空高的、做多低的，价差收回来平仓。配对交易最经典的做法。（[档案](repos/pairs_trading_failureprove/reports/35_S1_distance_pairs.md)）

- **零成本也不赚。** 全区间年化 −2.7%（t = −0.78），不扣成本也是 −1.0%（t = −0.30）：价差拉开之后并没有收回来的倾向。
- **两段都为负。** 训练段年化 −3.3%，验证段 −2.0%；7 年里 2021、2022、2023、2024、2025、2026 年为负。
- **4 个邻近变体全部为负。** 依次是 −3.4%、−2.6%、−3.7%、−8.4%（阈值 1.5σ、阈值 2.5σ、形成期 90 天、取 20 对）。
- **拆开看。** 做空的一侧（涨得多的那个币）每年在价格上亏 6.0%，做多的一侧赚 +5.3%，合起来接近零，再扣成本每年 1.7%。

```bash
git clone repos/pairs_trading_failureprove/
cd pairs_trading_failureprove
py verify.py S1
```

### 36 · 协整配对交易

和 35 一样，选对的方法换成协整检验：用对数价格回归，挑残差最像“会回到均值”的 10 对。（[档案](repos/pairs_trading_failureprove/reports/36_S2_cointegration_pairs.md)）

- **方向是反的，而且显著。** 全区间年化 −16.7%（t = −3.24），零成本也是 −14.6%（t = −2.84），7 年里每一年都亏，最大回撤 −71.3%。
- **形成期里看起来协整，到了交易期继续拉开。** 做空的一侧每年在价格上亏 24.0%，做多的一侧只赚 +9.5%：被判成“偏高”的币之后继续跑赢。
- **变体。** 开仓阈值 1.5σ 是 −21.8%，2.5σ 是 −12.6%，取 20 对是 −18.2%，形成期 90 天是 −1.0%。
- **反过来做是事后的方向，也没到门槛。** 把方向反过来（赌价差继续拉开；不是登记的候选，只作说明）：零成本年化 +14.6%（t = 2.84），扣成本后 +12.5%（t = 2.44），训练段 t 1.58，验证段 t 2.07。
- 剩下的线索：在成交额最高的这批币里，价差拉开之后更常见的是继续拉开，而不是收回来。这和合集第 14 条（一周动量在零成本下为正）、第 18 条（一日反转零成本也亏）是同一件事的不同侧面。反过来做扣成本后 t = 2.44，没到门槛，而且是事后看到的方向，需要新数据确认，不能当成结论。

```bash
git clone repos/pairs_trading_failureprove/
cd pairs_trading_failureprove
py verify.py S2
```

### 37 · ETH/BTC 比值回归

ETH/BTC 的比值相对过去 90 天偏离超过 2 倍标准差，就赌它回来：偏高做空 ETH、做多 BTC，偏低反过来。（[档案](repos/pairs_trading_failureprove/reports/37_S3_ethbtc_ratio.md)）

- **没有信号。** 全区间年化 +0.7%（t = 0.09），零成本 +2.0%（t = 0.29）。
- **样本外为负。** 训练段年化 +2.4%，验证段 −1.4%；2025 年一年 −19.3%。
- **变体有正有负。** 窗口 60 天、180 天，阈值 1.5、2.5，依次是 −5.4%、−0.7%、−1.6%、+3.1%。
- **次数太少。** 六年多只开仓 36 次，就算有效果，统计上也说明不了。

```bash
git clone repos/pairs_trading_failureprove/
cd pairs_trading_failureprove
py verify.py S3
```

### 38–40 · 第七轮事先登记的研究：日历和时段（共用一个仓库）

这一轮测要用小时线才能检验的三种说法，都是“到了某个时刻就该做什么”。规则和通过标准同样是事先登记的（[事先登记_第七轮.md](repos/h1_calendar_failureprove/事先登记_第七轮.md)）。**3 个全部失败。**

- 累计 36 个候选（其中第六轮的 5 个是下面的第 41–45 条，公开得晚），门槛是 t ≥ 3.2。用 BTC 永续的 1 小时线，每次开仓、平仓各付 0.10%，计入资金费。
- 这 3 条共用一个仓库 [h1_calendar_failureprove](repos/h1_calendar_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/h1_calendar_failureprove/FAILURE_REPORT.md)。

### 38 · CME 缺口回补

CME 的比特币期货周五收盘、周日开盘，中间价格跳开的那一段叫缺口。缺口不小于 1% 时，周日开盘就往回补的方向做（向上的缺口做空，向下的做多），碰到周五收盘价就平，一周没碰到也平。（[档案](repos/h1_calendar_failureprove/reports/38_G1_cme_gap.md)）

- **回补比例没有流传的那么高，而且不回补的时候亏得多。** 360 个周末里缺口不小于 1% 的有 186 个，一周内回补的占 69%（24 小时内 42%）。回补的平均赚 2.4%，没回补的 57 笔平均亏 7.9%。合起来赚钱的占 72%，平均每笔却是 −0.74%。
- **不是成本问题。** 全区间年化 −19.5%（t = −1.60），最大回撤 −88.0%；不扣成本也是 −14.0%。7 年里 6 年为负。
- **亏的那几笔都在大行情里。** 2020-03-08 那个周末向下跳了 9.5%，往回做之后一周亏 35.2%；2023-03-12 向上跳了 5.9%，亏 25.9%。周末跳得大，往往是有事发生，行情接着走。
- **和 CME 关系不大。** 把“周五收盘”换成一周里别的日子，同样隔两天、同样的规则，回补比例是 46% 到 63%，年化 −36.6% 到 +0.5%。价格本来就来回波动，两天前的价位之后被碰到是常事。
- **变体。** 门槛 0.5%、门槛 2%、最多拿 48 小时、加止损，依次是 −23.2%、−18.5%、−17.8%、−23.3%；换成 ETH 是 +11.6%（t = 0.60），不显著，也和 BTC 的结果相反。

```bash
git clone repos/h1_calendar_failureprove/
cd h1_calendar_failureprove
py verify.py G1
```

### 39 · 议息前 24 小时做多

美联储每次例行议息声明前 24 小时做多 BTC，声明发布时平仓。股票上有名的“议息前漂移”搬到 BTC 上。（[档案](repos/h1_calendar_failureprove/reports/39_F1_pre_fomc.md)）

- **全靠 2020 年。** 54 次里上涨的占 63%，不扣成本平均每次 +0.81%。分年看 2020 年 +35.6%，之后是 2021 −6.0%、2022 +11.9%、2023 +3.1%、2024 −3.4%、2025 −0.7%、2026 −4.0%；去掉 2020 年，年化只剩 +0.3%（t = 0.10）。
- **样本外为负。** 训练段年化 +10.3%（t = 1.95），验证段 −2.6%（t = −0.74）。
- **不是议息带来的。** 把同样的 24 小时挪到前一周、后一周、前两周、后两周（都不是议息的日子），不扣成本平均每次是 +0.72%、+0.22%、+0.28%、+0.58%。这几年 BTC 本来就是涨的，随便哪个 24 小时平均都是正的。
- **统计上不显著。** 全区间年化 +4.8%，t = 1.41，对 BTC 回归后的超额 t = 1.13；4 个变体依次是 +4.1%、+5.2%、+4.4%、+0.3%。

```bash
git clone repos/h1_calendar_failureprove/
cd h1_calendar_failureprove
py verify.py F1
```

### 40 · 每天 21–23 点（UTC）做多

每天 UTC 21 点买入 BTC、23 点卖出。出处是 Quantpedia 收录的一篇论文，称这两个小时的收益明显更高。（[档案](repos/h1_calendar_failureprove/reports/40_T1_hours_21_23.md)）

- **手续费。** 每天一进一出，单边 0.10% 一年就是 73%。全区间年化 −47.4%（t = −8.05），每一年都亏，累计 −96.5%。
- **这个时段效应本身是真的。** 不扣成本年化 +25.6%（t = 4.35），训练段 t = 3.24，验证段 t = 2.99；在 23 个两小时时段里排第 1，紧挨着的 20–22 点是 +22.9%；ETH 上也有（+31.4%，t = 4.01）。原文是 2022 年发表的，在它之后的年份里这个现象还在（不扣成本时 2022 年 −13.7%、2026 年 −3.9%，其余年份为正）。
- **但每笔只有 +0.07%。** 来回的成本超过这个数就是亏的：单边 0.05% 是 −10.9%；按挂单费率单边 0.02% 算是 +11.0%（t = 1.87），而且挂单不保证成交。
- **变体全部为负。** 20–22 点、22–24 点、只做周一到周五、换成 ETH，依次是 −50.1%、−71.3%、−33.2%、−41.6%。
- 剩下的线索：UTC 21 点到 23 点这两个小时，BTC 平均是涨的：不扣成本 t = 4.35，训练段和验证段各自都接近 3，ETH 上也成立，窗口是原文事先给定的，不是这里挑出来的。它不够付吃单的手续费，不能当成一个策略。能想到的用处是“反正要成交的时候挑时间”：同一笔买入放在 21 点比放在 23 点平均便宜约 0.07%。这个用法没有单独检验过。

```bash
git clone repos/h1_calendar_failureprove/
cd h1_calendar_failureprove
py verify.py T1
```

### 41–45 · 第六轮事先登记的研究：代币事件（共用一个仓库）

测“某件事发生前后做空”这一类：代币解锁、币安下架公告、币安观察标签。规则和通过标准同样是事先登记的（[事先登记_第六轮.md](repos/token_events_failureprove/事先登记_第六轮.md)）。**5 个全部失败。**

- 这一轮做在第七轮（38–40）之前，公开得晚，所以编号排在后面。登记时累计 33 个候选，门槛是 t ≥ 3.2。做空事件里的币，等额做多 20 个最活跃的老币对冲；成本单边 0.10%，计入资金费。
- **第 41–43 条不能只靠仓库复现**：解锁时间表来自 DefiLlama，它的使用条款不允许转载，数据和下载脚本都没有放进仓库（需要的文件格式见 [data/README.md](repos/token_events_failureprove/data/README.md)）。第 44、45 条可以直接复现。
- 这 5 条共用一个仓库 [token_events_failureprove](repos/token_events_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/token_events_failureprove/FAILURE_REPORT.md)。

### 41 · 解锁前 14 天做空

团队、顾问、投资人的筹码一次解锁不少于流通量的 1% 时，提前 15 天做空这个币，解锁前一天平仓，同时等额做多 20 个最活跃的老币对冲。检验的是“解锁前会砸盘”。（[档案](repos/token_events_failureprove/reports/41_U1_short_before_unlock.md)）

- **多数会跌，但幅度很小。** 792 个事件里，解锁前 14 天下跌的占 63%（流传的说法是 90%），中位数 −5.5%；减去同期 30 币等权篮子之后，跑输的占 65%，平均只有 −1.5%。按解锁量占流通量分：1–5%：623 个，相对大盘平均 −0.9%；5–10%：98 个，相对大盘平均 −4.2%；10% 以上：71 个，相对大盘平均 −3.1%。
- **挑日子没有用。** 同样的币、同样多的事件，把日期换成随机的，重复 40 次，t 平均 0.96；真实日期的 t 是 1.15，40 次里有 12 次不比它差。那点正收益来自“这批还在解锁期的币整体跑输老币”，和解锁那一天无关。
- **不显著，也不稳定。** 全区间年化 +4.3%（t = 1.15），前段 t = 1.25，后段 t = 0.84；2024 年 +20.3%、2025 年 +22.2%、2026 年 −19.5%。
- **做空一侧赚的被吃掉大半。** 空头一侧在价格上每年赚 10.5%，付资金费 1.1%；对冲篮子每年亏 2.6%，另付资金费 0.5%；成本每年 2.0%。成本三倍后只剩 +0.4%。
- **变体。** 窗口 7 天、窗口 30 天、门槛 0.5%、门槛 5%、只用 BTC 对冲，依次是 +1.2%、+7.3%、+5.0%、+0.8%、+8.5%，t 最高 1.64。
- 剩下的线索：还在解锁期的币整体跑输老币，这在真实日期和随机日期的结果里都看得到（t 在 1 上下），但没有到显著的程度，也和解锁的日子无关。“解锁前会跌”作为描述大体成立（63% 下跌），作为交易依据不成立。

```bash
git clone repos/token_events_failureprove/
cd token_events_failureprove
py verify.py U1      # 没有 DefiLlama 数据时只显示归档数字
```

### 42 · 解锁后 14 天做空

和 41 一样，换成解锁前一天做空、拿到解锁后第 13 天。检验的是“解锁之后还会跌”。（[档案](repos/token_events_failureprove/reports/42_U2_short_after_unlock.md)）

- **解锁之后并没有明显多跌。** 781 个事件里，解锁后 14 天下跌的占 59%，中位数 −3.9%；减去同期 30 币等权篮子之后，平均只有 −0.8%。按解锁量占流通量分：1–5%：613 个，相对大盘平均 −0.6%；5–10%：98 个，相对大盘平均 −2.9%；10% 以上：70 个，相对大盘平均 +0.1%。
- **前段是亏的。** 2023 年底以前年化 −3.3%（t = −1.43），2024 年以后 +11.4%（t = 1.56）；全区间 t = 0.95。
- **随机日期更好。** 同样的币、同样多的事件，日期换成随机的，重复 40 次，t 平均 1.29，其中 30 次不比真实日期差。
- **经不起成本。** 成本翻倍 +1.4%，成本三倍 −0.6%，晚一天执行 +2.0%。
- **变体。** 窗口 7 天、窗口 30 天、门槛 0.5%、门槛 5%、只用 BTC 对冲，依次是 +3.8%、+2.0%、+5.1%、+0.2%、+4.5%，t 最高 1.73。
- 剩下的线索：和第 41 条相同：跑输是这批币的常态，不是解锁那一天带来的。

```bash
git clone repos/token_events_failureprove/
cd token_events_failureprove
py verify.py U2      # 没有 DefiLlama 数据时只显示归档数字
```

### 43 · 稀释多空（空临近解锁的，多已经放完的）

每周做空未来 30 天有大额解锁的币，做多筹码已经放完的币。检验的是“解锁压力大的币跑输”。（[档案](repos/token_events_failureprove/reports/43_U3_dilution_long_short.md)）

- **方向和说法一致，但太吵。** 全区间年化 +9.3%，t 只有 1.20，最大回撤 −29.2%；2021 年一年 −15.4%。前段 t = 0.53，后段 t = 1.30。
- **收益来自多头那一组，不是来自做空解锁币。** 多头（筹码已经放完的币，平均 22 个）每年在价格上赚 +19.4%；空头（临近大额解锁的币，平均 13 个）每年在价格上是 −5.8%，做空它们本身是亏的。
- **把多头换成普通的对冲篮子就没有了。** 这个变体年化 −2.2%（t = −0.24）。
- **其余变体。** 空头门槛 0.5%、空头门槛 3%、改看未来 90 天，依次是 +11.1%、+3.3%、+8.7%；对市场回归后的超额 t = 0.87。
- 剩下的线索：方向和流传的说法一致（临近大额解锁的币跑输筹码已经放完的币），多空年化 +9.3%，但 t 只有 1.20，而且主要来自多头那一组。需要更长的样本才能下结论。

```bash
git clone repos/token_events_failureprove/
cd token_events_failureprove
py verify.py U3      # 没有 DefiLlama 数据时只显示归档数字
```

### 44 · 下架公告后做空

币安公告要下架某个币，当天收盘做空它的合约，拿到合约下架。检验的是“被下架的币会暴跌”。（[档案](repos/token_events_failureprove/reports/44_D1_short_after_delist_notice.md)）

- **跌在公告当天，这一段吃不到。** 62 个当时有合约的下架事件，公告当天下跌的占 87%，中位数 −21.3%。规则是公告当天收盘才进场，检验的是看到公告再动手的人。
- **之后多数继续跌，平均却是涨的。** 从公告当天收盘拿到合约下架（中位数 6 天），下跌的占 76%，中位数 −15.5%，平均是 +21.1%：少数被逼空暴涨的把平均数拉成了正的（ALPACA +1709%、AERGO +320%、HFT +154%、A2Z +139%）。
- **合格的事件太少。** 满足成交额条件、实际开仓的只有 17 个，按登记的规则直接记为失败（样本不足）。这 17 个的结果是年化 +0.5%（t = 0.32）。
- **放宽门槛就亏。** 成交额门槛降到 200 万美元有 44 个事件，年化 −10.2%（t = −0.93），最差的一天亏 25.3%，最差的一周亏 31.1%。
- 剩下的线索：能用的结论是反过来的：别在下架公告之后去做空流动性差的币。多数时候小赚，偶尔一次被逼空亏掉很多，和合集第 25 条（做空新上线的币）是同一种死法。

```bash
git clone repos/token_events_failureprove/
cd token_events_failureprove
py verify.py D1
```

### 45 · 观察标签后做空

币安给某个币打上观察标签，当天收盘做空它的合约，拿 30 天。检验的是“观察标签是下架预备队”。（[档案](repos/token_events_failureprove/reports/45_M1_short_after_monitoring_tag.md)）

- **消息当天就反映完了。** 93 个事件，公告当天下跌的占 92%，中位数 −12.0%，这一段吃不到。之后 30 天下跌的占 67%，但减去同期 30 币等权篮子之后平均是 +0.4%，什么都不剩。
- **同样有逼空。** 打标签之后涨得最多的：SYN +282%、VOXEL +177%、BSW +125%、FLM +106%。
- **不显著。** 实际开仓 34 个事件，全区间年化 +3.1%（t = 1.02），前段 t = 0.97，后段 t = 0.31。
- **变体。** 拿 14 天、拿 60 天、成交额门槛 200 万美元、只用 BTC 对冲，依次是 +2.8%、+7.2%、−2.8%、+5.4%；门槛放宽后有 73 个事件，最差的一周亏 25.5%。

```bash
git clone repos/token_events_failureprove/
cd token_events_failureprove
py verify.py M1
```

### 46–48 · 第八轮事先登记的研究：成交量和流动性（共用一个仓库）

前面几轮里成交量只当过筛选条件，这一轮把它当信号来测。规则和通过标准同样是事先登记的（[事先登记_第八轮.md](repos/volume_liquidity_failureprove/事先登记_第八轮.md)）。**3 个全部失败。**

- 累计 39 个候选，门槛是 t ≥ 3.3。数据和币池同第 14–18 条：成交额最高的 30 个币，多空都用永续合约，每周调仓，成本单边 0.10%，计入资金费。
- 这 3 条共用一个仓库 [volume_liquidity_failureprove](repos/volume_liquidity_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/volume_liquidity_failureprove/FAILURE_REPORT.md)。

### 46 · 非流动性溢价

教科书里的“非流动性溢价”：同样的成交额把价格推得越远，这个币越不流动。每周做多最不流动的 10 个币，做空最流动的 10 个。（[档案](repos/volume_liquidity_failureprove/reports/46_L1_illiquidity_premium.md)）

- **方向是反的。** 全区间年化 −18.6%（t = −1.84），验证段 −34.0%（t = −2.83），对 BTC 回归后的超额 t = −2.19，最大回撤 −78.9%。
- **亏在做空的那一边。** 被做空的是币池里流动性最好的 10 个币，也就是 BTC、ETH 这一类大币；它们每年在价格上让空头亏 24.3%，做多的那 10 个流动性差的币每年只赚 +4.1%。这个组合实际上是“空大币、多小币”，和合集第 24 条（多 BTC 空山寨）正好反着。
- **变体全部为负。** 池子 50 个、每边 6 个、按波动率倒数加权、窗口 60 天，依次是 −13.3%、−24.3%、−13.9%、−22.6%。换成最简单的成交额水平（做多成交额最低的 10 个）也是 −14.1%（t = −1.64）。
- **越近越差。** 2024 年 −42.6%、2025 年 −30.0%、2026 年 −14.6%；7 年里 5 年为负。
- 剩下的线索：在成交额最高的这批币里，流动性越好的币表现越好，持有冷门币没有得到补偿，和原文在股票上的方向相反。反过来做（多流动性好的、空流动性差的）是事后的方向，t 的绝对值也只有 1.84，不能当成结论。

```bash
git clone repos/volume_liquidity_failureprove/
cd volume_liquidity_failureprove
py verify.py L1
```

### 47 · 成交量冲击

“放量的币要涨”：每周做多成交额相对自己过去 8 周放大最多的 10 个币，做空萎缩最多的 10 个。（[档案](repos/volume_liquidity_failureprove/reports/47_L2_volume_shock.md)）

- **没有信号。** 全区间年化 +6.1%（t = 0.64），不扣成本也只有 +10.9%（t = 1.15）；训练段 t = 0.38，验证段 t = 0.59。
- **变体有正有负。** 池子 50 个 −2.5%、每边 6 个 +10.5%、按波动率倒数加权 +7.2%、改看 14 天 −4.5%。
- **换手高。** 放量倍数每周都在变，年换手 48 倍，成本每年 4.8%；成本翻倍后只剩 +1.3%。
- **分年不稳定。** 2021、2022、2026 年为负，其中 2022 年 −24.4%、2026 年 −22.4%。

```bash
git clone repos/volume_liquidity_failureprove/
cd volume_liquidity_failureprove
py verify.py L2
```

### 48 · 量价配合

“量价配合”：只在放量的那一半币里做一周动量，做多涨得最多的 5 个，做空跌得最多的 5 个。（[档案](repos/volume_liquidity_failureprove/reports/48_L3_volume_confirmed_momentum.md)）

- **加了成交量条件，比不加更差。** 只在放量的币里做 7 天动量：年化 +10.7%（t = 0.74）。不看成交量、直接做涨幅最高和最低各 5 个：+27.3%（t = 1.91）。在缩量的那一半里做同样的事：+20.1%（t = 1.70）。“放量上涨才是真涨”在这里不成立，放量的那一半里动量反而更弱。
- **训练段是负的。** 训练段 t = −0.11，验证段 t = 1.60；2022 年 −20.1%、2023 年 −27.6%，最大回撤 −66.3%。
- **经不起成本和延迟。** 年换手 83 倍，成本每年 8.3%；成本翻倍 +2.4%，晚一天执行 +1.9%。
- **变体。** 池子 50 个、每边 3 个、按波动率倒数加权、都改看 14 天，依次是 +12.9%、+33.2%、+0.8%、+16.8%，t 最高 1.81。
- 剩下的线索：不加成交量条件的 7 天动量，不扣成本 t = 2.51，扣成本后 1.91，和合集第 14 条的结果一致：一周动量是有的，但不够显著，也经不起成本。成交量条件没有帮上忙。动量在缩量的那一半里更强一些（t = 1.70），这是事后看到的，需要新数据确认。

```bash
git clone repos/volume_liquidity_failureprove/
cd volume_liquidity_failureprove
py verify.py L3
```

### 49–53 · 第九轮事先登记的研究：链上指标择时（共用一个仓库）

前面八轮用的都是交易所里的数据。这一轮测“看链上数据决定该不该持有比特币”的几个流传最广的说法。规则和通过标准同样是事先登记的（[事先登记_第九轮.md](repos/onchain_timing_failureprove/事先登记_第九轮.md)）。**登记 6 个，5 个失败**；另外 1 个没有被判为失败，不在这里。

- 累计 45 个候选，门槛是 t ≥ 3.3。只做 BTC 现货的满仓 / 空仓，指标晚一天使用，每次进出成本 0.10%，2012-01-01 到 2026-05-23，训练段到 2019 年底。
- 看的是**择时超额**：规则每天的净收益对 BTC 当天涨跌回归后的截距。只做多的规则光看收益没有意义，这段时间比特币自己涨了一万多倍。另外做了平移检验（把仓位整体前后挪动，看真实的那一种排在哪里），因为这类规则几年才换一次仓。
- 5 条规则最后的钱都比一直持有少。
- 这 5 条共用一个仓库 [onchain_timing_failureprove](repos/onchain_timing_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/onchain_timing_failureprove/FAILURE_REPORT.md)。数据是 Coin Metrics 的社区数据（CC BY-NC 4.0）。

### 49 · MVRV 估值择时

“MVRV 太高是顶，低于 1 是底”。MVRV 是市值除以已实现市值（每个币按最后一次转账时的价格算）。登记的规则：高于 3.5 清仓，跌回 1 以下再买回来；原文的顶部线是 3.7。（[档案](repos/onchain_timing_failureprove/reports/49_O1_mvrv_valuation.md)）

- **没过门槛，离“待观察”只差一条。** 择时超额年化 +23.5%（t = 2.19），门槛是 3.3；训练段 t = 1.61，验证段 t = 1.87。平移检验 p = 0.064：把仓位整体前后挪动，有 6.4% 的挪法不比真实的差，“待观察”要求不超过 5%。
- **14 年只离场 3 次，其中 2 次回场价比离场价高。** 2013-03 离场（46 美元）→ 2014-10 回场（323 美元）；2017-06 离场（2,707 美元）→ 2018-11 回场（4,318 美元）；2021-01 离场（39,216 美元）→ 2022-06 回场（22,073 美元）。规则把 1 变成 2,568，一直持有是 16,253。
- **超额来自少承担了波动，不是躲开了下跌。** 空仓的日子（占 31%）BTC 平均每天的涨幅折成一年是 +92.6%，和持有的日子（+98.9%）差不多；不同的是波动，空仓期间年化 100.7%，持有期间 62.4%。回归里贝塔只有 0.46，所以算出来是正的超额，钱却比一直持有少。最大回撤是 −61.4%，一直持有是 −84.5%。
- **结论取决于顶部线差 0.2（登记之外的重算）。** 原文的顶部线是 3.7，登记时写的是 3.5。换成 3.7：择时超额 +34.0%，t = 3.14，平移检验 p = 0.0002，仍然不到 3.3。差别只来自一次交易：2017 年的离场从 6 月（2,707 美元）变成了 12 月（17,032 美元）。顶部线从 3.0 到 4.2 每隔 0.1 算一遍，3.0–3.6 的 t 在 1.77 到 2.37 之间，3.7–3.9 在 3.14 到 3.31 之间，4.0 以上又回到 2.20 左右（2021 年不再离场）。
- **顶部线一轮比一轮够不着。** 每轮牛市 MVRV 的最高值：2013 年 5.88，2017 年 4.72，2021 年 3.96，2024 年 2.78，2025 年 2.52。3.5 最后一次被碰到是 2021-03-19。2023 年以后规则一直满仓，2025 年的高点和之后的下跌它都没有任何动作。
- 剩下的线索：择时超额一直是正的，顶部线从 3.0 到 4.2 都是（+19% 到 +36%），训练段和验证段也都为正。原文的 3.7 事后重算 t = 3.14、平移检验 p = 0.0002，但那是看了结果之后才用的线，样本只有 3 次离场，而且 2024–2025 这一轮 MVRV 最高只到 2.78，按哪条线都没有信号。要把它当成候选，需要一条不依赖固定数值的规则，另外登记，等新的周期来验证。

```bash
git clone repos/onchain_timing_failureprove/
cd onchain_timing_failureprove
py verify.py O1
```

### 50 · 交易所余额下降就持有

“币从交易所流出是看涨”。规则：交易所里的 BTC 比 30 天前少就持有，否则空仓。（[档案](repos/onchain_timing_failureprove/reports/50_O2_exchange_balance.md)）

- **没有信号。** 择时超额年化 +5.7%（t = 0.61）；训练段 +12.0%（t = 1.00），验证段 −0.7%（t = −0.06）；平移检验 p = 0.247。
- **涨得多的反而是余额上升的日子。** 余额下降、规则持有的日子占 39%，这些日子 BTC 平均每天的涨幅折成一年是 +77.3%；余额上升、规则空仓的日子占 61%，折成一年是 +109.5%。只看 2020 年以后也一样：+50.3% 对 +61.5%。差别不显著，但方向和说法相反。
- **错过了大部分涨幅。** 规则把 1 变成 21.2，一直持有是 16,253。2013 年它只有 1% 的时间在场（那一年 BTC 涨 5,286%），2017 年 39%（BTC 涨 1,337%），2020 年 58%（BTC 涨 305%）。
- **变体里有两个好看一些，主规则撑不起来。** 和 7 天前比 +14.3%（t = 1.48），和 90 天前比 +20.0%（t = 2.42），改用净流量 +5.3%（t = 0.57），改用余额占流通量的比例 +6.1%（t = 0.65）。四个都没有到门槛，主规则的 t 只有 0.61。
- **换手多。** 进出 297 次；成本翻倍后择时超额剩 +3.6%。

```bash
git clone repos/onchain_timing_failureprove/
cd onchain_timing_failureprove
py verify.py O2
```

### 51 · 活跃地址上升就持有

“链上活跃度上升是看涨”。规则：活跃地址数的 30 日均值高于 365 日均值就持有，否则空仓。（[档案](repos/onchain_timing_failureprove/reports/51_O3_active_addresses.md)）

- **全区间不显著。** 择时超额年化 +10.6%（t = 1.24），平移检验 p = 0.171。
- **2020 年以后没有了。** 训练段 +17.6%（t = 1.72），验证段 0.0%（t = 0.00）。
- **最近一轮牛市它基本不在场。** 2024 年 BTC 涨 121%，规则只有 15% 的时间持有，赚 9%；2023 年 BTC 涨 155%，规则赚 61%。2023 年以后合计：规则 +88%，一直持有 +364%，持仓时间 34%。这种读法是 2022 年提出的，这一段才是它真正的样本外。
- **变体全部为正，但都不显著。** 30 日对 180 日、90 日对 365 日、14 日对 365 日、换成交易笔数，依次是 +7.2%、+16.0%、+9.7%、+4.6%，t 最高 1.80。
- **钱比一直持有少，回撤一样大。** 规则把 1 变成 8,993，一直持有是 16,253；最大回撤 −84.5% 对 −84.5%。

```bash
git clone repos/onchain_timing_failureprove/
cd onchain_timing_failureprove
py verify.py O3
```

### 52 · 哈希率带

“矿工投降”。规则：哈希率的 30 日均线在 60 日均线之下的时候空仓，其余时间持有。（[档案](repos/onchain_timing_failureprove/reports/52_O4_hash_ribbons.md)）

- **没有信号。** 择时超额年化 +2.4%（t = 0.37）；训练段 +4.7%（t = 0.63），验证段 −1.3%（t = −0.12）；平移检验 p = 0.359。
- **“投降期”涨得少一些，但不值得躲。** 哈希率 30 日线在 60 日线之下的日子占 16%，这些日子 BTC 平均每天的涨幅折成一年是 +42.1%，其余日子 +107.0%。差别不显著；规则把 1 变成 8,870，一直持有是 16,253，最大回撤一样大（−84.4% 对 −84.5%）。
- **变体有正有负。** 30 日对 90 日 −2.6%，60 日对 120 日 −6.5%，20 日对 60 日 +4.2%，加上原文的价格确认 +8.3%（t = 1.11）。
- **当成买点看（原文的本意；登记之外，只是描述）。** 2012 年以来 30 日线收复 60 日线一共 38 次，之后 90 天涨幅的中位数是 +5%、上涨的占 60%，和任意一天买入（+10%、60%）没有差别。再加上价格确认后是 26 次，之后 90 天的中位数 +22%、上涨的占 79%（能算的 24 次），比任意一天高，也比只看价格均线金叉（+10%、59%）高。拉长到 180 天和 365 天差别就小了（+43% 对 +36%，+106% 对 +92%）。这些数字没有做显著性检验，窗口之间互相重叠，不能当成结论。
- 剩下的线索：“收复并且价格确认”之后 90 天的涨幅比平时高（中位数 +22% 对 +10%），这是事后看到的描述，能算的只有 24 次。要当成候选，需要另外登记成一条完整的规则（买入后持有多久、什么时候卖）。

```bash
git clone repos/onchain_timing_failureprove/
cd onchain_timing_failureprove
py verify.py O4
```

### 53 · Puell 倍数择时

“Puell 倍数高于 4 是顶，低于 0.5 是底”。Puell 倍数是每天新发行的币的美元价值除以它过去一年的均值。规则：高于 4 清仓，跌回 0.5 以下再买回来。（[档案](repos/onchain_timing_failureprove/reports/53_O5_puell_multiple.md)）

- **没过门槛。** 择时超额年化 +20.2%（t = 1.88）；训练段 +38.5%（t = 2.35）。
- **2020 年以后一次都没动。** Puell 倍数最后一次高于 4 是 2018-01-06。每轮牛市的最高值：2013 年 10.49，2017 年 6.62，2021 年 3.46，2024 年 2.43，2025 年 1.59，一轮比一轮低，固定的 4 够不着了。验证段规则全程满仓，和一直持有完全一样，择时超额是 0。
- **全部结论来自 2 次离场。** 2013-03 离场（71 美元）→ 2014-10 回场（354 美元）；2017-11 离场（9,932 美元）→ 2018-11 回场（4,318 美元）。一次回场价比离场价高，一次低。平移检验 p = 0.002，但两次交易撑不起任何结论。
- **钱比一直持有少。** 规则把 1 变成 7,452，一直持有是 16,253；最大回撤 −76.7% 对 −84.5%。和 MVRV 那一条一样，超额来自空仓的那段时间波动特别大（112.7%，持有期间 66.1%），不是那段时间跌了（空仓期间 BTC 平均每天的涨幅折成一年是 +95.5%）。
- **变体。** 顶部线 3、顶部线 5、底部线 0.6、底部线 0.4，依次是 +16.3%、+23.1%、+16.1%、+26.6%，t 最高 2.42。

```bash
git clone repos/onchain_timing_failureprove/
cd onchain_timing_failureprove
py verify.py O5
```

### 54–59 · 第十轮事先登记的研究：价格行为——SMC 和 K 线形态（共用一个仓库）

测“在哪里开单”的几种说法：SMC 的扫流动性、FVG、订单块，挂单接针，锤子线和吞没。规则和通过标准同样是事先登记的（[事先登记_第十轮.md](repos/h1_price_action_failureprove/事先登记_第十轮.md)）。**登记 6 个，6 个失败**。

- 累计 51 个候选，门槛是 t ≥ 3.3。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。止盈 2R，最长持有 48 根；市价单每边 0.10%、限价单每边 0.02%。
- 每笔用 R 计（亏到止损是 −1R）。除了扣成本后的收益，还拿**随手进场**做对照：同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场。两边之差只剩进场位置本身的作用。
- 6 条扣成本后每一年都亏；没有一条比随手进场好，4 条显著更差。顺着 4 小时方向做也没有帮助。
- 这 6 条共用一个仓库 [h1_price_action_failureprove](repos/h1_price_action_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/h1_price_action_failureprove/FAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。

### 54 · 扫前低（前高）后收回

“价格刺破前低、扫掉止损之后收回，就是反转”（SMC 的流动性扫荡，更早的版本是 Turtle Soup）。规则：4 小时方向看多时，前低被刺破、那根 K 线又收回前低之上，下一根开盘做多，止损在刺破的最低点外面；做空对称。（[档案](repos/h1_price_action_failureprove/reports/54_P1_liquidity_sweep.md)）

- **扣成本后每笔亏 0.315R。** 12,667 笔（每年约 1,922 笔），胜率 32%，扣成本后平均赚 1.79R、平均亏 1.29R。不扣成本每笔 −0.060R，手续费加滑点每笔 0.253R，资金费每笔付出 0.002R。组合 t = −18.53，每年合计 −606R，最大回撤 4,000R。
- **比随手进场还差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.006；按规则进场是 −0.060，差 0.054R（t = −3.58）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.290R（t = −12.54），验证段（2024 年起）每笔 −0.348R（t = −14.12）；超出随手进场的部分，训练段 −0.045R，验证段 −0.065R。
- **邻近变体、压力测试全是负的。** 摆动点左右各 2 根 −0.299R，摆动点左右各 6 根 −0.298R，不看 4 小时方向 −0.282R，止盈 3R −0.308R；成本翻倍 −0.568R，晚一根 K 线 −0.269R。不扣成本也是亏的：每笔 −0.062R（t = −4.21）。
- **止损太紧，成本吃掉一大块。** 止损放在刺破那根 K 线的最低点外面，中位数只有价格的 0.86%（0.71 个 ATR）；BTC 上只有 0.57%，每笔光成本就是 0.373R。同样 0.1% 的手续费，止损越紧，在 R 里占得越多。
- **顺着 4 小时方向做没有帮助。** 去掉 4 小时方向的变体每笔 −0.282R，比主规则（−0.315R）亏得少；对照只从 4 小时方向相同的时刻里抽，按规则进场仍然差 0.043R（t = −2.81）。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P1
```

### 55 · 前低下方挂单接针

“在前低下方挂单，等插针成交”。规则：4 小时方向看多时，在还没被扫过的前低下方 0.2 个 ATR 挂买单，止损 1 个 ATR、止盈 2 个 ATR；做空对称。（[档案](repos/h1_price_action_failureprove/reports/55_P2_limit_below_swing_low.md)）

- **扣成本后每笔亏 0.174R。** 16,798 笔（每年约 2,549 笔），胜率 31%，扣成本后平均赚 1.95R、平均亏 1.13R。不扣成本每笔 −0.069R，手续费加滑点每笔 0.104R，资金费每笔付出 0.001R。组合 t = −12.38，每年合计 −444R，最大回撤 2,925R。
- **比随手进场还差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.003；按规则进场是 −0.069，差 0.065R（t = −4.65）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.176R（t = −9.83），验证段（2024 年起）每笔 −0.171R（t = −7.62）；超出随手进场的部分，训练段 −0.080R，验证段 −0.045R。
- **邻近变体、压力测试全是负的。** 挂在前低下方 0.1 个 ATR −0.196R，挂在前低下方 0.5 个 ATR −0.147R，不看 4 小时方向 −0.152R，止损 1.5 个 ATR −0.118R；成本翻倍 −0.278R，晚一根 K 线 −0.175R。不扣成本也是亏的：每笔 −0.070R（t = −5.18）。
- **“先成交、再到止盈”的算法会把随手挂的单也算成赚钱（登记之外的诊断）。** 如果同一根 K 线里先算止盈，这一条扣成本后每笔变成 +0.039R；但随手挂的单在同样的算法下每笔毛 R 是 +0.187，比按规则挂单（+0.136）还高。成交的那一根里有 5.5% 的开盘价已经越过止盈：价格先到了止盈、后来才跌到挂单价，这样算出来的“赚钱”在现实里不可能。1 小时 K 线分不出 K 线里的先后，所以登记时选了保守的算法。
- **顺着 4 小时方向做没有帮助。** 去掉 4 小时方向的变体每笔 −0.152R，比主规则（−0.174R）亏得少；对照只从 4 小时方向相同的时刻里抽，按规则进场仍然差 0.048R（t = −3.31）。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P2
```

### 56 · FVG（失衡缺口）回踩

“价格会回来补 FVG（失衡缺口）”（ICT）。规则：4 小时方向看多时，出现看多的 FVG 就在缺口中点挂买单，止损在第一根 K 线的最低点外面；做空对称。（[档案](repos/h1_price_action_failureprove/reports/56_P3_fair_value_gap.md)）

- **扣成本后每笔亏 0.068R。** 14,967 笔（每年约 2,271 笔），胜率 35%，扣成本后平均赚 1.85R、平均亏 1.09R。不扣成本每笔 +0.013R，手续费加滑点每笔 0.078R，资金费每笔付出 0.003R。组合 t = −4.11，每年合计 −155R，最大回撤 1,054R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 +0.009；按规则进场是 +0.013，超出 +0.004R（t = 0.26）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.066R（t = −3.11），验证段（2024 年起）每笔 −0.072R（t = −2.70）；超出随手进场的部分，训练段 −0.004R，验证段 +0.015R。
- **邻近变体、压力测试全是负的。** 挂在缺口边缘 −0.050R，缺口至少 0.5 个 ATR −0.062R，不看 4 小时方向 −0.054R，止盈 3R −0.062R；成本翻倍 −0.146R，晚一根 K 线 −0.072R。不扣成本每笔 +0.010R（t = 0.61），也不显著。
- **4 小时方向拖了后腿。** 对照只从 4 小时方向相同的时刻里抽，超出变成 +0.033R（t = 1.99，没到门槛）：顺着 4 小时方向随手进场（每笔毛 R −0.020）本身就比不看方向随手进场（+0.009）差，FVG 只是把这一点差距补了回来。去掉 4 小时方向的变体也比主规则亏得少（−0.054R 对 −0.068R）。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P3
```

### 57 · 订单块回踩

“价格回到订单块会再次被推开”（ICT、SMC）。规则：4 小时方向看多时，收盘突破前高后，在突破前最后一根收跌的 K 线的最高价挂买单，止损在它的最低点外面；做空对称。（[档案](repos/h1_price_action_failureprove/reports/57_P4_order_block.md)）

- **扣成本后每笔亏 0.162R。** 13,350 笔（每年约 2,026 笔），胜率 32%，扣成本后平均赚 1.94R、平均亏 1.14R。不扣成本每笔 −0.044R，手续费加滑点每笔 0.115R，资金费每笔付出 0.003R。组合 t = −10.40，每年合计 −327R，最大回撤 2,163R。
- **比随手进场还差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.002；按规则进场是 −0.044，差 0.042R（t = −2.70）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.168R（t = −7.92），验证段（2024 年起）每笔 −0.153R（t = −6.76）；超出随手进场的部分，训练段 −0.064R，验证段 −0.012R。
- **邻近变体、压力测试全是负的。** 挂在订单块中点 −0.238R，只在前 10 根里找 −0.162R，不看 4 小时方向 −0.140R，止盈 3R −0.167R；成本翻倍 −0.277R，晚一根 K 线 −0.162R。不扣成本也是亏的：每笔 −0.047R（t = −3.13）。
- **“先成交、再到止盈”的算法会把随手挂的单也算成赚钱（登记之外的诊断）。** 如果同一根 K 线里先算止盈，这一条扣成本后每笔变成 +0.117R；但随手挂的单在同样的算法下每笔毛 R 是 +0.246，比按规则挂单（+0.222）还高。成交的那一根里有 7.1% 的开盘价已经越过止盈：价格先到了止盈、后来才跌到挂单价，这样算出来的“赚钱”在现实里不可能。1 小时 K 线分不出 K 线里的先后，所以登记时选了保守的算法。
- **顺着 4 小时方向做没有帮助。** 去掉 4 小时方向的变体每笔 −0.140R，比主规则（−0.162R）亏得少；对照只从 4 小时方向相同的时刻里抽，按规则进场仍然差 0.024R（t = −1.58）。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P4
```

### 58 · 锤子线、射击之星

“低点出现锤子线是反转信号”。规则：最近 20 根的最低处出现锤子线（下影线至少 60%、实体最多 30%）就做多，止损在锤子线最低点外面；射击之星对称做空。（[档案](repos/h1_price_action_failureprove/reports/58_P5_pin_bar.md)）

- **扣成本后每笔亏 0.217R。** 10,281 笔（每年约 1,560 笔），胜率 32%，扣成本后平均赚 1.77R、平均亏 1.15R。不扣成本每笔 −0.072R，手续费加滑点每笔 0.145R，资金费每笔付出 0.001R。组合 t = −10.51，每年合计 −339R，最大回撤 2,279R。
- **比随手进场还差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.002；按规则进场是 −0.072，差 0.070R（t = −3.49）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.199R（t = −7.55），验证段（2024 年起）每笔 −0.241R（t = −7.36）；超出随手进场的部分，训练段 −0.064R，验证段 −0.078R。
- **邻近变体、压力测试全是负的。** 最近 10 根 −0.229R，最近 50 根 −0.198R，只做 4 小时方向那一边 −0.248R，止盈 3R −0.222R；成本翻倍 −0.362R，晚一根 K 线 −0.236R。不扣成本也是亏的：每笔 −0.072R（t = −3.66）。
- **多空都亏，加上 4 小时方向更差。** 做多 5,702 笔，每笔 −0.256R；做空 4,579 笔，每笔 −0.169R。只做 4 小时方向那一边：每笔 −0.248R，比主规则（−0.217R）还差。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P5
```

### 59 · 吞没形态

“低点出现看多吞没是反转信号”。规则：最近 20 根的最低处出现看多吞没（实体至少 0.5 个 ATR）就做多，止损在两根的最低点外面；看空吞没对称。（[档案](repos/h1_price_action_failureprove/reports/59_P6_engulfing.md)）

- **扣成本后每笔亏 0.100R。** 7,187 笔（每年约 1,091 笔），胜率 36%，扣成本后平均赚 1.72R、平均亏 1.11R。不扣成本每笔 +0.020R，手续费加滑点每笔 0.123R，资金费每笔收到 0.003R。组合 t = −4.99，每年合计 −109R，最大回撤 726R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.001；按规则进场是 +0.020，超出 +0.021R（t = 1.08）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.091R（t = −3.59），验证段（2024 年起）每笔 −0.109R（t = −3.51）；超出随手进场的部分，训练段 +0.012R，验证段 +0.031R。
- **邻近变体、压力测试全是负的。** 最近 10 根 −0.102R，最近 50 根 −0.099R，只做 4 小时方向那一边 −0.108R，止盈 3R −0.101R；成本翻倍 −0.223R，晚一根 K 线 −0.116R。不扣成本每笔 +0.023R（t = 1.20），也不显著。
- **多空都亏，加上 4 小时方向更差。** 做多 3,274 笔，每笔 −0.124R；做空 3,913 笔，每笔 −0.080R。只做 4 小时方向那一边：每笔 −0.108R，比主规则（−0.100R）还差。

```bash
git clone repos/h1_price_action_failureprove/
cd h1_price_action_failureprove
py verify.py P6
```

### 60–65 · 第十一轮事先登记的研究：支撑阻力和背离（共用一个仓库）

接着第十轮，测另一类“在哪里开单”的说法：斐波那契 0.618、整数关口、枢轴点、VWAP 回踩、RSI 背离、MACD 背离。数据和方法与第十轮相同，规则和通过标准同样是事先登记的（[事先登记_第十一轮.md](repos/h1_levels_divergence_failureprove/事先登记_第十一轮.md)）。**登记 6 个，6 个失败**。

- 累计 57 个候选，门槛是 t ≥ 3.4。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。止盈 2R，最长持有 48 根；市价单每边 0.10%、限价单每边 0.02%。
- 每笔用 R 计，同时和**随手进场**比（同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场）。
- 6 条扣成本后每一年都亏。整数关口每一年都比随手挂单差；斐波那契、枢轴点和随手挂单一样；VWAP 回踩在 2023 年以前好一点，2024 年起没有了；两种背离好一点但不显著，付不起成本。顺着 4 小时方向做都更差。
- 这 6 条共用一个仓库 [h1_levels_divergence_failureprove](repos/h1_levels_divergence_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/h1_levels_divergence_failureprove/FAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。

### 60 · 斐波那契 0.618 回撤挂单

“回调到 0.618 是买点”。规则：最近一段上涨至少 3 个 ATR、价格第一次回落到 0.618 回撤位时挂买单，止损在 0.786 外面；下跌对称。（[档案](repos/h1_levels_divergence_failureprove/reports/60_F1_fibonacci_618.md)）

- **扣成本后每笔亏 0.143R。** 9,125 笔（每年约 1,385 笔），胜率 33%，扣成本后平均赚 1.96R、平均亏 1.16R。不扣成本每笔 −0.015R，手续费加滑点每笔 0.129R，资金费每笔收到 0.001R。组合 t = −7.76，每年合计 −199R，最大回撤 1,316R。
- **和随手挂单没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手挂单，每笔毛 R 是 −0.017；按规则挂单是 −0.015，超出 +0.002R（t = 0.11）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.130R（t = −5.42），验证段（2024 年起）每笔 −0.163R（t = −5.63）。
- **邻近变体、压力测试全是负的。** 止损放在摆动点外面 −0.090R，挂在 0.5 回撤位 −0.072R，这一段至少 5 个 ATR −0.101R，止盈 3R −0.188R；成本翻倍 −0.272R，晚一根 K 线 −0.158R。手续费、滑点都记 0（资金费照算）也是亏的：每笔 −0.014R（t = −0.84）。
- **乐观的算法会把随手挂的单也算成赚钱。** 如果限价单成交的那一根 K 线里也算止盈，这一条扣成本后每笔变成 +0.060R（t = 3.25）；但随手挂的单在同样的算法下每笔毛 R 是 +0.213，比按规则挂单（+0.180）还高。成交的那一根里，有 3.8% 一开盘就已经越过止盈价：价格先经过止盈、再回落到挂单价成交，乐观的算法照样把它算成止盈。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F1
```

### 61 · 整数关口挂单

“整数关口有支撑和阻力”。规则：在离收盘价 2 个 ATR 以内的两位有效数字整数（BTC 63,000、64,000 这种）前面 0.1 个 ATR 挂单，止损 1 个 ATR、止盈 2 个 ATR。（[档案](repos/h1_levels_divergence_failureprove/reports/61_F2_round_numbers.md)）

- **扣成本后每笔亏 0.111R。** 56,959 笔（每年约 8,645 笔），胜率 32%，扣成本后平均赚 1.97R、平均亏 1.10R。不扣成本每笔 −0.029R，手续费加滑点每笔 0.082R，资金费每笔不到 0.001R。组合 t = −16.67，每年合计 −958R，最大回撤 6,337R。
- **比随手挂单还差，而且每一年都差。** 同样的方向、同样的止损止盈，在前后 30 天里随手挂单，每笔毛 R 是 −0.006；挂在整数关口是 −0.029，差 0.024R（t = −3.89）。分年度看，每一年都差（−0.041R 到 −0.010R）。整数关口更像是价格会穿过去的地方，不是停下来的地方。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.092R（t = −10.73），验证段（2024 年起）每笔 −0.136R（t = −13.58）。
- **邻近变体、压力测试全是负的。** 只用一位有效数字的整数 −0.100R，挂在关口上 −0.113R，挂在关口外 0.3 个 ATR −0.087R，止损 1.5 个 ATR −0.079R；成本翻倍 −0.193R，晚一根 K 线 −0.109R。手续费、滑点都记 0（资金费照算）也是亏的：每笔 −0.029R（t = −4.74）。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F2
```

### 62 · 枢轴点 S1、R1 挂单

“枢轴点 S1 是支撑、R1 是阻力”。规则：用前一天的高低收算经典枢轴点，在 S1 挂买单、在 R1 挂卖单（挂离价格近的那一边），每个价位一天做一次，止损 1 个 ATR、止盈 2 个 ATR。（[档案](repos/h1_levels_divergence_failureprove/reports/62_F3_pivot_points.md)）

- **扣成本后每笔亏 0.127R。** 19,161 笔（每年约 2,908 笔），胜率 32%，扣成本后平均赚 1.97R、平均亏 1.13R。不扣成本每笔 −0.023R，手续费加滑点每笔 0.104R，资金费每笔收到 0.001R。组合 t = −9.16，每年合计 −369R，最大回撤 2,473R。
- **和随手挂单没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手挂单，每笔毛 R 是 −0.025；按规则挂单是 −0.023，超出 +0.002R（t = 0.17）。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.132R（t = −7.45），验证段（2024 年起）每笔 −0.121R（t = −5.48）。
- **邻近变体、压力测试全是负的。** 用 S2、R2 −0.131R，用枢轴点 P −0.095R，只做 4 小时方向那一边 −0.161R，止损 1.5 个 ATR −0.085R；成本翻倍 −0.231R，晚一根 K 线 −0.138R。手续费、滑点都记 0（资金费照算）也是亏的：每笔 −0.022R（t = −1.67）。
- **乐观的算法会把随手挂的单也算成赚钱。** 如果限价单成交的那一根 K 线里也算止盈，这一条扣成本后每笔变成 +0.183R（t = 12.14）；但随手挂的单在同样的算法下每笔毛 R 是 +0.298，比按规则挂单（+0.275）还高。成交的那一根里，有 9.7% 一开盘就已经越过止盈价：价格先经过止盈、再回落到挂单价成交，乐观的算法照样把它算成止盈。
- **顺着 4 小时方向做更差。** 只做 4 小时方向那一边：每笔 −0.161R，比主规则（−0.127R）亏得更多。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F3
```

### 63 · VWAP 回踩

“价格在 VWAP 上方时回踩 VWAP 做多”。规则：当天最近 4 根都收在 VWAP 上方，就在 VWAP 挂买单；都在下方就挂卖单；止损 1 个 ATR、止盈 2 个 ATR。（[档案](repos/h1_levels_divergence_failureprove/reports/63_F4_vwap_pullback.md)）

- **扣成本后每笔亏 0.078R。** 33,193 笔（每年约 5,038 笔），胜率 34%，扣成本后平均赚 1.95R、平均亏 1.12R。不扣成本每笔 +0.017R，手续费加滑点每笔 0.095R，资金费每笔不到 0.001R。组合 t = −6.07，每年合计 −395R，最大回撤 2,666R。
- **比随手挂单好的那一点集中在 2023 年以前。** 全部算在一起超出 +0.025R（t = 2.08），没到门槛；训练段超出 +0.047R，验证段 −0.004R。分年度：2020 到 2023 年 +0.033R 到 +0.065R，2024 年 +0.010R，2025 年、2026 年 −0.013R、−0.010R。
- **两段都亏，后一段亏得更多。** 训练段每笔 −0.041R（t = −2.42），验证段每笔 −0.128R（t = −6.76）。
- **邻近变体、压力测试全是负的。** 最近 8 根在同一侧 −0.066R，最近 2 根在同一侧 −0.074R，只做 4 小时方向那一边 −0.088R，止损 1.5 个 ATR −0.054R；成本翻倍 −0.174R，晚一根 K 线 −0.088R。手续费、滑点都记 0（资金费照算），每笔 +0.017R（t = 1.39），也不显著。
- **顺着 4 小时方向做更差。** 只做 4 小时方向那一边：每笔 −0.088R，比主规则（−0.078R）亏得更多。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F4
```

### 64 · RSI 背离

“价格创新低、RSI 不创新低是反转信号”。规则：相邻两个摆动低点，后一个更低、RSI 更高，就做多，止损在新低外面；高点对称。（[档案](repos/h1_levels_divergence_failureprove/reports/64_F5_rsi_divergence.md)）

- **扣成本后每笔亏 0.102R。** 9,064 笔（每年约 1,376 笔），胜率 37%，扣成本后平均赚 1.63R、平均亏 1.11R。不扣成本每笔 +0.028R，手续费加滑点每笔 0.132R，资金费每笔收到 0.002R。组合 t = −5.06，每年合计 −141R，最大回撤 1,009R。
- **比随手进场好一点，但不显著。** 同样的方向、同样的止损止盈，随手进场每笔毛 R 是 −0.005，按背离进场是 +0.028，超出 +0.033R（t = 1.70）；训练段 +0.034R，验证段 +0.033R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.090R（t = −3.29），验证段（2024 年起）每笔 −0.117R（t = −3.92）。
- **邻近变体、压力测试全是负的。** 前一个低点的 RSI 低于 30 −0.128R，摆动点左右各 5 根 −0.073R，最多相隔 120 根 −0.102R，只做 4 小时方向那一边 −0.163R；成本翻倍 −0.235R，晚一根 K 线 −0.122R。手续费、滑点都记 0（资金费照算），每笔 +0.030R（t = 1.58），也不显著。
- **顺着 4 小时方向做更差。** 只做 4 小时方向那一边：每笔 −0.163R，比主规则（−0.102R）亏得更多。
- **这一点信息付不起成本。** 每笔成本 0.132R，是超出随手进场那部分的 4 倍。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F5
```

### 65 · MACD 背离

“MACD 背离是反转信号”。规则：相邻两个摆动低点，后一个更低、MACD 线更高（且前一个在 0 下方），就做多，止损在新低外面；高点对称。（[档案](repos/h1_levels_divergence_failureprove/reports/65_F6_macd_divergence.md)）

- **扣成本后每笔亏 0.121R。** 7,318 笔（每年约 1,111 笔），胜率 36%，扣成本后平均赚 1.64R、平均亏 1.13R。不扣成本每笔 +0.020R，手续费加滑点每笔 0.143R，资金费每笔收到 0.002R。组合 t = −5.14，每年合计 −134R，最大回撤 944R。
- **比随手进场好一点，但不显著。** 同样的方向、同样的止损止盈，随手进场每笔毛 R 是 −0.008，按背离进场是 +0.020，超出 +0.029R（t = 1.26）；训练段 +0.020R，验证段 +0.039R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.123R（t = −3.90），验证段（2024 年起）每笔 −0.118R（t = −3.35）。
- **邻近变体、压力测试全是负的。** 用 MACD 柱 −0.088R，摆动点左右各 5 根 −0.092R，最多相隔 120 根 −0.121R，只做 4 小时方向那一边 −0.186R；成本翻倍 −0.264R，晚一根 K 线 −0.159R。手续费、滑点都记 0（资金费照算），每笔 +0.022R（t = 0.99），也不显著。
- **顺着 4 小时方向做更差。** 只做 4 小时方向那一边：每笔 −0.186R，比主规则（−0.121R）亏得更多。
- **这一点信息付不起成本。** 每笔成本 0.143R，是超出随手进场那部分的 5 倍。

```bash
git clone repos/h1_levels_divergence_failureprove/
cd h1_levels_divergence_failureprove
py verify.py F6
```

### 66–71 · 第十二轮事先登记的研究：图形和缠论（共用一个仓库）

“看图开单”这一类的最后一轮：双底双顶、头肩、收敛三角形三种经典图形，和缠论的一买、二买、三买。数据和方法与第十轮、第十一轮相同，规则和通过标准同样是事先登记的（[事先登记_第十二轮.md](repos/h1_patterns_chan_failureprove/事先登记_第十二轮.md)）。**登记 6 个，6 个失败**。

- 累计 63 个候选，门槛是 t ≥ 3.4。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。信号后下一根开盘市价进场，止盈 2R，最长持有 48 根；市价每边 0.10%、止盈每边 0.02%。
- 每笔用 R 计，同时和**随手进场**比（同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场）。
- 6 条扣成本后全部亏损，按信号进场都和随手进场没有可靠的分别；头肩好一点，但样本少、2024 年起基本没了。缠论三个买卖点的止损紧，每笔成本 0.15 到 0.20R，亏得最多。
- 这 6 条共用一个仓库 [h1_patterns_chan_failureprove](repos/h1_patterns_chan_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/h1_patterns_chan_failureprove/FAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。

### 66 · 双底、双顶

“双底（W 底）突破颈线做多，双顶（M 头）跌破颈线做空”。规则：两个差不多一样低的摆动低点（相差不超过 0.5 个 ATR），收盘突破两者之间的最高价时做多，止损在底部外面；双顶对称。（[档案](repos/h1_patterns_chan_failureprove/reports/66_G1_double_top_bottom.md)）

- **扣成本后每笔亏 0.097R。** 2,527 笔（每年约 384 笔），胜率 37%，扣成本后平均赚 1.49R、平均亏 1.01R。不扣成本每笔 −0.018R，手续费加滑点每笔 0.079R，资金费每笔不到 0.001R。组合 t = −3.38，每年合计 −37R，最大回撤 267R。
- **和随手进场没有分别，验证段还更差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 +0.003；按形态进场是 −0.018，差 0.021R（t = −0.73）。训练段超出 +0.022R，验证段 −0.078R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.056R（t = −1.50），验证段（2024 年起）每笔 −0.150R（t = −3.43）。
- **7 年里 6 年亏。** 赚的是 2021 年（+0.009R）。2022 年起每年都亏。
- **邻近变体、压力测试全是负的。** 两个低点相差不超过 0.25 个 ATR −0.053R，形态高度至少 1 个 ATR −0.095R，止盈按形态高度 −0.083R，摆动点左右各 5 根 −0.071R；成本翻倍 −0.176R，晚一根 K 线 −0.138R。手续费、滑点都记 0（资金费照算）也是亏的：每笔 −0.018R（t = −0.65）。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py G1
```

### 67 · 头肩底、头肩顶

“头肩底突破颈线做多，头肩顶跌破颈线做空”。规则：三个摆动低点，中间的头最低、两肩差不多高，收盘突破两个反弹高点连成的颈线时做多，止损在右肩外面；头肩顶对称。（[档案](repos/h1_patterns_chan_failureprove/reports/67_G2_head_and_shoulders.md)）

- **扣成本后每笔亏 0.058R。** 981 笔（每年约 149 笔），胜率 37%，扣成本后平均赚 1.61R、平均亏 1.05R。不扣成本每笔 +0.047R，手续费加滑点每笔 0.102R，资金费每笔付出 0.002R。组合 t = −1.18，每年合计 −9R，最大回撤 119R。
- **比随手进场好一点，但不显著，样本也少。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.011；按形态进场是 +0.047，超出 +0.058R（t = 1.16）。训练段超出 +0.093R，验证段只有 +0.007R。一共只有 981 笔。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.011R（t = −0.18），验证段（2024 年起）每笔 −0.125R（t = −1.63）。
- **7 年里 5 年亏。** 赚的是 2020 年（+0.254R）、2021 年（+0.026R）。2022 年起每年都亏。
- **邻近变体、压力测试全是负的。** 两肩相差不超过 0.5 个 ATR −0.071R，水平颈线 −0.087R，止损在头的外面 −0.007R，摆动点左右各 5 根 −0.234R；成本翻倍 −0.160R，晚一根 K 线 −0.063R。手续费、滑点都记 0（资金费照算），每笔 +0.045R（t = 0.94），也不显著。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py G2
```

### 68 · 收敛三角形突破

“收敛三角形突破跟进”。规则：高点一个比一个低、低点一个比一个高，收盘突破上边线做多、跌破下边线做空，止损在三角形另一边最后一个低点（高点）外面。（[档案](repos/h1_patterns_chan_failureprove/reports/68_G3_triangle_breakout.md)）

- **扣成本后每笔亏 0.081R。** 4,585 笔（每年约 696 笔），胜率 37%，扣成本后平均赚 1.63R、平均亏 1.07R。不扣成本每笔 +0.025R，手续费加滑点每笔 0.104R，资金费每笔付出 0.002R。组合 t = −3.54，每年合计 −56R，最大回撤 395R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 +0.004；按规则进场是 +0.025，超出 +0.021R（t = 0.94）；训练段 +0.024R，验证段 +0.017R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.078R（t = −2.72），验证段（2024 年起）每笔 −0.084R（t = −2.27）。
- **每一年都亏。** 2020 到 2026 年，每年的每笔净 R 在 −0.155R 到 −0.009R 之间。
- **邻近变体、压力测试全是负的。** 四个点在最近 240 根以内 −0.081R，止损在另一条边线外面 −0.084R，起点宽度至少 3 个 ATR −0.073R，摆动点左右各 5 根 −0.064R；成本翻倍 −0.185R，晚一根 K 线 −0.106R。手续费、滑点都记 0（资金费照算），每笔 +0.023R（t = 1.07），也不显著。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py G3
```

### 69 · 缠论一买、一卖（笔的背驰）

“背驰是第一类买点”。规则：K 线做包含处理后画笔，新的下跌笔创了新低、MACD 柱面积却比前一个下跌笔小，就做多，止损在这一笔的低点外面；一卖对称。（[档案](repos/h1_patterns_chan_failureprove/reports/69_C1_chan_buy1.md)）

- **扣成本后每笔亏 0.150R。** 7,894 笔（每年约 1,198 笔），胜率 35%，扣成本后平均赚 1.73R、平均亏 1.15R。不扣成本每笔 −0.001R，手续费加滑点每笔 0.151R，资金费每笔收到 0.002R。组合 t = −7.08，每年合计 −179R，最大回撤 1,217R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 +0.002；按规则进场是 −0.001，超出 −0.004R（t = −0.17）；训练段 −0.006R，验证段 −0.001R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.125R（t = −4.48），验证段（2024 年起）每笔 −0.179R（t = −5.63）。
- **每一年都亏。** 2020 到 2026 年，每年的每笔净 R 在 −0.233R 到 −0.068R 之间。
- **邻近变体、压力测试全是负的。** 力度用 MACD 柱的最大值 −0.123R，还要求 DIF 在零轴下方（一卖在上方） −0.150R，笔放宽为至少 3 根 −0.128R，止盈 3R −0.172R；成本翻倍 −0.300R，晚一根 K 线 −0.200R。手续费、滑点都记 0（资金费照算），每笔 +0.001R（t = 0.05），也不显著。
- **止损紧，成本吃掉一大块。** 止损放在笔的端点外面 0.1 个 ATR，中位数只有价格的 1.54%（1.31 个 ATR），一进一出的手续费和滑点就是每笔 0.151R；不扣成本时，它和随手进场一样接近 0。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py C1
```

### 70 · 缠论二买、二卖

“一买之后回调不创新低是第二类买点”。规则：前一个下跌笔是一买，之后再下跌的一笔低点高于一买，就做多，止损在这一笔的低点外面；二卖对称。（[档案](repos/h1_patterns_chan_failureprove/reports/70_C2_chan_buy2.md)）

- **扣成本后每笔亏 0.193R。** 4,733 笔（每年约 718 笔），胜率 34%，扣成本后平均赚 1.79R、平均亏 1.22R。不扣成本每笔 +0.010R，手续费加滑点每笔 0.203R，资金费每笔不到 0.001R。组合 t = −7.59，每年合计 −139R，最大回撤 977R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 −0.012；按规则进场是 +0.010，超出 +0.022R（t = 0.90）；训练段 +0.043R，验证段 −0.005R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.157R（t = −4.45），验证段（2024 年起）每笔 −0.238R（t = −6.70）。
- **每一年都亏。** 2020 到 2026 年，每年的每笔净 R 在 −0.323R 到 −0.071R 之间。
- **邻近变体、压力测试全是负的。** 不要求前一个低点是一买 −0.197R，止损在一买的外面 −0.104R，笔放宽为至少 3 根 −0.162R，止盈 3R −0.199R；成本翻倍 −0.396R，晚一根 K 线 −0.213R。手续费、滑点都记 0（资金费照算），每笔 +0.010R（t = 0.42），也不显著。
- **止损紧，成本吃掉一大块。** 止损放在笔的端点外面 0.1 个 ATR，中位数只有价格的 1.11%（0.99 个 ATR），一进一出的手续费和滑点就是每笔 0.203R；不扣成本时，它和随手进场一样接近 0。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py C2
```

### 71 · 缠论三买、三卖

“离开中枢后回抽不进中枢是第三类买点”。规则：三笔重叠构成中枢，向上离开以后，回抽的低点仍然高于中枢上沿，就做多，止损在回抽的低点外面；三卖对称。（[档案](repos/h1_patterns_chan_failureprove/reports/71_C3_chan_buy3.md)）

- **扣成本后每笔亏 0.190R。** 7,838 笔（每年约 1,190 笔），胜率 34%，扣成本后平均赚 1.81R、平均亏 1.22R。不扣成本每笔 +0.005R，手续费加滑点每笔 0.193R，资金费每笔付出 0.003R。组合 t = −8.06，每年合计 −227R，最大回撤 1,520R。
- **和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 +0.004；按规则进场是 +0.005，超出 +0.001R（t = 0.06）；训练段 −0.046R，验证段 +0.062R。
- **两段都亏。** 训练段（2020-04 到 2023 年底）每笔 −0.225R（t = −7.19），验证段（2024 年起）每笔 −0.146R（t = −4.13）。
- **每一年都亏。** 2020 到 2026 年，每年的每笔净 R 在 −0.305R 到 −0.049R 之间。
- **邻近变体、压力测试全是负的。** 回抽离中枢至少 0.25 个 ATR −0.186R，止损在中枢边上 −0.148R，笔放宽为至少 3 根 −0.166R，止盈 3R −0.202R；成本翻倍 −0.383R，晚一根 K 线 −0.221R。手续费、滑点都记 0（资金费照算），每笔 +0.002R（t = 0.10），也不显著。
- **止损紧，成本吃掉一大块。** 止损放在笔的端点外面 0.1 个 ATR，中位数只有价格的 1.15%（0.95 个 ATR），一进一出的手续费和滑点就是每笔 0.193R；不扣成本时，它和随手进场一样接近 0。

```bash
git clone repos/h1_patterns_chan_failureprove/
cd h1_patterns_chan_failureprove
py verify.py C3
```

### 72–77 · 第十三轮事先登记的研究：仓位和执行（共用一个仓库）

前几轮测的是“在哪里开单”，这一轮测“开了单以后怎么管”：网格、马丁格尔、随机进场加移动止损（Van Tharp），以及保本止损、分批止盈、浮盈加仓。数据和第十轮到第十二轮相同，规则和通过标准同样是事先登记的（[事先登记_第十三轮.md](repos/h1_position_mgmt_failureprove/事先登记_第十三轮.md)）。**登记 6 个，6 个失败**。

- 累计 69 个候选，门槛是 t ≥ 3.4。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。市价每边 0.10%、限价每边 0.02%，资金费照算。
- A 组（网格、马丁格尔、移动止损）和**同一批 K 线打乱顺序**的结果比：每个季度的总涨跌、每根 K 线的形状不变，只去掉先后关系。B 组（保本止损、分批止盈、浮盈加仓）用同一批随机进场，比加和不加的差别。
- 网格在单边行情里大亏；马丁格尔赚的是上涨，打乱顺序以后赚得更多；移动止损和浮盈加仓抓到一点顺势延续，但付不起成本；保本止损、分批止盈只改变胜率。
- 这 6 条共用一个仓库 [h1_position_mgmt_failureprove](repos/h1_position_mgmt_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/h1_position_mgmt_failureprove/FAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。

### 72 · 网格（合约中性网格）

“网格在震荡里来回赚钱，不用判断方向”。规则：每个季度开始时，以开盘价为中心开一个中性网格，上下各 10 格、每格 1%，跌一格买一份、涨一格卖一份，出了区间不再挂单，季度末全部平仓。（[档案](repos/h1_position_mgmt_failureprove/reports/72_E1_grid_neutral.md)）

- **扣成本后大亏。** 每天的组合收益年化 −74.7%（t −2.60），夏普 −0.93；每个季度重新放 1 份资金、不复利，6 年半里累计的最大回撤是 −497%（亏掉将近 5 份资金）。成本不是主要原因：零成本也是年化 −70.9%。
- **震荡时赚，单边时亏得更多。** 273 个网格（币 × 季度）里，季度末价格还在 ±10% 以内的只有 18%，它们的中位数是 +26.3%；走出区间的 82% 中位数是 −14.2%。涨超过 50% 的 50 个季度平均 −103%：中性网格一路卖、一路做空，价格不回头。网格的盈亏和币的季度涨跌的相关是 −0.81。价格有 67% 的时间在区间外，每个季度成交约 400 次。
- **打乱 K 线顺序也亏，真实的更差。** 同一批 K 线打乱顺序以后年化 −58.1%：亏损主要来自每个季度的总涨跌，不是来自 K 线的先后。真实的比打乱的还差 −16.6%（日度 t −0.59；按季度加总的 t −3.04，登记之外）。
- **两段都亏。** 训练段（到 2023 年底）年化 −94.5%（t −2.08），验证段（2024 年起）−48.4%（t −1.66）。
- **邻近变体、压力测试全是负的。** 每格 0.5% −96.1%（t −3.35），每格 2% −60.8%（t −2.10），区间 ±20% −64.8%（t −2.36），出了区间就平仓重开 −140.7%（t −4.25）；成本翻倍 −78.5%（t −2.73），价格越过格子 0.05% 才成交 −80.1%（t −2.79）。
- **这里没有算爆仓。** 15 个网格一个季度亏掉超过本金（最多 −614%，BNB 2021Q1 涨了 709%）。如果亏到本金就爆仓，平均每个季度 −10.7%，仍然是大亏。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E1
```

### 73 · 马丁格尔（摊平加仓）

“马丁格尔胜率接近 100%”。规则：每个季度开一个只做多的机器人，每跌 2% 补一次仓、金额翻倍（最多 5 次），涨到均价上面 1.5% 全部卖出再开始新的一轮，没有止损，季度末全部平仓。（[档案](repos/h1_position_mgmt_failureprove/reports/73_E2_martingale_dca.md)）

- **扣成本后年化 +15.0%，不显著（t 1.09）。** 夏普 0.37，累计最大回撤 −79%。
- **赚的是上涨的行情，不是摊平。** 同一批 K 线打乱顺序以后年化 +18.9%，比真实的还高；超出打乱 −3.8%（t −0.29）。机器人一直拿着多单，盈亏和币的季度涨跌的相关是 0.63：涨超过 50% 的季度平均 +31%，跌超过 30% 的平均 −32%。
- **“胜率 99%”是每一轮的胜率。** 35,454 轮里 99.3% 止盈；但 97% 的机器人到季度末还有没止盈的仓位，84% 的机器人最后一轮是亏着平掉的。97% 的机器人在季度里至少有一次把补仓单用完。
- **2024 年起基本不赚。** 训练段年化 +23.8%（t 1.21），验证段 +3.4%（t 0.18）。
- **邻近变体、压力测试都没有过门槛。** 每跌 3% 补一次 +19.3%（t 2.04），补仓金额每次 1.5 倍 +14.5%（t 0.90），止盈 1% +12.9%（t 1.15），加满后再跌 5% 止损 −7.7%（t −0.92）；成本翻倍 +12.0%（t 0.87），补仓改成下一根开盘市价 +4.4%（t 0.45）。不算资金费是年化 +16.6%。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E2
```

### 74 · 随机进场加移动止损（Van Tharp）

“随机进场加 3 倍 ATR 的移动止损也能赚钱”（Van Tharp）。规则：随机时刻、随机方向进场，止损 3 个 ATR，每根收盘按“收盘价减 3 个 ATR”往有利方向移，没有止盈。（[档案](repos/h1_position_mgmt_failureprove/reports/74_E3_random_entry_trailing_stop.md)）

- **扣成本后每笔亏 0.042R（t −2.93）。** 23,789 笔（每年约 3,610 笔），胜率 33%，平均赚 1.22R、平均亏 0.67R，持有中位数 24 根。不扣成本每笔 +0.027R，成本每笔 0.070R（3 个 ATR 的止损中位数是价格的 3.55%）。
- **真实的 K 线比打乱的多一点趋势，但不够付成本。** 同一批进场，真实的毛 R +0.027，打乱顺序以后 −0.020，超出 +0.048R（t 3.42，刚过 3.4 的门槛；训练段 +0.048R，验证段 +0.046R）。
- **一部分来自打乱本身。** 打乱以后毛 R 是负的，说明打乱会让顺势的出场吃亏。只翻转每根 K 线的方向、不动位置（保留波动的聚集，登记之外）时，对照是 −0.001R，真实的超出 +0.029R（t 2.12）。
- **两段都亏。** 训练段每笔 −0.041R（t −2.32），验证段 −0.044R（t −1.83）。不扣成本每笔 +0.026R（t 1.81），也不显著。
- **邻近变体、压力测试全是负的。** 2 个 ATR −0.082（t −6.40），4 个 ATR −0.022（t −1.07），从最高价（最低价）算 −0.053（t −5.80），最长持有 120 根 −0.040（t −2.79）；成本翻倍 −0.111（t −7.47），移动止损晚一根更新 −0.042（t −2.94）。做多每笔 −0.069R，做空 −0.015R。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E3
```

### 75 · 保本止损

“赚到 1R 就把止损移到保本”。规则：同一批随机进场，比较“止损 1 个 ATR、止盈 2R”和“收盘到了 1R 以后止损移到进场价”。（[档案](repos/h1_position_mgmt_failureprove/reports/75_E4_breakeven_stop.md)）

- **没有改进。** 24,081 笔随机进场，加上保本止损每笔 −0.172R，不加 −0.168R，改进 −0.004R（t −1.20）。不扣成本的改进 −0.001R（t −0.32）。
- **胜率反而低了。** 保本出场扣了成本也是小亏，胜率从 34% 变成 30%；少亏的和少赚的差不多抵消。
- **越早移越差。** 到 0.5R 就移 −0.012（t −2.56），到 1.5R 才移 0.000（t −0.03），移到进场价外面 0.2% −0.007（t −2.06），止盈改成 3R −0.002（t −0.40）。
- **两段都没有改进。** 训练段 −0.004R（t −1.07），验证段 −0.003R（t −0.62）。
- **压力测试也是负的。** 成本翻倍 −0.006（t −2.07），止损晚一根移到进场价 −0.003（t −0.97）。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E4
```

### 76 · 分批止盈

“先平一半、剩下的让利润奔跑”。规则：同一批随机进场，比较“全部在 2R 止盈”和“一半在 1R、一半在 2R，第一半成交后止损移到进场价”。（[档案](repos/h1_position_mgmt_failureprove/reports/76_E5_partial_take_profit.md)）

- **没有改进。** 24,204 笔随机进场，分批止盈每笔 −0.165R，全部在 2R 止盈 −0.165R，改进 −0.001R（t −0.13）。
- **胜率从 34% 提高到 50%，每笔赚的一样。** 先平的一半更容易到，但剩下一半少赚了；分批只是改变了盈亏的分布。
- **变体也都在 0 附近。** 第一半成交后止损不移 +0.001（t 0.34），第一半在 1.5R +0.002（t 0.66），第二部分在 3R +0.003（t 0.37），先平三分之一 −0.002（t −0.35）。
- **两段一正一负。** 训练段 +0.002R（t 0.30），验证段 −0.004R（t −0.54）。不扣成本的改进 −0.004R（t −0.82）。
- **压力测试：** 成本翻倍 +0.003（t 0.51），第一半改成下一根开盘市价平 −0.001（t −0.19）。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E5
```

### 77 · 浮盈加仓

“大钱靠浮盈加仓”。规则：同一批随机进场，比较“1 份、止损 2 个 ATR、持有 96 根”和“每赚 1 个 ATR 加 1 份（最多 4 份），止损跟着移到最近一次加仓价减 2 个 ATR”。（[档案](repos/h1_position_mgmt_failureprove/reports/77_E6_pyramiding.md)）

- **扣成本后没有改进。** 24,033 笔随机进场，浮盈加仓每笔 −0.057R，不加 −0.056R，改进 −0.001R（t −0.02）。
- **不扣成本时多赚，被成本吃光。** 不扣成本的改进是 +0.147R（t 3.18）：加仓确实抓到了一点趋势（只翻转每根 K 线的方向时，这个数是 +0.005R，登记之外）。但每多加一份就多付一进一出的成本，扣完正好没了；成本翻倍时改进是 −0.143R。
- **胜率从 24% 降到 8%。** 加仓以后止损跟着上移，大部分单最后打在止损上，靠少数大赚的单撑着。
- **做多赚、做空亏。** 做多的改进 +0.097R，做空 −0.101R：主要是上涨行情里加多单赚钱。训练段 +0.008R（t 0.14），验证段 −0.013R（t −0.18）。
- **邻近变体、压力测试：** 每 0.5A 加一次 −0.059（t −1.05），最多 2 份 −0.014（t −0.64），止损 1A −0.080（t −1.96），加仓后止损不移 +0.003（t 0.04）；成本翻倍 −0.143（t −3.17），加仓改成下一根开盘市价 −0.014（t −0.33）。

```bash
git clone repos/h1_position_mgmt_failureprove/
cd h1_position_mgmt_failureprove
py verify.py E6
```

### 78–83 · 第十四轮事先登记的研究：资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度（共用一个仓库）

清单上还没测的三个方向：资金费和基差的极端值（负资金费做多、升水过高做空），BTC 和山寨的轮动（领涨补涨、相对强势之后换山寨），以及两个没测过的横截面因子（低贝塔、偏度）。规则和通过标准同样是事先登记的（[事先登记_第十四轮.md](repos/d1_funding_rotation_factors_failureprove/事先登记_第十四轮.md)）。**登记 6 个，6 个失败**。

- 累计 75 个候选，门槛是 t ≥ 3.5。币安现货和 U 本位永续的日线、日资金费，H3 用 1 小时 K 线；每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。每边成本 0.10%，资金费照算。
- 前四个是事件，和**随手进场**比（同一个币、同一个方向、同样拿多久，进场时刻在前后 30 天里随机抽）；后两个是周度多空组合，和**随手选币**比。
- 负资金费做多在 2024 年以前比随手进场好，之后没有了；升水高时做空只是比随手做空亏得少；落后于 BTC 的山寨不补涨；轮动没有规律；低贝塔的收益主要来自拿着 BTC；做空“彩票”币亏钱。
- 这 6 条共用一个仓库 [d1_funding_rotation_factors_failureprove](repos/d1_funding_rotation_factors_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/d1_funding_rotation_factors_failureprove/FAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。

### 78 · 负资金费做多

“资金费很负说明空头太拥挤，会被挤空”。规则：某个币当天的资金费合计 ≤ −0.03%，当天收盘做多永续合约，拿 3 天。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/78_H1_negative_funding_long.md)）

- **扣成本后每笔 +0.79%，不显著（t 1.70）。** 801 笔（每年约 122 笔），胜率 52%，平均赚 7.09%、亏 5.98%。不扣成本每笔 +0.99%（其中平均收到 0.23% 的资金费），成本 0.20%。
- **比随手进场好，但只在 2024 年以前。** 同一个币、同样做多 3 天，随手进场平均 −0.13%，真实的 +0.99%，超出 +1.12%（t 2.45）。训练段超出 +1.62%（t 2.56），验证段只有 +0.20%（t 0.37）。
- **验证段不赚钱。** 训练段每笔 +1.32%（t 2.02），验证段 −0.17%（t −0.32）。2022 年笔数最多（294 笔，熊市里资金费常常是负的），每笔 −0.23%，其中 LUNA 的 22 笔平均 −5.27%；2025 年每笔 −0.83%。拿掉 2022 年，每笔 +1.39%（t 2.57，登记之外）。
- **邻近变体都为正，但只有两个 t 过 1.5。** 门槛 −0.1% 246 笔 +1.89%（t 2.16），只要是负的 1,944 笔 +0.18%（t 0.52），拿 1 天 1,163 笔 +0.24%（t 0.71），拿 7 天 547 笔 +2.35%（t 2.34）；压力测试 成本翻倍 +0.59%（t 1.27），晚一天进场 +0.72%（t 1.35）。
- **集中在少数几个币。** BNB 一个币就有 177 笔（22%），每笔 +1.36%。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H1
```

### 79 · 升水过高做空

“永续合约升水过高说明市场过热”。规则：永续收盘价比现货高 0.15% 以上（不到 5%），当天收盘做空，拿 3 天。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/79_H2_high_basis_short.md)）

- **扣成本后每笔亏 0.87%（t −0.73）。** 376 笔，胜率 54%，平均赚 7.53%、亏 10.83%；不扣成本每笔 −0.67%（其中平均收到 0.59% 的资金费），收到的资金费抵不过价格继续涨。
- **亏得比随手做空少，差别不显著。** 347 笔在 2020–2021 年（基差 ≥ +0.15% 几乎只在那时的牛市里出现），这时随手做空 3 天平均 −1.75%，升水信号做空 −0.67%，超出 +1.08%（t 0.92）。
- **唯一的一大笔是 LUNA。** 2022-05-10 收盘做空，合约 2022-05-12 之后停止交易，在最后一个收盘价平仓，+95.7%；拿掉这一笔，每笔 −1.13%（t −0.97，登记之外）。
- **两段都亏。** 训练段每笔 −0.93%（t −0.74），验证段 −0.02%（t −0.01，只有 22 笔）。
- **邻近变体、压力测试全是负的。** 门槛 +0.1% 873 笔 −1.11%（t −1.67），门槛 +0.3% 52 笔 −0.12%（t −0.04），拿 1 天 519 笔 −0.15%（t −0.33），拿 7 天 257 笔 −2.48%（t −0.96）；成本翻倍 −1.07%（t −0.89），晚一天进场 −1.28%（t −0.97）。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H2
```

### 80 · BTC 领涨、山寨补涨

“BTC 先涨，山寨跟着补涨”。规则（1 小时）：BTC 24 小时涨了 3% 以上、某个山寨落后 3 个百分点以上，下一根做多这个山寨，拿 24 根；领跌时反过来做空。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/80_H3_btc_lead_alt_catchup.md)）

- **扣成本后每笔亏 0.31%（t −1.58）。** 2,655 笔（每年约 403 笔），胜率 46%，平均赚 4.55%、亏 4.44%；不扣成本每笔 −0.11%，成本 0.20%。
- **比随手进场还差，落后的不补涨。** 同一个币、同一个方向、同样拿 24 根，随手进场平均 +0.16%，真实的 −0.11%，超出 −0.27%（t −1.35）。做多（补涨）1,712 笔扣成本后每笔 +0.01%，做空（补跌）943 笔 −0.88%。
- **门槛放宽以后显著地亏。** 5% 和 5 个百分点 816 笔 −0.10%（t −0.27），2% 和 2 个百分点 5,139 笔 −0.42%（t −3.04），拿 12 根 3,689 笔 −0.22%（t −2.01），拿 48 根 2,108 笔 +0.21%（t 0.67）。
- **两段都亏，压力测试也是负的。** 训练段每笔 −0.30%（t −1.19），验证段 −0.34%（t −1.22）；成本翻倍 −0.51%（t −2.62），晚一根进场 −0.33%（t −1.70）。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H3
```

### 81 · BTC 强势之后换山寨

“BTC 涨得多了以后，资金轮动到山寨”。规则：山寨篮子 30 天的平均涨幅比 BTC 少 15 个百分点以上，做多篮子、做空 BTC，拿 7 天；多 15 个百分点以上时反过来。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/81_H4_btc_alt_rotation.md)）

- **每笔接近 0。** 111 笔（每年约 17 笔），扣成本后每笔 +0.05%（t 0.07）；两条腿的成本每笔 0.40%，不扣成本 +0.45%。
- **和随手进场比，差别不显著。** 同一种组合、同一个方向、同样拿 7 天，随手进场平均 −0.26%，真实的 +0.45%，超出 +0.71%（t 0.91）。
- **两个方向一正一负，两段也一正一负。** 做多篮子（BTC 多涨了 15 个百分点以后）53 笔每笔 +1.60%，反过来 58 笔 −1.36%；训练段 −0.68%（t −0.67），验证段 +1.64%（t 1.55）。
- **邻近变体大多为负。** 门槛 10% 169 笔 −0.52%（t −0.93），门槛 25% 42 笔 −1.93%（t −1.51），用 60 天的涨幅 158 笔 −0.75%（t −1.16），拿 14 天 70 笔 +0.39%（t 0.26）；压力测试 成本翻倍 −0.35%（t −0.45），晚一天进场 +0.04%（t 0.05）。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H4
```

### 82 · 低贝塔（Betting Against Beta）

“低贝塔的资产风险调整后更好”（Frazzini 和 Pedersen，2014）。规则：每周按 60 天的贝塔，做多最低的 3 个币、做空最高的 3 个，按贝塔加权让组合的事前贝塔为 0。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/82_H5_low_beta_bab.md)）

- **扣成本后年化 +20.8%，不显著（t 1.74）。** 夏普 0.71，累计最大回撤 −46%（按天相加）；平均每次调仓换手 0.29。训练段年化 +23.7%（t 1.36），验证段 +17.0%（t 1.11）。
- **主要是拿着 BTC。** 按贝塔加权以后，组合平均净多头 40%（多头仓位减空头仓位），BTC 在 93% 的周里在多头那边。把每天的收益对市场（当季 10 个币的平均）和 BTC 回归，截距只剩年化 +8.4%（t 0.82，登记之外）；同样的选币改成多空等额，年化 +0.9%（t 0.07）。
- **和随手选币比，不过门槛。** 20 个随机组合（同样按贝塔加权）年化 −7.8%，超出 +28.7%（t 2.43）。随机组合每周全换，手续费每年约 7.7%；不扣手续费，超出 +22.5%（t 1.92）。
- **邻近变体：** 用过去 120 天 +27.1%（t 2.41），对 BTC 算贝塔 +28.4%（t 2.05），多空各 2 个 +29.2%（t 1.96），多空等额 +0.9%（t 0.07）；压力测试 成本翻倍 +19.3%（t 1.62），晚一天调仓 +24.2%（t 2.02）。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H5
```

### 83 · 偏度（彩票效应）

“像彩票的资产被买贵了”（偏度、MAX 效应）。规则：每周按 30 天日收益的偏度，做多最低的 3 个币、做空最高的 3 个，等额。（[档案](repos/d1_funding_rotation_factors_failureprove/reports/83_H6_skewness_lottery.md)）

- **扣成本后年化 −15.2%（t −1.20）。** 夏普 −0.48，累计最大回撤 −104%（按天相加，不复利）；平均每次调仓换手 0.78。
- **做空“彩票”币亏钱。** 偏度最高的币（暴涨过的）之后没有变差。和随手选币比，超出 −6.8%（t −0.55）；只有 2022、2025 年为正。
- **两段都亏。** 训练段年化 −15.7%（t −0.83），验证段 −14.4%（t −0.96）。
- **邻近变体、压力测试全是负的。** 用 MAX 代替偏度 −12.4%（t −0.90），用过去 60 天 −6.4%（t −0.53），多空各 2 个 −12.0%（t −0.76），每两周调一次仓 −1.9%（t −0.15）；成本翻倍 −19.2%（t −1.52），晚一天调仓 −16.1%（t −1.35）。

```bash
git clone repos/d1_funding_rotation_factors_failureprove/
cd d1_funding_rotation_factors_failureprove
py verify.py H6
```

### 84–95 · 第十五轮事先登记的研究：订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率（共用一个仓库）

订单流（主动买入占比、主动买入的极端日、大单日）、机器学习选币（岭回归、梯度提升树，模型和参数事先固定，只算一次）、BTC 期权隐含波动率（飙升后做多、波动率风险溢价）、宏观（实际利率、美元、FOMC 公布前）、恐惧贪婪指数、BTC 市占率。规则和通过标准同样是事先登记的（[事先登记_第十五轮.md](repos/orderflow_ml_macro_failureprove/事先登记_第十五轮.md)）。**登记 12 个，12 个失败**。

- 累计 87 个候选，门槛是 t ≥ 3.5。币安 U 本位永续合约和现货的日线、BTC 现货的 1 小时 K 线、BVOL（Binance Vision）；美国财政部、美联储理事会的公开数据；Coin Metrics 社区数据；alternative.me 的恐惧贪婪指数（不随仓库公开）。每个季度按成交额选 10 个币，2020-04 到 2026-10（择时规则从 2017-09 或 2018-02 起），训练段到 2023 年底。每边成本 0.10%，资金费照算。
- 事件类和**随手进场**比；周度组合和**随手选币**比；BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**（和第九轮相同）。
- 机器学习的排名有预测力（排名相关约 0.13，验证段也在），但等额多空 3 个币被少数几周的大亏拖住；主动买入占比 2024 年起变弱；宏观和情绪择时没有择时超额；FOMC 公布前的漂移只来自 2020 年；顺着市占率做是亏的。
- 这 12 条共用一个仓库 [orderflow_ml_macro_failureprove](repos/orderflow_ml_macro_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/orderflow_ml_macro_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 84 · 主动买入占比（订单流）

“主动买盘强，后面要涨”（订单流失衡）。规则：每周按过去 7 天的主动买入成交额占比，做多最高的 3 个币、做空最低的 3 个。（[档案](repos/orderflow_ml_macro_failureprove/reports/84_OF1_taker_share_weekly.md)）

- **扣成本后年化 +21.8%（t 1.88）。** 夏普 0.75，累计最大回撤 −56%（按天相加）；343 周，平均每次调仓换手 0.91，资金费每年 −3.4%。
- **不只是动量，但也不稳。** 分数和下一周涨跌的排名相关 0.084（t 4.39），验证段 0.067（t 2.18）；每周选中的币和按 7 天涨幅选的只有 48% 相同，两个组合每天收益的相关 0.29，对动量组合回归后剩下 +21.1%（t 1.89，登记之外）。
- **和随手选币比：** 20 个随机组合年化 −5.2%，超出 +26.9%（t 2.28）；不扣手续费，超出 +24.1%（t 2.05）。
- **训练段年化 +33.1%（t 2.02），验证段 +6.8%（t 0.43）。**
- **邻近变体：** 只看过去 1 天 +14.1%（t 1.31），看过去 30 天 +19.4%（t 1.68），减去自己过去 90 天的平均占比 +8.9%（t 0.71），多空各 2 个 +15.4%（t 1.10）；压力测试 成本翻倍 +17.0%（t 1.47），晚一天调仓 +20.8%（t 1.84）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py OF1
```

### 85 · 主动买入占比的极端日

“主动买入突然大增，跟着做”。规则：某个币当天的主动买入占比比前 30 天的平均高（低）2 个标准差以上，当天收盘做多（做空），拿 3 天。（[档案](repos/orderflow_ml_macro_failureprove/reports/85_OF2_taker_share_extreme.md)）

- **扣成本后每笔 +0.01%（t 0.05）。** 1,305 笔（每年约 198 笔），胜率 50%，平均赚 5.76%、亏 5.76%；不扣成本每笔 +0.21%，成本 0.20%。
- **“超出随手进场”来自随手进场是亏的。** 同一个币、同一个方向随机进场平均 −0.45%（做空那边亏得多）；真实交易扣成本后接近 0。门槛提高到 3 个标准差的 226 笔每笔 +1.34%（t 2.26），7 年每年都为正，是事后线索，不是结论。
- **和随手进场比：** 随手进场平均 −0.45%，真实的 +0.21%，超出 +0.67%（t 2.35）；训练段超出 +0.84%，验证段 +0.45%。
- **训练段每笔 +0.06%（t 0.14，726 笔），验证段 −0.04%（t −0.12，579 笔）。**
- **邻近变体：** 门槛 1.5 个标准差 2,526 笔 −0.25%（t −1.08），门槛 3 个标准差 226 笔 +1.34%（t 2.26），拿 1 天 1,498 笔 −0.01%（t −0.06），拿 7 天 1,082 笔 +0.59%（t 1.15）；压力测试 成本翻倍 −0.19%（t −0.66），晚一天进场 +0.03%（t 0.11）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py OF2
```

### 86 · 大单日跟随

“大单进场，跟着主力走”。规则：平均每笔成交额比前 30 天的平均高 2 个标准差以上，跟着当天的涨跌方向，拿 3 天。（[档案](repos/orderflow_ml_macro_failureprove/reports/86_OF3_big_trade_days.md)）

- **扣成本后每笔 +0.48%（t 1.05）。** 837 笔（每年约 127 笔），胜率 50%，平均赚 7.52%、亏 6.48%；不扣成本每笔 +0.68%，成本 0.20%。
- **做多赚、做空亏，和随手进场差不多。** 做多 604 笔每笔 +1.26%（超出随手进场 +0.47%），做空 233 笔 −1.56%（超出 −0.73%）。
- **和随手进场比：** 随手进场平均 +0.55%，真实的 +0.68%，超出 +0.13%（t 0.31）；训练段超出 +0.47%，验证段 −0.29%。
- **训练段每笔 +1.09%（t 1.60，467 笔），验证段 −0.29%（t −0.52，370 笔）。**
- **邻近变体：** 门槛 1.5 个标准差 1,354 笔 +0.62%（t 1.75），门槛 3 个标准差 288 笔 +0.50%（t 0.68），拿 1 天 1,083 笔 +0.14%（t 0.62），拿 7 天 657 笔 +1.70%（t 2.18）；压力测试 成本翻倍 +0.28%（t 0.62），晚一天进场 +0.73%（t 1.61）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py OF3
```

### 87 · 岭回归选币（机器学习）

“用机器学习组合多个因子选币”。规则：12 个特征按周排名，滚动训练岭回归预测下一周的排名，做多最高的 3 个、做空最低的 3 个。（[档案](repos/orderflow_ml_macro_failureprove/reports/87_ML1_ridge_weekly.md)）

- **扣成本后年化 +17.0%（t 1.32）。** 夏普 0.58，累计最大回撤 −55%（按天相加）；291 周，平均每次调仓换手 0.70，资金费每年 −3.3%。
- **排名有预测力，组合却不显著（登记之外）。** 分数和下一周涨跌的排名相关 0.132（t 5.27，290 周），验证段 0.140（t 3.68）；但多减空 3 个币每周平均 +0.78%（t 1.51，不扣成本），中位数 +1.64%，63% 的周为正，最差一周 −33%。排名相关最强的单个特征都是“低风险”一类：30 天波动率低（0.126，t 4.47）、60 天贝塔低（0.128，t 4.53）、流动性好（0.107，t 5.10）、30 天最大单日涨幅小（0.108，t 4.35）——低波动、大市值的币多数周排名靠前，但被做空的高波动小币偶尔一周暴涨，把平均收益吃掉。
- **和随手选币比：** 20 个随机组合年化 −10.0%，超出 +27.0%（t 1.97）；不扣手续费，超出 +23.1%（t 1.69）。
- **训练段年化 +30.0%（t 1.70），验证段 +4.3%（t 0.23）。**
- **邻近变体：** λ = 0.1 × 样本数 +22.9%（t 1.76），只用最近 104 周训练 +3.1%（t 0.23），多空各 2 个 +15.7%（t 1.08），每 4 周重新训练 +18.3%（t 1.41）；压力测试 成本翻倍 +13.3%（t 1.03），晚一天调仓 +13.7%（t 1.07）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py ML1
```

### 88 · 梯度提升树选币（机器学习）

同上，模型换成梯度提升树（100 棵、深度 2、学习率 0.05，事先固定）。（[档案](repos/orderflow_ml_macro_failureprove/reports/88_ML2_gbm_weekly.md)）

- **扣成本后年化 +2.3%（t 0.18）。** 夏普 0.08，累计最大回撤 −58%（按天相加）；291 周，平均每次调仓换手 0.79，资金费每年 −3.2%。
- **排名有预测力，组合不赚钱（登记之外）。** 排名相关 0.126（t 5.33），验证段 0.147（t 4.09）；多减空 3 个币每周平均 +0.23%（t 0.45），中位数 +1.31%，最差一周 −41%。
- **和随手选币比：** 20 个随机组合年化 −7.9%，超出 +10.2%（t 0.78）；不扣手续费，超出 +6.9%（t 0.53）。
- **训练段年化 −3.5%（t −0.19），验证段 +8.0%（t 0.44）。**
- **邻近变体：** 200 棵树 +2.5%（t 0.19），深度 3 −0.4%（t −0.03），只用最近 104 周训练 −11.4%（t −0.90），多空各 2 个 +12.3%（t 0.79）；压力测试 成本翻倍 −1.8%（t −0.14），晚一天调仓 +2.8%（t 0.22）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py ML2
```

### 89 · BTC 隐含波动率飙升后做多

“恐慌指数飙升是买点”。规则：BTC 隐含波动率指数 BVOL 高于前 90 天的第 90 百分位，做多 BTC，拿 7 天。（[档案](repos/orderflow_ml_macro_failureprove/reports/89_V1_bvol_spike_long.md)）

- **扣成本后每笔 +1.05%（t 0.97）。** 32 笔（每年约 9 笔），胜率 59%，平均赚 5.46%、亏 5.38%；不扣成本每笔 +1.25%，成本 0.20%。
- **样本太小。** 拿 7 天不重叠，2023-06 到 2026-10 只有 32 笔。
- **和随手进场比：** 随手进场平均 +0.23%，真实的 +1.25%，超出 +1.02%（t 0.90）；训练段超出 +1.05%，验证段 +0.99%。
- **训练段每笔 +2.63%（t 1.84，18 笔），验证段 −0.97%（t −0.60，14 笔）。**
- **邻近变体：** 第 80 百分位 54 笔 +1.21%（t 1.34），第 95 百分位 25 笔 +2.75%（t 2.29），拿 3 天 53 笔 +0.33%（t 0.58），拿 14 天 23 笔 +2.40%（t 1.29）；压力测试 成本翻倍 +0.85%（t 0.79），晚一天进场 +1.30%（t 1.21）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py V1
```

### 90 · 波动率风险溢价为正时持有 BTC

“波动率风险溢价为正时风险资产更好”。规则：BVOL 高于 BTC 30 天的已实现波动率就持有 BTC，否则空仓。（[档案](repos/orderflow_ml_macro_failureprove/reports/90_V2_vrp_timing.md)）

- **择时超额 +1.4%（年化，t 0.18）。** 满仓 80% 的时间，进出 51 次；一块钱变成 2.40，一直持有是 2.74；夏普 0.83 对 0.88，最大回撤 −50% 对 −53%。
- **持有的时间太多，和一直持有差不多。** 溢价为正的日子约占 80%；已实现波动率换成 14 天、60 天，择时超额变成 −12.4%、−16.8%。
- **训练段 +11.2%（t 0.89），验证段 −9.7%（t −0.87）；平移检验 p = 0.39（870 种平移）。** 持有的日子 BTC 年化 +44.9%（波动 46%），空仓的日子 +21.7%（波动 43%）。
- **邻近变体：** 已实现波动率用 14 天 −12.4%（t −1.38），用 60 天 −16.8%（t −1.84），溢价 > 5 才持有 −3.6%（t −0.34），溢价高于前 90 天的中位数 +10.9%（t 0.89）；压力测试 成本翻倍 −0.1%（t −0.01），指标再晚一天 −6.6%（t −0.79）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py V2
```

### 91 · 实际利率下降时持有 BTC

“实际利率下降利好 BTC”。规则：美国 10 年期实际收益率比 20 个观测前低就持有 BTC，否则空仓。（[档案](repos/orderflow_ml_macro_failureprove/reports/91_M1_real_yield_timing.md)）

- **择时超额 +1.3%（年化，t 0.12）。** 满仓 48% 的时间，进出 225 次；一块钱变成 4.25，一直持有是 16.42；夏普 0.58 对 0.80，最大回撤 −55% 对 −83%。
- **大约一半时间空仓，错过了大部分涨幅。** 按承担的波动算没有超额，邻近变体有正有负。
- **训练段 +6.6%（t 0.45），验证段 −10.2%（t −0.81）；平移检验 p = 0.35（2,989 种平移）。** 持有的日子 BTC 年化 +61.3%（波动 67%），空仓的日子 +45.4%（波动 66%）。
- **邻近变体：** 和第 10 个观测前比 +9.4%（t 0.83），和第 60 个观测前比 +21.5%（t 1.90），用 5 年期 −1.5%（t −0.14），低于最近 50 个观测的平均 +9.1%（t 0.79）；压力测试 成本翻倍 −1.2%（t −0.11），指标再晚一天 −6.6%（t −0.59）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py M1
```

### 92 · 美元走弱时持有 BTC

“美元走弱利好 BTC”。规则：名义广义美元指数（只用 10 天以前的数据）低于 50 日均线就持有 BTC，否则空仓。（[档案](repos/orderflow_ml_macro_failureprove/reports/92_M2_dollar_timing.md)）

- **择时超额 +5.2%（年化，t 0.46）。** 满仓 47% 的时间，进出 152 次；一块钱变成 6.41，一直持有是 16.42；夏普 0.67 对 0.80，最大回撤 −60% 对 −83%。
- **大约一半时间空仓，错过了大部分涨幅。** 邻近变体有正有负（用 100 个观测的平均 +19.6%，和第 20 个观测前比 −17.2%）。
- **训练段 +8.6%（t 0.56），验证段 −2.4%（t −0.18）；平移检验 p = 0.25（2,989 种平移）。** 持有的日子 BTC 年化 +69.7%（波动 68%），空仓的日子 +38.2%（波动 66%）。
- **邻近变体：** 20 个观测的平均 −8.3%（t −0.69），100 个观测的平均 +19.6%（t 1.76），和第 20 个观测前比 −17.2%（t −1.55），只用 t−14 天及以前的值 +6.7%（t 0.59）；压力测试 成本翻倍 +3.6%（t 0.31），指标再晚一天 +6.3%（t 0.54）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py M2
```

### 93 · FOMC 公布前 24 小时做多 BTC

“议息前漂移”（Lucca 和 Moench，2015）。规则：FOMC 声明公布前 24 小时做多 BTC 现货，公布那一刻平仓。第七轮（第 39 条）用永续合约测过同一个说法，这一轮登记时没有注意到重复。（[档案](repos/orderflow_ml_macro_failureprove/reports/93_M3_pre_fomc_drift.md)）

- **扣成本后每笔 +0.49%（t 1.31）。** 73 笔（每年约 8 笔），胜率 58%，平均赚 2.43%、亏 2.13%；不扣成本每笔 +0.69%，成本 0.20%。
- **只来自 2020 年。** 2020 年的 7 次每笔 +4.58%；去掉 2020 年剩下 66 次每笔 +0.06%，胜率 53%（登记之外）。第七轮（合集第 39 条）已经用 BTC 永续测过同一个说法（2020–2026 年，结论一样）；这一轮登记时没有注意到重复，这次用现货、往前加了 2017–2019 年的 19 次，那几次每笔平均 +0.07%，也没有漂移。
- **和随手进场比：** 随手进场平均 +0.06%，真实的 +0.69%，超出 +0.63%（t 1.66）；训练段超出 +0.96%，验证段 −0.08%。
- **训练段每笔 +0.87%（t 1.70，50 笔），验证段 −0.32%（t −0.71，23 笔）。**
- **邻近变体：** 公布前 12 小时进场 73 笔 +0.35%（t 1.21），公布前 48 小时进场 73 笔 +0.29%（t 0.55），公布后 2 小时才平仓 73 笔 +0.50%（t 1.21），拿到公布那天的 UTC 收盘 73 笔 +0.88%（t 1.96）；压力测试 成本翻倍 +0.29%（t 0.78），晚一根进场 +0.65%（t 1.75）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py M3
```

### 94 · 恐惧贪婪指数

“别人恐惧时贪婪”。规则：恐惧贪婪指数 ≤ 25（极度恐惧）买入 BTC，≥ 76（极度贪婪）卖出。（[档案](repos/orderflow_ml_macro_failureprove/reports/94_S1_fear_greed_timing.md)）

- **择时超额 −17.1%（年化，t −1.84）。** 满仓 71% 的时间，进出 16 次；一块钱变成 0.94，一直持有是 7.54；夏普 0.26 对 0.69，最大回撤 −78% 对 −77%。
- **卖在“极度贪婪”会错过大段牛市。** 空仓的日子 BTC 年化涨 +99.9%，持有的日子只有 +19.9%；最长的一段空仓是 2020-07-28 到 2021-05-15（BTC 从 10,906 涨到 46,763）。4 个变体全部为负。
- **训练段 −22.2%（t −1.85），验证段 −4.9%（t −0.37）；平移检验 p = 0.96（2,836 种平移）。** 持有的日子 BTC 年化 +19.9%（波动 63%），空仓的日子 +99.9%（波动 62%）。
- **邻近变体：** 20 / 80 −6.7%（t −0.77），30 / 70 −22.0%（t −2.24），用 7 天平均 −6.9%（t −0.68），到“贪婪”（≥ 55）就卖 −19.6%（t −1.93）；压力测试 成本翻倍 −17.2%（t −1.86），指标再晚一天 −15.9%（t −1.66）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py download_data.py fng && py build_data.py fng
py verify.py S1
```

### 95 · BTC 市占率趋势

“BTC 市占率下降就是山寨季”。规则：市占率 30 天降了 2 个百分点以上，做多山寨篮子、做空 BTC，拿 7 天；升了 2 个百分点以上反过来。（[档案](repos/orderflow_ml_macro_failureprove/reports/95_D1_btc_dominance_trend.md)）

- **扣成本后每笔 −0.50%（t −0.81）。** 136 笔（每年约 22 笔），胜率 47%，平均赚 5.43%、亏 5.78%；不扣成本每笔 −0.10%，成本 0.40%。
- **顺着市占率做是亏的。** 市占率下降时做多山寨 61 笔每笔 +0.48%，上升时做多 BTC 75 笔每笔 −1.30%；82% 的信号日和“山寨篮子 30 天比 BTC 涨得多（少）”同时出现，和第十四轮 H4（用价格、方向相反）是同一个信息，两个都不行。
- **和随手进场比：** 随手进场平均 +0.07%，真实的 −0.10%，超出 −0.17%（t −0.27）；训练段超出 +0.24%，验证段 −1.11%。
- **训练段每笔 −0.02%（t −0.02，94 笔），验证段 −1.59%（t −1.49，42 笔）。**
- **邻近变体：** 门槛 1 个百分点 229 笔 −0.62%（t −1.42），门槛 3 个百分点 83 笔 −0.32%（t −0.44），用 60 天的变化 183 笔 −0.54%（t −1.11），拿 14 天 83 笔 −0.71%（t −0.64）；压力测试 成本翻倍 −0.90%（t −1.46），晚一天进场 −0.86%（t −1.47）。

```bash
git clone repos/orderflow_ml_macro_failureprove/
cd orderflow_ml_macro_failureprove
py verify.py D1
```

### 96–98 · 第十六轮事先登记的研究：BTC 周期指标和月份季节性（共用一个仓库）

只用价格算的“周期顶底”指标（梅耶倍数、Pi 周期、两年均线乘数、减半周期）和月份季节性（五月卖出、十月必涨），都是 BTC 满仓 / 空仓的择时规则。规则和通过标准同样是事先登记的（[事先登记_第十六轮.md](repos/d1_btc_cycle_seasonality_failureprove/事先登记_第十六轮.md)）。**登记 6 个，3 个失败**；另外 3 个（Pi 周期、减半周期、十月必涨）没有被判为失败，不在合集里。

- 累计 93 个候选，门槛是 t ≥ 3.5。Coin Metrics 社区数据的 BTC 每日价格，2013-01 到 2026-05，训练段到 2019 年底。每次进出 0.10%。统计量和第 49–53 条相同：择时超额和平移检验。
- 梅耶倍数两次卖早了、买贵了；两年均线乘数的 5 倍线 2021 年没碰到，之后一直满仓；冬半年和夏半年差不多。
- 这 3 条共用一个仓库 [d1_btc_cycle_seasonality_failureprove](repos/d1_btc_cycle_seasonality_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/d1_btc_cycle_seasonality_failureprove/FAILURE_REPORT.md)。数据来自 Coin Metrics（CC BY-NC 4.0）。

### 96 · 梅耶倍数（BTC）

“梅耶倍数（价格 ÷ 200 日均线）高于 2.4 是过热”。规则：高于 2.4 卖出，回到 1.0 以下买回。（[档案](repos/d1_btc_cycle_seasonality_failureprove/reports/96_P1_mayer_multiple.md)）

- **择时超额 +13.4%（年化，t 1.19）。** 满仓 85% 的时间，2013 年到 2026-05 进出 10 次；一块钱变成 863，一直持有是 5,656；夏普 1.17 对 1.23，最大回撤 −77% 对 −85%。
- **卖早了、买贵了。** 进出：2013-03-05 卖（41 美元）；2013-07-06 买（66 美元）；2013-11-08 卖（334 美元）；2014-03-28 买（499 美元）；2017-06-07 卖（2,707 美元）；2018-02-06 买（7,739 美元）；2019-06-27 卖（11,110 美元）；2019-09-27 买（8,187 美元）；2021-01-04 卖（31,802 美元）；2021-05-20 买（40,799 美元）。2017 年和 2021 年两次都是卖出以后价格继续涨，买回来比卖出的价格高。
- **验证段（2020 年起）没有超额：** +0.8%（t 0.09）；训练段 +26.2%（t 1.43）；平移检验 p = 0.11（4,532 种平移）。
- **邻近变体：** 2.0 / 1.0 +7.4%（t 0.65），2.8 / 1.0 +21.9%（t 2.00），2.4 / 0.8 +8.7%（t 0.77），2.4 / 1.2 +6.8%（t 0.62）；压力测试 成本翻倍 +13.3%（t 1.19），晚一天 +15.6%（t 1.38）。
- **换起点、拿掉一段时期都不显著（登记之外）：** 2014 年 t 0.58、2015 年 t 0.39、2016 年 t 0.43、2017 年 t 0.26、2018 年 t 1.54；拿掉 2013–2015 t 0.44、拿掉 2016–2019 t 1.05、拿掉 2020–2022 t 1.57、拿掉 2023–2026 t 1.02。

```bash
git clone repos/d1_btc_cycle_seasonality_failureprove/
cd d1_btc_cycle_seasonality_failureprove
py verify.py P1
```

### 97 · 两年均线乘数（BTC）

“价格高于两年均线的 5 倍是顶，低于两年均线是底”（Philip Swift）。规则：5 倍卖出，回到两年均线以下买回。（[档案](repos/d1_btc_cycle_seasonality_failureprove/reports/97_P3_two_year_ma_multiplier.md)）

- **择时超额 +12.8%（年化，t 1.12）。** 满仓 79% 的时间，2013 年到 2026-05 进出 4 次；一块钱变成 679，一直持有是 5,656；夏普 1.14 对 1.23，最大回撤 −77% 对 −85%。
- **2021 年价格没有碰到两年均线的 5 倍，2018-11 以后一直满仓。** 进出：2013-03-10 卖（46 美元）；2014-11-02 买（324 美元）；2017-09-02 卖（4,595 美元）；2018-11-16 买（5,496 美元）。验证段（2020 年起）和一直持有完全一样（所以没有 t）；训练段 +26.3%（t 1.53）；平移检验 p = 0.11（4,532 种平移）。
- **邻近变体：** 4 倍 / 1 倍 +16.9%（t 1.52），6 倍 / 1 倍 +18.9%（t 1.69），5 倍 / 0.8 倍 +16.7%（t 1.47），5 倍 / 1.2 倍 +10.1%（t 0.89）；压力测试 成本翻倍 +12.8%（t 1.12），晚一天 +13.1%（t 1.15）。
- **换起点、拿掉一段时期都不显著（登记之外）：** 2014 年 t 1.69、2015 年 t 0.91、2016 年 t 0.93、2017 年 t 0.80、2018 年 t 1.68；拿掉 2013–2015 t 0.95、拿掉 2016–2019 t 0.56、拿掉 2020–2022 t 1.66、拿掉 2023–2026 t 0.95。

```bash
git clone repos/d1_btc_cycle_seasonality_failureprove/
cd d1_btc_cycle_seasonality_failureprove
py verify.py P3
```

### 98 · 五月卖出（Sell in May，BTC）

“五月卖出，十一月回来”（Sell in May）。规则：只在 11 月到 4 月持有 BTC。（[档案](repos/d1_btc_cycle_seasonality_failureprove/reports/98_S1_sell_in_may.md)）

- **择时超额 −0.2%（年化，t −0.02）。** 满仓 51% 的时间，2013 年到 2026-05 进出 28 次；一块钱变成 303，一直持有是 5,656；夏普 1.00 对 1.23，最大回撤 −79% 对 −85%。
- **冬半年和夏半年差不多。** 持有的日子 BTC 年化 +123.7%，空仓的日子 +63.5%，但按承担的波动算没有超额；训练段 −8.0%（t −0.49），验证段 +8.1%（t 0.67）；平移检验（去掉月份又对齐的平移）p = 0.37（3,066 种）。
- **邻近变体：** 10 月到 4 月 +13.0%（t 1.32），11 月到 5 月 +1.0%（t 0.10），12 月到 4 月 −9.2%（t −0.81），11 月到 3 月 −0.3%（t −0.02）；压力测试 成本翻倍 −0.4%（t −0.04），晚一天 −2.2%（t −0.21）。
- **换起点、拿掉一段时期都不显著（登记之外）：** 2014 年 t −0.61、2015 年 t −0.50、2016 年 t −0.29、2017 年 t −0.27、2018 年 t 0.16；拿掉 2013–2015 t −0.28、拿掉 2016–2019 t 0.73、拿掉 2020–2022 t −0.44、拿掉 2023–2026 t −0.04。

```bash
git clone repos/d1_btc_cycle_seasonality_failureprove/
cd d1_btc_cycle_seasonality_failureprove
py verify.py S1
```

### 99–103 · 第十七轮事先登记的研究：52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨（共用一个仓库）

离 52 周高点越近越做多、去掉大盘以后的动量和一周反转（每周多空组合），USDT 增发后做多 BTC、一天大涨以后看现货还是合约带动（事件类）。规则和通过标准同样是事先登记的（[事先登记_第十七轮.md](repos/resid_mom_usdt_failureprove/事先登记_第十七轮.md)）。**登记 5 个，5 个失败**。

- 累计 98 个候选，门槛是 t ≥ 3.5。币安 U 本位永续合约的日线、对应现货的日成交额（Binance Vision）；Coin Metrics 社区数据的 USDT 流通量。每个季度按成交额选 10 个币，2020-04 到 2026-10，训练段到 2023 年底。每边成本 0.10%，资金费照算。
- 周度组合和**随手选币**比；事件类和**随手进场**比。
- 52 周高点最接近（超出随手选币 t 2.47），但训练段不显著、和普通动量有不少重合；去掉大盘以后的动量、反转都没有；USDT 增发多发生在牛市，增发后的涨幅和随手进场差不多；现货带动和合约带动的大涨之后没有区别。
- 这 5 条共用一个仓库 [resid_mom_usdt_failureprove](repos/resid_mom_usdt_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/resid_mom_usdt_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 99 · 52 周高点

“离 52 周高点越近越强”（George 和 Hwang，2004）。规则：每周按收盘价 ÷ 365 天最高价，做多最高的 3 个币、做空最低的 3 个。（[档案](repos/resid_mom_usdt_failureprove/reports/99_X1_52w_high_weekly.md)）

- **扣成本后年化 +22.4%（t 1.86）。** 夏普 0.69，累计最大回撤 −54%（按天相加）；343 周（有 6 个以上分数的 329 周），平均每次调仓换手 0.39，资金费每年 −3.2%（负数是收到）。
- **主要来自做空那边，和普通动量有不少重合（登记之外）。** 多头一边（相对当周 10 个币的等权平均，不扣成本）年化 +10.1%（t 0.66），空头一边 +18.5%（t 1.43）；分数和过去 28 天涨幅的排名相关 0.43、和 90 天的 0.49（合集第 14–16 条的横截面动量都失败了）。每周超出随手选币的平均 +0.59%、中位数 +0.59%，不是靠少数几周；组合每年还收到 3.2% 的资金费（做空的 3 个币资金费平均年化 10.7%，做多的 5.5%）。2022 年 −17.8%。
- **和随手选币比：** 20 个随机组合年化 −8.3%（不扣手续费 −1.2%），超出 +30.8%（t 2.47）；不扣手续费，超出 +25.5%（t 2.05）。
- **训练段年化 +11.9%（t 0.74），验证段 +36.3%（t 2.04）；超出随手选币 训练段 +19.9%，验证段 +45.0%。**
- **邻近变体：** 用过去 180 天的最高价 +23.7%（t 1.85），用上线以来的最高价 +16.7%（t 1.42），多空各 2 个 +19.4%（t 1.33），每两周调一次仓 +20.5%（t 1.83）；压力测试 成本翻倍 +20.5%（t 1.70），晚一天调仓 +25.5%（t 2.19）。

```bash
git clone repos/resid_mom_usdt_failureprove/
cd resid_mom_usdt_failureprove
py verify.py X1
```

### 100 · 残差动量（去掉大盘）

“去掉大盘以后的动量更稳”（Blitz、Huij 和 Martens，2011）。规则：每周按最近 28 天的残差之和 ÷ 残差的标准差（对币池等权平均回归，90 天），做多最高的 3 个、做空最低的 3 个。（[档案](repos/resid_mom_usdt_failureprove/reports/100_X2_residual_momentum_weekly.md)）

- **扣成本后年化 +1.5%（t 0.12）。** 夏普 0.05，累计最大回撤 −78%（按天相加）；343 周（有 6 个以上分数的 343 周），平均每次调仓换手 0.82，资金费每年 −0.8%（负数是收到）。
- **多头、空头两边都不显著（登记之外）。** 多头一边（相对当周 10 个币的等权平均，不扣成本）年化 +11.4%（t 0.80），空头一边 +8.0%（t 0.52）。
- **和随手选币比：** 20 个随机组合年化 −6.5%（不扣手续费 +1.0%），超出 +8.0%（t 0.66）；不扣手续费，超出 +4.8%（t 0.39）。
- **训练段年化 +5.2%（t 0.28），验证段 −3.4%（t −0.22）；超出随手选币 训练段 +13.5%，验证段 +0.8%。**
- **邻近变体：** 残差之和用最近 56 天 +8.0%（t 0.68），用最近 14 天 +7.9%（t 0.63），回归用过去 180 天 +10.9%（t 0.88），多空各 2 个 −15.4%（t −0.99）；压力测试 成本翻倍 −2.8%（t −0.23），晚一天调仓 +7.0%（t 0.58）。

```bash
git clone repos/resid_mom_usdt_failureprove/
cd resid_mom_usdt_failureprove
py verify.py X2
```

### 101 · 残差短期反转（去掉大盘）

“去掉大盘以后，上一周跌得最多的反弹”。规则：残差同 X2，按最近 7 天的残差之和（取负号）排名，做多上一周相对大盘跌得最多的 3 个、做空涨得最多的 3 个。（[档案](repos/resid_mom_usdt_failureprove/reports/101_X3_residual_reversal_weekly.md)）

- **扣成本后年化 −15.6%（t −1.26）。** 夏普 −0.49，累计最大回撤 −127%（按天相加）；343 周（有 6 个以上分数的 343 周），平均每次调仓换手 1.42，资金费每年 −0.4%（负数是收到）。
- **方向反了：上一周相对大盘跌得多的，下一周继续偏弱；但反过来做也付不起成本。** 扣成本前年化 −8.2%，每次调仓换手 1.42，一年的手续费大约 7.4%。
- **和随手选币比：** 20 个随机组合年化 −4.2%（不扣手续费 +3.3%），超出 −11.3%（t −0.91）；不扣手续费，超出 −11.5%（t −0.92）。
- **训练段年化 −30.6%（t −1.81），验证段 +4.3%（t 0.24）；超出随手选币 训练段 −28.8%，验证段 +11.7%。**
- **邻近变体：** 残差之和用最近 3 天 −8.2%（t −0.69），用最近 14 天 −18.5%（t −1.48），回归用过去 180 天 −19.3%（t −1.62），多空各 2 个 −25.1%（t −1.64）；压力测试 成本翻倍 −23.0%（t −1.86），晚一天调仓 −24.3%（t −2.06）。

```bash
git clone repos/resid_mom_usdt_failureprove/
cd resid_mom_usdt_failureprove
py verify.py X3
```

### 102 · USDT 增发后做多 BTC

“Tether 一印钱，BTC 就涨”。规则：USDT 的流通量前一天比再前一天多 0.5% 以上，当天收盘做多 BTC 永续合约，拿 7 天。（[档案](repos/resid_mom_usdt_failureprove/reports/102_E1_usdt_mint_long_btc.md)）

- **扣成本后每笔 +1.79%（t 2.39）。** 122 笔（每年约 20 笔），胜率 59%，平均赚 6.63%、亏 5.16%；不扣成本每笔 +1.99%，成本 0.20%。
- **增发多发生在牛市，只是赶上了 BTC 在涨。** 2020-04 到 2026-05 之间任意一天买 BTC 拿 7 天平均 +1.07%；增发后的 7 天（扣成本前）+1.99%，前后 30 天随手进场 +1.37%。122 笔里 2020、2021 年有 49 笔。按增发幅度分（登记之外）：0.5%–1% 的 46 笔超出 +1.08%，1%–2% 的 57 笔超出 +0.23%，2% 以上的 19 笔超出 +0.69%，增发越多不是涨得越多。
- **和随手进场比：** 随手进场平均 +1.37%，真实的 +1.99%，超出 +0.62%（t 0.87）；训练段超出 +0.53%，验证段 +0.76%。
- **训练段每笔 +2.28%（t 2.07，73 笔），验证段 +1.07%（t 1.22，49 笔）。**
- **邻近变体：** 门槛 0.2% 126 笔 +1.72%（t 2.36），门槛 1% 84 笔 +1.43%（t 1.54），拿 3 天 175 笔 +0.88%（t 2.22），拿 14 天 87 笔 +2.61%（t 2.10）；压力测试 成本翻倍 +1.59%（t 2.13），晚一天进场 +1.67%（t 2.24）。

```bash
git clone repos/resid_mom_usdt_failureprove/
cd resid_mom_usdt_failureprove
py verify.py E1
```

### 103 · 现货带动还是合约带动的大涨

“现货带动的上涨更持久，合约拉的盘会跌回去”。规则：一天涨 5% 以上，现货成交额占比高于前 30 天的平均就做多、低于平均就做空，拿 3 天。（[档案](repos/resid_mom_usdt_failureprove/reports/103_E2_spot_vs_perp_led_pumps.md)）

- **扣成本后每笔 +0.03%（t 0.11）。** 1,811 笔（每年约 275 笔），胜率 50%，平均赚 7.49%、亏 7.51%；不扣成本每笔 +0.23%，成本 0.20%。
- **两种大涨之后价格都还在小幅上涨，合约拉的盘没有跌回去。** 现货带动的做多 966 笔每笔 +0.66%（超出随手进场 +0.21%），合约带动的做空 845 笔 −0.68%（超出 −0.20%）。（登记之外）不分现货、合约一律做多拿 3 天，1,811 笔每笔 +0.48%（t 1.07），超出随手进场 +0.23%（t 0.53）；按“当天现货占比 − 前 30 天平均”分 5 组，做多拿 3 天（扣成本前）分别是 −0.05%、+0.91%、+0.87%、+1.07%、+0.60%，没有单调的关系。
- **和随手进场比：** 随手进场平均 +0.21%，真实的 +0.23%，超出 +0.02%（t 0.07）；训练段超出 −0.07%，验证段 +0.16%。
- **训练段每笔 −0.01%（t −0.02，1,112 笔），验证段 +0.10%（t 0.22，699 笔）。**
- **邻近变体：** 门槛 8% 938 笔 −0.26%（t −0.53），门槛 10% 630 笔 −0.56%（t −0.91），拿 1 天 2,267 笔 −0.32%（t −2.02），拿 7 天 1,328 笔 +0.12%（t 0.23）；压力测试 成本翻倍 −0.17%（t −0.57），晚一天进场 +0.12%（t 0.45）。

```bash
git clone repos/resid_mom_usdt_failureprove/
cd resid_mom_usdt_failureprove
py verify.py E2
```

### 104–109 · 第十八轮事先登记的研究：广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前（共用一个仓库）

广度推力后做多 BTC、订单簿极端失衡跟着做、资金费高时结算前做空（事件类），美国 M2、订单簿买盘厚、春节前空仓（BTC 择时）。规则和通过标准同样是事先登记的（[事先登记_第十八轮.md](repos/m2_orderbook_cny_failureprove/事先登记_第十八轮.md)）。**登记 6 个，6 个失败**。

- 累计 104 个候选，门槛是 t ≥ 3.5。币安的合约日线、1 小时 K 线、资金费、BTC 现货日线、BTCUSDT 和 ETHUSDT 的订单簿深度（Binance Vision）；美联储理事会 H.6 的 M2；Coin Metrics 社区数据的 BTC 价格。每边成本 0.10%，资金费照算。
- 事件类和**随手进场**比；BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**（和第九、十六轮相同）。
- 订单簿的买卖失衡对第二天的涨跌没有预测力；资金费高时结算前没有抛压，结算开始的那 1 小时反而在涨；美国 M2 的规则错过了 2023 年的上涨；春节前 14 天 BTC 14 年里涨了 9 年。
- 这 6 条共用一个仓库 [m2_orderbook_cny_failureprove](repos/m2_orderbook_cny_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/m2_orderbook_cny_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 104 · 广度推力后做多 BTC

“广度推力之后有一段上涨”（Zweig）。规则：币池 10 个币的上涨家数比例，10 天指数平均在 10 天之内从 40% 以下升到 61.5% 以上，做多 BTC 30 天。（[档案](repos/m2_orderbook_cny_failureprove/reports/104_B1_breadth_thrust_long_btc.md)）

- **扣成本后每笔 +2.04%（t 0.63）。** 36 笔（每年约 5 笔），胜率 53%，平均赚 16.18%、亏 13.75%；不扣成本每笔 +2.24%，成本 0.20%。
- **信号之后 30 天平均是涨的，但随手挑一天买涨得更多。** 每笔中位数 +1.28%；广度的比例只能是 0、0.1、…、1（币池只有 10 个币），指数平均在 40% 和 61.5% 之间来回很常见，6 年半有 36 次“推力”，不像股票里那样罕见。
- **和随手进场比：** 随手进场平均 +3.08%，真实的 +2.24%，超出 −0.84%（t −0.32）；训练段超出 +0.46%，验证段 −2.88%。
- **训练段每笔 +4.26%（t 0.85，22 笔），验证段 −1.45%（t −0.53，14 笔）。**
- **邻近变体：** 拿 10 天 45 笔 +1.18%（t 0.90），拿 60 天 25 笔 +8.44%（t 1.40），门槛 0.45 / 0.60 54 笔 +3.36%（t 1.24），15 天之内 42 笔 +2.71%（t 0.87）；压力测试 成本翻倍 +1.84%（t 0.57），晚一天进场 +1.20%（t 0.40）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py B1
```

### 105 · 美国 M2 增长时持有 BTC（滞后 70 天）

“BTC 跟着 M2 走，滞后 10 周”。规则：美国 M2（滞后 70 天）比 3 个月前高就持有 BTC，否则空仓。（[档案](repos/m2_orderbook_cny_failureprove/reports/105_M4_us_m2_lag_timing.md)）

- **择时超额 −2.9%（年化，t −0.64）。** 满仓 89% 的时间，进出 5 次；一块钱变成 2,559，一直持有是 5,656；夏普 1.16 对 1.23，最大回撤 −85% 对 −85%。
- **规则只空过两段仓，正好错过 2023 年的上涨（登记之外）。** 进出：2022-08-09 卖（23,186 美元）；2023-10-09 买（27,591 美元）；2023-11-09 卖（36,675 美元）；2024-03-10 买（68,882 美元）。2023 年规则 +33%、一直持有 +155%；2024 年 +35%、+121%。M2 的 3 个月增长 2012 年以后只有 2022-05 到 2023-11（2023-07 除外）是负的。
- **训练段 +0.2%（t 1.00），验证段 −6.9%（t −0.76）；平移检验 p = 0.60（4,532 种平移）。** 持有的日子 BTC 年化 +97.7%（波动 79%），空仓的日子 +64.4%（波动 49%）。
- **邻近变体：** 滞后 30 天 −2.9%（t −0.64），滞后 100 天 −4.8%（t −1.04），和 6 个月前比 −8.4%（t −2.00），和 1 个月前比 −6.6%（t −1.53）；压力测试 成本翻倍 −3.0%（t −0.65），数据再晚一天 −2.9%（t −0.62）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py M4
```

### 106 · 订单簿买盘厚时持有 BTC

“买盘墙在下面，价格要涨”。规则：BTCUSDT 永续订单簿 1% 以内的买单金额多于卖单，第二天持有 BTC，否则空仓。（[档案](repos/m2_orderbook_cny_failureprove/reports/106_OB1_orderbook_bid_heavy_timing.md)）

- **择时超额 −12.5%（年化，t −1.13）。** 满仓 61% 的时间，进出 590 次；一块钱变成 1.65，一直持有是 4.69；夏普 0.54 对 1.10，最大回撤 −46% 对 −53%。
- **失衡对第二天的涨跌没有预测力，换仓又太多（登记之外）。** 当天 1% 以内的失衡和第二天 BTC 涨跌的排名相关 0.012（t 0.43），2% 以内 -0.001，5% 以内 0.029（t 1.09）；不扣成本的择时超额 +2.8%（t 0.25），进出 590 次，一年的成本大约 15%。
- **训练段 −21.0%（t −1.25），验证段 −1.8%（t −0.13）；平移检验 p = 0.40（1,041 种平移）。** 持有的日子 BTC 年化 +57.7%（波动 47%），空仓的日子 +40.3%（波动 45%）。
- **邻近变体：** 用 2% 以内 −16.1%（t −1.39），用 5% 以内 +6.7%（t 0.67），高于前 30 天的中位数 −11.4%（t −0.94），最近 3 天的平均 +0.2%（t 0.02）；压力测试 成本翻倍 −27.8%（t −2.55），数据再晚一天 −6.3%（t −0.63）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py OB1
```

### 107 · 订单簿极端失衡跟着做

“订单簿极端失衡跟着做”。规则：BTC、ETH 的买卖失衡偏离前 30 天 ±2 个标准差，跟着失衡的方向做 3 天。（[档案](repos/m2_orderbook_cny_failureprove/reports/107_OB2_orderbook_extreme_imbalance.md)）

- **扣成本后每笔 +0.15%（t 0.38）。** 154 笔（每年约 40 笔），胜率 53%，平均赚 3.29%、亏 3.34%；不扣成本每笔 +0.35%，成本 0.20%。
- **做多、做空都只比随手进场好一点点。** 做多 69 笔每笔 +0.81%（超出随手进场 +0.25%），做空 85 笔 −0.39%（超出 +0.21%）。
- **和随手进场比：** 随手进场平均 +0.12%，真实的 +0.35%，超出 +0.23%（t 0.54）；训练段超出 −0.10%，验证段 +0.62%。
- **训练段每笔 −0.20%（t −0.36，83 笔），验证段 +0.55%（t 0.98，71 笔）。**
- **邻近变体：** 门槛 1.5 个标准差 264 笔 +0.06%（t 0.20），门槛 3 个标准差 33 笔 −0.80%（t −0.70），拿 1 天 192 笔 −0.19%（t −0.91），拿 7 天 119 笔 +0.77%（t 1.04）；压力测试 成本翻倍 −0.05%（t −0.14），晚一天进场 +0.02%（t 0.04）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py OB2
```

### 108 · 资金费高时结算前做空

“资金费高时，结算前多头平仓、价格下跌”。规则：上一次费率 ≥ 0.05%，结算前 1 小时做空、结算后 1 小时平仓。（[档案](repos/m2_orderbook_cny_failureprove/reports/108_FS1_short_before_funding.md)）

- **扣成本后每笔 −0.30%（t −3.17）。** 4,170 笔（每年约 633 笔），胜率 45%，平均赚 1.39%、亏 1.69%；不扣成本每笔 −0.10%，成本 0.20%。
- **结算前没有抛压，结算开始的那 1 小时反而在涨（登记之外）。** 上一次费率 ≥ 0.05% 的结算，前后每一根 1 小时 K 线的平均涨跌：结算前 3 小时那根 +0.079%（t 3.21），前 1 小时 +0.035%（t 1.43），结算开始的那 1 小时 +0.159%（t 5.83；但同一时刻常有好几个币一起结算，按结算时刻先平均（872 个时刻）只剩 +0.098%、t 1.90），之后 +0.030%、−0.057%；同样的币、同样的日子里所有小时平均 +0.026%。做空 2 小时每笔价格上亏 0.197%，收到的资金费平均只有 0.092%。
- **和随手进场比：** 随手进场平均 −0.06%，真实的 −0.20%，超出 −0.13%（t −1.70）；训练段超出 −0.12%，验证段 −0.21%。（只比价格的涨跌）
- **训练段每笔 −0.29%（t −2.87，3,743 笔），验证段 −0.40%（t −1.56，427 笔）。**
- **邻近变体：** 门槛 0.03% 6,778 笔 −0.28%（t −3.86），门槛 0.1% 1,479 笔 −0.30%（t −1.69），只拿 1 根（结算那一刻平仓） 4,170 笔 −0.24%（t −3.74），提前 2 小时进场 4,170 笔 −0.30%（t −2.69）；压力测试 成本翻倍 −0.50%（t −4.06），晚一根进场 −0.39%（t −3.96）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py FS1
```

### 109 · 春节前两周空仓（BTC）

“春节前砸盘”。规则：每年春节前 14 天空仓，其余时间持有 BTC。（[档案](repos/m2_orderbook_cny_failureprove/reports/109_CNY_flat_before_chinese_new_year.md)）

- **择时超额 −5.4%（年化，t −1.31）。** 满仓 96% 的时间，进出 29 次；一块钱变成 1,937，一直持有是 5,656；夏普 1.14 对 1.23，最大回撤 −86% 对 −85%。
- **春节前多数年份在涨（登记之外）。** 14 年里春节前 14 天 BTC 涨了 9 年、跌了 5 年，平均 +9.1%，中位数 +4.4%：2013 年 +35.2%、2014 年 −2.0%、2015 年 +4.1%、2016 年 −7.0%、2017 年 +11.3%、2018 年 +11.8%、2019 年 −3.5%、2020 年 +3.6%、2021 年 +42.9%、2022 年 −8.9%、2023 年 +34.6%、2024 年 +12.7%、2025 年 +4.7%、2026 年 −12.7%。
- **训练段 −3.2%（t −0.64），验证段 −7.8%（t −1.20）；平移检验 p = 0.88（3,066 种平移）。** 持有的日子 BTC 年化 +88.6%（波动 76%），空仓的日子 +222.6%（波动 76%）。
- **邻近变体：** 春节前 7 天 −5.2%（t −2.06），春节前 21 天 −3.4%（t −0.65），春节前 28 天 +2.2%（t 0.36），一直空仓到正月初七 −9.4%（t −1.97）；压力测试 成本翻倍 −5.6%（t −1.37），区间晚一天 −6.4%（t −1.63）。

```bash
git clone repos/m2_orderbook_cny_failureprove/
cd m2_orderbook_cny_failureprove
py verify.py CNY
```

### 110–113 · 第十九轮事先登记的研究：美联储净流动性、链上手续费、USDT 市占率、稳定币供给比率（共用一个仓库）

美联储净流动性、USDT 市占率、稳定币供给比率（BTC 择时），链上手续费创一年新高就做空（事件类）。规则和通过标准同样是事先登记的（[事先登记_第十九轮.md](repos/fed_fees_stables_failureprove/事先登记_第十九轮.md)）。**登记 4 个，4 个失败**。

- 累计 108 个候选，Bonferroni 校正 3.501，门槛从这一轮起是 t ≥ 3.6。美联储理事会 H.4.1；Coin Metrics 社区数据（手续费、市值、BTC 价格，到 2026-05-23）；币安 BTCUSDT、ETHUSDT 永续合约（Binance Vision）。每次进出 0.10%。
- BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**；事件类和**随手进场**比。
- 净流动性的规则不显著、换个算法就变负；USDT 市占率其实是 BTC 的均线；稳定币供给比率低的时候买反而跑输；手续费创新高之后做空只有 17 笔，还是亏的。
- 这 4 条共用一个仓库 [fed_fees_stables_failureprove](repos/fed_fees_stables_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/fed_fees_stables_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 110 · 美联储净流动性增加时持有 BTC

“BTC 跟着美联储净流动性走”。规则：净流动性（总资产 − 财政部一般账户 − 逆回购）比 4 周前多就持有 BTC，否则空仓。（[档案](repos/fed_fees_stables_failureprove/reports/110_NL1_fed_net_liquidity_timing.md)）

- **择时超额 +12.7%（年化，t 1.21）。** 满仓 56% 的时间，进出 173 次；一块钱变成 1,462，一直持有是 5,656；夏普 1.20 对 1.23，最大回撤 −82% 对 −85%。
- **不显著，换个算法就变负。** 变体“和 1 周前比”−12.0%、“只看总资产”−0.7%。分年度看，BTC 下跌的年份（2014、2018、2022、2025、2026）规则都少亏，BTC 翻倍以上的年份（2013、2016、2017、2020、2023、2024）规则都少赚很多。
- **训练段 +10.5%（t 0.65），验证段 +14.8%（t 1.19）；平移检验 p = 0.12（4,532 种平移）。** 持有的日子 BTC 年化 +134.4%（波动 82%），空仓的日子 +43.0%（波动 68%）。
- **邻近变体：** 和 1 周前比 −12.0%（t −1.16），和 13 周前比 +10.8%（t 1.02），高于最近 13 周的平均 +12.3%（t 1.17），只看总资产 −0.7%（t −0.07）；压力测试 成本翻倍 +11.4%（t 1.09），数据再晚一天 +12.3%（t 1.17）。

```bash
git clone repos/fed_fees_stables_failureprove/
cd fed_fees_stables_failureprove
py verify.py NL1
```

### 111 · 链上手续费创一年新高就做空

“链上手续费暴涨就是见顶”。规则：BTC 或 ETH 的手续费（7 天平均，美元）创一年新高，做空这个币 30 天。（[档案](repos/fed_fees_stables_failureprove/reports/111_FE_fee_spike_short.md)）

- **扣成本后每笔 −2.30%（t −0.55）。** 17 笔（每年约 3 笔），胜率 53%，平均赚 11.19%、亏 17.47%；不扣成本每笔 −2.10%，成本 0.20%。
- **分币种看（登记之外）：比在前后的日子里随便哪天做空亏得少，但还是亏。** BTC 9 笔每笔 −3.12%（随手进场 −11.48%），ETH 8 笔每笔 −1.38%（随手进场 −17.09%）：手续费创新高之后的 30 天，价格平均还在涨，只是比前后的日子涨得少。只有 17 笔，验证段 2 笔。
- **和随手进场比：** 随手进场平均 −14.12%，真实的 −2.10%，超出 +12.02%（t 2.16）；训练段超出 +11.77%，验证段 +13.91%。
- **训练段每笔 −3.42%（t −0.74，15 笔），验证段 +6.08%（t 0.77，2 笔）。**
- **邻近变体：** 拿 10 天 24 笔 −0.81%（t −0.28），拿 60 天 13 笔 −9.00%（t −0.86），30 天的平均手续费 20 笔 −7.74%（t −1.42），创 90 天新高 40 笔 −4.19%（t −1.24）；压力测试 成本翻倍 −2.50%（t −0.60），晚一天进场 −4.52%（t −0.97）。

```bash
git clone repos/fed_fees_stables_failureprove/
cd fed_fees_stables_failureprove
py verify.py FE
```

### 112 · USDT 市占率低于 50 天平均时持有 BTC

“USDT 市占率上升是避险”。规则：USDT 市占率低于 50 天平均就持有 BTC，否则空仓。（[档案](repos/fed_fees_stables_failureprove/reports/112_UD1_usdt_dominance_timing.md)）

- **择时超额 +19.1%（年化，t 1.66）。** 满仓 46% 的时间，进出 172 次；一块钱变成 14.76，一直持有是 19.67；夏普 1.11 对 0.98，最大回撤 −60% 对 −77%。
- **其实是 BTC 的均线（登记之外）。** 和“BTC 高于 50 天均线就持有”在 86% 的日子里仓位相同；同样的日子、同样的成本，BTC 50 天均线规则的择时超额是 +28.9%（t 2.46）。USDT 的市值变化慢，市占率的涨跌主要来自分母（全部资产的市值），也就是行情本身。
- **训练段 +31.4%（t 1.71），验证段 +4.2%（t 0.34）；平移检验 p = 0.03（2,291 种平移）。** 持有的日子 BTC 年化 +104.2%（波动 60%），空仓的日子 +23.5%（波动 63%）。
- **邻近变体：** 20 天平均 +9.3%（t 0.84），100 天平均 +7.9%（t 0.73），200 天平均 −5.8%（t −0.54），USDT 加 USDC +19.1%（t 1.67）；压力测试 成本翻倍 +16.7%（t 1.44），数据再晚一天 +12.4%（t 1.07）。

```bash
git clone repos/fed_fees_stables_failureprove/
cd fed_fees_stables_failureprove
py verify.py UD1
```

### 113 · 稳定币供给比率低时持有 BTC

“稳定币供给比率低就是弹药多”。规则：BTC 市值 ÷（USDT + USDC 市值）低于 200 天平均就持有 BTC，否则空仓。（[档案](repos/fed_fees_stables_failureprove/reports/113_SSR1_stablecoin_supply_ratio_timing.md)）

- **择时超额 −12.7%（年化，t −1.13）。** 满仓 58% 的时间，进出 45 次；一块钱变成 1.51，一直持有是 7.27；夏普 0.37 对 0.79，最大回撤 −69% 对 −77%。
- **比率低的时候买，反而跑输。** 2022 年熊市全程满仓（规则 −64%）；2023、2024 年的上涨里大部分时间空仓（满仓 17%、25% 的时间），一直持有 +155%、+121%，规则只有 +53%、+21%。
- **训练段 −11.9%（t −0.67），验证段 −4.0%（t −0.34）；平移检验 p = 0.85（2,141 种平移）。** 持有的日子 BTC 年化 +32.4%（波动 64%），空仓的日子 +68.1%（波动 55%）。
- **邻近变体：** 50 天平均 −16.4%（t −1.44），100 天平均 −18.6%（t −1.69），365 天平均 −11.2%（t −1.02），只用 USDT −13.0%（t −1.18）；压力测试 成本翻倍 −13.4%（t −1.19），数据再晚一天 −11.2%（t −0.98）。

```bash
git clone repos/fed_fees_stables_failureprove/
cd fed_fees_stables_failureprove
py verify.py SSR1
```

### 114–117 · 第二十轮事先登记的研究：持仓量骤降、月相、周一效应、月初效应（共用一个仓库）

持仓量骤降后做多（事件类），新月前后、只在周一、月末到月初持有 BTC（日历规则）。规则和通过标准同样是事先登记的（[事先登记_第二十轮.md](repos/oi_moon_calendar_failureprove/事先登记_第二十轮.md)）。**登记 4 个，4 个失败**。

- 累计 112 个候选，Bonferroni 校正 3.511，门槛 t ≥ 3.6。币安 BTCUSDT、ETHUSDT 永续合约的持仓量和日线（Binance Vision）；Coin Metrics 社区数据的 BTC、ETH 每日价格（到 2026-05-23）；新月、满月自己算。每边 0.10%。
- 日历规则看**择时超额**和**周期内的随机相位检验**（以前的平移检验对按周期重复的规则不适用）；事件类和**随手进场**比。
- 持仓量骤降之后的一周和随手挑的一周差不多；新月前后和满月前后没有差别；周一不扣成本还涨得多，但一周进出两次付不起成本；月初效应 2020 年以后没有了。
- 这 4 条共用一个仓库 [oi_moon_calendar_failureprove](repos/oi_moon_calendar_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/oi_moon_calendar_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。
- 说明（登记之后才发现）：116（DOW1）、117（TOM1）和第三轮（第 30 条）登记的日历类规则部分重复。第三轮的 467 条里已经有“只在星期一持有”和“只在月末 2 天和月初 3 天持有”，在 30 个币、ETH、BTC 上都测过，结论也是没有择时能力。这一轮的登记里说周内、月初效应“都还没有测过”是错的；判定不变。详见仓库 [FAILURE_REPORT.md](repos/oi_moon_calendar_failureprove/FAILURE_REPORT.md) 的“已知缺陷”。

### 114 · 持仓量骤降后做多 BTC、ETH

“持仓量骤降之后是买点”。规则：BTC 或 ETH 的持仓量一天跌 8% 以上、价格也跌，收盘做多 7 天。（[档案](repos/oi_moon_calendar_failureprove/reports/114_OI1_oi_flush_long.md)）

- **扣成本后每笔 +1.18%（t 1.08）。** 64 笔（每年约 10 笔），胜率 62%，平均赚 5.65%、亏 6.26%；不扣成本每笔 +1.38%，成本 0.20%。
- **分币种看（登记之外）：BTC 和随手进场一样。** BTC 38 笔每笔扣成本后 +1.35%，不扣成本只比随手进场多 +0.15%；ETH 26 笔每笔 +0.95%，多 +0.70%。2025、2026 年（5、6 笔）每笔平均 −3.97%、−4.75%。
- **和随手进场比：** 随手进场平均 +1.01%，真实的 +1.38%，超出 +0.37%（t 0.34）；训练段超出 +0.46%，验证段 +0.21%。
- **训练段每笔 +1.58%（t 1.21，43 笔），验证段 +0.37%（t 0.19，21 笔）。**
- **邻近变体：** 门槛 5% 139 笔 +1.09%（t 1.38），门槛 12% 26 笔 +1.64%（t 0.92），拿 3 天 70 笔 +2.31%（t 2.72），拿 14 天 55 笔 +1.16%（t 0.76）；压力测试 成本翻倍 +0.98%（t 0.90），晚一天进场 +0.21%（t 0.24）。

```bash
git clone repos/oi_moon_calendar_failureprove/
cd oi_moon_calendar_failureprove
py verify.py OI1
```

### 115 · 新月前后持有 BTC

“新月前后涨得多”（Yuan、Zheng、Zhu 2006 的月相效应）。规则：新月前后 15 天持有 BTC，其余的日子空仓。（[档案](repos/oi_moon_calendar_failureprove/reports/115_MOON1_lunar_new_moon_timing.md)）

- **择时超额 −1.1%（年化，t −0.10）。** 满仓 51% 的时间，进出 332 次；一块钱变成 84，一直持有是 5,656；夏普 0.88 对 1.23，最大回撤 −74% 对 −85%。
- **新月前后和满月前后没有差别。** 14 年里新月那一半涨得多的正好 7 年；不扣成本的择时超额也只有 +1.4%（t 0.13）。
- **训练段 −8.6%（t −0.48），验证段 +6.7%（t 0.56）；随机相位检验 p = 0.43（1,999 次）。** 持有的日子 BTC 年化 +100.7%（波动 78%），空仓的日子 +87.0%（波动 75%）。
- **邻近变体：** 新月前后 3 天 −11.1%（t −1.12），只在满月前后 3 天空仓 +1.0%（t 0.11），新月到之后 14 天 −3.7%（t −0.30），ETH +2.7%（t 0.18）；压力测试 成本翻倍 −3.6%（t −0.32），换成币安 BTCUSDT 永续合约的价格 +8.2%（t 0.73）。

```bash
git clone repos/oi_moon_calendar_failureprove/
cd oi_moon_calendar_failureprove
py verify.py MOON1
```

### 116 · 只在周一持有 BTC

“BTC 周一涨得多”（Caporale、Plastun 2019）。规则：只在周一持有 BTC。（[档案](repos/oi_moon_calendar_failureprove/reports/116_DOW1_monday_effect_timing.md)）

- **择时超额 +6.2%（年化，t 0.89）。** 满仓 14% 的时间，进出 1,396 次；一块钱变成 9.68，一直持有是 5,656；夏普 0.70 对 1.23，最大回撤 −49% 对 −85%。
- **不扣成本还在，但付不起一周两次进出（分段是登记之外的）。** 不扣成本的择时超额 +16.6%（t 2.39），训练段 +21.2%（t 2.09），验证段 +11.7%（t 1.25）；13 年多进出 1,396 次，成本一年约 10%。一周七天里不扣成本最差的是周四 −19.6%（t −2.12），是七天里挑出来的，不算线索。
- **训练段 +10.8%（t 1.07），验证段 +1.3%（t 0.14）；随机相位检验 p = 0.01（1,999 次）。** 持有的日子 BTC 年化 +224.3%（波动 81%），空仓的日子 +72.3%（波动 75%）。
- **邻近变体：** 周日和周一 +4.8%（t 0.56），周一和周二 +7.6%（t 0.80），周一到周五 −12.2%（t −1.74），ETH 的周一 −7.2%（t −0.68）；压力测试 成本翻倍 −4.2%（t −0.61），换成币安 BTCUSDT 永续合约的价格 +1.2%（t 0.14）。

```bash
git clone repos/oi_moon_calendar_failureprove/
cd oi_moon_calendar_failureprove
py verify.py DOW1
```

### 117 · 月末到月初持有 BTC

月初效应（Lakonishok、Smidt 1988）。规则：月末最后一天到月初第 3 天持有 BTC。（[档案](repos/oi_moon_calendar_failureprove/reports/117_TOM1_turn_of_month_timing.md)）

- **择时超额 +7.0%（年化，t 1.04）。** 满仓 13% 的时间，进出 322 次；一块钱变成 6.54，一直持有是 5,656；夏普 0.68 对 1.23，最大回撤 −53% 对 −85%。
- **2020 年以前有一点，之后没有了。** 不扣成本 +9.4%（t 1.39）：训练段 +17.9%，验证段 +0.1%；换成币安的价格（2020 年起）−3.5%。
- **训练段 +15.5%（t 1.38），验证段 −2.3%（t −0.34）；随机相位检验 p = 0.10（1,999 次）。** 持有的日子 BTC 年化 +149.1%（波动 69%），空仓的日子 +85.6%（波动 77%）。
- **邻近变体：** 月末最后一天到月初第 2 天 +4.7%（t 0.79），月末最后两天到月初第 3 天 +9.4%（t 1.35），月初第 1 到第 5 天 +5.0%（t 0.62），ETH +13.6%（t 1.56）；压力测试 成本翻倍 +4.6%（t 0.68），换成币安 BTCUSDT 永续合约的价格 −3.5%（t −0.51）。

```bash
git clone repos/oi_moon_calendar_failureprove/
cd oi_moon_calendar_failureprove
py verify.py TOM1
```

### 118–119 · 第二十一轮事先登记的研究：技术指标规则大全第二批（共用一个仓库）

第三轮（第 30 条）测过 21 类、467 条指标规则；这一轮把它没有的 40 种常见指标（均线的变种（Hull、DEMA、TEMA、ZLEMA、VWMA、ALMA、McGinley、KAMA）；趋势状态（抛物线 SAR、Aroon、Vortex、TRIX、线性回归、吊灯止损、平均 K 线、鳄鱼线、Elder 脉冲、UT Bot、SSL 通道、分形）；摆动类（威廉 %R、Stoch RSI、终极振荡器、AO、Fisher 变换、Schaff、Coppock、KST、DPO、RSI(2)、Connors RSI、WaveTrend）；成交量类（MFI、CMF、A/D 线、蔡金振荡器、强力指数、EMV、Klinger）；波动和突破（Larry Williams 波动突破、Choppiness））展开成 145 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍。规则清单和通过标准同样是事先登记的（[事先登记_第二十一轮.md](repos/d1_indicator_zoo2_failureprove/事先登记_第二十一轮.md)）。**登记 2 组，2 组失败**。

- 累计 114 个事先登记的检验，Reality Check 的门槛 p < 0.00022。Binance Vision 的 BTCUSDT 现货日线和 48 个永续合约的日线、资金费；单边 0.10%。
- 和第三轮一样：BTC 上趋势类作为一类是正的，超卖买入的规则是负的（BTC 组 −0.81，10 个币那一组 −1.02），单独哪一条都和运气分不出来。
- 这 2 条共用一个仓库 [d1_indicator_zoo2_failureprove](repos/d1_indicator_zoo2_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/d1_indicator_zoo2_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 118 · 技术指标规则大全第二批（145 条，BTC）

这一组只用 BTC：持有时满仓 BTCUSDT 现货，空仓时拿现金。（[档案](repos/d1_indicator_zoo2_failureprove/reports/118_A_btc_indicator_zoo2.md)）

- **最好的一条经不起“试了 145 条”的校正。** 超额 t 最高的是“MFI(28) > 50 持有”，t = 2.93。如果 145 条全都没有择时能力，光靠运气，最大 t 的 95% 分位就有 3.14。Reality Check 的 p = 0.087，离登记的门槛 0.00022 很远。
- **到验证段就没了。** 只看训练段（到 2023-12-31），最好的规则也是“MFI(28) > 50 持有”（训练段 t 3.36），它在验证段的超额是 −1.2%/年，t −0.09。训练段前 10% 的 14 条规则合在一起，验证段超额 +4.6%/年，t 0.43。
- **成本。** 零成本时 p = 0.040（最大 t 3.22）；扣单边 0.10% 后 p = 0.087；成本翻倍后 p = 0.164（最大 t 2.68）。
- **超卖买入的规则是负的（登记之外的分组）。** “指标在低位时买”的 17 条规则（%R < −80、RSI(2) < 10、MFI < 20、Connors RSI < 10 等）t 的中位数 −0.81，超额为正的只占 18%；其余 128 条 t 的中位数 1.37。
- 剩下的线索：趋势类作为一类是正的：均线的变种 7 种、趋势状态 12 种，19 种里 18 种 t 的中位数在 0.5 以上，例外是平均 K 线（两条一正一负，中位数约为 0）；两大类的中位数 1.07、1.39。145 条里 t > 2 的有 29 条（20%）。规则之间高度相关，这个比例不能当成 29 个独立的证据。这和第三轮 BTC 那一组（“待观察”，不在失败档案里）的读法一样：作为一类有一点择时能力，单独哪一条都和运气分不出来。

```bash
git clone repos/d1_indicator_zoo2_failureprove/
cd d1_indicator_zoo2_failureprove
py verify.py
```

### 119 · 技术指标规则大全第二批（145 条，每季度 10 个币）

每个季度第一天按现货成交额选 10 个币（和第十到二十轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。（[档案](repos/d1_indicator_zoo2_failureprove/reports/119_B_alt10_indicator_zoo2.md)）

- **最好的一条经不起“试了 145 条”的校正。** 超额 t 最高的是“CHOP(14) < 38.2 且收盘 > 20 日均线”，t = 2.58。全靠运气时最大 t 的 95% 分位是 3.07；Reality Check 的 p = 0.166，离门槛 0.00022 很远。
- **单独像样的规则几乎没有。** 145 条里 t > 2 的只有 1 条，t 的中位数 0.50，超额为正的占 71%。
- **样本外不够。** 训练段最好的规则就是这条（训练段 t 2.02），验证段超额 +9.5%/年，t 1.61，没到登记的 2。训练段前 10% 的 14 条合在一起，验证段 t 0.41。
- **成本和执行。** 零成本 p = 0.112；成本翻倍 p = 0.242（最大 t 2.40）；晚一天执行 p = 0.451（最大 t 2.09）。
- 剩下的线索：降回撤：一直持有这 10 个币（等权，按价格算）：夏普 0.65、最大回撤 −90%；夏普最高的一条（CHOP(14) < 38.2 且收盘 > 20 日均线）：夏普 1.17、最大回撤 −11%，平均只有 5.5% 的资金在场；145 条里夏普超过持有的占 43%。

```bash
git clone repos/d1_indicator_zoo2_failureprove/
cd d1_indicator_zoo2_failureprove
py verify.py
```

### 120–121 · 第二十二轮事先登记的研究：TradingView 社区热门脚本（共用一个仓库）

TradingView 社区里流传最广、前两批指标大全（第 30 条、第 118–119 条）没有测过的 14 个开源脚本（Squeeze Momentum、Coral Trend、Waddah Attar Explosion（LazyBear），AlphaTrend、OTT、Tillson T3、MavilimW（KivancOzbilgic），HalfTrend（everget），Range Filter（DonovanWall 原作、guikroth 版），Hull Suite（InSilico），Williams Vix Fix（ChrisMoody），Pivot Point SuperTrend（LonesomeTheBlue），QQE，Trend Magic），用默认参数、按原算法重写成 36 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍。规则清单和通过标准同样是事先登记的（[事先登记_第二十二轮.md](repos/tradingview_scripts_failureprove/事先登记_第二十二轮.md)）。**登记 2 组，2 组失败**。

- 累计 116 个事先登记的检验，Reality Check 的门槛 p < 0.000216。数据和第 118–119 条相同（Binance Vision）；单边 0.10%。
- 和前两批一样：BTC 上顺势的脚本作为一类是正的，抄底的 Williams Vix Fix 是负的，单独哪一条都和运气分不出来；10 个币上没有一条 t > 2。
- 这 2 条共用一个仓库 [tradingview_scripts_failureprove](repos/tradingview_scripts_failureprove/)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](repos/tradingview_scripts_failureprove/FAILURE_REPORT.md)。数据许可见仓库的 data/README.md。

### 120 · TradingView 社区热门脚本（36 条，BTC）

这一组只用 BTC：持有时满仓 BTCUSDT 现货，空仓时拿现金。（[档案](repos/tradingview_scripts_failureprove/reports/120_A_btc_tradingview_scripts.md)）

- **最好的一条经不起“试了 36 条”的校正。** 超额 t 最高的是“AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖”，t = 2.59。如果 36 条全都没有择时能力，光靠运气，最大 t 的 95% 分位就有 2.76。Reality Check 的 p = 0.073，离登记的门槛 0.000216 很远。
- **到验证段就没了。** 只看训练段（到 2023-12-31），最好的规则也是这一条（训练段 t 2.74），它在验证段的超额是 +4.1%/年，t 0.31。训练段前 10% 的 4 条规则合在一起，验证段 t 0.30；训练段和验证段的 t 在规则之间的秩相关是 −0.08。
- **成本。** 零成本时 p = 0.049（最大 t 2.77）；扣单边 0.10% 后 p = 0.073；成本翻倍后 p = 0.091（最大 t 2.51）。
- **抄底的规则是负的。** Williams Vix Fix 的“恐慌柱买入”3 条全为负（t 中位数 −0.85）。
- 剩下的线索：顺势的脚本作为一类是正的：AlphaTrend、MavilimW、Hull Suite、Pivot Point SuperTrend、Squeeze Momentum、Coral Trend、Range Filter、Waddah Attar、Trend Magic 这 9 种，t 的中位数在 1.07 到 2.22 之间；QQE 0.44、HalfTrend 0.10、OTT −0.06 基本没有。这和第三、二十一轮的读法一样：作为一类有一点择时能力，单独哪一条都和运气分不出来。

```bash
git clone repos/tradingview_scripts_failureprove/
cd tradingview_scripts_failureprove
py verify.py
```

### 121 · TradingView 社区热门脚本（36 条，每季度 10 个币）

每个季度第一天按现货成交额选 10 个币（和第十到二十一轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。（[档案](repos/tradingview_scripts_failureprove/reports/121_B_alt10_tradingview_scripts.md)）

- **最好的一条经不起“试了 36 条”的校正。** 超额 t 最高的是“QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有”，t = 1.64。全靠运气时最大 t 的 95% 分位是 2.69；Reality Check 的 p = 0.383。
- **没有一条单独像样。** 36 条里 t > 2 的一条都没有，t 的中位数 0.51，超额为正的占 69%。
- **样本外。** 训练段最好的规则是“绿柱高过爆发线和死区时持有”（训练段 t 1.37），验证段超额 −0.7%/年，t −0.05。
- **成本和执行。** 零成本 p = 0.285；成本翻倍 p = 0.493；晚一天执行 p = 0.445。两个基准也扣掉资金费（登记的另外报告项）：最大 t 1.84，p = 0.272。
- 剩下的线索：降回撤：一直持有这 10 个币（等权，按价格算）：夏普 0.65、最大回撤 −90%；夏普最高的一条（QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有）：夏普 0.93、最大回撤 −40%；36 条里夏普超过持有的占 42%。

```bash
git clone repos/tradingview_scripts_failureprove/
cd tradingview_scripts_failureprove
py verify.py
```

### 122 · 第二十三轮事先登记的研究：指标大全换到 4 小时图（631 条，BTC）

**测了什么。**

- 规则：前三批测过的日线指标规则，参数不变、按 K 线根数，原样用到 BTCUSDT 现货的 4 小时 K 线上。很多人在 TradingView 上就是这么用的。
  - 三批分别是：第三轮去掉日历类的 450 条、第二十一轮 145 条、第二十二轮 TradingView 社区热门脚本 36 条；
  - 一共 631 条，74 类。
- 规则清单和通过标准是事先登记的（[事先登记_第二十三轮.md](repos/h4_indicator_zoo_failureprove/事先登记_第二十三轮.md)）。登记里的另一组（ETH）没有放进失败档案。（[档案](repos/h4_indicator_zoo_failureprove/reports/122_A_btc_4h_indicator_zoo.md)）

**结果。**

- 累计 118 个事先登记的检验，Reality Check 的门槛是 p < 0.000212。数据由 Binance Vision 的 1 小时 K 线合成；单边成本 0.10%。
- **最好的一条经不起"试了 631 条"的校正。** t 最高的是"250 根涨幅 > 0% 持有"（大约 42 天的动量），t 3.16。全靠运气时，最大 t 的 95% 分位是 3.50；Reality Check 的 p = 0.125。
- **到验证段就没了。** 训练段最好的也是这一条（训练段 t 3.12），验证段超额 +11.7%/年，t 0.87。训练段前 10% 合在一起，验证段 t 0.54。成本翻倍时 p = 0.333；零成本时 p = 0.025。
- **剩下的线索。** 和日线一样：
  - 顺势的几类作为一类是正的：双均线交叉、OBV 均线、SuperTrend、通道突破；
  - 抄底的几类明显是负的：KD、连跌接多、Connors RSI、RSI(2)；
  - 单独哪一条都和运气分不出来。

```bash
git clone repos/h4_indicator_zoo_failureprove/
cd h4_indicator_zoo_failureprove
py verify.py
```

### 124 · 第二十四轮事先登记的研究：山寨币暴涨之后做空（TradingView 热门见顶脚本）

**起因。** 用户问：PORTALUSDT 2026-11-27 一天涨了两倍多，11-28 凌晨冲到 0.05699 之后，一小时跌掉七成。能不能在 TradingView 里找到抓这种行情的指标？一次行情，事后总能挑出一个"刚好准"的指标，所以这一轮把指标放到同类行情里普遍测。

**测了什么。**

- 信号一共 10 个：
  - TradingView 社区脚本库里收藏最多的 4 个"见顶 / 爆仓反转 / 衰竭"开源脚本：Liquidation Reversal Signals [AlgoAlpha]、%R Trend Exhaustion [upslidedown]、Boom Hunter [veryfid]、Exhaustion Signal [ChartingCycles]；
  - 加上 RSI(14)、SuperTrend(10, 3)、"一涨就空"三个对照。
- 事件：币安 U 本位永续 2020-01 到 2026-10 全部 268 次"24 小时翻倍"，也就是 1 小时收盘价 ≥ 24 小时前的 2 倍。已经下架的合约也算在内。
- 交易：按信号开空，持有 24 或 72 小时，共 20 条规则。算了手续费、资金费，以及 1 倍杠杆下的爆仓。
- 规则清单和通过标准是事先登记的（[事先登记_第二十四轮.md](repos/pump_fade_tradingview_failureprove/事先登记_第二十四轮.md)）。
- PORTAL 11-27 那次只当样板，不计入检验。（[档案](repos/pump_fade_tradingview_failureprove/reports/124_pump_fade_tradingview.md)）

**结果。**

- 累计 119 个事先登记的检验，Reality Check 的门槛是 p < 0.000210。数据来自 Binance Vision；成本是开、平各 0.10%。
- **最好的一条和运气分不出来。** t 最高的是"Boom Hunter 下跌探测，持有 24 小时"：每次暴涨平均 +1.37%，t = 1.08。全靠运气时，最大 t 的 95% 分位是 2.58；Reality Check 的 p = 0.66。20 条里有 15 条平均是亏的，没有一条 t > 2。
- **样本外。** 只用 2025 年及以前的 136 个事件，选出的最好规则是"%R 趋势衰竭，持有 72 小时"。它在 2026 年的 132 个事件上平均 +2.35%，t 0.57。成本翻倍后 p = 0.71。
- **一涨就空最差。** 持有 24 小时平均 −5.6%（t −2.07），268 次里有 34 次 1 倍空单被爆仓。等信号出来再空，每次能少亏 4% 到 7%，但也只是做到不亏不赚。暴涨时资金费常常是负的，空单要付钱，每次吃掉 1% 到 2%。
- **PORTAL 这次。**
  - 看着最准的是 Boom Hunter 见顶点和 Exhaustion 9。两者分别在 11-28 01:00 和 11-27 17:00、都在 0.0386 开空。中途都浮亏 48%，按 04:30 的价格算 +57%。
  - 放到 268 次暴涨里，持有 72 小时，Boom Hunter 见顶点平均 −0.2%，Exhaustion 9 平均 −3.0%。
- 第 122 条是第二十三轮（4 小时 K 线的指标大全）的 BTC 组；第 123 条留给同一轮的另一组，它没有放进失败档案。

```bash
git clone repos/pump_fade_tradingview_failureprove/
cd pump_fade_tradingview_failureprove
py verify.py
```

### 125 · 第二十五轮事先登记的研究：山寨币暴涨之后，持仓量骤降、多空人数比能不能抓到顶

**起因。** 这是第 124 条的续篇，回答"冲顶是不是因为爆仓"。TradingView 上热门的爆仓类脚本，只是按杠杆倍数从前高前低画估算的价位线，没有买卖信号。爆仓真正留下的痕迹是持仓量突然变少。

**测了什么。**

- 数据：币安 Vision 的持仓量、多空人数比、大户持仓多空比（每 5 分钟一次）。
- 信号：
  - 持仓量一小时掉 10% 或 5%；
  - 持仓量从触发后的高点回落 20%；
  - 空头扎堆（多空人数比 < 0.5）；
  - 空头认输（多空人数比从 0.7 以下回到 1 以上）；
  - 大户偏空（大户持仓多空比 < 1）；
  - 加上"一涨就空"对照。
- 事件：第 124 条那批"24 小时翻倍"里有这些数据的 235 次，2022–2026 年。
- 交易：按信号开空，持有 24 或 72 小时，共 14 条规则。成本、资金费、1 倍爆仓和第 124 条相同。
- 规则清单和通过标准是事先登记的（[事先登记_第二十五轮.md](repos/oi_ls_pump_fade_failureprove/事先登记_第二十五轮.md)）。登记里写明了：持仓量一小时掉 10%、多空人数比 0.5 这两个阈值，是看了 PORTAL 那次之后定的。（[档案](repos/oi_ls_pump_fade_failureprove/reports/125_oi_ls_pump_fade.md)）

**结果。**

- 累计 120 个事先登记的检验，Reality Check 的门槛是 p < 0.000208。
- **最好的一条和运气分不出来。** t 最高的是"持仓量从高点回落 20% 再空，持有 24 小时"：每次暴涨平均 +3.0%，t = 1.74。全靠运气时，最大 t 的 95% 分位是 2.43；p = 0.24。成本翻倍后 p = 0.28。
- **样本外反过来了。** 只用 2025 年及以前选出的"持仓量一小时掉 10% 就空"，在 2026 年的 122 个事件上平均 −1.4%，t −0.55。
- **空头扎堆的时候做空最差。** 多空人数比 < 0.5 时开空，持有 24 小时，每笔平均 −16.8%（全样本平均 −6.1%，t −2.82），最容易被继续轧空。
- **等持仓量回落再空，比一涨就空好。** 每次多 9.3%（t 3.31），但扣完成本和资金费，自己还是不显著。

```bash
git clone repos/oi_ls_pump_fade_failureprove/
cd oi_ls_pump_fade_failureprove
py verify.py
```

### 126 · 第二十六轮事先登记的研究：山寨币暴涨之后做空，TradingView 第二批热门脚本

**测了什么。**

- 这是第 124 条的第二批脚本。在 TradingView 社区脚本库搜 pump、divergence、reversal、overbought、volume spike、top 这 6 个词，取第一页收藏 ≥ 4,000、开源、有明确看跌信号的 6 个：
  - Divergence for Many Indicators v4（30.8K）；
  - CM_Laguerre PPO PercentileRank Mkt Tops & Bottoms（15.9K）；
  - Tops/Bottoms（6K）；
  - Reversal Signals [AlgoAlpha]（5.7K）；
  - Reversal（5.6K）；
  - Reversal and Breakout Signals [AlgoAlpha]（4.9K）。
- 用默认参数重写成 9 个做空信号，加上"一涨就空"对照，持有 24 或 72 小时，共 20 条规则。
- 事件、成本、资金费、1 倍爆仓和第 124 条相同（268 次"24 小时翻倍"）。
- 规则清单是事先登记的（[事先登记_第二十六轮.md](repos/tv_reversal_divergence_failureprove/事先登记_第二十六轮.md)）。（[档案](repos/tv_reversal_divergence_failureprove/reports/126_tv_reversal_divergence.md)）

**结果。**

- 累计 121 个事先登记的检验，Reality Check 的门槛是 p < 0.000207。
- **最好的一条和运气分不出来。** t 最高的是"AlgoAlpha 反转，持有 72 小时"：每次暴涨平均 +2.1%，t = 1.03；p = 0.70。20 条里没有一条 t > 2。
- **样本外。** 2025 年及以前选出的"TechnicalLab 反转，持有 72 小时"，2026 年平均 +0.05%，t 0.02。
- **PORTAL 那次（样板，不计入检验）。** 只有 Tops/Bottoms 的红星"抓到了顶"，中途要扛 46% 的浮亏。它在 268 次暴涨里持有 24 小时平均 −0.8%，t −0.33。背离和反转脚本在 PORTAL 上都没出信号：那次一小时内就跌掉了六成。

```bash
git clone repos/tv_reversal_divergence_failureprove/
cd tv_reversal_divergence_failureprove
py verify.py
```

### 127 · 第二十七轮事先登记的研究：山寨币暴涨之后做空，TradingView 第三批热门脚本

**测了什么。**

- 这是第 124、126 条的续篇。用和第 126 条同样的 6 个搜索词，取第一页收藏 2,900 到 4,000、开源、有明确看跌信号的 3 个脚本：
  - [NM] Reversal Candles v01；
  - Top G indicator [BigBeluga]；
  - RSI Overbought/Oversold + Divergence Indicator。
- 没收的：之字形画顶底的 Price Action Top/Bottom。它的顶点要过 17 根才确认，之后还会挪走。
- 交易：4 个信号加"一涨就空"对照，持有 24 或 72 小时，共 10 条规则。事件、成本、资金费、1 倍爆仓和第 124 条相同。
- 规则清单是事先登记的（[事先登记_第二十七轮.md](repos/tv_batch3_pump_fade_failureprove/事先登记_第二十七轮.md)）。（[档案](repos/tv_batch3_pump_fade_failureprove/reports/127_tv_batch3.md)）

**结果。**

- 累计 122 个事先登记的检验，Reality Check 的门槛是 p < 0.000205。
- **最好的一条和运气分不出来。** t 最高的是"反转 K 线，持有 72 小时"：每次暴涨平均 +2.7%，t = 1.33；p = 0.39。训练段选出的也是它，2026 年平均 +3.0%，t 0.96。
- **PORTAL 那次（样板，不计入检验）。** 反转 K 线、Top G 的 Top、RSI 看跌背离都在 11-27 晚上 0.038 到 0.039 给出信号。但中途都要扛 46% 到 48% 的浮亏，放到 268 次暴涨里也都不显著。

```bash
git clone repos/tv_batch3_pump_fade_failureprove/
cd tv_batch3_pump_fade_failureprove
py verify.py
```

### 128 · 第二十八轮事先登记的研究：山寨币暴涨之后做空，TradingView 第四批热门脚本

**测了什么。**

- 这是第 124、126、127 条的续篇。用同样的 6 个搜索词，取第一页收藏 2,000 到 2,900、开源、有明确看跌信号、只用 K 线就能复算的 5 个脚本：
  - Reversal Indicator [StrategicalCharts]；
  - Top Bottom [ceyhun]；
  - Reversal Signals & Trailing Stop [AlgoAlpha]；
  - Reversal Indicator [Fun_Trades]；
  - Golden Ratio Fibonacci Multipliers Top Detector [UO]。
- 没收的 3 个：两个之字形系统（代码 2 万到 3 万多字符，没有复刻），一个要用 1,000 根 K 线的成交量中位数（每个事件只有 720 根历史）。
- 交易：6 个信号加"一涨就空"对照，持有 24 或 72 小时，共 14 条规则。事件、成本、资金费、1 倍爆仓和第 124 条相同。
- 规则清单是事先登记的（[事先登记_第二十八轮.md](repos/tv_batch4_pump_fade_failureprove/事先登记_第二十八轮.md)）。（[档案](repos/tv_batch4_pump_fade_failureprove/reports/128_tv_batch4.md)）

**结果。**

- 累计 123 个事先登记的检验，Reality Check 的门槛是 p < 0.000203。
- **最好的一条和运气分不出来。** t 最高的是"AlgoAlpha 反转，持有 24 小时"：每次暴涨平均 +1.5%，t = 1.33；p = 0.52。训练段选出的也是它，2026 年平均 +0.9%，t 0.58。
- **PORTAL 那次（样板，不计入检验）。** 布林反转 R、Fun_Trades Sell 在 11-27 晚上 0.038 到 0.039 给出信号，中途要扛 46% 到 48% 的浮亏。放到 268 次暴涨里，这两个持有 72 小时平均分别是 -3.0% 和 -1.9%。268 次里最好的两个，在 PORTAL 上都没出信号。

```bash
git clone repos/tv_batch4_pump_fade_failureprove/
cd tv_batch4_pump_fade_failureprove
py verify.py
```

### 129 · 第二十九轮事先登记的研究：山寨币暴涨之后做空，TradingView 第五批热门脚本（换了一组搜索词）

**测了什么。**

- 这是第 124、126–128 条的续篇。第 126–128 条用的是 pump、divergence、reversal、overbought、volume spike、top，第 124 条用的是 pump dump、liquidation、exhaustion、altcoin、short squeeze。这一批换成更直接对着"出货、做空"的 6 个词：dump、short、sell signal、exhaustion、climax、parabolic。（更正：这里原来写成"前四批用的是同一组词"，不对。事先登记文件保持原样。）
- 每个词搜索结果的第一页，收藏 ≥ 2,000 的共 12 个。开源、有明确看跌信号、只用 K 线能复算、之前没测过的 6 个：
  - ENVELOPE RSI - Buy Sell Signals；
  - Parabolic SAR + EMA 200 + MACD Signals；
  - buy/sell signals with Support/Resistance (InvestYourAsset)；
  - Multi-Indicator Signals with Selectable Options by DiGet；
  - Parabolic SAR Deviation [BigBeluga]；
  - LOKEN (v4) BULLISH SMART MONEY。
- 没收的 6 个：两个前面测过，两个代码太大（3.6 万和 13 万字符），一个要交易所的多空持仓数据，一个没有看跌信号。
- 交易：7 个信号加"一涨就空"对照，持有 24 或 72 小时，共 16 条规则。事件、成本、资金费、1 倍爆仓和第 124 条相同。
- 规则清单是事先登记的（[事先登记_第二十九轮.md](repos/tv_batch5_pump_fade_failureprove/事先登记_第二十九轮.md)）。（[档案](repos/tv_batch5_pump_fade_failureprove/reports/129_tv_batch5.md)）

**结果。**

- 累计 124 个事先登记的检验，Reality Check 的门槛是 p < 0.000202。
- **最好的一条和运气分不出来。** t 最高的是"LOKEN Bearish，持有 24 小时"：每次暴涨平均 +1.3%，t = 1.71；p = 0.32。训练段选出的也是它，2026 年平均 +2.0%，t 1.50。
- **五批里最好的一批。** 16 条规则里 75% 的平均为正，前四批是 25% 到 60%。正的这些本质上还是"等它先跌一段再空"，离门槛差三个数量级。
- **PORTAL 那次（样板，不计入检验）。** 只有 LOKEN Sell 在 11-27 18:00、0.039 给出信号，中途要扛 46% 的浮亏。

```bash
git clone repos/tv_batch5_pump_fade_failureprove/
cd tv_batch5_pump_fade_failureprove
py verify.py
```

### 130 · 第三十轮事先登记的研究：山寨币暴涨之后做空，TradingView 第六批热门脚本

**测了什么。**

- 这是第 124、126–129 条的续篇。搜索词和第 129 条相同（dump、short、sell signal、exhaustion、climax、parabolic），这一批是每个词第一页里收藏 1,000 到 1,999 的，共 13 个。
- 开源、有明确看跌信号、只用 K 线能复算、之前没测过的 4 个：
  - EWO,RSI advanced Signals Strategy - Exhaustion Filter [Pridarasx]；
  - Custom Buy and Sell Signal with Body Ratio and RSI；
  - Pump and Dump Candles；
  - Cointegration Buy and Sell Signals [EdgeTerminal]。
- 没收的 9 个：一个前面测过；三个代码太大（2.8 万到 7.2 万字符）；三个只画线或只有不分方向的提示；一个要交易所的多空持仓数据；一个用从图表第一根 K 线开始的累计计数，没法唯一复算。
- 交易：4 个信号加"一涨就空"对照，持有 24 或 72 小时，共 10 条规则。事件、成本、资金费、1 倍爆仓和第 124 条相同。
- 规则清单是事先登记的（[事先登记_第三十轮.md](repos/tv_batch6_pump_fade_failureprove/事先登记_第三十轮.md)）。（[档案](repos/tv_batch6_pump_fade_failureprove/reports/130_tv_batch6.md)）

**结果。**

- 累计 125 个事先登记的检验，Reality Check 的门槛是 p < 0.000200。
- **最好的一条和运气分不出来。** t 最高的是"实体比 + RSI 卖出，持有 24 小时"：每次暴涨平均 +1.7%，t = 1.70；p = 0.20。训练段选出的也是它，2026 年平均 +1.8%，t 1.08。
- **PORTAL 那次（样板，不计入检验）。** 只有 dump K 线在 11-27 19:00、0.039 给出信号，中途要扛 46% 的浮亏。放到 268 次里，它持有 72 小时平均 +1.7%，t 0.70。

```bash
git clone repos/tv_batch6_pump_fade_failureprove/
cd tv_batch6_pump_fade_failureprove
py verify.py
```

### 131 · 第三十五轮事先登记的研究：见顶信号出现后，再拉高 20% 才做空

**测了什么。**

- 这是第 124、126–130 条的续篇。那几条都是"见顶信号一出就空"。这一条换了入场：信号出现后 24 小时内，价格再拉到信号价的 1.2 倍，才在那里挂单开空；没拉到就不开单。
- 信号 65 个：
  - 第 124、126–130 条的 39 条规则，加上"触发就空"；
  - 第 31–33 轮的 25 个信号。那几轮还没有结论，规则名字和代码暂不公开，只给编号和逐事件收益。
- 出场 4 种：不到 30 分钟、不到 30 分钟 + 止盈 5%、拿 24 小时、24 小时 + 止盈 10%，一共 260 个组合。
- 事件、成本、资金费、1 倍爆仓都和第 124 条相同。
- 事先登记：[事先登记_第三十五轮.md](repos/signal_pump20_short_failureprove/事先登记_第三十五轮.md)。（[档案](repos/signal_pump20_short_failureprove/reports/131_signal_pump20_short.md)）

**结果。**

- 累计 129 个事先登记的检验，Reality Check 的门槛是 p < 0.000194。
- **最好的组合过不了门槛。** t 最高的是第 33 轮的一个信号配"24 小时 + 止盈 10%"：t = 4.63，p = 0.0010。
- **样本外不成立。** 训练段选出的是第 32 轮的一个信号配"24 小时 + 止盈 10%"：
  - 训练段 t 4.11；
  - 2026 年每次暴涨平均 −1.30%，t −1.20；
  - 29 笔里有 2 笔 1 倍爆仓。
- **等拉高再空，没有比信号一出就空更好。** 39 条已公开规则合在一起看：
  - 30 分钟以内，每笔 +0.08%，基本打平；
  - 拿 24 小时，每笔 +1.20%，但 1 倍爆仓率 9.1%，比信号一出就空还高（每笔 −0.53%，爆仓率 5.6%）；
  - 信号出来以后还能再拉 20% 的，常常是正在被轧空的币。

```bash
git clone repos/signal_pump20_short_failureprove/
cd signal_pump20_short_failureprove
py verify.py
```

### 132–133 · 第三十六轮事先登记的研究：山寨币腰斩后接多、涨五成时追多

**测了什么。**

- 这是第 124 条（山寨币 24 小时翻倍之后做空）的镜像，数据是币安 U 本位 USDT 永续合约（含已下架的）2020 年到 2026-10-24 的 1 小时 K 线和资金费。
- 132（A 组）：1 小时收盘价跌到 24 小时前的一半以下，之后接多。203 次事件；三种入场（触发就买、第一根阳线、RSI 回到 30 以上）各持有 24 或 72 小时，6 条规则。
- 133（B 组）：1 小时收盘价涨到 24 小时前的 1.5 倍以上，追多。1,215 次事件；持有 6、24、72 小时，另有两条带 15% 止损，5 条规则。
- 只做多，1 倍，买卖各 0.10% 成本，计入资金费。
- 事先登记：[事先登记_第三十六轮.md](repos/alt_crash_bounce_pump_chase_failureprove/事先登记_第三十六轮.md)。（档案：[132](repos/alt_crash_bounce_pump_chase_failureprove/reports/132_alt_crash_bounce.md)、[133](repos/alt_crash_bounce_pump_chase_failureprove/reports/133_alt_pump_chase.md)）

**结果。**

- 累计 131 个事先登记的检验，Reality Check 的门槛是 p < 0.00019。
- **132 · 腰斩后接多：平均数很大，但靠的是几笔极端反弹。**
  - t 最高的一条 t = 2.26，p = 0.052，连 0.05 也没到；
  - 触发就买、持有 24 小时每次平均 +17%，每笔中位数只有 +1.6%，赚钱的占 51%；
  - 最好的 5 笔占了全部收益的 53%，最大的一笔 24 小时涨了十倍多；去掉最好的 10 笔，平均 +5.8%；
  - 训练段选出的规则在 2026 年每次 +3.7%，t 0.69；
  - 买入后 24 小时内，价格的中位数还要再跌 18%；
  - LUNA、ANC 两次因为很快下架、数据中断，按登记的规则没有算进去，它们之后是 −100%、−93%。
- **133 · 涨五成追多：5 条全是负的。**
  - 触发就追：拿 6 小时每次 −1.7%（t -3.87），拿 24 小时 −1.9%（t -2.13），每笔中位数 −8.9%；
  - 涨到 1.5 倍以后 72 小时内真的继续翻倍的只有 17%；去掉这些，剩下的拿 24 小时平均 −8.8%；
  - 15% 止损没有改善。

```bash
git clone repos/alt_crash_bounce_pump_chase_failureprove/
cd alt_crash_bounce_pump_chase_failureprove
py verify.py
```

### 134–136 · 第三十七轮事先登记的研究：日内时段：周末做多、时段动量、开盘区间突破

事先登记：[事先登记_第三十七轮.md](repos/h1_intraday_sessions_failureprove/事先登记_第三十七轮.md)。数据：币安 BTCUSDT、ETHUSDT 永续合约的 1 小时 K 线和资金费率，来自币安合约的官方公开接口（和第 38–40 条用的是同一份文件），按 CC BY-NC-SA 4.0 共享，署名 Binance。

- **134 · 1 小时 · 周末做多（BTC）：周末没有多涨。**
  - 每周六 00:00（UTC）做多 BTCUSDT 永续，周一 00:00 平仓。
  - 357 个周末，每笔净 −0.12%（不扣成本 +0.13%），赚钱的占 49%。
  - 年化 −6.3%，t -0.78；训练段 t -0.66，验证段 t -0.41；成本翻倍后 t -2.07。
  - 不扣成本也不显著：年化 +4.2%，t 0.52。
  - 周末两天合计平均涨 +0.13%，周一到周五五天合计 +0.85%：按天算，周末并不比平时涨得多。
- **135 · 1 小时 · 时段动量：亚洲时段定方向，美国时段顺着做（BTC）：方向猜对的只有一半。**
  - 每天看 00:00–08:00（UTC）的涨跌：涨了就在 13:00 做多，跌了就做空，21:00 平仓。
  - 2496 笔，每笔净 −0.19%（不扣成本 +0.011%）。
  - 美国时段的方向和亚洲时段一样的只占 49.9%，和抛硬币一样。
  - 年化 −69.4%，t -4.66；训练段 t -3.88，验证段 t -2.60；成本翻倍后 t -9.56。
  - 不扣成本年化 +3.6%（t 0.24）；反过来做（反转）不扣成本 −3.6%（t -0.24）。两个方向都没有东西。
- **136 · 1 小时 · 开盘区间突破（BTC）：不扣成本有一点，付不起成本。**
  - 每天 00:00–04:00（UTC）四根小时线的最高、最低价是区间。之后第一根收盘在区间上方的小时线做多、在下方的做空，每天最多一笔，24:00 平仓。
  - 2372 笔（95% 的日子有突破），每笔净 −0.11%，赚钱的占 43%。
  - 年化 −36.6%，t -2.11；训练段 t -0.93，验证段 t -2.52；成本翻倍后 t -6.10。
  - 不扣成本每笔 +0.10%，年化 +32.8%，t 1.89：有一点顺势的迹象，但不显著，而且一进一出的成本 0.20% 是它的两倍。
  - 向上突破做多每笔净 −0.01%，向下突破做空每笔净 −0.21%。

```bash
git clone repos/h1_intraday_sessions_failureprove/
cd h1_intraday_sessions_failureprove
py verify.py
```

### 137–138 · 第三十九轮事先登记的研究：真实的爆仓数据：爆仓瀑布之后反着做

事先登记：[事先登记_第三十九轮.md](repos/liquidation_cascade_failureprove/事先登记_第三十九轮.md)。数据：币安 Vision（https://data.binance.vision，CC BY-NC-SA 4.0）：币本位永续 BTCUSD_PERP、ETHUSD_PERP 的强平快照（liquidationSnapshot，2023-06-25 到 2024-10-14，Vision 上只有这一段）和 1 小时 K 线。

- **137 · 1 小时 · 多头爆仓瀑布之后做多（BTC，真实强平记录）：和随手进场一样。**
  - 数据是币安 Vision 上币本位永续 BTCUSD_PERP 的强平快照，只有 2023-06-25 到 2024-10-14。
  - 74 次瀑布，每次净 −0.01%（中位数 −0.29%），赚钱的占 47%，t -0.04。
  - 训练段每次 +0.35%，验证段 −0.51%。
  - 同一段时间随手做多 24 小时平均 +0.01%，差 −0.03%（t -0.08）：爆仓瀑布没有带来额外的反弹。
  - 持有 4 小时 −0.16%，72 小时 −0.60%。门槛换成 99.5%、98% 也不显著（t 0.51、-0.03）。
- **138 · 1 小时 · 空头爆仓瀑布之后做空（BTC，真实强平记录）：做空是亏的。**
  - 数据同第 137 条。
  - 76 次瀑布，每次净 −0.37%（不扣成本 −0.17%），赚钱的占 47%，t -1.40。
  - 训练段每次 −0.55%，验证段 −0.13%，两段都是负的。
  - 同一段时间随手做空 24 小时平均 −0.41%（这段时间 BTC 在涨），差 +0.05%（t 0.18）。
  - 持有 72 小时更差：−1.30%。

```bash
git clone repos/liquidation_cascade_failureprove/
cd liquidation_cascade_failureprove
py verify.py
```

### 139–141 · 第四十轮事先登记的研究：更多链上指标：交易所流入流出激增、持币地址数

事先登记：[事先登记_第四十轮.md](repos/onchain_flows_holders_failureprove/事先登记_第四十轮.md)。数据：Coin Metrics 社区数据（https://github.com/coinmetrics/data，CC BY-NC 4.0）BTC 日数据里的 4 列：PriceUSD、FlowInExNtv、FlowOutExNtv、AdrBalCnt，到 2026-05-23。

- **139 · 择时 · 交易所流入激增就离场（BTC）：激增之后反而涨得多。**
  - 某天转入交易所的 BTC ≥ 之前 30 天平均的 2 倍，之后 7 天空仓，其余时间满仓。
  - 择时超额 −3.0%，t -0.30；训练段 t -0.73，验证段 t 0.75；平移检验 p 0.55。
  - 14 年里激增了 170 天。激增之后 7 天 BTC 平均 +3.0%，平时 7 天平均 +1.9%：和“巨鲸转入交易所是要卖”的说法相反，差别不显著。
  - 1 块钱变成 451，一直持有是 16,253；换仓 193 次。
  - 变体的 t：1.5 倍 / 7 天 -1.32、3.0 倍 / 7 天 0.08、2.0 倍 / 3 天 0.38、2.0 倍 / 14 天 -1.48。
- **140 · 择时 · 交易所流出激增就进场（BTC）：不显著。**
  - 某天转出交易所的 BTC ≥ 之前 30 天平均的 2 倍，之后 7 天满仓，其余时间空仓。
  - 择时超额 +3.7%，t 0.37；训练段 t 0.30，验证段 t 0.20；平移检验 p 0.26。
  - 激增了 155 天，之后 7 天 BTC 平均 +4.6%，平时 +1.9%。方向和说法一致，但波动太大，t 只有 0.37。
  - 流入激增（第 139 条）之后也涨得比平时多（+3.0%）：两种激增多半只是“交易所那几天很忙”，分不出是买还是卖。
  - 在场时间 16%，1 块钱变成 28，一直持有 16,253。
- **141 · 择时 · 持币地址数增长就持有（BTC）：没有择时能力。**
  - 余额大于 0 的地址数比 30 天前多就满仓，否则空仓。
  - 择时超额 −4.5%，t -0.72；训练段 t -0.12，验证段 t -0.98；平移检验 p 0.67。
  - 89% 的时间都在场，换仓 129 次；1 块钱变成 3,199，一直持有 16,253。
  - 变体的 t：7 天前 -1.49、90 天前 0.92。

```bash
git clone repos/onchain_flows_holders_failureprove/
cd onchain_flows_holders_failureprove
py verify.py
```

### 142–143 · 第四十一轮事先登记的研究：注意力：维基百科“Bitcoin”词条的浏览量

事先登记：[事先登记_第四十一轮.md](repos/wikipedia_attention_failureprove/事先登记_第四十一轮.md)。数据：浏览量来自维基媒体的 Pageviews 接口（https://wikimedia.org/api/rest_v1/，数据 CC0）：英文维基百科 Bitcoin、Ethereum、Cryptocurrency 三个词条每天的浏览量（agent = user，all-access），2015-07-01 到 2026-11-24。

- **142 · 择时 · 维基百科“Bitcoin”浏览量回升就持有：没有信号。**
  - 英文维基百科“Bitcoin”词条浏览量的 7 日均值 > 30 日均值就满仓，否则空仓。
  - 择时超额 −1.5%，t -0.14；训练段 t -0.28，验证段 t 0.08；平移检验 p 0.47。
  - 在场 42%，换仓 239 次（一年 20 多次）；1 块钱变成 13.4，一直持有 323.6。
  - 变体的 t：换成 Cryptocurrency 词条 -0.23、14 日 / 60 日 0.43。
- **143 · 择时 · 维基百科“Bitcoin”浏览量暴增就离场：离场多半卖早了。**
  - 浏览量的 7 日均值 ≥ 90 日均值的 2 倍就空仓，回到 1.5 倍以下再满仓；其余时间满仓。
  - 择时超额 −6.2%，t -1.15；训练段 t -0.97，验证段 t -0.63；平移检验 p 0.93。
  - 十年多离场 11 次，其中 8 次离场期间 BTC 是涨的。
  - 每次离场（离场日 → 回场日，期间 BTC 涨跌）：2015-12-10 → 2015-12-16 +9%；2016-05-02 → 2016-05-10 +1%；2017-05-15 → 2017-06-02 +43%；2017-11-29 → 2017-12-27 +57%；2020-12-21 → 2020-12-25 +8%；2021-01-03 → 2021-01-22 −1%；2021-02-14 → 2021-02-26 −5%；2021-09-27 → 2021-10-02 +12%；2024-11-12 → 2024-11-30 +10%；2024-12-06 → 2024-12-14 +1%；2026-02-06 → 2026-02-15 −3%。
  - 浏览量暴增发生在行情最快的那一段中间，不在顶上：2017-11-29 离场、12-27 回场，正好错过冲顶的那一段，回场时又接在高位。

```bash
git clone repos/wikipedia_attention_failureprove/
cd wikipedia_attention_failureprove
py verify.py
```

### 144 · 第四十二轮事先登记的研究：规模因子：小市值溢价

事先登记：[事先登记_第四十二轮.md](repos/size_factor_failureprove/事先登记_第四十二轮.md)。数据：市值来自 Coin Metrics 社区数据（https://github.com/coinmetrics/data，CC BY-NC 4.0）各币的 CapMrktCurUSD；价格是币安 Vision（https://data.binance.vision，CC BY-NC-SA 4.0）U 本位 USDT 永续合约的日线收盘价。

- **144 · 周度 · 规模因子：多小市值、空大市值：没有小市值溢价，2024 年起是反的。**
  - 每周一按前一天的市值排序，做多最小的三分之一、做空最大的三分之一，等权，持有一周。
  - 年化 −13.0%，t -0.72；训练段 t 0.07，验证段 t -1.50；成本翻倍后 t -0.80。
  - 不扣成本也是负的：年化 −11.4%，t -0.63。
  - 多头腿（小市值）年化 +46.4%，空头腿（做空大市值）年化 −57.8%：这几年大币涨得更多。
  - 分年度：2020 年 −42%、2021 年 +51%、2022 年 −0%、2023 年 −3%、2024 年 −54%、2025 年 −36%、2026 年 +7%。

```bash
git clone repos/size_factor_failureprove/
cd size_factor_failureprove
py verify.py
```

### 145–162 · 第四十三到四十六轮事先登记的研究：TradingView 上流行、之前没测过的 14 个方向（共用一个仓库）

事先登记：[事先登记_第四十三到四十六轮.md](repos/tv_ict_harmonic_ml_failureprove/事先登记_第四十三到四十六轮.md)。数据：币安 Vision（https://data.binance.vision，CC BY-NC-SA 4.0）U 本位永续合约的 1 小时 K 线，48 个合约，2020-04 到 2026-10。

这些方向每一个在 TradingView 上都有很多写法不同的脚本；这里按最常见的教法各写一条明确的规则，不是某一个脚本的移植，结论只对写下的规则成立。每条都是信号收盘后下一根开盘进场，止损按规则、止盈 2R（OTE、收回价值区用规则自己的止盈），和同方向、同止损的随手进场比。18 条扣成本后全部亏，训练段、验证段都亏。

- **145 · AMD / Power of Three（亚洲时段区间被扫以后反着做）**：14,921 笔，胜率 33%，每笔净 R −0.256（t −15.17）；不扣成本 −0.032；和随手进场比 −0.030R（t −1.96）；训练段 −0.236，验证段 −0.282。
- **146 · 前一天高低点突破**：14,322 笔，胜率 34%，每笔净 R −0.139（t −8.09）；不扣成本 +0.008；和随手进场比 +0.009R（t 0.53）；训练段 −0.153，验证段 −0.122。
- **147 · Killzone（伦敦、纽约开盘时段突破）**：18,836 笔，胜率 35%，每笔净 R −0.161（t −9.62）；不扣成本 +0.016；和随手进场比 +0.015R（t 0.96）；训练段 −0.155，验证段 −0.169。
- **148 · 结构突破 BOS（顺势）**：6,814 笔，胜率 36%，每笔净 R −0.086（t −3.80）；不扣成本 −0.001；和随手进场比 −0.008R（t −0.36）；训练段 −0.092，验证段 −0.078。
- **149 · 结构转变 CHoCH（反转）**：8,246 笔，胜率 38%，每笔净 R −0.052（t −3.07）；不扣成本 +0.032；和随手进场比 +0.026R（t 1.54）；训练段 −0.047，验证段 −0.058。
- **150 · OTE 最佳入场区（回撤 0.62–0.79）**：13,304 笔，胜率 42%，每笔净 R −0.157（t −11.75）；不扣成本 −0.039；和随手进场比 −0.046R（t −3.60）；训练段 −0.160，验证段 −0.154。
- **151 · SMT 背离（BTC 和 ETH）**：1,037 笔，胜率 35%，每笔净 R −0.182（t −3.85）；不扣成本 +0.011；和随手进场比 +0.021R（t 0.45）；训练段 −0.170，验证段 −0.198。
- **152 · 成交量分布：POC 回踩**：8,124 笔，胜率 34%，每笔净 R −0.159（t −9.24）；不扣成本 −0.019；和随手进场比 −0.031R（t −1.95）；训练段 −0.139，验证段 −0.185。
- **153 · 成交量分布：收回价值区**：15,422 笔，胜率 35%，每笔净 R −0.218（t −12.27）；不扣成本 −0.026；和随手进场比 −0.015R（t −0.89）；训练段 −0.208，验证段 −0.231。
- **154 · 谐波形态（Gartley、蝙蝠、蝴蝶）**：669 笔，胜率 38%，每笔净 R −0.072（t −1.30）；不扣成本 +0.066；和随手进场比 +0.055R（t 0.97）；训练段 −0.022，验证段 −0.142。
- **155 · 自动趋势线突破**：10,575 笔，胜率 36%，每笔净 R −0.123（t −7.40）；不扣成本 +0.010；和随手进场比 +0.007R（t 0.44）；训练段 −0.089，验证段 −0.169。
- **156 · 威科夫弹簧、上冲回落**：11,770 笔，胜率 33%，每笔净 R −0.203（t −10.47）；不扣成本 −0.023；和随手进场比 −0.020R（t −1.09）；训练段 −0.190，验证段 −0.221。
- **157 · 艾略特波浪（买第 5 浪）**：2,067 笔，胜率 34%，每笔净 R −0.146（t −3.74）；不扣成本 −0.003；和随手进场比 −0.016R（t −0.43）；训练段 −0.216，验证段 −0.055。
- **158 · 砖形图转向**：9,859 笔，胜率 39%，每笔净 R −0.050（t −2.79）；不扣成本 +0.021；和随手进场比 +0.021R（t 1.18）；训练段 −0.021，验证段 −0.085。
- **159 · 三线反转图转向**：12,418 笔，胜率 37%，每笔净 R −0.105（t −7.33）；不扣成本 +0.002；和随手进场比 −0.003R（t −0.21）；训练段 −0.071，验证段 −0.141。
- **160 · Lorentzian 近邻分类**：40,106 笔，胜率 35%，每笔净 R −0.106（t −13.88）；不扣成本 +0.006；和随手进场比 0.000R（t 0.04）；训练段 −0.101，验证段 −0.113。
- **161 · K 均值自适应 SuperTrend**：18,560 笔，胜率 36%，每笔净 R −0.109（t −7.66）；不扣成本 +0.013；和随手进场比 +0.016R（t 1.19）；训练段 −0.117，验证段 −0.099。
- **162 · 江恩 1×1 角度线回踩**：7,507 笔，胜率 34%，每笔净 R −0.139（t −6.87）；不扣成本 −0.013；和随手进场比 −0.014R（t −0.72）；训练段 −0.118，验证段 −0.166。

S1（SMT 背离）在自检时发现程序里的一个窗口写成了 50 根（登记是 48 根），改正后重跑，前后都是失败，两组数字都在仓库的 FAILURE_REPORT.md 里。

```bash
git clone repos/tv_ict_harmonic_ml_failureprove/
cd tv_ict_harmonic_ml_failureprove
py verify.py
```

### 163–164 · 第四十七、四十八轮事先登记的研究：山寨币暴涨之后做空，锚定 VWAP、CVD、Footprint 近似、持仓量四象限（共用一个仓库）

事先登记：[事先登记_第四十七到四十九轮.md](repos/avwap_cvd_oi_pump_fade_failureprove/事先登记_第四十七到四十九轮.md)。数据：币安 Vision（https://data.binance.vision，CC BY-NC-SA 4.0）。事件、交易规则和第 124 条相同（268 次“24 小时翻倍”，信号出现时开空，持有 24 或 72 小时，1 倍爆仓照算）。

- **163 · 锚定 VWAP、CVD 背离、一分钟 Footprint 近似：最好的一条和运气分不出来。**
  - 8 个信号 × 2 个持有期加对照，18 条。t 最高的是“F2 买方失衡却收阴（Footprint 近似） · 持有 72 小时”：每次 +1.14%，t 1.84；Reality Check p 0.291（门槛 0.000153）。
  - 训练段（2025 年及以前）选出的“A1 跌破从暴涨起点锚定的 VWAP · 持有 24 小时”，2026 年每次 +3.36%，t 1.26。
  - 等信号再空都比一涨就空好，但“一涨就空”本身每次亏 5.6%，比它好不等于赚钱。
  - Footprint 那两条用的是一分钟 K 线里的主动买卖量，不是逐笔成交，只是近似。
- **164 · 持仓量四象限：只有“价跌仓降”为正，也不显著。**
  - 5 个信号 × 2 个持有期加对照，12 条，235 个有持仓量数据的事件。t 最高的是“Q4 价跌仓降（4 小时） · 持有 72 小时”：每次 +3.40%，t 1.23；Reality Check p 0.474。
  - “价涨仓降”时做空每次 −2.02%（持有 24 小时）。

```bash
git clone repos/avwap_cvd_oi_pump_fade_failureprove/
cd avwap_cvd_oi_pump_fade_failureprove
py verify.py
```

### 165–178 · 第四十九轮事先登记的研究：1 小时图上的 14 条进场规则（共用一个仓库）

事先登记：[事先登记_第四十七到四十九轮.md](repos/h1_avwap_cvd_ehlers_failureprove/事先登记_第四十七到四十九轮.md)。数据：币安 Vision（https://data.binance.vision，CC BY-NC-SA 4.0）U 本位永续合约的 1 小时 K 线和主动买入成交额，48 个合约，2020-04 到 2026-10。

每个方向在 TradingView 上有很多写法不同的脚本，这里按常见教法各写一条明确的规则，不是某一个脚本的移植。信号收盘后下一根开盘进场，和同方向、同止损的随手进场比。14 条扣成本后全部亏。顺势的信号（MAMA / FAMA、Even Better Sinewave、站上锚定 VWAP）不扣成本时比随手进场好 0.03–0.06R，逆势回归的（Nadaraya-Watson 包络、回归通道、高成交量节点）差 0.07–0.09R，每笔成本 0.07–0.25R，哪一边都付不起。

- **165 · 摆动点锚定 VWAP 收复 / 跌破**：21,716 笔，胜率 35%，每笔净 R −0.108（t −8.29）；不扣成本 +0.027；和随手进场比 +0.027R（t 2.25）；训练段 −0.102，验证段 −0.117。
- **166 · CVD 背离（摆动点）**：7,928 笔，胜率 37%，每笔净 R −0.109（t −5.42）；不扣成本 +0.009；和随手进场比 +0.023R（t 1.21）；训练段 −0.066，验证段 −0.166。
- **167 · 高成交量节点回踩**：7,138 笔，胜率 33%，每笔净 R −0.188（t −9.47）；不扣成本 −0.074；和随手进场比 −0.078R（t −4.08）；训练段 −0.191，验证段 −0.185。
- **168 · 旗形突破**：2,289 笔，胜率 35%，每笔净 R −0.114（t −3.00）；不扣成本 −0.040；和随手进场比 −0.053R（t −1.42）；训练段 −0.115，验证段 −0.112。
- **169 · 楔形突破**：6,865 笔，胜率 37%，每笔净 R −0.085（t −4.08）；不扣成本 +0.032；和随手进场比 +0.031R（t 1.52）；训练段 −0.057，验证段 −0.121。
- **170 · Nadaraya-Watson 包络回归（不重绘）**：10,772 笔，胜率 35%，每笔净 R −0.190（t −9.70）；不扣成本 −0.088；和随手进场比 −0.081R（t −4.34）；训练段 −0.190，验证段 −0.190。
- **171 · 线性回归通道回归**：15,279 笔，胜率 33%，每笔净 R −0.171（t −9.70）；不扣成本 −0.064；和随手进场比 −0.071R（t −4.01）；训练段 −0.165，验证段 −0.180。
- **172 · NR7 突破**：39,138 笔，胜率 33%，每笔净 R −0.193（t −17.78）；不扣成本 −0.006；和随手进场比 −0.004R（t −0.50）；训练段 −0.188，验证段 −0.199。
- **173 · 内包线突破**：24,963 笔，胜率 35%，每笔净 R −0.110（t −9.17）；不扣成本 +0.009；和随手进场比 +0.001R（t 0.13）；训练段 −0.112，验证段 −0.107。
- **174 · Ehlers MAMA / FAMA 交叉**：17,628 笔，胜率 36%，每笔净 R −0.062（t −3.77）；不扣成本 +0.055；和随手进场比 +0.057R（t 3.68）；训练段 −0.053，验证段 −0.075。
- **175 · Ehlers Even Better Sinewave**：24,275 笔，胜率 36%，每笔净 R −0.068（t −4.87）；不扣成本 +0.048；和随手进场比 +0.048R（t 3.71）；训练段 −0.051，验证段 −0.089。
- **176 · Ehlers Roofing 滤波器拐头**：32,499 笔，胜率 35%，每笔净 R −0.112（t −9.15）；不扣成本 −0.002；和随手进场比 −0.006R（t −0.50）；训练段 −0.118，验证段 −0.105。
- **177 · 等高、等低被扫后反着做**：2,061 笔，胜率 34%，每笔净 R −0.240（t −6.98）；不扣成本 +0.005；和随手进场比 +0.005R（t 0.16）；训练段 −0.179，验证段 −0.316。
- **178 · 折价区顺势做多、溢价区顺势做空**：6,598 笔，胜率 39%，每笔净 R −0.171（t −8.09）；不扣成本 −0.045；和随手进场比 −0.049R（t −2.34）；训练段 −0.202，验证段 −0.132。

```bash
git clone repos/h1_avwap_cvd_ehlers_failureprove/
cd h1_avwap_cvd_ehlers_failureprove
py verify.py
```

### 179–191、193、195–200 · 第五十到五十五轮事先登记的研究：只做 BTC、ETH 的六个方向（共用一个仓库）

事先登记：[事先登记_第五十到五十五轮.md](repos/btc_eth_six_directions_failureprove/事先登记_第五十到五十五轮.md)。数据：币安 Vision（CC BY-NC-SA 4.0）、FRED、ALFRED、Deribit。登记了 22 个检验，20 个失败；另外两条（BTC 币本位季度合约的期现套利，第 192、194 个检验）结果是“待观察”，不公开，所以编号里没有 192 和 194。

- **179 · MAMA / FAMA 交叉，止损 3 个 ATR、最长拿 168 根（BTC、ETH）**：扣成本后每笔亏 0.063R（t = −1.60）；和随手进场比 +0.005R（t = 0.13），不显著。
- **180 · Even Better Sinewave，止损 3 个 ATR、最长拿 168 根（BTC、ETH）**：扣成本后每笔亏 0.029R（t = −0.81）；和随手进场比 +0.042R（t = 1.14），不显著。
- **181 · MAMA / FAMA 交叉，在信号收盘价挂限价单（BTC、ETH）**：扣成本后每笔亏 0.077R（t = −3.00）；和随手进场比 +0.030R（t = 1.17），不显著。
- **182 · Even Better Sinewave，在信号收盘价挂限价单（BTC、ETH）**：扣成本后每笔亏 0.057R（t = −2.49）；和随手进场比 +0.030R（t = 1.35），不显著。
- **183 · 到期后做多 72 小时（周五 08:00 进，周一 08:00 出）**：78 次，每次净 +0.85%（t = 1.58）；比对照日多 +0.71%（t = 1.12）。
- **184 · 到期前 48 小时做空（周三 08:00 进，周五 08:00 出）**：79 次，每次净 +0.24%（t = 0.49）；比对照日多 +0.73%（t = 1.24）。
- **185 · CPI 公布后顺着头 30 分钟的方向拿到第二天**：78 次，每次净 +0.09%（t = 0.25）；比对照日多 +0.20%（t = 0.54）。
- **186 · 非农公布后顺着头 30 分钟的方向拿到第二天**：78 次，每次净 −0.27%（t = −0.70）；比对照日多 −0.17%（t = −0.42）。
- **187 · CPI 公布前 24 小时做多**：78 次，每次净 +0.25%（t = 0.80）；比对照日多 +0.29%（t = 0.86）。
- **188 · 非农公布前 24 小时做多**：78 次，每次净 −0.56%（t = −1.45）；比对照日多 −0.52%（t = −1.28）。
- **189 · 纳指上一个交易日收涨，就持有 BTC 一天**：择时超额每年 −25.9%（t = −2.30），平移检验 p = 0.879。
- **190 · 纳指在 50 日均线上方就持有 BTC**：择时超额每年 +12.1%（t = 1.08），平移检验 p = 0.102。
- **191 · 黄金 90 天前的 90 天涨幅为正就持有 BTC（黄金领先 3 个月）**：择时超额每年 +13.4%（t = 1.13），平移检验 p = 0.112。
- **193 · ETH 币本位季度合约期现套利，每个季度都做**：25 个季度，每年比国债多 +2.84%，t = 1.98；成本翻倍后 t = 0.84。
- **195 · BTC 每周卖 5% 虚值看涨（备兑的那条腿）**：对标的涨跌回归后的超额每年 +8.4%（t = 1.36）；最差的一周 −24.9%。
- **196 · ETH 每周卖 5% 虚值看涨（备兑的那条腿）**：对标的涨跌回归后的超额每年 −3.1%（t = −0.39）；最差的一周 −56.3%。
- **197 · BTC 每周卖 5% 虚值看跌**：对标的涨跌回归后的超额每年 −2.0%（t = −0.27）；最差的一周 −37.5%。
- **198 · ETH 每周卖 5% 虚值看跌**：对标的涨跌回归后的超额每年 −14.8%（t = −1.49）；最差的一周 −42.8%。
- **199 · BTC 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨）**：对标的涨跌回归后的超额每年 −17.4%（t = −2.94）；最差的一周 −38.8%。
- **200 · ETH 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨）**：对标的涨跌回归后的超额每年 −24.4%（t = −2.86）；最差的一周 −44.6%。

```bash
git clone repos/btc_eth_six_directions_failureprove/
cd btc_eth_six_directions_failureprove
py verify.py
```

### 201、204、205、208、209、213–233 · 第五十六到五十九轮事先登记的研究：TradingView 上剩下的 10 个方向，只做 BTC、ETH（共用一个仓库）

事先登记：[事先登记_第五十六到五十九轮.md](repos/tv_weekly_valuation_h1_rules_failureprove/事先登记_第五十六到五十九轮.md)。数据：币安 Vision（CC BY-NC-SA 4.0）、Coin Metrics 社区数据（CC BY-NC 4.0）、Coinbase 公开接口（不转发）。登记了 30 个检验，26 个失败；另外 4 条是“待观察”，不公开（编号 202、203、206、207；210–212 是空号）。

- **201 · Coinbase 溢价 7 天平均为正就持有 BTC**：择时超额每年 +15.1%（t = 1.38），平移检验 p = 0.074。
- **204 · 牛市支撑带（周线，20 周均线和 21 周指数均线）**：择时超额每年 +17.9%（t = 1.72），平移检验 p = 0.094，13 年里进出 42 次。
- **205 · 周线 RSI(14) 在 50 上方就持有**：择时超额每年 +20.4%（t = 1.95），平移检验 p = 0.055，13 年里进出 43 次。
- **208 · 幂律通道（逐日重新回归，历史排名 20% 买、80% 卖）**：择时超额每年 +13.3%（t = 1.37），平移检验 p = 0.069，11 年里进出 2 次。
- **209 · 200 周均线热力图（均线 30 天涨幅的历史排名 20% 买、80% 卖）**：择时超额每年 +10.1%（t = 0.97），平移检验 p = 0.311，11 年里进出 4 次。
- **213 · TD 结构 9 反着做（BTC、ETH）**：扣成本后每笔亏 0.202R（t = −6.83）；和随手进场比 −0.046R（t = −1.59）。
- **214 · TD 计数 13 反着做（BTC、ETH）**：扣成本后每笔亏 0.194R（t = −3.82）；和随手进场比 −0.029R（t = −0.59）。
- **215 · Camarilla H3 / L3 反着做（BTC、ETH）**：扣成本后每笔亏 0.070R（t = −2.35）；和随手进场比 +0.084R（t = 2.93）。
- **216 · Camarilla H4 / L4 突破（BTC、ETH）**：扣成本后每笔亏 0.050R（t = −1.52）；和随手进场比 +0.101R（t = 3.10）。
- **217 · 中枢区间 CPR 回踩（BTC、ETH）**：扣成本后每笔亏 0.222R（t = −7.04）；和随手进场比 +0.024R（t = 0.86）。
- **218 · 周一区间突破（BTC、ETH）**：扣成本后每笔亏 0.183R（t = −2.94）；和随手进场比 −0.006R（t = −0.09）。
- **219 · 周开盘价回踩（BTC、ETH）**：扣成本后每笔亏 0.435R（t = −11.26）；和随手进场比 −0.093R（t = −2.86）。
- **220 · 月开盘价回踩（BTC、ETH）**：扣成本后每笔亏 0.390R（t = −7.18）；和随手进场比 −0.043R（t = −1.01）。
- **221 · RSI 隐藏背离（BTC、ETH）**：扣成本后每笔亏 0.197R（t = −4.72）；和随手进场比 +0.011R（t = 0.28）。
- **222 · OBV 背离（BTC、ETH）**：扣成本后每笔亏 0.143R（t = −3.42）；和随手进场比 +0.037R（t = 0.91）。
- **223 · 随机指标背离（BTC、ETH）**：扣成本后每笔亏 0.125R（t = −3.58）；和随手进场比 +0.028R（t = 0.79）。
- **224 · 十字星反转（BTC、ETH）**：扣成本后每笔亏 0.152R（t = −2.91）；和随手进场比 +0.030R（t = 0.61）。
- **225 · 晨星 / 暮星（BTC、ETH）**：扣成本后每笔亏 0.195R（t = −3.81）；和随手进场比 −0.047R（t = −0.93）。
- **226 · 红三兵 / 三只乌鸦（BTC、ETH）**：扣成本后每笔亏 0.007R（t = −0.08）；和随手进场比 +0.117R（t = 1.47）。
- **227 · Hurst 指数过滤的 20 根突破（BTC、ETH）**：扣成本后每笔亏 0.283R（t = −2.63）；和随手进场比 −0.155R（t = −1.51）。
- **228 · 卡尔曼滤波速度变号（BTC、ETH）**：扣成本后每笔亏 0.133R（t = −4.06）；和随手进场比 +0.034R（t = 1.12）。
- **229 · Z 分数回归（BTC、ETH）**：扣成本后每笔亏 0.129R（t = −4.60）；和随手进场比 +0.025R（t = 0.91）。
- **230 · 杯柄（BTC、ETH）**：扣成本后每笔亏 0.125R（t = −1.27）；和随手进场比 +0.002R（t = 0.02）。
- **231 · 达瓦斯箱体（BTC、ETH）**：扣成本后每笔亏 0.102R（t = −1.28）；和随手进场比 −0.052R（t = −0.66）。
- **232 · 沃尔夫波浪（BTC、ETH）**：扣成本后每笔亏 0.271R（t = −3.60）；和随手进场比 −0.125R（t = −1.67）。
- **233 · 安德鲁音叉回中线（BTC、ETH）**：扣成本后每笔亏 0.161R（t = −6.96）；和随手进场比 −0.036R（t = −1.51）。

```bash
git clone repos/tv_weekly_valuation_h1_rules_failureprove/
cd tv_weekly_valuation_h1_rules_failureprove
py verify.py
```

### 234–236、238 · 第六十到六十一轮事先登记的研究：Camarilla 挂限价单、Coinbase 小时溢价（共用一个仓库）

事先登记：[事先登记_第六十到六十一轮.md](repos/camarilla_limit_coinbase_hourly_failureprove/事先登记_第六十到六十一轮.md)。数据：币安 Vision（CC BY-NC-SA 4.0）、Coinbase 公开接口（不转发）。登记了 5 个检验，4 个失败；另外 1 条是“待观察”，不公开（编号 237）。

- **234 · Camarilla H3 / L3 挂限价单反着做（BTC、ETH）**：扣成本后每笔 −0.087R（t = −4.41）；和随手挂单比 +0.032R（t = 1.68）。
- **235 · Camarilla H4 / L4 突破后在 H4 / L4 挂限价单等回踩（BTC、ETH）**：扣成本后每笔 +0.005R（t = 0.13）；和随手挂单比 +0.124R（t = 3.18）。
- **236 · BTC：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做）**：择时超额每年 +13.6%（t = 1.26），训练段 −1.8%、验证段 +27.2%，平移检验 p = 0.023。
- **238 · ETH：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做）**：择时超额每年 +18.0%（t = 1.22），训练段 −18.7%、验证段 +49.4%，平移检验 p = 0.025。

```bash
git clone repos/camarilla_limit_coinbase_hourly_failureprove/
cd camarilla_limit_coinbase_hourly_failureprove
py verify.py
```

### 239–250 · 第六十二到六十六轮事先登记的研究：Footprint、指标组合、DCA 机器人、期权期限结构、跨交易所资金费差（共用一个仓库）

事先登记：[事先登记_第六十二到六十六轮.md](repos/footprint_combo_dca_termstructure_funding_failureprove/事先登记_第六十二到六十六轮.md)。数据：币安 Vision（CC BY-NC-SA 4.0）、Deribit 公开接口（只放派生表）。登记了 12 个检验，全部失败。

- **239 · Footprint 堆叠失衡顺着做（BTC、ETH）**：扣成本后每笔 −0.125R（t = −4.22）；和随手进场比 −0.020R（t = −0.66）。
- **240 · Footprint 吸收（主动卖出多却收涨）反着做（BTC、ETH）**：扣成本后每笔 −0.219R（t = −4.83）；和随手进场比 −0.036R（t = −0.87）。
- **241 · Camarilla H4 / L4 突破 + 4 小时方向一致（BTC、ETH）**：扣成本后每笔 −0.060R（t = −1.41）；和随手进场比 +0.070R（t = 1.64）。
- **242 · MAMA 交叉 + 4 小时方向 + 200 均线同侧（BTC、ETH）**：扣成本后每笔 −0.163R（t = −4.15）；和随手进场比 −0.035R（t = −0.94）。
- **243 · RSI + 布林带 + 放量（BTC、ETH）**：扣成本后每笔 −0.271R（t = −8.96）；和随手进场比 −0.119R（t = −4.13）。
- **244 · 均线 + MACD + ADX 三重确认（BTC、ETH）**：扣成本后每笔 −0.137R（t = −2.91）；和随手进场比 +0.021R（t = 0.46）。
- **245 · BTC：定投加安全单的机器人（偏离 2% 加仓、份数翻倍、最多 5 次、止盈 1.5%）**：按本金年化 +14.7%、最大回撤 −74%；对标的回归后的超额 −4.4%（t = −0.51）。
- **246 · ETH：定投加安全单的机器人（同上）**：按本金年化 +22.6%、最大回撤 −73%；对标的回归后的超额 −5.1%（t = −0.50）。
- **247 · BTC：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨**：年化 +2.0%（t = 0.27）；做的周每周 +0.08%，不做的周 +0.11%。
- **248 · ETH：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨**：年化 −16.0%（t = −1.49）；做的周每周 −0.62%，不做的周 +0.56%。
- **249 · BTC：币安和 Deribit 永续的资金费差，哪边高空哪边**：年化 +0.99%（t = 1.20）；训练段 +3.27%，验证段 −2.02%（t = −2.39）。
- **250 · ETH：币安和 Deribit 永续的资金费差，哪边高空哪边**：年化 +4.32%（t = 4.70）；训练段 +8.01%，验证段 −0.58%（t = −0.66）。

```bash
git clone repos/footprint_combo_dca_termstructure_funding_failureprove/
cd footprint_combo_dca_termstructure_funding_failureprove
py verify.py
```

### 252–255 · 第六十七轮事先登记的研究：极端负资金费率和 EUL 型（共用一个仓库）

事先登记：[事先登记_第六十七轮.md](repos/negative_funding_eul_type_failureprove/事先登记_第六十七轮.md)。数据：币安 Vision（CC BY-NC-SA 4.0）。登记了 5 个检验，4 个失败；另外 1 条是“待观察”，不公开（编号 251）。

- **252 · 极端负费率：结算前 1 分钟开多收资金费，拿 4 小时**：每笔净收益 +0.11%（t = 0.47），中位数 −0.37%，胜率 46%。
- **253 · 极端负费率（每段第一次）：结算后开空，拿 24 小时（出货说）**：每笔净收益 −2.54%（t = −2.52），中位数 +1.48%，胜率 57%。
- **254 · EUL 型（之前 24 小时涨 ≥ 30% 后第一次极端负费率）：结算前 1 分钟开多，拿 24 小时（逼空说）**：每笔净收益 +6.25%（t = 1.89），中位数 −3.90%，胜率 41%。
- **255 · EUL 型：结算后开空，拿 24 小时（出货说）**：每笔净收益 −5.47%（t = −1.65），中位数 +4.65%，胜率 61%。

```bash
git clone repos/negative_funding_eul_type_failureprove/
cd negative_funding_eul_type_failureprove
py verify.py
```

### 256 · 第六十八轮事先登记的研究：网上流传的 Multi-Factor Scalping System v2.3

事先登记：[事先登记_第六十八轮.md](repos/multifactor_scalping_v23_failureprove/事先登记_第六十八轮.md)。数据：Bybit 公开的逐笔成交和盘口历史（不转发）。

- **256 · Multi-Factor Scalping System v2.3**：每笔净收益 −0.183%（t = −4.01），和同一天随机时刻进场比 +0.023%（t = 1.04）。

```bash
git clone repos/multifactor_scalping_v23_failureprove/
cd multifactor_scalping_v23_failureprove
py verify.py
```

### 257–258 · 第六十九轮事先登记的研究：“只有 CVD 和订单簿失衡两个信号有用”

事先登记：[事先登记_第六十九轮.md](repos/cvd_obi_two_signals_failureprove/事先登记_第六十九轮.md)。数据：Bybit 公开的逐笔成交和盘口历史（不转发）。

- **257 · CVD 方向和订单簿失衡一致就顺着做，拿 15 分钟**：每笔净收益 −0.127%（t = −22.06）；不扣成本 −0.017%；和随机时刻进场比 −0.014%（t = −2.70）。
- **258 · CVD 背离、订单簿失衡同方向就反着做，拿 15 分钟**：每笔净收益 −0.119%（t = −5.05）；不扣成本 −0.009%；和随机时刻进场比 −0.005%（t = −0.24）。

```bash
git clone repos/cvd_obi_two_signals_failureprove/
cd cvd_obi_two_signals_failureprove
py verify.py
```

### 259–263、266–268 · 第七十轮事先登记的研究：从 Quantpedia、QuantConnect 找来的四类说法

事先登记：[事先登记_第七十轮.md](repos/holiday_session_macd_hmm_failureprove/事先登记_第七十轮.md)。数据：Binance Vision（CC BY-NC-SA 4.0）、Coin Metrics 社区数据（CC BY-NC 4.0）。同一轮另有两条“待观察”（编号 264、265），不公开。

- **259 · 美国节假日前买入 BTC（节前一个交易日收盘买，节后一个交易日收盘卖）**：每笔净收益 +0.43%（t = 0.73），85 笔；不扣成本 +0.63%；比对照多 −0.11%（t = −0.18）。
- **260 · 美国节假日前买入 BTC，只在进场那天收盘创 5 天新高时做**：每笔净收益 +1.01%（t = 1.00），20 笔；不扣成本 +1.21%；比对照多 −0.19%（t = −0.20）。
- **261 · 21–23 点做多，只在周五做**：每笔净收益 −0.109%（t = −2.65），422 笔；不扣成本 +0.091%；比对照多 +0.016%（t = 0.36）。
- **262 · 21–23 点做多，只在上升日做（00:00 时价格在 50 日均线上方）**：每笔净收益 −0.136%（t = −6.48），1,594 笔；不扣成本 +0.064%；比对照多 −0.027%（t = −0.85）。
- **263 · 21–23 点做多，只在高波动日做（30 天波动率高于它一年的中位数）**：每笔净收益 −0.083%（t = −3.10），1,320 笔；不扣成本 +0.117%；比对照多 +0.072%（t = 2.17）。
- **266 · 日线 MACD 向上时做 1 小时 MACD 金叉，第一根非阳线收盘出**：每笔净收益 −0.163%（t = −6.06），1,516 笔；不扣成本 +0.037%；比对照多 +0.035%（t = 1.28）。
- **267 · 隐马尔可夫两状态模型，均值高的状态概率过半就持有 BTC**：择时超额 −9.2%/年（t = −0.83）；训练段 / 验证段 t −0.98 / −0.07；平移检验 p = 0.68；换仓 670 次。
- **268 · 隐马尔可夫两状态模型，方差小的状态概率过半就持有 BTC**：择时超额 −0.7%/年（t = −0.06）；训练段 / 验证段 t 0.40 / −0.96；平移检验 p = 0.32；换仓 670 次。

```bash
git clone repos/holiday_session_macd_hmm_failureprove/
cd holiday_session_macd_hmm_failureprove
py verify.py
```

### 270–279 · 第七十一到七十三轮事先登记的研究：BTC 信号做纳指、21–23 点挂单、CME 机构持仓、泡菜溢价

事先登记在仓库的 `r71/`、`r72/`、`r73/` 里。数据：FRED、Binance Vision、Coin Metrics、CFTC、Upbit（Upbit 和 FRED 的不转发）。编号 269 是待观察，不公开。

- **270 · BTC 跌破 30 天布林下轨（1 小时线，2 个标准差）就把纳指换成现金**：择时超额 −1.4%/年（t = −0.57）；训练段 / 验证段 t −1.89 / −0.26；平移检验 p = 0.51。
- **271 · BTC 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出**：每笔净收益 −0.016%（t = −0.94），2,404 笔；不扣成本 +0.064%；成本一进一出 0.08%。
- **272 · ETH 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出**：每笔净收益 +0.002%（t = 0.09），2,410 笔；不扣成本 +0.082%；成本一进一出 0.08%。
- **273 · CME 比特币期货里资产管理人的净多占比高于之前 26 周的中位数，就持有 BTC**：择时超额 +0.6%/年（t = 0.06）；训练段 / 验证段 t 1.10 / −1.11；平移检验 p = 0.43。
- **274 · CME 比特币期货里杠杆基金净空得比之前 26 周的中位数多，就持有 BTC**：择时超额 +20.5%/年（t = 1.86）；训练段 / 验证段 t 1.82 / 0.55；平移检验 p = 0.06。
- **275 · CME 比特币期货里散户（不用申报的小户）净多占比低于之前 26 周的中位数，就持有 BTC**：择时超额 −11.5%/年（t = −1.08）；训练段 / 验证段 t −1.29 / −0.03；平移检验 p = 0.81。
- **276 · CME 比特币期货里资产管理人的净多张数比 4 周前多，就持有 BTC**：择时超额 −17.9%/年（t = −1.62）；训练段 / 验证段 t −1.08 / −1.34；平移检验 p = 0.89。
- **277 · 泡菜溢价（7 天平均）低于之前一年的中位数就持有 BTC（反着韩国散户）**：择时超额 −8.4%/年（t = −0.72）；训练段 / 验证段 t −0.27 / −0.75；平移检验 p = 0.74。
- **278 · 泡菜溢价（7 天平均）到了之前一年的 90% 分位就卖 BTC，回到中位数以下再买**：择时超额 −11.2%/年（t = −1.06）；训练段 / 验证段 t −0.70 / −0.79；平移检验 p = 0.89。
- **279 · 泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH**：择时超额 −7.7%/年（t = −0.51）；训练段 / 验证段 t 0.19 / −0.65；平移检验 p = 0.71。

```bash
git clone repos/nasdaq_cot_kimchi_maker_failureprove/
cd nasdaq_cot_kimchi_maker_failureprove
py verify.py
```

### 280–282 · 第七十四轮事先登记的研究：Bitfinex 的 BTC 保证金多空仓位

事先登记：[事先登记_第七十四轮.md](repos/bitfinex_margin_positions_failureprove/事先登记_第七十四轮.md)。Bitfinex 的数据不转发。

- **280 · Bitfinex 的 BTC 保证金多头仓位比 30 天前多，就持有 BTC（跟着“Bitfinex 鲸鱼”）**：择时超额 −19.3%/年（t = −1.81）；训练段 / 验证段 t −1.43 / −1.11；平移检验 p = 0.94。
- **281 · Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC**：择时超额 −1.9%/年（t = −0.18）；训练段 / 验证段 t 0.03 / −0.41；平移检验 p = 0.47。
- **282 · Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空）**：6 个事件，每笔净收益 +2.3%（t = 0.54）；随手挑日子 +6.7%，差 −4.2%。

```bash
git clone repos/bitfinex_margin_positions_failureprove/
cd bitfinex_margin_positions_failureprove
py verify.py
```

### 286、288–290 · 第七十七到七十九轮事先登记的研究：经典趋势规则、山寨币 21–23 点挂单、跌一点就挂单接

事先登记在仓库的 `r77/`、`r78/`、`r79/` 里。编号 287 是待观察，不公开。

- **286 · 12 个月动量：月末收盘比 12 个月前高就持有 BTC 一个月**：择时超额 +7.1%/年（t = 0.82）；训练段 / 验证段 t 0.11 / 1.24；平移检验 p = 0.34。
- **288 · 200 日均线：每天收盘高于 200 日均线就持有 BTC**：择时超额 +16.2%/年（t = 1.63）；训练段 / 验证段 t 1.39 / 0.89；平移检验 p = 0.15。
- **289 · 21–23 点（UTC）在开盘价挂买单、23 点市价出，41 个山寨币永续每天等权**：每天组合净收益 −0.006%（t = −0.22）；不扣成本 +0.074%；比对照多 +0.069%（t = 2.61）。
- **290 · 0 点到 19 点开始的每个整点，在开盘价下方 0.20% 挂买单，2 小时后市价卖（43 个永续，每天等权）**：每天组合净收益 −0.053%（t = −8.00）；不扣成本 +0.027%；比对照多 +0.018%（t = 8.57）。

```bash
git clone repos/trend_session_dip_limit_failureprove/
cd trend_session_dip_limit_failureprove
py verify.py
```

### 291、293–295、297–303 · 第八十到八十四轮事先登记的研究：VIX、资金费、币的低波动因子、纳指日历和趋势

事先登记在仓库的 `r80/` 到 `r84/` 里。编号 292、296、304 是待观察，不公开。

- **291 · VIX 低于它之前一年的中位数就持有 BTC**：择时超额 +20.2%/年（t = 1.72）；训练段 / 验证段 t 2.44 / −0.69；平移检验 p = 0.036。
- **293 · VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC**：择时超额 +2.3%/年（t = 0.35）；训练段 / 验证段 t 0.01 / 0.47；平移检验 p = 0.252。
- **294 · BTC 资金费 7 天年化到了之前一年的 80% 分位（多头拥挤）就卖 BTC，回到中位数以下再买**：择时超额 −13.8%/年（t = −1.22）；训练段 / 验证段 t −0.78 / −1.03；平移检验 p = 0.938。
- **295 · BTC 资金费 7 天年化为正就持有 BTC**：择时超额 −16.9%/年（t = −2.46）；训练段 / 验证段 t −1.74 / −2.21；平移检验 p = 0.987。
- **297 · ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓**：择时超额 +11.9%/年（t = 1.32）；训练段 / 验证段 t 1.45 / −0.12；平移检验 p = 0.114。
- **298 · 41 个山寨币各自资金费 7 天年化 ≤ 0 就持有这个币，等权组合**：择时超额 +6.4%/年（t = 0.93）；训练段 / 验证段 t 0.66 / 0.52；平移检验 p = 0.293。
- **299 · 每周从市值前 50 的币里挑 30 天波动率最低的 10 个，等权只做多**：对币池的超额 +4.0%/年（t = 0.53）；训练段 / 验证段 t −0.29 / 1.06；比随机选 10 个多 +7.8%（t 1.00）。
- **300 · 每周挑 30 天最大单日涨幅最小的 10 个（反彩票），等权只做多**：对币池的超额 −5.7%/年（t = −0.73）；训练段 / 验证段 t −0.92 / −0.18；比随机选 10 个多 −1.9%（t −0.23）。
- **301 · 每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多**：对币池的超额 −0.1%/年（t = −0.02）；训练段 / 验证段 t −0.57 / 0.32；比随机选 10 个多 +3.7%（t 0.40）。
- **302 · 月末效应：只持有每个月最后 1 个交易日和下个月头 3 个交易日的纳指，其余时间拿现金**：择时超额 +1.2%/年（t = 1.06）；训练段 / 验证段 t 1.70 / 0.11；平移检验 p = 0.001。
- **303 · Faber 10 个月均线：月末收盘高于 10 个月平均就持有纳指一个月**：择时超额 +2.7%/年（t = 1.85）；训练段 / 验证段 t 0.80 / 1.67；平移检验 p = 0.040。

```bash
git clone repos/vix_funding_lowvol_nasdaq_failureprove/
cd vix_funding_lowvol_nasdaq_failureprove
py verify.py
```

### 308、311–320、322–325、327、330–333、336–338 · 第八十六到九十一轮事先登记的研究：时间序列模型、再平衡溢价、美股日历和事件、VIX 期货、国债拍卖

事先登记在仓库的 `r86/` 到 `r91/` 里。第 309、310、321、326、334、335、339–341 条不公开，编号 328、329 没有用。

- **308 · 动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的**：扣成本后年化 +2.4%（t = 1.66）；训练段 / 验证段 t 0.94 / 1.40。
- **311 · 论文原样：18 个币等权每天调仓做多，同样的币买入持有不调仓做空 70%**：择时超额 +7.3%/年（t = 0.79）；训练段 / 验证段 t −0.56 / 1.63。
- **312 · 市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池**：择时超额 −0.8%/年（t = −0.49）；训练段 / 验证段 t −0.90 / 0.51。
- **313 · 同 312，但多头每周调一次（少付成本）**：择时超额 −1.2%/年（t = −0.89）；训练段 / 验证段 t −1.01 / −0.06。
- **314 · ARIMA 预测 BTC 明天涨就持有（每周按 AIC 在 p、q ≤ 2 里选阶数，最近 730 天）**：择时超额 −28.2%/年（t = −2.57）；训练段 / 验证段 t −1.24 / −2.90；平移检验 p = 0.969。
- **315 · 同上，ETH**：择时超额 −13.6%/年（t = −0.93）；训练段 / 验证段 t −0.33 / −1.20；平移检验 p = 0.538。
- **316 · GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动)**：择时超额 +2.2%/年（t = 0.54）；训练段 / 验证段 t 0.20 / 0.86；平移检验 p = 0.263。
- **317 · 同上，ETH**：择时超额 +0.4%/年（t = 0.10）；训练段 / 验证段 t −0.19 / 1.20；平移检验 p = 0.441。
- **318 · SARIMA(1,0,0)(1,0,0)7 预测 BTC 明天涨就持有（周内季节性）**：择时超额 −25.9%/年（t = −2.99）；训练段 / 验证段 t −2.18 / −2.18；平移检验 p = 0.958。
- **319 · K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有**：择时超额 +0.4%/年（t = 1.00）；训练段 / 验证段 t 1.00 / −1.00；平移检验 p = 1.000。
- **320 · 十二月效应：只在 12 月持有美国股市，其余时间拿国债**：择时超额 +0.6%/年（t = 1.34）；训练段 / 验证段 t 1.20 / 0.65；平移检验 p = 0.078。
- **322 · 议息前漂移：只在按计划的议息声明公布那天持有美国股市**：择时超额 +0.1%/年（t = 0.13）；训练段 / 验证段 t 1.37 / −1.44；平移检验 p = 0.002。
- **323 · 期权到期周：只在每月第三个星期五所在的那一周持有**：择时超额 −2.4%/年（t = −2.48）；训练段 / 验证段 t −1.34 / −2.05；平移检验 p = 0.503。
- **324 · 发薪日：只持有每月 15 日（或之前最后一个交易日）和之后 2 个交易日**：择时超额 −2.3%/年（t = −3.72）；训练段 / 验证段 t −2.86 / −2.52；平移检验 p = 0.469。
- **325 · 波动率突破：收盘高于 20 日均线 + 1 个标准差就买入，跌回 20 日均线以下就卖**：择时超额 +2.7%/年（t = 3.21）；训练段 / 验证段 t 5.19 / −0.99；平移检验 p = 0.000。
- **327 · 杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回**：扣成本后年化 −5.2%（t = −0.58）；训练段 / 验证段 t −0.60 / 0.92。
- **330 · VIX 期货升水（每天的滚动收益 > 0.10 点）就做空前月 VIX 期货**：择时超额 +4.3%/年（t = 0.47）；训练段 / 验证段 t 0.90 / −0.21；平移检验 p = 0.202。
- **331 · VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货**：择时超额 +13.4%/年（t = 1.03）；训练段 / 验证段 t 1.05 / 0.40；平移检验 p = 0.030。
- **332 · 10 年期国债拍卖日收盘买入 10 年期国债，持有 5 个交易日**：择时超额 −0.3%/年（t = −0.70）；训练段 / 验证段 t 0.76 / −1.27；平移检验 p = 0.210。
- **333 · 一直持有 10 年期国债，只在 10 年期拍卖前 5 个交易日空仓**：择时超额 +0.4%/年（t = 0.84）；训练段 / 验证段 t −0.80 / 1.80；平移检验 p = 0.024。
- **336 · PF1 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有**：择时超额 −0.5%/年（t = −1.20）；训练段 / 验证段 t 0.84 / −2.40；平移检验 p = 0.064。
- **337 · OPX 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有**：择时超额 −0.5%/年（t = −0.82）；训练段 / 验证段 t −0.76 / −0.56；平移检验 p = 0.068。
- **338 · PAY 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有**：择时超额 −1.2%/年（t = −2.84）；训练段 / 验证段 t −1.68 / −2.34；平移检验 p = 0.156。

```bash
git clone repos/arima_garch_calendar_vix_auction_failureprove/
cd arima_garch_calendar_vix_auction_failureprove
py verify.py
```

### 342–358 · 第九十二到九十六轮事先登记的研究：predict.fun 的 BTC 5 分钟涨跌盘

起因是 dev.to 上 abrownfox001 博客讲的几种做法：方向引擎、开盘前挂单做市、最后几秒靠速度、到期后还在成交的几秒。每一轮的事先登记、代码、结果在仓库的 `r92/` 到 `r96/` 里，门槛 t ≥ 3.8。原始成交数据要自己用 predict.fun 的 API key 下载，不随仓库转发；`r92/verify.py` 用仓库里的逐笔收益重算。

- **342 · predict.fun BTC 5 分钟涨跌：公允价（币安价相对开盘价、开盘前 30 分钟波动率），只买 45–55¢，拿到结算**：1,903 笔，每笔净 −4.54%（t = −2.04）。
- **343 · 同上 + 每 15 秒重算、没把握就卖掉（刮单）**：1,903 笔，每笔净 −5.08%（t = −5.03）。
- **344 · 逻辑回归（偏离、10/30/60 秒动量、主动买卖差、时点），逐日向前训练 + 刮单**：1,489 笔，每笔净 −5.65%（t = −4.90）。
- **345 · 顺方向买 50–70¢ 的热门方**：2,525 笔，每笔净 −2.55%（t = −1.83）。
- **346 · 低于公允价 2¢ 以上就买（扫单）**：3,828 笔，每笔净 −3.04%（t = −2.16）。
- **347 · 最后 30 秒按快照狙击**：1,337 笔，每笔净 −0.60%（t = −0.31）。
- **348 · 开盘前两边挂单做市，训练段 81 组参数里选最好的**：验证段 2,016 期，每期 +$0.064（t = 0.32）。
- **349 · 开盘前两边挂单做市，照博客的价位（买 0.50、卖 0.52）**：4,032 期，每期 −$0.412（t = −2.11）。
- **350 · 按开盘前吃单的净方向只挂一边**：4,032 期，每期 −$0.149（t = −1.08）。
- **351 · 按前 5 分钟 BTC 涨跌的反方向只挂一边**：4,032 期，每期 −$0.102（t = −0.58）。
- **352 · 按开盘前吃单的净方向吃单**：1,883 笔，每笔净 −4.0%（t = −1.80）。
- **353 · 按前 5 分钟反方向吃单**：2,186 笔，每笔净 −1.7%（t = −0.84）。
- **354 · 最后 5 秒买比公允价便宜 10¢ 以上的一边，假设延迟 250 毫秒**：422 笔，每笔净 +23.1%（t = 1.73）。
- **355 · 同上，延迟 1 秒**：458 笔，每笔净 +35.7%（t = 2.00）。
- **356 · 结束前 35 到 6 秒进场，10¢ 止盈 / 止损**：1,181 笔，每笔净 −4.3%（t = −1.49）。
- **357 · 到期后 250 毫秒起买币安判断的赢家**：41 笔，每笔净 +1.4%（t = 0.28）。
- **358 · 到期后 1 秒起买币安判断的赢家**：18 笔，每笔净 −6.4%（t = −0.77）。

```bash
git clone repos/predictfun_btc5m_failureprove/
cd predictfun_btc5m_failureprove/r92
py verify.py
```

### 366、368、371、373、375–378 · 第九十八到一百零三轮事先登记的研究：均线突破加 ATR 的组合、币安上币、期货到期窗口

事先登记在仓库的 `r98/` 到 `r103/` 里（第九十九轮没有失败的条目）。第 363–365、367、369、370、372、374 条不公开。第 102、103 轮是"结构性原因"方向：上币后早期持有者能卖、到期结算那一小时的对冲。

- **366 · ETH 日线：200 日均线 + 20 日新高突破 + 2 倍 ATR 止损，资金费或持仓量过热时仓位减半**：择时超额 +1.4%/年（t = 0.98）；训练段 / 验证段 t 0.91 / 0.55。
- **368 · ETH 日线同上（不减半），进场再要求成交量大于之前 20 天平均**：择时超额 +3.2%/年（t = 2.00）；训练段 / 验证段 t 1.77 / 0.83。
- **371 · 同一套突破规则用在每天成交额第 11 到 40 名的币上**：超额 +21%/年（t = 1.69）；训练段 / 验证段 t 0.63 / 1.69；最大回撤 −53%。
- **373 · 同一套突破规则用在 49 个美股行业组合上（1928 年起）**：超额 +2.6%/年（t = 2.79）；训练段 / 验证段 t 4.46 / −0.68。
- **375 · 币安现货上线 7 天后做空同名永续，持有 7 天**：54 次，每次净 +5.6%（t = 1.08）；训练段 t −0.94。
- **376 · 新永续上线第 2 天到第 7 天做空**：901 次，每次净 +1.7%（t = 1.60）；训练段 / 验证段 t 1.95 / 0.59。
- **377 · CME 比特币期货到期日伦敦 15:00–16:00 做空 BTC**：82 次，每次净 −0.15%（t = −1.42）。
- **378 · 币安季度合约交割日 07:00–08:00 UTC 做空 BTC**：25 次，每次净 −0.10%（t = −0.64）。

```bash
git clone repos/trend_listing_expiry_failureprove/
cd trend_listing_expiry_failureprove
py verify.py              # 第 98、100 轮自带数据
py verify.py --download   # 五轮全部重跑
```

### 379–386 · 第一百零四到一百零六轮事先登记的研究：Hyperliquid 大爆仓之后、币安季度合约基差、特征池概率模型

第 104 轮用 metpie/hyperliquid-liquidation-events 整理的真实强平成交（2025-03-22 到 05-25，CC BY 4.0），价格用币安永续 1 分钟线；第 105 轮用币安 Vision 的现货和 U 本位季度合约日线（2021-01 到 2026-09）；第 106 轮照一个"特征池 + 训练概率"工具的流程自己实现，所有交易都是样本外预测。事先登记在仓库的 `r104/` 到 `r106/` 里。

- **379 · Hyperliquid 上一个币 5 分钟内多头被强平 ≥ 25 万美元，之后在币安永续做多，持有 60 分钟**：456 次，每次净 −0.40%（t = −1.88），胜率 44%。
- **380 · 空头被强平 ≥ 25 万美元之后做空，持有 60 分钟**：359 次，每次净 −0.40%（t = −2.13），胜率 39%。
- **381 · BTC 期现套利：季度合约年化基差 ≥ 10% 买现货卖季度，< 3% 或临近到期平**：相对无风险利率年化超额 +3.3%（t = 1.72）；前后两段 t 0.95 / 1.96。
- **382 · ETH 期现套利，同上**：年化超额 +3.0%（t = 1.46）；前后两段 t 0.65 / 2.12。
- **383 · BTC 基差升到之前一年 90% 分位以上就做空 7 天**：13 次，每次净 −2.7%（t = −1.54）。
- **384 · ETH，同上**：9 次，每次净 −3.3%（t = −1.24）。
- **385 · 16 个 K 线和"聪明钱代理"特征，单变量 AUC + 去相关 + L1 逻辑回归，每季度滚动重训，概率前 10% 做多（10 个大币 1 小时线）**：样本外 18,324 笔，每笔净 −0.21%（t = −9.12）；AUC 0.514。
- **386 · 同上，做空模型、做空**：14,271 笔，每笔净 −0.15%（t = −6.55）；AUC 0.515。

```bash
git clone repos/hl_liq_basis_featurepool_failureprove/
cd hl_liq_basis_featurepool_failureprove
py verify.py
```

### 387–396 · 第一百零七、一百零八轮事先登记的研究：纳指100 / QQQ 价格行为波段交易

用户的思路：用技术分析和价格行为在纳指100 上做波段。三种最常见的做法（趋势回调、突破回踩、内包线），只做多、日线，2005–2026 年；第一百零八轮另加"大盘缓慢上涨"条件和放宽止损。主统计是每笔减同期 QQQ 的超额。数据是 Yahoo Finance 日线（不转发，给下载脚本），用的是现在的成分（幸存者偏差，偏乐观）。

- **387 · 纳指100 成分股趋势回调：200 日线上、50 日线向上、回踩 20 日 EMA 收强阳，突破信号 K 线高点买，止损信号低点、目标 2R、最长 10 天**：6,922 笔，每笔净 +0.19%，减同期 QQQ −0.17%（t = −2.88）。
- **388 · 纳指100 成分股突破 55 日新高后回踩突破位收阳，次日开盘买**：8,449 笔，每笔净 +0.05%，超额 −0.08%（t = −1.89）。
- **389 · 纳指100 成分股上升趋势里的内包线，突破母线高点买**：8,509 笔，每笔净 +0.02%，超额 −0.33%（t = −6.62）。
- **390 · 387 的规则用在 QQQ、SPY 本身**：207 笔，每笔净 +0.15%，超额 −0.26%（t = −5.14）。
- **391 · 387 + 大盘缓慢上涨（QQQ 在 200 日线上、50 日线向上、20 天波动低于一年中位数）**：3,637 笔，超额 −0.24%（t = −3.64）。
- **392 · 388 + 大盘缓慢上涨**：4,973 笔，超额 −0.10%（t = −2.20）。
- **393 · 389 + 大盘缓慢上涨**：4,774 笔，超额 −0.37%（t = −5.82）。
- **394 · 391，止损放宽到 1.5 倍 ATR14**：3,425 笔，每笔净 +0.23%，超额 −0.15%（t = −1.78）。
- **395 · 392，止损放宽到 1.5 倍 ATR14**：4,572 笔，每笔净 +0.17%，超额 −0.03%（t = −0.48）。
- **396 · 393，止损放宽到 1.5 倍 ATR14**：4,534 笔，超额 −0.32%（t = −4.30）。

附带："缓慢上涨"的日子（43% 的交易日）QQQ 年化约 10%，其余日子约 21%。

```bash
git clone repos/ndx_price_action_swing_failureprove/
cd ndx_price_action_swing_failureprove
py verify.py
```

### 397–399 · 第一百零九轮事先登记的研究：现货带动还是合约带动

起因是开源看盘终端 zadescoxp/order-flow-screener 的 Spot/Perp CVD 面板里的说法：现货带动的行情更真实，合约带动的更容易回吐。用币安现货和永续 1 小时线的主动买卖净额（美元）检验，2020-01 到 2026-10，在永续上交易，每边 0.10%。原工具是多家交易所加总、按 5 分钟算，这里只有币安、按 1 小时算。

- **397 · 现货带动的大波动顺着做（现货主动买卖净额 ≥ 合约的 1.5 倍、方向和这一小时涨跌相同），持有 24 小时，10 个大币**：3,180 笔，每笔净 −0.05%（t = −0.26）。
- **398 · 合约带动的大波动反着做，持有 24 小时**：13,096 笔，每笔净 −0.17%（t = −2.38）。
- **399 · 现货和合约净额方向相反时跟现货，持有 24 小时**：12,600 笔，每笔净 −0.20%（t = −3.41）。

对照：不分谁带动的全部大波动，顺着做 −0.11%（t −1.48），反着做 −0.29%（t −3.85）。

```bash
git clone repos/spot_perp_flow_leader_failureprove/
cd spot_perp_flow_leader_failureprove
py verify.py
```

### 400–401 · 第一百一十轮事先登记的研究：成交额前 20 的永续全部做空、拿一年不动

起因是别人给的一个做法：2025-12-02 选成交额前 20 的 USDT 永续各做空 5 USDT，拿到 2026-12-01。照原样复现：选出的 20 个币和对方名单相同，只算价格期末净值 136.87（本金 100），途中最低 83.24；算上资金费（−13.36，其中 PIPPIN 一条腿 −15.39）和手续费是 123.35，同期只做空 BTC 是 130.81。把同一规则放到 2020 年以来每个月：

- **400 · 每月按 7 天成交额选币安 USDT 永续前 20 名，全部 1 倍做空、等权、不调仓不止损，拿 12 个月（2020-05 到 2026-11，79 批重叠持有）**：月均 −3.1%（t = −0.67）；79 批里 21 批途中净值跌破 −100%，最差一批期末 −630%。
- **401 · 同上，不含 BTC、ETH**：月均 −2.4%（t = −0.51）。

分年合计（本金的倍数）：2020 年 −0.68，2021 年 −2.92，2022 年 +1.18，2023 年 −0.73，2024 年 −0.30，2025 年 +0.70，2026 年 +0.34。对做空 BTC 回归后的截距不显著（t 0.94）。

```bash
git clone repos/short_top20_perps_hold_failureprove/
cd short_top20_perps_hold_failureprove
py verify.py
```

### 405–406 · 第一百一十三轮事先登记的研究：MQL5 文章里的“波动率突破”系统

来源是 MQL5 文章 19459。标题叫突破，按代码读是另一回事：每天 10:00–12:00 记一个区间，之后价格第一次碰到区间高点时，只有已经高出 2 倍 ATR 才买，否则卖。第一次碰到高点时价格就在高点，所以 6,033 笔里顺势单是 0 笔，实际做的是碰高点做空、碰低点做多。止损止盈按文字说明用 1.5 和 2 倍区间宽度（代码里多除了一个 100）。文章没写品种，回测只有两个月的截图。放到币安 BTC、ETH 永续 1 分钟线上，2020-01 到 2026-11，区间按 UTC，周末不做，每边 0.07%，没做移动止损。

- **405 · BTC**：3,031 笔，每笔净 −0.12%（t = −2.46），胜率 42.6%。
- **406 · ETH**：3,002 笔，每笔净 −0.11%（t = −2.25），胜率 43.3%。

对照：区间改成 UTC+2 是 −0.09% / −0.13%，UTC+3 是 −0.15% / −0.23%；正着做（碰高点买、碰低点卖）是 −0.20% / −0.23%。两个方向扣成本前都在 0 附近，扣掉来回 0.14% 的成本后都亏。

```bash
git clone repos/mql5_range_fade_failureprove/
cd mql5_range_fade_failureprove
py verify.py
```

### 407–409 · 第一百一十七轮事先登记的研究：MQL5 文章里的三个 SMC 做法

来源是 MQL5 文章 16340。文章的 EA 去重写错（同一个突破可能每根 K 线都开一单）、订单块和缺口不失效、止损止盈是固定点数、回测只有两个月截图，所以不照搬代码，只把它比常见 SMC 多出来的三个做法套在标准 SMC 结构上测（摆动点左右各 3 根，订单块 = 破结构前最后一根反向 K 线，区域 120 根过期、收盘越过外沿作废）。六个币永续，2020-01 到 2026-11，1 小时信号、1 分钟判先后，止盈 2R，吃单每边 0.07%、挂单 0.02%。

- **407 · 订单块 + 61.8% 回撤**：5,827 笔，每笔净 −0.161R（t = −7.64）。不扣成本 −0.001R，比不加这个条件的订单块回踩（+0.027R）还差。
- **408 · 缺口中点挂单**：31,629 笔，每笔净 −0.231R（t = −20.36）。比随手进场好 +0.026R（t 2.74），但止损中位只有价格的 0.37%，每笔成本 0.25R。
- **409 · 破结构就追**：24,088 笔，每笔净 −0.017R（t = −1.05）。止损远（中位 3.1%），不扣成本 +0.034R，和随手进场分不出来（t 0.82）。

加 4 小时结构同向过滤，四种都没有变好。

```bash
git clone repos/mql5_smc_ob_fvg_bos_failureprove/
cd mql5_smc_ob_fvg_bos_failureprove
py verify.py
```

### 410–416 · 第一百一十八轮：MQL5 MT4 代码库下载最多的 EA

把 MQL5 中文站 MT4 代码库 EA 分类的 378 个全部抓下来，按下载次数从高往低读源码，留下规则写死、用标准指标、一次一单、不加倍加仓的，照源码搬到币安永续上。这些 EA 原本是给欧元美元写的，点数统一换成 ATR 倍数（1 小时 1 点 = ATR14÷12，5 分钟 ÷3.5），服务器时间按 GMT+2。7 个全部扣费后为负，没有一个接近门槛 3.89。DayTrading 胜率 82.5% 却每笔亏 1.31%：没有止损，偶尔一笔亏光前面所有。Moving Average、PROphet、MA2CCI 费前有 0.03–0.09%，扣掉 0.14% 来回费用就没了。

```bash
git clone repos/mql5_codebase_top_ea_failureprove/
cd mql5_codebase_top_ea_failureprove
py verify.py
```

### 417–429 · 第一百一十九轮：MQL5 代码库全量翻查第 1 批

把 MQL5 中文站 MT4、MT5 两边的 EA 全部 1,858 个抓下来，按代码特征分类，规则型的按下载次数排队一批批测。这一批是下载量前 60 名里能写成明确规则的 13 个，做法同 410–416。全部扣费后不显著为正：费前大多在 0 附近，扣掉手续费就是负的；胜率高的（10 pips 83%、OpenTiks 81%）都是小止盈大止损或没有止损。Universum 3.0 扣费后 +0.19% 但 t 只有 1.37，2023 年以后为负。

```bash
git clone repos/mql5_codebase_batch1_failureprove/
cd mql5_codebase_batch1_failureprove
py verify.py
```

### 430–492 · 第一百二十轮：MQL5 代码库全量翻查第 2 批

排队清单接着往下 100 个 EA，4 个子助手按同一份说明读源码翻成函数（只读源码、不碰行情、合成数据自检），我核对后登记再跑。登记 67 个，这里是 63 个失败的；费前大多在 0 附近，扣掉来回 0.14% 就是负的，13 个显著为负。

```bash
git clone repos/mql5_codebase_batch2_failureprove/
cd mql5_codebase_batch2_failureprove
py verify.py
```

### 493–546 · 第一百二十一轮：MQL5 代码库全量翻查第 3 批

接着第 2 批往下 100 个 EA，同样由 4 个子助手翻译、我核对后登记再跑。登记 55 个，54 个有交易，全部失败；几个费前比随机略好的（海龟、3 Screens、3sma 等），多出的那点不够付手续费。

```bash
git clone repos/mql5_codebase_batch3_failureprove/
cd mql5_codebase_batch3_failureprove
py verify.py
```

### 547–610 · 第一百二十二轮：MQL5 代码库全量翻查第 4 批

接着第 3 批往下 100 个 EA，同样由 4 个子助手翻译、我核对后登记再跑。登记 64 个，全部失败；扣费后为正的 11 个，t 都不到 1.3。

```bash
git clone repos/mql5_codebase_batch4_failureprove/
cd mql5_codebase_batch4_failureprove
py verify.py
```

### 611–671 · 第一百二十三轮：MQL5 代码库全量翻查第 5 批

接着第 4 批往下 100 个 EA（这批 95 个是 MT5），同样由 4 个子助手翻译、我核对后登记再跑。登记 62 个，这里是 61 个失败的。

```bash
git clone repos/mql5_codebase_batch5_failureprove/
cd mql5_codebase_batch5_failureprove
py verify.py
```

### 672–724 · 第一百二十四轮：MQL5 代码库全量翻查第 6 批

接着第 5 批往下 100 个 EA，同样由 4 个子助手翻译、我核对后登记再跑。登记 53 个，全部失败。

```bash
git clone repos/mql5_codebase_batch6_failureprove/
cd mql5_codebase_batch6_failureprove
py verify.py
```

### 725–773 · 第一百二十五轮：MQL5 代码库全量翻查第 7 批

接着第 6 批往下 100 个 EA，同样由 4 个子助手翻译、我核对后登记再跑。登记 50 个，这里是 49 个失败的。

```bash
git clone repos/mql5_codebase_batch7_failureprove/
cd mql5_codebase_batch7_failureprove
py verify.py
```

### 774–797 · 第一百二十六轮：MQL5 代码库全量翻查第 8 批（规则型最后一批）

排队清单剩下的 60 个 EA，3 个子助手翻译、我核对后登记再跑。登记 25 个，这里是 24 个失败的。到这里规则型 EA 全部读完。

```bash
git clone repos/mql5_codebase_batch8_failureprove/
cd mql5_codebase_batch8_failureprove
py verify.py
```

### 798–846 · MQL5 代码库全量翻查 · 第二阶段第 1 批（第一百二十七轮）

第二阶段测要自定义指标的 EA（按下载量前 100 个），4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 50 个：49 个有交易全部失败，1 个（MT5 318）没有交易。MQL5 向导「K 线形态 + 振荡器」那批在加密货币上形态很少出现，单子主要靠振荡器穿 20/80 开，全部为负。

```bash
git clone repos/mql5_codebase_p2batch1_failureprove/
cd mql5_codebase_p2batch1_failureprove
py verify.py
```

### 847–923 · MQL5 代码库全量翻查 · 第二阶段第 2 批（第一百二十八轮）

第二阶段要自定义指标的 EA，按下载量第 101–200 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 81 个，77 个失败；多数是 Kositsin 的 Exp_ 系列（指标颜色翻转开平仓），扣费后都不显著为正。

```bash
git clone repos/mql5_codebase_p2batch2_failureprove/
cd mql5_codebase_p2batch2_failureprove
py verify.py
```

### 924–1004 · MQL5 代码库全量翻查 · 第二阶段第 3 批（第一百二十九轮）

第二阶段要自定义指标的 EA，按下载量第 201–300 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 82 个，81 个失败，扣费后都不显著为正。

```bash
git clone https://github.com/runningshark/mql5_codebase_p2batch3_failureprove
cd mql5_codebase_p2batch3_failureprove
py verify.py
```

### 1005–1086 · MQL5 代码库全量翻查 · 第二阶段第 4 批（第一百三十轮）

第二阶段要自定义指标的 EA，按下载量第 301–400 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 85 个，82 个失败，扣费后都不显著为正。

```bash
git clone https://github.com/runningshark/mql5_codebase_p2batch4_failureprove
cd mql5_codebase_p2batch4_failureprove
py verify.py
```

### 1087–1185 · MQL5 代码库全量翻查 · 第二阶段第 5 批（第一百三十一轮，第二阶段最后一批）

第二阶段要自定义指标的 EA，按下载量第 401–511 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 100 个，99 个失败，扣费后都不显著为正。

```bash
git clone https://github.com/runningshark/mql5_codebase_p2batch5_failureprove
cd mql5_codebase_p2batch5_failureprove
py verify.py
```

### 1186–1265 · MQL5 代码库全量翻查 · 第三阶段第 1 批（第一百三十二轮）

第三阶段：当初被自动粗筛整类排除（马丁/网格、工具、多品种、新闻、机器学习、画线）的 639 个 EA 逐个读源码复查，321 个判为可测。这一批是按下载量前 100 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 85 个，80 个失败，扣费后都不显著为正。

```bash
git clone https://github.com/runningshark/mql5_codebase_p3batch1_failureprove
cd mql5_codebase_p3batch1_failureprove
py verify.py
```

### 1266–1349 · MQL5 代码库全量翻查 · 第三阶段第 2 批（第一百三十三轮）

第三阶段（自动粗筛误排除、复查判为可测的 321 个 EA）按下载量第 101–200 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 87 个，84 个失败，扣费后都不显著为正。

```bash
git clone https://github.com/runningshark/mql5_codebase_p3batch2_failureprove
cd mql5_codebase_p3batch2_failureprove
py verify.py
```

### 1350–1460 · MQL5 代码库全量翻查 · 第三阶段第 3 批（第一百三十四轮，最后一批）

第三阶段（自动粗筛误排除、复查判为可测的 321 个 EA）按下载量第 201–321 个，4 个子助手把 EA 和指标一起从源码翻成 Python，先登记再跑。登记 114 个，111 个失败，扣费后都不显著为正。至此 MQL5 代码库 1,858 个 EA 全部看完。

```bash
git clone https://github.com/runningshark/mql5_codebase_p3batch3_failureprove
cd mql5_codebase_p3batch3_failureprove
py verify.py
```

---

## 入库规则

1. **必须有代码和数据。** 只贴结论的文章不收。
2. **必须做样本外 / 扣成本。** 全区间最优参数的回测不叫证据。
3. **必须给复现命令。** 别人 clone 下来跑不通的，视为没做过。
4. **不删原始档案。** 失败也要保留原始参数和输出，方便日后确认"不是当时手滑"。
5. **不美化。** 亏就是亏，回撤 86% 就写 86%。

## 判定标准

一条策略被记成"失败"，满足任一即可：

- 样本外收益为负，或扣掉手续费/滑点/资金费后不显著；
- 收益来自单边 beta / 杠杆暴露，而不是信号本身；
- 参数稍一扰动就翻负（过拟合）；
- 默认参数下根本没有交易（逻辑写死或阈值不可达）；
- 加到现成策略上的指标或过滤条件，和"不加"的同一策略对照后没有改善（记为"指标无效"，例如 09、11）；
- 没有亏损，但收益已衰减到不值得占用资金和承担尾部风险（记为"收益衰减"，例如 10）；
- 作为基准有参考价值、但风险控制还不能直接实盘的规则（记为"基准·待改进"，例如 12）。

## 为什么公开

因为失败样本比成功样本稀有。成功案例永远有幸存者偏差，而"这条路我走过，是死的"至少能省掉别人的三个月。

## 相关

- [crypto-quant-dashboard](https://github.com/runningshark/crypto-quant-dashboard) —— 在跑的数据看板（只读，不下单）
- 条目模板：[_template.md](_template.md)
