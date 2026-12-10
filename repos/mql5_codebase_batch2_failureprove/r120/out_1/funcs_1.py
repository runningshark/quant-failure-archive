# -*- coding: utf-8 -*-
"""第一百二十轮 第 1 批：list_1.json 里能翻成规则的 EA。规则见 rules_1.md，全部 25 个的去留见 triage_1.json。"""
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


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def last_closed(t_big, T, ms):
    """在时刻 T（毫秒）已经收盘的最近一根大周期 K 线下标（开盘时间 ≤ T−ms）。"""
    return np.searchsorted(t_big, T - ms, side="right") - 1


def run_book2(D, B, ent, ex, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, reent_same=True, alternate=False):
    """同 eng.run_book（单仓），多两个开关：reent_same=False 时信号平仓那分钟不能再开新单（要等下一根）；
    alternate=True 时开仓方向必须和上一笔相反（第一笔不限）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0; last = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j])
        if alternate and d == last: continue
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); last = d
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


@njit(cache=False)
def sim_cx(o, h, l, c, s, cap, d, e, sl, tp, trail, fl, thr):
    """同 sim 的 mode 1（普通移动止损），另加：fl[m]=1 的分钟里浮盈（按分钟收盘）> thr 就按收盘价平（原因 0）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if trail > 0 and h[m] - e > trail and h[m] - trail > sl: sl = h[m] - trail
            if fl[m] and c[m] - e > thr: return m, c[m], 0
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if trail > 0 and e - l[m] > trail and (sl <= 0 or l[m] + trail < sl): sl = l[m] + trail
            if fl[m] and e - c[m] > thr: return m, c[m], 0
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def minute_flags(D, B, barcond):
    """barcond[k]=True（第 k 根收盘满足）→ 第 k+1 根里的每一分钟标 1。"""
    n = len(D["o"]); first = B["first"]; nb = len(first)
    bar_of_min = np.repeat(np.arange(nb), np.diff(np.r_[first, n]))
    act = np.r_[False, barcond[:-1].astype(bool)]
    return act[bar_of_min]


# ---------------- 各 EA ----------------
def X8215(D, c):
    """MasterMind 2：Stoch(100,3,3,SMMA,收盘/收盘) 信号线 <3 且 WPR(100) < −99.9 买；>97 且 > −0.1 卖；反向信号平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    hh, ll = rmax(C, 100), rmin(C, 100)
    main = 100 * rsum(C - ll, 3) / np.where(rsum(hh - ll, 3) == 0, np.nan, rsum(hh - ll, 3))
    sig = smma(main, 3); w = wpr(B, 100)
    buy = (sig < 3) & (w < -99.9); sell = (sig > 97) & (w > -0.1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:110] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 2000, 0, 0), 0, c, "mt4_8215_MasterMind2", "H1")


def X8068(D, c):
    """gpfTCPivotLimit（TgtProfit=1）：前一服务器日的枢轴点，前一根冲过 R1 又收回 → 卖（止损 R2、止盈 S1）；对称买。移动止损 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV)
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    T = B["t"] + H                                         # 第 j+1 根开盘 = 决策时刻
    kd = np.searchsorted(Bd["t"], T - H, side="right") - 2  # 含 (T−1h) 的服务器日的前一天
    ok = kd >= 0; kk = np.clip(kd, 0, None)
    hd, ld, cd = Bd["h"][kk], Bd["l"][kk], Bd["c"][kk]
    pp = (hd + ld + cd) / 3; r1 = 2 * pp - ld; s1 = 2 * pp - hd; r2 = pp + (r1 - s1); s2 = pp - (r1 - s1)
    sell = ok & ((sh(Hh) > r1) | (sh(C) >= r1)) & (sh(O) < r1) & (C <= r1)
    buy = ok & ((sh(L) < s1) | (sh(C) <= s1)) & (sh(O) > s1) & (C >= s1)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:30] = 0

    def st(j, d, e):
        sl, tp = (s2[j], r1[j]) if d > 0 else (r2[j], s1[j])
        if d * (e - sl) <= 0 or d * (tp - e) <= 0: return np.nan, np.nan, np.nan   # 止损止盈在错误一侧，MT4 拒单
        return sl, tp, 30 * P[j]
    return run_book(D, B, ent, np.zeros_like(ent), st, 1, c, "mt4_8068_gpfTCPivotLimit", "H1")


