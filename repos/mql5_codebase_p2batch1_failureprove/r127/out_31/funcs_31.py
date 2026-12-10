# -*- coding: utf-8 -*-
"""第 31 批：list_31.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_31.md，25 个的去留见 triage_31.json。"""
from eng import *
from smooth import *
import numpy as np
import pandas as pd


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def no_stops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def rmin_prev(x, n):
    """MT5 ArrayMinimum(x, i−n, n)：第 i 根之前 n 根（不含 i）的最小值。"""
    return sh(pd.Series(x).rolling(n).min().to_numpy(), 1)


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


def first_hit(x, s, lev, side):
    """从第 s 分钟起第一个 x ≥ lev（side=1）或 x ≤ lev（side=−1）的分钟，没有返回 len(x)。分块找，免得每次扫到尾。"""
    n = len(x); a = s; w = 1440
    while a < n:
        b = min(n, a + w); seg = x[a:b]
        hit = np.flatnonzero(seg >= lev) if side > 0 else np.flatnonzero(seg <= lev)
        if len(hit): return a + hit[0]
        a = b; w *= 2
    return n


# ---------------- 自定义指标 ----------------
def ind_price_channel(B, period):
    """Price Channel.mq4（8326）：Up[i] = 第 i 根及之前共 period 根的最高价，Dn[i] = 最低价，Md = (Up+Dn)/2。"""
    up = pd.Series(B["h"]).rolling(period).max().to_numpy()
    dn = pd.Series(B["l"]).rolling(period).min().to_numpy()
    return dict(up=up, dn=dn, md=(up + dn) / 2)


def ind_ivlt(B, period):
    """iVLT.mq5（1163）：VOL = 最高 − 最低；MIN_VOL[i] = VOL[i−period..i−1] 的最小值；
    Signal[i] = MIN_VOL[i]（VOL[i] < MIN_VOL[i] 且上一根不满足），否则 EMPTY（这里 NaN）。"""
    vol = B["h"] - B["l"]
    mn = rmin_prev(vol, period)
    c = vol < mn
    sig = np.where(c & ~sh(c.astype(float), 1).astype(bool), mn, np.nan)
    sig[:period + 2] = np.nan                       # start2 = period+2 之前不算
    return dict(vol=vol, min_vol=mn, signal=sig)


def ind_signal_candles(B, P, rng=3, minimum=50, big=0.5, small=0.2):
    """SignalCandles.mqh 的 Candle(1)（268）：返回 (值, 组合K线振幅)。
    第 j 根振幅 < minimum 点时往前并入至多 rng−1 根（组合开盘取最早那根、收盘仍是第 j 根），超过 minimum 就停；
    组合振幅 > minimum 时：上影 < small×振幅 且 (收盘−最低) > big×振幅 → +i；(最高−收盘) > big×振幅 且 下影 < small×振幅 → −i。
    i 是并入的根数；单根就够大时 i = 0，源码返回 0（照字面：没有信号）。"""
    O, Hh, Lw, C = B["o"], B["h"], B["l"], B["c"]; n = len(C)
    val = np.zeros(n, int); size = np.full(n, np.nan)
    for j in range(rng, n):
        if not np.isfinite(P[j]): continue
        lim = minimum * P[j]
        op, hi, lo, cl = O[j], Hh[j], Lw[j], C[j]; i = 0
        if hi - lo < lim:
            i = 1
            while i < rng:
                op = O[j - i]; hi = max(hi, Hh[j - i]); lo = min(lo, Lw[j - i])
                if hi - lo > lim: break
                i += 1
        if hi - lo > lim:
            sz = hi - lo
            if (hi - max(op, cl) < small * sz) and (cl - lo > big * sz):
                val[j] = i; size[j] = sz; continue
            if (hi - cl > big * sz) and (min(op, cl) - lo < small * sz):
                val[j] = -i; size[j] = sz; continue
    return val, size


