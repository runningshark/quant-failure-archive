# -*- coding: utf-8 -*-
"""第 49 批（第三阶段复查转入）：list_49.json 里能翻成规则的 EA。规则见 rules_49.md，25 个的去留见 triage_49.json。
本批没有 iCustom 以外的复杂依赖；自定义指标 MALR（1198）翻在这里，其余是终端自带指标（MT4/MT5 口径自己写或用 eng）。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具
# =====================================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 k 根开盘时就能判断的条件 → 放到 k−1 位置（在 k 开盘进）。int/bool 都可。"""
    cond = np.asarray(cond)
    return np.r_[cond[1:], np.zeros(1, cond.dtype)]


def srv_min(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def srv_day(t):
    return (np.asarray(t) + SRV) // DAY


def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def nz(x): return np.nan_to_num(x, nan=0.0)


def cci_x(x, n):
    """MT4/MT5 CCI 在任意价格序列上。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * md)


def ac_ind(B):
    mp = (B["h"] + B["l"]) / 2; ao = sma(mp, 5) - sma(mp, 34); return ao - sma(ao, 5)


def last_closed(t_big_close, t_small, dur_small):
    """对每个时刻 t_big_close（毫秒），返回小周期里收盘时间 ≤ 该时刻的最后一根的下标（-1 表示没有）。"""
    return np.searchsorted(t_small + dur_small, t_big_close, side="right") - 1


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


@njit(cache=False)
def sim_step(o, h, l, s, cap, d, e, sl, tp, act, dist, step):
    """带「启动门槛 + 步长」的移动止损：浮盈(用本分钟极值) > act 且 止损落后于 价−(dist+step) 时，止损移到 价−dist。
    同一分钟先查止损再查止盈（保守），之后再移止损。返回 (出场分钟, 出场价, 原因)。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if h[m] - e > act and sl < h[m] - (dist + step): sl = h[m] - dist
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if e - l[m] > act and (sl <= 0 or sl > l[m] + (dist + step)): sl = l[m] + dist
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_custom(D, B, ent, simf, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """ent[j]=±1：j+1 开盘进；simf(j, d, s, e, cap) → (m, px, why)。"""
    o = D["o"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        cap = min(s + maxhold, n); d = int(ent[j])
        r = simf(j, d, s, o[s], cap)
        if r is None: continue
        m, px, why = r
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# X7917 Combo_Right（mt4 7917，Reshetov）：默认 pass=1 = 基础系统 CCI(10, 开盘价) 符号
# =====================================================================================
def X7917(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    cc = cci_x(B["o"], 10)                       # 第 k 根的 CCI 只用到 O[k] 及以前 → 第 k 根开盘可算
    sig = np.where(np.isnan(cc), 0, np.where(cc > 0, 1, -1)).astype(int)
    ent = at_open(sig); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 50, 0), 0, c, "mt4_7917_ComboRight", "H1")


# =====================================================================================
# X16762 MTC Combo v2（mt5 16762）：默认 pass=10 = 基础系统 SMA(2) 在 bar0/bar1 的差的符号
# =====================================================================================
def X16762(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    # 第 k 根开盘第一笔：MA0=(O[k]+C[k-1])/2，MA1=(C[k-1]+C[k-2])/2 → 差 = (O[k]-C[k-2])/2
    df = O - sh(C, 2)
    sig = np.where(np.isnan(df), 0, np.where(df > 0, 1, -1)).astype(int)
    ent = at_open(sig); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 50, 0), 0, c, "mt5_16762_MTCcombo", "H1")


# =====================================================================================
# X8246 CashMachine 5min（mt4 8246；mt5 17184 是同规则移植）
# =====================================================================================
@njit(cache=False)
def cash_sim(o, h, l, c, s, cap, d, e, p):
    """隐藏止损 30 点/隐藏止盈 60 点（按开仓价），浮盈 20/35/50 点三档把服务器止损设到 Bid−7/22/37 点（多），
    空单源码写成 Ask+33/48/63 点（+13 的笔误照字面）。每分钟收盘价当作该分钟最后一笔报价来改止损。"""
    srv = 0.0
    for m in range(s, cap):
        if d > 0:
            if srv > 0 and l[m] <= srv: return m, (srv if o[m] > srv else o[m]), 1
            hs = e - 30 * p
            if l[m] <= hs: return m, (hs if o[m] > hs else o[m]), 1
            ht = e + 60 * p
            if h[m] >= ht: return m, (ht if o[m] < ht else o[m]), 2
            x = c[m]
            if x >= e + 50 * p: srv = x - 37 * p
            elif x >= e + 35 * p: srv = x - 22 * p
            elif x >= e + 20 * p: srv = x - 7 * p
        else:
            if srv > 0 and h[m] >= srv: return m, (srv if o[m] < srv else o[m]), 1
            hs = e + 30 * p
            if h[m] >= hs: return m, (hs if o[m] < hs else o[m]), 1
            ht = e - 60 * p
            if l[m] <= ht: return m, (ht if o[m] > ht else o[m]), 2
            x = c[m]
            if x <= e - 50 * p: srv = x + 63 * p
            elif x <= e - 35 * p: srv = x + 48 * p
            elif x <= e - 20 * p: srv = x + 33 * p
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X8246(D, c):
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]
    dm = demarker(B, 14); st = stoch(B, 5, 3, 3)[0]
    dm1, st1 = sh(dm), sh(st)
    buy = (dm1 < 0.30) & (dm >= 0.30) & (st1 < 20) & (st >= 20)
    sell = (dm1 > 0.70) & (dm <= 0.70) & (st1 > 80) & (st <= 80)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    o, h, l, cc = D["o"], D["h"], D["l"], D["c"]
    f = lambda j, d, s, e, cap: cash_sim(o, h, l, cc, s, cap, d, e, P[j])
    return run_custom(D, B, ent, f, c, "mt4_8246_CashMachine5min", "M5")