def X8394(D, c):
    """EMA CROSS：Crossed(长 EMA60, 短 EMA5)——长线上穿短线（即 EMA5 下穿 EMA60）买，反之卖（源码就是这样，反向）。止损 30 止盈 20。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; s5, l60 = ema(B["c"], 5), ema(B["c"], 60)
    dn = (l60 > s5) & (sh(l60) <= sh(s5)); up = (l60 < s5) & (sh(l60) >= sh(s5))
    ent = np.where(dn, 1, np.where(up, -1, 0)); ent[:100] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 20, 50), 1, c, "mt4_8394_EMA_CROSS", "H1")


def gandalf_target(C, n=24, a=0.18, b=0.18):
    lm, sm = lwma(C, n), sma(C, n)
    t = (6 * lm - 6 * sm) / (n - 1); s = 4 * sm - 3 * lm - t
    N = len(C)
    for k in range(n - 1, 0, -1):            # shift k → 下标 j+1−k
        idx = np.arange(N) + 1 - k
        Ck = np.where(idx >= 0, C[np.clip(idx, 0, None)], np.nan)
        s_new = a * Ck + (1 - a) * (s + t)
        t = b * (s_new - s) + (1 - b) * t; s = s_new
    return s + t


def X8779(D, c):
    """Gandalf_PRO（H4）：Holt 双指数平滑（24 根，0.18/0.18）预测值 > 现价 + 15 点 → 买，止盈 = 预测值、止损 62 点；空头对称。多空两本账。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; tg = gandalf_target(B["c"])
    out = []
    for d in (1, -1):
        ent = np.full(len(tg), d); ent[:40] = 0; ent[~np.isfinite(tg)] = 0

        def st(j, dd, e):
            p = P[j]
            if not np.isfinite(p) or dd * (tg[j] - e) <= 15 * p: return np.nan, np.nan, np.nan
            return e - dd * 62 * p, tg[j], 0.0
        out += run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt4_8779_Gandalf_PRO", "H4")
    return out


def X8117(D, c):
    """Forex Profit：EMA10/25/50（中价）+ 抛物线。止损 30 止盈 50 移动 10；EMA10 拐头且浮盈超过 10 点（空 5 点）平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4)
    e10, e25, e50 = ema(md, 10), ema(md, 25), ema(md, 50); sar = psar(B["h"], B["l"], 0.02, 0.2); C = B["c"]
    buy = (e10 > e25) & (e10 > e50) & (sh(e10) <= e50) & (sar < C)
    sell = (e10 < e25) & (e10 < e50) & (sh(e10) >= e50) & (sar > C)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    flL = minute_flags(D, B, e10 < sh(e10)); flS = minute_flags(D, B, e10 > sh(e10))
    o, h, l, cc = D["o"], D["h"], D["l"], D["c"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at or not np.isfinite(P[j]): continue
        d = int(ent[j]); e = o[s]; p = P[j]
        m, px, why = sim_cx(o, h, l, cc, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 30 * p, e + d * 50 * p, 10 * p,
                            flL if d > 0 else flS, (10 if d > 0 else 5) * p)
        out.append(rec(D, "mt4_8117_ForexProfit", c, "H1", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


def X8462(D, c):
    """SimpleTrade：每根新 K 线开盘先平掉旧单，再按 开盘 > 3 根前开盘 买、否则卖；止损 120 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]
    cond = np.where(O > sh(O, 3), 1, np.where(O <= sh(O, 3), -1, 0))
    ent = np.r_[cond[1:], 0]; ent[:20] = 0                 # at_open：第 j 根开盘的条件放到 j−1
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 120, 0, 0), 0, c, "mt4_8462_SimpleTrade", "H1", maxhold=60)