def ind_candle_patterns(B, ma_period):
    """ACandlePatterns.mqh（CCandlePattern）里用到的形态，第 j 根 = 源码下标 1。AvgBody(1) = 最近 ma_period 根实体均值，
    CloseAvg(k) = SMA(收盘, ma_period) 的第 k 根。"""
    O, Hh, Lw, C = B["o"], B["h"], B["l"], B["c"]
    ab = sma(np.abs(O - C), ma_period); ca = sma(C, ma_period)
    O1, H1, L1, C1 = O, Hh, Lw, C
    O2, H2, L2, C2 = sh(O), sh(Hh), sh(Lw), sh(C)
    O3, H3, L3, C3 = sh(O, 2), sh(Hh, 2), sh(Lw, 2), sh(C, 2)
    M1, M2, M3 = (H1 + L1) / 2, (H2 + L2) / 2, (H3 + L3) / 2
    MOC2, MOC3 = (O2 + C2) / 2, (O3 + C3) / 2
    CA1, CA2 = ca, sh(ca)
    with np.errstate(invalid="ignore"):
        p = dict(
            three_black_crows=(O3 - C3 > ab) & (O2 - C2 > ab) & (O1 - C1 > ab) & (M2 < M3) & (M1 < M2),
            three_white_soldiers=(C3 - O3 > ab) & (C2 - O2 > ab) & (C1 - O1 > ab) & (M2 > M3) & (M1 > M2),
            dark_cloud_cover=(C2 - O2 > ab) & (C1 < C2) & (C1 > O2) & (MOC2 > CA1) & (O1 > H2),
            piercing_line=(C1 - O1 > ab) & (O2 - C2 > ab) & (C2 > C1) & (C1 < O2) & (MOC2 < CA2) & (O1 < L2),
            bearish_engulfing=(O2 < C2) & (O1 - C1 > ab) & (C1 < O2) & (MOC2 > CA2) & (O1 > C2),
            bullish_engulfing=(O2 > C2) & (C1 - O1 > ab) & (C1 > O2) & (MOC2 < CA2) & (O1 < C2),
            bearish_harami=(C1 < O1) & (C2 - O2 > ab) & (C1 > O2) & (O1 < C2) & (M2 > CA2),
            bullish_harami=(C1 > O1) & (O2 - C2 > ab) & (C1 < O2) & (O1 > C2) & (M2 < CA2),
            bearish_meeting_lines=(C2 - O2 > ab) & (O1 - C1 > ab) & (np.abs(C1 - C2) < 0.1 * ab),
            bullish_meeting_lines=(O2 - C2 > ab) & (C1 - O1 > ab) & (np.abs(C1 - C2) < 0.1 * ab),
        )
    return p


# ---------------- 向导（CExpert + 一个过滤器）公用 ----------------
def wizard_book(D, B, Lc, Sc, c, ea, thr_open=40, thr_close=20, warm=100):
    """CExpert 默认：Direction = L − S（主信号自己 0 票，只有一个权重 1 的过滤器）；新 K 线时用第 j 根算。
    D ≤ −thr_close 平多、D ≥ thr_close 平空（先平），空仓时 D ≥ thr_open 开多、D ≤ −thr_open 开空；PriceLevel/Stop/Take 都是 0 → 市价、无止损止盈。"""
    Dd = Lc.astype(float) - Sc.astype(float)
    ent = np.where(Dd >= thr_open, 1, np.where(Dd <= -thr_open, -1, 0)); ent[:warm] = 0
    ex = np.where(Dd <= -thr_close, 1, np.where(Dd >= thr_close, -1, 0))
    return run_book(D, B, ent, ex, no_stops, 0, c, ea, "H1")


