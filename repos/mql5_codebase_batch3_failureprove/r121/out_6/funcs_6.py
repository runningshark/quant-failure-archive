# -*- coding: utf-8 -*-
"""第一百二十一轮 第 6 批：list_6.json 里能翻成规则的 EA。规则见 rules_6.md，全部 25 个的去留见 triage_6.json。"""
from eng import *
import numpy as np
from numba import njit


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rsum(x, n): return pd.Series(x).rolling(n).sum().to_numpy()
def srv_hour(t): return ((t + SRV) // H) % 24
def srv_day(t): return (t + SRV) // DAY
def srv_dow(t): return (srv_day(t) + 4) % 7          # MT4 DayOfWeek：0=周日，1=周一（1970-01-01 是周四）
def next_open_t(B): return np.r_[B["t"][1:], B["t"][-1] + (B["t"][-1] - B["t"][-2])]   # 第 j+1 根开盘时间


@njit
def sim_ts(o, h, l, s, cap, d, e, sl, tp, ts, step):
    """barabashkakvn 式移动止损：浮盈 > ts+step 且 止损落后现价超过 ts+step 时，止损移到 现价−ts。同一分钟都碰到算止损。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if ts > 0 and h[m] - e > ts + step and sl < h[m] - (ts + step): sl = h[m] - ts
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if ts > 0 and e - l[m] > ts + step and (sl <= 0 or sl > l[m] + (ts + step)): sl = l[m] + ts
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def book(D, B, ent, exL, exS, stops, coin, ea, tf, mode=0, reent_same=True, overlap=False, simf=None, maxhold=MAXHOLD_MIN):
    """同 eng.run_book，区别：平多/平空信号分成两个布尔数组 exL/exS（同一根可以都有）；
    reent_same=False 时信号平仓那分钟不能再开新单；simf(s,cap,d,e,sl,tp,trl) 可替换出场模拟。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(exL); exs = np.flatnonzero(exS)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        if sl and d * (o[s] - sl) <= 0: continue          # 止损在错误一侧，拒单
        if simf is None: m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        else: m, px, why = simf(s, cap, d, o[s], sl, tp, trl)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


def stoch_ext(B, k, d, slw, dmethod=0, closeclose=False):
    """MT4 iStochastic：price_field 0=最高/最低，1=收盘/收盘；信号线用 dmethod 均线。"""
    hi = B["c"] if closeclose else B["h"]; lo = B["c"] if closeclose else B["l"]
    hh, ll = rmax(hi, k), rmin(lo, k)
    num, den = rsum(B["c"] - ll, slw), rsum(hh - ll, slw)
    main = 100 * num / np.where(den == 0, np.nan, den)
    return main, ma(main, d, dmethod)


# ---------------- 各 EA ----------------
def X8159(D, c):
    """Manual EA（EA 模板）：Stoch(5,3,3) 信号线从下方回到 10 以上买、从上方跌回 90 以下卖；反向信号平掉反向单；每个信号都开新单。止损止盈 100 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; _, sg = stoch(B, 5, 3, 3)
    buy = (sg > 10) & (sh(sg) < 10); sell = (sg < 90) & (sh(sg) > 90)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    return book(D, B, ent, sell, buy, stopsP(P, 100, 100, 0), c, "mt4_8159_ManualEA", "H1", overlap=True)


def X8356(D, c):
    """MAMACD：EMA5 先到两条 LWMA(85/75, 最低价) 下方“上膛”，再回到两条上方且 EMA26<EMA15（上上根）→ 买；空头对称。多空两本账。止损止盈 15 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first)
    w1, w2, e1 = lwma(B["l"], 85), lwma(B["l"], 75), ema(B["c"], 5)
    ml = sh(ema(B["c"], 26) - ema(B["c"], 15))          # macdlast：iMACD(26,15) 主线，上上根
    below = (e1 < w1) & (e1 < w2); above = (e1 > w1) & (e1 > w2)
    out = []
    for d in (1, -1):
        armed = False; free = 0
        arm_c, go_c = (below, above) if d > 0 else (above, below)
        for j in range(100, nb - 1):
            if arm_c[j]: armed = True
            mc = ml[j] < 0 if d > 0 else ml[j] > 0
            s = first[j + 1]
            if go_c[j] and armed and mc and s >= free and np.isfinite(P[j]):
                e = o[s]; p = P[j]
                m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 15 * p, e + d * 15 * p, 0.0, 0, False)
                out.append(rec(D, "mt4_8356_MAMACD", c, "H1", s, m, d, e, px, why)); free = m + 1; armed = False
    return out


