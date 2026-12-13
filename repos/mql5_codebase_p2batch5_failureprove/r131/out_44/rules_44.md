# 第 44 批规则（list_44.json，28 个：26 个测 / 2 个不测）

统一做法照 GUIDE.md 和 TRADEALGO.md：只用已收盘 K 线，第 j 根收盘出信号（SignalBar=1），第 j+1 根开盘先平后开；最长持有 30 天；手数管理（MM/MMMode）一律不管。
Exp_ 系列（除 77009 外全部）按净额账户：同方向已有持仓不再开，反向仓先由平仓标志平掉才开；平仓条件一般比开仓宽（只看当前状态）。
StopLoss_/TakeProfit_ 默认 1000/2000（5 位报价）→ 100/200 个 4 位点。1 点换算：H1 = H1 ATR14 ÷ 12（100 点 ≈ 8.3 ATR、200 点 ≈ 16.7 ATR）；
H4 = H4 ATR14 ÷ 25（100 点 = 4 ATR、200 点 = 8 ATR）；H6/H8 = 最近已收盘 H4 的 ATR14 ÷ 25（100 点 = 4 个 H4 ATR），K 线按服务器零点对齐。
止损止盈在 1 分钟线上模拟，同一分钟都碰到算止损。指标里用到 _Point 的地方按 5 位报价 _Point = 1/10 个 4 位点（P/10）。
指标预热：按源码 min_rates_total（必要时多留几根）之前不出信号。Kositsin 平滑统一用 smooth.py（XMA 第二级 begin 照源码显式传）。