def _stoch_filter(B, K, Dp, slow, ma_period, pat_long, pat_short):
    """CDC_PL_Stoch / CBC_WS_Stoch / CBH_BH_Stoch / CML_Stoch 的 LongCondition/ShortCondition（同一模板，只换形态）。"""
    _, sg = stoch(B, K, Dp, slow)
    s1, s2 = sg, sh(sg)
    p = ind_candle_patterns(B, ma_period)
    with np.errstate(invalid="ignore"):
        l40 = ((s1 > 20) & (s2 < 20)) | ((s1 > 80) & (s2 < 80))
        s40 = ((s1 < 80) & (s2 > 80)) | ((s1 < 20) & (s2 > 20))
        Lc = np.where(l40, 40, np.where(p[pat_long] & (s1 < 30), 80, 0))
        Sc = np.where(s40, 40, np.where(p[pat_short] & (s1 > 70), 80, 0))
    return Lc, Sc


def _wiz(D, c, ea, Lc, Sc, B):
    return wizard_book(D, B, Lc, Sc, c, ea)


# ---------------- 各 EA ----------------
def X248(D, c):
    """MQL5 向导 CrossoverMA（mt5 248，H1）：SMA12(收盘)。第 j 根 开盘 < MA、收盘 > MA、MA 上升 → 开多 / 平空；对称开空 / 平多。无止损止盈。"""
    B = bars(D, H); m = sma(B["c"], 12)
    with np.errstate(invalid="ignore"):
        up = (B["o"] < m) & (B["c"] > m) & (m > sh(m))
        dn = (B["o"] > m) & (B["c"] < m) & (m < sh(m))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:20] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, no_stops, 0, c, "mt5_248_CrossoverMA", "H1")


def X264(D, c):
    """MQL5 向导 2EMA-ITF（mt5 264，H1）：EMA5/EMA30 交叉。源码做多那边止损在挂单价之上、止盈在之下（bug），买单会被服务器拒，照字面只做空：
    快线下穿慢线（第 j 根 快<慢、第 j−1 根 快>慢）且无持仓无挂单 → 在 慢EMA(j)+1.2×ATR7(j) 挂卖单（高于开盘价=限价，低于=止损单），
    止损 +5×ATR7、止盈 −8×ATR7；每根新 K 线把挂单价移到 慢EMA+1.2×ATR7（止损止盈同步平移）；挂 4 根不成交删单。"""
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    f, s_ = ema(B["c"], 5), ema(B["c"], 30); a = atr(B, 7)
    lvl = s_ + 1.2 * a
    with np.errstate(invalid="ignore"):
        dn = (f - s_ < 0) & (sh(f) - sh(s_) > 0)
    out = []; busy = 0
    for j in range(40, nb - 1):
        if not dn[j] or not np.isfinite(lvl[j]): continue
        k = j + 1; s = first[k]
        if s < busy: continue
        L = lvl[j]; sl = L + 5 * a[j]; tp = L - 8 * a[j]
        limit = L > o[s]
        filled = None
        for kk in range(k, min(k + 4, nb)):
            b0 = first[kk]; b1 = first[kk + 1] if kk + 1 < nb else n
            if kk > k and np.isfinite(lvl[kk - 1]):            # 每根新 K 线移动挂单
                nl = lvl[kk - 1]
                if (limit and nl > o[b0]) or ((not limit) and nl < o[b0]):
                    dlt = L - nl; L = nl; sl -= dlt; tp -= dlt
            hit = np.flatnonzero(h[b0:b1] >= L) if limit else np.flatnonzero(l[b0:b1] <= L)
            if len(hit): filled = b0 + hit[0]; break
        end_pend = first[k + 4] if k + 4 < nb else n
        if filled is None: busy = end_pend; continue
        m0 = filled; e = max(L, o[m0]) if limit else min(L, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), -1, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_264_2EMA_ITF", c, "H1", m0, m, -1, e, px, why, fin=MAKER if limit else TAKER, tp_maker=True))
        busy = m if why == 0 else m + 1
    return out


