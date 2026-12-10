# -*- coding: utf-8 -*-
"""第一百二十三轮 第 14 批：list_14.json 里能翻成规则的 EA。规则见 rules_14.md，全部 25 个的去留见 triage_14.json。"""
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


def cci_x(x, n):
    """CCI 用任意价格序列（MT5 iCCI 指定 applied price 时的口径）。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * np.where(md == 0, np.nan, md))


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


def h1_pip(D):
    """每分钟可用的 H1 点值：最近一根已收盘 H1 的 ATR14 / 12。"""
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    k = np.searchsorted(Bh["t"], D["t"], side="right") - 2
    return np.where(k >= 0, P[np.clip(k, 0, None)], np.nan)


def bar_index(D, B):
    """每分钟所在 K 线的下标。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), side="right") - 1


@njit(cache=False)
def simT(o, h, l, s, cap, d, e, sl, tp, ts, tst, first_sl_only):
    """barabashkakvn 式逐 tick 移动止损（用分钟最高/最低当现价）：浮盈 > ts+tst 且止损落后现价超过 ts+tst → 止损移到 现价 − ts。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            p = h[m]
            if ts > 0 and p - e > ts + tst and sl < p - (ts + tst): sl = p - ts
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            p = l[m]
            if ts > 0 and e - p > ts + tst and (sl <= 0 or sl > p + ts + tst): sl = p + ts
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def simBar(o, h, l, s, cap, d, e, sl, tp, isbar, kind, a, b, c):
    """只在新 K 线开盘那一笔（用开盘价当现价）调整止损。
    kind 1：浮盈 > a+b 且 止损 < 现价−(a+b) → 止损 = 现价 − a（22778）。
    kind 2：19172 字面：浮盈 ≥ a 且 止损在进场价下方 → 止损 = 进场价；再用旧止损判断 旧止损 < 现价−b−c → 止损 = 现价 − b。"""
    for m in range(s, cap):
        if isbar[m] and m > s:
            p = o[m]
            if d > 0:
                if kind == 1:
                    if p - e > a + b and sl < p - (a + b): sl = p - a
                else:
                    s0 = sl
                    if e <= p - a and e > s0: sl = e
                    if s0 < p - b - c or s0 == 0: sl = p - b
            else:
                if kind == 1:
                    if e - p > a + b and (sl > p + a + b or sl == 0): sl = p + a
                else:
                    s0 = sl
                    if e >= p + a and e < s0: sl = e
                    if s0 > p + b + c or s0 == 0: sl = p + b
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_gen(D, B, ent, ex, exitf, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """同 eng.run_book，但出场由 exitf(j, s, cap, d, e) -> (m, px, why) 决定（出场函数自己算止损止盈）。"""
    o = D["o"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        r = exitf(j, s, cap, d, o[s])
        if r is None: continue
        m, px, why = r
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def alligator(B):
    med = (B["h"] + B["l"]) / 2
    return sh(smma(med, 13), 8), sh(smma(med, 8), 5), sh(smma(med, 5), 3)


# ---------------- 各 EA ----------------
def X73958(D, c):
    """ADX Trend Pullback（H1）：ADX>25 且上升，收盘与 EMA20 的距离刚从 ≥0.5ATR 缩到 <0.5ATR，按 DI 方向开仓。止损 1.5ATR，止盈 3ATR。"""
    B = bars(D, H); cl = B["c"]; adx_, pdi, mdi = adx_ema(B, 14); e20 = ema(cl, 20); A = atr(B, 14)
    adxf = (adx_ > 25) & (adx_ > sh(adx_))
    dist = np.abs(cl - e20) / A; pb = (dist < 0.5) & (sh(dist) >= 0.5)
    ent = np.where(adxf & pb & (pdi > mdi), 1, np.where(adxf & pb & (mdi > pdi), -1, 0)); ent[:60] = 0
    def st(j, d, e): return e - d * 1.5 * A[j], e + d * 3.0 * A[j], 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_73958_ADXTrendPullback", "H1")


def X22778(D, c):
    """Alligator Simple v1.0（H1）：嘴唇>牙齿>下颚 买，反之卖；止损止盈各 100 点，移动 5/5 只在新 K 线开盘调整。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; jaw, teeth, lips = alligator(B)
    ent = np.where((lips > teeth) & (teeth > jaw), 1, np.where((lips < teeth) & (teeth < jaw), -1, 0)); ent[:40] = 0
    o, h, l = D["o"], D["h"], D["l"]; isbar = np.zeros(len(o), np.bool_); isbar[B["first"]] = True
    def ef(j, s, cap, d, e):
        p = P[j]
        if not np.isfinite(p): return None
        return simBar(o, h, l, s, cap, d, e, e - d * 100 * p, e + d * 100 * p, isbar, 1, 5 * p, 5 * p, 0.0)
    return run_gen(D, B, ent, np.zeros_like(ent), ef, c, "mt5_22778_AlligatorSimple", "H1")


