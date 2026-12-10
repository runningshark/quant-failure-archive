# -*- coding: utf-8 -*-
"""第一百二十四轮 第 20 批：list_20.json 里能翻成规则的 EA。规则见 rules_20.md，全部 25 个的去留见 triage_20.json。"""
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
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_day(t): return (np.asarray(t) + SRV) // DAY
def srv_dow(t): return (srv_day(t) + 4) % 7          # 0 = 周日，1 = 周一
def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)


def idx_closed(Bx, dur, T):
    """在时刻 T（毫秒）已经收盘的 Bx 最后一根的下标（收盘时刻 = 开盘 + dur ≤ T）。"""
    return np.searchsorted(Bx["t"] + dur, T, "right") - 1


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def cci_close(x, n):
    """MT4/MT5 iCCI(PRICE_CLOSE)：用收盘价代替典型价。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * np.where(md == 0, np.nan, md))


def stoch_cc(B, k, d, sl):
    """MT5 iStochastic(..., MODE_SMA, STO_CLOSECLOSE)：最高最低都用收盘价。"""
    c = pd.Series(B["c"]); hh = c.rolling(k).max(); ll = c.rolling(k).min()
    main = 100 * (c - ll).rolling(sl).sum() / (hh - ll).rolling(sl).sum().replace(0, np.nan)
    return main.to_numpy(), main.rolling(d).mean().to_numpy()


def run_seq(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN,
            reentry_same=True, cooldown=0, alt=False, in_bar=False):
    """单仓顺序执行。ent[j]=±1 第 j 根收盘信号；exl/exs[j]=True 第 j 根收盘平多/平空（下一根开盘）。
    reentry_same=False：信号平仓那一分钟不能再开；cooldown：平仓后多少分钟内不开；alt：只开和上一笔方向相反的单；
    in_bar=True：信号在整根 j+1 内有效（空仓即在那一分钟开盘进），否则只在 j+1 开盘那一分钟。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []
    free_at = 0; last = 0; il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        d = int(ent[j])
        if alt and d == last: continue
        a = first[j + 1]; b = (first[j + 2] if j + 2 < nb else n) if in_bar else a + 1
        s = max(a, free_at)
        if s >= b: continue
        arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); last = d
        free_at = m if (why == 0 and reentry_same) else m + 1
        if cooldown: free_at = max(free_at, m + cooldown)
    return out


# ---------------- 各 EA ----------------
def X71195(D, c):
    """Dominance EA（mt5 71195，H1）：每个新服务器日（周一除外）看昨天 24 根 H1 阳线/阴线个数 + 最后一根收盘相对 SMA14，顺势开一单；
    止损 = 最后一根最低/最高 ∓ 2.5×ATR14，止盈 = 2 倍止损距离。"""
    B = bars(D, H); o, cl, hi, lo, t = B["o"], B["c"], B["h"], B["l"], B["t"]
    hr = srv_hour(t); a = atr(B, 14); m = sma(cl, 14)
    bull = pd.Series((cl > o).astype(float)).rolling(24).sum().to_numpy()
    bear = pd.Series((cl < o).astype(float)).rolling(24).sum().to_numpy()
    full = np.r_[np.zeros(23, bool), (t[23:] - t[:-23]) == 23 * H]                 # 第 j−23..j 根正好是同一服务器日的 24 根
    tn = np.r_[t[1:], t[-1] + H]
    newday = (hr == 23) & (tn - t == H) & (srv_dow(tn) != 1)                          # 下一根是新的一天、且不是周一
    buy = newday & full & (bull > bear) & (cl > m)
    sell = newday & full & (bear > bull) & (cl < m)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    def st(j, d, e):
        if d > 0:
            sl = lo[j] - 2.5 * a[j]; return sl, e + 2 * abs(e - sl), 0.0
        sl = hi[j] + 2.5 * a[j]; return sl, e - 2 * abs(e - sl), 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_71195_DominanceEA", "H1")


