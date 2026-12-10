# -*- coding: utf-8 -*-
"""第 120 轮 第 3 批：25 个 EA 中可测的 14 个。规则见 rules_3.md，不测的见 triage_3.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit
from scipy.stats import rankdata

WEEK = 7 * DAY


# ---------------------------------------------------------------- 小工具
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """同 run_book（单仓），但平多/平空信号分开给（exl[j] 平多、exs[j] 平空，同一根可以都为真）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def last_closed(Bt, T, span):
    """时刻 T（毫秒）之前最近一根已收盘 K 线的下标（K 线开盘时间 Bt，长度 span）。"""
    return np.searchsorted(Bt, T - span, side="right") - 1


def stoch_cc(B, k, d, sl, dmethod):
    """MT4 iStochastic，价格字段 1（收盘/收盘），信号线用 ma(dmethod)。"""
    c = pd.Series(B["c"]); hh = c.rolling(k).max(); ll = c.rolling(k).min()
    main = (100 * (c - ll).rolling(sl).sum() / (hh - ll).rolling(sl).sum().replace(0, np.nan)).to_numpy()
    sig = ma(np.nan_to_num(main, nan=50.0), d, dmethod).copy(); sig[~np.isfinite(main)] = np.nan
    return main, sig


# ---------------------------------------------------------------- 8666 抛物线 + 斐波那契（限价单）
def _mm_low(L, x0, n):
    x = x0
    for _ in range(200):
        a = L[x:x + n]; b = L[x + n:x + 2 * n]
        if len(b) < n: return a.min()
        if a.min() > b.min(): x += n
        else: return a.min()
    return L[x:x + n].min()


def X8666(D, c):
    o, h, l = D["o"], D["h"], D["l"]
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; fs = psar(B["h"], B["l"], 0.02, 0.2); ss = psar(B["h"], B["l"], 0.005, 0.05)
    first = B["first"]; nb = len(first); O, Hh, Lw = B["o"], B["h"], B["l"]
    sarmax = sarmin = 0; pend = []          # (方向, 下单 K 线, 价, 止损, 止盈)
    for k in range(60, nb):                   # 第 k 根开盘 = 源码的新 K 线第一笔，Bid ≈ O[k]
        j = k - 1; bid = O[k]; f, s_ = fs[j], ss[j]
        if not (np.isfinite(f) and np.isfinite(s_) and np.isfinite(P[j])): continue
        if f > bid and s_ < bid: sarmax = 1
        if s_ > bid: sarmax = 0
        if f < bid and s_ > bid: sarmin = 1
        if s_ < bid: sarmin = 0
        p = P[j]; done = False
        if s_ < bid and f < bid and sarmax == 1:
            sarmax = 0
            Lr = np.r_[bid, Lw[j::-1][:400]]           # 下标 0 = 当前 K 线（只有开盘价），1 = 第 j 根 …
            mn = _mm_low(Lr, 0, 3); mx = Hh[j]
            op = mn + (mx - mn) * 0.5; sl = mn - 100 * p; tp = mn + (mx - mn) * 1.61
            if (bid - op) < 5 * p or (bid - sl) < 5 * p or (tp - bid) < 5 * p: done = True
            else: pend.append((1, k, op, sl, tp))
        if not done and s_ > bid and f > bid and sarmin == 1:
            sarmin = 0
            Hr = np.r_[bid, Hh[j::-1][:400]]
            mx = -_mm_low(-Hr, 0, 3); mn = Lw[j]
            op = mx - (mx - mn) * 0.5; sl = mx + 100 * p; tp = mx - (mx - mn) * 1.61
            if (op - bid) < 5 * p or (sl - bid) < 5 * p or (bid - tp) < 5 * p: done = True
            else: pend.append((-1, k, op, sl, tp))
    # 撤单：第 c 根开盘时快抛物线（第 c−1 根）在价格上方 → 撤买限价；下方 → 撤卖限价
    kk = np.arange(1, nb); cxl_b = np.r_[False, fs[kk - 1] > O[kk]]; cxl_s = np.r_[False, fs[kk - 1] < O[kk]]
    ib, is_ = np.flatnonzero(cxl_b), np.flatnonzero(cxl_s); out = []
    for d, k, op, sl, tp in pend:
        arr = ib if d > 0 else is_; q = np.searchsorted(arr, k + 1)
        end = first[arr[q]] if q < len(arr) else len(o)
        s0 = first[k]
        hit = np.flatnonzero(l[s0:end] <= op) if d > 0 else np.flatnonzero(h[s0:end] >= op)
        if not len(hit): continue
        m0 = s0 + hit[0]; e = min(op, o[m0]) if d > 0 else max(op, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, len(o)), d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt4_8666_ParabolicFibo", c, "H1", m0, m, d, e, px, why, fin=MAKER, tp_maker=True))
    return out