def X268(D, c):
    """MQL5 向导 Candles（mt5 268，H1）：SignalCandles 反转 K 线（组合锤子/流星），Range 3、Minimum 50 点、大影 0.5、小影 0.2。
    Candle>0 → 平空、开多；<0 → 平多、开空。市价进，止损 2×组合振幅、止盈 1×组合振幅。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    v, sz = ind_signal_candles(B, P, 3, 50, 0.5, 0.2)
    ent = np.sign(v).astype(int); ent[:20] = 0
    ex = np.where(v < 0, 1, np.where(v > 0, -1, 0))
    def st(j, d, e): return e - d * 2 * sz[j], e + d * 1 * sz[j], 0.0
    return run_book(D, B, ent, ex, st, 0, c, "mt5_268_SignalCandles", "H1")


def X297(D, c):
    """MQL5 向导 乌云盖顶/刺穿线 + Stoch(47,9,13)，MA 5（mt5 297，H1）。"""
    B = bars(D, H); Lc, Sc = _stoch_filter(B, 47, 9, 13, 5, "piercing_line", "dark_cloud_cover")
    return _wiz(D, c, "mt5_297_DC_PL_Stoch", Lc, Sc, B)


def X283(D, c):
    """MQL5 向导 三乌鸦/三白兵 + Stoch(47,9,13)，MA 5（mt5 283，H1）。"""
    B = bars(D, H); Lc, Sc = _stoch_filter(B, 47, 9, 13, 5, "three_white_soldiers", "three_black_crows")
    return _wiz(D, c, "mt5_283_BC_WS_Stoch", Lc, Sc, B)


def X310(D, c):
    """MQL5 向导 牛/熊孕线 + Stoch(47,9,13)，MA 5（mt5 310，H1）。"""
    B = bars(D, H); Lc, Sc = _stoch_filter(B, 47, 9, 13, 5, "bullish_harami", "bearish_harami")
    return _wiz(D, c, "mt5_310_BH_BH_Stoch", Lc, Sc, B)


def X318(D, c):
    """MQL5 向导 牛/熊约会线 + Stoch(3,36,25)，MA 3（mt5 318，H1）。"""
    B = bars(D, H); Lc, Sc = _stoch_filter(B, 3, 36, 25, 3, "bullish_meeting_lines", "bearish_meeting_lines")
    return _wiz(D, c, "mt5_318_ML_Stoch", Lc, Sc, B)


def X306(D, c):
    """MQL5 向导 吞没 + CCI(49)，MA 11（mt5 306，H1）。CCI 价格源码没初始化，按 PRICE_CLOSE。"""
    B = bars(D, H); cc = cci_x(B["c"], 49); p = ind_candle_patterns(B, 11)
    c1, c2 = cc, sh(cc)
    with np.errstate(invalid="ignore"):
        l40 = ((c1 > -80) & (c2 < -80)) | ((c1 < 80) & (c2 > 80))
        s40 = ((c1 < 80) & (c2 > 80)) | ((c1 < -80) & (c2 > -80))
        Lc = np.where(l40, 40, np.where(p["bullish_engulfing"] & (c1 < -50), 80, 0))
        Sc = np.where(s40, 40, np.where(p["bearish_engulfing"] & (c1 > 50), 80, 0))
    return _wiz(D, c, "mt5_306_BE_BE_CCI", Lc, Sc, B)


def X8326(D, c):
    """20_Pips（mt4 8326，H1）：空仓时新 K 线开盘：典型价(j) > SMA20(j) 且 开盘(k) < 开盘(j) → 买；反之卖。止盈 20 点，无止损。
    持多时：Low(j) < Price Channel(20) 下轨（j−1 往前 20 根最低）→ 开盘 < Low(j) 就开盘平仓，否则止损 = Low(j) − 10 点、去掉止盈；空单对称。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]
    first = B["first"]; nb = len(first); n = len(o)
    Bo, Bh, Bl, Bc = B["o"], B["h"], B["l"], B["c"]
    pc = ind_price_channel(B, 20); up2, dn2 = sh(pc["up"]), sh(pc["dn"])   # iCustom(...,2) 在第 k 根 = 第 k−2 根的通道
    tpx = (Bh + Bl + Bc) / 3; m20 = sma(Bc, 20)
    out = []; pos = None
    for k in range(30, nb):
        j = k - 1; s = first[k]; b1 = first[k + 1] if k + 1 < nb else n
        if not np.isfinite(P[j]): continue
        if pos is None:
            d = 0
            if tpx[j] > m20[j] and Bo[k] < Bo[j]: d = 1
            elif tpx[j] < m20[j] and Bo[k] > Bo[j]: d = -1
            if d:
                # 同一笔开仓就会被下面的“开盘越过前一根高低点”平掉的情况不开（源码会开了马上平、再开再平）
                if d > 0 and Bl[j] < dn2[k] and o[s] < Bl[j]: d = 0
                if d < 0 and Bh[j] > up2[k] and o[s] > Bh[j]: d = 0
            if d:
                pos = dict(s=s, d=d, e=o[s], sl=0.0, tp=o[s] + d * 20 * P[j])
        if pos is not None:
            d = pos["d"]
            if d > 0 and Bl[j] < dn2[k]:
                if o[s] < Bl[j] and s > pos["s"]:
                    out.append(rec(D, "mt4_8326_20Pips", c, "H1", pos["s"], s, d, pos["e"], o[s], 0)); pos = None; continue
                pos["sl"] = Bl[j] - 10 * P[j]; pos["tp"] = 0.0
            if d < 0 and Bh[j] > up2[k]:
                if o[s] > Bh[j] and s > pos["s"]:
                    out.append(rec(D, "mt4_8326_20Pips", c, "H1", pos["s"], s, d, pos["e"], o[s], 0)); pos = None; continue
                pos["sl"] = Bh[j] + 10 * P[j]; pos["tp"] = 0.0
            cap = min(b1, pos["s"] + MAXHOLD_MIN, n)
            m, px, why = sim(o, h, l, s, cap, d, pos["e"], pos["sl"], pos["tp"], 0.0, 0, False)
            if why > 0 or cap < b1 or cap >= n:
                out.append(rec(D, "mt4_8326_20Pips", c, "H1", pos["s"], m, d, pos["e"], px, why)); pos = None
    return out