- **X15165 Exp_Laguerre（mt5 15165，H1）**：ColorLaguerre(γ 0.7, 85/50/15，收盘价)：L0..L3 Laguerre 四级滤波，LRSI = CU/(CU+CD)×100（CU+CD=0 时源码把旧值再 ×100，照字面）。颜色从第 32 根起：LRSI > 85 → 1；50<LRSI≤85 时，上一根 >85 → 2，上一根也在 50–85 → 沿用，上一根 ≤50 → 1；15≤LRSI≤50 时，上一根 >50 → 2，上一根也在 15–50 → 沿用，上一根 <15 → 1；LRSI < 15 → 2。开多：颜色 2→1；开空：1→2；颜色 = 1 平空、= 2 平多。止损 100 点、止盈 200 点（8.3 / 16.7 H1 ATR）。
- **X14475 Exp_iCCI_NR（mt5 14475，H8）**：iCCI_NR(Sens 1, CCI 10, SMA3 → JJMA(10, 相位 100, begin 3)，典型价)：x2 = 平滑价；div = Σ_{最近 10 根}|价 − x2(本根)|，div = 0.015/10 × max(div, 10×Sens×_Point)，Sens×10 个 5 位点 = 1 个 4 位点（P）；CCI_NR = (价 − x2)/div。颜色（第 47 根起）：>100 → 0，0~100 → 1，=0 → 2，−100~0 → 3，<−100 → 4。开多：本根颜色 0 且前一根 >0；开空：本根 4 且前一根 <4。平仓照源码字面用**前一根**颜色（Col[0]）：前一根 <2 平空、前一根 >2 平多（看起来像笔误，但照字面）。止损止盈 100/200 点（4/8 个 H4 ATR）。
- **X15513 Exp_XDPOCandle（mt5 15513，H4）**：XDPO 指标缓冲 1 = T3(5, 曲率 15)(SMA12(价格))（第二级 begin 12），分别对开盘价和收盘价算；平滑开 < 平滑收 → 颜色 2，> → 0，= → 1。颜色变成 2（前一根 ≠2）开多，=2 平空；变成 0 开空，=0 平多。100/200 点。和已测 15294 XDPO_Histogram（收盘 − SMA 的直方图）不是同一指标。
- **X13798 Exp_i-AMMA（mt5 13798，H4）**：i-AMMA(25)：第 1 根 = 收盘价，之后 AMMA = (24·AMMA[−1] + C)/25。AMMA[j] > AMMA[j−1] 平空，且 AMMA[j−1] < AMMA[j−2] 开多；对称开空。100/200 点。
- **X12560 Exp_Leading（mt5 12560，H4）**：Leading(α1 0.25, α2 0.33，中价)：Lead = 2·P + (α1−2)·P[−1] + (1−α1)·Lead[−1]；NetLead = α2·Lead + (1−α2)·NetLead[−1]；EMA = 0.5·P + 0.5·EMA[−1]（前 3 根都 = 价格）。NetLead > EMA 平空，且前一根 NetLead < EMA（严格）开多；对称。100/200 点。
- **X13214 Exp_ColorZerolagTriX（mt5 13214，H4）**：Fast = 0.05·TRIX8 + 0.10·TRIX21 + **0.10**·TRIX34（源码 Osc3 误用 Factor2，照字面）+ 0.26·TRIX55 + 0.43·TRIX89（MT5 iTriX，收盘价）；Slow 在第 269 根 = Fast/15，之后 Slow = Fast/15 + Slow[−1]×14/15。Fast > Slow 平空，且前一根 Fast < Slow（严格）开多；对称。100/200 点。和已测 13221（ZerolagTriXOSMA 斜率）规则不同。
- **X15761 Exp_Directed_Movement_Candle（mt5 15761，H4）**：Directed_Movement（Mode=MODE_SECOND 取缓冲 1）= JJMA(5, 相位 15)(SMA12(RSI14(价格)))（begin 14 / 26），用开盘价和收盘价各算一条（最高最低那两条只画影线，不影响颜色）；开版 < 收版 → 颜色 2，> → 0。颜色 2 且前一根 <2 开多（2 平空）；颜色 0 且前一根 >0 开空（0 平多）。100/200 点。
- **X15801 Exp_iDeMarkerSign（mt5 15801，H4）**：MT5 DeMarker(14)：本根 > 0.3 且前一根 ≤ 0.3 → 买箭头；本根 < 0.7 且前一根 ≥ 0.7 → 卖箭头（箭头位置用的 ATR 只影响画图）。买箭头开多并平空，卖箭头开空并平多；本根没箭头时往前找最近一根箭头，按它的方向平反向仓（源码回溯循环，先看买箭头）。100/200 点。
- **X15888 Exp_JFatl_Digit_System（mt5 15888，H4）**：最高价、最低价各做 FATL（39 抽头，系数与 smooth.FATL_TABLE 逐个核对相同）→ JJMA(5, 相位 −100, begin 38)，按 _Point×10^2 = 10 个 4 位点取整，得上轨、下轨。颜色（第 39+30+2 根起）：收盘 > 2 根前上轨 → 4（阳）/3；收盘 < 2 根前下轨 → 0（阴）/1；否则 2。颜色 >2 平空，且前一根 <3 开多；颜色 <2 平多，且前一根 >1 开空。100/200 点。
- **X16371 Exp_JSatl_Digit_System（mt5 16371，H4）**：同 15888，FATL 换成 SATL（65 抽头，CSATL begin 0，JJMA begin 65），颜色从第 65+30+2 根起。EA 的 iCustom 传 JPhase=−100。100/200 点。
- **X12594 Exp_NRatioSign（mt5 12594，H4）**：NRTR（Kf=1%）：上升趋势中 NRTR = max(上次, 价×0.99)，价跌破 NRTR → 转空、NRTR = 价×1.01；下降对称（收盘价，初始趋势看第 1 根阴阳）。Oscil = 100×|价 − NRTR|/价；NRatio = 100 × SMA3(Oscil)²（Sharp 2，begin 1，NRatio 初值 50）。MODE_OUT：NRatio 下穿 80 → 卖箭头，上穿 20 → 买箭头。箭头开仓/平反向、无箭头按最近箭头平反向（同 15801）。100/200 点。NormalizeDouble(…, _Digits) 省略（对加密货币价格无意义）。
- **X18424 Exp_ColorJFatl_Digit_Tm（mt5 18424，H4）**：ColorJFatl_Digit(5, −100，收盘)：FATL → JJMA(5, −100, begin 38) 按 10 点取整，取整后上升颜色 2、下降 0、不变沿用。颜色 2 且前一根 <2 开多（2 平空）；颜色 0 且前一根 >0 开空（0 平多）。TimeTrade 默认 true、0:00–23:59：按源码比较方式，服务器时间 23:59 那一分钟不在交易时段 ⇒ 每天服务器 23:59（UTC 21:59）那一分钟按开盘价强制平掉持仓（开仓都在 H4 开盘，不受时段影响）。100/200 点。
- **X19344 Exp_ColorJFatl_Digit_Duplex（mt5 19344，H4 / H4）**：同一指标，多空两个 magic 各一本账（可以同时一多一空）：多单本子颜色 2 且前一根 <2 开多、颜色 0 平多；空单本子颜色 0 且前一根 >0 开空、颜色 2 平空。各自 100/200 点。没有时间过滤。
- **X14064 Exp_ColorSchaffDeMarkerTrendCycle（mt5 14064，H4）**：MACD = DeMarker(23) − DeMarker(50)（MT5 口径，0~1），Schaff 双重随机（Cycle 10 环形缓冲、Factor 0.5，照第 43 批 _schaff_k）得 STC（−100~+100）。颜色（第 60 根起）：STC>60 时 升/平 7、降 6；0<STC≤60 时 升/平 5、降 4；STC<−60 时 降 0、升/平 1；−60≤STC<0 时 降 2、升/平 3；=0 → 4。颜色 >5 平空，且前一根 <6 开多（进入 >60 区）；颜色 <2 平多，且前一根 >1 开空（进入 <−60 区）。100/200 点。
- **X13850 Exp_ColorSchaffJJRSXTrendCycle（mt5 13850，H4）**：同 14064 的颜色和开平规则，MACD = JJRSX(23) − JJRSX(50)（Smooth 8、相位 100、收盘，JJRSX 照第 43 批，源码与 22221 的 JJRSX.mq5 相同）。和已测 22221（Duplex、H8、STC 穿 0 开仓、反号平仓）规则和周期都不同。100/200 点。
- **X13526 Exp_ColorXdinMA（mt5 13526，H6）**：XdinMA = 2·SMA10(收) − SMA20(收)。斜率由降转升开多（升 → 平空），由升转降开空。100/200 点。
- **X77009 SuperTrend TV EA（mt5 77009，图表周期没写 → H1）**：SuperTrendTV(10, 3)：TR 首值 = H−L，ATR = Wilder（首值为前 10 个 TR 平均）；上下轨 = 中价 ± 3·ATR，下轨只升（除非上一根收盘跌破上一根下轨）、上轨只降；上一根线在上轨时 收盘 > 上轨 → 方向 −1（上升），否则 +1；在下轨时 收盘 < 下轨 → +1，否则 −1。EA 只在方向翻转那根（j 与 j−1 不同且都非 0）动作：先平掉现有仓位，翻成 −1 开多、翻成 +1 开空，止损 = 第 j 根的 SuperTrend 线（多单 = 下轨、空单 = 上轨，固定不移动），无止盈；j+1 开盘价已越过止损线则只平不开。InpStopBufferPoints=0、最小止损距离忽略。
- **X14492 Exp_Digital_CCI_Woodies（mt5 14492，H6）**：res = 26 抽头数字滤波（收盘，从第 26 根起）；对周期 L：rel = res − SMA_L(res)（begin 26），dev = 0.015 × SMA_L(|rel|)（begin 26+L），CCI = rel/dev。缓冲 0 = L 14、缓冲 1 = L 6。6 周期线 > 14 周期线 平空，且前一根 ≤ 开多；对称。100/200 点。
- **X14229 Exp_JMACandleSign（mt5 14229，H4）**：JMA(7, 相位 100) 分别平滑开盘价、收盘价（JMA.mq5 是独立文件，算法与 SmoothAlgorithms 的 JJMASeries 相同，这里用 smooth.jjma(begin 0)）。JMA开[j−1] ≥ JMA收[j−1] 且 JMA开[j] < JMA收[j] → 买箭头；反向 → 卖箭头。箭头开仓/平反向、无箭头按最近箭头平反向。100/200 点。
- **X14452 Exp_ColorMETRO_DeMarker（mt5 14452，H8）**：输入 100×DeMarker(7)，StepSizeFast 5 / StepSizeSlow 15 的阶梯线（METRO 递推照第 42 批）。快线 > 慢线 平空，且前一根 快 ≤ 慢 开多；对称。100/200 点。
- **X13357 Exp_ColorJMomentum（mt5 13357，H8）**：动量 = C − C[−8] → JJMA(8, begin 9)。EA 的 iCustom 只传了 (MLength, JMLength, IPC, 0)，按位置落到 MLength=8、JMLength=8、**JPhase=1**（PRICE_CLOSE 的值）、IPC=0（→ 收盘价），照字面用相位 1。斜率由降转升开多 / 由升转降开空。100/200 点。
- **X13538 Exp_CyclePeriod（mt5 13538，H6）**：Ehlers CyclePeriod(α 0.07，中价，环形缓冲、中位数 5，照第 39 批)。斜率由降转升开多 / 由升转降开空。100/200 点。
- **X14890 Exp_Extrem_N（mt5 14890，H4）**：Up = 最高 > 9 根前最高；Dn = 最低 < 9 根前最低。本根 Up 且无 Dn → 平空，且前一根有 Dn → 开多；本根 Dn 且无 Up → 平多，且前一根有 Up → 开空。100/200 点。
- **X13535 Exp_CronexCCI（mt5 13535，H4）**：MT5 CCI(25, 收盘)；A = SMA14(CCI)（begin 25），B = SMA25(A)（begin 39）。A > B 平空，且前一根 A ≤ B 开多；对称。100/200 点。
- **X13533 Exp_CoppockHist（mt5 13533，H8）**：ROCSum = (C−C[−14])/C[−14] + (C−C[−11])/C[−11]，再 SMA3（begin 14）。斜率由降转升开多 / 由升转降开空。100/200 点。
- **X14433 Exp_ColorBearsGap（mt5 14433，H8）**：xbullsC = JJMA(5, 15, begin 12)(最高 − SMA12(收盘))，xbullsO = 同样用 SMA12(开盘)；Ind = xbullsO[t] − xbullsC[t−1]；颜色 Ind>0 → 0、<0 → 2、=0 → 1（第 44 根起）。颜色 0 且前一根 >0 开多（0 平空）；颜色 2 且前一根 <2 开空（2 平多）。100/200 点。（不是靠开盘跳空：加密货币上 SMA12(开)[t] ≈ SMA12(收)[t−1]，Ind 实际约等于平滑后的「本根最高 − 上一根最高」。）

不测：15889（Volume_Weighted_MA_Digit_System，tick volume 加权）、14112（CHO = Chaikin 振荡器，iAD 用 tick volume）——要成交量的一律不测。