# ---------------------------------------------------------------- 611 cs2011
def X611(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m, s = macd(B["c"], 30, 500, 36)
    up = ((sh(m) < 0) & (m > 0)) | ((m > 0) & (sh(s, 2) > sh(s)) & (sh(s) < s))
    dn = ((sh(m) > 0) & (m < 0)) | ((m < 0) & (sh(s, 2) < sh(s)) & (sh(s) > s))
    ent = np.where(dn, -1, np.where(up, 1, 0)); ent[:600] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 220, 0), 0, c, "mt5_611_cs2011", "H1")


# ---------------------------------------------------------------- 8216 The Puncher
def X8216(D, c):
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]
    _, sg = stoch_cc(B, 100, 3, 3, 2); r = rsi(B["c"], 14)
    buy = (sg < 30) & (r < 30); sell = (sg > 70) & (r > 70)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:150] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 2000, 0, 0), 0, c, "mt4_8216_ThePuncher", "M15")


# ---------------------------------------------------------------- 8311 Altarius RSI & Stoch
def X8311(D, c):
    o, h, l = D["o"], D["h"], D["l"]
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first); O = B["o"]
    m15, s15 = stoch(B, 15, 8, 8); m10, s10 = stoch(B, 10, 3, 3); r3 = rsi(price(B, 4), 3)
    dif = np.abs(m10 - s10) > 5
    buy = (m15 > s15) & (m15 < 50) & dif; sell = (m15 < s15) & (m15 > 55) & dif & ~buy
    xl = (r3 > 60) & (s15 < sh(s15)) & (s15 > 70); xs = (r3 < 40) & (s15 > sh(s15)) & (s15 < 30)
    out = []; j = 30
    while j < nb - 1:
        if not ((buy[j] or sell[j]) and np.isfinite(P[j])): j += 1; continue
        d = 1 if buy[j] else -1; s = first[j + 1]; e = o[s]; lim = 13 * P[j]
        cap = min(s + MAXHOLD_MIN, len(o)); k = j + 1; xm = None
        while k < nb - 1 and first[k + 1] < cap:          # 第 k 根收盘后、第 k+1 根开盘时检查
            if d * (O[k + 1] - e) <= -lim or (xl[k] if d > 0 else xs[k]): xm = first[k + 1]; break
            k += 1
        if xm is None: xm = cap if cap < len(o) else len(o) - 1
        px = o[xm]; out.append(rec(D, "mt4_8311_AltariusRSIStoch", c, "H1", s, xm, d, e, px, 0))
        j = k + 1                                         # 平仓那根开盘不再开，下一根开盘起才看
    return out


