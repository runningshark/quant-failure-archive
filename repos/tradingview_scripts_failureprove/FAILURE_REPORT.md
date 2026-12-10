# 第二十二轮：TradingView 社区热门脚本（14 种指标、36 条规则；登记 2 组，2 组失败）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive) 的第 120、121 条。每一条单独的档案在 [reports/](reports/)，这份是总览。

## 一句话结论

TradingView 社区里流传最广的 14 个开源脚本（Squeeze Momentum、AlphaTrend、HalfTrend、Range Filter、QQE、OTT、Hull Suite 等），用默认参数测了 36 条日线规则：在 BTC 上最好的一条 t 2.59（p = 0.073），在每季度 10 个币上最好的一条 t 1.64（p = 0.383），都和运气分不出来。

## 原始声称

- 作者 / 出处：TradingView 社区的开源脚本：LazyBear（Squeeze Momentum、Coral Trend、Waddah Attar Explosion）、KivancOzbilgic（AlphaTrend、OTT、Tillson T3、MavilimW）、everget（HalfTrend）、DonovanWall 和 guikroth（Range Filter）、InSilico（Hull Suite）、ChrisMoody（Williams Vix Fix）、LonesomeTheBlue（Pivot Point SuperTrend），以及 QQE、Trend Magic 的常见版本。这些脚本在社区和教程里流传很广（比如 Coral Trend 的 MT4/MT5 移植版说原脚本有 1 万多人收藏）。
- 声称的收益、回撤、样本外区间：按脚本的买卖信号做，比一直拿着强。脚本页面一般只有带买卖箭头的图，没有统一的数字。
- 声称使用的数据与成本假设：脚本页面的图通常是单个品种、单组参数、不扣成本、挑过的那一段行情。

## 复核方法

- 被检验的规则：14 种指标、36 条只做多的日线规则，每条每天收盘给出持有或空仓，从下一天开始计收益：Squeeze Momentum、Coral Trend、Waddah Attar Explosion（LazyBear），AlphaTrend、OTT、Tillson T3、MavilimW（KivancOzbilgic），HalfTrend（everget），Range Filter（DonovanWall 原作、guikroth 版），Hull Suite（InSilico），Williams Vix Fix（ChrisMoody），Pivot Point SuperTrend（LonesomeTheBlue），QQE，Trend Magic。都是 TradingView 社区里流传最广、第三轮（合集第 30 条）和第二十一轮（第 118–119 条）没有测过的开源脚本；每个用脚本作者的默认参数，按原脚本（Pine Script）的算法重写，有的加一两个常见变体。完整清单见[《事先登记_第二十二轮》](事先登记_第二十二轮.md)第 3 节，代码在 [zoo.py](zoo.py)（通用函数在 [zoo21.py](zoo21.py)，和第二十一轮相同）。
- 两组：**A · BTC**（BTCUSDT 现货，2018-09-01 到 2026-10-31）；**B · 每季度 10 个币**（U 本位永续合约，资金费照算，2020-04-01 到 2026-10-31）。每个季度第一天按现货成交额选 10 个币（和第十到二十一轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。
- 数据：Binance Vision 的官方文件（CC BY-NC-SA 4.0），和第 118–119 条相同，见 [data/README.md](data/README.md)。
- 复现方式：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《事先登记_第二十二轮》](事先登记_第二十二轮.md)，规则的代码也在那之前写好，SHA-256 记在 [登记哈希.txt](登记哈希.txt)。
- 成本：单边 0.10%，仓位每变一次付一次；B 组币进出币池的买卖同样付，持有的合约付资金费。
- 统计量：每条规则的日净收益对基准回归（A 组对“一直持有 BTC”；B 组对“一直持有 BTC 永续合约”和“一直持有币池里的 10 个币”，按价格算），截距的 t 值（Newey-West，滞后 10 天）；Reality Check 取 36 条规则里 t 的最大值，平稳自助法（块长 10 天，10,000 次）。累计 116 个事先登记的检验，通过要 p < 0.000216，并且训练段（到 2023 年底）选出的最好规则在验证段 t ≥ 2、成本翻倍后 p < 0.05。
- 自检（`selftest.py`）：15 条规则用不依赖 pandas 的逐日循环另写一遍，仓位逐日相同；截短数据后截止日以前的收益和换手完全不变；自助法的块均值另算一遍一致；错位对照 40 次 p 的中位数 0.64；超额和 t 另用矩阵写法算一遍一致。

## 实际数字

| # | 组 | 区间 | 最好的一条 | 它的 t | Reality Check p | 95% 分位 | 训练段最好的规则 → 验证段 | 结论 | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 120 | BTC | 2018-09-01 到 2026-10-31 | AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖 | 2.59 | 0.073 | 2.76 | AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖：+4.1%/年，t 0.31 | 确认失败（最好的一条和运气分不出来） | [详情](reports/120_A_btc_tradingview_scripts.md) |
| 121 | 每季度 10 个币（永续合约） | 2020-04-01 到 2026-10-31 | QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有 | 1.64 | 0.383 | 2.69 | 绿柱高过爆发线和死区时持有：−0.7%/年，t −0.05 | 确认失败（没有一条 t > 2） | [详情](reports/121_B_alt10_tradingview_scripts.md) |

