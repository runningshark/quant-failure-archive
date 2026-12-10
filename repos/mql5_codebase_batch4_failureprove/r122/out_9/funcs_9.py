# -*- coding: utf-8 -*-
"""第一百二十二轮 第 9 批：list_9.json 里能翻成规则的 EA。规则见 rules_9.md，全部 25 个的去留见 triage_9.json。"""
from eng import *
import numpy as np
import pandas as pd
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
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24


def stoch_main(hi, lo, c, k, sl):
    """Stochastic 主线（MT4/MT5 口径：slowing 为分子分母各自求和）。"""
    hh, ll = rmax(hi, k), rmin(lo, k)
    num, den = rsum(c - ll, sl), rsum(hh - ll, sl)
    return 100 * num / np.where(den == 0, np.nan, den)


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def adx_ema(B, n):
    """MT4 iADX / MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)（不是 Wilder）。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    up = np.maximum(up, 0); dn = np.maximum(dn, 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


def run_book2(D, B, ent, ex, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, reent_same=True):
    """同 eng.run_book（单仓）；reent_same=False 时信号平仓那分钟不能再开新单（要等下一根）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


@njit(cache=False)
def simx(o, h, l, s, cap, d, e, sl, tp, tr_trig, tr_dist, st_trig, st_lvl, first_sl_only):
    """通用 1 分钟逐笔：止损/止盈；浮盈 > tr_trig 后止损跟在 极值 − tr_dist（只朝有利方向移）；
    阶梯：浮盈 > st_trig[i] 时止损至少移到 进场 ± st_lvl[i]。同一分钟先判止损再判止盈，再更新止损。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            fav = h[m] - e
            if tr_dist > 0 and fav > tr_trig and h[m] - tr_dist > sl: sl = h[m] - tr_dist
            for i in range(len(st_trig)):
                if fav > st_trig[i] and sl < e + st_lvl[i]: sl = e + st_lvl[i]
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            fav = e - l[m]
            if tr_dist > 0 and fav > tr_trig and (sl <= 0 or l[m] + tr_dist < sl): sl = l[m] + tr_dist
            for i in range(len(st_trig)):
                if fav > st_trig[i] and (sl <= 0 or sl > e - st_lvl[i]): sl = e - st_lvl[i]
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


NOSTEP = np.zeros(0)


def run_bookx(D, B, ent, ex, stops, coin, ea, tf, maxhold=MAXHOLD_MIN, reent_same=True):
    """单仓，出场用 simx。stops(j,d,e) -> (sl, tp, tr_trig, tr_dist, st_trig, st_lvl)，价格单位。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, tt, td, stt, stl = stops(j, d, o[s])
        if not all(np.isfinite(v) for v in (sl, tp, tt, td)) or not np.all(np.isfinite(stt)): continue
        m, px, why = simx(o, h, l, s, cap, d, o[s], sl, tp, tt, td, stt, stl, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


# ---------------- 各 EA ----------------
def X1812(D, c):
    """masaradx（MT5，H1）：收盘 > SMA100、+DI ≥ −DI、收盘 > SAR(0.02,0.1) → 买；反之卖。收盘穿到 SAR 另一侧平仓。"""
    B = bars(D, H); cl = B["c"]; m = sma(cl, 100); _, pdi, mdi = adx_ema(B, 14); s = psar(B["h"], B["l"], 0.02, 0.1)
    buy = (cl > m) & (pdi >= mdi) & (cl > s); sell = (cl < m) & (pdi <= mdi) & (cl < s)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:101] = 0
    ex = np.where(cl < s, 1, np.where(cl > s, -1, 0))
    return run_book2(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_1812_masaradx", "H1", reent_same=False)


@njit(cache=False)
def _art(o, h, l, mh, first, slope, jok, Pk, maxhold):
    n = len(o); nb = len(first); N = 4 * nb + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    pos = 0; e = 0.0; sl = 0.0; tp = 0.0; op = 0.0; s0 = 0; pe = 0.0
    for k in range(6, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        p = Pk[k]
        lo = 1e300; hi = -1e300
        for m in range(a, b):
            if pos != 0:
                fm = m == s0; ex = False; px = 0.0; why = 0
                if pos > 0:
                    if l[m] <= sl:
                        px = sl if (o[m] > sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and h[m] >= tp:
                        px = tp if o[m] < tp else o[m]; why = 2; ex = True
                    elif (not fm) and mh[m] >= 26 and m > a and h[m] > hi and (hi - op) <= -20 * pe:
                        px = hi if o[m] < hi else o[m]; why = 0; ex = True
                else:
                    if h[m] >= sl:
                        px = sl if (o[m] < sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and l[m] <= tp:
                        px = tp if o[m] > tp else o[m]; why = 2; ex = True
                    elif (not fm) and mh[m] >= 26 and m > a and l[m] < lo and (op - lo) <= -20 * pe:
                        px = lo if o[m] > lo else o[m]; why = 0; ex = True
                if (not ex) and m - s0 >= maxhold:
                    px = o[m]; why = 0; ex = True
                if ex:
                    S[cnt] = s0; M[cnt] = m; Dd[cnt] = pos; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1; pos = 0
            elif mh[m] >= 26 and m > a and jok[k] and np.isfinite(p) and np.isfinite(slope[k]):
                d = 0
                if slope[k] >= 5 and slope[k] <= 8 and l[m] < lo:
                    d = 1; e = lo if o[m] > lo else o[m]
                elif slope[k] <= -5 and slope[k] >= -8 and h[m] > hi:
                    d = -1; e = hi if o[m] < hi else o[m]
                if d != 0:
                    pos = d; s0 = m; pe = p; sl = e - d * 50 * p; tp = e + d * 25 * p; op = o[a] - d * p
                    if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):
                        S[cnt] = s0; M[cnt] = m; Dd[cnt] = pos; E[cnt] = e; X[cnt] = sl; W[cnt] = 1; cnt += 1; pos = 0
            if h[m] > hi: hi = h[m]
            if l[m] < lo: lo = l[m]
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X7654(D, c):
    """Arttrader v1.5（H1）：EMA11(开盘价) 斜率 5–8 点，本根第 26 分钟后创本根新低 → 买（新高 → 卖）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Pk = sh(P); ob = B["o"]
    eo = ema(ob, 11); slope = (eo - sh(eo)) / Pk
    jok = np.ones(len(ob), bool)
    for i in range(5):
        jok &= np.abs(sh(ob, i) - sh(ob, i + 1)) < 30 * Pk
    for i in range(4):
        jok &= np.abs(sh(ob, i) - sh(ob, i + 2)) < 55 * Pk
    jok &= np.isfinite(Pk)
    mh = ((D["t"] // MIN) % 60).astype(np.int64)
    S, M, Dd, E, X, W = _art(D["o"], D["h"], D["l"], mh, B["first"], np.nan_to_num(slope, nan=1e9), jok, Pk, MAXHOLD_MIN)
    return [rec(D, "mt4_7654_Arttrader", c, "H1", int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X197(D, c, lvl=5.0):
    """ytg_ADX_V1（MT5，H1）：ADX Wilder(28) +DI 从下方上穿 5 → 买；−DI 上穿 5 → 卖（同时成立取卖）。止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; _, pdi, mdi = adx(B, 28)
    buy = (pdi > lvl) & (sh(pdi) < lvl); sell = (mdi > lvl) & (sh(mdi) < lvl)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:60] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 50, 0), 0, c, "mt5_197_ytg_ADX", "H1")


