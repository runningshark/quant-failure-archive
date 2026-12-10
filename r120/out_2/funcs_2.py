# -*- coding: utf-8 -*-
"""第 120 轮 第 2 批：25 个 MQL4/MQL5 EA 里可测的 19 个，翻成回测函数。规则见 rules_2.md，取舍见 triage_2.json。"""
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


def shb(x, k=1):
    """布尔数组右移 k 位（前面补 False）。"""
    return np.r_[np.zeros(k, bool), x[:-k]] if k > 0 else x


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def ao(B):
    md = price(B, 4); return sma(md, 5) - sma(md, 34)


def cci_fast(B, n):
    """与 eng.cci 同一定义，用滑窗算，快。"""
    tp = (B["h"] + B["l"] + B["c"]) / 3; m = sma(tp, n); out = np.full(len(tp), np.nan)
    if len(tp) >= n:
        w = np.lib.stride_tricks.sliding_window_view(tp, n)
        md = np.abs(w - w.mean(1, keepdims=True)).mean(1); out[n - 1:] = md
    return (tp - m) / (0.015 * np.where(out == 0, np.nan, out))


def adx_mt5(B, n):
    """MT5 自带 ADX.mq5：逐根 +DM/−DM/TR 的比值，再用 EMA(n) 平滑。"""
    h, l, c = B["h"], B["l"], B["c"]; ph, pl, pc = sh(h), sh(l), sh(c)
    dp = np.maximum(np.nan_to_num(h - ph), 0); dn = np.maximum(np.nan_to_num(pl - l), 0)
    dp2 = np.where(dp > dn, dp, 0.0); dn2 = np.where(dn > dp, dn, 0.0)
    trv = np.nan_to_num(np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)))
    pdi = np.where(trv != 0, 100 * dp2 / np.where(trv == 0, 1, trv), 0.0)
    mdi = np.where(trv != 0, 100 * dn2 / np.where(trv == 0, 1, trv), 0.0)
    PD, MD = ema(pdi, n), ema(mdi, n); s = PD + MD
    dx = np.where(s != 0, 100 * np.abs(PD - MD) / np.where(s == 0, 1, s), 0.0)
    return ema(dx, n), PD, MD


def fractal_centers(B):
    """经典 5 根分形：中间那根高（低）于左右各 2 根。返回按中心位置标记的布尔数组（用时要等右边 2 根收盘，自己右移 2）。"""
    Hh, L = B["h"], B["l"]; n = len(Hh); up = np.zeros(n, bool); dn = np.zeros(n, bool)
    if n > 4:
        x = slice(2, n - 2)
        up[x] = (Hh[x] > Hh[1:n - 3]) & (Hh[x] > Hh[0:n - 4]) & (Hh[x] > Hh[3:n - 1]) & (Hh[x] > Hh[4:n])
        dn[x] = (L[x] < L[1:n - 3]) & (L[x] < L[0:n - 4]) & (L[x] < L[3:n - 1]) & (L[x] < L[4:n])
    return up, dn


