# -*- coding: utf-8 -*-
"""第 29 批：list_29.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_29.md，25 个的去留见 triage_29.json。
本批没有一个 EA 用 SmoothAlgorithms.mqh；按要求仍 import smooth，但 sma/ema/smma/lwma 用 eng 口径（eng 后导入覆盖同名函数）。"""
from smooth import *
from eng import *
import smooth as S
import numpy as np
import pandas as pd
from numba import njit


# ======================================================================
# 小工具
# ======================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def nostops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond): return np.r_[cond[1:], False]


def S_(x, k):
    """MQL 已收盘序号 k（1 = 刚收盘那根 = 我们的 j）→ 在 j 位置能读到的数组。"""
    return x if k <= 1 else sh(x, k - 1)


def nz(x): return np.nan_to_num(x, nan=0.0)


# ======================================================================
# MT5 口径的内置指标（eng 里没有的）
# ======================================================================
@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0（源码就是 0）。"""
    m = len(x); out = np.zeros(m); pos = np.zeros(m); neg = np.zeros(m)
    if m <= n: return out
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos[n] = sp / n; neg[n] = sn / n
    out[n] = 100 - 100 / (1 + pos[n] / neg[n]) if neg[n] != 0 else (100.0 if pos[n] != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos[i] = (pos[i - 1] * (n - 1) + (d if d > 0 else 0.0)) / n
        neg[i] = (neg[i - 1] * (n - 1) + (-d if d < 0 else 0.0)) / n
        out[i] = 100 - 100 / (1 + pos[i] / neg[i]) if neg[i] != 0 else (100.0 if pos[i] != 0 else 50.0)
    return out


@njit(cache=False)
def cci_price(p, n):
    """iCCI（指定价格）：(p − SMA_n) / (0.015 × 平均绝对偏差，偏差相对当前 SMA)。"""
    m = len(p); out = np.full(m, np.nan)
    for i in range(n - 1, m):
        s = 0.0
        for k in range(n): s += p[i - k]
        a = s / n; dv = 0.0
        for k in range(n): dv += abs(p[i - k] - a)
        dv /= n
        out[i] = (p[i] - a) / (0.015 * dv) if dv != 0 else 0.0
    return out


@njit(cache=False)
def _ema0(x, n):
    """MT5 ExponentialMA 递推，前值从 0 开始（ADX.mq5 的写法）。"""
    pr = 2.0 / (n + 1); out = np.zeros(len(x)); prev = 0.0
    for i in range(1, len(x)):
        prev = x[i] * pr + prev * (1 - pr); out[i] = prev
    return out


def adx_mt5(B, n):
    """MT5 ADX.mq5：+DM/−DM 只留大的一个（相等都为 0），各除以 TR×100，再用 EMA(n) 平滑成 +DI/−DI，DX 再 EMA(n) 成 ADX。"""
    h, l, c = B["h"], B["l"], B["c"]
    pdm = np.maximum(h - sh(h), 0); ndm = np.maximum(sh(l) - l, 0)
    pdm, ndm = nz(pdm), nz(ndm)
    p2 = np.where(pdm > ndm, pdm, 0.0); n2 = np.where(ndm > pdm, ndm, 0.0)
    pc = sh(c); trv = nz(np.maximum(np.maximum(np.abs(h - l), np.abs(h - pc)), np.abs(l - pc)))
    PD = np.where(trv != 0, 100 * p2 / np.where(trv == 0, 1, trv), 0.0); ND = np.where(trv != 0, 100 * n2 / np.where(trv == 0, 1, trv), 0.0)
    PDI = _ema0(PD, n); NDI = _ema0(ND, n); sm = PDI + NDI
    DX = np.where(sm != 0, 100 * np.abs(PDI - NDI) / np.where(sm == 0, 1, sm), 0.0)
    return _ema0(DX, n), PDI, NDI


# ======================================================================
# MQL5 向导 K 线形态 + 振荡器确认（aCandlePatterns.mqh 的 CCandlePattern）
# ======================================================================
def candle_patterns(B, ma_period):
    """CCandlePattern 各形态，在 j（= 源码序号 1）位置给出布尔数组。AvgBody(1) = 序号 1..ma 的平均实体，CloseAvg(k) = SMA(收盘, ma) 序号 k。"""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    body = np.abs(o - c); ab = sma(body, ma_period); ca = sma(c, ma_period)
    O = lambda k: S_(o, k); C = lambda k: S_(c, k); Hh = lambda k: S_(h, k); L = lambda k: S_(l, k)
    AB1 = ab; AB2 = sh(ab); CA = lambda k: S_(ca, k)
    Mid = lambda k: 0.5 * (Hh(k) + L(k)); MOC = lambda k: 0.5 * (O(k) + C(k))
    P = {}
    P["morning_star"] = (O(3) - C(3) > AB1) & (np.abs(C(2) - O(2)) < AB1 * 0.5) & (C(2) < C(3)) & (O(2) < O(3)) & (C(1) > MOC(3))
    P["evening_star"] = (C(3) - O(3) > AB1) & (np.abs(C(2) - O(2)) < AB1 * 0.5) & (C(2) > C(3)) & (O(2) > O(3)) & (C(1) < MOC(3))
    P["hammer"] = (Mid(1) < CA(2)) & (np.minimum(O(1), C(1)) > (Hh(1) - (Hh(1) - L(1)) / 3.0)) & (C(1) < C(2)) & (O(1) < O(2))
    # 上吊线源码括号写错：MathMin(Open(1), Close(1)>上1/3线) 对正价格等价于「收盘在上 1/3」（不是实体在上 1/3）
    P["hanging_man"] = (Mid(1) > CA(2)) & (C(1) > (Hh(1) - (Hh(1) - L(1)) / 3.0)) & (C(1) > C(2)) & (O(1) > O(2))
    P["bull_engulf"] = (O(2) > C(2)) & (C(1) - O(1) > AB1) & (C(1) > O(2)) & (MOC(2) < CA(2)) & (O(1) < C(2))
    P["bear_engulf"] = (O(2) < C(2)) & (O(1) - C(1) > AB1) & (C(1) < O(2)) & (MOC(2) > CA(2)) & (O(1) > C(2))
    P["bull_meeting"] = (O(2) - C(2) > AB1) & (C(1) - O(1) > AB1) & (np.abs(C(1) - C(2)) < 0.1 * AB1)
    P["bear_meeting"] = (C(2) - O(2) > AB1) & (O(1) - C(1) > AB1) & (np.abs(C(1) - C(2)) < 0.1 * AB1)
    P["piercing"] = (C(1) - O(1) > AB1) & (O(2) - C(2) > AB1) & (C(2) > C(1)) & (C(1) < O(2)) & (MOC(2) < CA(2)) & (O(1) < L(2))
    P["dark_cloud"] = (C(2) - O(2) > AB1) & (C(1) < C(2)) & (C(1) > O(2)) & (MOC(2) > CA(1)) & (O(1) > Hh(2))
    return P


def wiz_osc_dir(bull, bear, x, kind):
    """LongCondition/ShortCondition 的投票（80 = 形态+振荡器确认，40 = 振荡器穿越，后者覆盖前者），返回 Direction = L − S。"""
    x1 = x; x2 = sh(x)
    if kind == "rsi":
        L = np.where(bull & (x1 < 40), 80, 0)
        L = np.where(((x1 > 30) & (x2 < 30)) | ((x1 > 70) & (x2 < 70)), 40, L)
        Sx = np.where(bear & (x1 > 60), 80, 0)
        Sx = np.where(((x1 < 70) & (x2 > 70)) | ((x1 < 30) & (x2 > 30)), 40, Sx)
    else:  # cci
        L = np.where(bull & (x1 < -50), 80, 0)
        L = np.where(((x1 > -80) & (x2 < -80)) | ((x1 < 80) & (x2 > 80)), 40, L)
        Sx = np.where(bear & (x1 > 50), 80, 0)
        Sx = np.where(((x1 < 80) & (x2 > 80)) | ((x1 < -80) & (x2 > -80)), 40, Sx)
    return (L - Sx).astype(float)


def wiz_book(D, B, dirv, c, ea, warm):
    """CExpert：每根新 K 线一次。方向 ≥ 40 开多/反手，≤ −40 开空/反手；方向 ≤ −20 平多，≥ 20 平空。无止损止盈（Signal_StopLevel=0）。"""
    ent = np.where(dirv >= 40, 1, np.where(dirv <= -40, -1, 0)); ex = np.where(dirv <= -20, 1, np.where(dirv >= 20, -1, 0))
    ent[:warm] = 0; ex[:warm] = 0
    return run_book(D, B, ent, ex, nostops, 0, c, ea, "H1")


def _wiz(D, c, ea, ma_p, bullk, beark, osc, osc_p):
    B = bars(D, H); pat = candle_patterns(B, ma_p)
    x = rsi_mt5(B["c"], osc_p) if osc == "rsi" else cci_price(B["c"], osc_p)
    dirv = wiz_osc_dir(pat[bullk], pat[beark], x, osc)
    return wiz_book(D, B, dirv, c, ea, max(osc_p, ma_p) + 5)


def X324(D, c):   # Morning/Evening Star + RSI(47)，MA 3
    return _wiz(D, c, "mt5_324_MS_ES_RSI", 3, "morning_star", "evening_star", "rsi", 47)


def X317(D, c):   # Hammer/Hanging Man + RSI(33)，MA 2
    return _wiz(D, c, "mt5_317_H_HM_RSI", 2, "hammer", "hanging_man", "rsi", 33)


def X308(D, c):   # Bullish/Bearish Engulfing + RSI(11)，MA 5
    return _wiz(D, c, "mt5_308_BE_BE_RSI", 5, "bull_engulf", "bear_engulf", "rsi", 11)


def X321(D, c):   # Meeting Lines + RSI(11)，MA 3
    return _wiz(D, c, "mt5_321_ML_RSI", 3, "bull_meeting", "bear_meeting", "rsi", 11)


def X322(D, c):   # Morning/Evening Star + CCI(25)，MA 5
    return _wiz(D, c, "mt5_322_MS_ES_CCI", 5, "morning_star", "evening_star", "cci", 25)


def X298(D, c):   # Dark Cloud / Piercing + CCI(49)，MA 11
    return _wiz(D, c, "mt5_298_DC_PL_CCI", 11, "piercing", "dark_cloud", "cci", 49)


def X300(D, c):   # Dark Cloud / Piercing + RSI(20)，MA 14
    return _wiz(D, c, "mt5_300_DC_PL_RSI", 14, "piercing", "dark_cloud", "rsi", 20)


# ======================================================================
# 258 MA_Crossover_ADX（老式 CSignalADX_MA）
# ======================================================================
def X258(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    e = ema(B["c"], 39); adxm, pdi, ndi = adx_mt5(B, 33)
    dE0 = e - sh(e); dE1 = sh(dE0)                    # StateEMA(0)、StateEMA(1)：shift 0→j，1→j−1
    sc1 = sh(B["c"] - e)                              # StateClose(1)
    st = pdi - ndi
    buy = (dE0 > 0) & (dE1 > 0) & (sc1 > 0) & (adxm > 22.0) & (st > 0)
    sell = (dE0 < 0) & (dE1 < 0) & (sc1 < 0) & (adxm > 22.0) & (st < 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(sell, 1, np.where(buy, -1, 0))
    ent[:120] = 0; ex[:120] = 0
    return run_book(D, B, ent, ex, stopsP(P, 400, 900, 0), 0, c, "mt5_258_MA_Crossover_ADX", "H1")


# ======================================================================
# 267 Expert_Alligator（老式 CSignalAlligator，有 m_crossed 状态）
# ======================================================================
def X267(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4)
    lips = S.smma(md, 5); teeth = S.smma(md, 8); jaw = S.smma(md, 13)
    # Lips(k) = SMMA5 在源码序号 k+3 的值（线右移 3），= 我们 j−(k+2)；Teeth(k) → j−(k+4)；Jaw(k) → j−(k+7)
    Lp = lambda k: sh(lips, k + 2) if k + 2 > 0 else lips
    Tp = lambda k: sh(teeth, k + 4); Jw = lambda k: sh(jaw, k + 7)
    LT = {k: Lp(k) - Tp(k) for k in (-2, -1, 0, 1)}; TJ = {k: Tp(k) - Jw(k) for k in (-2, -1, 0, 1)}; LJ1 = Lp(1) - Jw(1)
    upf = (LT[-2] >= LT[-1]) & (LT[-1] >= LT[0]) & (LT[0] >= 0) & (TJ[-2] >= TJ[-1]) & (TJ[-1] >= TJ[0]) & (TJ[0] >= 0)
    dnf = (LT[-2] <= LT[-1]) & (LT[-1] <= LT[0]) & (LT[0] <= 0) & (TJ[-2] <= TJ[-1]) & (TJ[-1] <= TJ[0]) & (TJ[0] <= 0)
    cl_long = (LT[-1] < 0) & (LT[0] >= 0) & (LT[1] > 0)
    cl_short = (LT[-1] > 0) & (LT[0] <= 0) & (LT[1] < 0)
    sep = (np.abs(LT[1]) > 5 * P) | (np.abs(TJ[1]) > 5 * P) | (np.abs(LJ1) > 5 * P)
    o = D["o"]; first = B["first"]; nb = len(first); n = len(o)
    out = []; st = {"crossed": False}; pos = 0; se = 0

    def check_cross(j):
        if not st["crossed"]: return False
        if sep[j]: st["crossed"] = False
        return st["crossed"]

    def open_long(j):
        if check_cross(j): return False
        if upf[j]: st["crossed"] = True
        return st["crossed"]

    def open_short(j):
        if check_cross(j): return False
        if dnf[j]: st["crossed"] = True
        return st["crossed"]

    def close_at(m):
        out.append(rec(D, "mt5_267_Alligator", c, "H1", se, m, pos, o[se], o[m], 0))

    for j in range(40, nb - 1):
        s = first[j + 1]
        if pos != 0 and s >= se + MAXHOLD_MIN:
            close_at(se + MAXHOLD_MIN); pos = 0
        if not np.isfinite(P[j]): continue
        if pos != 0:
            clx = cl_long[j] if pos > 0 else cl_short[j]
            if clx:
                rv = open_short(j) if pos > 0 else open_long(j)     # CheckReverse
                if rv:
                    close_at(s); pos = -pos; se = s; continue
                close_at(s); pos = 0                                  # CheckClose，再进 CheckOpen
            else:
                continue
        if open_long(j): pos = 1; se = s; continue
        if open_short(j): pos = -1; se = s; continue
    if pos != 0: close_at(min(se + MAXHOLD_MIN, n - 1))
    return out


# ======================================================================
# 913 EA_MARSI + 指标 EMA_RSI_VA
# ======================================================================
@njit(cache=False)
def ema_rsi_va(price, rsi, rsi_period, ema_periods):
    """EMA_RSI_VA：EMA 周期 = EMAPeriods × (5+100/RSIPeriod)/(0.06+0.92v+0.02v²)，v = |RSI−50|+1（下限 1）；
    起点 start = 2×RSIPeriod，Label[start−1] = 价格。"""
    n = len(price); out = np.full(n, np.nan); st = 2 * rsi_period
    if st - 1 >= n: return out
    out[st - 1] = price[st - 1]
    for i in range(st, n):
        v = abs(rsi[i] - 50.0) + 1.0
        multi = (5.0 + 100.0 / rsi_period) / (0.06 + 0.92 * v + 0.02 * v * v)
        p = multi * ema_periods
        if p < 1.0: p = 1.0
        out[i] = price[i] * 2.0 / (p + 1.0) + out[i - 1] * (1.0 - 2.0 / (p + 1.0))
    return out


def X913(D, c):
    B = bars(D, H); cl = B["c"]
    slow = ema_rsi_va(cl, rsi_mt5(cl, 310), 310, 40.0); fast = ema_rsi_va(cl, rsi_mt5(cl, 200), 200, 50.0)
    s1, f1, s2, f2 = slow, fast, sh(slow), sh(fast)
    sell = (s2 < f2) & (s1 >= f1); buy = (s2 > f2) & (s1 <= f1)     # 慢线上穿快线 → 卖（源码 open(1)）
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, nostops, 0, c, "mt5_913_EA_MARSI", "H1")


# ======================================================================
# 1031 EA_AML + 指标 AML（Adaptive Market Level）
# ======================================================================
@njit(cache=False)
def aml_ind(o, h, l, c, F, lag, thr):
    """AML 逐行：分形维数 dim = log2((R1+R2)/R3)，alpha = exp(−Lag(dim−1)) 夹到 [0.01,1]，价格 (H+L+2O+2C)/6 做 EMA；
    只有 |Smooth − Smooth[Count[Lag]]| ≥ thr 才更新输出，否则沿用上一根。
    源码 Recount_ArrayZeroPos 写死 7 个格子，Count[7..Lag] 永远是 0 → 比较对象是「最近一次写进 0 号格子的值」，照搬。
    thr = Lag²×_Point（按 bar 传入，已换成 ATR 口径）。"""
    n = len(c); out = np.full(n, np.nan); size = lag + 1
    if size < 7: size = 7
    Cnt = np.zeros(size, np.int64); Sm = np.zeros(size); cnt = 1
    t0 = F + lag
    for t in range(t0, n):
        a = t - F + 1
        if a < 0: a = 0
        mx = h[a]; mn = l[a]
        for q in range(a, t + 1):
            if h[q] > mx: mx = h[q]
            if l[q] < mn: mn = l[q]
        R1 = (mx - mn) / F
        b = t - 2 * F + 1
        if b < 0: b = 0
        e = t - F
        mx = h[b]; mn = l[b]
        for q in range(b, e + 1):
            if h[q] > mx: mx = h[q]
            if l[q] < mn: mn = l[q]
        R2 = (mx - mn) / F
        mx = h[b]; mn = l[b]
        for q in range(b, t + 1):
            if h[q] > mx: mx = h[q]
            if l[q] < mn: mn = l[q]
        R3 = (mx - mn) / (2 * F)
        dim = 0.0
        if R1 + R2 > 0 and R3 > 0: dim = (np.log(R1 + R2) - np.log(R3)) * 1.44269504088896
        alpha = np.exp(-lag * (dim - 1.0))
        if alpha > 1.0: alpha = 1.0
        if alpha < 0.01: alpha = 0.01
        pr = (h[t] + l[t] + 2 * o[t] + 2 * c[t]) / 6
        Sm[Cnt[0]] = alpha * pr + (1.0 - alpha) * Sm[Cnt[1]]
        if abs(Sm[Cnt[0]] - Sm[Cnt[lag]]) >= thr[t]: out[t] = Sm[Cnt[0]]
        else: out[t] = out[t - 1]
        if t < n - 1:
            cnt -= 1
            if cnt < 0: cnt = 6
            for iii in range(7):
                numb = iii + cnt
                if numb > 6: numb -= 7
                Cnt[iii] = numb
    return out


def X1031(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    thr = np.nan_to_num(18 * 18 / 10.0 * P, nan=np.inf)          # Lag²=324 个 5 位点 = 32.4 点
    a = aml_ind(B["o"], B["h"], B["l"], B["c"], 70, 18, thr)
    o, cl = B["o"], B["c"]
    buy = (a >= o) & (a <= cl); sell = (a <= o) & (a >= cl)
    both = buy & sell; buy &= ~both; sell &= ~both
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 50, 350, 0), 0, c, "mt5_1031_EA_AML", "H1")


# ======================================================================
# 8297 Natuseko Protrader 4H
# ======================================================================
@njit(cache=False)
def _sim_flag(o, h, l, first, k0, s, cap, d, e, sl, flag, thr):
    """止损 sl 固定；在「flag[k] 为真」的 K 线 k 里，浮盈达到 thr[k] 就平（相当于这根里挂一个止盈）。"""
    nb = len(first); n = len(o); k = k0; m = s
    while m < cap:
        while k + 1 < nb and first[k + 1] <= m: k += 1
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if flag[k] and h[m] >= e + thr[k]:
                tp = e + thr[k]; return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if flag[k] and l[m] <= e - thr[k]:
                tp = e - thr[k]; return m, (tp if o[m] > tp else o[m]), 2
        m += 1
    if cap < n: return cap, o[cap], 0
    return n - 1, o[n - 1], 0


def X8297(D, c):
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    o, h, l, cl = B["o"], B["h"], B["l"], B["c"]
    e13, e21, e55 = ema(cl, 13), ema(cl, 21), ema(cl, 55)
    mc = ema(cl, 5) - ema(cl, 200)                                # iMACD(5,200,1) 主线
    bbm = sum(sh(mc, k) if k else mc for k in range(10)) / 20.0   # iBandsOnArray(macd[1000],20) 只有 10 个真值、其余 10 个是 0
    msma = (mc + sh(mc) + sh(mc, 2)) / 3.0
    rs = rsi(cl, 21); pb = psar(h, l, 0.02, 0.2)
    up = np.abs(h - cl); body = np.abs(cl - o); lo = np.abs(o - l)
    shape = (body > 0) & (body > lo) & (body > up)
    mainL = (e13 > e21) & (e13 > e55) & (rs > 50) & (rs < 65) & (mc > msma) & (mc > bbm) & (msma > bbm) & shape & (pb < cl)
    mainS = (e13 < e21) & (e13 < e55) & (rs < 50) & (rs > 35) & (mc < msma) & (mc < bbm) & (msma < bbm) & shape & (pb > cl)
    nearL = (cl - e55) < 100 * P; nearS = (e55 - cl) < 100 * P
    waitL = (l <= e13) & (rs < 65) & (pb < cl); waitS = (h >= e13) & (rs > 35) & (pb > cl)
    flagL = np.r_[False, ((rs > 65) | (pb > cl) | (rs < 50))[:-1]]   # 第 k 根里用 k−1 根的 RSI/SAR 判断
    flagS = np.r_[False, ((rs < 35) | (pb < cl) | (rs > 50))[:-1]]
    thr = nz(sh(5 * P))                                           # OrderProfit()>5（0.1 手 = 5 点）
    D_o, D_h, D_l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(D_o); out = []
    for d, mainc, nearc, waitc, flag in ((1, mainL, nearL, waitL, flagL), (-1, mainS, nearS, waitS, flagS)):
        wait = False; free = 0
        for k in range(210, nb):
            j = k - 1; s = first[k]
            if s < free or not np.isfinite(P[j]): continue
            go = False
            if mainc[j]:
                if nearc[j]: go = True
                else: wait = True
            if not go and wait and waitc[j]:
                go = True; wait = False
            if not go: continue
            e = D_o[s]; sl = e55[j]
            if (d > 0 and sl >= e) or (d < 0 and sl <= e): continue   # 止损在错误一侧，OrderSend 失败
            m, px, why = _sim_flag(D_o, D_h, D_l, first, k, s, min(s + MAXHOLD_MIN, n), d, e, sl, flag, thr)
            out.append(rec(D, "mt4_8297_Natuseko4H", c, "H4", s, m, d, e, px, why)); free = m if why == 0 else m + 1
    out.sort(key=lambda r: r["s"])
    return out


# ======================================================================
# 8250 3MaCross_EA + 指标 _3 MA Cross w_Alert v2（Price Channel 默认不用：AutoStopLoss=false）
# ======================================================================
def ma3cross_arrows(B, fp=2, mp=4, sp=30):
    """箭头在 i 处：快/中线在 i+2→i+1 之间上穿慢线，且 i−1 处仍在上方。EA 读 i=1；按 shift 0→j 统一平移：now=j−1，prev=j−2，after=j。"""
    cl = B["c"]; f, m, s = ema(cl, fp), ema(cl, mp), ema(cl, sp)
    fn, mn_, sn = sh(f), sh(m), sh(s); fpv, mpv, spv = sh(f, 2), sh(m, 2), sh(s, 2)
    up = ((fn > sn) & (fpv <= spv) & (f > s) & (mn_ > sn)) | ((fn > sn) & (mn_ > sn) & (mpv <= spv) & (m > s))
    dn = ((fn < sn) & (fpv >= spv) & (f < s) & (mn_ < sn)) | ((fn < sn) & (mn_ < sn) & (mpv >= spv) & (m < s))
    return up, dn


def X8250(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; up, dn = ma3cross_arrows(B)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ex = np.where(dn, 1, np.where(up, -1, 0))
    ent[:40] = 0; ex[:40] = 0
    return run_book(D, B, ent, ex, stopsP(P, 40, 0, 0), 0, c, "mt4_8250_3MaCross", "H1")


# ======================================================================
# 14277 Divergence（Scriptong），基础指标 WILLIAM_BLAU = EMA2(收) − EMA8000(收)
# ======================================================================
@njit(cache=False)
def _bext_ind(ind, k, q, size):
    if q + 2 >= size or q < 0: return 0
    a = k - 1 - q
    if a - 2 < 0: return 0
    r = ind[a]; ce = ind[a - 1]; le = ind[a - 2]
    if ce < r and ce < le: return 1      # MIN
    if ce > r and ce > le: return 2      # MAX
    return 0


@njit(cache=False)
def _cls(c, k, s):
    if s < 0 or s > k: return 0.0
    return c[k - s]


@njit(cache=False)
def _bext_close(c, k, s, total):
    if s + 2 >= total or s < 0: return 0
    r = _cls(c, k, s); ce = _cls(c, k, s + 1); le = _cls(c, k, s + 2)
    if ce < r and ce < le: return 1
    if ce > r and ce > le: return 2
    return 0


@njit(cache=False)
def _mkt_at(c, k, bi, total, t, itv):
    lim = min(bi + itv, total - 2)
    for i in range(bi, lim):
        if _bext_close(c, k, i, total) == t: return i
    return -1


@njit(cache=False)
def _ind_at(ind, k, bi, t, itv, size):
    lim = min(bi + itv, size - 2)
    for i in range(bi, lim):
        if _bext_ind(ind, k, i, size) == t: return i
    return -1


@njit(cache=False)
def _line_break(c, k, t, left, right, lv, rv):
    if left == right: return True
    kk = (lv - rv) / (left - right); bb = rv - kk * right
    for i in range(left - 1, right, -1):
        line = kk * i + bb; base = _cls(c, k, i)    # 指标线也和收盘价比（源码悬空 else 的 bug，照搬）
        if t == 2 and line < base: return True
        if t == 1 and line > base: return True
    return False


@njit(cache=False)
def _define(ind, c, l, h, k, bi, t, rB, lB, pR, pL, size):
    lB += 1; rB += 1; iR = rB - bi; iL = lB - bi
    if iR < 0 or iR >= size or iL <= iR or iL >= size: return False, 0.0
    pR += 1; pL += 1
    vR = ind[k - 1 - iR]; vL = ind[k - 1 - iL]; pvR = _cls(c, k, pR); pvL = _cls(c, k, pL)
    if (vR > vL and pvR > pvL) or (vR < vL and pvR < pvL): return False, 0.0
    if _line_break(c, k, t, iL, iR, vL, vR): return False, 0.0
    if _line_break(c, k, t, pL, pR, pvL, pvR): return False, 0.0
    a = k - pL
    if a < 0: a = 0
    if t == 2:
        x = h[a]
        for q in range(a, k - pR + 1):
            if h[q] > x: x = h[q]
    else:
        x = l[a]
        for q in range(a, k - pR + 1):
            if l[q] < x: x = l[q]
    return True, x


@njit(cache=False)
def _search(ind, c, l, h, k, bi, total, rI, rP, t, depth, itv, size, res):
    last = min(bi + 1 + depth, total)
    for i in range(max(rI, rP) + 1, last):
        lI = i; lP = i
        tt = _bext_ind(ind, k, i - bi, size)
        if tt != t:
            tt = _bext_close(c, k, i, total)
            if tt != t: continue
            q = _ind_at(ind, k, i - bi, tt, itv, size)
            if q < 0: continue
            lI = q + bi
        else:
            q = _mkt_at(c, k, i, total, tt, itv)
            if q < 0: continue
            lP = q
        ok, x = _define(ind, c, l, h, k, bi, t, rI, lI, rP, lP, size)
        if ok:
            res[0] = 1.0 if t == 1 else -1.0; res[1] = x


@njit(cache=False)
def divergence_signals(ind, c, l, h, depth, itv, size, start):
    """每根新 K 线 k 开盘时 ProcessBar(1)：返回 sig[k]（+1 看涨背离 / −1 看跌背离 / 0）和极值价 ext[k]（最后找到的那一个）。"""
    n = len(c); sig = np.zeros(n); ext = np.full(n, np.nan); res = np.zeros(2)
    for k in range(start, n):
        total = k + 1; res[0] = 0.0; res[1] = np.nan; bi = 1
        t = _bext_ind(ind, k, 0, size)
        if t != 0:
            pe = _mkt_at(c, k, bi, total, t, itv)
            if pe >= 0: _search(ind, c, l, h, k, bi, total, bi, pe, t, depth, itv, size, res)
        t = _bext_close(c, k, bi, total)
        if t != 0:
            ie = _ind_at(ind, k, 0, t, itv, size)
            if ie >= 0: _search(ind, c, l, h, k, bi, total, ie + bi, bi, t, depth, itv, size, res)
        sig[k] = res[0]; ext[k] = res[1]
    return sig, ext


def X14277(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    ind = ema(cl, 2) - ema(cl, 8000)
    sig, ext = divergence_signals(ind, cl, B["l"], B["h"], 20, 10, 20 + 1 + 10 + 3, 100)
    ent = at_open(sig).astype(int); exn = at_open(ext)               # 第 k 根开盘的信号 → 放到 j=k−1
    ex = np.where(ent < 0, 1, np.where(ent > 0, -1, 0))

    def stops(j, d, e):
        x = exn[j]; p = P[j]
        if not np.isfinite(x) or not np.isfinite(p): return np.nan, np.nan, np.nan
        sl = x - p if d > 0 else x + p                             # 偏移 1 点（i_slOffset=1×10×5 位 Point）
        if (d > 0 and sl >= e) or (d < 0 and sl <= e): return np.nan, np.nan, np.nan
        return sl, e + d * 2.0 * abs(e - sl), 0.0
    return run_book(D, B, ent, ex, stops, 0, c, "mt4_14277_Divergence", "H1")


# ======================================================================
# 8131 1-2-3 + 指标 RelDownTrLen / RelUpTrLen（凸包找最长趋势段）
# ======================================================================
@njit(cache=False)
def _bmax(BO, BC, k, i, px):
    if i == 0: return max(BO[k], px)
    return max(BO[k - i], BC[k - i])


@njit(cache=False)
def _bmin(BO, BC, k, i, px):
    if i == 0: return min(BO[k], px)
    return min(BO[k - i], BC[k - i])


@njit(cache=False)
def _valley(BO, BC, k, px, mx, mn, st, cnt):
    for i in range(st, st + cnt):
        if k - i - 1 < 0: return -1
        v = _bmin(BO, BC, k, i, px)
        if _bmax(BO, BC, k, i, px) > mx or v < mn: return -1
        if i > 0 and v < _bmin(BO, BC, k, i + 1, px) and v < _bmin(BO, BC, k, i - 1, px): return i
    return -1


@njit(cache=False)
def _peak(BO, BC, k, px, mx, mn, st, cnt):
    for i in range(st, st + cnt):
        if k - i - 1 < 0: return -1
        v = _bmax(BO, BC, k, i, px)
        if v > mx or _bmin(BO, BC, k, i, px) < mn: return -1
        if i > 0 and v > _bmax(BO, BC, k, i + 1, px) and v > _bmax(BO, BC, k, i - 1, px): return i
    return -1


@njit(cache=False)
def rel_tr_len(BO, BC, k, btp, start, down):
    """RelDownTrLen（down=True，实体高点的上凸包）/ RelUpTrLen（实体低点的下凸包）：最长下降（上升）边长 ÷ barsToProcess。
    第 0 根（未收盘）不用：从 StartingBarNumber+1 开始取 btp 根。"""
    if btp <= 2: return np.nan
    if k - start - btp < 0: return np.nan
    v = np.empty(btp)
    for i in range(1, btp + 1):
        a = BO[k - start - i]; b = BC[k - start - i]
        v[i - 1] = max(a, b) if down else min(a, b)
    idx = np.zeros(btp, np.int64); idx[0] = 0; idx[1] = 1; ch = 1
    for i in range(2, btp):
        ch += 1; idx[ch] = i
        x0 = float(idx[ch - 2]); y0 = v[idx[ch - 2]]; x1 = float(idx[ch - 1]); y1 = v[idx[ch - 1]]; x2 = float(idx[ch]); y2 = v[idx[ch]]
        while True:
            il = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            cond = (il >= 0) if down else (il <= 0)
            if not (cond and ch >= 2): break
            idx[ch - 1] = idx[ch]; ch -= 1
            if ch >= 2:
                x0 = float(idx[ch - 2]); y0 = v[idx[ch - 2]]; x1 = float(idx[ch - 1]); y1 = v[idx[ch - 1]]; x2 = float(idx[ch]); y2 = v[idx[ch]]
    best = 0
    for i in range(ch):
        s0 = idx[i]; e0 = idx[i + 1]; L = e0 - s0
        ok = (v[s0] < v[e0]) if down else (v[s0] > v[e0])
        if L > best and ok: best = L
    if best == 0: return 0.0
    return best / btp


@njit(cache=False)
def _sim_trail(o, h, l, s, cap, d, e, sl, tp, trail):
    """MT4 移动：浮盈 > trail 时止损移到 价−trail（只往有利方向）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if trail > 0 and h[m] - e > trail and h[m] - trail > sl: sl = h[m] - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if trail > 0 and e - l[m] > trail and (sl <= 0 or l[m] + trail < sl): sl = l[m] + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def _run123(o, h, l, c, first, BO, BC, mm, ms, e12, e26, P, maxhold):
    """逐分钟（用分钟收盘价当 Ask/Bid）检查 1-2-3 形态，成立就下一分钟开盘进场。返回 [s, m, d, e, px, why] 列表。"""
    nb = len(first); n = len(o); out = []; free = 0
    a12 = 2.0 / 13.0; a26 = 2.0 / 27.0
    for k in range(130, nb):
        p = P[k - 1]
        if not np.isfinite(p): continue
        mend = first[k + 1] if k + 1 < nb else n
        ssum = 0.0
        for q in range(1, 9): ssum += mm[k - q]
        mp = mm[k - 1]; sp = ms[k - 1]
        for m in range(first[k], mend):
            if m < free or m + 1 >= n: continue
            px = c[m]
            x12 = e12[k - 1] + a12 * (px - e12[k - 1]); x26 = e26[k - 1] + a26 * (px - e26[k - 1])
            mc = x12 - x26; sc = (ssum + mc) / 9.0
            buyM = (mc > sc and mp < sp) or (mc > 0 and mp < 0)
            sellM = (mc < sc and mp > sp) or (mc < 0 and mp > 0)
            d = 0; sl = 0.0; tp = 0.0
            if buyM:
                p3 = _valley(BO, BC, k, px, px, -1e300, 1, 100)
                if p3 > 0:
                    l3 = _bmin(BO, BC, k, p3, px)
                    p2 = _peak(BO, BC, k, px, px, l3, p3 + 1, 100)
                    if p2 > 0:
                        l2 = _bmax(BO, BC, k, p2, px)
                        p1 = _valley(BO, BC, k, px, l2, -1e300, p2 + 1, 100)
                        if p1 > 0 and px - l2 <= 5 * p and mm[k - p3] > 0:
                            dn = rel_tr_len(BO, BC, k, 100, p1, True); upl = rel_tr_len(BO, BC, k, p1, 1, False)
                            if np.isfinite(dn) and np.isfinite(upl) and dn / (upl + 0.001) > 4 and (l2 - l3) > 13 * p:
                                d = 1; sl = l3 - p; tp = px + (l2 - l3)
            if d == 0 and sellM:
                p3 = _peak(BO, BC, k, px, 1e300, px, 1, 100)
                if p3 > 0:
                    l3 = _bmax(BO, BC, k, p3, px)
                    p2 = _valley(BO, BC, k, px, l3, px, p3 + 1, 100)
                    if p2 > 0:
                        l2 = _bmin(BO, BC, k, p2, px)
                        p1 = _peak(BO, BC, k, px, 1e300, l2, p2 + 1, 100)
                        if p1 > 0 and abs(px - l2) <= 5 * p and mm[k - p3] < 0:
                            dn = rel_tr_len(BO, BC, k, 100, p1, True); upl = rel_tr_len(BO, BC, k, p1, 1, False)
                            if np.isfinite(dn) and np.isfinite(upl) and upl / (dn + 0.001) > 4 and abs(l2 - l3) > 13 * p:
                                d = -1; sl = l3 + p; tp = px - abs(l2 - l3)
            if d != 0:
                s = m + 1; e = o[s]
                if (d > 0 and (sl >= e or tp <= e)) or (d < 0 and (sl <= e or tp >= e)): continue
                cap = min(s + maxhold, n)
                mx, xp, why = _sim_trail(o, h, l, s, cap, d, e, sl, tp, 30 * p)
                out.append((float(s), float(mx), float(d), e, xp, float(why)))
                free = mx if why == 0 else mx + 1
    return out


def X8131(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    mm, ms = macd(cl, 12, 26, 9); e12, e26 = ema(cl, 12), ema(cl, 26)
    res = _run123(D["o"], D["h"], D["l"], D["c"], B["first"], B["o"], cl, nz(mm), nz(ms), e12, e26, P, MAXHOLD_MIN)
    return [rec(D, "mt4_8131_123", c, "H1", int(s), int(m), int(d), e, px, int(why)) for s, m, d, e, px, why in res]


FUNCS = [X324, X317, X308, X321, X322, X298, X300, X258, X267, X913, X1031, X8297, X8250, X14277, X8131]
