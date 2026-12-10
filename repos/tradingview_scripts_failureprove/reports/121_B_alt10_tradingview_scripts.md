# 121 · TradingView 社区热门脚本（36 条，每季度 10 个币）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive) 的第 121 条。第二十二轮事先登记的研究：把 TradingView 社区里流传最广、前两批没有测过的 14 个开源脚本按原算法重写、用默认参数，一次测完，再用 Reality Check 校正“试了很多条”。同一轮的另一组是[第 120 条](120_A_btc_tradingview_scripts.md)，总览在 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

TradingView 社区的 14 个热门脚本、36 条规则，在每季度 10 个币上没有一条 t > 2，最好的一条 t 1.64，校正后 p = 0.383。

## 原始声称

- 作者 / 出处：TradingView 社区的开源脚本：LazyBear（Squeeze Momentum、Coral Trend、Waddah Attar Explosion）、KivancOzbilgic（AlphaTrend、OTT、Tillson T3、MavilimW）、everget（HalfTrend）、DonovanWall 和 guikroth（Range Filter）、InSilico（Hull Suite）、ChrisMoody（Williams Vix Fix）、LonesomeTheBlue（Pivot Point SuperTrend），以及 QQE、Trend Magic 的常见版本。这些脚本在社区和教程里流传很广（比如 Coral Trend 的 MT4/MT5 移植版说原脚本有 1 万多人收藏）。
- 声称的收益、回撤、样本外区间：按脚本的买卖信号做，比一直拿着强。脚本页面一般只有带买卖箭头的图，没有统一的数字。
- 声称使用的数据与成本假设：脚本页面的图通常是单个品种、单组参数、不扣成本、挑过的那一段行情。

## 复核方法

- 被检验的规则：14 种指标、36 条只做多的日线规则，每条每天收盘给出持有或空仓，从下一天开始计收益：Squeeze Momentum、Coral Trend、Waddah Attar Explosion（LazyBear），AlphaTrend、OTT、Tillson T3、MavilimW（KivancOzbilgic），HalfTrend（everget），Range Filter（DonovanWall 原作、guikroth 版），Hull Suite（InSilico），Williams Vix Fix（ChrisMoody），Pivot Point SuperTrend（LonesomeTheBlue），QQE，Trend Magic。都是 TradingView 社区里流传最广、第三轮（合集第 30 条）和第二十一轮（第 118–119 条）没有测过的开源脚本；每个用脚本作者的默认参数，按原脚本（Pine Script）的算法重写，有的加一两个常见变体。完整清单见[《事先登记_第二十二轮》](../事先登记_第二十二轮.md)第 3 节，代码在 [zoo.py](../zoo.py)（通用函数在 [zoo21.py](../zoo21.py)，和第二十一轮相同）。每个季度第一天按现货成交额选 10 个币（和第十到二十一轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。
- 数据来源与区间：Binance Vision 的 48 个 U 本位永续合约日线（开、高、低、收、成交额）和资金费，2019-09-01 到 2026-10-31；检验区间 2020-04-01 到 2026-10-31（2,405 天）。来源和许可见 [data/README.md](../data/README.md)。
- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《事先登记_第二十二轮》](../事先登记_第二十二轮.md)，规则的代码也在那之前写好；三个文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)（代码当时叫 zoo22.py，公开时改名为 zoo.py，内容没有改）。之后没有增删规则，也没有改参数。
- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%，仓位每变一次付一次；币进出币池造成的买卖同样付；持有的合约每天付资金费（资金费为负时收）。
- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起：只用训练段选出最好的规则，再看它在验证段的表现。
- 统计量：每条规则的日净收益对“一直持有 BTC（永续合约）”和“一直持有币池里的 10 个币（等权）”两个因子回归（两个基准按价格涨跌算，不扣资金费，登记里写明了），截距（超额）的 t 值（Newey-West，滞后 10 天）衡量它的择时能力。Reality Check 取 36 条规则里 t 的最大值，用平稳自助法（平均块长 10 天，10,000 次）得到“全都没有择时能力”时这个最大值的分布。通过标准（全部满足）：p < 0.025 ÷ 累计 116 个检验 ≈ 0.000216；训练段选出的最好规则在验证段超额 t ≥ 2；成本翻倍后 p < 0.05。

## 实际数字