def X19172(D, c):
    """Alligator（H1）：同上开仓；止损 45 止盈 145，新 K 线开盘时浮盈 ≥30 移保本、旧止损落后 >60 移到现价−50（字面）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; jaw, teeth, lips = alligator(B)
    ent = np.where((lips > teeth) & (teeth > jaw), 1, np.where((lips < teeth) & (teeth < jaw), -1, 0)); ent[:100] = 0
    o, h, l = D["o"], D["h"], D["l"]; isbar = np.zeros(len(o), np.bool_); isbar[B["first"]] = True
    def ef(j, s, cap, d, e):
        p = P[j]
        if not np.isfinite(p): return None
        return simBar(o, h, l, s, cap, d, e, e - d * 45 * p, e + d * 145 * p, isbar, 2, 30 * p, 50 * p, 10 * p)
    return run_gen(D, B, ent, np.zeros_like(ent), ef, c, "mt5_19172_Alligator", "H1")


@njit(cache=False)
def _marsi(o, h, l, bk, ma_, rv, P, start, maxhold):
    n = len(o); S = np.empty(n, np.int64); MX = np.empty(n, np.int64); Dd = np.empty(n, np.int64)
    E = np.empty(n); X = np.empty(n); W = np.empty(n, np.int64); cnt = 0
    m = start
    while m < n - 1:
        j = bk[m] - 1; d = 0; e = 0.0
        if j >= 0 and np.isfinite(ma_[j]) and np.isfinite(rv[j]) and np.isfinite(P[j]):
            if rv[j] < 30 and h[m] > ma_[j]:
                d = 1; e = max(ma_[j], o[m])
            elif rv[j] > 70 and l[m] < ma_[j]:
                d = -1; e = min(ma_[j], o[m])
        if d == 0:
            m += 1; continue
        p = P[j]; cap = min(m + maxhold, n)
        mx, px, why = sim(o, h, l, m, cap, d, e, e - d * 100 * p, e + d * 300 * p, 0.0, 0, e != o[m])
        S[cnt] = m; MX[cnt] = mx; Dd[cnt] = d; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1
        m = mx + 1
    return S[:cnt], MX[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X60730(D, c):
    """MARSI（H1）：上一根收盘 RSI14 < 30 时，现价一升到上一根 SMA14 之上就买；RSI14 > 70 时现价一跌到 SMA14 之下就卖。止损 100 点，止盈 300 点；一次一单，平仓后可马上再开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]; m14 = sma(cl, 14); r = rsi(cl, 14)
    r[:30] = np.nan
    S, MX, Dd, E, X, W = _marsi(D["o"], D["h"], D["l"], bar_index(D, B).astype(np.int64), m14, r, P, int(B["first"][31]), MAXHOLD_MIN)
    return [rec(D, "mt5_60730_MARSI", c, "H1", int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(S, MX, Dd, E, X, W)]


def X17988(D, c):
    """Candle（H1）：上一根阳线做多、阴线做空，一直在市；反向 K 线收盘后开盘反手；止盈 50，初始止损=移动距离 30；止损止盈后马上按上一根方向再开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    sg = np.sign(B["c"] - B["o"]).astype(int); bk = bar_index(D, B)
    pos_i = np.flatnonzero(sg == 1); neg_i = np.flatnonzero(sg == -1)
    out = []; m = first[16]
    while m < n - 1:
        k = bk[m]; d = sg[k - 1]
        if d == 0 or not np.isfinite(P[k - 1]):
            if k + 1 >= nb: break
            m = first[k + 1]; continue
        arr = neg_i if d > 0 else pos_i; i = np.searchsorted(arr, k)
        cap = first[arr[i] + 1] if (i < len(arr) and arr[i] + 1 < nb) else n
        cap = min(cap, m + MAXHOLD_MIN, n)
        p = P[k - 1]; e = o[m]
        mx, px, why = sim(o, h, l, m, cap, d, e, e - d * 30 * p, e + d * 50 * p, 30 * p, 1, False)
        out.append(rec(D, "mt5_17988_Candle", c, "H1", m, mx, d, e, px, why))
        m = mx if why == 0 else mx + 1
        if why == 0 and mx >= n - 1: break
    return out


def X1161(D, c):
    """Kloss（H1）：CCI10(加权价) < −120、Stoch(5,3,3) < 30、前一根收盘 > 5 根前典型价 → 买；反之卖；反向信号平仓反手。止损止盈各 55 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; hi, lo, cl = B["h"], B["l"], B["c"]
    cc = cci_x((hi + lo + 2 * cl) / 4, 10); st = stoch_main(hi, lo, cl, 5, 3); tpx = (hi + lo + cl) / 3
    buy = (cc < -120) & (st < 30) & (sh(cl) > sh(tpx, 5)); sell = (cc > 120) & (st > 70) & (sh(cl) < sh(tpx, 5))
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:20] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 55, 55, 0), 0, c, "mt5_1161_Kloss", "H1")


