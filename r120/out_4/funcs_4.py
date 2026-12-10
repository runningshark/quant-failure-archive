# -*- coding: utf-8 -*-
"""第 120 轮 第 4 组：25 个 EA 中可测的 20 个。规则见 rules_4.md，分拣见 triage_4.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# ---------------------------------------------------------------- 小工具
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


NOSTOP = lambda j, d, e: (0.0, 0.0, 0.0)


def srv_hour(B):
    return ((B["t"] + SRV) // H) % 24


def last_closed(t_htf, ms_htf, t_now):
    """t_now 时刻（毫秒）已经收盘的最后一根高周期 K 线下标（没有则 −1）。"""
    return np.searchsorted(t_htf + ms_htf, t_now, side="right") - 1


def wpr(B, n):
    hh = pd.Series(B["h"]).rolling(n).max().to_numpy(); ll = pd.Series(B["l"]).rolling(n).min().to_numpy()
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def ac_ind(B):
    md = price(B, 4); ao = sma(md, 5) - sma(md, 34); return ao - sma(ao, 5)


def cci_close(x, n):
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * md)


def book2(D, B, ent, exL, exS, stops, mode, c, ea, tf, cool=0, maxhold=MAXHOLD_MIN, overlap=False):
    """run_book 的变体：多空平仓信号分开给（exL[j] 平多、exS[j] 平空），平仓后 cool 分钟内不开新单。"""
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
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why)); free_at = (m if why == 0 else m + 1) + cool
    return out


def walk(D, B, k0, d, e, sl, tp, upd, s=None, skip=False, maxhold=MAXHOLD_MIN):
    """从第 k0 根 K 线里的第 s 分钟（默认开盘）持有一笔单，逐根管理：
    每根 K 线内用 sim 查止损止盈；第 k 根收盘时调用 upd(k, sl) → (是否平仓, 新止损)，平仓在下一根开盘。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    if s is None: s = first[k0]
    cap_all = min(s + maxhold, n); k = k0; cur = s
    while True:
        end = min(first[k + 1] if k + 1 < nb else n, cap_all)
        m, px, why = sim(o, h, l, cur, end, d, e, sl, tp, 0.0, 0, skip and cur == s)
        if why != 0: return m, px, why
        if end >= cap_all: return m, px, 0
        ex, sl = upd(k, sl)
        if ex: return end, o[end], 0
        k += 1; cur = end


# ---------------------------------------------------------------- 7653 简单 FX
def X7653(D, c):
    B = bars(D, H); md = price(B, 4); f, s = sma(md, 50), sma(md, 200)
    bull = (f > s) & (sh(f) > sh(s)); bear = (f < s) & (sh(f) < sh(s))
    st = np.where(bull, 1, np.where(bear, -1, 0)); ent = np.zeros(len(st), int); last = 0
    for j in range(len(st)):
        if st[j] == 0: continue
        if last == 0: last = st[j]; continue
        if st[j] != last: ent[j] = st[j]; last = st[j]
    ex = np.where(st == -1, 1, np.where(st == 1, -1, 0))
    return run_book(D, B, ent, ex, NOSTOP, 0, c, "mt4_7653_SimpleFX", "H1")


# ---------------------------------------------------------------- 8207 The MasterMind
def X8207(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    hc = pd.Series(C).rolling(100).max(); lc = pd.Series(C).rolling(100).min()
    main = (100 * (pd.Series(C) - lc).rolling(3).sum() / (hc - lc).rolling(3).sum().replace(0, np.nan)).to_numpy()
    sig = smma(main, 3); w = wpr(B, 100)
    buy = (sig < 3) & (w < -99.9); sell = (sig > 97) & (w > -0.1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 2000, 0, 0), 0, c, "mt4_8207_MasterMind", "H1")


# ---------------------------------------------------------------- 8004 TREND_alexcud v_2
def _ma_votes(B):
    up = 0; dn = 0
    for n in (5, 8, 13, 21, 34):
        m = sma(B["c"], n); up = up + (m > sh(m)); dn = dn + (m < sh(m))
    return up.astype(float), dn.astype(float)


