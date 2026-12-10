# -*- coding: utf-8 -*-
"""第一百二十二轮 第 11 批：list_11.json 里能翻成规则的 EA。规则见 rules_11.md，全部 25 个的去留见 triage_11.json。"""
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
def srv_hour(t): return ((t + SRV) // H) % 24
def srv_min(t): return ((t + SRV) // MIN) % 60
def srv_dow(t): return ((t + SRV) // DAY + 4) % 7          # 0 = 周日（MQL DayOfWeek）
def srv_day(t): return (t + SRV) // DAY


def bar_index(D, B):
    n = len(D["o"]); first = B["first"]
    return np.repeat(np.arange(len(first)), np.diff(np.r_[first, n]))


def last_closed(Bbig, dur, T):
    """时刻 T（毫秒）时已经收盘的大周期 K 线下标（没有为 −1）。"""
    return np.searchsorted(Bbig["t"], np.asarray(T) - dur, side="right") - 1


def minute_at(D, s, dt_ms):
    """从第 s 分钟起 dt_ms 之后那一分钟的下标（数据有缺口时取之后第一根）。"""
    return int(min(np.searchsorted(D["t"], D["t"][s] + dt_ms), len(D["o"]) - 1))


def run_cap(D, B, ent, stops, mode, coin, ea, tf, maxopen, maxhold=MAXHOLD_MIN):
    """每个信号都开新单（对冲账户），但多空合计同时持有 < maxopen 才开。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; exits = []
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        exits = [m for m in exits if m > s]
        if len(exits) >= maxopen: continue
        d = int(ent[j]); sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        cap = min(s + maxhold, len(o))
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); exits.append(m)
    return out


@njit(cache=False)
def sim_lock(o, h, l, s, cap, d, e, sl, tp, trig, off, skip_tp_first):
    """浮盈 ≥ trig 时把止损移到 开仓价 + off，同时取消止盈（Noah10pips 的 SecureProfit，OrderModify 把 TP 设成 0）。"""
    locked = False
    for m in range(s, cap):
        fst = skip_tp_first and m == s
        if d > 0:
            if l[m] <= sl: return m, (sl if (o[m] > sl or fst) else o[m]), 1
            if (not fst) and (not locked) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if (not locked) and h[m] - e >= trig:
                if e + off > sl: sl = e + off
                locked = True
        else:
            if h[m] >= sl: return m, (sl if (o[m] < sl or fst) else o[m]), 1
            if (not fst) and (not locked) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if (not locked) and e - l[m] >= trig:
                if e - off < sl: sl = e - off
                locked = True
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def sim_dyn(o, h, l, s, cap, e, sl, first, kstart, lev, thr, rule):
    """只做多（空头用价格取负调用）。每根新 K 线（下标 k ≥ kstart）开盘时按 lev[k] 改止损：
    rule 0 = lev[k] 不是 nan 就改（可上可下）；rule 1 = lev[k] > 止损 + thr[k] 才上移。返回 (分钟, 价, 原因)。"""
    nb = len(first); k = kstart
    for m in range(s, cap):
        if k < nb and m == first[k]:
            v = lev[k]
            if np.isfinite(v):
                if rule == 0: sl = v
                elif v > sl + thr[k]: sl = v
            k += 1
        elif k < nb and m > first[k]:
            while k < nb and first[k] < m: k += 1
        if l[m] <= sl: return m, (sl if (o[m] > sl or m == s) else o[m]), 1
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def neg(D):
    """价格取负：在负价格上做多 = 原价格上做空。"""
    return dict(t=D["t"], o=-D["o"], h=-D["l"], l=-D["h"], c=-D["c"])


# ---------------- 各 EA ----------------
def X21661(D, c):
    """Expert Ichimoku（MT5，H1）：转换线上穿基准线 或 迟行线条件，价格在云上、阳线 → 买；对称卖。最多 5 单。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, hi, lo, cl = B["o"], B["h"], B["l"], B["c"]
    ten = (rmax(hi, 9) + rmin(lo, 9)) / 2; kij = (rmax(hi, 26) + rmin(lo, 26)) / 2
    sa = sh((ten + kij) / 2, 27); sb = sh((rmax(hi, 52) + rmin(lo, 52)) / 2, 27)   # shift 2 的云 = j−1 那根显示的云（右移 26）
    above = (cl > sa) & (cl > sb); below = (cl < sa) & (cl < sb)
    buy = (((sh(ten) <= sh(kij)) & (ten > kij)) | ((sh(cl) <= sh(cl, 10)) & (cl > sh(cl, 9)))) & above & (o < cl)
    sell = (((sh(ten) >= sh(kij)) & (ten < kij)) | ((sh(cl) >= sh(o, 10)) & (cl < sh(o, 9)))) & below & (o > cl)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:80] = 0
    return run_cap(D, B, ent, stopsP(P, 50, 100, 15), 1, c, "mt5_21661_ExpertIchimoku", "H1", 5)


def X7862(D, c):
    """1_Otkat Sys（H1）：服务器 00:00 按前 24 根涨跌和离高低点的回撤开仓，22:46 平。周一周五不做。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    bo, bh, bl, bc, first = B["o"], B["h"], B["l"], B["c"], B["first"]
    hr = srv_hour(B["t"]); dw = srv_dow(B["t"]); lo23 = rmin(bl, 23); hi23 = rmax(bh, 23); out = []
    for k in np.flatnonzero((hr == 0) & (dw != 1) & (dw != 5)):
        j = k - 1
        if j < 30 or not np.isfinite(P[j]): continue
        p = P[j]; C1 = bc[j]; OpCl = bo[j - 23] - C1; ClOp = -OpCl
        ClLo = C1 - min(lo23[j], bo[k]); HiCl = max(hi23[j], bo[k]) - C1
        d = 0
        if OpCl > 18 * p and ClLo < 17 * p: d = 1
        elif ClOp > 18 * p and HiCl > 23 * p: d = 1
        elif ClOp > 18 * p and HiCl < 17 * p: d = -1
        elif OpCl > 18 * p and ClLo > 23 * p: d = -1
        if d == 0: continue
        s = first[k]; e = o[s]; cap = minute_at(D, s, (22 * 60 + 46) * MIN)
        tp = e + 8 * p if d > 0 else e - 5 * p
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 51 * p, tp, 0.0, 0, False)
        out.append(rec(D, "mt4_7862_1OtkatSys", c, "H1", s, m, d, e, px, why))
    return out


def X7631(D, c):
    """Multibreakout（H1 高低点）：服务器 7/13/19/1 点挂上一根 H1 高点 +5 点买入止损、低点 −5 点卖出止损，
    止损 20、止盈取第一档 5 点；到下一个时段 :55 全平全撤。多空各自独立。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    hr = srv_hour(B["t"]); out = []
    for k in np.flatnonzero(np.isin(hr, [7, 13, 19, 1])):
        j = k - 1
        if j < 20 or not np.isfinite(P[j]): continue
        p = P[j]; s0 = first[k]; s1 = minute_at(D, s0, (5 * 60 + 55) * MIN)
        for d, L in ((1, B["h"][j] + 5 * p), (-1, B["l"][j] - 5 * p)):
            seg = slice(s0, s1)
            hit = np.flatnonzero(h[seg] >= L) if d > 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            m, px, why = sim(o, h, l, m0, s1, d, e, L - d * 20 * p, L + d * 5 * p, 0.0, 0, True)
            out.append(rec(D, "mt4_7631_Multibreakout", c, "H1", m0, m, d, e, px, why))
    return out


def X28337(D, c):
    """影线反转开仓（H1）：长影线 K 线（全长 > 5×实体、影线 > 5×实体）后，在影线中点挂单反向开仓，
    价格回到该价位就市价成交；止损 100 点、止盈 150 点（5 位 1000/1500 ÷10）。允许多单同时持有。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    bo, bh, bl, bc = B["o"], B["h"], B["l"], B["c"]; body = np.abs(bc - bo); rng = bh - bl
    sig = np.zeros(nb, int); lev = np.full(nb, np.nan)
    for j in range(20, nb):
        if not (rng[j] > 5 * body[j]): continue
        if bc[j] > bo[j]:
            uw, lw = bh[j] - bc[j], bo[j] - bl[j]
            if uw > lw:
                if uw > 5 * body[j]: sig[j], lev[j] = -1, (bh[j] + bc[j]) / 2
            elif lw > 5 * body[j]: sig[j], lev[j] = 1, (bo[j] + bl[j]) / 2
        else:
            uw, lw = bh[j] - bo[j], bc[j] - bl[j]
            if uw > lw:
                if uw > 5 * body[j]: sig[j], lev[j] = -1, (bh[j] + bo[j]) / 2
            elif lw > 5 * body[j]: sig[j], lev[j] = 1, (bc[j] + bl[j]) / 2
    js = np.flatnonzero(sig != 0); out = []
    for i, j in enumerate(js):
        if j + 1 >= nb or not np.isfinite(P[j]): continue
        s0 = first[j + 1]; s1 = first[js[i + 1] + 1] if (i + 1 < len(js) and js[i + 1] + 1 < nb) else len(o)
        L = lev[j]; d = int(sig[j]); seg = slice(s0, s1)
        hit = np.flatnonzero((l[seg] <= L) & (h[seg] >= L))
        if not len(hit): continue
        m0 = s0 + hit[0]; p = P[j]; cap = min(m0 + MAXHOLD_MIN, len(o))
        m, px, why = sim(o, h, l, m0, cap, d, L, L - d * 100 * p, L + d * 150 * p, 0.0, 0, True)
        out.append(rec(D, "mt4_28337_WickReversal", c, "H1", m0, m, d, L, px, why))
    return out


@njit(cache=False)
def _daydream(o, c, first, bi, ll, hh, P, tpp, maxhold):
    n = len(o); S = []; M = []; Dd = []; E = []; X = []
    dirn = 0; lastbar = -1; tp = 0.0; s = 0; e = 0.0
    for m in range(first[27], n - 1):
        k = bi[m]; p = P[k - 1]
        if not (np.isfinite(p) and np.isfinite(ll[k]) and np.isfinite(hh[k])): continue
        price = c[m]
        if price < ll[k]:
            if lastbar != k and dirn == -1:
                S.append(s); M.append(m + 1); Dd.append(-1); E.append(e); X.append(o[m + 1]); dirn = 0; lastbar = k
            if lastbar != k and dirn == 0:
                dirn = 1; lastbar = k; s = m + 1; e = o[m + 1]
            tp = price + tpp * p
        if price > hh[k]:
            if lastbar != k and dirn == 1:
                S.append(s); M.append(m + 1); Dd.append(1); E.append(e); X.append(o[m + 1]); dirn = 0; lastbar = k
            if lastbar != k and dirn == 0:
                dirn = -1; lastbar = k; s = m + 1; e = o[m + 1]
            tp = price - tpp * p
        if dirn == 1:
            if tp > price + tpp * p: tp = price + tpp * p
            if (price >= tp and lastbar != k) or (m + 1 - s >= maxhold):
                S.append(s); M.append(m + 1); Dd.append(1); E.append(e); X.append(o[m + 1]); dirn = 0; lastbar = k
        elif dirn == -1:
            if tp < price - tpp * p: tp = price - tpp * p
            if (price <= tp and lastbar != k) or (m + 1 - s >= maxhold):
                S.append(s); M.append(m + 1); Dd.append(-1); E.append(e); X.append(o[m + 1]); dirn = 0; lastbar = k
    return S, M, Dd, E, X


def X7664(D, c):
    """Daydream01（H1）：价格跌破前 25 根最低 → 买（逆势），涨破前 25 根最高 → 卖；
    隐藏移动止盈：从持仓以来的最低价反弹 15 点就平（多头），开仓那根 K 线内不平；无止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bi = bar_index(D, B)
    ll = sh(rmin(B["l"], 25)); hh = sh(rmax(B["h"], 25))
    S, M, Dd, E, X = _daydream(D["o"], D["c"], B["first"], bi, ll, hh, P, 15.0, MAXHOLD_MIN)
    return [rec(D, "mt4_7664_Daydream01", c, "H1", s, m, d, e, px, 0) for s, m, d, e, px in zip(S, M, Dd, E, X)]


def X7674(D, c):
    """Elder（多周期，M5 触发）：H1 MACD(13,30) 上一根 <0 且拐头向上、M15 Stoch(2,3,3) <36 且上升、
    M5 收盘 > 前一根最高 → 买；H1 MACD(14,56) 上一根 >0 且拐头向下、M15 Stoch(1,3,3) >66 且下降、收盘 < 前一根最低 → 卖。"""
    B5 = bars(D, 5 * MIN); B15 = bars(D, 15 * MIN); B1 = bars(D, H)
    P1 = atr(B1, 14) / PTS["H1"]; c1 = B1["c"]
    mA = ema(c1, 13) - ema(c1, 30); mB = ema(c1, 14) - ema(c1, 56)
    sA = stoch(B15, 2, 3, 3)[0]; sB = stoch(B15, 1, 3, 3)[0]
    T = B5["t"] + 5 * MIN; jh = last_closed(B1, H, T); jq = last_closed(B15, 15 * MIN, T)
    ok = (jh >= 60) & (jq >= 5); jh = np.clip(jh, 1, None); jq = np.clip(jq, 1, None)
    c5, h5, l5 = B5["c"], B5["h"], B5["l"]
    buy = ok & (mA[jh] > mA[jh - 1]) & (mA[jh - 1] < 0) & (sA[jq] < 36) & (sA[jq] > sA[jq - 1]) & (c5 > sh(h5))
    sell = ok & (mB[jh] < mB[jh - 1]) & (mB[jh - 1] > 0) & (sB[jq] > 66) & (sB[jq] < sB[jq - 1]) & (c5 < sh(l5))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); P = P1[jh]

    def stops(j, d, e):
        p = P[j]
        return (e - 17 * p, 0.0, 18 * p) if d > 0 else (e + 46 * p, 0.0, 22 * p)
    return run_book(D, B5, ent, np.zeros_like(ent), stops, 1, c, "mt4_7674_Elder", "M5")


@njit(cache=False)
def _silver(c, hmax, lmin):
    n = len(c); out = np.zeros(n); up = False
    for x in range(n):
        if not (np.isfinite(hmax[x]) and np.isfinite(lmin[x])):
            continue
        r = hmax[x] - lmin[x]; smin = lmin[x] + r * 0.30; smax = hmax[x] - r * 0.30
        if c[x] < smin: up = False
        if c[x] > smax: up = True
        out[x] = 1.0 if up else -1.0
    return out


def X17439(D, c):
    """SilverTrend v3（MT5，H1）：SilverTrend 方向 + J_TPO（14 根收盘的秩相关）同向就开。
    源码把 OldSignal 写反（Signal=OldSignal），导致条件成立的每根 K 线都开新单、没有反向平仓；照字面。止盈 50 点、无止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    st = _silver(cl, rmax(B["h"], 9), rmin(B["l"], 9))
    n = len(cl); tpo = np.full(n, np.nan)
    if n > 14:
        w = np.lib.stride_tricks.sliding_window_view(cl, 14)
        r = np.argsort(np.argsort(w, axis=1), axis=1).astype(float)
        tpo[13:] = ((r - 6.5) * (np.arange(14) - 6.5)).sum(axis=1)
    nt = np.r_[B["t"][1:], B["t"][-1] + H]                       # 下一根（开仓那根）的开盘时间
    fri = (srv_dow(nt) == 5) & (srv_hour(nt) > 16)
    buy = (st > 0) & (tpo >= 0) & ~fri; sell = (st < 0) & (tpo < 0) & ~fri
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 50, 50), 1, c, "mt5_17439_SilverTrendV3", "H1", overlap=True)


def X7615(D, c):
    """Semilong（H1）：100 根内跌了 60 点、而之前 10 根（100–110 根前）涨了 30 点 → 买；反过来卖。止损 60、止盈 120。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    a = cl - sh(cl, 100); b = sh(cl, 100) - sh(cl, 110)
    buy = (a < -60 * P) & (b > 30 * P); sell = (a > 60 * P) & (b < -30 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 60, 120, 0), 0, c, "mt4_7615_Semilong", "H1")