@njit(cache=False)
def _bd_entries(o, h, l, day, PH, PL, Pd):
    """21457：每个服务器日按前一天高低 ± 25 点挂买入止损/卖出止损；任一成交就删掉全部挂单，然后按当前价格重新挂（价位不变）。"""
    n = len(o); M = np.empty(n, np.int64); Dd = np.empty(n, np.int64); E = np.empty(n); L = np.empty(n); cnt = 0
    cur = -1; need = False; bp = False; sp = False; lb = 0.0; ls = 0.0
    for m in range(n):
        dd = day[m]
        if dd != cur:
            cur = dd; bp = False; sp = False
            if np.isfinite(PH[dd]) and np.isfinite(Pd[dd]):
                lb = PH[dd] + 25 * Pd[dd]; ls = PL[dd] - 25 * Pd[dd]; need = True
            else:
                need = False
        if need:
            if o[m] < lb: bp = True
            if o[m] > ls: sp = True
            if bp or sp: need = False
        fb = bp and h[m] >= lb; fs = sp and l[m] <= ls
        if fb and fs:
            if lb - o[m] <= o[m] - ls: fs = False
            else: fb = False
        if fb or fs:
            if fb:
                Dd[cnt] = 1; L[cnt] = lb; E[cnt] = lb if o[m] < lb else o[m]
            else:
                Dd[cnt] = -1; L[cnt] = ls; E[cnt] = ls if o[m] > ls else o[m]
            M[cnt] = m; cnt += 1; bp = False; sp = False; need = True
    return M[:cnt], Dd[:cnt], E[:cnt], L[:cnt]


