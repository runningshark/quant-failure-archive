# -*- coding: utf-8 -*-
"""第一百二十一轮 第 5 批：list_5.json 里能翻成规则的 EA。规则见 rules_5.md，全部 25 个的去留见 triage_5.json。"""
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


def cci_x(x, n):
    """MT4 CCI，任意价格序列。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


def stoch_main(hi, lo, c, k, sl):
    """Stochastic 主线（MT4/MT5 口径：slowing 为分子分母各自求和）。hi/lo 传 High/Low 或 Close/Close。"""
    hh, ll = rmax(hi, k), rmin(lo, k)
    num, den = rsum(c - ll, sl), rsum(hh - ll, sl)
    return 100 * num / np.where(den == 0, np.nan, den)


def bar_index(D, B):
    n = len(D["o"]); first = B["first"]
    return np.repeat(np.arange(len(first)), np.diff(np.r_[first, n]))


def srv_hour(t): return ((t + SRV) // H) % 24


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


def run_book_cap(D, B, ent, ex, coin, ea, tf, maxopen, maxhold=MAXHOLD_MIN):
    """无止损止盈：每个信号都开新单，但同方向同时持有的单数 < maxopen 才开；反向信号（ex）全部平。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1); openx = {1: [], -1: []}
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]; d = int(ent[j])
        openx[d] = [m for m in openx[d] if m > s]
        if len(openx[d]) >= maxopen: continue
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        m, px, why = sim(o, h, l, s, cap, d, o[s], 0.0, 0.0, 0.0, 0, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); openx[d].append(m)
    return out


# ---------------- 各 EA ----------------
@njit(cache=False)
def _grail(o, h, l, c, first, madir, ph, pl, P, cap_total, maxhold):
    """GrailExpertMA 分钟级状态机。返回 (s, m, d, e, px, why) 数组。"""
    nb = len(first); n = len(o)
    S = []; M = []; Dd = []; E = []; X = []; W = []
    HE = 0.0; LE = 0.0; inpos = False; free = 0
    for k in range(8, nb - 1):
        p = P[k]
        if not np.isfinite(p) or not np.isfinite(ph[k]): continue
        thr = 5 * p; tpd = 20 * p; sld = 50 * p
        a = first[k]; b = first[k + 1]
        # 新 K 线第一笔：清掉离新的 6 根高低点太远的旧进场线
        if HE + thr + tpd > ph[k]: HE = 0.0
        if LE - thr - tpd < pl[k]: LE = 0.0
        if a < free: HE = 0.0; LE = 0.0
        hi = h[a]; lo = l[a]
        for m in range(a + 1, b):
            if m >= n - 1: break
            hi = max(hi, h[m]); lo = min(lo, l[m])
            if m < free:
                HE = 0.0; LE = 0.0; continue
            if lo < pl[k]:
                LE = lo + thr + tpd
                if ph[k] - lo < 2 * thr + tpd: LE = 0.0
            if hi > ph[k]:
                HE = hi - thr - tpd
                if hi - pl[k] < 2 * thr + tpd: HE = 0.0
            d = 0
            if c[m] < HE and HE != 0 and madir[k] == 1: d = 1
            if c[m] > LE and LE != 0 and madir[k] == -1: d = -1
            if d == 0: continue
            s = m + 1; e = o[s]; sl = e - d * sld; tp = e + d * tpd
            cap = min(s + maxhold, n); mx = cap; px = o[min(cap, n - 1)]; why = 0
            for q in range(s, cap):
                if d > 0:
                    if l[q] <= sl: mx = q; px = sl if o[q] > sl else o[q]; why = 1; break
                    if h[q] >= tp: mx = q; px = tp if o[q] < tp else o[q]; why = 2; break
                else:
                    if h[q] >= sl: mx = q; px = sl if o[q] < sl else o[q]; why = 1; break
                    if l[q] <= tp: mx = q; px = tp if o[q] > tp else o[q]; why = 2; break
            if mx >= n: mx = n - 1; px = o[n - 1]
            S.append(s); M.append(mx); Dd.append(d); E.append(e); X.append(px); W.append(why)
            free = mx + 1; HE = 0.0; LE = 0.0
    return S, M, Dd, E, X, W