def X7642(D, c):
    """L3_H3_Expert（H1）：每个时段（服务器 23/6/13 点开始）用开始前 24 根 H1 的最高最低和开始那根开盘价算枢轴 P，
    在 最低+2 点挂买单、最高挂卖单（价格在外用止损单，在里用限价单），止盈 P，止损在最低−16 / 最高+16 点；
    挂单到下一个时段开始撤。同一时段类型同方向上一单没平不再挂。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P1 = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    hr = srv_hour(B["t"]); hi24 = rmax(B["h"], 24); lo24 = rmin(B["l"], 24); out = []
    starts = np.flatnonzero(np.isin(hr, [23, 6, 13]))
    free = {}
    for i, k in enumerate(starts):
        j = k - 1
        if j < 30 or not np.isfinite(P1[j]): continue
        p = P1[j]; yh, yl, yc = hi24[j], lo24[j], B["o"][k]; piv = (yh + yl + yc) / 3
        s0 = first[k]; s1 = first[starts[i + 1]] if i + 1 < len(starts) else len(o)
        ses = int(hr[k]); ok_ = o[s0]
        for d in (1, -1):
            if free.get((ses, d), 0) > s0: continue
            if d > 0:
                L, sl, tp = yl + 2 * p, yl - 16 * p, piv
                if ok_ < yl: kind = "stop"
                elif ok_ > L: kind = "limit"
                else: continue
            else:
                L, sl, tp = yh, yh + 16 * p, piv
                if ok_ > yh: kind = "stop"
                elif ok_ < yh: kind = "limit"
                else: continue
            if d * (tp - L) <= 0: continue
            seg = slice(s0, s1)
            if (d > 0) == (kind == "stop"): hit = np.flatnonzero(h[seg] >= L)
            else: hit = np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]
            e = (max(L, o[m0]) if d > 0 else min(L, o[m0])) if kind == "stop" else (min(L, o[m0]) if d > 0 else max(L, o[m0]))
            cap = min(m0 + MAXHOLD_MIN, len(o))
            m, px, why = sim(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0, True)
            out.append(rec(D, "mt4_7642_L3H3Expert", c, "H1", m0, m, d, e, px, why, fin=(MAKER if kind == "limit" else TAKER)))
            free[(ses, d)] = m + 1
    return out


def X7624(D, c):
    """NRTR_Revers（H1）：NRTR 式止损反手。上升趋势里收盘跌破 (前两根最低 − 0.3×ATR3) 再超过 0.3×ATR3 → 平多开空；对称。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; a3 = atr(B, 3); bh, bl, bc = B["h"], B["l"], B["c"]; nb = len(bc)
    ent = np.zeros(nb, int); ex = np.zeros(nb, int); up = True
    for j in range(20, nb):
        p = P[j]
        if not (np.isfinite(p) and np.isfinite(a3[j]) and p > 0): continue
        dif = np.round(3.0 * (a3[j] / p) / 10.0) * p
        if up:
            line = min(bl[j - 1], bl[j - 2]) - dif
            if (line - bc[j] > dif) or (dif >= 100 * p): up = False; ent[j] = -1; ex[j] = 1
        else:
            line = max(bh[j - 1], bh[j - 2]) + dif
            if (bc[j] - line > dif) or (dif >= 100 * p): up = True; ent[j] = 1; ex[j] = -1
    return run_book(D, B, ent, ex, stopsP(P, 4000, 4000, 0), 0, c, "mt4_7624_NRTRRevers", "H1")