def _ac_votes(B):
    a0 = ac_ind(B); a1, a2, a3 = sh(a0), sh(a0, 2), sh(a0, 3)
    cu = ((a1 > a2) & (a2 > a3) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 > a2) & (a0 > 0))
    cd = ((a1 < a2) & (a2 < a3) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 < a2) & (a0 < 0))
    rs = ((((a1 < a2) | (a2 < a3)) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 < a2) & (a0 > 0))) | \
         ((((a1 > a2) | (a2 > a3)) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 > a2) & (a0 < 0)))
    u = np.where(cu, 3.0, 0.0); d = np.where(cu, 0.0, 0.0)
    u = np.where(cd, 0.0, u); d = np.where(cd, 3.0, d)
    u = np.where(rs, 0.0, u); d = np.where(rs, 0.0, d)
    return u, d


def X8004(D, c):
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; B2 = bars(D, H); B3 = bars(D, 4 * H)
    tc = B["t"] + 15 * MIN                                   # 每根 M15 收盘时刻
    u1, d1 = _ma_votes(B); a1u, a1d = _ac_votes(B); u1 = u1 + a1u; d1 = d1 + a1d
    u2h, d2h = _ma_votes(B2); i2 = last_closed(B2["t"], H, tc); ok2 = i2 >= 0
    u2 = np.where(ok2, u2h[np.clip(i2, 0, None)], 0.0); d2 = np.where(ok2, d2h[np.clip(i2, 0, None)], 0.0)
    u3h, d3h = _ma_votes(B3); a3u, a3d = _ac_votes(B3); u3h = u3h + a3u; d3h = d3h + a3d
    i3 = last_closed(B3["t"], 4 * H, tc); ok3 = i3 >= 0
    u3 = np.where(ok3, u3h[np.clip(i3, 0, None)], 0.0); d3 = np.where(ok3, d3h[np.clip(i3, 0, None)], 0.0)
    buy = (u1 * 12.5 > 50) & (u2 * 12.5 > 50) & (u3 * 12.5 > 50)
    sell = (d1 * 12.5 > 50) & (d2 * 12.5 > 50) & (d3 * 12.5 > 50)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 10, 0), 0, c, "mt4_8004_TREND_alexcud", "M15")


