# -*- coding: utf-8 -*-
"""第一百二十五轮 第 23 批：list_23.json 里能翻成规则的 EA。规则见 rules_23.md，全部 25 个的去留见 triage_23.json。"""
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
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_dow(t):
    """服务器时间星期几，MQL 口径：0 周日 … 6 周六。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7
def srv_tod_min(t): return ((np.asarray(t) + SRV) % DAY) // MIN


def minute_bar(D, B):
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def last_closed(B, tm):
    """时刻 tm（毫秒）之前最后一根已收盘 K 线的下标。"""
    return np.searchsorted(B["t"], tm, "right") - 2


@njit(cache=False)
def simg(o, h, l, isb, s, cap, d, e, sl, tp, trm, trail, step, chk, needprofit, first_sl_only):
    """1 分钟逐笔。trm：0 无；1 逐笔 MT5 式（浮盈 > trail+step 且 止损 < 价−(trail+step) → 止损 = 价−trail）；
    2 同 1 但只在新 K 线开盘那一分钟用开盘价做。chk[m]=True：第 m 分钟开盘检查信号平仓（needprofit 时要求不亏）。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if m > s and chk[m]:
            if (not needprofit) or d * (o[m] - e) >= 0: return m, o[m], 0
        if d > 0:
            if trm == 2 and isb[m] and m > s:
                px = o[m]
                if px - e > trail + step and sl < px - (trail + step): sl = px - trail
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if trm == 1:
                px = h[m]
                if px - e > trail + step and sl < px - (trail + step): sl = px - trail
        else:
            if trm == 2 and isb[m] and m > s:
                px = o[m]
                if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if trm == 1:
                px = l[m]
                if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def isb_of(D, B):
    x = np.zeros(len(D["o"]), np.bool_); x[B["first"]] = True; return x


NOCHK = {}
def nochk(n):
    if n not in NOCHK: NOCHK.clear(); NOCHK[n] = np.zeros(n, np.bool_)
    return NOCHK[n]