| 项目 | 原声称 | 复核结果 |
|------|--------|----------|
| 全区间收益 | 按脚本的信号买卖比一直拿着强 | 一直持有这 10 个币（等权，按价格算）：年化 +50.6%，夏普 0.65。夏普最高的规则（QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有）：年化 +28.9%，夏普 0.93。36 条里夏普超过持有的占 42% |
| 样本外收益 | — | 训练段最好的规则（绿柱高过爆发线和死区时持有）在 2024-01-01 以后：超额 −0.7%/年，t = −0.05 |
| 最大回撤 | — | 一直持有这 10 个币（等权，按价格算）：−90%；夏普最高的规则：−40% |
| 夏普 | — | 见上 |
| 交易次数 | — | 各种指标的规则平均每年每个币进出 6 到 49 次（进、出各算一次，币进出币池也算） |
| 胜率 / 盈亏比 | — | 不适用：这里检验的是一整批规则，不是某一条 |
| 最好一条的超额 t | 显著 | 1.64；全靠运气时最大 t 的 95% 分位 2.69；Reality Check p = 0.383 |
| 超额为正的规则 | — | 占 69%；t > 2 的 0 条；t 的中位数 0.51；验证段超额为正的占 47% |

每一种脚本（按 t 的中位数排序；类内 p 是只在这一种内部做 Reality Check 的结果，只作描述，不用来判定）：

| 脚本 | 条数 | 超额为正 | t 的中位数 | 最好一条 | 它的 t | 类内 p | 训练段 / 验证段 t 中位数 |
|---|---|---|---|---|---|---|---|
| Waddah Attar Explosion [LazyBear] | 2 | 100% | 1.08 | 绿柱高过爆发线和死区时买、出现红柱卖 | 1.12 | 0.170 | 1.37 / 0.00 |
| Coral Trend [LazyBear] | 2 | 100% | 0.91 | Coral(21, 0.4) 比前一天高（绿色）时持有 | 0.95 | 0.240 | 0.98 / 0.17 |
| Tillson T3 [KivancOzbilgic] | 2 | 100% | 0.87 | T3(8, 0.7) 比前一天高时持有 | 1.17 | 0.183 | 0.94 / 0.22 |
| Hull Suite [InSilico] | 3 | 100% | 0.81 | EHMA(55) 比两天前高时持有 | 1.19 | 0.219 | 0.65 / 0.66 |
| MavilimW [KivancOzbilgic] | 2 | 100% | 0.65 | 收盘 > MavilimW(3, 5) 时持有 | 1.27 | 0.156 | 0.88 / −0.12 |
| Trend Magic | 2 | 100% | 0.64 | 收盘 > Trend Magic(CCI 20, ATR 5) 线时持有 | 0.66 | 0.361 | 0.61 / 0.24 |
| AlphaTrend [KivancOzbilgic] | 2 | 100% | 0.63 | AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖 | 0.66 | 0.265 | 1.05 / −0.48 |
| QQE | 3 | 67% | 0.46 | QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有 | 1.64 | 0.103 | 0.47 / 0.15 |
| Range Filter | 3 | 100% | 0.30 | Range Filter(20, 3) 买入信号后持有、卖出信号后空仓 | 0.71 | 0.362 | 0.48 / 0.03 |
| Squeeze Momentum [LazyBear] | 5 | 60% | 0.14 | 挤压释放且动量 > 0 买、动量 < 0 卖，布林带 1.5 倍（脚本页面上的代码） | 1.04 | 0.359 | 0.49 / −0.23 |
| OTT [KivancOzbilgic] | 2 | 50% | 0.09 | OTT(2, 1.4) 收盘上穿 OTT 买、下穿卖 | 0.40 | 0.421 | 0.19 / −0.08 |
| HalfTrend [everget] | 3 | 33% | −0.03 | HalfTrend(振幅 3, 通道 2) 向上时持有 | 0.18 | 0.559 | 0.39 / −0.29 |
| Pivot Point SuperTrend [LonesomeTheBlue] | 2 | 0% | −0.26 | Pivot Point SuperTrend(2, 3, 10) 向上时持有 | −0.23 | 0.649 | 0.04 / −0.52 |
| Williams Vix Fix [ChrisMoody] | 3 | 0% | −0.81 | Vix Fix 亮绿柱买、持有 5 天 | −0.31 | 0.774 | −0.96 / −0.09 |

每条规则一行的明细在 [results/rules_B.csv](../results/rules_B.csv)。

## 失败原因

1. **最好的一条经不起“试了 36 条”的校正。** 超额 t 最高的是“QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有”，t = 1.64。全靠运气时最大 t 的 95% 分位是 2.69；Reality Check 的 p = 0.383。
2. **没有一条单独像样。** 36 条里 t > 2 的一条都没有，t 的中位数 0.51，超额为正的占 69%。
3. **样本外。** 训练段最好的规则是“绿柱高过爆发线和死区时持有”（训练段 t 1.37），验证段超额 −0.7%/年，t −0.05。
4. **成本和执行。** 零成本 p = 0.285；成本翻倍 p = 0.493；晚一天执行 p = 0.445。两个基准也扣掉资金费（登记的另外报告项）：最大 t 1.84，p = 0.272。