# ---------------------------------------------------------------- 8465 Bill Williams 第一维度（分形突破 + 鳄鱼线）
def X8465(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    md = price(B, 4); jaw = sh(sma(md, 13), 8); teeth = sh(sma(md, 8), 5); lips = sh(sma(md, 5), 3); lipsl = sh(lips)
    s5 = sma(C, 5); s5l = sh(s5)
    O1 = np.r_[O[1:], np.nan]                                   # 下一根开盘价（第 j+1 根第一笔的 Low[0]）
    fup = (sh(Hh, 2) > np.maximum(sh(Hh, 3), sh(Hh, 4))) & (sh(Hh, 2) > np.maximum(sh(Hh), Hh)) & (C > teeth)
    fdn = (sh(L, 2) < np.minimum(sh(L, 3), sh(L, 4))) & (sh(L, 2) < L) & (sh(L, 2) < O1) & (C < teeth)   # 源码卖出分形右侧只比第 0、1 根
    out = []; opb = ops = 0.0; oldb = olds = 0.0; pos = 0; e = sl = tp = 0.0; s_in = 0
    for j in range(30, nb - 1):
        if not np.isfinite(P[j]) or not np.isfinite(jaw[j]): continue
        p = P[j]; s = first[j + 1]; end = first[j + 2] if j + 2 < nb else n
        if fup[j]: opb = Hh[j - 2] + p
        if fdn[j]: ops = L[j - 2] - p
        sigb = C[j] > opb and opb != oldb and opb > 0 and abs(opb - lips[j]) < 1000 * p and C[j] > teeth[j]
        sigs = C[j] < ops and ops != olds and abs(ops - lips[j]) < 1000 * p and C[j] < teeth[j]
        # ---- 持仓管理（第 j+1 根开盘）
        if pos != 0:
            close = False
            if pos > 0 and (C[j] <= jaw[j] or sigs): close = True
            if pos < 0 and (C[j] >= jaw[j] or sigb): close = True
            if s - s_in >= MAXHOLD_MIN: close = True
            if close:
                out.append(rec(D, "mt4_8465_BW_Fractal", c, "H1", s_in, s, pos, e, o[s], 0)); pos = 0
            elif (o[s] - e) * pos > 0:                           # 浮盈时按鳄鱼线移动止损
                if pos > 0:
                    if lips[j] - lipsl[j] > s5[j] - s5l[j]:
                        if sl < lips[j] < o[s]: sl = lips[j]
                    elif (sl < teeth[j] or lips[j] > teeth[j]) and teeth[j] < o[s]: sl = teeth[j]
                else:
                    if lipsl[j] - lips[j] < s5l[j] - s5[j]:
                        if sl > lips[j] > o[s]: sl = lips[j]
                    elif (sl > teeth[j] or lips[j] < teeth[j]) and teeth[j] > o[s]: sl = teeth[j]
        # ---- 开仓（同一根开盘：止损/平仓先做，然后开新单）
        if pos == 0:
            d = 1 if sigb else (-1 if sigs else 0)
            if d != 0 and not ((d > 0 and C[j] <= jaw[j]) or (d < 0 and C[j] >= jaw[j])):   # 进场当根就会被下颚线平掉的不开
                if d > 0: oldb = opb
                else: olds = ops
                pos = d; e = o[s]; s_in = s; sl = e - d * 50 * p; tp = e + d * 50 * p
            elif d > 0: oldb = opb
            elif d < 0: olds = ops
        # ---- 第 j+1 根里逐分钟查止损止盈
        if pos != 0:
            m, px, why = sim(o, h, l, s, end, pos, e, sl, tp, 0.0, 0, False)
            if why != 0:
                out.append(rec(D, "mt4_8465_BW_Fractal", c, "H1", s_in, m, pos, e, px, why)); pos = 0
    return out


# ---------------------------------------------------------------- 13960 Expert_RSI_Stochastic_MA
def X13960(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; o = D["o"]; first = B["first"]; nb = len(first)
    ma_ = sma(C, 150); r = rsi(C, 3); km, ks = stoch(B, 6, 3, 3)
    buy = (C > ma_) & (r < 20) & (km < 30) & (ks < 30); sell = (C < ma_) & (r > 80) & (km > 70) & (ks > 70)
    out = []
    for d, sig in ((1, buy), (-1, sell)):
        free = 0
        for j in np.flatnonzero(sig):
            if j + 1 >= nb or j < 160 or not np.isfinite(P[j]): continue
            s = first[j + 1]
            if s < free: continue
            e = o[s]; p = P[j]
            def upd(k, sl, e=e, p=p, d=d):
                if (e - C[k]) * d > 0:                               # 浮亏
                    if (e - C[k]) * d >= 30 * p and ((km[k] > 30) if d > 0 else (km[k] < 70)): return True, sl
                    return False, sl
                if (km[k] > 70) if d > 0 else (km[k] < 30):         # 浮盈且随机指标到对侧：止损跟到 收盘 −30 点
                    ns = C[k] - d * 30 * p
                    if sl == 0 or (ns - sl) * d > 0: sl = ns
                return False, sl
            m, px, why = walk(D, B, j + 1, d, e, 0.0, 0.0, upd)
            out.append(rec(D, "mt4_13960_RSI_Stoch_MA", c, "H1", s, m, d, e, px, why)); free = m + 1 if why else m
    return out


# ---------------------------------------------------------------- 18936 简单的均线EA
def X18936(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    m1, m2, m3, m4 = ema(C, 10), ema(C, 20), ema(C, 50), ema(C, 60)
    buy = (m3 > m4) & (m1 > m2) & (sh(m1) < sh(m2)); sell = (m3 < m4) & (m1 < m2) & (sh(m1) > sh(m2))
    z = np.zeros(len(C), int); out = []
    out += run_book(D, B, np.where(buy, 1, 0), z, stopsP(P, 10, 30, 0), 0, c, "mt4_18936_MAcross", "H1")
    out += run_book(D, B, np.where(sell, -1, 0), z, stopsP(P, 10, 30, 0), 0, c, "mt4_18936_MAcross", "H1")
    return out


# ---------------------------------------------------------------- 8247 gazonkos
def X8247(D, c, delta=40):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; o, h, l = D["o"], D["h"], D["l"]
    first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for k in range(20, nb):
        p = P[k - 1]
        if not np.isfinite(p): continue
        dlt = C[k - 2] - C[k - 3]
        d = 1 if dlt > delta * p else (-1 if -dlt > delta * p else 0)
        if d == 0: continue
        end = first[k + 1] if k + 1 < nb else n; s0 = max(first[k], free_at)
        if s0 >= end: continue
        if d > 0:
            ref = np.maximum.accumulate(np.r_[o[s0], h[s0:end - 1]]); lev = ref - 16 * p; hit = np.flatnonzero(l[s0:end] < lev)
        else:
            ref = np.minimum.accumulate(np.r_[o[s0], l[s0:end - 1]]); lev = ref + 16 * p; hit = np.flatnonzero(h[s0:end] > lev)
        if not len(hit): continue
        i = hit[0]; m0 = s0 + i; e = min(o[m0], lev[i]) if d > 0 else max(o[m0], lev[i])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, e - d * 40 * p, e + d * 16 * p, 0.0, 0, True)
        out.append(rec(D, "mt4_8247_gazonkos", c, "H1", m0, m, d, e, px, why))
        free_at = max(m + 1, end)                                  # 同一小时只做一笔
    return out


# ---------------------------------------------------------------- 8783 ytg_2MA_4Level
def X8783(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4); f, s = smma(md, 14), smma(md, 180)
    up = np.zeros(len(f), bool); dn = np.zeros(len(f), bool)
    for k in (0.0, 50.0, 25.0, -50.0, -25.0):
        L = k * P
        up |= (sh(f) <= sh(s) + L) & (f > s + L)
        dn |= (sh(f) >= sh(s) + L) & (f < s + L)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:200] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 100, 13, 0), 0, c, "mt4_8783_ytg_2MA_4Level", "H1")