@njit(cache=False)
def _donch(o, h, l, first, hh, ll, thr, maxhold):
    """只做多（空头用取负价格调用）。每根开盘：有仓先按 ll 移动/平仓；没仓挂 hh 的买入止损，本根有效。"""
    n = len(o); nb = len(first); S = []; M = []; E = []; X = []; W = []
    inpos = False; sl = 0.0; e = 0.0; s = 0
    for k in range(22, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        if not (np.isfinite(hh[k]) and np.isfinite(ll[k]) and np.isfinite(thr[k])): continue
        m0 = a
        if inpos:
            if o[a] < ll[k] or a - s >= maxhold:
                S.append(s); M.append(a); E.append(e); X.append(o[a]); W.append(0); inpos = False
            elif ll[k] > sl + thr[k]:
                sl = ll[k]
        if not inpos:
            L = hh[k]
            if o[a] > L: continue
            found = -1
            for m in range(a, b):
                if h[m] >= L:
                    found = m; break
            if found < 0: continue
            inpos = True; s = found; e = max(L, o[found]); sl = ll[k]; m0 = found
        for m in range(m0, b):
            if l[m] <= sl:
                px = sl if (o[m] > sl or m == s) else o[m]
                S.append(s); M.append(m); E.append(e); X.append(px); W.append(1); inpos = False
                break
    return S, M, E, X, W


def X49713(D, c):
    """Breakout Strategy（MT5，H1，唐奇安 20）：每根开盘撤旧挂单，没持仓就在前 20 根最高挂买入止损（最低挂卖出止损），
    止损 = 前 20 根最低（最高），之后每根开盘把止损移到新的 20 根最低（比原止损高 0.1×ATR20 才移），开盘价已跌破就平。多空独立。"""
    B = bars(D, H); out = []; a20 = sh(atr(B, 20))
    for d, DD in ((1, D), (-1, neg(D))):
        hh = sh(rmax(B["h"] if d > 0 else -B["l"], 20))
        ll = sh(rmin(B["l"] if d > 0 else -B["h"], 20))
        S, M, E, X, W = _donch(DD["o"], DD["h"], DD["l"], B["first"], hh, ll, 0.1 * a20, MAXHOLD_MIN)
        out += [rec(D, "mt5_49713_BreakoutPropFirm", c, "H1", s, m, d, d * e, d * px, w) for s, m, e, px, w in zip(S, M, E, X, W)]
    return out


def X22145(D, c):
    """Previous Candle Breakdown 3（MT5）：服务器 09:09–19:19，价格突破上一根 H4 最高 +10 点 → 买（每根 H4 最多一次），
    跌破最低 −10 点 → 卖；SMA10(右移 3) 在 SMA30 之上才买、之下才卖（H1）；每方向最多 10 单；止损 50、止盈 150、移动 15。"""
    o, h, l = D["o"], D["h"], D["l"]; t = D["t"]; n = len(o)
    B1 = bars(D, H); B4 = bars(D, 4 * H); P1 = atr(B1, 14) / PTS["H1"]
    fast = sh(sma(B1["c"], 10), 3); slow = sma(B1["c"], 30)
    b1 = bar_index(D, B1); b4 = bar_index(D, B4); jh = b1 - 1
    tm = srv_hour(t) * 60 + srv_min(t); inwin = (tm >= 9 * 60 + 9) & (tm <= 19 * 60 + 19) & (jh >= 40) & (b4 >= 1)
    jh = np.clip(jh, 0, None); pk = np.clip(b4 - 1, 0, None); p = P1[jh]
    out = []
    for d in (1, -1):
        filt = (fast[jh] > slow[jh]) if d > 0 else (fast[jh] < slow[jh])
        L = B4["h"][pk] + 10 * p if d > 0 else B4["l"][pk] - 10 * p
        trig = (h >= L) if d > 0 else (l <= L)
        cand = np.flatnonzero(inwin & filt & trig & np.isfinite(p))
        exits = []; lastk = -1
        for m0 in cand:
            k4 = b4[m0]
            if k4 == lastk or m0 >= n - 1: continue
            exits = [x for x in exits if x > m0]
            if len(exits) >= 10: continue
            e = max(L[m0], o[m0]) if d > 0 else min(L[m0], o[m0]); pp = p[m0]
            cap = min(m0 + MAXHOLD_MIN, n)
            m, px, why = sim(o, h, l, m0, cap, d, e, e - d * 50 * pp, e + d * 150 * pp, 15 * pp, 1, True)
            out.append(rec(D, "mt5_22145_PrevCandleBreakdown3", c, "H1", m0, m, d, e, px, why)); exits.append(m); lastk = k4
    return out


def X7626(D, c):
    """Noah10pips2006（H1）：服务器 02:00 用前一天（周一用前三天）区间：区间 > 120 点时，01:00 收盘在 中点–上沿+20 点 之间 →
    中点挂卖出止损 + 上沿+20 点挂买入止损；在 下沿−20–中点 之间 → 中点买入止损 + 下沿−20 点卖出止损（二选一成交，另一张撤）。
    止损 55、止盈 100；浮盈 16 点后止损移到 +10 点并取消止盈；23:00 全平（周六 21:00）。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    hr = srv_hour(B["t"]); dw = srv_dow(B["t"]); sd = srv_day(B["t"]); out = []
    for k in np.flatnonzero(hr == 2):
        j = k - 1
        if j < 100 or not np.isfinite(P[j]): continue
        today = sd[k]; ref = today - (3 if dw[k] == 1 else 1)
        nwin = int(np.searchsorted(sd, today) - np.searchsorted(sd, ref))
        if nwin < 1 or j - nwin + 1 < 0: continue
        p = P[j]; ph = B["h"][j - nwin + 1:j + 1].max(); pl = B["l"][j - nwin + 1:j + 1].min()
        rng = ph - pl; MP = (ph + pl) / 2; hip = ph + 20 * p; lop = pl - 20 * p
        r3 = 40 * p if rng <= 160 * p else 0.25 * rng
        if not (rng - 2 * r3 > 40 * p): continue
        C1 = B["c"][j]
        if MP < C1 < hip: orders = ((-1, MP), (1, hip))
        elif lop < C1 < MP: orders = ((1, MP), (-1, lop))
        else: continue
        s0 = first[k]; endh = 21 if dw[k] == 6 else 23
        s1 = minute_at(D, s0, (endh - 2) * H)
        best = None
        for d, L in orders:
            seg = slice(s0, s1)
            hit = np.flatnonzero(h[seg] >= L) if d > 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]
            if best is None or m0 < best[0] or (m0 == best[0] and abs(L - o[m0]) < abs(best[2] - o[m0])): best = (m0, d, L)
        if best is None: continue
        m0, d, L = best; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
        m, px, why = sim_lock(o, h, l, m0, s1, d, e, L - d * 55 * p, L + d * 100 * p, 16 * p, 10 * p, True)
        out.append(rec(D, "mt4_7626_Noah10pips2006", c, "H1", m0, m, d, e, px, why))
    return out


def X8105(D, c):
    """MA.S.R_Trading（H1）：SMA5 出现拐点（上一根比前后都低/高）→ 买/卖（多空各一单）；
    止损 = 最近一次拐点时前 10 根的最低/最高（每出现新拐点就改到新值，可上可下）；无止盈。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); first = B["first"]; nb = len(first)
    m5 = sma(B["c"], 5); m1, m2, m3 = m5, sh(m5), sh(m5, 2)
    peak = (m1 < m2) & (m2 > m3); trough = (m1 > m2) & (m2 < m3)
    hi10 = rmax(B["h"], 10); lo10 = rmin(B["l"], 10); out = []
    for d in (1, -1):
        sig = trough if d > 0 else peak
        lvl = np.where(sig, lo10 if d > 0 else hi10, np.nan)
        lastlv = pd.Series(lvl).ffill().to_numpy()            # 到第 j 根为止最近一次拐点的止损价
        prevc = B["c"]
        # 第 k 根开盘时生效：lastlv[k−1]，且多头要 < Close[1]、空头要 > Close[1]，否则不改
        lev = np.full(nb, np.nan)
        lv1 = sh(lastlv); c1 = sh(prevc)
        okk = (lv1 < c1) if d > 0 else (lv1 > c1)
        lev[okk] = lv1[okk]
        DD = D if d > 0 else neg(D); levd = lev if d > 0 else -lev
        free = 0
        for j in np.flatnonzero(sig):
            if j + 1 >= nb or j < 15: continue
            s = first[j + 1]
            if s < free or not np.isfinite(lastlv[j]): continue
            e = o[s]; sl0 = lastlv[j] * d
            cap = min(s + MAXHOLD_MIN, len(o))
            m, px, why = sim_dyn(DD["o"], DD["h"], DD["l"], s, cap, e * d, sl0, first, j + 2, levd, np.zeros(nb), 0)
            out.append(rec(D, "mt4_8105_MASRTrading", c, "H1", s, m, d, e, px * d, why)); free = m + 1
    return out


