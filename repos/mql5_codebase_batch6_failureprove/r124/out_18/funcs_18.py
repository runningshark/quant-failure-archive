# -*- coding: utf-8 -*-
"""第一百二十四轮 第 18 批：list_18.json 里能翻成规则的 EA。规则见 rules_18.md，全部 25 个的去留见 triage_18.json。"""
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
def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)


def idx_closed(Bx, dur, T):
    """在时刻 T（毫秒）已经收盘的 Bx 最后一根的下标（收盘时刻 = 开盘 + dur ≤ T）。"""
    return np.searchsorted(Bx["t"] + dur, T, "right") - 1


def cci_close(x, n):
    """iCCI 用 PRICE_CLOSE。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * np.where(md == 0, np.nan, md))


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def ao(B):
    md = (B["h"] + B["l"]) / 2
    return sma(md, 5) - sma(md, 34)


def fractals_mt5(B):
    """MT5 iFractals：上分形 h[i] > 右边两根、≥ 左边两根（下分形对称）。在第 i 根上标记，要到 i+2 收盘才确认。"""
    h, l = B["h"], B["l"]; n = len(h); up = np.zeros(n, bool); dn = np.zeros(n, bool)
    up[2:n - 2] = (h[2:n - 2] > h[3:n - 1]) & (h[2:n - 2] > h[4:]) & (h[2:n - 2] >= h[1:n - 3]) & (h[2:n - 2] >= h[:n - 4])
    dn[2:n - 2] = (l[2:n - 2] < l[3:n - 1]) & (l[2:n - 2] < l[4:]) & (l[2:n - 2] <= l[1:n - 3]) & (l[2:n - 2] <= l[:n - 4])
    return up, dn


def pack(D, c, tf, ea, res, fin=TAKER, tp_maker=False):
    S, M, Dd, E, X, W, cnt = res
    return [rec(D, ea, c, tf, int(S[i]), int(M[i]), int(Dd[i]), E[i], X[i], int(W[i]), fin=fin, tp_maker=tp_maker) for i in range(cnt)]


# ---------------- 通用多仓账本 ----------------
@njit(cache=False)
def _eng(o, h, l, first, ent, exl, exs, sld, tpd, tpf, tgap, tds, maxL, maxS, maxT, fill, noent, tkind, maxhold):
    """每根 K 线开盘（第 k 根第一分钟，信号用 j=k−1）：tkind==2 时先按开盘价做一次阶梯移动止损；
    exl[j]/exs[j] 平多/平空；ent[j] 开仓（方向仓数 < maxL/maxS、总仓数 < maxT；fill=True 一次补到上限）；
    noent=True：开盘时已有持仓就只平不开。每分钟：止损止盈（同一分钟都碰到算止损）；
    tkind 1/3：浮盈 > tpf 且 止损 < 极值 − tgap → 止损 = 极值 − tds（逐分钟）。sld/tpd/tpf/tgap/tds 是价格距离（按信号根）。"""
    n = len(o); nb = len(first); SL = 512
    act = np.zeros(SL, np.bool_); pdr = np.zeros(SL, np.int64); pe = np.zeros(SL); psl = np.zeros(SL); ptp = np.zeros(SL)
    pf = np.zeros(SL); pg = np.zeros(SL); pt = np.zeros(SL); ps = np.zeros(SL, np.int64)
    per = maxT if fill else 1
    N = nb * per + 16
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64)
    cnt = 0; k = 1
    for m in range(first[1], n):
        if k < nb and m == first[k]:
            j = k - 1; px = o[m]
            if tkind == 2:
                for i in range(SL):
                    if not act[i]: continue
                    if pdr[i] > 0:
                        if px - pe[i] > pf[i] and psl[i] < px - pg[i]: psl[i] = px - pt[i]
                    else:
                        if pe[i] - px > pf[i] and (psl[i] <= 0 or psl[i] > px + pg[i]): psl[i] = px + pt[i]
            cL = 0; cS = 0
            for i in range(SL):
                if act[i]:
                    if pdr[i] > 0: cL += 1
                    else: cS += 1
            had = cL + cS > 0
            for i in range(SL):
                if act[i] and ((pdr[i] > 0 and exl[j]) or (pdr[i] < 0 and exs[j])):
                    S[cnt] = ps[i]; M[cnt] = m; Dd[cnt] = pdr[i]; E[cnt] = pe[i]; X[cnt] = px; W[cnt] = 0; cnt += 1; act[i] = False
                    if pdr[i] > 0: cL -= 1
                    else: cS -= 1
            d = ent[j]
            if d != 0 and not (noent and had) and np.isfinite(sld[j]) and np.isfinite(tpd[j]) and np.isfinite(tds[j]):
                while True:
                    if d > 0 and cL >= maxL: break
                    if d < 0 and cS >= maxS: break
                    if cL + cS >= maxT: break
                    slot = -1
                    for i in range(SL):
                        if not act[i]:
                            slot = i; break
                    if slot < 0: break
                    act[slot] = True; pdr[slot] = d; pe[slot] = px; ps[slot] = m
                    psl[slot] = px - d * sld[j] if sld[j] > 0 else 0.0
                    ptp[slot] = px + d * tpd[j] if tpd[j] > 0 else 0.0
                    pf[slot] = tpf[j]; pg[slot] = tgap[j]; pt[slot] = tds[j]
                    if d > 0: cL += 1
                    else: cS += 1
                    if not fill: break
            k += 1
        for i in range(SL):
            if not act[i]: continue
            if m - ps[i] >= maxhold:
                S[cnt] = ps[i]; M[cnt] = m; Dd[cnt] = pdr[i]; E[cnt] = pe[i]; X[cnt] = o[m]; W[cnt] = 0; cnt += 1; act[i] = False; continue
            e = pe[i]; sl = psl[i]; tp = ptp[i]; ex = False; xp = 0.0; why = 0
            if pdr[i] > 0:
                if sl > 0 and l[m] <= sl:
                    xp = sl if o[m] > sl else o[m]; why = 1; ex = True
                elif tp > 0 and h[m] >= tp:
                    xp = tp if o[m] < tp else o[m]; why = 2; ex = True
                elif (tkind == 1 or tkind == 3) and pt[i] > 0 and h[m] - e > pf[i] and sl < h[m] - pg[i]:
                    psl[i] = h[m] - pt[i]
            else:
                if sl > 0 and h[m] >= sl:
                    xp = sl if o[m] < sl else o[m]; why = 1; ex = True
                elif tp > 0 and l[m] <= tp:
                    xp = tp if o[m] > tp else o[m]; why = 2; ex = True
                elif (tkind == 1 or tkind == 3) and pt[i] > 0 and e - l[m] > pf[i] and (sl <= 0 or sl > l[m] + pg[i]):
                    psl[i] = l[m] + pt[i]
            if ex:
                S[cnt] = ps[i]; M[cnt] = m; Dd[cnt] = pdr[i]; E[cnt] = e; X[cnt] = xp; W[cnt] = why; cnt += 1; act[i] = False
    for i in range(SL):
        if act[i]:
            S[cnt] = ps[i]; M[cnt] = n - 1; Dd[cnt] = pdr[i]; E[cnt] = pe[i]; X[cnt] = o[n - 1]; W[cnt] = 0; cnt += 1
    return S, M, Dd, E, X, W, cnt


def book(D, B, ent, exl=None, exs=None, sld=None, tpd=None, tpf=None, tgap=None, tds=None, maxL=1, maxS=1, maxT=1,
         fill=False, noent=False, tkind=0):
    nb = len(B["first"]); z = np.zeros(nb)
    f = lambda a: z.copy() if a is None else np.asarray(a, float)
    ent = np.asarray(ent, np.int64).copy(); ent[:40] = 0
    exl = np.zeros(nb, np.bool_) if exl is None else np.asarray(exl, np.bool_)
    exs = np.zeros(nb, np.bool_) if exs is None else np.asarray(exs, np.bool_)
    return _eng(D["o"], D["h"], D["l"], B["first"], ent, exl, exs, f(sld), f(tpd), f(tpf), f(tgap), f(tds),
                maxL, maxS, maxT, fill, noent, tkind, MAXHOLD_MIN)


def run_reent(D, B, ent, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """信号 ent[j] 在整根 j+1 期间都有效：只要空仓就在那一分钟开盘进（源码逐 tick 检查、空仓即开）。单仓。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n
        s = max(a, free_at); d = int(ent[j])
        while s < b:
            sl, tp, trl = stops(j, d, o[s])
            if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): break
            cap = min(s + maxhold, n)
            m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
            out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
            free_at = m if why == 0 else m + 1
            if m >= n - 1 or free_at <= s: break      # 数据末尾强平后不再进
            s = free_at
    return out