# ---------------------------------------------------------------- 8060 gpfTCPivotStop
def X8060(D, c):
    B = bars(D, H); C = B["c"]; hr = srv_hour(B); Bd = bars(D, DAY, SRV)
    dk = np.searchsorted(Bd["t"], B["t"], side="right") - 1; nb = len(C)
    R1, S1, R2, S2, R3, S3 = (np.full(nb, np.nan) for _ in range(6)); ent = np.zeros(nb, int)
    for j in range(1, nb):
        if hr[j] != 0 or hr[j - 1] != 23 or dk[j] < 1 or dk[j - 1] != dk[j] - 1: continue
        k = dk[j] - 1; hL, lL, cl = Bd["h"][k], Bd["l"][k], C[j - 1]
        pp = (hL + lL + cl) / 3; r1 = 2 * pp - lL; s1 = 2 * pp - hL
        R1[j], S1[j] = r1, s1; R2[j], S2[j] = pp + (r1 - s1), pp - (r1 - s1)
        R3[j], S3[j] = hL + 2 * (pp - lL), lL - 2 * (hL - pp)
        if C[j] < pp and C[j - 1] >= pp: ent[j] = -1
        elif C[j] > pp and C[j - 1] <= pp: ent[j] = 1
    def st(j, d, e):
        if d < 0:
            for sl, tp in ((R1[j], S1[j]), (R2[j], S3[j])):
                if sl > e and tp < e: return sl, tp, 0.0
        else:
            for sl, tp in ((S1[j], R1[j]), (S2[j], R3[j])):
                if sl < e and tp > e: return sl, tp, 0.0
        return np.nan, np.nan, np.nan
    return run_book(D, B, ent, np.zeros(nb, int), st, 0, c, "mt4_8060_gpfTCPivotStop", "H1")