# ---------------------------------------------------------------- 8079 Universal Investor
def X8079(D, c):
    B = bars(D, H); e_ = ema(B["c"], 23); w = lwma(B["c"], 23)
    buy = (w > e_) & (w > sh(w)) & (e_ > sh(e_)); sell = (w < e_) & (w < sh(w)) & (e_ < sh(e_))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    ex = np.where(w < e_, 1, np.where(w > e_, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_8079_UniversalInvestor", "H1")


# ---------------------------------------------------------------- 8610 21hour
def X8610(D, c):
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    d0 = int((t[0] + SRV) // DAY) + 1; d1 = int((t[-1] + SRV) // DAY)
    for dd in range(d0, d1):
        T10 = dd * DAY - SRV + 10 * H; T22 = dd * DAY - SRV + 22 * H
        s = np.searchsorted(t, T10); s22 = np.searchsorted(t, T22)
        if s >= len(t) or t[s] != T10 or s22 >= len(t): continue
        jh = last_closed(Bh["t"], T10, H)
        if jh < 15 or not np.isfinite(P[jh]): continue
        p = P[jh]; a = o[s]; L1, L2 = a + 15 * p, a - 15 * p
        hb = h[s:s22] >= L1; ls = l[s:s22] <= L2; any_ = hb | ls
        if not any_.any(): continue
        m0 = s + int(np.argmax(any_)); i = m0 - s
        if hb[i] and ls[i]: d = 1 if abs(o[m0] - L1) <= abs(o[m0] - L2) else -1
        else: d = 1 if hb[i] else -1
        e = max(L1, o[m0]) if d > 0 else min(L2, o[m0]); tp = a + d * 215 * p
        m, px, why = sim(o, h, l, m0, s22, d, e, 0.0, tp, 0.0, 0, True)
        out.append(rec(D, "mt4_8610_21hour", c, "H1", m0, m, d, e, px, why))
    return out


# ---------------------------------------------------------------- 7259 MACD EA
def X7259(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m, s = macd(B["c"], 2300, 4000, 800)
    up = (sh(m) > sh(s)) & (sh(m, 3) < sh(s, 3)); dn = (sh(m) < sh(s)) & (sh(m, 3) > sh(s, 3))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:1000] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 80, 70, 0), 0, c, "mt4_7259_MACD_EA", "H1")


# ---------------------------------------------------------------- 7912 up3x1 premium（照源码：恒为真 → 只做多）
def X7912(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    ent = np.ones(len(B["c"]), int); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 100, 150, 0), 0, c, "mt4_7912_up3x1_premium", "H1")


# ---------------------------------------------------------------- 8097 up3x1
def X8097(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    a, b, q = sma(C, 24), sma(C, 60), sma(C, 120)
    a1, b1, q1 = sh(a, 6), sh(b, 6), sh(q, 6); a0, b0, q0 = sh(a, 5), sh(b, 5), sh(q, 5)
    buy = (a1 < b1) & (b1 < q1) & (b0 < a0) & (a0 < q0)
    sell = (a1 > b1) & (b1 > q1) & (b0 > a0) & (a0 > q0)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 100, 150, 0), 0, c, "mt4_8097_up3x1", "H1")


# ---------------------------------------------------------------- 7876 SilverTrend v3
def j_tpo(x, n=14):
    out = np.full(len(x), np.nan)
    if len(x) < n: return out
    W = np.lib.stride_tricks.sliding_window_view(x, n); R = rankdata(W, axis=1)
    tt = np.arange(1, n + 1); f20 = (n + 1) / 2; f18 = 12 / (n * (n - 1) * (n + 1))
    out[n - 1:] = f18 * ((R - f20) * (tt - f20)).sum(axis=1)
    return out


