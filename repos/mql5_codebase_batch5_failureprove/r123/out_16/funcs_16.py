# -*- coding: utf-8 -*-
"""第一百二十三轮 第 16 批：list_16.json 里能翻成规则的 EA。规则见 rules_16.md，全部 25 个的去留见 triage_16.json。"""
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


def adx_ema(B, n):
    """MT4/MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)（不是 Wilder）。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    up = np.maximum(up, 0); dn = np.maximum(dn, 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


def minute_bar(D, B):
    """每分钟属于第几根 K 线。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), side="right") - 1


def run_book2(D, B, ent, exL, exS, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """同 eng.run_book，但多单、空单的平仓信号分开给（exL[j]/exS[j] 为真：第 j 根收盘出信号，下一根开盘平），可以同一根两边都平。"""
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
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


@njit(cache=False)
def simbar(o, h, l, s, cap, d, e, sl, tp, bidx, exb, minprof, trig, dist, step):
    """1 分钟逐笔，止损止盈照常；只在每根 K 线开盘那一分钟（bidx[m]=k≥0）做两件事：
    exb[k] 为真且浮盈 > minprof → 按开盘价平（原因 0）；浮盈 > trig → 止损移到 开盘价 ∓ dist（比原止损好超过 step 才移）。"""
    for m in range(s, cap):
        k = bidx[m]
        if k >= 0 and m > s:
            pr = d * (o[m] - e)
            if exb[k] and pr > minprof: return m, o[m], 0
            if dist > 0 and pr > trig:
                ns = o[m] - d * dist
                if d > 0:
                    if sl <= 0 or ns > sl + step: sl = ns
                else:
                    if sl <= 0 or ns < sl - step: sl = ns
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def book_bar(D, B, ent, exL, exS, stops, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, reent_same=True):
    """入场同 run_book（第 j 根收盘信号，j+1 开盘进）；出场用 simbar：
    exL[j]/exS[j] 为真 → 第 j+1 根开盘检查平仓；stops(j,d,e) → (止损价, 止盈价, minprof, trig, dist, step)。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    bidx = np.full(len(o), -1, np.int64); bidx[first] = np.arange(nb)
    exbL = np.r_[False, np.asarray(exL, bool)[:-1]]; exbS = np.r_[False, np.asarray(exS, bool)[:-1]]
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); cap = min(s + maxhold, len(o))
        sl, tp, mp, tg, ds, st = stops(j, d, o[s])
        if not all(np.isfinite(v) for v in (sl, tp, tg, ds, st)): continue
        m, px, why = simbar(o, h, l, s, cap, d, o[s], sl, tp, bidx, exbL if d > 0 else exbS, mp, tg, ds, st)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


def recs(D, ea, c, tf, R):
    S, M, Dd, E, X, W = R
    return [rec(D, ea, c, tf, int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


# ---------------- 各 EA ----------------
@njit(cache=False)
def _eugene(o, h, l, hr, first, BO, BH, BL, BC, maxhold):
    n = len(o); nb = len(first); N = 4 * nb + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    pos = 0; s0 = 0; e = 0.0
    for k in range(3, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        o1, h1, l1, c1 = BO[k - 1], BH[k - 1], BL[k - 1], BC[k - 1]
        o2, h2, l2, c2 = BO[k - 2], BH[k - 2], BL[k - 2], BC[k - 2]
        ins = (h1 <= h2) and (l1 >= l2)
        blk_ins = ins and c1 <= o1; wht_ins = ins and c1 > o1
        wht_bird = wht_ins and c2 > o2; blk_bird = blk_ins and c2 < o2
        if o1 < c1: zb = c1 - (c1 - o1) / 3
        else: zb = c1 - (c1 - l1) / 3
        if o1 > c1: zs = c1 + (o1 - c1) / 3
        else: zs = c1 + (h1 - c1) / 3
        hi = -1e300; lo = 1e300; did_b = False; did_s = False
        for m in range(a, b):
            if h[m] > hi: hi = h[m]
            if l[m] < lo: lo = l[m]
            if m + 1 >= n: break
            cb = (lo <= zb or hr[m] >= 8) and (not blk_bird) and (not wht_ins)
            cs = (hi >= zs or hr[m] >= 8) and (not wht_bird) and (not blk_ins)
            bsig = hi > h1; ssig = lo < l1
            obuy = bsig and cb and lo > l1 and l1 < h2
            osell = ssig and cs and hi < h1 and h1 > l2
            cbuy = ssig and cs and hi < h1
            csell = bsig and cb and lo > l1
            if pos != 0 and ((pos > 0 and cbuy) or (pos < 0 and csell) or (m + 1 - s0 >= maxhold)):
                S[cnt] = s0; M[cnt] = m + 1; Dd[cnt] = pos; E[cnt] = e; X[cnt] = o[m + 1]; W[cnt] = 0; cnt += 1; pos = 0
            if pos == 0:
                if obuy and (not osell) and (not cbuy) and (not did_b):
                    pos = 1; s0 = m + 1; e = o[m + 1]; did_b = True
                elif osell and (not obuy) and (not csell) and (not did_s):
                    pos = -1; s0 = m + 1; e = o[m + 1]; did_s = True
    if pos != 0:
        S[cnt] = s0; M[cnt] = n - 1; Dd[cnt] = pos; E[cnt] = e; X[cnt] = o[n - 1]; W[cnt] = 0; cnt += 1
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X1136(D, c):
    """Eugene（MT5，H1）：上一根内包线形态 + 当前根突破上一根高点/低点，逐分钟判断，下一分钟开盘进出。"""
    B = bars(D, H); hr = srv_hour(D["t"]).astype(np.int64)
    R = _eugene(D["o"], D["h"], D["l"], hr, B["first"], B["o"], B["h"], B["l"], B["c"], MAXHOLD_MIN)
    return recs(D, "mt5_1136_Eugene", c, "H1", R)


def X22933(D, c):
    """Bruno（MT5，H1）：四个子信号（DI、EMA8/21+Stoch、MACD、EMA+SAR）任一看多且没有看空 → 平空、新开一张多单（每根都可加开）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    _, pdi, mdi = adx_ema(B, 13); e8, e21 = ema(cl, 8), ema(cl, 21)
    sm = stoch_main(B["h"], B["l"], cl, 21, 3); ss = ema(np.nan_to_num(sm, nan=50.0), 3)
    mm, ms = macd(cl, 13, 34, 8); sar = psar(B["h"], B["l"], 0.055, 0.21); sar1 = sh(sar)
    nb_ = np.zeros(len(cl), int); ns_ = np.zeros(len(cl), int)
    b1 = (pdi > mdi) & (pdi > 20); s1 = ~b1 & (pdi < mdi) & (pdi < 40)
    b2 = (e8 > e21) & (sm > ss) & (sm < 80); s2 = ~b2 & (e8 < e21) & (sm < ss) & (sm > 20)
    b3 = (mm > 0) & (mm > ms); s3 = ~b3 & (mm < 0) & (mm < ms)
    b4 = (e8 > e21) & (sar > sar1); s4 = ~b4 & (e8 < e21) & (sar < sar1)
    for x in (b1, b2, b3, b4): nb_ += x
    for x in (s1, s2, s3, s4): ns_ += x
    buy = (nb_ > 0) & (ns_ == 0); sell = (ns_ > 0) & (nb_ == 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0)); ex[:60] = 0
    return run_book(D, B, ent, ex, stopsP(P, 150, 150, 0), 0, c, "mt5_22933_Bruno", "H1", overlap=True)