def X21457(D, c):
    """breakdown（服务器日）：前一天最高 + 25 点挂买入止损、最低 − 25 点挂卖出止损，止损止盈各 50，移动 5/5；成交后删单并重挂。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    Bd = bars(D, DAY, SRV); Bh = bars(D, H); Ph = atr(Bh, 14) / PTS["H1"]
    nd = len(Bd["t"]); day = bar_index(D, Bd)
    PH = np.r_[np.nan, Bd["h"][:-1]]; PL = np.r_[np.nan, Bd["l"][:-1]]
    kh = np.searchsorted(Bh["t"], Bd["t"], side="right") - 2
    Pd = np.where(kh >= 0, Ph[np.clip(kh, 0, None)], np.nan)
    M, Dd, E, L = _bd_entries(o, h, l, day.astype(np.int64), PH, PL, Pd)
    out = []
    for m, d, e, lv in zip(M, Dd, E, L):
        p = Pd[day[m]]; cap = min(m + MAXHOLD_MIN, n)
        mx, px, why = simT(o, h, l, m, cap, d, e, lv - d * 50 * p, lv + d * 50 * p, 5 * p, 5 * p, True)
        out.append(rec(D, "mt5_21457_breakdown", c, "D1", int(m), mx, int(d), e, px, why))
    return out


@njit(cache=False)
def _mr(o, h, l, bk, first, rh, rl, Lp, Hp, start, maxhold):
    n = len(o); S = np.empty(n, np.int64); MX = np.empty(n, np.int64); Dd = np.empty(n, np.int64)
    E = np.empty(n); X = np.empty(n); W = np.empty(n, np.int64); cnt = 0
    m = start
    while m < n - 1:
        k = bk[m]
        if not (np.isfinite(Lp[k]) and np.isfinite(Hp[k])):
            m += 1; continue
        lob = rl[m - 1] if m > first[k] else 1e300
        hib = rh[m - 1] if m > first[k] else -1e300
        d = 0; e = 0.0; tp = 0.0
        if lob <= Lp[k]:
            d = 1; e = o[m]; tp = (max(Hp[k], max(hib, o[m])) + min(lob, o[m])) / 2
        elif l[m] <= Lp[k]:
            d = 1; e = min(o[m], Lp[k]); tp = (max(Hp[k], max(hib, o[m])) + e) / 2
        elif hib >= Hp[k]:
            d = -1; e = o[m]; tp = (max(hib, o[m]) + min(Lp[k], min(lob, o[m]))) / 2
        elif h[m] >= Hp[k]:
            d = -1; e = max(o[m], Hp[k]); tp = (e + min(Lp[k], min(lob, o[m]))) / 2
        if d == 0 or (tp - e) * d <= 0:
            m += 1; continue
        sl = 2 * e - tp
        cap = min(m + maxhold, n)
        mx, px, why = sim(o, h, l, m, cap, d, e, sl, tp, 0.0, 0, True)
        S[cnt] = m; MX[cnt] = mx; Dd[cnt] = d; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1
        m = mx + 1
    return S[:cnt], MX[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X58135(D, c):
    """MeanReversion（H1）：当前 K 线创 200 根最低 → 买，止盈 = 200 根高低中点，止损对称；创 200 根最高 → 卖。逐分钟、平仓后可马上再开。"""
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; bk = bar_index(D, B)
    Lp = sh(rmin(B["l"], 199)); Hp = sh(rmax(B["h"], 199))
    g = pd.Series(bk)
    rh = pd.Series(h).groupby(g).cummax().to_numpy(); rl = pd.Series(l).groupby(g).cummin().to_numpy()
    S, MX, Dd, E, X, W = _mr(o, h, l, bk.astype(np.int64), B["first"], rh, rl, Lp, Hp, int(B["first"][201]), MAXHOLD_MIN)
    return [rec(D, "mt5_58135_MeanReversion", c, "H1", int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(S, MX, Dd, E, X, W)]


def X21939(D, c):
    """Pending orders by time 2（H1）：服务器 11 点开盘在价格 ±10 点挂买入止损/卖出止损，止损 35、止盈 85、移动 5/5；23 点删单并平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    hr = srv_hour(B["t"]); out = []
    for k in np.flatnonzero(hr == 11):
        if k < 15 or k + 1 >= nb or not np.isfinite(P[k - 1]): continue
        q = k + 1
        while q < nb and hr[q] != 23 and q < k + 13: q += 1
        if q >= nb: break
        s = first[k]; wend = first[q]; p = P[k - 1]; px0 = o[s]
        for d in (1, -1):
            lv = px0 + d * 10 * p
            seg = h[s:wend] >= lv if d > 0 else l[s:wend] <= lv
            hit = np.flatnonzero(seg)
            if not len(hit): continue
            m0 = s + hit[0]; e = max(lv, o[m0]) if d > 0 else min(lv, o[m0])
            mx, px, why = simT(o, h, l, m0, wend, d, e, lv - d * 35 * p, lv + d * 85 * p, 5 * p, 5 * p, True)
            out.append(rec(D, "mt5_21939_PendingByTime2", c, "H1", m0, mx, d, e, px, why))
    return out


