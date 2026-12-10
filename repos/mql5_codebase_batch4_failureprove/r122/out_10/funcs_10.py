# -*- coding: utf-8 -*-
"""第一百二十二轮 第 10 批：list_10.json 里能翻成规则的 EA。规则见 rules_10.md，全部 25 个的去留见 triage_10.json。"""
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


def stoch_main(hi, lo, c, k, sl):
    """Stochastic 主线（MT4/MT5 口径：slowing 为分子分母各自求和）。hi/lo 传 High/Low 或 Close/Close。"""
    hh, ll = rmax(hi, k), rmin(lo, k)
    num, den = rsum(c - ll, sl), rsum(hh - ll, sl)
    return 100 * num / np.where(den == 0, np.nan, den)


def bar_index(D, B):
    """每个 1 分钟属于第几根合成 K 线。"""
    n = len(D["o"]); first = B["first"]
    return np.repeat(np.arange(len(first)), np.diff(np.r_[first, n]))


def srv_hour(t): return ((t + SRV) // H) % 24
def srv_min_of_day(t): return ((t + SRV) // MIN) % 1440
def srv_wday(t): return (((t + SRV) // DAY) + 4) % 7          # 0=周日 … 5=周五（1970-01-01 是周四）
def srv_day(t): return (t + SRV) // DAY


@njit(cache=False)
def sim_barsl(o, h, l, s, cap, d, e, sl, tp, bidx, nsl, cc, skip_first):
    """同 sim（无移动止损），另外每根合成 K 线收盘时：若 d*(cc[k]−e)>0 且 nsl[k] 有值且更有利，止损移到 nsl[k]。"""
    n = len(o)
    for m in range(s, cap):
        first = skip_first and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl or first else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl or first else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
        if m + 1 < n and bidx[m + 1] != bidx[m]:
            k = bidx[m]; v = nsl[k]
            if v == v and d * (cc[k] - e) > 0:
                if d > 0 and v > sl: sl = v
                elif d < 0 and (sl <= 0 or v < sl): sl = v
    if cap < n: return cap, o[cap], 0
    return n - 1, o[n - 1], 0


@njit(cache=False)
def sim_fitful(o, h, l, s, cap, d, e, sl, tp, tr, fri, hold2):
    """FitFul 13 的出场：周五服务器 21:50–21:59 平；持仓超过 hold2 分钟且不亏就平；止损止盈；
    浮盈 > tr 且止损落后超过 tr 时，止损按 tr 一级一级往前挪（原止损 + k·tr）。"""
    n = len(o)
    for m in range(s, cap):
        if m > s and fri[m]: return m, o[m], 0
        if m - s > hold2 and d * (o[m] - e) >= 0: return m, o[m], 0
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if h[m] - e > tr:
                while sl < h[m] - tr: sl += tr
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if e - l[m] > tr:
                while sl > l[m] + tr: sl -= tr
    if cap < n: return cap, o[cap], 0
    return n - 1, o[n - 1], 0


@njit(cache=False)
def sim_planx(o, h, l, s, cap, d, e, sl, trig, step):
    """Plan X 的出场：只有止损。浮盈 ≥ trig 时止损先移到 开仓价 ± step；之后价格离止损 ≥ trig 就把止损再挪 step（反复）。"""
    n = len(o)
    for m in range(s, cap):
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if sl < e and h[m] - e >= trig: sl = e + step
            if sl > e:
                while h[m] - sl >= trig: sl += step
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if sl > e and e - l[m] >= trig: sl = e - step
            if sl < e:
                while sl - l[m] >= trig: sl -= step
    if cap < n: return cap, o[cap], 0
    return n - 1, o[n - 1], 0


# ---------------- 各 EA ----------------
def X7863(D, c):
    """2_Otkat Sys：周五服务器 00:00 开盘，过去 24 根 H1 跌了 10 点以上 → 买（止盈 8 点）；涨了 10 点以上 → 卖（止盈 5 点）。
    止损 49 点，服务器 22:46 平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l, t = D["o"], D["h"], D["l"], D["t"]
    first = B["first"]; nb = len(first); T = B["t"]; out = []
    for j in range(30, nb - 1):
        T1 = T[j + 1]
        if srv_wday(T1) != 5 or srv_hour(T1) != 0 or T1 - T[j] != H: continue
        p = P[j]
        if not np.isfinite(p): continue
        opcl = B["o"][j - 23] - B["c"][j]
        if opcl > 10 * p: d, tpp = 1, 8
        elif -opcl > 10 * p: d, tpp = -1, 5
        else: continue
        s = first[j + 1]; e = o[s]
        cap = min(np.searchsorted(t, T1 + 22 * H + 46 * MIN), len(o) - 1)
        if cap <= s: continue
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 49 * p, e + d * tpp * p, 0.0, 0, False)
        out.append(rec(D, "mt4_7863_OtkatSys", c, "H1", s, m, d, e, px, why))
    return out


def X7610(D, c):
    """SimplePivot：每根新 K 线开盘，开盘价在上一根 (中点, 最高) 之间 → 持空，否则持多；方向变了才平仓反手。"""
    B = bars(D, H); O, Hh, L = B["o"], B["h"], B["l"]
    piv = (sh(Hh) + sh(L)) / 2
    sell = (O < sh(Hh)) & (O > piv)
    dirv = np.where(sell, -1, 1); dirv[:2] = 0
    ent = at_open(dirv).astype(int)
    ex = np.where(ent == -1, 1, np.where(ent == 1, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7610_SimplePivot", "H1")


def X16849(D, c):
    """EMA CROSS（MT5）：EMA9 上穿 EMA45 买、下穿卖（Reverse=true 即顺势），空仓才开；止损 105、止盈 25、移动 20 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; s_, l_ = ema(B["c"], 9), ema(B["c"], 45)
    up = s_ > l_; chg = up != np.r_[up[0], up[:-1]]
    ent = np.where(chg & up, 1, np.where(chg & ~up, -1, 0)); ent[:50] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 105, 25, 20), 1, c, "mt5_16849_EMA_CROSS", "H1")


def X7616(D, c):
    """Russian20-hp1（M30）：收盘 > SMA20、动量(5) > 100、收盘 > 上一根收盘 → 买，止盈 20 点无止损，动量 < 100 平；空头对称。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; C = B["c"]; ma_ = sma(C, 20); mom = 100 * C / sh(C, 5)
    buy = (C > ma_) & (mom > 100) & (C > sh(C)); sell = (C < ma_) & (mom < 100) & (C < sh(C))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    ex = np.where(mom < 100, 1, np.where(mom > 100, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 20, 0), 0, c, "mt4_7616_Russian20", "M30")


def X147(D, c):
    """Night（MT5，M15）：服务器 21:00–05:59，上一根已收盘 M15 的 Stoch(5,3,3 收盘/收盘) 主线 < 30 → 买，> 70 → 卖；
    空仓时任一分钟都可进。止损 40、止盈 20 点。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; st = stoch_main(B["c"], B["c"], B["c"], 5, 3)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    k = bar_index(D, B); km = np.maximum(k - 1, 0)
    s1 = np.where(k >= 1, st[km], np.nan); p1 = np.where(k >= 1, P[km], np.nan)
    hr = srv_hour(t); win = (hr >= 21) | (hr < 6)
    sig = np.where(win & (s1 < 30), 1, np.where(win & (s1 > 70), -1, 0))
    sig[~np.isfinite(p1)] = 0
    idx = np.flatnonzero(sig != 0); out = []; free = 0
    while True:
        q = np.searchsorted(idx, free)
        if q >= len(idx): break
        s = idx[q]
        if s >= n - 1: break
        d = int(sig[s]); e = o[s]; p = p1[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 40 * p, e + d * 20 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_147_Night", c, "M15", s, m, d, e, px, why)); free = m + 1
    return out


def X7671(D, c):
    """e.2.12 5min（M5）：EMA144 包络 ±0.05%。服务器 01:00–16:59，上一根收盘在 均线 与 上轨 之间 → 在均线挂买入限价，
    止损 = 下轨、止盈 = 上轨 + 8 点；17:00 撤单。持仓中价格在上轨之上且盈利时止损上移到当前下轨。空头对称。多空两本账。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; C = B["c"]; ma_ = ema(C, 144)
    up = ma_ * 1.0005; lo = ma_ * 0.9995
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); first = B["first"]; nb = len(first)
    bidx = bar_index(D, B); hrb = srv_hour(B["t"]); out = []
    for d in (1, -1):
        cond = ((C > ma_) & (C < up)) if d > 0 else ((C < ma_) & (C > lo))
        nsl = np.where(C > up, lo, np.nan) if d > 0 else np.where(C < lo, up, np.nan)
        j = 150; free = 0
        while j < nb - 1:
            s = first[j + 1]
            if s < free or not (1 <= hrb[j + 1] <= 16) or not cond[j] or not np.isfinite(P[j]): j += 1; continue
            L = ma_[j]; sl = lo[j] if d > 0 else up[j]; tp = (up[j] + 8 * P[j]) if d > 0 else (lo[j] - 8 * P[j])
            Texp = (srv_day(B["t"][j + 1]) * DAY - SRV) + 17 * H        # 当天服务器 17:00
            x = min(np.searchsorted(t, Texp), n)
            seg = slice(s, x)
            hit = np.flatnonzero(l[seg] <= L) if d > 0 else np.flatnonzero(h[seg] >= L)
            if not len(hit):
                free = x; j = (np.searchsorted(first, x) - 1) if x < n else nb; continue      # 17:00 撤单
            m0 = s + hit[0]; e = min(L, o[m0]) if d > 0 else max(L, o[m0])
            m, px, why = sim_barsl(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, bidx, nsl, C, True)
            out.append(rec(D, "mt4_7671_e212_5min", c, "M5", m0, m, d, e, px, why, fin=MAKER, tp_maker=True))
            free = m + 1; j = bidx[min(m, n - 1)]
    return out


def X7703(D, c):
    """E-Friday：周五服务器 07:00，周四日线 阴 → 买、阳 → 卖。止损 75 点，浮盈超过 60 点后移动止损 60 点，19:00 平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV); o, h, l, t = D["o"], D["h"], D["l"], D["t"]
    n = len(o); out = []
    for j in range(30, len(B["t"]) - 1):
        T1 = B["t"][j + 1]
        if srv_wday(T1) != 5 or srv_hour(T1) != 7 or T1 - B["t"][j] != H: continue
        kd = np.searchsorted(Bd["t"], T1, side="right") - 1
        if kd < 1: continue
        Od, Cd = Bd["o"][kd - 1], Bd["c"][kd - 1]
        if Od > Cd: d = 1
        elif Od < Cd: d = -1
        else: continue
        p = P[j]
        if not np.isfinite(p): continue
        s = B["first"][j + 1]; s_end = np.searchsorted(t, T1 + H); cap = min(np.searchsorted(t, T1 + 12 * H), n - 1)
        while s < s_end and s < cap:                                # 07 点内被止损可再开
            e = o[s]
            m, px, why = sim(o, h, l, s, cap, d, e, e - d * 75 * p, 0.0, 60 * p, 1, False)
            out.append(rec(D, "mt4_7703_EFriday", c, "H1", s, m, d, e, px, why))
            if why == 0: break
            s = m + 1
    return out


def X7681(D, c):
    """FitFul 13：上周 W1 枢轴各级（PP、R/S 0.5–3）。每个服务器 :00/:15/:30/:45，
    H1 上一根阳线且两根前 H1 由下往上穿某级 → 买；M15 上一根阳线且前两、前三根 M15 都下探到某级后收在其上 → 买（空头对称）。
    止损止盈在相应级别 ± 15.5 点。阶梯移动止损 30 点；持仓超过 2 天且不亏就平；周五 21:50 平。"""
    B1 = bars(D, H); P = atr(B1, 14) / PTS["H1"]; B15 = bars(D, 15 * MIN); Bw = bars(D, 7 * DAY, SRV - 3 * DAY)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    mod = srv_min_of_day(t); fri = (srv_wday(t) == 5) & (mod >= 21 * 60 + 50) & (mod <= 21 * 60 + 59)
    O1, C1 = B1["o"], B1["c"]; O15, H15, L15, C15 = B15["o"], B15["h"], B15["l"], B15["c"]
    first15 = B15["first"]; out = []; free = 0
    for j in range(3, len(first15) - 1):
        s = first15[j + 1]
        if s < free: continue
        T = B15["t"][j + 1]
        if srv_min_of_day(T) % 15 != 0: continue
        kw = np.searchsorted(Bw["t"], T, side="right") - 1; jh = np.searchsorted(B1["t"], T, side="right") - 1
        if kw < 1 or jh < 16 or not np.isfinite(P[jh - 1]): continue
        HW, LW, CW = Bw["h"][kw - 1], Bw["l"][kw - 1], Bw["c"][kw - 1]
        OP = (HW + LW + CW) / 3; R1 = 2 * OP - LW; S1 = 2 * OP - HW; R05 = (OP + R1) / 2; S05 = (OP + S1) / 2
        R2 = OP + (HW - LW); S2 = OP - (HW - LW); R15 = (R1 + R2) / 2; S15 = (S1 + S2) / 2
        R3 = 2 * OP + (HW - 2 * LW); S3 = 2 * OP - (2 * HW - LW); R25 = (R2 + R3) / 2; S25 = (S2 + S3) / 2
        p = P[jh - 1]; Y = 15.5 * p
        o1, c1, o2, c2 = O1[jh - 1], C1[jh - 1], O1[jh - 2], C1[jh - 2]
        a1, b1 = O15[j], C15[j]; l2, c2m, h2 = L15[j - 1], C15[j - 1], H15[j - 1]; l3, c3m, h3 = L15[j - 2], C15[j - 2], H15[j - 2]
        # (级别, 止损级, 止盈级)，顺序同源码
        buyL = [(OP, S1, R1), (R05, S05, R15), (R1, OP, R2), (R15, R05, R25), (R2, R1, R3), (R25, R15, R3), (S1, S2, OP), (S05, S15, R05)]
        sellL = [(OP, R1, S1), (S05, R05, S15), (S1, OP, S2), (S15, S05, S25), (S2, S1, S3), (S25, S15, S3), (R1, R2, OP), (R05, R15, S05)]
        sig = None
        if o1 <= c1:
            for L, a, b in buyL:
                if o2 <= L and c2 >= L: sig = (1, a - Y, b + Y); break
        if sig is None and o1 >= c1:
            for L, a, b in sellL:
                if o2 >= L and c2 <= L: sig = (-1, a + Y, b - Y); break
        if sig is None and a1 <= b1:
            for L, a, b in buyL:
                if l3 <= L and c3m >= L and l2 <= L and c2m >= L: sig = (1, a - Y, b + Y); break
        if sig is None and a1 >= b1:
            for L, a, b in sellL:
                if h3 >= L and c3m <= L and h2 >= L and c2m <= L: sig = (-1, a + Y, b - Y); break
        if sig is None: continue
        d, sl, tp = sig; e = o[s]
        if not (d * (e - sl) > 0 and d * (tp - e) > 0): continue          # MT4 会拒单
        m, px, why = sim_fitful(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 30 * p, fri, 2880)
        out.append(rec(D, "mt4_7681_FitFul13", c, "H1", s, m, d, e, px, why)); free = m + 1
    return out


def X16783(D, c):
    """2MA Bunny Cross（MT5）：SMA5(加权价) 与 SMA20(加权价) 右移 3 根 交叉，平反向单并开新单（始终在场）。无止损止盈。"""
    B = bars(D, H); w = price(B, 6); f = sma(w, 5); s_ = sh(sma(w, 20), 3)
    buy = (sh(f) < sh(s_)) & (f > s_); sell = (sh(f) > sh(s_)) & (f < s_)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_16783_2MA_Bunny", "H1")


def X7619(D, c):
    """Plan X（M15）：服务器 11:15–14:59，上一根已收盘 M15 收盘 > 当天 11:00 那根 M15 收盘 + 25 点 → 买；< −20 点 → 卖。
    多空各一单，止损 25 点无止盈；浮盈 10 点后止损移到开仓价 +5，之后价格离止损 ≥ 10 点就上移 5 点。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; C = B["c"]
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    k = bar_index(D, B); km = np.maximum(k - 1, 0)
    c1 = np.where(k >= 1, C[km], np.nan); p1 = np.where(k >= 1, P[km], np.nan)
    bm = srv_min_of_day(B["t"]); bday = srv_day(B["t"])
    ref_s = pd.Series(C[bm == 11 * 60], index=bday[bm == 11 * 60]); ref_s = ref_s[~ref_s.index.duplicated()]
    ref = pd.Series(srv_day(t)).map(ref_s).to_numpy(float)
    mod = srv_min_of_day(t); win = (mod >= 11 * 60 + 15) & (mod < 15 * 60) & np.isfinite(p1) & np.isfinite(ref)
    out = []
    for d in (1, -1):
        sig = win & ((c1 > ref + 25 * p1) if d > 0 else (c1 < ref - 20 * p1))
        idx = np.flatnonzero(sig); free = 0
        while True:
            q = np.searchsorted(idx, free)
            if q >= len(idx): break
            s = idx[q]
            if s >= n - 1: break
            e = o[s]; p = p1[s]
            m, px, why = sim_planx(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 25 * p, 10 * p, 5 * p)
            out.append(rec(D, "mt4_7619_PlanX", c, "M15", s, m, d, e, px, why)); free = m + 1
    return out


def X1054(D, c):
    """gpfTCPivotLimit（MT5，TgtProfit=4）：前一服务器日枢轴。两根前 K 线 最低 < S2 或收盘 ≤ S2 且开盘 > S2，上一根收盘 ≥ S2 → 买，
    止损 S3 止盈 R2（不合法改 S2/R3）；空头对称在 R2，止损 R3 止盈 S2（不合法改 R2/S3）。空仓才开。"""
    B = bars(D, H); Bd = bars(D, DAY, SRV); O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]; nb = len(C)
    kd = np.searchsorted(Bd["t"], np.r_[B["t"][1:], B["t"][-1] + H], side="right") - 1 - 1   # 第 j+1 根所在服务器日的前一天
    ok = kd >= 0; kk = np.clip(kd, 0, None)
    hd, ld, cd = Bd["h"][kk], Bd["l"][kk], Bd["c"][kk]
    PP = (hd + ld + cd) / 3; R1 = 2 * PP - ld; S1 = 2 * PP - hd; R2 = PP + (R1 - S1); S2 = PP - (R1 - S1)
    R3 = hd + 2 * (PP - ld); S3 = ld - 2 * (hd - PP)
    opb = ok & ((sh(L) < S2) | (sh(C) <= S2)) & (sh(O) > S2) & (C >= S2)
    ops = ok & ((sh(Hh) > R2) | (sh(C) >= R2)) & (sh(O) < R2) & (C <= R2)
    ent = np.where(opb & ~ops, 1, np.where(ops & ~opb, -1, 0)); ent[:2] = 0

    def st(j, d, e):
        if d > 0:
            for sl, tp in ((S3[j], R2[j]), (S2[j], R3[j])):
                if sl < e and tp > e: return sl, tp, 0.0
        else:
            for sl, tp in ((R3[j], S2[j]), (R2[j], S3[j])):
                if sl > e and tp < e: return sl, tp, 0.0
        return np.nan, np.nan, np.nan
    return run_book(D, B, ent, np.zeros(nb, int), st, 0, c, "mt5_1054_gpfTCPivotLimit", "H1")


FUNCS = [X7863, X7610, X16849, X7616, X147, X7671, X7703, X7681, X16783, X7619, X1054]