# =====================================================================================
# X1288 JPAlonso-modoki（mt5 1288）：向导 + 改过的 Envelopes 信号
# =====================================================================================
def X1288(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]
    m = sma(B["c"], 200); up = m * (1 + 0.35 / 100); dn = m * (1 - 0.35 / 100); mid = dn + (up - dn) / 2
    u1, d1, m1 = sh(up), sh(dn), sh(mid)          # 第 k 根开盘：价格 = O[k]，包络取 idx=1（第 k−1 根）
    lc = (O <= d1) | ((O < u1) & (O > m1))
    sc = (O >= u1) | ((O > d1) & (O < m1))
    sig = np.where(np.isnan(u1), 0, np.where(lc & ~sc, 1, np.where(sc & ~lc, -1, 0))).astype(int)
    ent = at_open(sig); ent[:210] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 77, 127, 0), 0, c, "mt5_1288_JPAlonsoModoki", "H1")


# =====================================================================================
# X7700 EMA Cross Contest Hedged（mt4 7700）
# =====================================================================================
def X7700(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    s4, l24 = ema(C, 4), ema(C, 24); sig = sma(s4 - l24, 12)     # MT4 iMACD(4,24,12) 信号线 = SMA
    up = (sh(s4) < sh(l24)) & (s4 > l24); dn = (sh(s4) > sh(l24)) & (s4 < l24)
    ent = np.where(up & (sig >= 0), 1, np.where(dn & (sig <= 0), -1, 0)); ent[:40] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 150, 150, 40), 1, c, "mt4_7700_EmaCrossContestHedged", "H1")


# =====================================================================================
# X48251 KA-Gold Bot（mt5 48251，M15）
# =====================================================================================
def X48251(D, c):
    B = bars(D, 15 * MIN); C = B["c"]; A = atr(B, 14)
    gp = A / 250.0                                 # 1「黄金点」≈ M15 ATR14 / 250（见 rules）
    mid = ema(C, 50); avg = sma(B["h"] - B["l"], 50); up = mid + avg; lo = mid - avg
    e10, e200 = ema(C, 10), ema(C, 200)
    buy = (C > up) & (C > e200) & (sh(e10) < sh(up)) & (e10 > up)
    sell = (C < lo) & (C < e200) & (sh(e10) > sh(lo)) & (e10 < lo)
    nxt = srv_min(np.r_[B["t"][1:], B["t"][-1] + 15 * MIN])        # 第 j+1 根开盘的服务器时刻
    tok = (nxt >= 2 * 60 + 30) & (nxt < 21 * 60)
    ent = np.where(buy & tok, 1, np.where(sell & tok, -1, 0)); ent[:210] = 0
    o, h, l = D["o"], D["h"], D["l"]
    def f(j, d, s, e, cap):
        g = gp[j]
        return sim_step(o, h, l, s, cap, d, e, e - d * 500 * g, e + d * 500 * g, 400 * g, 300 * g, 100 * g)
    return run_custom(D, B, ent, f, c, "mt5_48251_KAGoldBot", "M15")


# =====================================================================================
# X202 2MA_RSI（mt5 202）
# =====================================================================================
def X202(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mp = (B["h"] + B["l"]) / 2
    f, s = ema(mp, 5), ema(mp, 20); r = rsi(mp, 14)
    buy = (f < s) & (sh(f) > sh(s)) & (r < 30)       # 源码：ma1[1]<ma2[1] && ma1[0]>ma2[0]（[1]=刚收盘，[0]=前一根）
    sell = (f > s) & (sh(f) < sh(s)) & (r > 70)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 150, 0), 0, c, "mt5_202_2MA_RSI", "H1")


# =====================================================================================
# X7659 Blockbuster（mt4 7659）
# =====================================================================================
def X7659(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    _, up, dn = bands(B["o"], 4, 2)
    sell = C > up + 3 * P; buy = C < dn - 3 * P
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 20, 3, 0), 0, c, "mt4_7659_Blockbuster", "H1")


# =====================================================================================
# X23239 EMA LWMA RSI（mt5 23239）
# =====================================================================================
def X23239(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; wp = price(B, 6)
    e, w = ema(wp, 28), lwma(wp, 8); r = rsi(wp, 14)
    buy = (e < w) & (sh(e) > sh(w)) & (r > 50)
    sell = (e > w) & (sh(e) < sh(w)) & (r < 50)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 150, 150, 0), 0, c, "mt5_23239_EMA_LWMA_RSI", "H1")