- BTC：36 条里 83% 超额为正，t > 2 的 3 条，t 的中位数 1.12；成本翻倍 p 0.091，零成本 p 0.049，晚一天执行 p 0.057。
- 10 个币：69% 超额为正，t > 2 的 0 条，t 的中位数 0.51；成本翻倍 p 0.493，零成本 p 0.285，晚一天执行 p 0.445；基准也扣资金费时 p 0.272。

## 失败原因

1. **BTC（第 120 条）：最好的一条和运气分不出来，到验证段就没了。** 最好的“AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖”t 2.59，全靠运气时最大 t 的 95% 分位 2.76，p = 0.073；它也是训练段最好的规则（训练段 t 2.74），验证段 t 0.31。成本翻倍 p 0.091。
2. **10 个币（第 121 条）：没有一条 t > 2。** 最好的“QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有”t 1.64，95% 分位 2.69，p = 0.383；训练段最好的规则在验证段 t −0.05。

## 剩下的东西

- 和第三、二十一轮一样：BTC 上顺势的脚本作为一类是正的（9 种 t 的中位数在 1.07 到 2.22 之间），抄底的 Williams Vix Fix 是负的；单独哪一条都和运气分不出来。
- 降回撤：BTC 一直持有夏普 0.79、回撤 −77%，夏普最高的规则 1.20、−57%；10 个币一直持有夏普 0.65、回撤 −90%，夏普最高的规则 0.93、−40%。可以当风控，不能当成稳定的超额来源。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tradingview_scripts_failureprove && cd repos/tradingview_scripts_failureprove
pip install pandas numpy
py verify.py          # 两组一起，约 15 秒；末尾一行是 “2 / 2 组和归档数字一致”
py selftest.py        # 自检，约 15 秒
py download_data.py   # 可选：从 Binance Vision 重新下载、合成 data/（约 7,000 个文件）
```

## 已知缺陷 / 未验证部分

- 错位对照：把收益和仓位错开几百天再做同样的检验（这时不应该检验出任何东西），40 次里有 3 次 p < 0.05，p 的中位数 0.64（见 `selftest.py` 第 4 项），没有看到检验明显偏乐观。块长换成 5 天和 20 天：BTC 组 p 0.075、0.078；10 个币那一组 p 0.401、0.345。
- 假设按收盘价成交。晚一天执行时：BTC 组 p 0.057（最大 t 2.70），10 个币那一组 p 0.445（最大 t 1.55）。
- 只做多，不做空，不加杠杆。超额用全区间固定的回归系数计算；仓位随行情变化的规则，这样算出来的超额里可能混有一部分择时以外的东西。
- 重写的版本和 TradingView 上的有几处小差别：EMA、RMA 用第一天的值起算（Pine 用前 n 天的简单平均起算），只影响每段数据开头的几十天；Trend Magic 在 CCI 有值以前，这里的线没有值（Pine 里是 0），从第 20 天起完全相同；T3 的源用收盘价（有的版本用 (H+L+2C)/4）；Pivot Point SuperTrend 的枢轴点并列也算。`selftest.py` 第 1 项用不依赖 pandas 的逐日循环另写了 15 条规则（14 种指标各一条以上），只能说明代码和登记的定义一致，不能说明和 TradingView 上的图逐根相同。
- 脚本是凭它们在社区、教程和移植版本里的流传程度挑的，不是按 TradingView 的某个排行榜。没有包括：Lorentzian Classification（机器学习，这一轮来不及按原样重写）、Nadaraya-Watson Envelope（默认模式会重绘）、SMC 和流动性一类（合集第 54–59 条测过几种）、付费和只给编译版本的脚本、把好几个指标拼在一起的（QQE MOD、SSL Hybrid 等），这些不在本条的结论之内。
- 有几种和前面测过的规则相近，登记时写明了：Squeeze Momentum 和合集第 11 条（日线布林带收缩突破）；QQE 和第三轮的 RSI 类；Trend Magic 和第三轮的 CCI 类；AlphaTrend 和第二十一轮的 MFI；Hull Suite 和第二十一轮的“收盘 > HMA”（这里看的是 HMA 的方向）；Williams Vix Fix 和第三轮的“急跌接多”；Pivot Point SuperTrend 和第三轮的 SuperTrend。第三、二十一轮的结论在登记时是知道的。
- 累计 116 个事先登记的检验，门槛是 0.025 ÷ 116 ≈ 0.000216。两组的 p 都在 0.05 以上，按哪种多重检验校正结论都一样。
- `data/` 里的文件和第 118–119 条的仓库（d1_indicator_zoo2_failureprove）逐个相同，那边用 `download_data.py --offline` 从原始文件重新合成核对过；完整的重新下载（约 7,000 个文件）没有从头到尾重跑过。
- 第 120 条（BTC）：AlphaTrend 用的 MFI 按成交额（USDT）算，TradingView 上用的是成交量（币的个数），数值会有一点差别。
- 第 121 条（10 个币）：两个基准按价格涨跌算、不扣资金费，而规则持有合约时付资金费，这对规则不利。基准也扣掉资金费（登记的另外报告项）：最大 t 1.84，p = 0.272，仍是失败。每个币按资金的 1/10 计，不计仓位漂移和调回 1/10 的成本，基准同样处理。

不构成任何投资建议。