def X13802(D, c):
    """Traffic light（H1）：价格回到 SMA55 与 SMA120 之间记一次「准备」，四线多头排列且价格在 EMA5 上记一次「买」，两个都记上就买。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first)
    cl = B["c"]; red = sma(cl, 120); yel = sma(cl, 55); grn = ema(cl, 5); bH = ema(B["h"], 24); bL = ema(B["l"], 24)
    init = ((cl < red) & (cl > yel)) | ((cl < yel) & (cl > red))
    buyc = (grn > bH) & (bH > yel) & (yel > red) & (cl > grn)
    sellc = (grn < bL) & (bL < yel) & (yel < red) & (cl < grn)
    exl = np.flatnonzero(grn < yel); exs = np.flatnonzero(grn > yel)
    out = []; free_at = 0; Si = SB = SS = False
    for j in range(125, nb - 1):
        s = first[j + 1]
        if s < free_at: continue
        if init[j]: Si = True
        if buyc[j]: SB = True
        if sellc[j]: SS = True
        if SB and Si: d = 1; SB = False; Si = False
        elif SS and Si: d = -1; SS = False; Si = False
        else: continue
        p = P[j]
        if not np.isfinite(p): continue
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + MAXHOLD_MIN, len(o)); e = o[s]
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 60 * p, e + d * 120 * p, 0.0, 0, False)
        out.append(rec(D, "mt4_13802_TrafficLight", c, "H1", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


def X7680(D, c):
    """Farhad hill v2（H1）：MACD(开盘价) 主线 < 信号、Stoch(5,3,3) < 35、SAR 刚翻到价格下方、动量(14,开盘) < 100 → 买；反之卖。止盈 20，移动 15。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    mm, sg = macd(B["o"]); st = stoch_main(B["h"], B["l"], cl, 5, 3); sr = psar(B["h"], B["l"], 0.02, 0.2)
    mom = 100 * B["o"] / sh(B["o"], 14)
    buy = (mm < sg) & (st < 35) & (sr <= cl) & (sh(sr) > sr) & (mom < 100)
    sell = (mm > sg) & (st > 60) & (sr >= cl) & (sh(sr) < sr) & (mom > 100)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 20, 15), 1, c, "mt4_7680_Farhad", "H1")