@njit(cache=False)
def _touch(h, l, first, n, lh, ll):
    """每根 K 线里第一次碰到 lh（向上）/ ll（向下）的分钟，没有记 −1。"""
    nb = len(first); mb = np.full(nb, -1, np.int64); ms = np.full(nb, -1, np.int64)
    for k in range(nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        if np.isfinite(lh[k]):
            for m in range(a, b):
                if h[m] >= lh[k]:
                    mb[k] = m; break
        if np.isfinite(ll[k]):
            for m in range(a, b):
                if l[m] <= ll[k]:
                    ms[k] = m; break
    return mb, ms


def X69545(D, c):
    """VR Breakdown level（H1）：价格碰到上一根最高就买、碰到上一根最低就卖，每根每个方向最多一单，多单并存。止损 20 点，止盈 40 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    lh = np.r_[np.nan, B["h"][:-1]]; ll = np.r_[np.nan, B["l"][:-1]]; lh[:16] = np.nan; ll[:16] = np.nan
    mb, ms = _touch(h, l, B["first"], n, lh, ll); out = []
    for k in range(16, len(mb)):
        p = P[k - 1]
        if not np.isfinite(p): continue
        for d, m0, lv in ((1, mb[k], lh[k]), (-1, ms[k], ll[k])):
            if m0 < 0: continue
            e = max(lv, o[m0]) if d > 0 else min(lv, o[m0])
            mx, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, e - d * 20 * p, e + d * 40 * p, 0.0, 0, True)
            out.append(rec(D, "mt5_69545_VRBreakdown", c, "H1", int(m0), mx, d, e, px, why))
    return out


def _ohlc_pair(D, B1, B2, Pm, tf, c, out):
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); f1 = B1["first"]; nb = len(f1)
    h1, l1 = B1["h"], B1["l"]
    q = np.searchsorted(B2["t"], B1["t"], side="right") - 2      # 第 j+1 根开盘时 t2 的「上一根」
    for j in range(2, nb - 1):
        qq = q[j + 1]
        if qq < 0: continue
        s = f1[j + 1]; p = Pm[s]
        if not np.isfinite(p): continue
        for d in (1, -1):
            if d > 0:
                ok = h1[j] > h1[j - 1] and h1[j] > B2["h"][qq]; price = l1[j]
            else:
                ok = l1[j] < l1[j - 1] and l1[j] < B2["l"][qq]; price = h1[j]
            if not ok: continue
            sl = price * (1 - d * 0.01); tp = price * (1 + d * 0.02)
            limit = price < o[s] if d > 0 else price > o[s]
            if limit:
                w = min(s + 60, n)
                seg = l[s:w] <= price if d > 0 else h[s:w] >= price
                hit = np.flatnonzero(seg)
                if not len(hit): continue
                m0 = s + hit[0]; e = min(price, o[m0]) if d > 0 else max(price, o[m0])
                mx, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 10 * p, 3, True)
                out.append(rec(D, "mt5_70796_OHLCMTF", c, tf, m0, mx, d, e, px, why, fin=MAKER))
            else:
                e = o[s]
                mx, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 10 * p, 3, False)
                out.append(rec(D, "mt5_70796_OHLCMTF", c, tf, s, mx, d, e, px, why))


def X70796(D, c):
    """OHLCMTF Scalper：H1 对 H4、M5 对 H1 两套。t1 上一根创新高且高过 t2 上一根最高 → 在该根最低挂买入限价（60 分钟有效），止损 1%、止盈 2%，浮盈 10 点移保本；卖对称。"""
    Pm = h1_pip(D); out = []
    _ohlc_pair(D, bars(D, H), bars(D, 4 * H), Pm, "H1", c, out)
    _ohlc_pair(D, bars(D, 5 * MIN), bars(D, H), Pm, "M5", c, out)
    return out


def X17428(D, c):
    """MARE5.1（M1 → M5）：SMA14/SMA79（右移 4）在 9 根前和 6 根前快在慢上、3 根前快在慢下，且上一根阴线 → 卖（反之买）；服务器 2–3 点。止损 55、止盈 35。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; cl = B["c"]; f = sma(cl, 14); s = sma(cl, 79)
    sell = (sh(s, 3) - sh(f, 3) > 0) & (sh(f, 5) - sh(s, 5) > 0) & (sh(f, 8) - sh(s, 8) > 0) & (cl < B["o"])
    buy = (sh(f, 3) - sh(s, 3) > 0) & (sh(s, 5) - sh(f, 5) > 0) & (sh(s, 8) - sh(f, 8) > 0) & (cl > B["o"])
    hr = srv_hour(np.r_[B["t"][1:], B["t"][-1] + 5 * MIN]); tw = (hr >= 2) & (hr <= 3)
    ent = np.where(sell & tw, -1, np.where(buy & tw, 1, 0)); ent[:90] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 55, 35, 0), 0, c, "mt5_17428_MARE51", "M5")