def X9500(D, c):
    """GrailExpertMAV1.0（H1）：EMA14(典型价) 上一根比前两根高 2 点以上 → 只做多；
    本根冲破前 6 根最高后回落到 (本根最高 − 25 点) 以下就买，止盈 20、止损 50。空头对称。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Pk = sh(P)            # 第 k 根用第 k−1 根收盘时的 ATR
    ma_ = ema(price(B, 5), 14); m1, m2 = sh(ma_), sh(ma_, 2)
    madir = np.where(m1 > m2 + 2 * Pk, 1, np.where(m1 < m2 - 2 * Pk, -1, 0)).astype(np.int64)
    ph = sh(rmax(B["h"], 6)); pl = sh(rmin(B["l"], 6))
    S, M, Dd, E, X, W = _grail(D["o"], D["h"], D["l"], D["c"], B["first"], madir, ph, pl, Pk, len(D["o"]), MAXHOLD_MIN)
    return [rec(D, "mt4_9500_GrailExpertMA", c, "H1", s, m, d, e, px, w) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X20881(D, c):
    """EA Stochastic（MT5）：Stoch(5,3,3) 主线，本根和前两根都 < 80 且不都 > 20 → 买；都 > 20 且不都 < 80 → 卖。
    止损 50、止盈 150、移动 15 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; st = stoch_main(B["h"], B["l"], B["c"], 5, 3); s2 = sh(st, 2)
    buy = (st < 80) & (s2 < 80); sell = (st > 20) & (s2 > 20)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 150, 15), 1, c, "mt5_20881_EA_Stochastic", "H1")


def X8192(D, c, thr=120):
    """Kloss_：CCI(10,加权价) < −120、Stoch(5,3,3) 主线 < 25、收盘 > EMA5(加权价) → 平空、买（同向最多 3 单）；对称卖。无止损止盈。"""
    B = bars(D, H); wp = price(B, 6); ma_ = ema(wp, 5); cc = cci_x(wp, 10); st = stoch_main(B["h"], B["l"], B["c"], 5, 3)
    buy = (cc < -thr) & (st < 25) & (B["c"] > ma_); sell = (cc > thr) & (st > 75) & (B["c"] < ma_)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book_cap(D, B, ent, ex, c, "mt4_8192_Kloss", "H1", 3)