def X7596(D, c):
    """Tunnelmethod（H1）：EMA12 上穿 EMA169 → 买；EMA12 下穿 EMA144 → 卖。止损 25、止盈 230；浮盈 > 20 后止损跟在 35 点外。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    e169, e144, e12 = ema(cl, 169), ema(cl, 144), ema(cl, 12)
    buy = (sh(e12) < sh(e169)) & (e12 > e169); sell = (sh(e12) > sh(e144)) & (e12 < e144)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:170] = 0
    def st(j, d, e):
        p = P[j]; return e - d * 25 * p, e + d * 230 * p, 20 * p, 35 * p, NOSTEP, NOSTEP
    return run_bookx(D, B, ent, np.zeros_like(ent), st, c, "mt4_7596_Tunnelmethod", "H1")


def X8217(D, c):
    """MultiIndicatorOptimizer（H1）：MACD、AO、OsMA、WPR、Stoch 五个 H1 信号加总，>0 且没有多单就买，<0 且没有空单就卖（多空两本账）。止损止盈各 50。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    mm, sg = macd(cl, 12, 26, 9)
    s_macd = (np.sign(mm) + np.sign(mm - sg)) / 2
    mid = (B["h"] + B["l"]) / 2; ao = sma(mid, 5) - sma(mid, 34)
    s_ao = (np.sign(ao) + np.sign(ao - sh(ao))) / 2
    s_osma = np.sign(mm - sg)
    w = wpr(B, 14); w1 = sh(w)
    s_wpr = np.where((w < -20) & (w1 >= -20), -1.0, np.where((w > -80) & (w1 <= -80), 1.0, 0.0))
    sm = stoch_main(B["h"], B["l"], cl, 5, 3); ss = sma(sm, 3); sm1 = sh(sm)
    s1 = np.where((sm < 80) & (sm1 >= 80), -1.0, np.where((sm > 20) & (sm1 <= 20), 1.0, 0.0))
    s_st = (s1 + np.nan_to_num(np.sign(sm - ss))) / 2
    tot = np.nan_to_num(s_macd) + np.nan_to_num(s_ao) + np.nan_to_num(s_osma) + s_wpr + s_st
    tot[:40] = 0
    entl = np.where(tot > 0, 1, 0); ents = np.where(tot < 0, -1, 0); z = np.zeros_like(entl)
    f = stopsP(P, 50, 50, 0); ea = "mt4_8217_MultiIndicatorOptimizer"
    return run_book(D, B, entl, z, f, 0, c, ea, "H1") + run_book(D, B, ents, z, f, 0, c, ea, "H1")