def X17178(D, c):
    """10 pips EURUSD（MT5，D1）：每天开盘价在前一天高低之间、离两边都 ≥ 3 点时，前一天最高挂买入止损、最低挂卖出止损，
    当天有效；止损 50、止盈 150 点；多空、不同天的单都可同时持有。"""
    o, h, l = D["o"], D["h"], D["l"]; Bd = bars(D, DAY, SRV); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    nd = len(Bd["t"])
    for k in range(20, nd):
        s0 = Bd["first"][k]; s1 = Bd["first"][k + 1] if k + 1 < nd else len(o)
        Hp, Lp, O = Bd["h"][k - 1], Bd["l"][k - 1], Bd["o"][k]
        jh = last_closed(Bh, H, D["t"][s0])
        if jh < 20 or not np.isfinite(P[jh]): continue
        p = P[jh]
        if O >= Hp or O <= Lp or Hp - O < 3 * p or O - Lp < 3 * p: continue
        for d, L in ((1, Hp), (-1, Lp)):
            seg = slice(s0, s1)
            hit = np.flatnonzero(h[seg] >= L) if d > 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            cap = min(m0 + MAXHOLD_MIN, len(o))
            m, px, why = sim(o, h, l, m0, cap, d, e, L - d * 50 * p, L + d * 150 * p, 0.0, 0, True)
            out.append(rec(D, "mt5_17178_10pipsEURUSD", c, "D1", m0, m, d, e, px, why))
    return out