def X8101(D, c):
    """up3x1 Krohabor D：SMA24/60/120 右移 6 根，三线排列 + 斜率条件进场；止损 110、止盈 5 点；平仓条件照 MQL4 的 a>b>c 字面（布尔值和价格比）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    s24, s60, s120 = sma(C, 24), sma(C, 60), sma(C, 120)
    ma1, ma4 = sh(s24, 6), sh(s24, 5); ma2, ma5 = sh(s60, 6), sh(s60, 5); ma3, ma6 = sh(s120, 6), sh(s120, 5)
    buy = (ma3 < ma5) & (ma3 < ma2) & (ma3 < ma4) & (ma3 < ma1) & (ma6 < ma5) & (ma6 < ma2) & (ma6 < ma4) & (ma6 < ma1) & (ma2 > ma1) & (ma5 < ma4)
    sell = (ma3 > ma5) & (ma3 > ma2) & (ma3 > ma4) & (ma3 > ma1) & (ma6 > ma5) & (ma6 > ma2) & (ma6 > ma4) & (ma6 > ma1) & (ma2 < ma1) & (ma5 > ma4)
    f = lambda x: x.astype(float)
    exL = (f(ma1 > ma2) > ma3) & (f(ma6 < ma4) < ma5)       # MQL4: ma1>ma2>ma3 && ma6<ma4<ma5
    exS = (f(ma1 < ma2) < ma3) & (f(ma6 > ma4) > ma5)       # MQL4: ma1<ma2<ma3 && ma6>ma4>ma5
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:130] = 0
    return book(D, B, ent, exL, exS, stopsP(P, 110, 5, 0), c, "mt4_8101_Krohabor_D", "H1", reent_same=False)


def X8155(D, c):
    """up3x1 Investor：上一根振幅 > 60 点且阴线实体 > 50 点 → 卖（买入条件字面不可能成立）；周一（服务器时间）不开；止损 50、止盈 20 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    sell = (Hh - L > 60 * P) & (O > C) & (O - C > 50 * P) & (srv_dow(next_open_t(B)) != 1)
    ent = np.where(sell, -1, 0); ent[:30] = 0
    z = np.zeros(len(ent), bool)
    return book(D, B, ent, z, z, stopsP(P, 50, 20, 0), c, "mt4_8155_up3x1_Investor", "H1")


def X2200(D, c):
    """simple（MT5）：永远持仓，第一笔做多；止盈 46 点后同方向再开，止损 31 点后反方向再开。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    out = []; d = 1; s = first[20]
    while s < n - 1:
        jh = np.searchsorted(first, s, side="right") - 2            # 最近一根已收盘的 1 小时 K 线
        p = P[jh] if jh >= 0 else np.nan
        if not np.isfinite(p): s += 60; continue
        e = o[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 31 * p, e + d * 46 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_2200_simple", c, "H1", s, m, d, e, px, why))
        if why == 1: d = -d
        s = m + 1
    return out


def X13809(D, c):
    """RSI_Expert：RSI(14) 从 30 下方回到上方买、从 70 上方回到下方卖；反向信号平掉全部反向单；每个信号都开新单；默认无止损止盈。"""
    B = bars(D, H); r = rsi(B["c"], 14)
    buy = (r > 30) & (sh(r) < 30); sell = (r < 70) & (sh(r) > 70)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    return book(D, B, ent, sell, buy, lambda j, d, e: (0.0, 0.0, 0.0), c, "mt4_13809_RSI_Expert", "H1", overlap=True)


def X7756(D, c):
    """TradeChannel：20 根价格通道顶部不变时，收盘在通道上半部（或最高=顶部）→ 卖，止损 顶部+ATR(4)；底部对称买。碰到不变的顶/底平仓；移动止损 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, L, C = B["h"], B["l"], B["c"]
    R, S = rmax(Hh, 20), rmin(L, 20); RP, SP = sh(R), sh(S); Pv = (R + S + C) / 3; a4 = atr(B, 4)
    rflat, sflat = R == RP, S == SP
    sellc = ((Hh >= R) & rflat) | ((C < R) & rflat & (C > Pv))
    buyc = ((L <= S) & sflat) | ((C > S) & sflat & (C < Pv))
    ent = np.where(sellc, -1, np.where(buyc, 1, 0)); ent[:30] = 0
    exL = (Hh >= R) & rflat; exS = (L <= S) & sflat

    def st(j, d, e):
        sl = R[j] + a4[j] if d < 0 else S[j] - a4[j]
        return sl, 0.0, 30 * P[j]
    return book(D, B, ent, exL, exS, st, c, "mt4_7756_TradeChannel", "H1", mode=1, reent_same=False)