def X57020(D, c):
    """MeanReversionTrendEA（MT5，H1）：CopyBuffer 未设倒序 → 「当前」其实是前一根。SMA20 向下穿 SMA50 → 买（字面），
    或收盘 < 前一根 SMA50 − 2×ATR14 → 买；对称卖。一次一单，止损 50 点、止盈 100 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]; f, s = sma(cl, 20), sma(cl, 50); a = atr(B, 14)
    tb = (f <= s) & (sh(f) > sh(s)); ts = (f >= s) & (sh(f) < sh(s))
    rb = cl < sh(s) - 2 * a; rs = cl > sh(s) + 2 * a
    buy = tb | rb; sell = ts | rs
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 100, 0), 0, c, "mt5_57020_MeanRevTrend", "H1")


@njit(cache=False)
def _ytd(o, h, l, yh, yl, Pm, slp, tpp, maxhold):
    n = len(o); N = n + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    m = 0
    while m < n and cnt < N:
        if not (np.isfinite(yh[m]) and np.isfinite(Pm[m])):
            m += 1; continue
        d = 0; e = 0.0
        if o[m] > yh[m]: d = 1; e = o[m]
        elif h[m] > yh[m]: d = 1; e = yh[m]
        elif o[m] < yl[m]: d = -1; e = o[m]
        elif l[m] < yl[m]: d = -1; e = yl[m]
        if d == 0:
            m += 1; continue
        p = Pm[m]; sl = e - d * slp * p; tp = e + d * tpp * p; cap = min(m + maxhold, n)
        xm = cap; xp = 0.0; why = 0; done = False
        for q in range(m, cap):
            first = q == m
            if d > 0:
                if l[q] <= sl: xm = q; xp = sl if (o[q] > sl or first) else o[q]; why = 1; done = True; break
                if (not first) and h[q] >= tp: xm = q; xp = tp if o[q] < tp else o[q]; why = 2; done = True; break
            else:
                if h[q] >= sl: xm = q; xp = sl if (o[q] < sl or first) else o[q]; why = 1; done = True; break
                if (not first) and l[q] <= tp: xm = q; xp = tp if o[q] > tp else o[q]; why = 2; done = True; break
        if not done:
            xm = cap if cap < n else n - 1; xp = o[xm]; why = 0
        S[cnt] = m; M[cnt] = xm; Dd[cnt] = d; E[cnt] = e; X[cnt] = xp; W[cnt] = why; cnt += 1
        if xm >= n - 1: break
        m = xm + 1 if why != 0 else xm
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X23155(D, c):
    """Yesterday_Today（MT5）：空仓时价格高于昨天（服务器日）最高价 → 买，低于昨天最低价 → 卖；止损止盈各 50 点（H1 ATR 换算）。"""
    Bd = bars(D, DAY, SRV); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    kd = minute_bar(D, Bd); kh = minute_bar(D, Bh)
    yh = np.where(kd >= 1, Bd["h"][np.maximum(kd - 1, 0)], np.nan); yl = np.where(kd >= 1, Bd["l"][np.maximum(kd - 1, 0)], np.nan)
    Pm = np.where(kh >= 1, P[np.maximum(kh - 1, 0)], np.nan)
    R = _ytd(D["o"], D["h"], D["l"], yh, yl, Pm, 50.0, 50.0, MAXHOLD_MIN)
    return recs(D, "mt5_23155_YesterdayToday", c, "H1", R)


def X48961(D, c):
    """YY_Cross_2_Ma（MT5，H1）：SMA72 上穿 SMA150 → 新开多单，下穿 → 新开空单（不平旧单，每次交叉都开），只设止盈 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; f, s = sma(B["c"], 72), sma(B["c"], 150)
    xu = (f > s) & (sh(f) < sh(s)); xd = (f < s) & (sh(f) > sh(s))
    ent = np.where(xu, 1, np.where(xd, -1, 0))
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 30, 0), 0, c, "mt5_48961_YYCross2MA", "H1", overlap=True)