def X8573(D, c):
    """汇率规律性策略：每天服务器 09:00 在开盘价 ±20 点挂买入止损/卖出止损，止损离挂单时价格 500 点、止盈 20 点，
    服务器 02:00 撤单并平仓。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    for day in range(int(t[0] // DAY) + 1, int(t[-1] // DAY)):
        T0 = day * DAY + 7 * H; T1 = (day + 1) * DAY                      # 服务器 09:00 → 次日 02:00
        s0 = np.searchsorted(t, T0); s1 = min(np.searchsorted(t, T1), len(o) - 1)
        if s0 >= len(t) or t[s0] >= T0 + H or s1 <= s0: continue
        jh = np.searchsorted(Bh["t"], T0, side="right") - 2
        if jh < 0 or not np.isfinite(P[jh]): continue
        p = P[jh]; e0 = o[s0]
        for d in (1, -1):
            L = e0 + d * 20 * p; seg = slice(s0, s1)
            hit = np.flatnonzero(h[seg] >= L) if d > 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            sl = e0 - d * 500 * p; tp = e + d * 20 * p
            m, px, why = sim(o, h, l, m0, s1, d, e, sl, tp, 0.0, 0, True)
            out.append(rec(D, "mt4_8573_TimePattern", c, "H1", m0, m, d, e, px, why))
    return out


def X7658(D, c):
    """Binario_3：EMA144(最高价)/EMA144(最低价) 通道。收盘在通道内时挂 买入止损 = 上轨+25 点、卖出止损 = 下轨−25 点，
    挂单每根跟着通道移动；成交后止损 = 另一条轨（只往有利方向移），止盈 = 轨 ± 875 点，移动止损 850 点。多空两本账。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mh = ema(B["h"], 144); ml = ema(B["l"], 144)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); C = B["c"]; out = []
    for d in (1, -1):
        j = 150; pending = False
        while j < nb - 1:
            p = P[j]
            if not np.isfinite(p): j += 1; continue
            if not pending:
                if ml[j] < C[j] < mh[j]: pending = True
                j += 1; continue
            # 挂单在第 j+1 根有效，价位用第 j 根收盘的通道
            L = mh[j] + 25 * p if d > 0 else ml[j] - 25 * p
            a, b = first[j + 1], (first[j + 2] if j + 2 < nb else n)
            hit = np.flatnonzero(h[a:b] >= L) if d > 0 else np.flatnonzero(l[a:b] <= L)
            if not len(hit): j += 1; continue
            m0 = a + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0]); pe = p
            if d > 0: sl, tp = ml[j] - p, mh[j] + 875 * p
            else: sl, tp = mh[j] + p, ml[j] - 875 * p
            cap_all = min(m0 + MAXHOLD_MIN, n); s = m0; k = j + 1; done = False; first_seg = True
            while True:
                segend = min(first[k + 1] if k + 1 < nb else n, cap_all)
                m, px, why = sim(o, h, l, s, segend, d, e, sl, tp, 850 * pe, 1, first_seg)
                first_seg = False
                if why != 0 or segend >= cap_all or k + 1 >= nb:
                    out.append(rec(D, "mt4_7658_Binario", c, "H1", m0, m, d, e, px, why, fin=TAKER)); done = True; break
                # 第 k 根收盘：止损跟随另一条轨（只往有利方向），止盈同时改成新的轨 ± 875 点
                if np.isfinite(P[k]):
                    if d > 0 and ml[k] - P[k] > sl: sl, tp = ml[k] - P[k], mh[k] + 875 * P[k]
                    if d < 0 and mh[k] + P[k] < sl: sl, tp = mh[k] + P[k], ml[k] - 875 * P[k]
                s = segend; k += 1
            pending = False
            j = int(np.searchsorted(first, m, side="right") - 1)          # 平仓所在那根收盘后再看是否挂新单
            if j < 0: j = 0
    return out


def X7882(D, c):
    """ichimok2005：开盘价从先行 B 下方到上方、之后两根阳线都在先行 B 上方 → 买信号（持续到出现卖信号）；对称卖。
    信号翻转时平旧单开新单，止损 30、止盈 60；同方向止损止盈后要等反向信号。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    sb = sh((rmax(B["h"], 52) + rmin(B["l"], 52)) / 2, 26)
    buy = (sh(O, 2) < sh(sb, 2)) & (sh(O) > sh(sb)) & (sh(C) > sh(sb)) & (O > sb) & (C > sb) & (sh(C) > sh(O)) & (C > O)
    sell = (sh(O, 2) > sh(sb, 2)) & (sh(O) < sh(sb)) & (sh(C) < sh(sb)) & (O < sb) & (C < sb) & (sh(C) < sh(O)) & (C < O)
    raw = np.where(sell, -1, np.where(buy, 1, 0))
    sig = pd.Series(np.where(raw != 0, raw, np.nan)).ffill().fillna(0).to_numpy().astype(int)
    flip = (sig != 0) & (sig != sh(sig.astype(float)))
    flip[0] = sig[0] != 0
    ent = np.where(flip, sig, 0); ent[:100] = 0
    ex = np.where(flip & (sig == -1), 1, np.where(flip & (sig == 1), -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 30, 60, 0), 0, c, "mt4_7882_ichimok2005", "H1")


def X275(D, c):
    """Bobsley（MT5，源码数组没设成时间序列，按字面）：SMA76 连升两根、收盘 > 两根前的 SMA、
    Stoch(5,3,3,收盘/收盘) 前一根 > 本根、两根前 < 30 → 买；对称卖（>70）。止损 35、止盈 70 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; ma_ = sma(C, 76); st = stoch_main(C, C, C, 5, 3)
    buy = (sh(ma_, 2) < sh(ma_)) & (sh(ma_) < ma_) & (C > sh(ma_, 2)) & (sh(st) > st) & (sh(st, 2) < 30)
    sell = (sh(ma_, 2) > sh(ma_)) & (sh(ma_) > ma_) & (C < sh(ma_, 2)) & (sh(st) < st) & (sh(st, 2) > 70)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:90] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 35, 70, 0), 0, c, "mt5_275_Bobsley", "H1")