# ---------------- 各 EA ----------------
def X18326(D, c):   # Fractals minimum distance
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; up, dn = fractals_mt5(B); n = len(B["c"])
    ent = np.zeros(n, np.int64); exl = np.zeros(n, bool); exs = np.zeros(n, bool)
    pu = 0.0; pl = 0.0
    for j in range(2, n):
        i = j - 2                                    # shift 3 = 第 j−2 根（j、j−1 已收盘确认）
        if up[i]:
            pu = B["h"][i]; exl[j] = True
            if np.isfinite(P[j]) and abs(pu - pl) >= 15 * P[j]: ent[j] = -1
        elif dn[i]:
            pl = B["l"][i]; exs[j] = True
            if np.isfinite(P[j]) and abs(pu - pl) >= 15 * P[j]: ent[j] = 1
    r = book(D, B, ent, exl, exs, maxL=500, maxS=500, maxT=500)
    return pack(D, c, "H1", "mt5_18326_FractalsMinDist", r)


@njit(cache=False)
def _aeron(o, h, l, first, bsig, ssig, bpx, spx, A8, P):
    n = len(o); nb = len(first); N = nb * 2 + 16
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    # 多：0 无 1 挂单 2 持仓
    st = np.zeros(2, np.int64); lv = np.zeros(2); slv = np.zeros(2); tpv = np.zeros(2); exp_ = np.zeros(2, np.int64); e = np.zeros(2); s0 = np.zeros(2, np.int64)
    k = 1
    for m in range(first[1], n):
        if k < nb and m == first[k]:
            j = k - 1; px = o[m]
            for q in range(2):
                if st[q] == 1 and m >= exp_[q]: st[q] = 0
            cb = 1 if st[0] == 2 else 0; cbs = 1 if st[0] == 1 else 0
            cs = 1 if st[1] == 2 else 0; css = 1 if st[1] == 1 else 0
            if np.isfinite(A8[j]) and A8[j] > 0:
                if cb + cbs == 0 and bsig[j] and bpx[j] > px:
                    st[0] = 1; lv[0] = bpx[j]; slv[0] = bpx[j] - A8[j]; tpv[0] = bpx[j] + A8[j]; exp_[0] = m + 10
                if cs + css == 0 and ssig[j] and spx[j] < px:
                    st[1] = 1; lv[1] = spx[j]; slv[1] = spx[j] + A8[j]; tpv[1] = spx[j] - A8[j]; exp_[1] = m + 10
            if cb + css != 0 and np.isfinite(P[j]):          # 源码：只有 count_buys+count_sell_stop≠0 才调用 Trailing
                p = P[j]
                if st[0] == 2 and px - e[0] > 10 * p and slv[0] < px - 10 * p: slv[0] = px - 5 * p
                if st[1] == 2 and e[1] - px > 10 * p and (slv[1] <= 0 or slv[1] > px + 10 * p): slv[1] = px + 5 * p
            k += 1
        for q in range(2):
            d = 1 if q == 0 else -1
            fm = False
            if st[q] == 1:
                if m >= exp_[q]:
                    st[q] = 0; continue
                if (d > 0 and h[m] >= lv[q]) or (d < 0 and l[m] <= lv[q]):
                    e[q] = max(lv[q], o[m]) if d > 0 else min(lv[q], o[m]); s0[q] = m; st[q] = 2; fm = True
                else:
                    continue
            if st[q] == 2:
                ex = False; xp = 0.0; why = 0
                if m - s0[q] >= 30 * 1440:
                    ex = True; xp = o[m]; why = 0
                elif d > 0:
                    if l[m] <= slv[q]:
                        xp = slv[q] if (o[m] > slv[q] or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and h[m] >= tpv[q]:
                        xp = tpv[q] if o[m] < tpv[q] else o[m]; why = 2; ex = True
                else:
                    if h[m] >= slv[q]:
                        xp = slv[q] if (o[m] < slv[q] or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and l[m] <= tpv[q]:
                        xp = tpv[q] if o[m] > tpv[q] else o[m]; why = 2; ex = True
                if ex:
                    S[cnt] = s0[q]; M[cnt] = m; Dd[cnt] = d; E[cnt] = e[q]; X[cnt] = xp; W[cnt] = why; cnt += 1; st[q] = 0
    return S, M, Dd, E, X, W, cnt


def X20195(D, c):   # Aeron JJN Scalper
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; A8 = atr(B, 8); O, C = B["o"], B["c"]
    bsig = (C > O) & (sh(O) - sh(C) > 10 * P); ssig = (C < O) & (sh(C) - sh(O) > 10 * P)
    bsig = np.nan_to_num(bsig).astype(np.bool_); ssig = np.nan_to_num(ssig).astype(np.bool_)
    bsig[:20] = False; ssig[:20] = False
    r = _aeron(D["o"], D["h"], D["l"], B["first"], bsig, ssig, np.nan_to_num(sh(O)), np.nan_to_num(sh(O)), A8, P)
    return pack(D, c, "H1", "mt5_20195_AeronJJN", r)


def X60347(D, c):   # Tuyul GAP
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; n = len(o); out = []
    srv = t + SRV
    dow = ((srv // DAY) + 4) % 7                     # 0=周日 … 5=周五
    hr = (srv // H) % 24; mi = (srv // MIN) % 60
    cand = np.flatnonzero((dow == 5) & (hr == 23) & (mi <= 15))
    done = set()
    for m0 in cand:
        wk = int(srv[m0] // DAY)
        if wk in done: continue
        done.add(wk)
        j = idx_closed(B, H, t[m0])
        if j < 12 or not np.isfinite(P[j]): continue
        p = P[j]; hh = B["h"][j - 10:j + 1].max(); ll = B["l"][j - 10:j + 1].min()
        # 周一（服务器时间）第一分钟删单
        end = int(np.searchsorted(t, (wk + 3) * DAY - SRV))
        for d, L in ((1, hh + 0.1 * p), (-1, ll - 0.1 * p)):
            L = max(L, o[m0]) if d > 0 else min(L, o[m0])
            seg = h[m0:end] >= L if d > 0 else l[m0:end] <= L
            hit = np.flatnonzero(seg)
            if not len(hit): continue
            s = m0 + int(hit[0]); e = max(L, o[s]) if d > 0 else min(L, o[s])
            sl = e - 6 * p if d > 0 else 0.0
            tp = e + d * 5 * p
            m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, True)
            out.append(rec(D, "mt5_60347_TuyulGAP", c, "H1", s, m, d, e, px, why))
    return out


def X16741(D, c):   # RobotPowerM5 meta4V12 (MT5)
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; v = bulls(B, 5) + bears(B, 5)
    ent = np.where(v > 0, 1, np.where(v < 0, -1, 0)); ent[:200] = 0
    return run_reent(D, B, ent, stopsP(P, 10.5, 15, 1), 2, c, "mt5_16741_RobotPowerM5v12", "M5")


def X17511(D, c):   # Rabbit3
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cc = cci_close(B["c"], 15); w = wpr(B, 62)
    w = np.where(w == 0, -1, w); wl = sh(w)
    buy = (w < -80) & (wl < -80) & (cc < -80); sell = (w > -20) & (wl > -20) & (cc > 80)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    r = book(D, B, ent, sld=45 * P, tpd=110 * P, maxL=2, maxS=2, maxT=2)
    return pack(D, c, "H1", "mt5_17511_Rabbit3", r)


def X17562(D, c):   # Get trend (MT5)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; B15 = bars(D, 15 * MIN)
    mah = sh(smma((B["h"] + B["l"]) / 2, 184), 8)
    ma15 = sh(smma((B15["h"] + B15["l"]) / 2, 99), 8); kk, dd = stoch(B15, 27, 3, 3)
    T = B["t"] + H; q = idx_closed(B15, 15 * MIN, T); ok = q >= 1; q = np.clip(q, 1, None)
    pm, m15, sf, ss, sfp = B15["c"][q], ma15[q], kk[q], dd[q], kk[q - 1]
    ph = B["c"]
    buy = ok & (pm < m15) & (ph < mah) & (m15 - pm <= 10 * P) & (ss < 20) & (sf < 20) & (sfp < ss) & (sf > ss)
    sell = ok & (pm > m15) & (ph > mah) & (pm - m15 <= 10 * P) & (ss > 80) & (sf > 80) & (sfp > ss) & (sf < ss)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    r = book(D, B, ent, sld=90 * P, tpd=540 * P, tpf=20 * P, tgap=20 * P, tds=20 * P, maxL=500, maxS=500, maxT=500, tkind=2)
    return pack(D, c, "H1", "mt5_17562_GetTrend", r)


def X20000(D, c):   # N Candles v6
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    bull = C > O; bear = C < O
    b3, s3 = lag(bull, 2) > 0, lag(bear, 2) > 0              # 最早那根（第 j−2 根）
    bu = b3 & ~(lag(bear, 1) > 0) & ~bear
    be = s3 & ~(lag(bull, 1) > 0) & ~bull
    res = bu | be
    ent = np.where(bu, 1, np.where(be, -1, 0)); notres = ~res
    r = book(D, B, ent, notres, notres, sld=50 * P, tpd=50 * P, tpf=14 * P, tgap=14 * P, tds=10 * P, maxL=2, maxS=2, maxT=4, tkind=2)
    return pack(D, c, "H1", "mt5_20000_NCandlesV6", r)


def X22613(D, c):   # Executor AO
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; a = ao(B); a1, a2 = sh(a), sh(a, 2)
    buy = (a > a1) & (a1 < a2) & (a < -10 * P); sell = (a < a1) & (a1 > a2) & (a > 10 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    exl = a1 > 0; exs = (a1 < 0) & ~exl
    r = book(D, B, ent, exl, exs, sld=50 * P, tpd=50 * P, tpf=10 * P, tgap=10 * P, tds=5 * P, noent=True, tkind=3)
    return pack(D, c, "H1", "mt5_22613_ExecutorAO", r)


def X17194(D, c):   # The Puncher (MT5)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    hh, ll = rmax(C, 100), rmin(C, 100)
    k = 100 * pd.Series(C - ll).rolling(3).sum().to_numpy() / np.where(pd.Series(hh - ll).rolling(3).sum().to_numpy() == 0, np.nan,
                                                                       pd.Series(hh - ll).rolling(3).sum().to_numpy())
    sig = smma(k, 3)
    r_ = rsi(C, 14)
    buy = (sig < 30) & (r_ < 30); sell = (sig > 70) & (r_ > 70)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    r = book(D, B, ent, sell, buy, sld=20 * P, tpd=50 * P, tpf=10 * P, tgap=15 * P, tds=10 * P, maxL=3, maxS=3, maxT=3, fill=True, tkind=3)
    return pack(D, c, "H1", "mt5_17194_ThePuncher", r)


def X22977(D, c):   # Secwenta（默认只做多）
    B = bars(D, H); O, C = B["o"], B["c"]
    bull = C > O; bear = C < O
    ent = np.where(bull & (sh(C) > sh(O)), 1, 0)
    ex = np.where(bear | (sh(C) < sh(O)), 1, 0); ent[:5] = 0
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_22977_Secwenta", "H1")


@njit(cache=False)
def _nev(o, h, l, Pm, s_start, K):
    """Nevalyashka3_1：一直在场。权益创新高 → 同方向，否则反手、手数 ×K；止损 70、止盈 94，浮盈 > 25 后阶梯移动（止损 < 价 − 81 → 价 − 70）。"""
    n = len(o); N = n // 30 + 16
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    eq = 0.0; cur = 0.0; lot = 1.0; tip = -1; s = s_start
    first_trade = True
    while s < n - 1:
        p = Pm[s]
        if not np.isfinite(p) or p <= 0:
            s += 1; continue
        if first_trade:
            d = -1; first_trade = False
        else:
            if cur > eq:
                eq = cur; lot = 1.0; d = tip
            else:
                lot = lot * K; d = -tip
        tip = d
        e = o[s]; sl = e - d * 70 * p; tp = e + d * 94 * p
        m = s; xp = 0.0; why = 0
        while True:
            if m >= n - 1 or m - s >= 30 * 1440:
                xp = o[m]; why = 0; break
            if d > 0:
                if l[m] <= sl:
                    xp = sl if o[m] > sl else o[m]; why = 1; break
                if h[m] >= tp:
                    xp = tp if o[m] < tp else o[m]; why = 2; break
                if h[m] - e > 25 * p and h[m] - 81 * p > sl:
                    sl = h[m] - 70 * p
                    if lot > 1.0 and sl > e: lot = lot / K
            else:
                if h[m] >= sl:
                    xp = sl if o[m] < sl else o[m]; why = 1; break
                if l[m] <= tp:
                    xp = tp if o[m] > tp else o[m]; why = 2; break
                if e - l[m] > 25 * p and l[m] + 81 * p < sl:
                    sl = l[m] + 70 * p
                    if lot > 1.0 and sl < e: lot = lot / K
            m += 1
        S[cnt] = s; M[cnt] = m; Dd[cnt] = d; E[cnt] = e; X[cnt] = xp; W[cnt] = why; cnt += 1
        cur += lot * d * (xp / e - 1)
        s = m + 1 if why != 0 else m
        if why == 0 and m >= n - 1: break
    return S, M, Dd, E, X, W, cnt


def X17774(D, c):   # Nevalyashka3_1
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; n = len(D["o"])
    kb = np.searchsorted(B["first"], np.arange(n), "right") - 2       # 每分钟：上一根已收盘 H1
    Pm = np.where(kb >= 0, P[np.clip(kb, 0, None)], np.nan)
    r = _nev(D["o"], D["h"], D["l"], Pm, int(B["first"][20]), 1.1)
    return pack(D, c, "H1", "mt5_17774_Nevalyashka3_1", r)


def X21617(D, c):   # Gaps（字面：非序列数组，rates[0]=上一根）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]
    # 第 k 根开盘：Open[k−1] < Low[k]（开盘那一刻 = Open[k]）− 1 点 → 买；Open[k−1] > Open[k] + 1 点 → 卖；P 用第 k−1 根
    buy = sh(O) < O - 1 * sh(P); sell = sh(O) > O + 1 * sh(P)
    ent = np.where(at_open(buy), 1, np.where(at_open(sell), -1, 0))
    r = book(D, B, ent, sld=50 * P, tpd=50 * P, tpf=10 * P, tgap=10 * P, tds=5 * P, maxL=500, maxS=500, maxT=500, tkind=3)
    return pack(D, c, "H1", "mt5_21617_Gaps", r)


def X21653(D, c):   # OHLC Check
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    sig = np.where(C > O, 1, np.where(C < O, -1, 0))
    r = book(D, B, sig, sig == -1, sig == 1, sld=50 * P, tpd=100 * P, noent=True)
    return pack(D, c, "H1", "mt5_21653_OHLCCheck", r)


FUNCS = [X18326, X20195, X60347, X16741, X17511, X17562, X20000, X22613, X17194, X22977, X17774, X21617, X21653]