# ---------------------------------------------------------------- 8700 AIS1
@njit(cache=False)
def _sim_vtrail(o, h, l, s, cap, d, e, sl, tp, trail, skip):
    """移动距离每分钟可变的移动止损：浮盈时止损跟到 价格 − trail[m]（只往有利方向动）。"""
    for m in range(s, cap):
        first = skip and m == s
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl or first else o[m]), 1
            if (not first) and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if h[m] > e and h[m] < tp and h[m] - trail[m] > sl: sl = h[m] - trail[m]
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl or first else o[m]), 1
            if (not first) and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if l[m] < e and l[m] > tp and l[m] + trail[m] < sl: sl = l[m] + trail[m]
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X8700(D, c):
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); Bd = bars(D, DAY, SRV); B4 = bars(D, 4 * H)
    r4 = B4["h"] - B4["l"]; k4 = np.repeat(np.arange(len(B4["first"])), np.diff(np.r_[B4["first"], n]))
    trail = np.where(k4 >= 1, 5 * r4[np.clip(k4 - 1, 0, None)], 1e18).astype(float)
    fd = Bd["first"]; nd = len(fd); out = []; free_at = 0
    for k in range(1, nd):
        H1, L1, C1 = Bd["h"][k - 1], Bd["l"][k - 1], Bd["c"][k - 1]; mid = (H1 + L1) / 2; R = H1 - L1
        if R <= 0 or C1 == mid: continue
        d = 1 if C1 > mid else -1; lev = H1 if d > 0 else L1
        end = fd[k + 1] if k + 1 < nd else n; cur = max(fd[k], free_at)
        while cur < end:
            hit = np.flatnonzero(h[cur:end] > lev) if d > 0 else np.flatnonzero(l[cur:end] < lev)
            if not len(hit): break
            m0 = cur + hit[0]; e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
            sl = L1 if d > 0 else H1; tp = e + d * 0.8 * R
            m, px, why = _sim_vtrail(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, trail, True)
            out.append(rec(D, "mt4_8700_AIS1", c, "D1", m0, m, d, e, px, why))
            free_at = m + 1; cur = free_at
    return out


# ---------------------------------------------------------------- 9532 TDSGlobal
def X9532(D, c):
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); Bd = bars(D, DAY, SRV); Bh = bars(D, H); Ph = atr(Bh, 14) / PTS["H1"]
    mm, _ = macd(Bd["c"], 12, 26, 9); w = wpr(Bd, 24); Hd, Ld = Bd["h"], Bd["l"]
    fd = Bd["first"]; nd = len(fd); out = []; free_at = 0; pend = None
    for k in range(30, nd):
        s0 = fd[k]; s1 = fd[k + 1] if k + 1 < nd else n
        if s0 < free_at: continue
        jh = np.searchsorted(Bh["t"], D["t"][s0], side="right") - 2
        if jh < 0 or not np.isfinite(Ph[jh]) or not np.isfinite(mm[k - 2]): continue
        p = Ph[jh]; dr = np.sign(mm[k - 1] - mm[k - 2])
        if pend is None:
            if dr == 1 and w[k - 1] < -25: pend = [1, max(Hd[k - 1] + p, o[s0] + 16 * p), Ld[k - 1] - p]
            elif dr == -1 and w[k - 1] > -75: pend = [-1, min(Ld[k - 1] - p, o[s0] - 16 * p), Hd[k - 1] + p]
            else: continue
        else:
            if pend[0] == 1 and dr == -1: pend = None; continue
            if pend[0] == -1 and dr == 1: pend = None; continue
            if pend[0] == 1 and Hd[k - 1] < Hd[k - 2]:
                pend = [1, Hd[k - 1] + p if Hd[k - 1] > o[s0] + 16 * p else o[s0] + 16 * p, Ld[k - 1] - p]
            elif pend[0] == -1 and Ld[k - 1] > Ld[k - 2]:
                pend = [-1, Ld[k - 1] - p if Ld[k - 1] < o[s0] - 16 * p else o[s0] - 16 * p, Hd[k - 1] + p]
        d, px0, sl = pend
        hit = np.flatnonzero(h[s0:s1] >= px0) if d > 0 else np.flatnonzero(l[s0:s1] <= px0)
        if not len(hit): continue
        m0 = s0 + hit[0]; e = max(px0, o[m0]) if d > 0 else min(px0, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, 0.0, 10 * p, 1, True)
        out.append(rec(D, "mt4_9532_TDSGlobal", c, "D1", m0, m, d, e, px, why))
        pend = None; free_at = m + 1
    return out