def X1814(D, c):
    """MA（MT5）：新 K 线开盘，EMA57 与 LWMA3（当前值用开盘价）都连升两根、上一根收盘 > 上一根 EMA57、
    当前 EMA57 > 当前 LWMA3 → 买；全反 → 卖。止损止盈各 100 点。反向信号只平仓（净额账户），下一根才可能反手。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]; a = 2 / 58
    E = ema(C, 57); e0 = a * O + (1 - a) * sh(E)
    LW = lwma(C, 3); lw0 = (3 * O + 2 * sh(C) + sh(C, 2)) / 6
    buy = (e0 > sh(E)) & (sh(E) > sh(E, 2)) & (lw0 > sh(LW)) & (sh(LW) > sh(LW, 2)) & (sh(C) > sh(E)) & (e0 > lw0)
    sell = (e0 < sh(E)) & (sh(E) < sh(E, 2)) & (lw0 < sh(LW)) & (sh(LW) < sh(LW, 2)) & (sh(C) < sh(E)) & (e0 < lw0)
    b1, s1 = at_open(buy), at_open(sell)
    ent = np.where(b1, 1, np.where(s1, -1, 0)); ent[:70] = 0
    ex = np.where(s1, 1, np.where(b1, -1, 0))
    return run_book2(D, B, ent, ex, stopsP(P, 100, 100, 0), 0, c, "mt5_1814_MA", "H1", reent_same=False)


def X8936(D, c, pips=50):
    """TST（按 5 位报价 ÷10）：本根 K 线里价格低于开盘、且比本根最高低 50 点 → 买；高于开盘且比本根最低高 50 点 → 卖。
    每根最多一单，不查持仓（允许多单）。止损 50、止盈 10 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Pk = sh(P)
    o, h, l, cl = D["o"], D["h"], D["l"], D["c"]; bi = bar_index(D, B)
    hi = pd.Series(h).groupby(bi).cummax().to_numpy(); lo = pd.Series(l).groupby(bi).cummin().to_numpy()
    ob = B["o"][bi]; pp = Pk[bi]
    bm = (ob - cl > 0) & (hi - cl > pips * pp); sm = (cl - ob > 0) & (cl - lo > pips * pp)
    anym = (bm | sm) & np.isfinite(pp)
    idx = np.flatnonzero(anym); out = []
    if not len(idx): return out
    firsts = idx[np.r_[True, bi[idx][1:] != bi[idx][:-1]]]
    n = len(o)
    for m in firsts:
        s = m + 1
        if s >= n - 1: break
        d = 1 if bm[m] else -1; p = pp[m]; e = o[s]
        mm, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 10 * p, 0.0, 0, False)
        out.append(rec(D, "mt4_8936_TST", c, "H1", s, mm, d, e, px, why))
    return out


def X7828(D, c):
    """JK sinkhro：服务器 21:00 开盘，前 17 根 H1 里阴线多于阳线 → 买，阳线多 → 卖（逆势）。
    止损 82、浮盈 36 点平（止盈）、移动 30 点。不查持仓，每天一单可重叠。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    dn = rsum((O > C).astype(float), 17); up = rsum((O < C).astype(float), 17)
    hr = srv_hour(B["t"])
    ok = (hr == 20)                                   # 第 j 根是服务器 20:00 那根，第 j+1 根（21:00）开盘进
    ent = np.where(ok & (dn > up), 1, np.where(ok & (dn < up), -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 82, 36, 30), 1, c, "mt4_7828_JK_sinkhro", "H1", overlap=True)


FUNCS = [X9500, X20881, X8192, X8573, X7658, X7882, X275, X1814, X8936, X7828]