def X17425(D, c):
    """Simple MACD（MT5，H1）：每根新 K 线，MACD 主线 上一根 > 再上一根 → 平空、新开多单；< → 平多、新开空单。"""
    B = bars(D, H); m, _ = macd(B["c"], 12, 26, 9)
    ent = np.where(m > sh(m), 1, np.where(m < sh(m), -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, -ent, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_17425_SimpleMACD", "H1", overlap=True)


def X17833(D, c):
    """RSI trader v0.15（MT5，H1）：SMA9 > LWMA45 且 SMA9(RSI14) > SMA45(RSI14) → 多；都反过来 → 空；两者打架（横盘）→ 平所有仓。"""
    B = bars(D, H); cl = B["c"]; r = rsi(cl, 14); rs, rl = sma(r, 9), sma(r, 45); ps, pl = sma(cl, 9), lwma(cl, 45)
    L = (ps > pl) & (rs > rl); Sx = (ps < pl) & (rs < rl); W = ((ps > pl) & (rs < rl)) | ((ps < pl) & (rs > rl))
    ent = np.where(L, 1, np.where(Sx, -1, 0)); ent[:70] = 0
    return run_book2(D, B, ent, W, W, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_17833_RSItrader", "H1")


@njit(cache=False)
def _ais2(o, h, l, first, BH, BL, BC, k_stop, k_take, maxhold):
    n = len(o); nb = len(first); N = n + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    m = first[1] if nb > 1 else n; k = 1
    while m < n and cnt < N:
        while k + 1 < nb and first[k + 1] <= m: k += 1
        hj = BH[k - 1]; lj = BL[k - 1]; cj = BC[k - 1]; rng = hj - lj; mid = (hj + lj) / 2
        d = 0; e = 0.0; sl = 0.0; tp = 0.0
        if rng > 0:
            if cj > mid:
                if o[m] > hj: d = 1; e = o[m]
                elif h[m] > hj: d = 1; e = hj
                if d != 0: sl = hj - k_stop * rng; tp = e + k_take * rng
            elif cj < mid:
                if o[m] < lj: d = -1; e = o[m]
                elif l[m] < lj: d = -1; e = lj
                if d != 0: sl = lj + k_stop * rng; tp = e - k_take * rng
        if d == 0:
            m += 1; continue
        cap = min(m + maxhold, n); xm = cap; xp = 0.0; why = 0; done = False
        for q in range(m, cap):
            fq = q == m
            if d > 0:
                if l[q] <= sl: xm = q; xp = sl if (o[q] > sl or fq) else o[q]; why = 1; done = True; break
                if (not fq) and h[q] >= tp: xm = q; xp = tp if o[q] < tp else o[q]; why = 2; done = True; break
            else:
                if h[q] >= sl: xm = q; xp = sl if (o[q] < sl or fq) else o[q]; why = 1; done = True; break
                if (not fq) and l[q] <= tp: xm = q; xp = tp if o[q] > tp else o[q]; why = 2; done = True; break
        if not done:
            xm = cap if cap < n else n - 1; xp = o[xm]; why = 0
        S[cnt] = m; M[cnt] = xm; Dd[cnt] = d; E[cnt] = e; X[cnt] = xp; W[cnt] = why; cnt += 1
        if xm >= n - 1: break
        m = xm + 1 if why != 0 else xm
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X20779(D, c):
    """AIS2（MT5，M15）：上一根 M15 收盘在中点上方、价格突破其最高价 → 买；止损 = 该最高价 − 1.7×振幅，止盈 = 进场价 + 1.7×振幅。卖对称。"""
    B = bars(D, 15 * MIN)
    R = _ais2(D["o"], D["h"], D["l"], B["first"], B["h"], B["l"], B["c"], 1.7, 1.7, MAXHOLD_MIN)
    return recs(D, "mt5_20779_AIS2", c, "M15", R)


def X59001(D, c):
    """Risk Management EA Based on ATR（MT5，H1，按原意修 bug）：SMA10 > SMA20 且空仓 → 买，止损 2×ATR14，无止盈、无其他平仓。只做多。"""
    B = bars(D, H); a = atr(B, 14); f, s = sma(B["c"], 10), sma(B["c"], 20)
    ent = np.where(f > s, 1, 0); ent[:25] = 0
    def st(j, d, e): return e - 2.0 * a[j], 0.0, 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_59001_ATRRiskMA", "H1")


def X19119(D, c):
    """Multi Stochastic（MT5，单品种测，H1）：Stoch(5,3,3) 主线 < 20 时从下向上穿信号线 → 买；> 80 时向下穿 → 卖。止损 50 点、止盈 10 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mn = stoch_main(B["h"], B["l"], B["c"], 5, 3); sg = sma(mn, 3)
    buy = (mn < 20) & (sh(mn) < sh(sg)) & (mn > sg); sell = (mn > 80) & (sh(mn) > sh(sg)) & (mn < sg)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 10, 0), 0, c, "mt5_19119_MultiStochastic", "H1")


def X20497(D, c):
    """Small_Inside_Bar_Strategy（MT5，H1，默认「同向每个信号都开、反向信号平掉对面」）：小内包线形态，无止损止盈。"""
    B = bars(D, H); o_, h_, l_, c_ = B["o"], B["h"], B["l"], B["c"]
    h2, l2, o2, c2 = sh(h_), sh(l_), sh(B["o"]), sh(c_)
    r1 = h_ - l_; r2 = h2 - l2
    ratio = np.where(r1 == 0, 10.0, r2 / np.where(r1 == 0, 1, r1))
    ins = (h_ < h2) & (l_ > l2) & (ratio > 2); mid2 = (h2 + l2) / 2
    lg = ins & (c_ > o_) & (h_ < mid2) & (c2 < o2)
    st = ins & (c_ < o_) & (l_ < mid2) & (c2 > o2)
    ent = np.where(lg, 1, np.where(st, -1, 0))
    return run_book(D, B, ent, -ent, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_20497_SmallInsideBar", "H1", overlap=True)


def X17359(D, c):
    """Robot_MACD（MT5，H1）：MACD 在零轴下方上穿信号线 → 买，零轴上方下穿 → 卖；反向交叉平仓；止盈 300 点，无止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m, s = macd(B["c"], 12, 26, 9)
    xu = (m > s) & (sh(m) < sh(s)); xd = (m < s) & (sh(m) > sh(s))
    ent = np.where(xu & (m < 0) & (s < 0), 1, np.where(xd & (m > 0) & (s > 0), -1, 0)); ent[:40] = 0
    ex = np.where(xd, 1, np.where(xu, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 300, 0), 0, c, "mt5_17359_RobotMACD", "H1")


def X17506(D, c):
    """ADX & MA（MT5，H1）：收盘上穿 SMMA15(中价) 且 ADX12 > 16 → 新开多单（每个信号都开）；收盘回到均线另一侧平仓；
    止损 55 点、止盈 83 点（卖单源码也用买单参数），移动止损 27 点，只在每根 K 线开盘时调整。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]; ma_ = smma(price(B, 4), 15); ax, _, _ = adx_ema(B, 12)
    buy = (cl > ma_) & (sh(cl) < ma_) & (ax > 16); sell = (cl < ma_) & (sh(cl) > ma_) & (ax > 16)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    sig = buy | sell
    exL = (cl < ma_) & ~sig; exS = (cl > ma_) & ~sig
    def st(j, d, e):
        p = P[j]; return e - d * 55 * p, e + d * 83 * p, -np.inf, 27 * p, 27 * p, 0.0
    return book_bar(D, B, ent, exL, exS, st, c, "mt5_17506_ADX_MA", "H1", overlap=True)


def X17210(D, c):
    """Forex Profit（MT5，H1）：EMA10(中价) 上穿 EMA50 且在 EMA25 上方、SAR 在收盘下方 → 买；对称卖。一次一单。
    MT5 5 位点 ÷10：多单止损 6 止盈 5.5 点，空单止损 8.5 止盈 6.5 点；EMA10 拐头且浮盈 > 1 点（1 手 10 美元）→ 下一根开盘平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]; md = price(B, 4)
    e10, e25, e50 = ema(md, 10), ema(md, 25), ema(md, 50); sar = psar(B["h"], B["l"], 0.02, 0.2); p10 = sh(e10)
    buy = (e10 > e25) & (e10 > e50) & (p10 <= e50) & (sar < cl)
    sell = (e10 < e25) & (e10 < e50) & (p10 >= e50) & (sar > cl)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    exL = e10 < p10; exS = e10 > p10
    def st(j, d, e):
        p = P[j]
        if d > 0: return e - 6.0 * p, e + 5.5 * p, 1.0 * p, 7.4 * p, 7.4 * p, 0.5 * p
        return e + 8.5 * p, e - 6.5 * p, 1.0 * p, 7.4 * p, 7.4 * p, 0.5 * p
    return book_bar(D, B, ent, exL, exS, st, c, "mt5_17210_ForexProfit", "H1", reent_same=False)


FUNCS = [X1136, X22933, X57020, X23155, X48961, X17425, X17833, X20779, X59001, X19119, X20497, X17359, X17506, X17210]