def X7262(D, c):
    """e-TurboFx：连续 3 根阴线且实体逐根变大 → 买（反转）；3 根阳线实体逐根变大 → 卖。止损 70 止盈 120。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]; body = np.abs(C - O)
    bear = (C < O) & (sh(C) < sh(O)) & (sh(C, 2) < sh(O, 2)); bull = (C > O) & (sh(C) > sh(O)) & (sh(C, 2) > sh(O, 2))
    grow = (body > sh(body)) & (sh(body) > sh(body, 2))
    ent = np.where(bear & grow, 1, np.where(bull & grow, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 70, 120, 0), 0, c, "mt4_7262_e-TurboFx", "H1")


def X8490(D, c):
    """Bull vs Medved（H4，服务器时间对齐）：每根 H4 开盘后 5 分钟内看前 3 根形态，挂限价单（买 = 开盘 − 16 点，卖 = 开盘 + 20 点），
    止损止盈 = 开盘价 ∓/± 0.8 × 前一根实体；挂单到下一根 H4 开盘撤。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; O, C = B["o"], B["c"]; first = B["first"]; nb = len(first)
    out = []; free_at = 0
    for k in range(20, nb):
        s0 = first[k]
        if s0 < free_at: continue
        p = P[k - 1]
        if not np.isfinite(p): continue
        O1, C1, O2, C2, O3, C3 = O[k - 1], C[k - 1], O[k - 2], C[k - 2], O[k - 3], C[k - 3]
        isbull = (C3 > O2) and (C2 - O2 >= 10 * p) and (C1 - O1 >= 75 * p)
        isbad = (C3 - O3 >= 10 * p) and (C2 - O2 >= 10 * p) and (C1 - O1 >= 75 * p)
        iscool = (O2 - C2 >= 20 * p) and (C2 <= O1) and (C1 > O2) and (C1 - O1 >= 0.4 * 75 * p)
        isbear = (O1 - C1 >= 75 * p)
        ref = o[s0]
        if (isbull and not isbad) or iscool:
            d = 1; L = ref - 16 * p; body = C1 - O1
        elif isbear:
            d = -1; L = ref + 20 * p; body = O1 - C1
        else:
            continue
        sl, tp = ref - d * 0.8 * body, ref + d * 0.8 * body
        if d * (L - sl) <= 0 or d * (tp - L) <= 0: continue      # 止损在限价另一侧：MT4 拒单
        s1 = first[k + 1] if k + 1 < nb else n
        hit = np.flatnonzero(l[s0:s1] <= L) if d > 0 else np.flatnonzero(h[s0:s1] >= L)
        if not len(hit): continue
        m0 = s0 + hit[0]; e = min(L, o[m0]) if d > 0 else max(L, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt4_8490_BullVsMedved", c, "H4", m0, m, d, e, px, why, fin=MAKER, tp_maker=True)); free_at = m + 1
    return out


def X8468(D, c):
    """与昨日趋势相反：服务器 07:00 开盘时，30 根前收盘 > 上一根收盘 → 买，否则卖；止损 50 止盈 10，最长持有 21 小时。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    hr_next = ((B["t"] + H + SRV) // H) % 24                 # 第 j+1 根的服务器小时
    sig = np.where(sh(C, 29) > C, 1, -1)
    ent = np.where(hr_next == 7, sig, 0); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 10, 0), 0, c, "mt4_8468_10pipsOpposite", "H1", maxhold=1260)


def X7750(D, c):
    """MA2CCI：SMA4/SMA8 交叉同时 CCI(4) 穿 0 → 进场，止损 1 倍 ATR(4)；反向均线交叉平仓（平仓那根不再开新单）。"""
    B = bars(D, H); C = B["c"]; f, s = sma(C, 4), sma(C, 8); cc = cci(B, 4); a4 = atr(B, 4)
    xd = (f < s) & (sh(f) >= sh(s)); xu = (f > s) & (sh(f) <= sh(s))
    sell = xd & (cc < 0) & (sh(cc) >= 0); buy = xu & (cc > 0) & (sh(cc) <= 0)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:25] = 0
    ex = np.where(xd, 1, np.where(xu, -1, 0))

    def st(j, d, e): return e - d * a4[j], 0.0, 0.0
    return run_book2(D, B, ent, ex, st, 0, c, "mt4_7750_MA2CCI", "H1", reent_same=False)


def X8031(D, c):
    """短期趋势（M15）：价格在 M15 和 H1 的 SMMA200(中价, 右移 8) 下方、离 M15 均线 ≤ 50 点，Stoch(14,3,3) 在 20 下方金叉 → 买；对称卖。
    止损 30 止盈 570 移动 200。每个信号单独开（源码不查持仓）。"""
    B = bars(D, 15 * MIN); Bh = bars(D, H); P = atr(B, 14) / PTS["M15"]; C = B["c"]
    ma1 = sh(smma(price(B, 4), 200), 8); ma2h = sh(smma(price(Bh, 4), 200), 8)
    k = last_closed(Bh["t"], B["t"] + 15 * MIN, H); okk = k >= 0; kk = np.clip(k, 0, None)
    ma2 = np.where(okk, ma2h[kk], np.nan); ch = np.where(okk, Bh["c"][kk], np.nan)
    mn, sg = stoch(B, 14, 3, 3)
    buy = (C < ma1) & (ch < ma2) & (ma1 - C <= 50 * P) & (sg < 20) & (mn < 20) & (sh(mn) < sg) & (mn > sg)
    sell = (C > ma1) & (ch > ma2) & (C - ma1 <= 50 * P) & (sg > 80) & (mn > 80) & (sh(mn) > sg) & (mn < sg)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:220] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 570, 200), 1, c, "mt4_8031_GetTrend", "M15", overlap=True)


def X9601(D, c):
    """MySystem：(Bulls+Bears)/2（上一根用加权价 EMA13，当前用收盘 EMA13）。前一根 > 当前 > 0 卖；当前 < 0 买。止损 60 止盈 86。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mid = (B["h"] + B["l"]) / 2
    pre = sh(mid - ema(price(B, 6), 13)); cur = mid - ema(B["c"], 13)
    ent = np.where((pre > cur) & (cur > 0), -1, np.where(cur < 0, 1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 60, 86, 0), 0, c, "mt4_9601_MySystem", "H1")


def ichimoku(B, t=19, k=60, sb=120):
    Hh, L = B["h"], B["l"]
    ts = (rmax(Hh, t) + rmin(L, t)) / 2; ks = (rmax(Hh, k) + rmin(L, k)) / 2
    sa = sh((ts + ks) / 2, k); sbb = sh((rmax(Hh, sb) + rmin(L, sb)) / 2, k)
    return ts, ks, sa, sbb


def X8959(D, c):
    """Elli：H1 一目均衡（19/60/120）多头排列 转换线>基准线>先行A>先行B、价格>基准线、转换线−基准线 > 20 点，
    且 +DI(10) 从 <6 跳到 >13（源码 M1，这里用 M5）→ 买；空头对称。止损 30 止盈 60。"""
    B = bars(D, 5 * MIN); Bh = bars(D, H); Ph = atr(Bh, 14) / PTS["H1"]
    _, pdi, mdi = adx(B, 10)
    ts, ks, sa, sbb = ichimoku(Bh)
    k = last_closed(Bh["t"], B["t"] + 5 * MIN, H); okk = k >= 0; kk = np.clip(k, 0, None)
    def m(x): return np.where(okk, x[kk], np.nan)
    TS, KS, SA, SB, PP = m(ts), m(ks), m(sa), m(sbb), m(Ph); C = B["c"]
    cf = np.abs(TS - KS) > 20 * PP
    buy = (TS > KS) & (KS > SA) & (SA > SB) & (C > KS) & (sh(pdi) < 6) & (pdi > 13) & cf
    sell = (TS < KS) & (KS < SA) & (SA < SB) & (C < KS) & (sh(mdi) < 6) & (mdi > 13) & cf
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:50] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(PP, 30, 60, 0), 0, c, "mt4_8959_Elli", "M5")