@njit(cache=False)
def _probe_pend(o, h, l, c, s, wend, d, dist):
    """Probe 的「跟着回撤重挂」的止损挂单。返回 (分钟, 成交价, 1 成交 / 0 删除 / −1 到数据末尾)。"""
    n = len(o); ref = o[s]; L = ref + d * dist
    for m in range(s, n):
        if d > 0:
            if h[m] >= L: return m, (L if o[m] < L else o[m]), L, 1
            if l[m] < ref:
                if m + 1 < wend: ref = l[m]; L = ref + dist
                else: return m, 0.0, L, 0
        else:
            if l[m] <= L: return m, (L if o[m] > L else o[m]), L, 1
            if h[m] > ref:
                if m + 1 < wend: ref = h[m]; L = ref - dist
                else: return m, 0.0, L, 0
    return n - 1, 0.0, L, -1


def X7877(D, c):
    """Probe（H4 CCI）：CCI(73,典型价) 上穿 −120 → 在价格上方 30 点挂买入止损（价格回落到挂单价以下就删掉重挂），
    止损 95，浮盈 60 移到保本，浮盈 > 110 后移动 110；CCI 下穿 120 平多并反向挂卖出止损。空头对称。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; o, h, l, cc = D["o"], D["h"], D["l"], D["c"]
    first = B["first"]; nb = len(first); n = len(o)
    ci = cci(B, 73); c1 = sh(ci)
    up = (ci > -120) & (c1 < -120); dn = (ci < 120) & (c1 > 120)
    up[:80] = False; dn[:80] = False
    iu = np.flatnonzero(up); idn = np.flatnonzero(dn)
    sig = sorted([(j, 1) for j in iu] + [(j, -1) for j in idn])
    out = []; t_free = 0
    stt = np.array([60.0]); stl = np.array([0.0])
    for j, d in sig:
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < t_free: continue
        p = P[j]
        if not np.isfinite(p): continue
        wend = first[j + 2] if j + 2 < nb else n
        m, e, L, kind = _probe_pend(o, h, l, cc, s, wend, d, 30 * p)
        if kind != 1:
            t_free = m + 1; continue
        kf = np.searchsorted(first, m, "right") - 1
        arr = idn if d > 0 else iu; k = np.searchsorted(arr, kf)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, m + MAXHOLD_MIN, n)
        if cap <= m:
            t_free = m + 1; continue
        m2, px, why = simx(o, h, l, m, cap, d, e, L - d * 95 * p, 0.0, 110 * p, 110 * p, stt * p, stl, True)
        out.append(rec(D, "mt4_7877_Probe", c, "H4", m, m2, d, e, px, why))
        t_free = m2 if why == 0 else m2 + 1
    return out


def X7661(D, c):
    """Bruno v1（M30，只做多）：+DI>−DI 且 +DI>20、SMA8(开盘)>SMA21(开盘)、Stoch(21,3,3 EMA) 主线>信号且<80、MACD(13,34,8)>0 且>信号、SAR 上升 → 买。
    收盘 < SAR 平仓，止损 30。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; cl = B["c"]
    sr = psar(B["h"], B["l"], 0.055, 0.21); _, pdi, mdi = adx_ema(B, 13)
    sm = stoch_main(B["h"], B["l"], cl, 21, 3); ss = ema(sm, 3)
    mm, sg = macd(cl, 13, 34, 8); m2 = sma(B["o"], 8); m3 = sma(B["o"], 21)
    buy = (pdi > mdi) & (pdi > 20) & (m2 > m3) & (sm > ss) & (sm < 80) & (mm > 0) & (mm > sg) & (sr > sh(sr))
    ent = np.where(buy, 1, 0); ent[:100] = 0
    ex = np.where(cl < sr, 1, 0)
    return run_book(D, B, ent, ex, stopsP(P, 30, 0, 0), 0, c, "mt4_7661_Bruno", "M30")