def X23152(D, c):
    """RSI EA v2（MT5）：RSI(14) 上穿 30 买、下穿 70 卖，多空各一本；反向穿越平仓；服务器 10:00–次日 05:00 才开仓；止损止盈 50 点，移动 5 点（步长 5）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 14); o, h, l = D["o"], D["h"], D["l"]
    hr = srv_hour(next_open_t(B)); tok = (hr >= 10) | (hr < 5)
    buy = (r > 30) & (sh(r) < 30); sell = (r < 70) & (sh(r) > 70)
    out = []
    for d in (1, -1):
        ent = np.where((buy if d > 0 else sell) & tok, d, 0); ent[:30] = 0

        def st(j, dd, e): return e - dd * 50 * P[j], e + dd * 50 * P[j], 5 * P[j]

        def sf(s, cap, dd, e, sl, tp, trl): return sim_ts(o, h, l, s, cap, dd, e, sl, tp, trl, trl)
        out += book(D, B, ent, sell, buy, st, c, "mt5_23152_RSI_EA_v2", "H1", simf=sf)
    return out


def X8322(D, c):
    """Trend RDS：每天服务器 08:00，从上一根往回找最近一根“连续三根低点抬高”（买）或“连续三根高点降低”（卖）且不是两者同时成立的 K 线；止损 30 点；服务器 00:00 平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, L = B["h"], B["l"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first)
    rise = (L > sh(L)) & (sh(L) > sh(L, 2)); fall = (Hh < sh(Hh)) & (sh(Hh) < sh(Hh, 2)); conf = rise & fall
    flag = (rise | fall) & ~conf
    idx = np.where(flag, np.arange(nb), -1); last = np.maximum.accumulate(idx)
    hr = srv_hour(B["t"]); zero = np.flatnonzero(hr == 0); out = []
    for i in np.flatnonzero(hr == 8):
        j = i - 1
        if j < 110 or not np.isfinite(P[j]): continue
        k = last[j]
        if k < 0 or j - k >= 100: continue
        d = 1 if rise[k] else -1
        s = first[i]; e = o[s]; z = np.searchsorted(zero, i, side="right")
        cap = first[zero[z]] if z < len(zero) else len(o); cap = min(cap, s + MAXHOLD_MIN)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 30 * P[j], 0.0, 0.0, 0, False)
        out.append(rec(D, "mt4_8322_Trend_RDS", c, "H1", s, m, d, e, px, why))
    return out


def fractals(B):
    """MT4 分形：中间那根高于左边两根（严格）且不低于右边两根；在第 k+2 根收盘才确认。返回 (上分形, 下分形) 按分形所在 K 线标记。"""
    Hh, L = B["h"], B["l"]; n = len(Hh)
    hp1, hp2 = np.r_[Hh[1:], np.nan], np.r_[Hh[2:], np.nan, np.nan]
    lp1, lp2 = np.r_[L[1:], np.nan], np.r_[L[2:], np.nan, np.nan]
    up = (Hh > sh(Hh)) & (Hh > sh(Hh, 2)) & (Hh >= hp1) & (Hh >= hp2)
    dn = (L < sh(L)) & (L < sh(L, 2)) & (L <= lp1) & (L <= lp2)
    return up, dn