按《事先登记_第二十二轮》第 5 节，没有满足的标准：Reality Check 的 p < 0.00022；训练段选出的最好规则，验证段超额 t ≥ 2；成本翻倍后 p < 0.05。

## 剩下的东西

- 降回撤：一直持有这 10 个币（等权，按价格算）：夏普 0.65、最大回撤 −90%；夏普最高的一条（QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有）：夏普 0.93、最大回撤 −40%；36 条里夏普超过持有的占 42%。
- Williams Vix Fix 的“恐慌柱买入”在 10 个币上同样全为负（t 中位数 −0.81），和 BTC 那一组（第 120 条）的格局相同。
- 训练段和验证段的 t 在规则之间的秩相关是 0.37。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tradingview_scripts_failureprove && cd repos/tradingview_scripts_failureprove
pip install pandas numpy
py verify.py      # 两组一起，约 15 秒；末尾一行是 “2 / 2 组和归档数字一致”
py selftest.py    # 自检，约 15 秒
```

归档时的完整输出在 [results/output.txt](../results/output.txt)。

## 已知缺陷 / 未验证部分

- 错位对照：把收益和仓位错开几百天再做同样的检验（这时不应该检验出任何东西），40 次里有 3 次 p < 0.05，p 的中位数 0.64（见 `selftest.py` 第 4 项），没有看到检验明显偏乐观。块长换成 5 天和 20 天：BTC 组 p 0.075、0.078；10 个币那一组 p 0.401、0.345。
- 假设按收盘价成交。晚一天执行时：BTC 组 p 0.057（最大 t 2.70），10 个币那一组 p 0.445（最大 t 1.55）。
- 只做多，不做空，不加杠杆。超额用全区间固定的回归系数计算；仓位随行情变化的规则，这样算出来的超额里可能混有一部分择时以外的东西。
- 重写的版本和 TradingView 上的有几处小差别：EMA、RMA 用第一天的值起算（Pine 用前 n 天的简单平均起算），只影响每段数据开头的几十天；Trend Magic 在 CCI 有值以前，这里的线没有值（Pine 里是 0），从第 20 天起完全相同；T3 的源用收盘价（有的版本用 (H+L+2C)/4）；Pivot Point SuperTrend 的枢轴点并列也算。`selftest.py` 第 1 项用不依赖 pandas 的逐日循环另写了 15 条规则（14 种指标各一条以上），只能说明代码和登记的定义一致，不能说明和 TradingView 上的图逐根相同。
- 脚本是凭它们在社区、教程和移植版本里的流传程度挑的，不是按 TradingView 的某个排行榜。没有包括：Lorentzian Classification（机器学习，这一轮来不及按原样重写）、Nadaraya-Watson Envelope（默认模式会重绘）、SMC 和流动性一类（合集第 54–59 条测过几种）、付费和只给编译版本的脚本、把好几个指标拼在一起的（QQE MOD、SSL Hybrid 等），这些不在本条的结论之内。
- 有几种和前面测过的规则相近，登记时写明了：Squeeze Momentum 和合集第 11 条（日线布林带收缩突破）；QQE 和第三轮的 RSI 类；Trend Magic 和第三轮的 CCI 类；AlphaTrend 和第二十一轮的 MFI；Hull Suite 和第二十一轮的“收盘 > HMA”（这里看的是 HMA 的方向）；Williams Vix Fix 和第三轮的“急跌接多”；Pivot Point SuperTrend 和第三轮的 SuperTrend。第三、二十一轮的结论在登记时是知道的。
- 累计 116 个事先登记的检验，门槛是 0.025 ÷ 116 ≈ 0.000216。两组的 p 都在 0.05 以上，按哪种多重检验校正结论都一样。
- `data/` 里的文件和第 118–119 条的仓库（d1_indicator_zoo2_failureprove）逐个相同，那边用 `download_data.py --offline` 从原始文件重新合成核对过；完整的重新下载（约 7,000 个文件）没有从头到尾重跑过。
- 第 121 条（10 个币）：两个基准按价格涨跌算、不扣资金费，而规则持有合约时付资金费，这对规则不利。基准也扣掉资金费（登记的另外报告项）：最大 t 1.84，p = 0.272，仍是失败。每个币按资金的 1/10 计，不计仓位漂移和调回 1/10 的成本，基准同样处理。

不构成任何投资建议。