def X7876(D, c):
    B = bars(D, H); C = B["c"]; n = len(C)
    smx = pd.Series(B["h"]).rolling(9).max().to_numpy(); smn = pd.Series(B["l"]).rolling(9).min().to_numpy()
    lo = smn + (smx - smn) * 0.30; hi = smx - (smx - smn) * 0.30
    sig = np.zeros(n, int); up = False
    for j in range(n):
        if np.isfinite(lo[j]):
            if C[j] < lo[j]: up = False
            if C[j] > hi[j]: up = True
        sig[j] = 1 if up else -1
    tpo = j_tpo(C, 14); chg = sig != sh(sig.astype(float))
    t1 = np.r_[B["t"][1:], B["t"][-1] + H] + SRV                       # 下一根（进场那根）开盘的服务器时间
    dow = ((t1 // DAY) + 4) % 7; hr = (t1 % DAY) // H; fri = (dow == 5) & (hr > 16)
    ent = np.where(chg & (sig > 0) & (tpo > 0) & ~fri, 1, np.where(chg & (sig < 0) & (tpo < 0) & ~fri, -1, 0)); ent[:30] = 0
    ex = np.where(sig < 0, 1, -1)
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7876_SilverTrendV3", "H1")


# ---------------------------------------------------------------- 8453 SupportResistTrade（M1 → M5）
@njit
def _sr_scan(o, h, l, first, res, sup, trend, P, maxhold):
    n = len(o); nb = len(first); S = []; M = []; Dd = []; E = []; X = []; W = []
    free = 0
    for k in range(560, nb - 1):
        a = first[k]; b = first[k + 1]
        if b <= free or not np.isfinite(P[k - 1]) or not np.isfinite(res[k]): continue
        p = P[k - 1]; t = max(a, free)
        while t < b:
            d = 0; e = 0.0
            for m in range(t, b):
                if trend[k] > 0 and h[m] > res[k]:
                    d = 1; e = max(res[k], o[m]); t = m; break
                if trend[k] < 0 and l[m] < sup[k]:
                    d = -1; e = min(sup[k], o[m]); t = m; break
            if d == 0: break
            sl = sup[k] if d > 0 else res[k]; cap = min(t + maxhold, n); xm = n - 1; xp = o[n - 1]; why = 0
            done = False
            for m in range(t, cap):
                if d > 0 and l[m] <= sl:
                    xm = m; xp = sl if (o[m] > sl or m == t) else o[m]; why = 1; done = True; break
                if d < 0 and h[m] >= sl:
                    xm = m; xp = sl if (o[m] < sl or m == t) else o[m]; why = 1; done = True; break
                if m > t:
                    fav = (h[m] - e) if d > 0 else (e - l[m])
                    lv = 0.0
                    if fav > 60 * p: lv = 30 * p
                    elif fav > 40 * p: lv = 20 * p
                    elif fav > 20 * p: lv = 10 * p
                    if lv > 0:
                        ns = e + d * lv
                        if d > 0 and ns > sl: sl = ns
                        if d < 0 and ns < sl: sl = ns
            if not done and cap < n:
                xm = cap; xp = o[cap]; why = 0
            S.append(t); M.append(xm); Dd.append(d); E.append(e); X.append(xp); W.append(why)
            free = xm + 1; t = free
    return S, M, Dd, E, X, W


def X8453(D, c):
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]
    res = pd.Series(B["h"]).rolling(55).max().shift(1).to_numpy(); sup = pd.Series(B["l"]).rolling(55).min().shift(1).to_numpy()
    em = ema(B["o"], 500); trend = np.where(B["o"] > em, 1, np.where(B["o"] < em, -1, 0)).astype(np.int64)
    S, M, Dd, E, X, W = _sr_scan(D["o"], D["h"], D["l"], B["first"].astype(np.int64), res, sup, trend, P, MAXHOLD_MIN)
    return [rec(D, "mt4_8453_SupportResistTrade", c, "M5", s, m, d, e, x, w) for s, m, d, e, x, w in zip(S, M, Dd, E, X, W)]


# ---------------------------------------------------------------- 919 Jolly Roger (champion)
@njit
def _jr_scan(o, h, l, first, bidx, sig, P, sl_p, tp_p, tr_p, maxhold):
    n = len(o); S = []; M = []; Dd = []; E = []; X = []; W = []
    t = first[20]
    while t < n - 1:
        k = bidx[t]
        if k < 1 or sig[k - 1] == 0 or not np.isfinite(P[k - 1]):
            if k + 1 < len(first): t = first[k + 1]
            else: break
            continue
        d = sig[k - 1]; p = P[k - 1]; e = o[t]
        sl = e - d * sl_p * p; tp = e + d * tp_p * p; tr = tr_p * p
        cap = min(t + maxhold, n); xm = n - 1; xp = o[n - 1]; why = 0; done = False
        for m in range(t, cap):
            if d > 0:
                if l[m] <= sl: xm = m; xp = sl if o[m] > sl else o[m]; why = 1; done = True; break
                if h[m] >= tp: xm = m; xp = tp if o[m] < tp else o[m]; why = 2; done = True; break
                if h[m] > e:
                    ns = max(e, h[m] - tr)
                    if ns > sl: sl = ns
            else:
                if h[m] >= sl: xm = m; xp = sl if o[m] < sl else o[m]; why = 1; done = True; break
                if l[m] <= tp: xm = m; xp = tp if o[m] > tp else o[m]; why = 2; done = True; break
                if l[m] < e:
                    ns = min(e, l[m] + tr)
                    if ns < sl: sl = ns
        if not done and cap < n:
            xm = cap; xp = o[cap]; why = 0
        S.append(t); M.append(xm); Dd.append(d); E.append(e); X.append(xp); W.append(why)
        t = xm + 1
    return S, M, Dd, E, X, W


def X919(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 14)
    sig = np.where(r < 30, 1, np.where(r > 70, -1, 0)).astype(np.int64)
    first = B["first"].astype(np.int64); bidx = (np.searchsorted(first, np.arange(len(D["o"])), side="right") - 1).astype(np.int64)
    S, M, Dd, E, X, W = _jr_scan(D["o"], D["h"], D["l"], first, bidx, sig, P, 50.0, 150.0, 50.0, MAXHOLD_MIN)
    return [rec(D, "mt5_919_JollyRoger", c, "H1", s, m, d, e, x, w) for s, m, d, e, x, w in zip(S, M, Dd, E, X, W)]


# ---------------------------------------------------------------- 7617 RSI trader v0.15
def X7617(D, c):
    B = bars(D, H); C = B["c"]; r = rsi(C, 14)
    r9, r45 = sma(r, 9), sma(r, 45); p9, p45 = sma(C, 9), lwma(C, 45)
    lng = (p9 > p45) & (r9 > r45); sht = (p9 < p45) & (r9 < r45)
    side = ((p9 > p45) & (r9 < r45)) | ((p9 < p45) & (r9 > r45))
    ent = np.where(lng, 1, np.where(sht, -1, 0)); ent[:70] = 0
    return run_book2(D, B, ent, side, side, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7617_RSItrader", "H1")


# ---------------------------------------------------------------- 10247 Contrarian trade MA（周线）
def X10247(D, c):
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]
    Bw = bars(D, WEEK, SRV + 4 * DAY)                       # 服务器时间周日 00:00 开始的周线
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; ma7 = sma(Bw["c"], 7); out = []
    for k in range(8, len(Bw["t"])):
        mon0 = Bw["t"][k] + DAY; mon1 = mon0 + DAY
        Mx = Bw["h"][k - 5:k - 1].max(); Mn = Bw["l"][k - 5:k - 1].min(); C1 = Bw["c"][k - 1]; O0 = Bw["o"][k]
        if Mx < C1: d = 1
        elif Mn > C1: d = -1
        elif ma7[k - 1] > O0: d = 1
        elif ma7[k - 1] < O0: d = -1
        else: continue
        s = np.searchsorted(t, mon0); e1 = np.searchsorted(t, mon1)
        if out: s = max(s, out[-1]["m"] + (0 if out[-1]["why"] == 0 else 1))
        while s < e1 and s < len(t) - 1:
            jh = last_closed(Bh["t"], t[s], H)
            if jh < 15 or not np.isfinite(P[jh]): break
            e = o[s]; sl = e - d * 300 * P[jh]; cap = min(s + 10080, len(o))
            m, px, why = sim(o, h, l, s, cap, d, e, sl, 0.0, 0.0, 0, False)
            out.append(rec(D, "mt4_10247_ContrarianMA", c, "D1", s, m, d, e, px, why))
            s = m if why == 0 else m + 1
    return out


FUNCS = [X8666, X611, X8216, X8311, X8079, X8610, X7259, X7912, X8097, X7876, X8453, X919, X7617, X10247]
