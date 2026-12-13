# 第 45 批规则（list_45.json，28 个：24 个测 / 4 个不测）

统一做法照 GUIDE.md 和 TRADEALGO.md：全部是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh 点数版开仓，净额账户单仓）。
- 指标周期 = EA 默认 InpInd_Timeframe；SignalBar=1：第 j 根（刚收盘）出信号，第 j+1 根开盘先平后开；同向已有持仓不再开，反向持仓没平掉不开，同根买卖都有时买优先。
- StopLoss_=1000 / TakeProfit_=2000 points（5 位报价）÷10 = 止损 100 点、止盈 200 点。1 点：H1 = ATR14/12、H4 = ATR14/25（ATR 取信号那根）；H3/H8/H12 = 该 K 线收盘前最后一根已收盘 H4 的 ATR14/25。所以 H1 的 EA 是止损 8.3 ATR(H1)/止盈 16.7 ATR(H1)，H4/H3/H8/H12 的 EA 是止损 4 ATR(H4)/止盈 8 ATR(H4)。
- K 线：H1/H4 按 UTC 整点；H3/H8/H12 按服务器零点（UTC+2）对齐。最长持有 30 天。手数（MM/MMMode）一律忽略。
- 平滑库全部用 smooth.py（SM.xma/SM.sma/SM.jjma，串联第二级显式传 begin = GetStartBars）；FIR 系数照源码逐项抄。
- 「由降转升」= X2MA 型：v[j] > v[j−1] → 平空，且 v[j−1] < v[j−2]（严格）→ 开多；反之对称；相等什么都不做。「上穿」= 主线/信号线：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1] → 开多（严格版写明）。