def X19916(D, c):
    """TimeEA（H1）：服务器 01:00 买入，服务器 00:00 平仓；无止损止盈。"""
    B = bars(D, H); hr = srv_hour(np.r_[B["t"][1:], B["t"][-1] + H])
    ent = np.where(hr == 1, 1, 0); ex = np.where(hr == 0, 1, 0); ent[:2] = 0
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_19916_TimeEA", "H1")


def X17058(D, c):
    """BreakdownLevelDay：服务器 07:32 在当天至今最高 + 6 点挂买入止损、最低 − 6 点挂卖出止损，当天有效，一张成交删另一张。止损 120、止盈 90。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    Bd = bars(D, DAY, SRV); Pm = h1_pip(D); out = []
    for k in range(1, len(Bd["t"])):
        ds = Bd["first"][k]; de = Bd["first"][k + 1] if k + 1 < len(Bd["t"]) else n
        m0 = np.searchsorted(t[ds:de], Bd["t"][k] + 452 * MIN) + ds
        if m0 >= de or t[m0] != Bd["t"][k] + 452 * MIN or m0 == ds: continue
        p = Pm[m0]
        if not np.isfinite(p): continue
        hi = max(h[ds:m0].max(), o[m0]); lo = min(l[ds:m0].min(), o[m0])
        lb, ls = hi + 6 * p, lo - 6 * p
        hb = np.flatnonzero(h[m0:de] >= lb); hs = np.flatnonzero(l[m0:de] <= ls)
        mb = m0 + hb[0] if len(hb) else n; ms = m0 + hs[0] if len(hs) else n
        if mb == n and ms == n: continue
        if mb < ms or (mb == ms and lb - o[mb] <= o[mb] - ls): d, m1, lv = 1, mb, lb
        else: d, m1, lv = -1, ms, ls
        e = max(lv, o[m1]) if d > 0 else min(lv, o[m1])
        mx, px, why = sim(o, h, l, m1, min(m1 + MAXHOLD_MIN, n), d, e, lv - d * 120 * p, lv + d * 90 * p, 0.0, 0, True)
        out.append(rec(D, "mt5_17058_BreakdownLevelDay", c, "D1", int(m1), mx, d, e, px, why))
    return out


def X22409(D, c):
    """Autotrader Momentum（H1）：每根开盘价 > 15 根前收盘 → 平空并再开一张多单（每根都开，多单并存）；反之。止损止盈各 50，移动 5/5。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]
    bo = B["o"]; ref = sh(B["c"], 15)
    eb = at_open(bo > ref); es = at_open(bo < ref)
    ent = np.where(eb, 1, np.where(es, -1, 0)); ent[:20] = 0
    ex = np.where(es, 1, np.where(eb, -1, 0))
    def ef(j, s, cap, d, e):
        p = P[j]
        if not np.isfinite(p): return None
        return simT(o, h, l, s, cap, d, e, e - d * 50 * p, e + d * 50 * p, 5 * p, 5 * p, False)
    return run_gen(D, B, ent, ex, ef, c, "mt5_22409_AutotraderMomentum", "H1", overlap=True)


FUNCS = [X73958, X22778, X19172, X60730, X17988, X1161, X21457, X58135, X21939, X69545, X70796, X17428, X19916, X17058, X22409]