@njit(cache=False)
def _rsm2(o, h, l, c, first, bi, ent, st, P, allow, trl, maxhold):
    """同 _rsm，加上分钟内的移动止损检查。只做多。"""
    n = len(o); S = []; M = []; E = []; X = []; W = []
    inpos = False; e = 0.0; s = 0; sl = 0.0; has_sl = False; cnd = -1
    for m in range(first[2], n - 1):
        k = bi[m]
        if not inpos:
            if m == first[k] and ent[k - 1]:
                inpos = True; e = o[m]; s = m; has_sl = False; cnd = -1
            else:
                continue
        if has_sl and l[m] <= sl:
            px = sl if o[m] > sl else o[m]
            S.append(s); M.append(m); E.append(e); X.append(px); W.append(1); inpos = False; continue
        stv = st[k - 1]; p = P[k - 1]
        if not (np.isfinite(stv) and np.isfinite(p)): continue
        price = c[m]
        if e > price:
            if e - price >= allow * p and stv > 30:
                S.append(s); M.append(m + 1); E.append(e); X.append(o[m + 1]); W.append(0); inpos = False; continue
        elif stv > 70 and cnd != k:
            ns = price - trl * p
            if (not has_sl) or ns > sl:
                sl = ns; has_sl = True
            cnd = k
        if m + 1 - s >= maxhold:
            S.append(s); M.append(m + 1); E.append(e); X.append(o[m + 1]); W.append(0); inpos = False
    return S, M, E, X, W