def X7255(D, c):
    """cloudzs trade 2：Stoch(8,8,4,LWMA,收盘/收盘) 信号线在 80 上方下穿主线（或最近两个已确认分形都是上分形）→ 卖；对称买。
    止损 0.05（500 点），移动止损 0.01（100 点）；多单遇反向信号平仓（空单的信号平仓源码有 bug 不平）；当天平过仓就不再开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first)
    mn, sg = stoch_ext(B, 8, 8, 4, 3, True)
    u1 = np.zeros(nb, int)
    u1[(sg >= 80) & (sh(sg) <= sh(mn)) & (sg >= mn)] = 2
    u1[(u1 == 0) & (sg <= 20) & (sh(sg) >= sh(mn)) & (sg <= mn)] = 1
    up, dn = fractals(B); u2 = np.zeros(nb, int)
    for j in range(10, nb):
        fu = fd = f = 0; k = j - 2                              # 只用已确认分形（源码从 shift 2 开始，会用到未收盘那根）
        while f < 2 and k >= 2:
            if up[k]: fu += 1; f += 1
            if dn[k]: fd += 1; f += 1
            k -= 1
        u2[j] = 2 if fu == 2 else (1 if fd == 2 else 0)
    U = np.where((u1 == 2) | (u2 == 2), 2, np.where((u1 == 1) | (u2 == 1), 1, 0)); U[:40] = 0
    exl = np.flatnonzero(U == 2); out = []; free = 0; lock = -1
    for j in range(40, nb - 1):
        s = first[j + 1]
        if s < free or U[j] == 0 or not np.isfinite(P[j]) or srv_day(D["t"][s]) == lock: continue
        d = 1 if U[j] == 1 else -1; e = o[s]; p = P[j]; cap = min(s + MAXHOLD_MIN, len(o))
        if d > 0:
            k = np.searchsorted(exl, j + 1)
            if k < len(exl) and exl[k] + 1 < nb: cap = min(cap, first[exl[k] + 1])
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 500 * p, 0.0, 100 * p, 1, False)
        out.append(rec(D, "mt4_7255_cloudzs_trade2", c, "H1", s, m, d, e, px, why))
        free = m + 1; lock = srv_day(D["t"][m])
    return out


def env_side(D, B, P, up, lo, d, coin, ea):
    """Envelope 2 单边：挂止损单在布林带外轨（只往有利方向改），止损 = 另一条轨，止盈 = 入场轨 ± 21 点；成交后每根 K 线把止损上移到另一条轨。"""
    o, h, l = D["o"], D["h"], D["l"]; C = B["c"]; first = np.r_[B["first"], len(o)]; nb = len(B["first"])
    hr = srv_hour(next_open_t(B)); out = []; state = 0; free = 0
    pb = psl = ptp = e = sl = tp = 0.0; s0 = 0
    for j in range(150, nb - 1):
        a, b = first[j + 1], first[j + 2]
        if not np.isfinite(P[j]) or not np.isfinite(up[j]): continue
        ent_l, opp = (up[j], lo[j]) if d > 0 else (lo[j], up[j])
        if state == 0 and a >= free and 1 <= hr[j] <= 22 and lo[j] < C[j] < up[j]:
            state = 1; pb, psl, ptp = ent_l, opp, ent_l + d * 21 * P[j]
        elif state == 1 and d * (ent_l - pb) < 0:
            pb, psl, ptp = ent_l, opp, ent_l + d * 21 * P[j]
        if state == 1:
            hit = np.flatnonzero(h[a:b] >= pb) if d > 0 else np.flatnonzero(l[a:b] <= pb)
            if not len(hit): continue
            m0 = a + hit[0]; e = max(pb, o[m0]) if d > 0 else min(pb, o[m0])
            if d * (e - psl) <= 0: state = 0; continue
            sl, tp, s0 = psl, ptp, m0; state = 2
            m, px, why = sim(o, h, l, m0, b, d, e, sl, tp, 0.0, 0, True)
        elif state == 2:
            if d * (C[j] - e) > 0 and d * (C[j] - opp) > 0 and d * (opp - sl) > 0: sl = opp
            if a - s0 >= MAXHOLD_MIN:
                m, px, why = a, o[a], 0
            else:
                m, px, why = sim(o, h, l, a, b, d, e, sl, tp, 0.0, 0, False)
        else:
            continue
        if why == 0 and m == b and not (a - s0 >= MAXHOLD_MIN): continue      # 这根 K 线内没出场
        out.append(rec(D, ea, coin, "H1", s0, m, d, e, px, why)); state = 0; free = m + 1
    return out


def X7657(D, c):
    """Envelope 2：布林带(144, 4 倍标准差) 上轨挂买入止损单、下轨挂卖出止损单（服务器 1–22 点挂，价格在两轨之间）；止损另一条轨；止盈 21 点（三张单按第一张算）；止损跟随另一条轨。多空各一本。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; _, up, lo = bands(B["c"], 144, 4.0)
    return env_side(D, B, P, up, lo, 1, c, "mt4_7657_Envelope2") + env_side(D, B, P, up, lo, -1, c, "mt4_7657_Envelope2")