def run_g(D, B, ent, ex, par, trm, coin, ea, tf, needprofit=False):
    """单仓。ent[j]=±1：第 j 根收盘信号，第 j+1 根开盘进。ex[j]=+1/−1：第 j 根收盘出平多/平空信号，第 j+1 根开盘检查平仓
    （needprofit=True 时只有不亏才平）。par(j,d,e) → (止损价, 止盈价, trail, step)。出场那一分钟之后才能再进。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    chkL = np.zeros(n, np.bool_); chkS = np.zeros(n, np.bool_)
    il = np.flatnonzero(ex == 1); il = il[il + 1 < nb]; chkL[first[il + 1]] = True
    is_ = np.flatnonzero(ex == -1); is_ = is_[is_ + 1 < nb]; chkS[first[is_ + 1]] = True
    out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); sl, tp, trail, step = par(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail)): continue
        m, px, why = simg(o, h, l, isb, s, min(s + MAXHOLD_MIN, n), d, o[s], sl, tp, trm, trail, step,
                          chkL if d > 0 else chkS, needprofit, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m + 1
    return out


def parP(P, slp, tpp, trp=0, stp=0):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, trp * p, stp * p
    return f


# ---------------- 各 EA ----------------
def X17544(D, c):
    """Eugene（mt5 17544，H1）：MT5 移植把 Close[1]/Close[2] 写成了 Open（open_1<=open_1 恒真），照字面；
    第 j 根当作源码的 bar0。买：H[j]>H[j−1]、L[j]>L[j−1]、L[j−1]<H[j−2]、(L[j] ≤ O[j−1]−(O[j−1]−L[j−1])/3 或 服务器小时≥8)。
    卖：L[j]<L[j−1]、H[j]<H[j−1]、j−1 不是内包线、(H[j] ≥ O[j−1]+(H[j−1]−O[j−1])/3 或 小时≥8)。卖条件平多、买条件平空。无止损止盈。"""
    B = bars(D, H); O, Hh, L = B["o"], B["h"], B["l"]
    H1, H2, L1, L2, O1 = lag(Hh, 1), lag(Hh, 2), lag(L, 1), lag(L, 2), lag(O, 1)
    hr = srv_hour(B["t"])
    insider = (H1 <= H2) & (L1 >= L2)                         # 源码 shift1 与 shift2 → 第 j−1 与 j−2 根
    zb = O1 - (O1 - L1) / 3; zs = O1 + (H1 - O1) / 3
    cb = (L <= zb) | (hr >= 8); cs = ((Hh >= zs) | (hr >= 8)) & ~insider
    buy = (Hh > H1) & cb & (L > L1) & (L1 < H2)
    sell = (L < L1) & cs & (Hh < H1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:5] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_17544_Eugene", "H1")


def X17115(D, c):
    """MACDCCI（mt5 17115，H1）：CCI(8)、MACD(13,33) 主线 × 86000（换成 8.6×MACD 点数）；状态机：
    CCI>85 且 MACD>85 → 待卖；CCI<−85 且 MACD<−85 → 待买；待买且 CCI<85 → 平空买；待卖且 CCI<−85 → 平多卖。无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cc = cci(B, 8); m_, _ = macd(B["c"], 13, 33, 2)
    mc = 8.6 * m_ / P
    n = len(cc); ent = np.zeros(n, int); buy = sell = False
    for j in range(40, n):
        a, b = cc[j], mc[j]
        if not (np.isfinite(a) and np.isfinite(b)): continue
        if a > 85 and b > 85: sell = True; buy = False
        elif a < -85 and b < -85: buy = True; sell = False
        if buy and a < 85: ent[j] = 1; buy = False
        if sell and a < -85: ent[j] = -1; sell = False
    return run_book(D, B, ent, -ent, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_17115_MACDCCI", "H1")


def X17009(D, c):
    """escape（mt5 17009，M5）：新 K 线空仓时，收盘[j] < SMA5(开盘)[j] → 买（止盈 25 止损 25）；否则收盘 > SMA4(开盘) → 卖（止盈 26 止损 3）。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; C = B["c"]
    m5, m4 = sma(B["o"], 5), sma(B["o"], 4)
    ent = np.where(C < m5, 1, np.where(C > m4, -1, 0)); ent[:20] = 0
    def st(j, d, e):
        p = P[j]
        return (e - 25 * p, e + 25 * p, 0.0) if d > 0 else (e + 3 * p, e - 26 * p, 0.0)
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_17009_escape", "M5")


def X16855(D, c):
    """Exp_RSI（mt5 16855，H4）：RSI(14) 上穿 40（RSI[j]>40 且 RSI[j−1]≤40）→ 平空买；下穿 60 → 平多卖；止损 100、止盈 200 点（源码 1000/2000 是 5 位）。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; r = rsi(B["c"], 14); r1 = lag(r, 1)
    buy = (r > 40) & (r1 <= 40); sell = (r < 60) & (r1 >= 60)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_16855_ExpRSI", "H4")


def X17348(D, c):
    """Bull vs Medved（mt5 17348，H4）：每根服务器 H4 开盘后第 5 分钟，看最近 3 根已收盘 H4 的形态挂限价单（Ask−16 点买入限价 / Bid+16 点卖出限价），
    4 小时失效；止损止盈各 60 点（以挂单价为基准）；多笔可并存。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; O, C = B["o"], B["c"]; out = []
    for k in range(20, len(O)):
        p = P[k - 1]
        if not np.isfinite(p): continue
        O1, C1, O2, C2, O3, C3 = O[k - 1], C[k - 1], O[k - 2], C[k - 2], O[k - 3], C[k - 3]
        bull = (C3 > O2) and (C2 - O2 >= 1 * p) and (C1 - O1 >= 75 * p)
        bad = (C3 - O3 >= 1 * p) and (C2 - O2 >= 1 * p) and (C1 - O1 >= 75 * p)
        cool = (O2 - C2 >= 2 * p) and (C2 <= O1) and (C1 > O2) and (C1 - O1 >= 30 * p)
        bear = O1 - C1 >= 75 * p
        d = 1 if ((bull and not bad) or cool) else (-1 if bear else 0)
        if d == 0: continue
        T = B["t"][k] + 5 * MIN; s0 = np.searchsorted(t, T)
        if s0 >= n or t[s0] > T + 5 * MIN: continue
        L = o[s0] - d * 16 * p; s1 = min(np.searchsorted(t, T + 4 * H), n)
        hit = np.flatnonzero(l[s0:s1] <= L) if d > 0 else np.flatnonzero(h[s0:s1] >= L)
        if not len(hit): continue
        m0 = s0 + hit[0]; e = min(L, o[m0]) if d > 0 else max(L, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, L - d * 60 * p, L + d * 60 * p, 0.0, 0, True)
        out.append(rec(D, "mt5_17348_BullVsMedved", c, "H4", int(m0), int(m), d, e, px, why, fin=MAKER, tp_maker=True))
    return sorted(out, key=lambda r: r["s"])


def X18455(D, c):
    """VLT_TRADER（mt5 18455，H1）：新 K 线开盘价不高于上一根最高，且上一根振幅 < 之前 6 根（振幅 <100 点的）最小振幅 →
    在上一根高点 +10 点挂买入止损、低点 −10 点挂卖出止损（替换旧单，不过期）；止损止盈各 10 点；多空各自一笔。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    O, Hh, Lw = B["o"], B["h"], B["l"]; first = B["first"]; nb = len(first); rg = Hh - Lw
    nochk_ = np.zeros(n, np.bool_); isb = isb_of(D, B); out = []
    sig = np.zeros(nb, bool)
    for k in range(10, nb):
        p = P[k - 1]
        if not np.isfinite(p) or O[k] > Hh[k - 1]: continue
        sz = rg[k - 7:k - 1]; sz = sz[(sz < 100 * p) & (sz > 0)]
        vmin = sz.min() if len(sz) else np.inf
        sig[k] = rg[k - 1] < vmin
    for d in (1, -1):
        pend = np.nan; psl = ptp = 0.0; pos_end = -1
        for k in range(10, nb):
            a = first[k]; b = first[k + 1] if k + 1 < nb else n
            if pos_end >= a: continue
            if sig[k]:
                p = P[k - 1]; lv = Hh[k - 1] + 10 * p if d > 0 else Lw[k - 1] - 10 * p
                if d < 0 and lv >= O[k]: pend = np.nan                      # 卖出止损必须低于现价，否则下单失败（旧单已删）
                else: pend = lv; psl = lv - d * 10 * p; ptp = lv + d * 10 * p
            if not np.isfinite(pend): continue
            hit = np.flatnonzero(h[a:b] >= pend) if d > 0 else np.flatnonzero(l[a:b] <= pend)
            if not len(hit): continue
            m0 = a + hit[0]; e = max(pend, o[m0]) if d > 0 else min(pend, o[m0])
            m, px, why = simg(o, h, l, isb, m0, min(m0 + MAXHOLD_MIN, n), d, e, psl, ptp, 0, 0.0, 0.0, nochk_, False, True)
            out.append(rec(D, "mt5_18455_VLT_TRADER", c, "H1", int(m0), int(m), d, e, px, why))
            pend = np.nan; pos_end = m
    return sorted(out, key=lambda r: r["s"])


def X22384(D, c):
    """BARS Alligator（mt5 22384，H1）：Alligator(13/8,8/5,5/3, SMMA, 中价)；新 K 线空仓时嘴唇上穿下颚 → 买，下穿 → 卖；
    止损止盈各 150 点，逐笔 MT5 式移动 5/步长 5；嘴唇下穿牙齿且不亏 → 平多（空单对称）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4)
    jaw = lag(smma(md, 13), 8); teeth = lag(smma(md, 8), 5); lips = lag(smma(md, 5), 3)
    l1, j1, t1 = lag(lips, 1), lag(jaw, 1), lag(teeth, 1)
    buy = (lips >= jaw) & (l1 < j1); sell = (lips <= jaw) & (l1 > j1)
    xl = (lips <= teeth) & (l1 > t1); xs = (lips >= teeth) & (l1 < t1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    ex = np.where(xl, 1, np.where(xs, -1, 0))
    return run_g(D, B, ent, ex, parP(P, 150, 150, 5, 5), 1, c, "mt5_22384_BARS_Alligator", "H1", needprofit=True)


def X18311(D, c):
    """Bollinger Bands N positions（mt5 18311，H1）：新 K 线开盘价 > 当前（含开盘价的）布林上轨(20,2) → 平掉已有多单再开多（照字面：平同向）；
    开盘价 < 下轨 → 平掉已有空单再开空；止损止盈各 50 点；移动 5/步长 5 只在新 K 线开盘做。多空各一本账。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C, O = B["c"], B["o"]
    s1 = lag(pd.Series(C).rolling(19).sum().to_numpy(), 1); s2 = lag(pd.Series(C * C).rolling(19).sum().to_numpy(), 1)
    mu = (s1 + O) / 20; sd = np.sqrt(np.maximum((s2 + O * O) / 20 - mu * mu, 0))
    up, lo = mu + 2 * sd, mu - 2 * sd
    bo = O > up; so = (O < lo) & ~bo
    eb = at_open(bo).astype(int); es = -at_open(so).astype(int); eb[:25] = 0; es[:25] = 0
    out = run_g(D, B, eb, eb.copy(), parP(P, 50, 50, 5, 5), 2, c, "mt5_18311_BB_Npositions", "H1")
    out += run_g(D, B, es, es.copy(), parP(P, 50, 50, 5, 5), 2, c, "mt5_18311_BB_Npositions", "H1")
    return sorted(out, key=lambda r: r["s"])


def X18841(D, c):
    """Nevalyashka（mt5 18841）：一直在市，第一笔卖，之后每次平仓（止损或止盈）下一分钟就开反方向；止损止盈各 50 点（H1 点）。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    kb = minute_bar(D, B); out = []; s = int(B["first"][20]) if len(B["first"]) > 20 else n; d = -1
    while s < n - 1:
        p = P[kb[s] - 1]
        if not np.isfinite(p): s += 1; continue
        e = o[s]; cap = min(s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 50 * p, e + d * 50 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_18841_Nevalyashka", c, "H1", int(s), int(m), d, e, px, why))
        s = m if why == 0 else m + 1; d = -d
        if s <= out[-1]["s"]: s = out[-1]["s"] + 1
    return out


def X19500(D, c):
    """20 Pips Opposite Last N Hour Trend（mt5 19500，H1）：照字面——新 K 线空仓就开仓：24 根前收盘 < 刚收盘 → 买，否则卖；止盈 20 点无止损；
    下一个服务器日第一根 H1 开盘平（那根不开新仓）；止盈后下一根 H1 再开。马丁手数忽略。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C = B["c"]; first = B["first"]; nb = len(first); sday = (B["t"] + SRV) // DAY; kb = minute_bar(D, B)
    nochk_ = np.zeros(n, np.bool_); isb = isb_of(D, B); out = []; k = 30
    while k < nb - 1:
        j = k - 1; p = P[j]
        if not np.isfinite(p): k += 1; continue
        d = 1 if C[j - 23] < C[j] else -1
        s = first[k]; e = o[s]
        kc = np.searchsorted(sday, sday[k] + 1); cap = first[kc] if kc < nb else n
        m, px, why = simg(o, h, l, isb, s, min(cap, s + MAXHOLD_MIN, n), d, e, 0.0, e + d * 20 * p, 0, 0.0, 0.0, nochk_, False, False)
        out.append(rec(D, "mt5_19500_20PipsOppositeNHour", c, "H1", int(s), int(m), d, e, px, why))
        if why == 0 and m == cap: k = kc + 1
        else: k = kb[min(m, n - 1)] + 1
    return out


def X16787(D, c):
    """OpenTicks（mt5 16787，H1）：新 K 线空仓时，最近 4 根已收盘 K 线最高价逐根上升且开盘价逐根上升 → 买（反之卖）；
    止损 30 点；浮盈 > 30 点就移动止损并平一半 → 按整单在 +30 点平（相当于止盈 30）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, O = B["h"], B["o"]
    up = (Hh > lag(Hh, 1)) & (lag(Hh, 1) > lag(Hh, 2)) & (lag(Hh, 2) > lag(Hh, 3)) & (O > lag(O, 1)) & (lag(O, 1) > lag(O, 2)) & (lag(O, 2) > lag(O, 3))
    dn = (Hh < lag(Hh, 1)) & (lag(Hh, 1) < lag(Hh, 2)) & (lag(Hh, 2) < lag(Hh, 3)) & (O < lag(O, 1)) & (lag(O, 1) < lag(O, 2)) & (lag(O, 2) < lag(O, 3))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 30, 0), 0, c, "mt5_16787_OpenTicks", "H1")


def X16983(D, c):
    """Stoch（mt5 16983，日线挂单）：每个服务器日 00:00 用前一日 HLC 挂卖出限价 = 收 + 0.55×振幅、买入限价 = 收 − 0.55×振幅；
    止损 7 点、止盈 57 点（以挂单价为基准）；23:59 撤单并平仓。两边各自独立。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); Bd = bars(D, DAY, SRV); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    tod = srv_tod_min(t); out = []
    for k in range(2, len(Bd["t"])):
        s0 = Bd["first"][k]; s1 = Bd["first"][k + 1] if k + 1 < len(Bd["t"]) else n
        cap = s0 + np.searchsorted(tod[s0:s1], 1439)
        C, R = Bd["c"][k - 1], Bd["h"][k - 1] - Bd["l"][k - 1]
        jh = last_closed(Bh, t[s0])
        if jh < 14 or not np.isfinite(P[jh]) or R <= 0 or cap <= s0: continue
        p = P[jh]
        for d, L in ((-1, C + 0.55 * R), (1, C - 0.55 * R)):
            if (d < 0 and L <= o[s0]) or (d > 0 and L >= o[s0]): continue     # 限价单在现价错误一侧，下单失败
            hit = np.flatnonzero(h[s0:cap] >= L) if d < 0 else np.flatnonzero(l[s0:cap] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d < 0 else min(L, o[m0])
            m, px, why = sim(o, h, l, m0, cap, d, e, L - d * 7 * p, L + d * 57 * p, 0.0, 0, True)
            out.append(rec(D, "mt5_16983_Stoch", c, "H1", int(m0), int(m), d, e, px, why, fin=MAKER, tp_maker=True))
    return sorted(out, key=lambda r: r["s"])


@njit(cache=False)
def _spasm(o, h, l, c, pl, start, maxhold):
    """逐分钟按 前收→开→(低,高 或 高,低)→收 四段走价格路径。段内连续：阈值在准确价位触发；跳空段（前收→开）在开盘价触发。"""
    n = len(o); trend = True; hh = o[start]; ll = o[start]; pos = 0; e = 0.0; sl = 0.0; sm = 0
    S = []; M = []; Dd = []; E = []; X = []; W = []
    prev = o[start]
    pts = np.empty(4)
    for m in range(start, n):
        p = pl[m]
        if pos != 0 and m - sm >= maxhold:
            S.append(sm); M.append(m); Dd.append(pos); E.append(e); X.append(o[m]); W.append(0); pos = 0
        if not (p > 0):
            prev = c[m]; continue
        pts[0] = o[m]
        if c[m] >= o[m]: pts[1] = l[m]; pts[2] = h[m]
        else: pts[1] = h[m]; pts[2] = l[m]
        pts[3] = c[m]
        a = prev
        for q in range(4):
            b = pts[q]; jump = q == 0
            if b > a:                                     # 上行段
                R = ll + p
                if pos == -1 and b >= sl and (trend or sl <= R):
                    S.append(sm); M.append(m); Dd.append(-1); E.append(e); X.append(b if jump else sl); W.append(1); pos = 0
                if trend:
                    if jump:
                        if b > hh + p: hh = b
                    else:
                        while b > hh + p: hh = hh + p
                elif b > R:
                    x = b if jump else R
                    trend = True; hh = x
                    if pos == -1:
                        S.append(sm); M.append(m); Dd.append(-1); E.append(e); X.append(x); W.append(0)
                    pos = 1; e = x; sl = x - 0.5 * p; sm = m
                    if not jump:
                        while b > hh + p: hh = hh + p
            elif b < a:                                   # 下行段
                R = hh - p
                if pos == 1 and b <= sl and ((not trend) or sl >= R):
                    S.append(sm); M.append(m); Dd.append(1); E.append(e); X.append(b if jump else sl); W.append(1); pos = 0
                if not trend:
                    if jump:
                        if b < ll - p: ll = b
                    else:
                        while b < ll - p: ll = ll - p
                elif b < R:
                    x = b if jump else R
                    trend = False; ll = x
                    if pos == 1:
                        S.append(sm); M.append(m); Dd.append(1); E.append(e); X.append(x); W.append(0)
                    pos = -1; e = x; sl = x + 0.5 * p; sm = m
                    if not jump:
                        while b < ll - p: ll = ll - p
            a = b
        prev = c[m]
    return S, M, Dd, E, X, W


def X20671(D, c):
    """Spasm（mt5 20671，H1）：波动 = 最近 24 根 H1 平均振幅（新 K 线第一笔时当前根振幅≈0），门槛 = 5×波动；
    上升趋势里价格比记录高点低一个门槛 → 平多反手开空，止损 = 0.5×门槛；下降趋势对称；记录高/低点只在超过旧值一个门槛时更新（照字面）。"""
    o, h, l, cl, t = D["o"], D["h"], D["l"], D["c"], D["t"]; n = len(o); B = bars(D, H)
    rg = B["h"] - B["l"]; v = lag(pd.Series(rg).rolling(23).sum().to_numpy(), 1) / 24
    plB = 5 * v; kb = minute_bar(D, B); pl = plB[kb]; pl = np.where(np.isfinite(pl), pl, 0.0)
    start = int(B["first"][30]) if len(B["first"]) > 30 else n - 1
    S, M, Dd, E, X, W = _spasm(o, h, l, cl, pl, start, MAXHOLD_MIN)
    return [rec(D, "mt5_20671_Spasm", c, "H1", int(S[i]), int(M[i]), int(Dd[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X73674(D, c):
    """Turnaround Tuesday（mt5 73674）：服务器周二 00:00 开盘，周一 01:00–23:00 这 23 根 H1 的开（01:00 开盘）收（23:00 收盘）：
    阳线 → 卖，否则买；止损 0.5×日线 ATR14（周一那根），止盈 2.5×止损；周二 22:00 平。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); Bd = bars(D, DAY, SRV); Bh = bars(D, H); A = atr(Bd, 14); out = []
    for k in np.flatnonzero(srv_dow(Bd["t"]) == 2):
        if k < 15 or not np.isfinite(A[k - 1]): continue
        T0 = Bd["t"][k]; s = Bd["first"][k]
        if t[s] != T0: continue
        i0 = np.searchsorted(Bh["t"], T0 - 23 * H); i1 = np.searchsorted(Bh["t"], T0)
        if i0 >= len(Bh["t"]) or Bh["t"][i0] != T0 - 23 * H or Bh["t"][i1 - 1] != T0 - H: continue
        d = -1 if Bh["c"][i1 - 1] > Bh["o"][i0] else 1
        sd = 0.5 * A[k - 1]; e = o[s]; cap = min(np.searchsorted(t, T0 + 22 * H), n)
        if cap <= s: continue
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * sd, e + d * 2.5 * sd, 0.0, 0, False)
        out.append(rec(D, "mt5_73674_TurnaroundTuesday", c, "H1", int(s), int(m), d, e, px, why))
    return out


def X18893(D, c, rgp=50, bdp=20):
    """up3x1 Investor（mt5 18893，H1）：新 K 线（服务器周一不做）空仓时，刚收盘那根振幅 > 50 点且阳线实体 > 20 点 → 买；阴线实体 > 20 点 → 卖；
    止损 50、止盈 20 点；有持仓时每根新 K 线开盘 MT5 式移动 30/步长 5。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C, Hh, L = B["o"], B["c"], B["h"], B["l"]
    big = Hh - L > rgp * P
    buy = big & (O < C) & (np.abs(O - C) > bdp * P); sell = big & (O > C) & (O - C > bdp * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    nxt_mon = np.r_[srv_dow(B["t"][1:]) == 1, True]; ent[nxt_mon] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 20, 30, 5), 2, c, "mt5_18893_up3x1Investor", "H1")


FUNCS = [X17544, X17115, X17009, X16855, X17348, X18455, X22384, X18311, X18841, X19500, X16787, X16983, X20671, X73674, X18893]