def X1163(D, c):
    """VLT_TRADER（mt5 1163，H1）：iVLT(9) 在第 j 根出信号（振幅刚跌破前 9 根最小振幅）且无持仓无挂单 →
    第 k 根开盘挂 买入止损 = High(j)+10 点、卖出止损 = Low(j)−10 点（100 个 5 位点），止损止盈各 55 点（550 个 5 位点）；一张成交删另一张，不成交一直挂着。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]
    first = B["first"]; nb = len(first); n = len(o)
    sig = ind_ivlt(B, 9)["signal"]
    out = []; busy = 0
    for j in range(20, nb - 1):
        if not np.isfinite(sig[j]) or not np.isfinite(P[j]): continue
        s = first[j + 1]
        if s < busy: continue
        p = P[j]
        bp = max(B["h"][j] + 10 * p, o[s]); sp = min(B["l"][j] - 10 * p, o[s])
        mb = first_hit(h, s, bp, 1); ms = first_hit(l, s, sp, -1)
        if mb >= n and ms >= n: busy = n; break
        if mb < ms or (mb == ms and abs(bp - o[mb]) <= abs(sp - o[ms])):
            m0, d, lev = mb, 1, bp
        else:
            m0, d, lev = ms, -1, sp
        e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
        sl = lev - d * 55 * p; tp = lev + d * 55 * p
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_1163_VLT_Trader", c, "H1", m0, m, d, e, px, why))
        busy = m if why == 0 else m + 1
    return out


FUNCS = [X248, X264, X268, X297, X283, X310, X318, X306, X8326, X1163]