def X18671(D, c):
    """Expert_RSI_Stochastic_MA（MT5，H1）：收盘 > SMA150、RSI3 < 20、Stoch(6,3,3) 主线和信号线都 < 30 → 买（多空各一单）；
    对称卖。亏损 ≥ 30 点且 Stoch > 30 → 平；有浮盈且 Stoch > 70 → 每根 K 线一次把止损移到 现价 − 30 点。无初始止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bi = bar_index(D, B); cl = B["c"]
    m150 = sma(cl, 150); r3 = rsi(cl, 3); sm, ss = stoch(B, 6, 3, 3)
    buy = (cl > m150) & (r3 < 20) & (sm < 30) & (ss < 30)
    sell = (cl < m150) & (r3 > 80) & (sm > 70) & (ss > 70)
    out = []
    for d in (1, -1):
        DD = D if d > 0 else neg(D); ent = (buy if d > 0 else sell).copy(); ent[:160] = False
        stv = sm if d > 0 else 100 - sm
        S, M, E, X, W = _rsm2(DD["o"], DD["h"], DD["l"], DD["c"], B["first"], bi, ent, stv, P, 30.0, 30.0, MAXHOLD_MIN)
        out += [rec(D, "mt5_18671_RSIStochMA", c, "H1", s, m, d, d * e, d * px, w) for s, m, e, px, w in zip(S, M, E, X, W)]
    return out


def X7597(D, c):
    """TTT（H1）：服务器 08:00 取 00–07 点最高最低，往外各加 (前 7 天平均日内振幅 ÷ 2)；当天之后某根收盘突破就顺势开（每天一次），
    收盘浮盈或浮亏达到 平均振幅 ÷ 2 就在下一根开盘平，第二天 08:00 必平；另有 200 点止损止盈。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    hr = srv_hour(B["t"]); sd = srv_day(B["t"]); bc = B["c"]; out = []
    ks = np.flatnonzero(hr == 8)
    for i, k in enumerate(ks):
        if k < 24 * 8 + 10 or not np.isfinite(P[k - 1]): continue
        knext = ks[i + 1] if i + 1 < len(ks) else nb
        hh = B["h"][k - 8:k].max(); ll = B["l"][k - 8:k].min()
        rg = [B["h"][k - 24 * q - 24:k - 24 * q].max() - B["l"][k - 24 * q - 24:k - 24 * q].min() for q in range(1, 8)]
        av = float(np.mean(rg)); half = av / 2; bp, sp = hh + half, ll - half
        je = -1; d = 0
        for j in range(k, nb - 1):
            if sd[j + 1] != sd[k] or j + 1 >= knext: break
            if bc[j] >= bp: je, d = j + 1, 1; break
            if bc[j] <= sp: je, d = j + 1, -1; break
        if je < 0: continue
        s = first[je]; e = o[s]; p = P[je - 1]; sl, tp = e - d * 200 * p, e + d * 200 * p
        res = None
        for b in range(je, nb):
            a = first[b]; z = first[b + 1] if b + 1 < nb else len(o)
            m, px, why = sim(o, h, l, a, z, d, e, sl, tp, 0.0, 0, False)
            if why != 0: res = (m, px, why); break
            if b + 1 >= nb: res = (len(o) - 1, o[-1], 0); break
            if b + 1 == knext or d * (bc[b] - e) >= half or d * (e - bc[b]) >= half or z - s >= MAXHOLD_MIN:
                res = (z, o[z], 0); break
        m, px, why = res
        out.append(rec(D, "mt4_7597_TTT", c, "H1", s, m, d, e, px, why))
    return out