def X8324(D, c):
    """Sidus v1：均线差条件按 EURUSD 原意恒成立；RSI(67) < 59 → 买（止损 100 止盈 95）；RSI(97) > 60 → 卖（止损 69 止盈 17）。多空两本账，只在新 K 线开盘进。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r1, r2 = rsi(B["c"], 67), rsi(B["c"], 97)
    eb = np.where(r1 < 59, 1, 0); eb[:120] = 0
    es = np.where(r2 > 60, -1, 0); es[:120] = 0
    z = np.zeros(len(eb), int)
    return (run_book(D, B, eb, z, stopsP(P, 100, 95, 0), 0, c, "mt4_8324_Sidus", "H1")
            + run_book(D, B, es, z, stopsP(P, 69, 17, 0), 0, c, "mt4_8324_Sidus", "H1"))


def X7641(D, c):
    """Trade on qualified RSI（M5）：RSI(28) 连续 12 根 ≥55 → 卖，≤45 → 买；初始止损 11 点，之后每根新 K 线把止损移到 上一根收盘 ∓ 21 点（只往有利方向）。无止盈。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; C = B["c"]; r = rsi(C, 28)
    hi = rmin(r, 12) >= 55; lo = rmax(r, 12) <= 45
    ent = np.where(hi, -1, np.where(lo, 1, 0)); ent[:60] = 0
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); first = B["first"]; nb = len(first); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at or not np.isfinite(P[j]): continue
        d = int(ent[j]); e = o[s]; p = P[j]; sl = e - d * 11 * p; capall = min(s + MAXHOLD_MIN, n); kb = j + 1
        while True:
            a = max(s, first[kb]); b = min(first[kb + 1] if kb + 1 < nb else n, capall)
            m, px, why = sim(o, h, l, a, b, d, e, sl, 0.0, 0.0, 0, False)
            if why != 0 or b >= capall: break
            nsl = C[kb] - d * 21 * p                          # 下一根开盘时 Close[1] = 第 kb 根收盘
            if d * (nsl - sl) > 0: sl = nsl
            kb += 1
        out.append(rec(D, "mt4_7641_QualifiedRSI", c, "M5", s, m, d, e, px, why)); free_at = m + 1
    return out


def X138(D, c):
    """Puria 方法（MT5）：EMA5 在 LWMA75、LWMA85（最低价）上方、收盘在 EMA5 上方、MACD(15,26) 主线 > 0 → 买；对称卖。
    多空必须交替。止损 14 止盈 15。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    m5 = ema(C, 5); l75, l85 = lwma(B["l"], 75), lwma(B["l"], 85); mc = ema(C, 15) - ema(C, 26)
    buy = (m5 > l75) & (m5 > l85) & (C > m5) & (mc > 0)
    sell = (m5 < l75) & (m5 < l85) & (C < m5) & (mc < 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:90] = 0
    return run_book2(D, B, ent, np.zeros_like(ent), stopsP(P, 14, 15, 0), 0, c, "mt5_138_Puria", "H1", alternate=True)


FUNCS = [X8215, X8068, X8779, X8117, X8462, X7262, X8490, X8468, X7750, X8031, X9601, X8959, X8324, X7641, X138]