def X17474(D, c):
    """10pipsOnceADayOppositeLastNHourTrend（mt5 17474，H1）：服务器 7:00 那根 H1 开盘，Close[30] > Close[1] 买、否则卖；
    止损 50 点、止盈 10 点，持仓满 21 小时平。手数马丁忽略。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    hr_next = srv_hour(np.r_[B["t"][1:], B["t"][-1] + H])
    c30 = lag(cl, 29)                                                                 # 第 j+1 根里的 shift 30 = 第 j−29 根
    sig = hr_next == 7
    ent = np.where(sig & (c30 > cl), 1, np.where(sig & ~(c30 > cl), -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 10, 0), 0, c, "mt5_17474_10pipsOnceADayOpposite", "H1",
                    maxhold=21 * 60)


def X19563(D, c):
    """ichimok2005（mt5 19563，H1）：刚收盘那根，云 A>B 且阳线且收盘在云内 → 买（并平空）；B>A 且阴线且收盘在云内 → 卖（并平多）。
    每个信号都开一单，止损 30 点、止盈 60 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; hi, lo, o, cl = B["h"], B["l"], B["o"], B["c"]
    tenkan = (rmax(hi, 9) + rmin(lo, 9)) / 2; kijun = (rmax(hi, 26) + rmin(lo, 26)) / 2
    A = lag((tenkan + kijun) / 2, 26); Bs = lag((rmax(hi, 52) + rmin(lo, 52)) / 2, 26)   # 云：计算值右移 26 根后显示在第 j 根
    buy = (A > Bs) & (cl > o) & (Bs < cl) & (cl < A)
    sell = (Bs > A) & (o > cl) & (Bs > cl) & (cl > A)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:80] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 30, 60, 0), 0, c, "mt5_19563_ichimok2005", "H1", overlap=True)


@njit(cache=False)
def _vrb(o, h, l, first, Hb, Lb, Pk, k0):
    n = len(o); nb = len(first); N = 2 * nb + 10
    S = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); SL = np.empty(N); TP = np.empty(N); cnt = 0
    for k in range(k0, nb):
        p = Pk[k]
        if not np.isfinite(p): continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        lu = Hb[k - 1]; ld = Lb[k - 1]; up = True; dw = True
        for m in range(a, b):
            if up and h[m] >= lu:
                e = lu if o[m] < lu else o[m]
                S[cnt] = m; Dd[cnt] = 1; E[cnt] = e; SL[cnt] = e - 20 * p; TP[cnt] = e + 40 * p; cnt += 1; up = False
            if dw and l[m] <= ld:
                e = ld if o[m] > ld else o[m]
                S[cnt] = m; Dd[cnt] = -1; E[cnt] = e; SL[cnt] = e + 20 * p; TP[cnt] = e - 40 * p; cnt += 1; dw = False
            if not up and not dw: break
    return S[:cnt], Dd[:cnt], E[:cnt], SL[:cnt], TP[:cnt]