def X14992(D, c):
    """bb-automated（M15）：每根 M15 开盘撤旧单，在布林带(20,2) 下轨挂买入限价、上轨挂卖出限价（本根有效）；
    无止损止盈，价格回到中轨（实时 SMA20）就平。每根成交的单都单独持有。"""
    o, h, l, cc = D["o"], D["h"], D["l"], D["c"]; n = len(o)
    B = bars(D, 15 * MIN); first = B["first"]; nb = len(first); bi = bar_index(D, B)
    s19 = sh(rsum(B["c"], 19)); q19 = sh(rsum(B["c"] ** 2, 19))
    mo = (s19 + B["o"]) / 20; var = (q19 + B["o"] ** 2) / 20 - mo ** 2
    sd = np.sqrt(np.clip(var, 0, None)); up, lo = mo + 2 * sd, mo - 2 * sd
    midlive = (s19[bi] + cc) / 20                                 # 实时中轨：前 19 根收盘 + 当前价
    okm = np.isfinite(midlive)
    big = n + 10
    nxt_up = np.full(n + 1, big, np.int64); nxt_dn = np.full(n + 1, big, np.int64)
    cu = okm & (cc >= midlive); cd = okm & (cc <= midlive)
    idx = np.arange(n)
    nxt_up[:n] = np.minimum.accumulate(np.where(cu, idx, big)[::-1])[::-1]
    nxt_dn[:n] = np.minimum.accumulate(np.where(cd, idx, big)[::-1])[::-1]
    out = []
    for k in range(25, nb):
        if not (np.isfinite(up[k]) and np.isfinite(lo[k])): continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        for d, L in ((1, lo[k]), (-1, up[k])):
            if (d > 0 and o[a] <= L) or (d < 0 and o[a] >= L): continue
            seg = slice(a, b)
            hit = np.flatnonzero(l[seg] <= L) if d > 0 else np.flatnonzero(h[seg] >= L)
            if not len(hit): continue
            m0 = a + hit[0]; e = min(L, o[m0]) if d > 0 else max(L, o[m0])
            x = (nxt_up if d > 0 else nxt_dn)[m0]
            mx = x + 1 if x + 1 < n else n - 1
            if mx - m0 > MAXHOLD_MIN: mx = min(m0 + MAXHOLD_MIN, n - 1)
            out.append(rec(D, "mt5_14992_BBautomated", c, "M15", m0, mx, d, e, o[mx], 0, fin=MAKER))
    return out