# ---------------------------------------------------------------- 9643 MARE5.1（M1 → M5）
def X9643(D, c):
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; C, O = B["c"], B["o"]; f, s = sma(C, 13), sma(C, 55)
    hrn = np.r_[srv_hour(B)[1:], -1]; okh = (hrn >= 8) & (hrn <= 14)
    f0, s0, f2, s2, f5, s5 = sh(f), sh(s), sh(f, 3), sh(s, 3), sh(f, 6), sh(s, 6)
    sell = okh & (s0 - f0 >= P) & (f2 - s2 >= P) & (f5 - s5 >= P) & (C < O)
    buy = okh & (f0 - s0 >= P) & (s2 - f2 >= P) & (s5 - f5 >= P) & (C > O)
    z = np.zeros(len(C), int)
    longs = run_book(D, B, np.where(buy, 1, 0), z, stopsP(P, 80, 110, 0), 0, c, "mt4_9643_MARE51", "M5", overlap=True)
    busy = sorted((r["s"], r["m"]) for r in longs); bs = np.array([x[0] for x in busy] or [0]); bm = np.array([x[1] for x in busy] or [-1])
    bm_run = np.maximum.accumulate(bm)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = list(longs); free_at = 0
    for j in np.flatnonzero(sell):
        if j + 1 >= nb or not np.isfinite(P[j]): continue
        st = first[j + 1]
        if st < free_at: continue
        i = np.searchsorted(bs, st, side="right") - 1                # 有多单持仓时不开空（源码 OrdersTotal()<1 只管卖单）
        if i >= 0 and bm_run[i] >= st and len(busy): continue
        e = o[st]; p = P[j]
        m, px, why = sim(o, h, l, st, min(st + MAXHOLD_MIN, len(o)), -1, e, e + 80 * p, e - 110 * p, 0.0, 0, False)
        out.append(rec(D, "mt4_9643_MARE51", c, "M5", st, m, -1, e, px, why)); free_at = m + 1 if why else m
    return out


# ---------------------------------------------------------------- 214 20/200 pips (MT5)
def X214(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]; hrn = np.r_[srv_hour(B)[1:], -1]
    o7, o2 = sh(O, 6), sh(O, 1)                                   # 当前第 j+1 根：Open[7]=O[j−6]，Open[2]=O[j−1]
    sell = (hrn == 18) & (o7 > o2 + 7 * P); buy = (hrn == 18) & (o7 + 7 * P < o2)
    ent = np.where(sell, -1, np.where(buy, 1, 0))
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 200, 20, 0), 0, c, "mt5_214_20_200pips", "H1")


