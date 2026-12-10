# tv_ict_harmonic_ml_failureprove

**TradingView 上流行、之前没测过的 14 个方向：登记的 18 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 145 到 162 条。

这 18 条来自同一次事先登记的研究（第四十三到四十六轮），共用一套代码和数据。检验的问题是：ICT 的几种日内做法、SMT 背离、成交量分布、谐波形态、趋势线突破、威科夫、艾略特波浪、砖形图、机器学习类脚本、江恩角度线，在同样的方向、同样的止损下，按信号进场比随手进场好不好，扣成本以后能不能赚钱。

**限制**：这些方向每一个在 TradingView 上都有很多脚本，写法各不相同，有些闭源。这里不是逐行移植某一个脚本，而是按最常见的教法各写一条明确的规则；结论只对这里写下的规则成立，不能说这个方向的所有脚本都没用。

| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 145 | I1 | AMD / Power of Three（亚洲时段区间被扫以后反着做） | 确认失败（比随手进场还差一点） | 14,921 | 33% | −0.256 | −15.17 | −0.030 | −1.96 | [详情](reports/145_I1_amd_power_of_three.md) |
| 146 | I2 | 前一天高低点突破 | 确认失败（和随手进场一样） | 14,322 | 34% | −0.139 | −8.09 | +0.009 | 0.53 | [详情](reports/146_I2_prev_day_high_low_breakout.md) |
| 147 | I3 | Killzone（伦敦、纽约开盘时段突破） | 确认失败（和随手进场一样） | 18,836 | 35% | −0.161 | −9.62 | +0.015 | 0.96 | [详情](reports/147_I3_killzone_breakout.md) |
| 148 | I4 | 结构突破 BOS（顺势） | 确认失败（和随手进场一样） | 6,814 | 36% | −0.086 | −3.80 | −0.008 | −0.36 | [详情](reports/148_I4_bos.md) |
| 149 | I5 | 结构转变 CHoCH（反转） | 确认失败（好一点但不显著） | 8,246 | 38% | −0.052 | −3.07 | +0.026 | 1.54 | [详情](reports/149_I5_choch.md) |
| 150 | I6 | OTE 最佳入场区（回撤 0.62–0.79） | 确认失败（扣成本后亏） | 13,304 | 42% | −0.157 | −11.75 | −0.046 | −3.60 | [详情](reports/150_I6_ote.md) |
| 151 | S1 | SMT 背离（BTC 和 ETH） | 确认失败（和随手进场一样） | 1,037 | 35% | −0.182 | −3.85 | +0.021 | 0.45 | [详情](reports/151_S1_smt_divergence_btc_eth.md) |
| 152 | V1 | 成交量分布：POC 回踩 | 确认失败（比随手进场还差一点） | 8,124 | 34% | −0.159 | −9.24 | −0.031 | −1.95 | [详情](reports/152_V1_poc_retest.md) |
| 153 | V2 | 成交量分布：收回价值区 | 确认失败（扣成本后亏） | 15,422 | 35% | −0.218 | −12.27 | −0.015 | −0.89 | [详情](reports/153_V2_value_area_reentry.md) |
| 154 | H1 | 谐波形态（Gartley、蝙蝠、蝴蝶） | 确认失败（和随手进场一样） | 669 | 38% | −0.072 | −1.30 | +0.055 | 0.97 | [详情](reports/154_H1_harmonic_patterns.md) |
| 155 | T1 | 自动趋势线突破 | 确认失败（和随手进场一样） | 10,575 | 36% | −0.123 | −7.40 | +0.007 | 0.44 | [详情](reports/155_T1_auto_trendline_break.md) |
| 156 | W1 | 威科夫弹簧、上冲回落 | 确认失败（和随手进场一样） | 11,770 | 33% | −0.203 | −10.47 | −0.020 | −1.09 | [详情](reports/156_W1_wyckoff_spring_upthrust.md) |
| 157 | E1 | 艾略特波浪（买第 5 浪） | 确认失败（和随手进场一样） | 2,067 | 34% | −0.146 | −3.74 | −0.016 | −0.43 | [详情](reports/157_E1_elliott_wave5.md) |
| 158 | R1 | 砖形图转向 | 确认失败（好一点但不显著） | 9,859 | 39% | −0.050 | −2.79 | +0.021 | 1.18 | [详情](reports/158_R1_renko_reversal.md) |
| 159 | R2 | 三线反转图转向 | 确认失败（和随手进场一样） | 12,418 | 37% | −0.105 | −7.33 | −0.003 | −0.21 | [详情](reports/159_R2_three_line_break.md) |
| 160 | M1 | Lorentzian 近邻分类 | 确认失败（和随手进场一样） | 40,106 | 35% | −0.106 | −13.88 | 0.000 | 0.04 | [详情](reports/160_M1_lorentzian_knn.md) |
| 161 | M2 | K 均值自适应 SuperTrend | 确认失败（好一点但不显著） | 18,560 | 36% | −0.109 | −7.66 | +0.016 | 1.19 | [详情](reports/161_M2_kmeans_supertrend.md) |
| 162 | N1 | 江恩 1×1 角度线回踩 | 确认失败（和随手进场一样） | 7,507 | 34% | −0.139 | −6.87 | −0.014 | −0.72 | [详情](reports/162_N1_gann_1x1.md) |

R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损距离、在前后 30 天里随机进场的对照，两边毛 R 之差。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第四十三到四十六轮.md](事先登记_第四十三到四十六轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 4 分钟）；单条用 `py verify.py H1`；自检 `py selftest.py`
- 代码：`signals.py`（18 种信号）、`specs.py`（进场、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、成交、随手进场的对照、统计）
- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_ict_harmonic_ml_failureprove && cd repos/tv_ict_harmonic_ml_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