@njit
def turtle_core(o, h, l, c, first, mxE, mnE, mxS, mnS, mxL, mnL, A, b0, maxhold):
    n = len(o); nb = len(first)
    S = []; M = []; Dd = []; E = []; X = []; W = []
    pos = 0; prev = False; e = 0.0; sl = 0.0; tp = 0.0; s0 = 0
    for b in range(b0, nb):
        a = first[b]; z = first[b + 1] if b + 1 < nb else n
        if not np.isfinite(A[b]) or not np.isfinite(mxL[b]): continue
        for m in range(a, z):
            if pos != 0:
                d = pos; px = 0.0; why = -1
                if d > 0:
                    if l[m] <= sl or l[m] < mnE[b]:
                        if sl >= mnE[b]: px = sl if o[m] > sl else o[m]; why = 1; prev = False
                        else: px = mnE[b] if o[m] > mnE[b] else o[m]; why = 0
                    elif m > s0 and h[m] >= tp: px = tp if o[m] < tp else o[m]; why = 2; prev = True
                else:
                    if h[m] >= sl or h[m] > mxE[b]:
                        if sl <= mxE[b]: px = sl if o[m] < sl else o[m]; why = 1; prev = False
                        else: px = mxE[b] if o[m] < mxE[b] else o[m]; why = 0
                    elif m > s0 and l[m] <= tp: px = tp if o[m] > tp else o[m]; why = 2; prev = True
                if why < 0 and m - s0 >= maxhold: px = o[m]; why = 0
                if why >= 0:
                    S.append(s0); M.append(m); Dd.append(d); E.append(e); X.append(px); W.append(why); pos = 0
                continue
            if prev:
                p = c[m]
                if (mnE[b] <= p <= mxE[b]) or (mnL[b] <= p <= mxL[b]): prev = False
                continue
            up = h[m] > mxS[b]; dn = l[m] < mnS[b]
            if up and dn:
                if mxS[b] - o[m] <= o[m] - mnS[b]: dn = False
                else: up = False
            if up or dn:
                d = 1 if up else -1
                e = max(mxS[b], o[m]) if d > 0 else min(mnS[b], o[m])
                pos = d; prev = True; tp = e + d * A[b]; sl = e - d * A[b]; s0 = m
                if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):       # 成交那一分钟只认止损
                    S.append(s0); M.append(m); Dd.append(d); E.append(e); X.append(sl); W.append(1); pos = 0; prev = False
    return S, M, Dd, E, X, W


def X16866(D, c):
    """Original Turtle Rules Trader（MT5）：价格突破 20 根唐奇安通道（含当前 K 线开盘价）就市价进场；止损止盈各 1 倍 ATR(20, Wilder)；
    反向突破 10 根通道平仓；止盈后要等价格回到 10 根或 55 根通道内才能再进。加仓不做（默认参数下止盈先到）。"""
    B = bars(D, H); O, Hh, L = B["o"], B["h"], B["l"]
    def lv(x, n, f): return f(O, sh(rmax(x, n) if f is np.maximum else rmin(x, n)))
    mxE, mnE = lv(Hh, 9, np.maximum), lv(L, 9, np.minimum)
    mxS, mnS = lv(Hh, 19, np.maximum), lv(L, 19, np.minimum)
    mxL, mnL = lv(Hh, 54, np.maximum), lv(L, 54, np.minimum)
    A = sh(smma(np.nan_to_num(tr(B)), 20))
    S, M, Dd, E, X, W = turtle_core(D["o"], D["h"], D["l"], D["c"], B["first"].astype(np.int64), mxE, mnE, mxS, mnS, mxL, mnL, A, 60, MAXHOLD_MIN)
    return [rec(D, "mt5_16866_TurtleTrader", c, "H1", S[i], M[i], Dd[i], E[i], X[i], W[i]) for i in range(len(S))]