def X69562(D, c):
    """VR Breakdown level（mt4 69562，H1，2026，200/400 点是 5 位 → 止损 20 点、止盈 40 点）：每根新 K 线以前一根最高/最低为突破位，
    价格碰到就市价开一单（每个突破位每根只用一次），多空、多单之间互不影响。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    S, Dr, E, SL, TP = _vrb(o, h, l, B["first"], B["h"], B["l"], lag(P, 1), 20)
    out = []
    for i in range(len(S)):
        s = int(S[i]); d = int(Dr[i])
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, E[i], SL[i], TP[i], 0.0, 0, True)
        out.append(rec(D, "mt4_69562_VRBreakdownLevel", c, "H1", s, m, d, E[i], px, why))
    return out


def X70467(D, c):
    """VR Rsi Robot（mt4 70467，H1）：源码 bug 使「D1 RSI」也是 H1 RSI(12)。RSI[j] ≥ 20 且上升 → 平空开多；RSI ≤ 80 且下降 → 平多开空。无止损止盈。"""
    B = bars(D, H); r = rsi(B["c"], 12); r1 = lag(r, 1)
    up = (r >= 20) & (r > r1); dw = (r <= 80) & (r < r1)
    ent = np.where(up, 1, np.where(dw, -1, 0)); ent[:30] = 0
    ex = np.where(dw, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_70467_VRRsiRobot", "H1")


@njit(cache=False)
def _nc7(o, h, l, first, sig, Pk, k0, maxpos, maxhold):
    n = len(o); nb = len(first); N = 3 * nb + 10; NS = 4
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    act = np.zeros(NS, np.bool_); pd_ = np.zeros(NS, np.int64); pe = np.zeros(NS); psl = np.zeros(NS); ptp = np.zeros(NS)
    ps = np.zeros(NS, np.int64); black = False
    for k in range(k0, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n; p = Pk[k]
        if not np.isfinite(p): continue
        # 1) 总浮盈 ≥ 30 点（$3 / 0.01 手）→ 全平
        tot = 0.0; anyp = False
        for i in range(NS):
            if act[i]:
                tot += pd_[i] * (o[a] - pe[i]); anyp = True
        if anyp and tot >= 30 * p:
            for i in range(NS):
                if act[i]:
                    S[cnt] = ps[i]; M[cnt] = a; Dd[cnt] = pd_[i]; E[cnt] = pe[i]; X[cnt] = o[a]; W[cnt] = 0; cnt += 1; act[i] = False
        # 2) 新 K 线开盘移动止损：浮盈 > 14 点 → 止损 = 现价 ∓ 10 点
        for i in range(NS):
            if act[i]:
                if pd_[i] > 0:
                    if o[a] - pe[i] > 14 * p and psl[i] < o[a] - 14 * p: psl[i] = o[a] - 10 * p
                else:
                    if pe[i] - o[a] > 14 * p and (psl[i] > o[a] + 14 * p or psl[i] == 0): psl[i] = o[a] + 10 * p
        # 3) N 根同向 K 线
        if sig[k] == 0:
            if not black:
                for i in range(NS):
                    if act[i]:
                        S[cnt] = ps[i]; M[cnt] = a; Dd[cnt] = pd_[i]; E[cnt] = pe[i]; X[cnt] = o[a]; W[cnt] = 0; cnt += 1; act[i] = False
                black = True
        else:
            d = sig[k]; nd = 0
            for i in range(NS):
                if act[i] and pd_[i] == d: nd += 1
            if nd < maxpos:
                for i in range(NS):
                    if not act[i]:
                        act[i] = True; pd_[i] = d; pe[i] = o[a]; psl[i] = o[a] - d * 50 * p; ptp[i] = o[a] + d * 50 * p; ps[i] = a
                        break
                black = False
        # 4) 本根内逐分钟止损止盈
        for m in range(a, b):
            for i in range(NS):
                if not act[i]: continue
                ex = False; px = 0.0; why = 0
                if m - ps[i] >= maxhold:
                    ex = True; px = o[m]; why = 0
                elif pd_[i] > 0:
                    if l[m] <= psl[i]:
                        ex = True; px = psl[i] if o[m] > psl[i] else o[m]; why = 1
                    elif h[m] >= ptp[i]:
                        ex = True; px = ptp[i] if o[m] < ptp[i] else o[m]; why = 2
                else:
                    if h[m] >= psl[i]:
                        ex = True; px = psl[i] if o[m] < psl[i] else o[m]; why = 1
                    elif l[m] <= ptp[i]:
                        ex = True; px = ptp[i] if o[m] > ptp[i] else o[m]; why = 2
                if ex:
                    S[cnt] = ps[i]; M[cnt] = m; Dd[cnt] = pd_[i]; E[cnt] = pe[i]; X[cnt] = px; W[cnt] = why; cnt += 1; act[i] = False
        if cnt >= N - 8: break
    for i in range(NS):
        if act[i]:
            S[cnt] = ps[i]; M[cnt] = n - 1; Dd[cnt] = pd_[i]; E[cnt] = pe[i]; X[cnt] = o[n - 1]; W[cnt] = 0; cnt += 1
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X20500(D, c):
    """N-_Candles_v7（mt5 20500，H1）：前 3 根同向（最早那根定方向，后两根不能反向）→ 顺势开一单（每方向最多 2 单），止损止盈 50 点；
    出现不同向的「黑羊」那根 → 全平；总浮盈 ≥ 30 点全平；新 K 线开盘移动止损 10 点（浮盈 > 14 点后）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, cl = B["o"], B["c"]
    bu = cl > o; be = cl < o
    b3, b2, b1 = lag(bu.astype(float), 3) > 0, lag(bu.astype(float), 2) > 0, lag(bu.astype(float), 1) > 0
    e3, e2, e1 = lag(be.astype(float), 3) > 0, lag(be.astype(float), 2) > 0, lag(be.astype(float), 1) > 0
    sig = np.where(b3 & ~e2 & ~e1, 1, np.where(e3 & ~b2 & ~b1, -1, 0)).astype(np.int64)   # sig[k]：第 k 根开盘时看 k−3..k−1
    S, M, Dr, E, X, W = _nc7(D["o"], D["h"], D["l"], B["first"], sig, lag(P, 1), 20, 2, MAXHOLD_MIN)
    return [rec(D, "mt5_20500_NCandlesV7", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X16987(D, c):
    """stochastic_three_periods（mt5 16987，M5）：M5 随机(5,3,3 收盘/收盘) 主线在 j 上穿信号线（j−3 时在下）+ M15、M30 主线 > 信号线 + 收盘上涨 → 买；
    对称卖。只开和上一笔相反方向的单。止损 10 点、止盈 30 点；M5 主线 < 信号线 → 平多（> 平空）。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; cl = B["c"]; t = B["t"]
    m5, s5 = stoch_cc(B, 5, 3, 3)
    B15 = bars(D, 15 * MIN); B30 = bars(D, 30 * MIN)
    m15, s15 = stoch_cc(B15, 5, 3, 3); m30, s30 = stoch_cc(B30, 5, 3, 3)
    T = t + 5 * MIN                                                                    # 第 j 根 M5 收盘时刻
    i15 = idx_closed(B15, 15 * MIN, T); i30 = idx_closed(B30, 30 * MIN, T)
    ok = (i15 >= 0) & (i30 >= 0); i15 = np.clip(i15, 0, None); i30 = np.clip(i30, 0, None)
    u15 = ok & (m15[i15] > s15[i15]); d15 = ok & (m15[i15] < s15[i15])
    u30 = ok & (m30[i30] > s30[i30]); d30 = ok & (m30[i30] < s30[i30])
    m3, s3 = lag(m5, 3), lag(s5, 3); c1 = lag(cl, 1)
    buy = (m5 > s5) & (m3 < s3) & u15 & u30 & (cl > c1)
    sell = (m5 < s5) & (m3 > s3) & d15 & d30 & (cl < c1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:100] = 0
    return run_seq(D, B, ent, m5 < s5, m5 > s5, stopsP(P, 10, 30, 0), 0, c, "mt5_16987_StochThreePeriods", "M5", alt=True)


@njit(cache=False)
def _tst(o, h, l, first, Pk, k0, maxhold):
    n = len(o); nb = len(first); N = nb + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    for k in range(k0, nb):
        p = Pk[k]
        if not np.isfinite(p): continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n; ob = o[a]
        Hp = ob; Lp = ob; s = -1; d = 0; e = 0.0
        for m in range(a, b):
            Hp = max(Hp, o[m]); Lp = min(Lp, o[m])
            lb = min(ob, Hp - 15 * p); ls = max(ob, Lp + 15 * p)
            bh = l[m] < lb; shh = h[m] > ls
            if bh or shh:
                eb = o[m] if o[m] < lb else lb; es = o[m] if o[m] > ls else ls
                if bh and shh:
                    if abs(o[m] - eb) <= abs(es - o[m]): d = 1; e = eb
                    else: d = -1; e = es
                elif bh: d = 1; e = eb
                else: d = -1; e = es
                s = m; break
            Hp = max(Hp, h[m]); Lp = min(Lp, l[m])
        if s < 0: continue
        # 止损 30、止盈 90；浮盈 > 16 点且 现价−止损 > 16 点 → 止损 = 现价 ∓ 1 点
        sl = e - d * 30 * p; tp = e + d * 90 * p; cap = min(s + maxhold, n); m_out = -1; px = 0.0; why = 0
        for m in range(s, cap):
            fm = m == s
            if d > 0:
                if l[m] <= sl:
                    m_out = m; px = sl if (o[m] > sl or fm) else o[m]; why = 1; break
                if (not fm) and h[m] >= tp:
                    m_out = m; px = tp if o[m] < tp else o[m]; why = 2; break
                if (not fm) and h[m] - e > 16 * p and h[m] - sl > 16 * p: sl = h[m] - 1 * p
            else:
                if h[m] >= sl:
                    m_out = m; px = sl if (o[m] < sl or fm) else o[m]; why = 1; break
                if (not fm) and l[m] <= tp:
                    m_out = m; px = tp if o[m] > tp else o[m]; why = 2; break
                if (not fm) and e - l[m] > 16 * p and sl - l[m] > 16 * p: sl = l[m] + 1 * p
        if m_out < 0:
            m_out = cap if cap < n else n - 1; px = o[m_out]; why = 0
        S[cnt] = s; M[cnt] = m_out; Dd[cnt] = d; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X20721(D, c):
    """TST（mt5 20721，H1）：当前 K 线里价格在开盘价下方、且离本根最高回落超过 15 点 → 买（在本根最低侧反向）；在开盘价上方且离本根最低反弹超过 15 点 → 卖。
    每根最多一单，单子互不影响；止损 30、止盈 90，浮盈 > 16 点后止损提到现价 ∓ 1 点（台阶式）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    S, M, Dr, E, X, W = _tst(D["o"], D["h"], D["l"], B["first"], lag(P, 1), 20, MAXHOLD_MIN)
    return [rec(D, "mt5_20721_TST", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X20346(D, c):
    """ChannelEA1（mt5 20346，H1）：服务器 11:00 那根开盘，在 1:00–10:59 的最低挂买入限价（止盈 = 最高）、最高挂卖出限价（止盈 = 最低），无止损；
    次日 1:00 那根开盘全平、撤单。"""
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; n = len(o); t = B["t"]; first = B["first"]; nb = len(t)
    hr = srv_hour(t); dy = srv_day(t); out = []
    for k in np.flatnonzero((hr == 11) & (np.r_[-1, hr[:-1]] == 10)):
        lo_k = np.searchsorted(t, dy[k] * DAY + 1 * H - SRV)                           # 当天 1:00 起的第一根
        if k - lo_k < 2: continue                                                      # 源码 n>2：至少 2 根
        mn = B["l"][lo_k:k].min(); mx = B["h"][lo_k:k].max()
        k2 = np.searchsorted(t, (dy[k] + 1) * DAY + 1 * H - SRV)                       # 次日 1:00 起的第一根
        a = first[k]; cap = first[k2] if k2 < nb else n
        if cap <= a: continue
        for d, L, TPv in ((1, mn, mx), (-1, mx, mn)):
            hit = np.flatnonzero(l[a:cap] <= L) if d > 0 else np.flatnonzero(h[a:cap] >= L)
            if not len(hit): continue
            s = a + hit[0]; e = min(L, o[s]) if d > 0 else max(L, o[s])
            m, px, why = sim(o, h, l, s, min(cap, s + MAXHOLD_MIN), d, e, 0.0, TPv, 0.0, 0, True)
            out.append(rec(D, "mt5_20346_ChannelEA1", c, "H1", s, m, d, e, px, why, fin=MAKER, tp_maker=True))
    return out


@njit(cache=False)
def _bigdog(o, h, l, hr_m, day_m, RH, RL, d0, Pm, maxhold):
    n = len(o); N = n // 30 + 10; NS = 64
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    bx = np.full(NS, -1, np.int64); sx = np.full(NS, -1, np.int64)       # 未平多单 / 空单的出场分钟
    pb = False; ps = False; pday = -1
    bl = 0.0; bsl = 0.0; btp = 0.0; sll = 0.0; ssl = 0.0; stp = 0.0
    for m in range(n):
        if (pb or ps) and day_m[m] != pday:
            pb = False; ps = False
            continue
        hv = hr_m[m]
        if hv >= 17 and hv <= 23 and (not pb) and (not ps):
            di = day_m[m] - d0; p = Pm[m]
            if di >= 0 and di < len(RH) and np.isfinite(RH[di]) and np.isfinite(p):
                hi = RH[di]; lo = RL[di]
                if hi - lo < 50 * p:
                    nb_ = 0; ns_ = 0
                    for i in range(NS):
                        if bx[i] > m: nb_ += 1
                        if sx[i] > m: ns_ += 1
                    if ns_ == 0 and hi - o[m] > 20 * p:
                        pb = True; bl = hi; bsl = lo; btp = hi + 50 * p; pday = day_m[m]
                    if nb_ == 0 and o[m] - lo > 20 * p:
                        ps = True; sll = lo; ssl = hi; stp = lo - 50 * p; pday = day_m[m]
        if pb and h[m] >= bl:
            e = bl if o[m] < bl else o[m]
            mo, px, why = sim(o, h, l, m, min(m + maxhold, n), 1, e, bsl, btp, 0.0, 0, True)
            S[cnt] = m; M[cnt] = mo; Dd[cnt] = 1; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1; pb = False
            for i in range(NS):
                if bx[i] <= m:
                    bx[i] = mo; break
        if ps and l[m] <= sll:
            e = sll if o[m] > sll else o[m]
            mo, px, why = sim(o, h, l, m, min(m + maxhold, n), -1, e, ssl, stp, 0.0, 0, True)
            S[cnt] = m; M[cnt] = mo; Dd[cnt] = -1; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1; ps = False
            for i in range(NS):
                if sx[i] <= m:
                    sx[i] = mo; break
        if cnt >= N - 4: break
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X17250(D, c):
    """BIG DOG（mt5 17250，H1）：服务器 14:00–16:59 三根 H1 的高低点区间 < 50 点时，17:00–23:59 之间（没有挂单时）
    价格低于区间高点 20 点以上且没有空单 → 在高点挂买入止损（止损 = 区间低点，止盈 = 高点 + 50 点）；高于低点 20 点以上且没有多单 → 在低点挂卖出止损；
    换日删挂单。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; t = B["t"]; hr = srv_hour(t); dy = srv_day(t)
    d0 = int(dy[0]); nd = int(dy[-1]) - d0 + 1; RH = np.full(nd, np.nan); RL = np.full(nd, np.nan)
    sel = (hr >= 14) & (hr <= 16)
    df = pd.DataFrame(dict(d=dy[sel] - d0, h=B["h"][sel], l=B["l"][sel]))
    g = df.groupby("d").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"))
    g = g[g.n == 3]; RH[g.index.to_numpy()] = g.h.to_numpy(); RL[g.index.to_numpy()] = g.l.to_numpy()
    mb = minute_bar(D, B); Pm = lag(P, 1)[mb]
    S, M, Dr, E, X, W = _bigdog(D["o"], D["h"], D["l"], hr[mb].astype(np.int64), dy[mb].astype(np.int64), RH, RL, d0, Pm, MAXHOLD_MIN)
    return [rec(D, "mt5_17250_BigDog", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X17841(D, c):
    """Steve Cartwright Trader Camel CCI MACD（mt5 17841，H1）：CCI30(收盘) > 100、MACD 主线 > 0 且 > 信号线、收盘 > EMA40(最高价) → 买；
    CCI < −100、主线 < 0 且 < 信号线、收盘 < EMA5(最低价) → 卖。止盈 40 点、无止损；多单遇 主线<信号 或 CCI<100 平，空单遇 主线>信号 平；
    平仓后 1 小时内不开新单。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    eh = ema(B["h"], 40); el = ema(B["l"], 5); mm, ms = macd(cl, 12, 26, 9); cc = cci_close(cl, 30)
    buy = (cc > 100) & (mm > 0) & (mm > ms) & (cl > eh)
    sell = (cc < -100) & (mm < 0) & (mm < ms) & (cl < el)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    return run_seq(D, B, ent, (mm < ms) | (cc < 100), mm > ms, stopsP(P, 0, 40, 0), 0, c, "mt5_17841_CamelCCIMACD", "H1",
                   cooldown=60, in_bar=True)


def X10363(D, c):
    """MA2CCI（mt4 10363，H1，2005）：SMA4 上穿 SMA8 且 CCI4(收盘) 上穿 0 → 买，止损 = 现价 − ATR4（开盘第一笔的 ATR）；对称卖。
    多单遇 SMA4 下穿 SMA8 平、空单遇上穿平；平仓那根不再开仓。"""
    B = bars(D, H); cl = B["c"]; f, s = sma(cl, 4), sma(cl, 8); cc = cci_close(cl, 4)
    xu = (f > s) & (lag(f, 1) <= lag(s, 1)); xd = (f < s) & (lag(f, 1) >= lag(s, 1))
    buy = xu & (cc > 0) & (lag(cc, 1) <= 0); sell = xd & (cc < 0) & (lag(cc, 1) >= 0)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:20] = 0
    trr = tr(B); a4 = (trr + lag(trr, 1) + lag(trr, 2)) / 4                          # iATR(4, shift 0) 在新 K 线第一笔：第 0 根 TR≈0
    def st(j, d, e): return e - d * a4[j], 0.0, 0.0
    return run_seq(D, B, ent, xd, xu, st, 0, c, "mt4_10363_MA2CCI", "H1", reentry_same=False)


FUNCS = [X71195, X17474, X19563, X69562, X70467, X20500, X16987, X20721, X20346, X17250, X17841]