# ---------------------------------------------------------------- 8088 ADX & MA
def X8088(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; m = smma(price(B, 4), 21); ax, _, _ = adx(B, 14)
    buy = (C > m) & (sh(C) < m) & (ax > 16); sell = (C < m) & (sh(C) > m) & (ax > 16)
    ex = np.where(C < m, 1, np.where(C > m, -1, 0)); out = []
    out += run_book(D, B, np.where(buy, 1, 0), ex, stopsP(P, 30, 1300, 270), 1, c, "mt4_8088_ADX_MA", "H1", overlap=True)
    out += run_book(D, B, np.where(sell, -1, 0), ex, stopsP(P, 50, 160, 20), 1, c, "mt4_8088_ADX_MA", "H1", overlap=True)
    return out


# ---------------------------------------------------------------- 7873 Eugene
@njit(cache=False)
def _put(res, i, a, b, c, d, e):
    res[i, 0] = a; res[i, 1] = b; res[i, 2] = c; res[i, 3] = d; res[i, 4] = e


@njit(cache=False)
def _eugene(o, h, l, first, H1, L1, H2, zb, zs, BB, WI, BI, WB, hr, maxhold):
    n = len(o); nb = len(first); res = np.zeros((nb * 2 + 10, 5)); nr = 0
    pos = 0; e = 0.0; s_in = 0
    for k in range(3, nb):
        st = first[k]; en = first[k + 1] if k + 1 < nb else n
        cb = 0; cs = 0; H0 = -1e300; L0 = 1e300
        for m in range(st, en):
            H0 = max(H0, h[m]); L0 = min(L0, l[m]); a = m + 1
            if a >= n: break
            if pos != 0 and a - s_in >= maxhold:
                _put(res, nr, s_in, a, pos, e, o[a]); nr += 1; pos = 0
            if cb + cs == 2: continue
            cfb = (L0 <= zb[k] or hr[k] >= 8) and BB[k] == 0 and WI[k] == 0
            cfs = (H0 >= zs[k] or hr[k] >= 8) and WB[k] == 0 and BI[k] == 0
            bs = H0 > H1[k]; ss = L0 < L1[k]
            bok = bs and cfb and L0 > L1[k] and L1[k] < H2[k]
            sok = ss and cfs and H0 < H1[k]
            if bok and pos == 0 and cb == 0:
                pos = 1; e = o[a]; s_in = a; cb += 1
            if sok and pos == 1 and s_in != a:
                _put(res, nr, s_in, a, 1, e, o[a]); nr += 1; pos = 0
            if sok and pos == 0 and cs == 0:
                pos = -1; e = o[a]; s_in = a; cs += 1
            if bok and pos == -1 and s_in != a:
                _put(res, nr, s_in, a, -1, e, o[a]); nr += 1; pos = 0
            if nr >= len(res) - 2: break
    return res[:nr]


def X7873(D, c):
    B = bars(D, H); O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    H1, L1, O1, C1, H2, L2, O2, C2 = sh(Hh), sh(L), sh(O), sh(C), sh(Hh, 2), sh(L, 2), sh(O, 2), sh(C, 2)
    ins = (H1 <= H2) & (L1 >= L2); BI = ins & (C1 <= O1); WI = ins & (C1 > O1); WB = WI & (C2 > O2); BB = BI & (C2 < O2)
    zb = np.where(O1 < C1, C1 - (C1 - O1) / 3, C1 - (C1 - L1) / 3); zs = np.where(O1 > C1, C1 + (O1 - C1) / 3, C1 + (H1 - C1) / 3)
    f = lambda x: np.nan_to_num(x.astype(float), nan=np.nan)
    r = _eugene(D["o"], D["h"], D["l"], B["first"].astype(np.int64), f(H1), f(L1), f(H2), f(zb), f(zs),
                BB.astype(np.int64), WI.astype(np.int64), BI.astype(np.int64), WB.astype(np.int64), srv_hour(B).astype(np.int64), MAXHOLD_MIN)
    return [rec(D, "mt4_7873_Eugene", c, "H1", int(s), int(m), int(d), e, px, 0) for s, m, d, e, px in r]


# ---------------------------------------------------------------- 8249 MACD 趋势继续形态
def X8249(D, c):
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; mm = ema(B["c"], 13) - ema(B["c"], 5)   # 源码 iMACD(fast=13, slow=5)
    nb = len(mm); ent = np.zeros(nb, int); st1 = S1 = oks = st = S = okb = 0
    for j in range(30, nb):
        if not np.isfinite(P[j]): continue
        cur, last, l3 = mm[j], mm[j - 1], mm[j - 2]; a, b = 15 * P[j], 5 * P[j]
        if cur < -a and st1 == 0: st1 = 1
        if cur > -b and st1 == 1: st1 = 0; S1 = 1
        if S1 == 1 and cur < last and last > l3 and cur < -b and last > -b: oks = 1; S1 = 0
        if cur > 0: st1 = 0; oks = 0; S1 = 0
        if oks == 1: ent[j] = -1; oks = 0; st1 = 0; S1 = 0
        if cur > a and st == 0: st = 1
        if cur < 0: st = 0; okb = 0; S = 0
        if cur < b and st == 1: st = 0; S = 1
        if S == 1 and cur > last and last < l3 and cur > b and last < b: okb = 1; S = 0
        if okb == 1: ent[j] = 1; okb = 0
    return run_book(D, B, ent, np.zeros(nb, int), stopsP(P, 100, 300, 0), 0, c, "mt4_8249_MacdPattern", "H4", overlap=True)


# ---------------------------------------------------------------- 2154 MACD Sample (MT5)
def X2154(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; mm, sg = macd(C, 12, 26, 9); em = ema(C, 26)
    xu = (mm > sg) & (sh(mm) < sh(sg)); xd = (mm < sg) & (sh(mm) > sh(sg))
    lo = (mm < 0) & xu & (np.abs(mm) > 3 * P) & (em > sh(em)); so = (mm > 0) & xd & (mm > 3 * P) & (em < sh(em))
    lc = (mm > 0) & xd & (mm > 2 * P); sc = (mm < 0) & xu & (np.abs(mm) > 2 * P)
    ent = np.where(lo, 1, np.where(so, -1, 0)); ent[:60] = 0
    return book2(D, B, ent, lc, sc, stopsP(P, 0, 50, 30), 1, c, "mt5_2154_MACD_Sample", "H1")


# ---------------------------------------------------------------- 7669 DoubleMA Crossover（突破挂单）
def X7669(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; df = sma(C, 2) - sma(C, 5); hr = srv_hour(B)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); ea = "mt4_7669_DoubleMA_Breakout"
    out = []; pos = 0; pend = 0; ppx = psl = 0.0; e = sl = 0.0; s_in = 0
    for j in range(10, nb - 1):
        if not np.isfinite(P[j]) or not np.isfinite(df[j]): continue
        p = P[j]; k = j + 1; s = first[k]; end = first[k + 1] if k + 1 < nb else n
        sig = 1 if df[j] > 0 else (-1 if df[j] < 0 else 0); hok = 11 <= hr[k] <= 16
        if pos != 0 and (pos * df[j] < 0 or s - s_in >= MAXHOLD_MIN):
            out.append(rec(D, ea, c, "H1", s_in, s, pos, e, o[s], 0)); pos = 0
        if pend != 0 and pend * df[j] < 0: pend = 0
        cur = s
        while cur < end:
            if pos == 0 and pend == 0 and hok and sig != 0:
                pend = sig; ppx = o[cur] + sig * 45 * p; psl = ppx - sig * 250 * p
            if pend != 0 and pos == 0:
                hit = np.flatnonzero(h[cur:end] >= ppx) if pend > 0 else np.flatnonzero(l[cur:end] <= ppx)
                if not len(hit): break
                m0 = cur + hit[0]; pos = pend; pend = 0; s_in = m0
                e = max(ppx, o[m0]) if pos > 0 else min(ppx, o[m0]); sl = psl; skip = True; cur = m0
            elif pos == 0:
                break
            else:
                skip = False
            m, px, why = sim(o, h, l, cur, end, pos, e, sl, 0.0, 0.0, 0, skip)
            if why == 0: break
            out.append(rec(D, ea, c, "H1", s_in, m, pos, e, px, why)); pos = 0; cur = m + 1
    return out


# ---------------------------------------------------------------- 7948 在通道中交易 TradeChannel
def X7948(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, L, C = B["h"], B["l"], B["c"]
    res = pd.Series(Hh).rolling(20).max().to_numpy(); sup = pd.Series(L).rolling(20).min().to_numpy()
    resp, supp = sh(res), sh(sup); piv = (res + sup + C) / 3; a4 = atr(B, 4)
    cb = (Hh >= res) & (res == resp); cs = (L <= sup) & (sup == supp)
    o_sell = cb | ((C < res) & (res == resp) & (C > piv)); o_buy = cs | ((C > sup) & (sup == supp) & (C < piv))
    ent = np.where(o_sell, -1, np.where(o_buy, 1, 0)); ent[:25] = 0
    def st(j, d, e):
        return (res[j] + a4[j]) if d < 0 else (sup[j] - a4[j]), 0.0, 30 * P[j]
    return book2(D, B, ent, cb, cs, st, 1, c, "mt4_7948_TradeChannel", "H1", cool=1)


# ---------------------------------------------------------------- 7606 Steve Cartwright Camel CCI MACD
def X7606(D, c):
    B = bars(D, H); C = B["c"]; eh, el = ema(B["h"], 34), ema(B["l"], 34); mm, sg = macd(C, 12, 26, 9); cc = cci_close(C, 20)
    buy = (cc > 100) & (mm > 0) & (mm > sg) & (C > eh); sell = (cc < -100) & (mm < 0) & (mm < sg) & (C < el)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    return book2(D, B, ent, (mm < sg) | (cc < 100), mm > sg, NOSTOP, 0, c, "mt4_7606_Camel_CCI_MACD", "H1", cool=60)


FUNCS = [X7653, X8207, X8004, X8465, X13960, X18936, X8247, X8783, X8060, X8700, X9532, X9643, X214, X8088,
         X7873, X8249, X2154, X7669, X7948, X7606]