def X7638(D, c):
    """3MA Bunny Cross：LWMA5（上上根）≤ LWMA20（上一根）且 LWMA5（上一根）≥ LWMA20 → 买，反之卖；最近 2 根内开的单遇反向交叉就平掉反手，
    否则每次交叉都新开一单，旧单永不平（只靠 30 天上限）。无止损止盈。"""
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    f, s = lwma(B["c"], 5), lwma(B["c"], 20)
    rising = (sh(f) <= s) & (f >= s); falling = (sh(f) >= s) & (f <= s)
    tr_ = []                                              # [entry_bar, d, close_minute]
    for j in np.flatnonzero(rising | falling):
        if j < 30 or j + 1 >= nb: continue
        d = 1 if rising[j] else -1; s1 = first[j + 1]
        rec_ = [t for t in tr_ if t[0] >= j - 1 and t[2] < 0]
        if rec_:
            t = rec_[0]
            if t[1] == -d: t[2] = s1; tr_.append([j + 1, d, -1])
        else:
            tr_.append([j + 1, d, -1])
    out = []
    for eb, d, cm in tr_:
        s0 = first[eb]; cap = min(s0 + MAXHOLD_MIN, n) if cm < 0 else min(cm, s0 + MAXHOLD_MIN)
        m, px, why = sim(o, h, l, s0, cap, d, o[s0], 0.0, 0.0, 0.0, 0, False)
        out.append(rec(D, "mt4_7638_3MA_Bunny", c, "H1", s0, m, d, o[s0], px, why))
    return out


def X23039(D, c):
    """Parabolic SAR EA（MT5，M30）：上一根 SAR 在最低价下方 → 平空开多；在最高价上方 → 平多开空；止损止盈 50 点。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; sar = psar(B["h"], B["l"], 0.02, 0.2)
    buy = sar < B["l"]; sell = sar > B["h"]
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    return book(D, B, ent, sell, buy, stopsP(P, 50, 50, 0), c, "mt5_23039_Parabolic_SAR", "M30")


def X7637(D, c):
    """3 Screens（M1→M5）：H1 MACD(22,27) 主线上升且 < 0、M15 Stoch(5,3,11) 主线 < 26 且上升、M5 收盘 > 前一根最高 → 买，止损 17、移动 88 点；
    H1 MACD(19,77) 主线下降且前值 > 0、M15 Stoch(9,3,19) 主线 > 70、M5 收盘 < 前一根最低 → 卖，止损 40、移动 76 点。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; Bh = bars(D, H); B15 = bars(D, 15 * MIN)
    m1 = ema(Bh["c"], 22) - ema(Bh["c"], 27); m2 = ema(Bh["c"], 19) - ema(Bh["c"], 77)
    s1, _ = stoch(B15, 5, 3, 11); s2, _ = stoch(B15, 9, 3, 19)
    T = B["t"] + 5 * MIN
    kh = np.searchsorted(Bh["t"], T - H, side="right") - 1; k15 = np.searchsorted(B15["t"], T - 15 * MIN, side="right") - 1
    ok = (kh >= 1) & (k15 >= 1); kh = np.clip(kh, 1, None); k15 = np.clip(k15, 1, None)
    buy = ok & (m1[kh] > m1[kh - 1]) & (m1[kh] < 0) & (s1[k15] < 26) & (s1[k15] > s1[k15 - 1]) & (B["c"] > sh(B["h"]))
    sell = ok & (m2[kh] < m2[kh - 1]) & (m2[kh - 1] > 0) & (s2[k15] > 70) & (B["c"] < sh(B["l"]))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0

    def st(j, d, e):
        p = P[j]
        return (e - 17 * p, 0.0, 88 * p) if d > 0 else (e + 40 * p, 0.0, 76 * p)
    z = np.zeros(len(ent), bool)
    return book(D, B, ent, z, z, st, c, "mt4_7637_3Screens", "M5", mode=1)


FUNCS = [X8159, X8356, X8101, X8155, X2200, X13809, X7756, X23152, X8322, X7255, X7657, X16866, X7638, X23039, X7637]