# =====================================================================================
# 指标 MALR（mt5 1198_malr.mq5，BECEMAL）
# =====================================================================================
def malr(x, n=120, rev=1.1, brk=1.1):
    """FF = 3·LWMA(n) − 2·SMA(n)；StdDev = sqrt(Σ_{j<n}(x[i−j]−FF[i−j])²/n)；
    返回 FF, FF±std·rev（缓冲 1/2）, FF±std·(rev+brk)（缓冲 3/4）。"""
    ff = 3 * lwma(x, n) - 2 * sma(x, n)
    sd = np.sqrt(pd.Series((x - ff) ** 2).rolling(n).sum().to_numpy() / n)
    return ff, ff + sd * rev, ff - sd * rev, ff + sd * (rev + brk), ff - sd * (rev + brk)


def X1198(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    _, _, _, hh, ll = malr(C, 120, 1.1, 1.1)
    sell = (sh(hh) <= sh(C)) & (hh >= C)
    buy = (sh(ll) >= sh(C)) & (ll <= C)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:250] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 255, 257.8, 0), 0, c, "mt5_1198_EA_MALR", "H1")


# =====================================================================================
# X58462 RRS Impulse EA V1（mt4 58462）：默认 RSI(14)，逆势，多空各一单
# =====================================================================================
def X58462(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 14)
    el = np.where(r < 20, 1, 0); es = np.where(r > 80, -1, 0); el[:30] = 0; es[:30] = 0
    z = np.zeros(len(r), int); st = stopsP(P, 20, 10, 0)
    return (run_book(D, B, el, z, st, 0, c, "mt4_58462_RRSImpulseV1", "H1") +
            run_book(D, B, es, z, st, 0, c, "mt4_58462_RRSImpulseV1", "H1"))


# =====================================================================================
# X63698 The RSI Engine v2.1（mt5 63698）
# =====================================================================================
@njit(cache=False)
def _div(L, Hh, r, half):
    n = len(L); bull = np.zeros(n, np.bool_); bear = np.zeros(n, np.bool_)
    for j in range(2 * half, n):
        # iLowest(count=half, start=1) 在第 j+1 根开盘 = 第 j..j−half+1 根；从近往远找第一个最小值
        ri = j; pi = j - half
        for i in range(j, j - half, -1):
            if L[i] < L[ri]: ri = i
        for i in range(j - half, j - 2 * half, -1):
            if L[i] < L[pi]: pi = i
        if L[ri] < L[pi] and r[ri] > r[pi] and r[pi] < 35: bull[j] = True
        ri = j; pi = j - half
        for i in range(j, j - half, -1):
            if Hh[i] > Hh[ri]: ri = i
        for i in range(j - half, j - 2 * half, -1):
            if Hh[i] > Hh[pi]: pi = i
        if Hh[ri] > Hh[pi] and r[ri] < r[pi] and r[pi] > 65: bear[j] = True
    return bull, bear


def X63698(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 14); r1 = sh(r)
    bdiv, sdiv = _div(B["l"], B["h"], nz(r), 30)
    brev = (r1 < 30) & (r > 30); srev = (r1 > 70) & (r < 70)
    bc = (r1 < 50) & (r > 50); scx = (r1 > 50) & (r < 50)
    bull = (bdiv | brev) & bc; bear = (sdiv | srev) & scx
    ent = np.where(bull, 1, np.where(bear, -1, 0)); ent[:70] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 30, 0), 0, c, "mt5_63698_RSIEngine", "H1")