@njit(cache=False)
def _sr(o, h, l, first, R, S, tr, P, maxhold):
    n = len(o); nb = len(first); N = 4 * nb + 10
    Sa = np.empty(N, np.int64); Ma = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    Ea = np.empty(N); Xa = np.empty(N); Wa = np.empty(N, np.int64); cnt = 0
    pos = 0; e = 0.0; sl = 0.0; s0 = 0; p0 = 0.0
    for k in range(60, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        Rk = R[k]; Sk = S[k]
        if not (np.isfinite(Rk) and np.isfinite(Sk) and np.isfinite(P[k])):
            if pos == 0: continue
        for m in range(a, b):
            if pos != 0:
                fm = m == s0; ex = False; px = 0.0; why = 0
                if pos > 0:
                    if l[m] <= sl:
                        px = sl if (o[m] > sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and l[m] < Sk and Sk > e:
                        px = Sk if o[m] > Sk else o[m]; why = 0; ex = True
                    else:
                        fav = h[m] - e
                        if fav > 20 * p0 and sl < e + 10 * p0: sl = e + 10 * p0
                        if fav > 40 * p0 and sl < e + 20 * p0: sl = e + 20 * p0
                        if fav > 60 * p0 and sl < e + 30 * p0: sl = e + 30 * p0
                else:
                    if h[m] >= sl:
                        px = sl if (o[m] < sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and h[m] > Rk and Rk < e:
                        px = Rk if o[m] < Rk else o[m]; why = 0; ex = True
                    else:
                        fav = e - l[m]
                        if fav > 20 * p0 and sl > e - 10 * p0: sl = e - 10 * p0
                        if fav > 40 * p0 and sl > e - 20 * p0: sl = e - 20 * p0
                        if fav > 60 * p0 and sl > e - 30 * p0: sl = e - 30 * p0
                if (not ex) and m - s0 >= maxhold:
                    px = o[m]; why = 0; ex = True
                if ex:
                    Sa[cnt] = s0; Ma[cnt] = m; Dd[cnt] = pos; Ea[cnt] = e; Xa[cnt] = px; Wa[cnt] = why; cnt += 1; pos = 0
                continue
            if not (np.isfinite(Rk) and np.isfinite(Sk) and np.isfinite(P[k])): continue
            d = 0
            if tr[k] > 0 and h[m] > Rk:
                d = 1; e = Rk if o[m] < Rk else o[m]; sl = Sk
            elif tr[k] < 0 and l[m] < Sk:
                d = -1; e = Sk if o[m] > Sk else o[m]; sl = Rk
            if d != 0:
                pos = d; s0 = m; p0 = P[k]
                if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):
                    Sa[cnt] = s0; Ma[cnt] = m; Dd[cnt] = pos; Ea[cnt] = e; Xa[cnt] = sl; Wa[cnt] = 1; cnt += 1; pos = 0
    return Sa[:cnt], Ma[:cnt], Dd[:cnt], Ea[:cnt], Xa[:cnt], Wa[:cnt]


def X17568(D, c):
    """SupportResistTrade（M1 → M5，按原意修 bug）：开盘价在 EMA500 上方时，价格突破前 55 根最高 → 买，止损 = 前 55 根最低；
    下方对称。浮盈 20/40/60 点把止损移到 +10/+20/+30；有浮盈且跌破支撑平仓。"""
    B = bars(D, 5 * MIN); P = sh(atr(B, 14) / PTS["M5"])
    R = sh(rmax(B["h"], 55)); S = sh(rmin(B["l"], 55)); em = sh(ema(B["c"], 500))
    tr = np.where(B["o"] > em, 1, np.where(B["o"] < em, -1, 0)).astype(np.int64); tr[:500] = 0
    Sa, Ma, Dd, Ea, Xa, Wa = _sr(D["o"], D["h"], D["l"], B["first"], R, S, tr, P, MAXHOLD_MIN)
    return [rec(D, "mt5_17568_SupportResistTrade", c, "M5", int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(Sa, Ma, Dd, Ea, Xa, Wa)]


def X7593(D, c):
    """Vlado（H1）：WPR(100) > −50 → 做多状态，< −50 → 做空状态；状态翻转就平仓反手，无止损止盈。"""
    B = bars(D, H); w = wpr(B, 100)
    st = pd.Series(np.where(w > -50, 1.0, np.where(w < -50, -1.0, np.nan))).ffill().fillna(0).to_numpy()
    ent = np.where((st != 0) & (st != sh(st)), st, 0).astype(int); ent[:101] = 0
    ex = np.where(st < 0, 1, np.where(st > 0, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7593_Vlado", "H1")


def X18710(D, c):
    """Get_Rich_or_Die_Trying_GBP（MT5）：服务器 21:00–21:04 每分钟看前 18 根 1 分钟线，阴线多 → 买，阳线多 → 卖（逆势）；
    止损 100，浮盈 ≥ 40 平仓，移动止损 30（多单浮盈 > 35、空单 > 30 开始）。允许多单同时持有。"""
    o, h, l, cl, t = D["o"], D["h"], D["l"], D["c"], D["t"]; n = len(o)
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    hr = srv_hour(t); mi = (t // MIN) % 60
    idx = np.flatnonzero((hr == 21) & (mi < 5))
    bear = (o > cl).astype(np.int64); bull = (o < cl).astype(np.int64)
    cb = np.r_[0, np.cumsum(bear)]; cu = np.r_[0, np.cumsum(bull)]
    out = []
    for m in idx:
        if m < 18 or m + 1 >= n: continue
        nd = cb[m] - cb[m - 18]; nu = cu[m] - cu[m - 18]          # 前 18 根已收盘 1 分钟线 m−18 … m−1
        d = 1 if nd > nu else (-1 if nd < nu else 0)
        if d == 0: continue
        jh = np.searchsorted(Bh["t"], t[m], side="right") - 2      # 最近已收盘 H1
        if jh < 0: continue
        p = P[jh]
        if not np.isfinite(p): continue
        e = o[m]; cap = min(m + MAXHOLD_MIN, n)
        trig = 35 * p if d > 0 else 30 * p
        m2, px, why = simx(o, h, l, m, cap, d, e, e - d * 100 * p, e + d * 40 * p, trig, 30 * p, NOSTEP, NOSTEP, False)
        out.append(rec(D, "mt5_18710_GetRichOrDieTrying", c, "H1", m, m2, d, e, px, why))
    return out


def X1105(D, c):
    """e-TurboFx（MT5，H1）：最近 3 根收盘都是阴线且实体一根比一根大 → 买；都是阳线且实体递增 → 卖。止损 70、止盈 120。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o_, c_ = B["o"], B["c"]; bd = np.abs(c_ - o_)
    dn3 = (c_ < o_) & (sh(c_) < sh(o_)) & (sh(c_, 2) < sh(o_, 2))
    up3 = (c_ > o_) & (sh(c_) > sh(o_)) & (sh(c_, 2) > sh(o_, 2))
    inc = (bd > sh(bd)) & (sh(bd) > sh(bd, 2))
    ent = np.where(dn3 & inc, 1, np.where(up3 & inc, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 70, 120, 0), 0, c, "mt5_1105_eTurboFx", "H1")


def X7686(D, c):
    """FX10EA（H1）：LWMA10>SMA20、Stoch(10,6,6) 主线上升、RSI28>50、MACD(24,52,18)>0 → 买；全反 → 卖。
    多单在买入条件不再全部成立时平，空单在买入条件成立时平。只在美东 8–24 点、2–4 点开仓。止损 20、止盈 50。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    f = lwma(cl, 10); s = sma(cl, 20); r = rsi(cl, 28); st = stoch_main(B["h"], B["l"], cl, 10, 6); mm, _ = macd(cl, 24, 52, 18)
    gl = (f > s) & (st > sh(st)) & (r > 50) & (mm > 0)
    gs = (f < s) & (st < sh(st)) & (r < 50) & (mm < 0)
    hs = srv_hour(B["t"]); est = (hs - 6) % 24
    okh = ((est >= 8) & (est < 24)) | ((est >= 2) & (est < 4))
    ok_next = np.r_[okh[1:], False]                                      # 进场那根（j+1）所在小时
    ent = np.where(gl & ok_next, 1, np.where(gs & ok_next, -1, 0)); ent[:60] = 0
    ex = np.where(gl, -1, 1)
    return run_book(D, B, ent, ex, stopsP(P, 20, 50, 0), 0, c, "mt4_7686_FX10EA", "H1")


def X7603(D, c):
    """Suffic369（H1，新 K 线开盘判断）：SMA3(收盘) 上穿 SMA5(最高) 且 开盘价 < 布林(156,1) 下轨 → 买；
    SMA3 下穿 SMA5(最低) 且 开盘价 > 上轨 → 卖；反向信号平仓。止损 30、止盈 60、移动 30。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o_, h_, l_, c_ = B["o"], B["h"], B["l"], B["c"]
    s3 = sma(c_, 3); sh5 = sma(h_, 5); sl5 = sma(l_, 5)
    # 第 k 根开盘第一笔：当根 C=H=L=O
    s3_0 = (sh(c_, 1) + sh(c_, 2) + o_) / 3
    h5_0 = (sh(rsum(h_, 4)) + o_) / 5
    l5_0 = (sh(rsum(l_, 4)) + o_) / 5
    n = 156; sm = sh(rsum(c_, n - 1)) + o_; sq = sh(rsum(c_ ** 2, n - 1)) + o_ ** 2
    mu = sm / n; sd = np.sqrt(np.maximum(sq / n - mu ** 2, 0)); lo = mu - sd; up = mu + sd
    buyk = (sh(s3) < sh(sh5)) & (s3_0 > h5_0) & (o_ < lo)
    sellk = (sh(s3) > sh(sl5)) & (s3_0 < l5_0) & (o_ > up)
    ent = at_open(np.where(buyk, 1, np.where(sellk, -1, 0))).astype(int); ent[:160] = 0
    ex = at_open(np.where(sellk, 1, np.where(buyk, -1, 0))).astype(int)
    return run_book2(D, B, ent, ex, stopsP(P, 30, 60, 30), 1, c, "mt4_7603_Suffic369", "H1", reent_same=False)


def X1077(D, c):
    """up3x1（MT5，H1）：三条 SMA(24/60/120) 都右移 6 根；快线上穿中线、中线 < 慢线、快线 < 慢线 → 买；反之卖。
    止损 10、止盈 15、移动 10（5 位点数 ÷10）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    f = sma(cl, 24); m = sma(cl, 60); s = sma(cl, 120)
    f0, f1, m0, m1, s0, s1 = sh(f, 5), sh(f, 6), sh(m, 5), sh(m, 6), sh(s, 5), sh(s, 6)
    buy = (f1 < m1) & (m0 < f0) & (m1 < s1) & (f0 < s0)
    sell = (f1 > m1) & (m0 > f0) & (m1 > s1) & (f0 > s0)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:130] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 10, 15, 10), 1, c, "mt5_1077_up3x1", "H1")


FUNCS = [X1812, X7654, X197, X13802, X7680, X7596, X8217, X7877, X7661, X17568, X7593, X18710, X1105, X7686, X7603, X1077]