- **X12579 Exp_FatlSatlOsma（mt5 12579，H12）**：指标 FatlSatlOsma（Shmatkov）= FATL(39 抽头) − SATL(65 抽头)，价格收盘，除以 _Point（只缩放），从第 64 根起。由降转升开多/上升平空，由升转降开空/下降平多（严格）。H12 按服务器零点。止损 100 点、止盈 200 点。
- **X12529 Exp_RangeExpansionIndex（mt5 12529，H8）**：指标 DeMark REI(8)：每根 SubValue = n1·n2·((H−H[−2])+(L−L[−2]))，n1 = 0 当 H[−2]<C[−7]、H[−2]<C[−8]、H<H[−5]、H<H[−6] 全成立否则 1，n2 对称（L 与 >）；REI = 100·Σ8 SubValue/Σ8(|H−H[−2]|+|L−L[−2]|)。**源码 bug 照字面**：`input uint Dn_Indicator_level=-60` 是无符号数，−60 变成 4294967236，于是「REI > Dn」永远不成立 → 永远不开多、BUY_Close 恒真；剩下的规则：REI[j−1] ≥ 60 且 REI[j] < 60 → 开空；REI[j] ≥ 60 → 平空。结果只有空单（合成数据核对过只出空单）。原意应是 REI 从 ≤−60 回升到 >−60 开多、从 ≥60 回落到 <60 开空。
- **X15188 Exp_Candles_Smoothed（mt5 15188，H1）**：指标 Candles_Smoothed：开、收各自 LWMA30（EA 默认 MODE_LWMA = 3 = MODE_LWMA_）；平滑开 < 平滑收 → 颜色 0，否则 1（第 32 根起上色）。颜色由 1 变 0 → 开多，由 0 变 1 → 开空；颜色 0 → 平空，颜色 1 → 平多（源码「找最后方向」那段同样按当根颜色平仓）。H1，止损 8.3 ATR、止盈 16.7 ATR。源码 MM=0.1 且 Margin_Mode 直接传 0（FREEMARGIN）= 按可用保证金 10% 开仓会复利（TRADEALGO 点名的 3 个之一），这里按固定单位。
- **X14953 Exp_WPR_Histogram（mt5 14953，H4）**：MT5 WPR14；> −30 → 颜色 0，< −70 → 颜色 2，其余 1。颜色 0 且上一根 > 0 → 开多（进入超买区做多，顺势）；颜色 2 且上一根 < 2 → 开空；颜色 0 平空、颜色 2 平多。
- **X15581 Exp_CCI_Woodies（mt5 15581，H4）**：快 CCI(6, 中价) 与 慢 CCI(14, 中价)（MT5 iCCI，单一价格序列）。Invert=false：快上穿慢（本根 >、上一根 ≤）→ 开多，快 > 慢 → 平空；反之对称。
- **X15336 Exp_AroonHornSign（mt5 15336，H4）**：指标 AroonHornSign(9)：BULLS = round(100 − (最高点距今根数+0.5)·100/9)，BEARS 同理用最低点（9 根含本根，同值取最新）；BULLS>BEARS 且 BULLS≥50 → 趋势 +1，BULLS<BEARS 且 BEARS≥50 → −1，否则沿用；趋势由 −1 变 +1 画买箭头，+1 变 −1 画卖箭头（ATR10 只决定箭头位置）。买箭头 → 开多并平空，卖箭头 → 开空并平多；本根没箭头时往前找最近一个箭头，按它的方向平反向仓。EA 的 min_rates_total 被覆盖成 4（源码 bug，无影响）。
- **X18434 Exp_ColorXMUV_Tm（mt5 18434，H4）**：指标 ColorXMUV：x = (H+L+C+L)/2（阴）、(H+L+C+H)/2（阳）、(H+L+2C)/2（平），价 = ((x−L)+(x−H))/2（为 0 用收盘），线 = SMA14(价)；上升 → 颜色 2，下降 → 0，持平 → 1。颜色 2 且上一根 ≤ 1 → 开多，颜色 0 且上一根 ≥ 1 → 开空；颜色 2 平空、颜色 0 平多。TimeTrade=true、时段 0:00–23:59：服务器 23:59（UTC 21:59）那一分钟不在时段内 → 按该分钟开盘价平掉全部持仓（开仓时刻都在时段内，不受限制）。
- **X12549 Exp_Modified_Optimum_Elliptic_Filter（mt5 12549，H4）**：指标（Ehlers）：p = 中价；前 5 根 y = p，之后 y = 0.13785(2p−p1) + 0.0007(2p1−p2) + 0.13785(2p2−p3) + 1.2103·y1 − 0.4867·y2。由降转升开多/上升平空，反之对称（严格）。
- **X13554 Exp_DigVariation（mt5 13554，H8）**：指标 DigVariation(12, SMA, dig_1)：ma = SMA12(收)，vr = SMA12(收 − ma)（begin 12），calc = 1000·(收 − ma − vr)，输出 = calc 的 20 抽头 FIR（dig_1 系数），第 76 根起。由降转升开多/上升平空，反之对称（严格）。
- **X15996 Exp_SMI_Correct（mt5 15996，H4）**：指标 SMI_Correct：HH/LL = 13 根最高/最低；SM = 收 − (HH+LL)/2，HQ = HH − LL；两者先 EMA25、再 JJMA(3, 相位 15)；SMI = 100·XXSM/(XXHQ/2)；Trigger = JJMA(5, 15)(SMI)（begin 43）。SMI 上穿 Trigger（本根 >、上一根 ≤）→ 开多，SMI > Trigger → 平空；反之对称。
- **X13464 Exp_ColorSchaffRSITrendCycle（mt5 13464，H4）**：指标 Schaff Trend Cycle：MACD = RSI23 − RSI50（MT5 RSI，收盘），Cycle 10 的两级随机化 + 因子 0.5 平滑，STC ∈ [−100, 100]（环形缓冲按源码逐行，和第 43 批 _schaff_k 同一份实现）。颜色 >5 ⇔ STC > 60，颜色 <2 ⇔ STC < −60。STC 进入 >60（上一根不在）→ 开多，STC > 60 → 平空；进入 <−60 → 开空，STC < −60 → 平多。注意是「进入超买区做多」。
- **X13463 Exp_ColorSchaffMomentumTrendCycle（mt5 13463，H4）**：同 13464，MACD = MT5 Momentum23 − Momentum50（100·C/C[−n]）。
- **X13487 Exp_ColorSchaffRVITrendCycle（mt5 13487，H4）**：同 13464，MACD = MT5 RVI23 主线 − RVI50 主线。
- **X14392 Exp_AnchoredMomentumCandle（mt5 14392，H4）**：AnchoredMomentum = 100·(EMA/SMA − 1)，**源码 EMA 句柄误用 MomPeriod（SmoothPeriod=6 没用上），照字面 EMA8/SMA8**；蜡烛开 = 用开盘价算、收 = 用收盘价算；开 < 收 → 颜色 2，开 > 收 → 0，相等 → 1。颜色 2 且上一根 < 2 → 开多，颜色 0 且上一根 > 0 → 开空；颜色 2 平空、0 平多。
- **X14317 Exp_ColorBulls（mt5 14317，H8）**：指标 ColorBulls：bulls = H − SMA12(收)，再 JJMA(5, 15)（begin 12）；上升 → 颜色 0，下降 → 2，持平 → 1（第 43 根起）。颜色由 2 变 0 → 开多（由 1 变 0 不开），颜色 0 → 平空；由 0 变 2 → 开空，颜色 2 → 平多。
- **X14434 Exp_ColorBullsGap（mt5 14434，H8）**：指标 ColorBullsGap：xbullsC = JJMA5(H − SMA12(收))，xbullsO = JJMA5(H − SMA12(开))；值 = xbullsO[t] − xbullsC[t−1]；>0 → 颜色 0，<0 → 2。颜色 0 且上一根 > 0 → 开多，颜色 2 且上一根 < 2 → 开空；0 平空、2 平多。说明：名字叫 Gap，但加密货币开盘价 = 上一根收盘，SMA12(开)[t] ≈ SMA12(收)[t−1]，值约等于平滑后的「本根最高 − 上根最高」，不是只靠跳空，所以测。
- **X15322 Exp_Bezier_StDev（mt5 15322，H4）**：指标 Bezier_StDev：线 = 加权价 (2C+H+L)/4 的 8 阶 Bezier（t=0.5）；d = 线 − 前线；d > 2·StDev(最近 9 个 d，总体) → 多头点，d < −2·StDev → 空头点（第 18 根起）。开仓 POINT：多头点 → 开多，空头点 → 开空；平仓 DIRECT：线下降 → 平多，线上升 → 平空。源码把 d 和过滤值 NormalizeDouble 到 _Digits+2 位，这里不取整。
- **X13787 Exp_iAnchMom（mt5 13787，H8）**：iAnchMom = 100·(EMA20(收)/SMA34(收) − 1)。上升且上一根 ≤ 再上一根（**非严格**：Value[0] >= Value[1]）→ 开多，上升 → 平空；反之对称。
- **X14965 Exp_MAOscillatorHist（mt5 14965，H4）**：MAOscillator = SMA13(收) − SMA24(收)（iPeriod=0）。由降转升开多/上升平空，反之对称（严格）。
- **X14136 Exp_DigitalF-T01（mt5 14136，H3）**：Dig = 收盘的 24 抽头 FIR；Trigger：取前一个服务器日最后一根 H3 的收盘 C0（源码 bar − (当天第几根+1)），Dig ≥ C0 → C0 + 25 points，否则 C0 − 25 points。25 points 是 5 位报价 = 2.5 个 4 位点（×H4 ATR/25，0.1 ATR(H4)）。Dig 上穿 Trigger（本根 >、上一根 <，**严格**）→ 开多，Dig > Trigger → 平空；反之对称。H3 按服务器零点对齐。
- **X15618 Exp_Q2MA（mt5 15618，H4）**：T3(收, 8, curvature 15) 与 T3(开, 8, 15)。Invert=false：T3(收) 上穿 T3(开)（本根 >、上一根 ≤）→ 开多，T3(收) > T3(开) → 平空；反之对称。
- **X13944 Exp_XDerivative（mt5 13944，H4）**：XDerivative = JJMA(7, 15)(100·(加权价 − 34 根前加权价)/34)，begin 34（和第 37 批 ColorXDerivative 21054 同一指标，但本 EA 用线的拐点，不是颜色）。由降转升开多/上升平空，反之对称（严格）。
- **X13239 Exp_ColorZerolagRSIOSMA（mt5 13239，H4）**：Fast = 0.05·RSI8 + 0.10·RSI21 + **0.10**·RSI34（源码误用 Factor2，照字面）+ 0.26·RSI55 + 0.43·RSI89（MT5 RSI 收盘）；从第 269 根起 Slow = Fast/15 + Slow[−1]·14/15，OSMA = (Fast − Slow)/7 + OSMA[−1]·6/7。OSMA 由降转升开多/上升平空，反之对称（严格）。
- **X13962 Exp_XKRI_Histogram（mt5 13962，H4）**：KRI = 100·(收 − SMA20)/SMA20，线 = JJMA(7, 15)(KRI)，begin 21（Ratio 参数源码没用）。由降转升开多/上升平空，反之对称（严格）。

不测（4 个）：21953 Exp_XRSI_Histogram_Vol、13603 Exp_Ergodic_Ticks_Volume_Indicator、13610 Exp_Ergodic_Ticks_Volume_OSMA、14952 Exp_MFI_Histogram——指标都要用 tick 成交量（GUIDE：要成交量的一律不测）。