def X17773(D, c):
    """MACD 趋势延续形态（MT5，H1）：MACD(12,26) 主线先跌破 −15 点、再回到 −5 点以上，之后出现 上一根 < 前一根 > 再前一根
    且 上一根 < −5 点、前一根 > −5 点 → 卖；主线 > 0 时复位。买入对称。止损 70、止盈 60；每个信号都开（对冲账户）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mm = macd(B["c"], 12, 26, 9)[0]; nb = len(mm)
    ent = np.zeros(nb, int); stops1 = S1 = stops = S = 0
    for j in range(40, nb):
        p = P[j]; a, b, cc = mm[j], mm[j - 1], mm[j - 2]
        if not (np.isfinite(p) and np.isfinite(cc)): continue
        t15, t5 = 15 * p, 5 * p; oksell = okbuy = 0
        if a < -t15 and stops1 == 0: stops1 = 1
        if a > -t5 and stops1 == 1: stops1 = 0; S1 = 1
        if S1 == 1 and a < b and b > cc and a < -t5 and b > -t5: oksell = 1; S1 = 0
        if a > 0: stops1 = 0; oksell = 0; S1 = 0
        if oksell: ent[j] = -1; stops1 = 0; S1 = 0
        if a > t15 and stops == 0: stops = 1
        if a < 0: stops = 0; okbuy = 0; S = 0
        if a < t5 and stops == 1: stops = 0; S = 1
        if S == 1 and a > b and b < cc and a > t5 and b < t5: okbuy = 1; S = 0
        if okbuy: ent[j] = 1 if ent[j] == 0 else 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 70, 60, 0), 0, c, "mt5_17773_MACDpattern", "H1", overlap=True)


def X20626(D, c):
    """EA Moving Average（MT5，H1）：上一根 K 线从下往上穿 EMA30(右移 3) → 买；从上往下穿 EMA30（当前根实时值）→ 卖；
    买单在上一根下穿 EMA14(右移 3) 时平，卖单在上一根上穿 EMA20(右移 2) 时平；只在新 K 线第一笔判断，一次一单；
    再开多要求现价 ≤ 上次平仓价，再开空要求现价 ≥ 上次平仓价。"""
    o = D["o"]; B = bars(D, H); first = B["first"]; nb = len(first); bo, bc = B["o"], B["c"]
    e30 = ema(bc, 30); a30 = 2 / 31; e14 = ema(bc, 14); e20 = ema(bc, 20)
    out = []; pos = 0; e = 0.0; s = 0; last_out = 0.0
    for k in range(110, nb):
        a = first[k]; px0 = o[a]; j = k - 1
        if pos != 0:
            cl = (pos > 0 and bo[j] > e14[k - 3] and bc[j] < e14[k - 3]) or (pos < 0 and bo[j] < e20[k - 2] and bc[j] > e20[k - 2])
            if cl or a - s >= MAXHOLD_MIN:
                out.append(rec(D, "mt5_20626_EAMovingAverage", c, "H1", s, a, pos, e, px0, 0)); last_out = px0; pos = 0
            continue
        sig = 0
        mbo = e30[k - 3]
        if (last_out == 0.0 or last_out >= px0) and bo[j] < mbo and bc[j] > mbo: sig = 1
        mso = a30 * px0 + (1 - a30) * e30[k - 1]                   # EMA30 当前根（用开盘价当现价）
        if (last_out == 0.0 or last_out <= px0) and bo[j] > mso and bc[j] < mso: sig = -1
        if sig: pos = sig; e = px0; s = a
    return out


FUNCS = [X21661, X7862, X7631, X28337, X7664, X7674, X17439, X7615, X7642, X7624, X49713, X22145, X7626,
         X8105, X17178, X18671, X7597, X14992, X17773, X20626]