@njit(cache=False)
def sim2(o, h, l, s, cap, d, e, sl, tp, a, b, mode, skip_tp_first):
    """sim 的补充：mode 4 = 从开仓起一直跟踪（止损 = 最高价 − a，只上移）；mode 5 = 浮盈达到 a 后止损移到 开仓价 + d×b。"""
    for m in range(s, cap):
        first = skip_tp_first and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl or first else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if mode == 4:
                if h[m] - a > sl: sl = h[m] - a
            elif mode == 5:
                if h[m] - e >= a and sl < e + b: sl = e + b
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl or first else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if mode == 4:
                if sl <= 0 or l[m] + a < sl: sl = l[m] + a
            elif mode == 5:
                if e - l[m] >= a and (sl <= 0 or sl > e - b): sl = e - b
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_book2(D, B, ent, ex, stops, mode, coin, ea, tf, overlap=False, rev=True, maxhold=MAXHOLD_MIN):
    """同 eng.run_book；rev=False 时信号平仓后同一根的反向信号不立刻反手（要等下一根的信号）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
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
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if (why == 0 and rev) else m + 1
    return out


def manage(D, first, k, s, d, e, sl, tp, upd, cap, skip):
    """逐根管理一笔单：第 k 根内用 1 分钟线跑止损止盈；每根收盘调用 upd(k, sl, tp) → (sl, tp, 平仓?)，平仓在下一根开盘。"""
    o, h, l = D["o"], D["h"], D["l"]; nb = len(first); n = len(o)
    while True:
        end = min(first[k + 1] if k + 1 < nb else n, cap)
        m, px, why = sim(o, h, l, s, end, d, e, sl, tp, 0.0, 0, skip); skip = False
        if why != 0: return m, px, why
        if end >= cap or k + 1 >= nb: return m, px, 0
        sl, tp, x = upd(k, sl, tp)
        if x: return end, o[end], 0
        s = end; k += 1


# ---------------------------------------------------------------- 各 EA
def X8995(D, c):   # Fractal ZigZag Expert
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, L = B["h"], B["l"]; n = len(Hh); lev = 2; BIG = 10**9
    ent = np.zeros(n, int); trend = 2; FU = FD = 0.0; PU = PD = 0
    for j in range(2 * lev, n):
        k = j - lev; sk = BIG - k                      # 分形中心 k，右边 2 根到 j 才收盘确认；sk 模拟源码的 shift（越大越老）
        F = L[k]
        for i in range(1, lev + 1):
            if L[k + i] < L[k] or L[k - i] < L[k]: F = 0.0
        if F > 0:
            if FD != 0:
                if trend == 1:
                    if F < FD: trend = 2
                elif trend == 2:
                    if F > FD:
                        trend = 1
                        if PU >= PD: FU = 0.0; PU = 0
            FD = F; PD = sk
        F = Hh[k]
        for i in range(1, lev + 1):
            if Hh[k + i] > Hh[k] or Hh[k - i] > Hh[k]: F = 0.0
        if F > 0:
            if FU != 0:
                if trend == 1:
                    if F < FU:
                        trend = 2
                        if PD >= PU: FD = 0.0; PD = 0
                elif trend == 2:
                    if F > FU: trend = 1
            FU = F; PU = sk
        ent[j] = 1 if trend == 2 else -1
    ent[:30] = 0
    return run_book(D, B, ent, np.zeros(n, int), stopsP(P, 20, 25, 10), 1, c, "mt4_8995_FractalZigZag", "H1")


def X7718(D, c):   # AK47_A1
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4); n = len(md)
    jaw, teeth, lips = sh(smma(md, 13), 8), sh(smma(md, 8), 5), sh(smma(md, 5), 3)
    g = (lips - teeth >= 0.5 * P) & (teeth - jaw >= 0.5 * P) & (lips - jaw >= 0.5 * P)
    upc, dnc = fractal_centers(B)
    fru = shb(upc, 2) | shb(upc, 3); frl = shb(dnc, 2) | shb(dnc, 3)
    dem = demarker(B, 13); wv = -sh(wpr(B, 14), 1) / 100
    ok = g & (wv > 0.25) & (wv < 0.75)
    buy = ok & frl & (dem > 0.5); sell = ok & fru & (dem < 0.5) & ~buy
    tn = pd.to_datetime(np.r_[B["t"][1:], B["t"][-1]] + SRV, unit="ms")
    dok = (tn.dayofweek.to_numpy() <= 4) & (tn.dayofyear.to_numpy() > 7) & (tn.dayofyear.to_numpy() < 360)
    ent = np.where(buy & dok, 1, np.where(sell & dok, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros(n, int), stopsP(P, 0, 100, 50), 1, c, "mt4_7718_AK47", "H1")


def X8458(D, c):   # The MasterMind 3：每根 K 线前 5 分钟内价格创 30 根新低买、新高卖（WPR 26–30 全部到 −100 / 0）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    LL = sh(rmin(B["l"], 29), 1); HH = sh(rmax(B["h"], 29), 1)          # 前 29 根（加上当根 = 30 根窗口）
    nxt = np.r_[first[1:], n]; idx = first[:, None] + np.arange(5); valid = idx < nxt[:, None]; ic = np.minimum(idx, n - 1)
    lo = np.where(valid, l[ic], np.inf); hi = np.where(valid, h[ic], -np.inf)
    with np.errstate(invalid="ignore"):
        bh = lo < LL[:, None]; shh = hi > HH[:, None]
    mb = np.where(bh.any(1), bh.argmax(1), 99); ms = np.where(shh.any(1), shh.argmax(1), 99)
    em, ed, ep, ej = [], [], [], []
    for k in range(31, nb):
        if mb[k] == ms[k] or not np.isfinite(P[k - 1]): continue
        if mb[k] < ms[k]:
            m = first[k] + mb[k]; em.append(m); ed.append(1); ep.append(min(LL[k], o[m])); ej.append(k - 1)
        else:
            m = first[k] + ms[k]; em.append(m); ed.append(-1); ep.append(max(HH[k], o[m])); ej.append(k - 1)
    em = np.array(em, np.int64); ed = np.array(ed); ep = np.array(ep); E = len(em); out = []
    nopp = np.full(E, E); last = {1: E, -1: E}
    for i in range(E - 1, -1, -1):
        nopp[i] = last[-ed[i]]; last[ed[i]] = i
    i = 0
    while i < E:
        s, d, e = int(em[i]), int(ed[i]), float(ep[i]); p = P[ej[i]]
        k2 = nopp[i]; m2 = int(em[k2]) if k2 < E else n
        cap = min(m2, s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 2000 * p, 0.0, 0.0, 0, True)
        if why == 0 and cap == m2 and k2 < E:
            out.append(rec(D, "mt4_8458_MasterMind3", c, "H1", s, m2, d, e, float(ep[k2]), 0)); i = k2; continue
        out.append(rec(D, "mt4_8458_MasterMind3", c, "H1", s, m, d, e, px, why))
        i = int(np.searchsorted(em, m, side="right"))
    return out


def _macd_pattern_tp(Lw, Hw, j, e, d):
    """MacdPatternTrader v01 的止盈：从当前 K 线（低/高 = 开盘价）往回每 20 根一块，后一块更低（高）就继续往回，返回第一块不再创新的极值。"""
    def blk(x):
        lo_i, hi_i = j + 1 - x - 19, j + 1 - x
        if lo_i < 0: return np.nan
        seg = (Lw if d < 0 else Hw)[lo_i:min(hi_i, j) + 1]
        v = seg.min() if d < 0 else seg.max()
        if hi_i == j + 1: v = min(v, e) if d < 0 else max(v, e)
        return v
    x = 0
    while True:
        a, b = blk(x), blk(x + 20)
        if not (np.isfinite(a) and np.isfinite(b)): return np.nan
        if (d < 0 and a > b) or (d > 0 and a < b): x += 20
        else: return a


def X8188(D, c, thr_pts=45):   # MacdPatternTrader v01（4 小时）
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; C = B["c"]; Hh, Lw = B["h"], B["l"]; first = B["first"]; nb = len(first)
    mc = ema(C, 5) - ema(C, 13); e21 = ema(C, 21); o = D["o"]; n = len(o); out = []
    fmax = fmin = 0
    for j in range(60, nb - 1):
        p = P[j]
        if not np.isfinite(p): continue
        cur, last, l3 = mc[j], mc[j - 1], mc[j - 2]; thr = thr_pts * p
        sig = 0
        if cur > thr: fmax = 1
        if cur < 0: fmax = 0
        if cur < thr and cur < last and last > l3 and fmax == 1 and cur > 0 and l3 < thr: sig = -1; fmax = 0
        if cur < -thr: fmin = 1
        if cur > 0: fmin = 0
        if cur > -thr and cur < 0 and cur > last and last < l3 and fmin == 1 and l3 > -thr: sig = 1; fmin = 0
        if sig == 0: continue
        for d in ([-1] if sig < 0 else [1]):
            s = first[j + 1]; e = o[s]
            sl = (Hh[j - 5:j + 1].max() + 10 * p) if d < 0 else (Lw[j - 5:j + 1].min() - 10 * p)
            tp0 = _macd_pattern_tp(Lw, Hh, j, e, d)
            if not np.isfinite(tp0) or d * (tp0 - e) <= 0 or d * (e - sl) <= 0: continue
            def upd(k, sl_, tp_, d=d, e=e, tp0=tp0, p=p):
                if (d > 0 and C[k] > e21[k]) or (d < 0 and C[k] < e21[k]):
                    t2 = e + d * 0.5 * p; return sl_, (min(tp0, t2) if d > 0 else max(tp0, t2)), False
                return sl_, tp0, False
            m, px, why = manage(D, first, j + 1, s, d, e, sl, tp0, upd, min(s + MAXHOLD_MIN, n), False)
            out.append(rec(D, "mt4_8188_MacdPatternTrader01", c, "H4", s, m, d, e, px, why))
    return out


def X7867(D, c):   # MACDCCI（源码文件名 DoubleUp）
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; cc = cci_fast(B, 8); mm = ema(B["c"], 13) - ema(B["c"], 33)
    n = len(cc); ent = np.zeros(n, int); ex = np.zeros(n, int); buy = sell = False
    for j in range(40, n):
        if not (np.isfinite(cc[j]) and np.isfinite(P[j])): continue
        thr = 2.3 * P[j]
        if cc[j] > 230 and mm[j] > thr: sell, buy = True, False
        elif cc[j] < -230 and mm[j] < -thr: buy, sell = True, False
        if buy and cc[j] < 230: ent[j] = 1; ex[j] = -1; buy = False
        if sell and cc[j] < -230: ent[j] = -1; ex[j] = 1; sell = False
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7867_MACDCCI", "M5")


def X8225(D, c, thr_pts=45):   # MacdPatternTrader v04 双顶（源码只有卖出能触发）
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; mc = ema(B["c"], 5) - ema(B["c"], 13); n = len(mc)
    ent = np.zeros(n, int); stops_ = 0; max1 = 0.0; oks = 0
    for j in range(40, n):
        p = P[j]
        if not np.isfinite(p): continue
        cur, last, l3 = mc[j], mc[j - 1], mc[j - 2]; thr = thr_pts * p
        if cur > thr and cur < last and last > l3 and stops_ == 0: max1 = last; stops_ = 1
        if cur < thr: stops_ = 0; max1 = 0.0
        if stops_ == 1 and cur > thr and cur < last and last > l3 and last < max1: oks = 1
        if cur < thr: oks = 0
        if oks == 1: ent[j] = -1; oks = 0; max1 = 0.0
    return run_book(D, B, ent, np.zeros(n, int), stopsP(P, 100, 300, 0), 0, c, "mt4_8225_MacdPatternTrader04", "H4", overlap=True)


def X7263(D, c):   # e-TurboFx
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bd = B["c"] - B["o"]; ab = np.abs(bd); n = len(bd)
    grow = (ab > sh(ab)) & (sh(ab) > sh(ab, 2))
    buy = (bd < 0) & (sh(bd) < 0) & (sh(bd, 2) < 0) & grow
    sell = (bd > 0) & (sh(bd) > 0) & (sh(bd, 2) > 0) & grow
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros(n, int), stopsP(P, 70, 120, 0), 0, c, "mt4_7263_eTurboFx", "H1")


def X7801(D, c):   # True Scalper Profit Lock
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; e3, e7 = ema(C, 3), ema(C, 7); r = sh(rsi(C, 2), 1)
    buy = (e3 > e7 + P) & (r < 50); sell = (e3 < e7 - P) & (r > 50) & ~buy
    sig = np.where(buy, 1, np.where(sell, -1, 0)); sig[:30] = 0; sig[~np.isfinite(P)] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []
    cand = np.flatnonzero(sig != 0); ci = 0; pend = None
    while True:
        if pend is not None:
            s, d, jj, kE = pend; pend = None
        else:
            while ci < len(cand) and cand[ci] + 1 < nb and first[cand[ci] + 1] < (out[-1]["m"] + 1 if out else 0): ci += 1
            if ci >= len(cand) or cand[ci] + 1 >= nb: break
            jj = cand[ci]; d = int(sig[jj]); kE = jj + 1; s = first[kE]
        e = o[s]; p = P[jj]
        capA = first[kE + 101] if kE + 101 < nb else n; cap = min(capA, s + MAXHOLD_MIN, n)
        m, px, why = sim2(o, h, l, s, cap, d, e, e - d * 90 * p, e + d * 44 * p, 25 * p, 3 * p, 5, False)
        out.append(rec(D, "mt4_7801_TrueScalperProfitLock", c, "H1", s, m, d, e, px, why))
        if why == 0 and cap == capA and capA < n:          # 持仓满 101 根：平仓并立刻反向开单
            pend = (capA, -d, kE + 100, kE + 101)
    return out


def X8452(D, c):   # Robot_MACD_12.26.9
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m, s = macd(B["c"], 12, 26, 9); n = len(m)
    xu = (m > s) & (sh(m) < sh(s)); xd = (m < s) & (sh(m) > sh(s))
    ent = np.where(xu & (m < 0) & (s < 0), 1, np.where(xd & (m > 0) & (s > 0), -1, 0)); ent[:40] = 0
    ex = np.where(xd, 1, np.where(xu, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 300, 0), 0, c, "mt4_8452_RobotMACD", "H1")


def X8040(D, c):   # 4 SMA（30 分钟）
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; md = price(B, 4)
    s5, s20, s40, s60 = sma(md, 5), sma(md, 20), sma(md, 40), sma(md, 60)
    buy = (s5 > s20) & (s20 > s40) & (s40 - s60 >= P) & (sh(s40) <= s60)
    sell = (s5 < s20) & (s20 < s40) & (s60 - s40 >= P) & (sh(s40) >= s60)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(s40 <= s60, 1, np.where(s40 >= s60, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 50, 50, 11), 1, c, "mt4_8040_4SMA", "M30", overlap=True)


def X8586(D, c):   # ACB1：前一天日线突破
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    Bd = bars(D, DAY, SRV); fd = Bd["first"]; nd = len(fd); B4 = bars(D, 4 * H, SRV); r4 = B4["h"] - B4["l"]; out = []
    k = 1; f = 0
    while k < nd:
        s1 = fd[k + 1] if k + 1 < nd else n; s0 = max(fd[k], f)
        if s0 >= s1: k += 1; continue
        Hp, Lp, Cp = Bd["h"][k - 1], Bd["l"][k - 1], Bd["c"][k - 1]; mid = (Hp + Lp) / 2; R = Hp - Lp
        if Cp > mid: d, lvl = 1, Hp; hit = np.flatnonzero(h[s0:s1] > lvl)
        elif Cp < mid: d, lvl = -1, Lp; hit = np.flatnonzero(l[s0:s1] < lvl)
        else: k += 1; continue
        if not len(hit): k += 1; continue
        m0 = s0 + hit[0]; e = max(lvl, o[m0]) if d > 0 else min(lvl, o[m0])
        k4 = np.searchsorted(B4["t"], t[m0], side="right") - 2
        if k4 < 0: f = m0 + 1; continue
        sl = Lp if d > 0 else Hp; tp = e + d * 0.8 * R
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 10 * r4[k4], 1, True)
        out.append(rec(D, "mt4_8586_ACB1", c, "D1", m0, m, d, e, px, why))
        f = m + 1; k = max(k, int(np.searchsorted(fd, f, side="right")) - 1)
    return out


def X7712(D, c):   # 5_8 MACross
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]; n = len(C)
    E5 = ema(C, 5); a = 2 / 6; f2 = sh(E5); f1 = f2 + a * (O - f2)      # 快线左移 1 根：新 K 线开盘时 = 把开盘价当收盘价算的 EMA5
    E8 = ema(O, 8); s1, s2 = sh(E8), sh(E8, 2)
    up = (f1 > s1) & (f2 < s2); dn = (f1 < s1) & (f2 > s2)
    ent = np.where(at_open(up), 1, np.where(at_open(dn), -1, 0)); ent[:20] = 0
    ex = np.where(at_open(dn), 1, np.where(at_open(up), -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 40, 0), 0, c, "mt4_7712_5_8MACross", "H1")


def X123(D, c):    # MT5 简单均线 + ADX
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; ma_ = ema(C, 8); ax, pdi, mdi = adx_mt5(B, 8); n = len(C)
    buy = (ma_ > sh(ma_)) & (sh(ma_) > sh(ma_, 2)) & (sh(C) > sh(ma_)) & (ax > 22) & (pdi > mdi)
    sell = (ma_ < sh(ma_)) & (sh(ma_) < sh(ma_, 2)) & (sh(C) < sh(ma_)) & (ax > 22) & (pdi < mdi)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0; ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book2(D, B, ent, ex, stopsP(P, 30, 100, 0), 0, c, "mt5_123_MA_ADX", "H1", rev=False)


def X7704(D, c):   # Disaster：1 分钟 SMA590 上挂止损单
    o, h, l, cc = D["o"], D["h"], D["l"], D["c"]; n = len(o)
    lvl = sh(sma(cc, 590), 1)
    B5 = bars(D, 5 * MIN); P5 = atr(B5, 14) / PTS["M5"]
    i5 = np.searchsorted(B5["first"], np.arange(n), side="right") - 2
    Pm = np.where(i5 >= 0, P5[np.maximum(i5, 0)], np.nan)
    pc = sh(cc, 1)
    with np.errstate(invalid="ignore"):
        iS = np.flatnonzero(pc - lvl > 20 * Pm); iB = np.flatnonzero(lvl - pc > 20 * Pm)
        jS = np.flatnonzero(l <= lvl); jB = np.flatnonzero(h >= lvl)
    def nxt(arr, f):
        k = np.searchsorted(arr, f); return arr[k] if k < len(arr) else n
    out = []; f = 600; prev_d = 0; prev_loss = False
    while f < n:
        a1, a2 = nxt(iS, f), nxt(iB, f)
        if a1 >= n and a2 >= n: break
        if a1 < a2: d, a = -1, a1; m0 = nxt(jS, a)
        else: d, a = 1, a2; m0 = nxt(jB, a)
        if m0 >= n: break
        p = Pm[m0]
        if not np.isfinite(p): f = m0 + 1; continue
        e = min(lvl[m0], o[m0]) if d < 0 else max(lvl[m0], o[m0])
        tpp = 35 if (prev_d == d and prev_loss) else 70
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, e - d * 30 * p, e + d * tpp * p, 0.0, 0, True)
        out.append(rec(D, "mt4_7704_Disaster", c, "M5", m0, m, d, e, px, why))
        prev_d = d; prev_loss = d * (px - e) < 0; f = m + 1
    return out


def X8540(D, c):   # Rabbit3
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; n = len(C)
    cc = cci_fast(B, 26); ef, es = ema(C, 33), ema(C, 70); w = wpr(B, 62); wl = sh(w)
    sell = (w < -20) & (wl > -20) & (wl < 0) & (ef < es) & (cc > 101)
    buy = (w > -80) & (wl < -80) & (ef > es) & (cc < 99)
    HH, LL = sh(rmax(B["h"], 410)), sh(rmin(B["l"], 410))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:80] = 0
    ex = np.where((ef < es) | (C < LL), 1, np.where((ef > es) | (C > HH), -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 20, 360, 0), 0, c, "mt4_8540_Rabbit3", "H1")


def X1921(D, c):   # MT5 Moving Average（MetaQuotes 示例）
    B = bars(D, H); m5 = sh(sma(B["c"], 12), 5); O, C = B["o"], B["c"]; n = len(C)
    sell = (O > m5) & (C < m5); buy = (O < m5) & (C > m5)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0; ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book2(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_1921_MovingAverage", "H1", rev=False)


def X8466(D, c):   # FT_BillWillams_AO：分形 + AO“杯托”
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    Hh, Lb, C = B["h"], B["l"], B["c"]; md = price(B, 4)
    jaw, teeth, lips = sh(sma(md, 13), 8), sh(sma(md, 8), 5), sh(sma(md, 5), 3); lipsl = sh(lips)
    s5 = sma(C, 5); s5l = sh(s5); a_ = ao(B); A, Bv, Cv = sh(a_, 2), sh(a_), a_
    upc, dnc = fractal_centers(B)
    upF = shb(upc, 2) & (sh(Hh, 2) > teeth); dnF = shb(dnc, 2) & (sh(Lb, 2) < teeth)
    EA = "mt4_8466_BillWilliamsAO"; out = []; sig = sigs = 0; bp = sp = np.nan; Lp = None; Sp = None
    def close(pos, m, px, why):
        out.append(rec(D, EA, c, "H1", pos["s"], m, pos["d"], pos["e"], px, why))
    for j in range(45, nb - 1):
        k = j + 1; a = first[k]; b = first[k + 1] if k + 1 < nb else n; p = P[j]
        if not np.isfinite(p): continue
        p0 = o[a]
        # 1. 持仓管理（上一根收盘的数据，本根开盘执行）
        for pos in (Lp, Sp):
            if pos is not None and a - pos["s"] >= MAXHOLD_MIN:
                close(pos, a, p0, 0)
                if pos is Lp: Lp = None
                else: Sp = None
        if Lp is not None and C[j] <= jaw[j]: close(Lp, a, p0, 0); Lp = None
        if Sp is not None and C[j] >= jaw[j]: close(Sp, a, p0, 0); Sp = None
        if Lp is not None and p0 - Lp["e"] > 0:
            if lips[j] - lipsl[j] > s5[j] - s5l[j]:
                if Lp["sl"] < lips[j] and abs(p0 - lips[j]) > 12 * p and lips[j] < p0: Lp["sl"] = lips[j]
            elif (Lp["sl"] < teeth[j] or lips[j] > teeth[j]) and abs(p0 - teeth[j]) > 12 * p and teeth[j] < p0: Lp["sl"] = teeth[j]
        if Sp is not None and Sp["e"] - p0 > 0:
            if lipsl[j] - lips[j] < s5l[j] - s5[j]:
                if Sp["sl"] > lips[j] and abs(p0 - lips[j]) > 12 * p and lips[j] > p0: Sp["sl"] = lips[j]
            elif lipsl[j] - lips[j] > s5l[j] - s5[j]:
                if (Sp["sl"] > teeth[j] or lips[j] < teeth[j]) and abs(p0 - teeth[j]) > 12 * p and teeth[j] > p0: Sp["sl"] = teeth[j]
        # 2. 信号状态
        if sig == 0 and upF[j] and Lp is None: sig = 1
        if Cv[j] < 0: sig = 0
        if sig == 1 and A[j] > Bv[j] and Bv[j] < Cv[j] and Cv[j] > 0 and Bv[j] > 0 and A[j] > 0: sig = 2; bp = Hh[j] + p
        if sigs == 0 and dnF[j] and Sp is None: sigs = 1
        if Cv[j] > 0 and sigs == 1: sigs = 0
        if sigs == 1 and A[j] < Bv[j] and Bv[j] > Cv[j] and Cv[j] < 0 and Bv[j] < 0 and A[j] < 0: sigs = 2; sp = Lb[j] - p
        # 3. 本根内的突破进场
        mL = mS = n
        if sig == 2 and Cv[j] > Bv[j] and Lp is None:
            hit = np.flatnonzero(h[a:b] >= bp)
            if len(hit): mL = a + hit[0]
        if sigs == 2 and Cv[j] < Bv[j] and Sp is None:
            hit = np.flatnonzero(l[a:b] <= sp)
            if len(hit): mS = a + hit[0]
        newL = newS = None
        if mL < n:
            e = max(bp, o[mL]); newL = dict(s=mL, d=1, e=e, sl=e - 500 * p, tp=e + 500 * p); sig = 0
        if mS < n:
            e = min(sp, o[mS]); newS = dict(s=mS, d=-1, e=e, sl=e + 500 * p, tp=e - 500 * p); sigs = 0
        # 4. 本根内逐分钟跑：反向新单开出时平掉另一边（CloseReversSignal=2）
        res = {}
        for side, old, new, mopp, opp in ((1, Lp, newL, mS, newS), (-1, Sp, newS, mL, newL)):
            pos = old if old is not None else new
            if pos is None: res[side] = None; continue
            st = a if old is not None else pos["s"]; skip = old is None
            end = mopp if (opp is not None and mopp > st) else b
            m, px, why = sim(o, h, l, st, end, pos["d"], pos["e"], pos["sl"], pos["tp"], 0.0, 0, skip)
            if why != 0: close(pos, m, px, why); res[side] = None
            elif end != b: close(pos, end, opp["e"], 0); res[side] = None
            else: res[side] = pos
        Lp, Sp = res[1], res[-1]
    return out


def X7994(D, c):   # OzFx
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; st, _ = stoch(B, 5, 3, 3); a_ = ao(B); acv = a_ - sma(a_, 5); acp = sh(acv); n = len(st)
    buy = (st > 50) & (acv > acp) & (acv > 0) & (acp < 0)
    sell = (st < 50) & (acv < acp) & (acv < 0) & (acp > 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:50] = 0; ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 50, 0), 0, c, "mt4_7994_OzFx", "H1")


def X8104(D, c, trig=38):   # Hercules A.T.C. 2006 v1.3
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    O, C, Hh, Lb = B["o"], B["c"], B["h"], B["l"]; slow = sh(sma(O, 72), 32)
    up = (C > slow) & (sh(C) < sh(slow)); dn = (C < slow) & (sh(C) > sh(slow))
    buyv = up & ~shb(dn, 1); sellv = dn
    cp = (C + sh(C) + slow + sh(slow)) / 4; r = rsi(price(B, 5), 10)
    Bd = bars(D, DAY, SRV); env1 = sh(sma(Bd["c"], 24), 80); B4 = bars(D, 4 * H, SRV); env2 = sh(sma(B4["c"], 96), 24)
    kd = np.searchsorted(Bd["t"], B["t"], side="right") - 1; k4 = np.searchsorted(B4["t"], B["t"], side="right") - 1
    E1, E2 = env1[kd], env2[k4]                                    # 第 k 根所在的日线 / 4 小时线（未收盘那根，均线右移后只用到已收盘的）
    out = []; free = 0; black = -1
    for j in np.flatnonzero(buyv | sellv):
        k = j + 1
        if k >= nb or j < 120: continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n; st = max(a, free)
        if black > 0: st = max(st, int(np.searchsorted(t, black)))
        if st >= b or not np.isfinite(P[j]): continue
        p = P[j]
        if buyv[j] and r[j] > 55:
            d = 1; v = np.array([cp[j] + trig * p, Hh[j], Hh[j - 1], E1[k] * 1.0099, E2[k] * 1.001])
            if not np.isfinite(v).all(): continue
            L = v.max()
            hit = np.flatnonzero(h[st:b] >= L)
            if not len(hit): continue
            m0 = st + hit[0]; e = max(L, o[m0]); sl = Lb[j - 3]; tp = e + 210 * p
        elif sellv[j] and r[j] < 45:
            d = -1; v = np.array([cp[j] - trig * p, Lb[j], Lb[j - 1], E1[k] * (1 - 0.0099), E2[k] * (1 - 0.001)])
            if not np.isfinite(v).all(): continue
            L = v.min()
            hit = np.flatnonzero(l[st:b] <= L)
            if not len(hit): continue
            m0 = st + hit[0]; e = min(L, o[m0]); sl = Hh[j - 3]; tp = e - 210 * p
        else:
            continue
        if d * (e - sl) <= 0: continue                               # 止损在错误一边，MT4 会拒单
        m, px, why = sim2(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 90 * p, 0.0, 4, True)
        out.append(rec(D, "mt4_8104_Hercules", c, "H1", m0, m, d, e, px, why))
        free = m + 1; black = t[m0] + 144 * H
    return out


FUNCS = [X8995, X7718, X8458, X8188, X7867, X8225, X7801, X8452, X8040, X8586, X7712, X123, X7704, X8540, X1921, X8466, X7994, X8104]