# =====================================================================================
# X16727 Artificial Intelligence（mt5 16727，Reshetov 感知器 + AC）
# =====================================================================================
def X16727(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ac = ac_ind(B)
    w = np.array([76, 47, 153, 135], float) - 100
    p = w[0] * ac + w[1] * sh(ac, 7) + w[2] * sh(ac, 14) + w[3] * sh(ac, 21)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    ea = "mt5_16727_ArtificialIntelligence"; out = []
    d = 0; e = 0.0; sl = 0.0; s0 = 0
    for k in range(60, nb):
        j = k - 1
        if not np.isfinite(p[j]) or not np.isfinite(P[j]): continue
        s = first[k]; SLd = 835.5 * P[j]
        if d == 0:
            d = 1 if p[j] > 0 else -1; e = o[s]; sl = e - d * SLd; s0 = s
        elif d > 0 and o[s] > sl + 2 * SLd:
            if p[j] < 0:
                out.append(rec(D, ea, c, "H1", s0, s, d, e, o[s], 0))
                d = -1; e = o[s]; sl = e + SLd; s0 = s
            else:
                sl = o[s] - SLd
        elif d < 0 and o[s] < sl - 2 * SLd:
            if p[j] > 0:
                out.append(rec(D, ea, c, "H1", s0, s, d, e, o[s], 0))
                d = 1; e = o[s]; sl = e - SLd; s0 = s
            else:
                sl = o[s] + SLd
        cap = first[k + 1] if k + 1 < nb else n
        hard = s0 + MAXHOLD_MIN
        m, px, why = sim(o, h, l, s, min(cap, hard, n), d, e, sl, 0.0, 0.0, 0, False)
        if why == 1:
            out.append(rec(D, ea, c, "H1", s0, m, d, e, px, 1)); d = 0
        elif m >= hard:
            out.append(rec(D, ea, c, "H1", s0, m, d, e, px, 0)); d = 0
    return out


# =====================================================================================
# X22703 Extreme EA（mt5 22703）：图表 H1，均线 M15，CCI M30
# =====================================================================================
def X22703(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    B15 = bars(D, 15 * MIN); B30 = bars(D, 30 * MIN)
    mp = (B15["h"] + B15["l"]) / 2; f15, s15 = ema(mp, 15), ema(mp, 75)
    c30 = cci(B30, 12)
    T = B["t"] + H                                    # 第 j 根 H1 收盘 = 第 j+1 根开盘
    k15 = last_closed(T, B15["t"], 15 * MIN); k30 = last_closed(T, B30["t"], 30 * MIN)
    ok = (k15 >= 2) & (k30 >= 0); k15c = np.clip(k15, 1, None); k30c = np.clip(k30, 0, None)
    srise = s15[k15c] > s15[k15c - 1]; sfall = s15[k15c] < s15[k15c - 1]
    frise = f15[k15c] > f15[k15c - 1]; ffall = f15[k15c] < f15[k15c - 1]
    ci = np.trunc(nz(c30[k30c])); cv = np.isfinite(c30[k30c])
    buy = ok & cv & srise & frise & (ci < -50)
    sell = ok & cv & sfall & ffall & (ci > 50)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:100] = 0
    exl = ok & ~buy & ~srise                         # 慢线 M15 不再上升 → 平多
    exs = ok & ~sell & ~sfall
    return run_book2(D, B, ent, exl, exs, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_22703_ExtremeEA", "H1")


# =====================================================================================
# X68764 Easy Range Breakout（mt5 68764 = 71460 同一份源码）：M15
# =====================================================================================
def X68764(D, c):
    B = bars(D, 15 * MIN); o, h, l = D["o"], D["h"], D["l"]; t = D["t"]
    sd = srv_day(t); sm = srv_min(t)
    inr = (sm >= 60) & (sm <= 360)                   # 01:00–06:00 的 M1（含 06:00 那根）
    days = np.unique(sd)
    RH = pd.Series(np.where(inr, h, -np.inf)).groupby(sd).max(); RL = pd.Series(np.where(inr, l, np.inf)).groupby(sd).min()
    Bt = B["t"]; first = B["first"]; nb = len(first); n = len(o)
    bday = srv_day(Bt); bmin = srv_min(Bt); C = B["c"]
    ea = "mt5_68764_RangeBreakOut"; out = []; done = set(); free_at = 0
    for j in range(1, nb - 1):
        k = j + 1; dk = bday[k]
        if bday[j] != dk or bmin[j] < 6 * 60 + 15 or dk in done: continue   # 第 j 根开盘 ≥06:15 且与决策同一天
        rh = RH.get(dk, -np.inf); rl = RL.get(dk, np.inf)
        if not (np.isfinite(rh) and np.isfinite(rl)) or rh <= 0: continue
        s = first[k]
        if s < free_at: continue
        e = o[s]; d = 0
        if C[j] > rh:
            tp = rh + (rh - rl)
            if rl < e < tp: d = 1; sl = rl
        elif C[j] < rl:
            tp = rl - (rh - rl)
            if tp < e < rh: d = -1; sl = rh
        if d == 0: continue
        done.add(dk)
        # 22:00（服务器）之后的第一笔报价全部平仓
        endms = dk * DAY - SRV + 22 * H
        cap = int(np.searchsorted(t, endms, side="left")); cap = min(max(cap, s), n)
        if cap <= s:
            out.append(rec(D, ea, c, "M15", s, s, d, e, e, 0)); free_at = s; continue
        m, px, why = sim(o, h, l, s, cap, d, e, sl, tp, 0.0, 0, False)
        out.append(rec(D, ea, c, "M15", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# X50850 Raymond Cloudy Day for EA（mt5 50850）：只会做多
# =====================================================================================
def X50850(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Dd = bars(D, DAY, SRV)
    tps1 = (Dd["h"] + Dd["l"] + Dd["o"] + Dd["c"]) / 4 - 0.618 * (Dd["h"] - Dd["l"])
    T = B["t"] + H                                    # 决策时刻（第 j+1 根开盘）
    kd = np.searchsorted(Dd["t"], T, side="right") - 2   # 决策时刻所在日的前一日（D1 shift 1）
    lv = np.where(kd >= 0, tps1[np.clip(kd, 0, None)], np.nan)
    buy = (B["l"] < lv) & (B["c"] > lv)
    ent = np.where(buy, 1, 0); ent[:30] = 0
    C = B["c"]
    def st(j, d, e): return C[j] - 50 * P[j], C[j] + 50 * P[j], 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_50850_RaymondCloudyDay", "H1", overlap=True)


# =====================================================================================
# X21499 One MA EA（mt5 21499）
# =====================================================================================
def X21499(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    MA = sh(ema(B["c"], 44), 4)                      # ma_shift=4：第 j 根的值 = 4 根前的 EMA
    O, Hh, L = B["o"], B["h"], B["l"]
    buy = (L > MA) & (L < MA + 14 * P) & (O > MA + 14 * P)
    sell = (Hh < MA) & (Hh > MA - 3 * P) & (O < MA - 3 * P)
    el = np.where(buy, 1, 0); es = np.where(sell, -1, 0); el[:60] = 0; es[:60] = 0
    z = np.zeros(len(el), int); st = stopsP(P, 100, 50, 0)
    return (run_book(D, B, el, z, st, 0, c, "mt5_21499_OneMA", "H1") +
            run_book(D, B, es, z, st, 0, c, "mt5_21499_OneMA", "H1"))


# =====================================================================================
# X23029 BADX（mt5 23029）
# =====================================================================================
def X23029(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    ax = adx(B, 30)[0]; _, up, dn = bands(C, 10, 1.5)
    buy = (ax < 20) & (C < dn); sell = (ax < 20) & (C > up)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:100] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 50, 0), 0, c, "mt5_23029_BADX", "H1")


# =====================================================================================
# X11468 MA L World（mt5 11468，向导：LWMA12/25 交叉 + 限价 2 点 + EMA92 追踪）
# =====================================================================================
def X11468(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    f, s_ = lwma(C, 12), lwma(C, 25); em = ema(C, 92)
    up = (f > sh(f)) & (f > s_) & (sh(f) <= s_)
    dn = (f < sh(f)) & (f < s_) & (sh(f) >= s_)
    sig = np.where(up, 1, np.where(dn, -1, 0)); sig[:100] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    ea = "mt5_11468_MA_L_World"; out = []
    st = 0; d = 0; lim = 0.0; e = 0.0; sl = 0.0; tp = 0.0; s0 = 0     # st: 0 空 1 挂单 2 持仓
    for k in range(101, nb):
        j = k - 1; sg = sig[j]; s = first[k]; cap = first[k + 1] if k + 1 < nb else n
        if st == 2:
            if sg == -d:                               # 反向信号：平仓（价位≠收盘价，反手不成立），同根再挂反向单
                out.append(rec(D, ea, c, "H1", s0, s, d, e, o[s], 0, fin=MAKER)); st = 0
            else:                                      # EMA92(shift1) 追踪
                ns = em[j]
                if d > 0 and np.isfinite(ns) and ns > (sl if sl > 0 else e) and ns < o[s]: sl = ns
                if d < 0 and np.isfinite(ns) and ns < (sl if sl > 0 else e) and ns > o[s]: sl = ns
        elif st == 1:
            if sg == -d:                               # 反向信号删挂单，本根不再挂
                st = 0; continue
        if st == 0 and sg != 0 and np.isfinite(P[j]):
            d = int(sg); lim = o[s] - d * 2 * P[j]; st = 1; pj = P[j]
        if st == 1:                                    # 等成交
            mm = -1
            for m in range(s, cap):
                if (d > 0 and l[m] <= lim) or (d < 0 and h[m] >= lim): mm = m; break
            if mm < 0: continue
            e = min(o[mm], lim) if d > 0 else max(o[mm], lim)
            sl = lim - d * 95 * pj; tp = lim + d * 670 * pj; s0 = mm; st = 2
            m, px, why = sim(o, h, l, mm, min(cap, s0 + MAXHOLD_MIN), d, e, sl, tp, 0.0, 0, True)
        elif st == 2:
            m, px, why = sim(o, h, l, s, min(cap, s0 + MAXHOLD_MIN), d, e, sl, tp, 0.0, 0, False)
        else:
            continue
        if why != 0 or m >= s0 + MAXHOLD_MIN:
            out.append(rec(D, ea, c, "H1", s0, m, d, e, px, why, fin=MAKER)); st = 0
    return out


# =====================================================================================
# X59529 Butterfly（Cypher_EA.mq5，mt5 59529）：默认只开 M2，我们用 M5
# =====================================================================================
def _bf_quality(X, A, Bp, Cp, Dp, bull):
    sc = 1.0; diff = (A[1] - X[1]) if bull else (X[1] - A[1])
    idealB = A[1] - 0.786 * diff if bull else A[1] + 0.786 * diff
    sc -= abs(Bp[1] - idealB) / diff * 0.2
    idealC = Bp[1] + 0.618 * (A[1] - Bp[1]) if bull else Bp[1] - 0.618 * (Bp[1] - A[1])
    sc -= abs(Cp[1] - idealC) / diff * 0.2
    idealD = Cp[1] - 1.414 * (Cp[1] - Bp[1]) if bull else Cp[1] + 1.414 * (Bp[1] - Cp[1])
    sc -= abs(Dp[1] - idealD) / diff * 0.2
    sc -= abs(1.0 - (Bp[0] - A[0]) / (Dp[0] - Cp[0])) * 0.1
    sc -= abs(1.0 - (A[0] - X[0]) / (Cp[0] - Bp[0])) * 0.1
    return max(0.0, min(1.0, sc))


def X59529(D, c, tol=0.10, minq=0.1):
    B = bars(D, 5 * MIN); Hh, L, O = B["h"], B["l"], B["o"]; nb = len(Hh)
    # 已确认的枢轴（左右各 1 根，邻居严格更高/更低才否定）
    ph = np.r_[False, (Hh[1:-1] >= Hh[:-2]) & (Hh[1:-1] >= Hh[2:]), False]
    pl = np.r_[False, (L[1:-1] <= L[:-2]) & (L[1:-1] <= L[2:]), False]
    pidx = np.flatnonzero(ph | pl)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; n = len(o)
    ea = "mt5_59529_ButterflyCypher"; out = []; free_at = 0
    fbar = -1; lockX = -1
    for k in range(3, nb):
        # 第 k 根开盘：第 k−1 根的右邻居只有 O[k] 一笔
        cnt = np.searchsorted(pidx, k - 2, side="right")
        th = (Hh[k - 1] >= Hh[k - 2]) and (Hh[k - 1] >= O[k]); tl = (L[k - 1] <= L[k - 2]) and (L[k - 1] <= O[k])
        piv = [(int(i), Hh[i] if ph[i] else L[i], bool(ph[i])) for i in pidx[max(0, cnt - 5):cnt]]
        if th or tl: piv.append((k - 1, Hh[k - 1] if th else L[k - 1], bool(th)))
        if len(piv) < 5:
            fbar = -1; lockX = -1; continue
        X, A, Bp, Cp, Dp = piv[-5:]
        found = False
        if X[2] and not A[2] and Bp[2] and not Cp[2] and Dp[2]:
            diff = X[1] - A[1]
            if diff > 0 and abs(Bp[1] - (A[1] + 0.786 * diff)) <= tol * diff:
                BC = Bp[1] - Cp[1]
                if 0.382 * diff <= BC <= 0.886 * diff:
                    CD = Dp[1] - Cp[1]
                    if 1.27 * diff <= CD <= 1.618 * diff and Dp[1] > X[1]: found = True
        if (not X[2]) and A[2] and not Bp[2] and Cp[2] and not Dp[2]:
            diff = A[1] - X[1]
            if diff > 0 and abs(Bp[1] - (A[1] - 0.786 * diff)) <= tol * diff:
                BC = Cp[1] - Bp[1]
                if 0.382 * diff <= BC <= 0.886 * diff:
                    CD = Cp[1] - Dp[1]
                    if 1.27 * diff <= CD <= 1.618 * diff and Dp[1] < X[1]: found = True
        if not found:
            fbar = -1; lockX = -1; continue
        bull = Dp[1] < X[1]
        if _bf_quality(X, A, Bp, Cp, Dp, bull) < minq: continue
        if fbar == -1:
            fbar = k; lockX = X[0]; continue
        if k == fbar: continue
        if lockX != X[0]:
            fbar = k; lockX = X[0]; continue
        fbar = k
        s = first[k]
        if s < free_at: continue
        e = o[s]; d = 1 if bull else -1
        dist = d * (Cp[1] - e)                         # 到 C（TP3）的距离
        if dist <= 0: continue
        tp = e + d * dist / 3.0; sl = e - d * 2.0 * dist   # TP1；SL = e ∓ 3·(TP2−e)
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, False)
        out.append(rec(D, ea, c, "M5", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# X8294 MacdPatternTraderAll v0.01（mt4 8294，FORTRADER）
# =====================================================================================
def X8294(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C, Hh, L, O = B["c"], B["h"], B["l"], B["o"]; nb = len(C)
    mac = {k: ema(C, a) - ema(C, b) for k, (a, b) in
           {1: (13, 24), 2: (7, 17), 3: (2, 32), 4: (9, 4), 5: (2, 6), 6: (8, 4)}.items()}
    e21 = ema(C, 21)
    sm = srv_min(B["t"]); proc = (sm > 7 * 60) & (sm < 17 * 60)      # Time[0] 在 (07:00, 17:00) 才处理
    S = dict(stop=0, sstop=0, barnumm=0, barnumms=0, oksell=0, okbuy=0,
             stops5=0, Sb5=0, oks5=0, stopb5=0, Ss5=0, okb5=0,
             oks4=0, okb4=0, stops4=0, sstop4=0, max14=0.0, min14=0.0,
             oks3=0, okb3=0, S3=0, bS3=0, stops3=0, stops13=0, sstops3=0, sstops13=0,
             max13=0.0, max23=0.0, max33=0.0, min13=0.0, min23=0.0, min33=0.0,
             mx2=0, mn2=0, oks2=0, okb2=0, vmin2=0, vmax2=0, mx1=0, mn1=0, oks1=0, okb1=0)
    sigs = []                                          # (bar k, d, sl, tp)

    def SLv(k, d, nbars, ot):
        if d < 0:
            v = Hh[k - nbars:k].max() + ot * P[k - 1]
            if v < O[k]: v += 10 * P[k - 1]
        else:
            v = L[k - nbars:k].min() - ot * P[k - 1]
            if v > O[k]: v -= 10 * P[k - 1]
        return v

    def TPv(k, d, N):
        # shift 0 = 第 k 根（只有开盘价），shift s≥1 = 第 k−s 根
        def blk(x):
            idx = [k - sft for sft in range(x, x + N)]
            if idx[-1] < 0: return None
            vals = [(O[k] if i == k else (L[i] if d < 0 else Hh[i])) for i in idx]
            return min(vals) if d < 0 else max(vals)
        x = 0; tp = blk(0)
        while True:
            nx = blk(x + N)
            if nx is None: return tp
            if (d < 0 and tp > nx) or (d > 0 and tp < nx): tp = nx; x += N
            else: return tp

    def opn(k, d, nsl, ot, ntp):
        sigs.append((k, d, SLv(k, d, nsl, ot), TPv(k, d, ntp)))

    for k in range(400, nb):
        if not proc[k] or not np.isfinite(P[k - 1]): continue
        q = 10000 * P[k - 1]                           # 0.0001 价格单位 → 1 点 = P
        def g(i): return mac[i][k - 1], mac[i][k - 2], mac[i][k - 3]
        # ---- 形态 6
        mc, ml, m3 = g(6); maxur, minur = 0.0005 * q, -0.0010 * q
        if mc < maxur: S["sstop"] = 0
        if mc > maxur and S["barnumm"] <= 5 and S["sstop"] == 0: S["barnumm"] += 1
        if S["barnumm"] > 5: S["barnumm"] = 0; S["sstop"] = 1
        if S["barnumm"] < 5 and mc < maxur: S["barnumm"] = 0
        if mc < maxur and S["barnumm"] > 4: S["oksell"] = 1
        if S["oksell"] == 1:
            opn(k, -1, 26, 20, 42); S["oksell"] = 0; S["barnumm"] = 0; S["sstop"] = 0
        if mc > minur: S["stop"] = 0
        if mc < minur and S["barnumms"] <= 5 and S["stop"] == 0: S["barnumms"] += 1
        if S["barnumms"] > 5: S["stop"] = 1; S["barnumms"] = 0
        if S["barnumms"] < 5 and mc > minur: S["barnumms"] = 0
        if mc > minur and S["barnumms"] > 4: S["okbuy"] = 1
        if S["okbuy"] == 1:
            opn(k, 1, 26, 20, 42); S["barnumms"] = 0; S["okbuy"] = 0; S["stop"] = 0
        # ---- 形态 5（止盈根数源码误传 takeprofitbars6=42）
        mc, ml, m3 = g(5); maxur, minur = 0.0015 * q, -0.0030 * q; minu5, maxu5 = -0.0005 * q, 0.0005 * q
        if mc < minu5 and S["stops5"] == 0: S["stops5"] = 1
        if mc > minur and S["stops5"] == 1: S["stops5"] = 0; S["Sb5"] = 1
        if S["Sb5"] == 1 and mc < ml and ml > m3 and mc < minur and ml > minur: S["oks5"] = 1; S["Sb5"] = 0
        if mc > 0: S["stops5"] = 0; S["oks5"] = 0; S["Sb5"] = 0
        if S["oks5"] == 1:
            opn(k, -1, 8, 45, 42); S["oks5"] = 0; S["stops5"] = 0; S["Sb5"] = 0
        if mc > maxu5 and S["stopb5"] == 0: S["stopb5"] = 1
        if mc < 0: S["stopb5"] = 0; S["okb5"] = 0; S["Ss5"] = 0
        if mc < maxur and S["stopb5"] == 1: S["stopb5"] = 0; S["Ss5"] = 1
        if S["Ss5"] == 1 and mc > ml and ml < m3 and mc > maxur and ml < maxur: S["okb5"] = 1; S["Ss5"] = 0
        if S["okb5"] == 1:
            opn(k, 1, 8, 45, 42); S["okb5"] = 0; S["Ss5"] = 0
        # ---- 形态 4
        mc, ml, m3 = g(4); mx4, mn4 = 0.0165 * q, -0.0005 * q
        if mc > mx4 and mc < ml and ml > m3 and S["stops4"] == 0: S["max14"] = ml; S["stops4"] = 1
        if mc < mx4: S["stops4"] = 0; S["max14"] = 0.0
        if S["stops4"] == 1 and mc > mx4 and mc < ml and ml > m3 and ml < S["max14"]: S["oks4"] = 1
        if mc < mx4: S["oks4"] = 0
        if S["oks4"] == 1:
            S["max14"] = 0.0; opn(k, -1, 10, 45, 32); S["oks4"] = 0
        if mc < mn4 and mc > ml and ml < m3 and S["sstop4"] == 0: S["min14"] = ml; S["sstop4"] = 1
        if mc > mn4: S["sstop4"] = 0; S["min14"] = 0.0
        if S["sstop4"] == 1 and mc < mn4 and mc > ml and ml < m3 and ml > S["min14"]: S["okb4"] = 1
        if mc > mx4: S["okb4"] = 0
        if S["okb4"] == 1:
            opn(k, 1, 10, 45, 32); S["okb4"] = 0; S["sstop4"] = 0; S["min14"] = 0.0
        # ---- 形态 3
        mc, ml, m3 = g(3); mx3, mn3, mx13, mn13 = 0.0015 * q, -0.005 * q, 0.004 * q, -0.0005 * q
        if mc > mx13: S["S3"] = 1
        if S["S3"] == 1 and mc < ml and ml > m3 and ml > S["max13"] and S["stops3"] == 0: S["max13"] = ml
        if S["max13"] > 0 and mc < mx3: S["stops3"] = 1
        if mc < mx13: S["stops3"] = 0; S["max13"] = 0.0; S["S3"] = 0
        if (S["stops3"] == 1 and mc > mx3 and mc < ml and ml > m3 and ml > S["max13"] and ml > S["max23"]
                and S["stops13"] == 0): S["max23"] = ml
        if S["max23"] > 0 and mc < mx3: S["stops13"] = 1
        if mc < mx13: S["stops13"] = 0; S["max23"] = 0.0
        if (S["stops13"] == 1 and mc < mx3 and ml < mx3 and m3 < mx3 and mc < ml and ml > m3 and ml < S["max23"]
                and S["oks3"] == 0): S["max33"] = ml; S["oks3"] = 1
        if mc < mx13: S["oks3"] = 0
        if S["oks3"] == 1:
            S["max13"] = S["max23"] = S["max33"] = 0.0; opn(k, -1, 8, 2, 12); S["oks3"] = 0
        if mc < mn3: S["bS3"] = 1
        if S["bS3"] == 1 and mc > ml and ml < m3 and ml < S["min13"] and S["sstops3"] == 0: S["min13"] = ml
        if S["min13"] < 0 and mc > mn3: S["sstops3"] = 1; S["bS3"] = 0
        if mc > mn13: S["sstops3"] = 0; S["min13"] = 0.0; S["bS3"] = 0
        if (S["sstops3"] == 1 and mc < mx3 and mc > ml and ml < m3 and ml < S["min13"] and ml < S["min23"]
                and S["sstops13"] == 0): S["min23"] = ml
        if S["min23"] < 0 and mc > mn3: S["sstops13"] = 1; S["sstops3"] = 0
        if mc > mn13: S["sstops13"] = 0; S["min23"] = 0.0
        if (S["sstops13"] == 1 and mc > mn3 and ml > mn3 and m3 > mn3 and mc > ml and ml < m3 and ml > S["min23"]
                and S["okb3"] == 0): S["min33"] = ml; S["okb3"] = 1; S["sstops13"] = 0
        if mc > mx13: S["okb3"] = 0
        if S["okb3"] == 1:
            opn(k, 1, 8, 2, 12); S["okb3"] = 0; S["sstops13"] = 0; S["min13"] = S["min23"] = S["min33"] = 0.0
        # ---- 形态 2
        mc, ml, m3 = g(2); mx2, mn2 = 0.0045 * q, -0.0035 * q; pp = P[k - 1]
        if mc > 0: S["mx2"] = 1; S["oks2"] = 0
        if mc > ml and ml < m3 and S["mx2"] == 1 and mc > mn2 and mc < 0 and S["oks2"] == 0:
            S["oks2"] = 1; S["vmin2"] = int(abs(ml) / pp)
        vc = int(abs(mc) / pp)
        if S["oks2"] == 1 and mc < ml and ml > m3 and mc < 0 and S["vmin2"] <= vc: S["mx2"] = 0
        if S["oks2"] == 1 and mc < ml and ml > m3 and mc < 0:
            opn(k, -1, 2, 50, 2); S["oks2"] = 0; S["mx2"] = 0
        if mc < 0: S["mn2"] = 1; S["okb2"] = 0
        if mc < mx2 and mc < ml and ml > m3 and S["mn2"] == 1 and mc > 0:
            S["okb2"] = 1; S["vmax2"] = int(abs(ml) / pp)
        if S["okb2"] == 1 and mc > ml and ml < m3 and mc > 0 and S["vmax2"] <= vc: S["mn2"] = 0
        if S["okb2"] == 1 and mc > ml and ml < m3 and mc > 0:
            opn(k, 1, 2, 50, 2); S["okb2"] = 0; S["mn2"] = 0
        # ---- 形态 1
        mc, ml, m3 = g(1); mx1, mn1 = 0.0095 * q, -0.0045 * q
        if mc > mx1: S["mx1"] = 1
        if mc < 0: S["mx1"] = 0
        if mc < mx1 and mc < ml and ml > m3 and S["mx1"] == 1 and mc > 0 and m3 < mx1: S["oks1"] = 1
        if S["oks1"] == 1:
            opn(k, -1, 22, 40, 32); S["oks1"] = 0; S["mx1"] = 0
        if mc < mn1: S["mn1"] = 1
        if mc > 0: S["mn1"] = 0
        if mc > mn1 and mc < 0 and mc > ml and ml < m3 and S["mn1"] == 1 and m3 > mn1: S["okb1"] = 1
        if S["okb1"] == 1:
            opn(k, 1, 22, 40, 32); S["okb1"] = 0; S["mn1"] = 0

    # ---- 执行：每个信号单独一笔；第一次分批平仓（浮盈>5 点 且 收盘在 EMA21 外侧，只在处理时段的新 K 线）当整单平
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; n = len(o); out = []; ea = "mt4_8294_MacdPatternTraderAll"
    C1 = sh(C); E1 = sh(e21); P1 = sh(P)
    candL = np.flatnonzero(proc & (C1 > E1)); candS = np.flatnonzero(proc & (C1 < E1))
    for k, d, sl, tp in sigs:
        if k >= len(first): continue
        s = first[k]; e = o[s]
        if not (np.isfinite(sl) and np.isfinite(tp)): continue
        if d > 0 and not (sl < e < tp): continue       # OrderSend 无效止损止盈 → 不开
        if d < 0 and not (tp < e < sl): continue
        cap = min(s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, sl, tp, 0.0, 0, False)
        cand = candL if d > 0 else candS
        for mb in cand[np.searchsorted(cand, k + 1):]:
            sb = first[mb]
            if sb > m: break
            if d * (o[sb] - e) > 5 * P1[mb]:
                m, px, why = sb, o[sb], 0; break
        out.append(rec(D, ea, c, "H1", s, m, d, e, px, why))
    return out


FUNCS = [X7917, X8246, X8294, X1288, X7700, X48251, X202, X7659, X23239, X1198, X58462, X63698,
         X16727, X22703, X68764, X50850, X21499, X23029, X11468, X59529, X16762]
