# -*- coding: utf-8 -*-
"""第一百二十五轮 第 21 批：list_21.json 里能翻成规则的 EA。规则见 rules_21.md，全部 25 个的去留见 triage_21.json。
小工具（stopsP/at_open/simg/run_g 等）照抄第 19 批的写法。"""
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
    return ((np.asarray(t) + SRV) // DAY + 4) % 7          # 1970-01-01 是周四
def srv_tod_min(t): return ((np.asarray(t) + SRV) % DAY) // MIN


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def adx_ema(B, n):
    """MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.maximum(np.r_[0, np.diff(h)], 0); dn = np.maximum(np.r_[0, -np.diff(l)], 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


@njit(cache=False)
def simg(o, h, l, isb, s, cap, d, e, sl, tp, trm, trail, step, tstart, pcm, first_sl_only):
    """1 分钟逐笔。trm：0 无；1 逐笔 MT5 式（浮盈 > trail+step 且 止损 < 价−(trail+step) → 止损 = 价−trail；step=0 即 MT4 普通移动）；
    2 同 1 但只在新 K 线开盘那一分钟用开盘价做；3 UBS 式（浮盈 ≥ trail+tstart → 新止损 = 价−trail，比旧止损好 step 以上才改）；
    4 只在新 K 线开盘：价−trail−step > 止损 → 止损 = 价−trail（无浮盈条件）。
    pcm ≥ 0：从第 pcm 分钟起价格回到 ≥ 进场价（不亏）就平。返回 (出场分钟, 出场价, 原因)。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if px - e > trail + step and sl < px - (trail + step): sl = px - trail
                elif trm == 4:
                    if px - trail - step > sl: sl = px - trail
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if pcm >= 0 and m >= pcm and h[m] >= e: return m, (o[m] if o[m] >= e else e), 0
            px = h[m]
            if trm == 1:
                if px - e > trail + step and sl < px - (trail + step): sl = px - trail
            elif trm == 3:
                if px - e >= trail + tstart:
                    nw = px - trail
                    if sl <= 0 or nw >= sl + step: sl = nw
        else:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
                elif trm == 4:
                    if sl <= 0 or px + trail + step < sl: sl = px + trail
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if pcm >= 0 and m >= pcm and l[m] <= e: return m, (o[m] if o[m] <= e else e), 0
            px = l[m]
            if trm == 1:
                if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
            elif trm == 3:
                if e - px >= trail + tstart:
                    nw = px + trail
                    if sl <= 0 or nw <= sl - step: sl = nw
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def isb_of(D, B):
    x = np.zeros(len(D["o"]), np.bool_); x[B["first"]] = True; return x
def run_g(D, B, ent, ex, par, trm, coin, ea, tf, overlap=False, reent=False, life=0, maxpos=0):
    """ent[j]=±1：第 j 根收盘信号，第 j+1 根开盘进。ex[j]=+1/−1：第 j 根收盘平多/平空，下一根开盘平。
    par(j,d,e) → (止损价, 止盈价, trail, step)。reent=True：信号在整根 j+1 内有效，空仓（或未满）就在那一分钟开盘进。
    life>0：持有到第 j+1+life 根开盘平。maxpos>0：同方向最多同时持有几笔（overlap=True 时用）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    if isinstance(ex, tuple): exl, exs = ex
    else: exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    out = []; free_at = 0; ends = {1: [], -1: []}
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n; d = int(ent[j])
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        capx = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        if life: capx = min(capx, first[j + 1 + life] if j + 1 + life < nb else n)
        s = a
        while s < b:
            if not overlap and s < free_at:
                if not reent: break
                s = free_at
                if s >= b: break
            if maxpos and sum(1 for x in ends[d] if x > s) >= maxpos:
                if not reent: break
                s = min(x for x in ends[d] if x > s)
                continue
            sl, tp, trail, step = par(j, d, o[s])
            if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail)): break
            cap = min(capx, s + MAXHOLD_MIN, n)
            if cap <= s: break
            m, px, why = simg(o, h, l, isb, s, cap, d, o[s], sl, tp, trm, trail, step, 0.0, -1, False)
            out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
            end = m if why == 0 else m + 1; free_at = end; ends[d].append(end)
            if len(ends[d]) > 50: ends[d] = [x for x in ends[d] if x > s]
            if not reent or end <= s or m >= n - 1: break
            s = end
    return out


def parP(P, slp, tpp, trp=0, stp=0):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, trp * p, stp * p
    return f


# ---------------- 本批新加的小工具 ----------------
def ao_ac(B):
    """AO = SMA5(中价) − SMA34(中价)；AC = AO − SMA5(AO)。"""
    md = (B["h"] + B["l"]) / 2; ao = sma(md, 5) - sma(md, 34); return ao, ao - sma(ao, 5)


def wpr(B, n):
    hh = pd.Series(B["h"]).rolling(n).max().to_numpy(); ll = pd.Series(B["l"]).rolling(n).min().to_numpy()
    rg = hh - ll; return np.where(rg > 0, -100 * (hh - B["c"]) / np.where(rg > 0, rg, 1), np.nan)


@njit(cache=False)
def ama(x, n, fast, slow):
    """MT5 iAMA（Kaufman）：ER = |x−x[n]| / Σ|Δx|，SSC = ER×(fastSC−slowSC)+slowSC，AMA += SSC²×(x−AMA)。"""
    m = len(x); out = np.full(m, np.nan); fs = 2.0 / (fast + 1); ss = 2.0 / (slow + 1)
    if m <= n: return out
    out[n] = x[n]
    for i in range(n + 1, m):
        noise = 0.0
        for k in range(n): noise += abs(x[i - k] - x[i - k - 1])
        er = abs(x[i] - x[i - n]) / noise if noise > 0 else 0.0
        sc = er * (fs - ss) + ss
        out[i] = out[i - 1] + sc * sc * (x[i] - out[i - 1])
    return out


def run_b(D, B, ent, ex, par, trm, coin, ea, tf):
    """单仓、只在新 K 线开盘进；平仓（含信号平仓）那一分钟不再进（源码平仓后 return）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + MAXHOLD_MIN, n)
        sl, tp, trail, step = par(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail)): continue
        m, px, why = simg(o, h, l, isb, s, cap, d, o[s], sl, tp, trm, trail, step, 0.0, -1, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m + 1
    return out


def run_pb(D, B, sig, par, trm, coin, ea, tf):
    """单仓。每根 K 线只在「第一次空仓的时刻」判断一次（源码 PrevBars 只在空仓时更新）：
    开盘时空仓 → 开盘判断（用 sig[k−1]）；开盘时有仓、仓在本根内平掉且不是本根开的 → 平仓后下一分钟判断（仍用 sig[k−1]）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    mb = np.searchsorted(first, np.arange(n), "right") - 1
    out = []; k = 1; s = first[1] if nb > 1 else n
    while k < nb and s < n:
        j = k - 1; d = int(sig[j]) if np.isfinite(sig[j]) else 0
        if d != 0:
            sl, tp, trail, step = par(j, d, o[s])
            if np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail):
                cap = min(s + MAXHOLD_MIN, n)
                m, px, why = simg(o, h, l, isb, s, cap, d, o[s], sl, tp, trm, trail, step, 0.0, -1, False)
                out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
                fr = m if why == 0 else m + 1
                if fr >= n: break
                kf = mb[fr]
                if kf == k or fr == first[kf]: k = kf + 1 if kf == k else kf; s = first[k] if k < nb else n
                else: k = kf; s = fr
                continue
        k += 1; s = first[k] if k < nb else n
    return out


@njit(cache=False)
def simbe(o, h, l, s, cap, d, e, sl, tp, be_trig, be_off, trail, step):
    """逐分钟：先查止损止盈；再保本（浮盈 > be_trig 且止损还在进场价不利一侧 → 止损 = 进场价 ± be_off），
    再 MT5 式移动（浮盈 > trail+step 且 止损 < 价−(trail+step) → 止损 = 价−trail）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if (sl < e or sl == 0) and px - e > be_trig: sl = e + be_off
            if trail > 0 and px - e > trail + step and sl < px - (trail + step): sl = px - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if (sl > e or sl == 0) and e - px > be_trig: sl = e - be_off
            if trail > 0 and e - px > trail + step and (sl > px + (trail + step) or sl == 0): sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


# ---------------- 各 EA ----------------
def _memb8(x, ar):
    """WPR/DeMarker/RSI 共用的梯形隶属度（源码同一写法），返回 5 列。"""
    R = np.zeros((len(x), 5))
    for q in range(4):
        a0, a1 = ar[2 * q], ar[2 * q + 1]
        m = (x >= a0) & (x < a1); f = 1 - (x - a0) / (a1 - a0)
        R[m, q] = f[m]; R[m, q + 1] = 1 - f[m]
        if q < 3:
            m2 = (x >= a1) & (x < ar[2 * q + 2]); R[m2, q + 1] = 1
    R[x < ar[0], 0] = 1; R[x >= ar[7], 4] = 1
    return R


def X17502(D, c):
    """Fuzzy logic（mt5 17502，H1）：Gator/WPR/AC/DeMarker 的模糊打分 Decision，<0.25 买、>0.75 卖；空仓才开；止损 60、止盈 20。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["c"]); md = (B["h"] + B["l"]) / 2
    jaw = lag(smma(md, 13), 8); teeth = lag(smma(md, 8), 5); lips = lag(smma(md, 5), 3)
    SG = (np.abs(jaw - teeth) + np.abs(teeth - lips)) / P            # Gator 上下柱之和，换成点（源码阈值 0.01–0.04 价格 = 100–400 点）
    ag = np.array([100, 200, 300, 400, 400], float)
    Rg = np.zeros((nb, 5))
    m = SG < ag[0]; Rg[m, 0] = 0.5; Rg[m, 4] = 0.5
    m = (SG >= ag[0]) & (SG < ag[1]); v = (1 - (SG - ag[0]) / (ag[1] - ag[0])) / 2
    Rg[m, 0] = v[m]; Rg[m, 1] = (1 - v[m] * 2) / 2; Rg[m, 4] = v[m]; Rg[m, 3] = Rg[m, 1]
    m = (SG >= ag[1]) & (SG < ag[2]); Rg[m, 1] = 0.5; Rg[m, 3] = 0.5
    m = (SG >= ag[2]) & (SG < ag[3]); v = (1 - (SG - ag[2]) / (ag[3] - ag[2])) / 2
    Rg[m, 1] = v[m]; Rg[m, 2] = 1 - v[m] * 2; Rg[m, 3] = v[m]
    m = SG >= ag[3]; Rg[m, 2] = 1
    Rw = _memb8(wpr(B, 14), [-95, -90, -80, -75, -25, -20, -10, -5])
    Rd = _memb8(demarker(B, 14), [0.15, 0.2, 0.25, 0.3, 0.7, 0.75, 0.8, 0.85])
    _, ac = ao_ac(B); a1, a2, a3, a4, a5 = ac, lag(ac, 1), lag(ac, 2), lag(ac, 3), lag(ac, 4)
    tb = np.zeros(nb); ts = np.zeros(nb)
    tb[(a1 < a2) & (a1 < 0) & (a2 < 0)] = 2; tb[(a1 < a2) & (a2 < a3) & (a1 < 0) & (a2 < 0) & (a3 < 0)] = 3
    tb[(a1 < a2) & (a2 < a3) & (a3 < a4) & (a1 < 0) & (a2 < 0) & (a3 < 0) & (a4 < 0)] = 4
    tb[(a1 < a2) & (a2 < a3) & (a3 < a4) & (a4 < a5) & (a1 < 0) & (a2 < 0) & (a3 < 0) & (a4 < 0) & (a5 < 5)] = 5
    ts[(a1 > a2) & (a1 > 0) & (a2 > 0)] = 2; ts[(a1 > a2) & (a2 > a3) & (a1 > 0) & (a2 > 0) & (a3 > 0)] = 3
    ts[(a1 > a2) & (a2 > a3) & (a3 > a4) & (a1 > 0) & (a2 > 0) & (a3 > 0) & (a4 > 0)] = 4
    ts[(a1 > a2) & (a2 > a3) & (a3 > a4) & (a4 > a5) & (a1 > 0) & (a2 > 0) & (a3 > 0) & (a4 > 0) & (a5 > 0)] = 5
    arAC = [0.05, 0.04, 0.03, 0.02, 0.02, 0.03, 0.04, 0.05]
    Ra = np.zeros((nb, 5))
    Ra[(tb == arAC[0]) | (tb == arAC[1]), 0] = 1; Ra[(tb == arAC[2]) | (tb == arAC[3]), 1] = 1     # 整数 vs 小数，永远不等（照字面）
    Ra[(ts == arAC[4]) | (ts == arAC[5]), 3] = 1; Ra[(ts == arAC[6]) | (ts == arAC[7]), 4] = 1
    Ra[(Ra[:, 0] == 0) & (Ra[:, 1] == 0) & (Ra[:, 3] == 0) & (Ra[:, 4] == 0), 2] = 1
    W = [0.133, 0.133, 0.133, 0.268, 0.333]; dec = np.zeros(nb)
    for x in range(4):                                     # 源码只累加 y=0..3（Gator、WPR、AC、DeMarker），RSI 那一行没用上
        S = (Rg[:, x] + Rw[:, x] + Ra[:, x] + Rd[:, x]) * W[x]; dec += S * (0.2 * (x + 1) - 0.1)
    ok = np.isfinite(SG) & np.isfinite(a5) & np.isfinite(Rd.sum(1)) & np.isfinite(wpr(B, 14)) & np.isfinite(demarker(B, 14))
    sig = np.where(ok & (dec > 0.75), -1, np.where(ok & (dec < 0.25), 1, 0)); sig[:60] = 0
    return run_pb(D, B, sig, parP(P, 60, 20), 0, c, "mt5_17502_FuzzyLogic", "H1")


def X48137(D, c):
    """Indices Tester（mt5 48137）：每个服务器日 01:30 买入（只做多），23:30 平；每天最多一笔。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); tod = srv_tod_min(t); day = (t + SRV) // DAY; out = []
    ent = np.flatnonzero((tod >= 90) & (tod < 95))
    if not len(ent): return out
    ent = ent[np.r_[True, day[ent][1:] != day[ent][:-1]]]
    for s in ent:
        dd = day[s]; d_end = np.searchsorted(day, dd + 1)
        cl = s + np.searchsorted(tod[s:d_end], 1410)
        if cl >= d_end: cl = d_end                         # 当天没有 23:30 之后的数据 → 第二天第一分钟平
        if cl >= n: break
        m, px, why = sim(o, h, l, s, cl, 1, o[s], 0.0, 0.0, 0.0, 0, False)
        out.append(rec(D, "mt5_48137_IndicesTester", c, "H1", int(s), int(m), 1, o[s], px, why))
    return out


def X75002(D, c):
    """Aegis Quantum Lite（mt5 75002，H1）：已收盘 K 线 EMA9>EMA21 且 RSI14>48 → 买；EMA9<EMA21 且 RSI<52 → 卖；只在新 K 线开盘、空仓时进；止损止盈各 50 点（源码 500 是 5 位）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]; f, s_ = ema(cl, 9), ema(cl, 21); r = rsi(cl, 14)
    buy = (f > s_) & (r > 48); sell = (f < s_) & (r < 52)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 50), 0, c, "mt5_75002_AegisQuantumLite", "H1")


def X20132(D, c):
    """BHS system（mt5 20132，H1）：新 K 线开盘空仓无挂单时，开盘价 > AMA(15,2,30)[上一根] → 在上方「整数位」挂买入止损（步长 50 点），
    < AMA → 下方整数位挂卖出止损；挂单 1 小时过期；止损 30 点，无止盈；新 K 线开盘时 MT5 式移动 10/步长 1。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    A = ama(B["c"].astype(float), 15, 2, 30); isb = isb_of(D, B); out = []; free_at = 0; ea = "mt5_20132_BHS"
    for k in range(40, nb - 1):
        a = first[k]; b = first[k + 1]
        if a < free_at: continue
        p = P[k - 1]; am = A[k - 1]; price = o[a]
        if not (np.isfinite(p) and np.isfinite(am)) or p <= 0: continue
        stp = 50 * p; rnd = np.round(price / stp) * stp
        if price > am: d = 1; lvl = rnd + stp
        elif price < am: d = -1; lvl = rnd - stp
        else: continue
        end = min(b, a + 59)                               # 过期 = 下单后 1 小时 − 30 秒
        if d > 0: hit = np.flatnonzero(h[a:end] >= lvl)
        else: hit = np.flatnonzero(l[a:end] <= lvl)
        if not len(hit): continue
        s = a + hit[0]; e = max(lvl, o[s]) if d > 0 else min(lvl, o[s])
        sl = lvl - d * 30 * p                              # 止损从挂单价算
        cap = min(s + MAXHOLD_MIN, n)
        m, px, why = simg(o, h, l, isb, s, cap, d, e, sl, 0.0, 2, 10 * p, 1 * p, 0.0, -1, True)
        out.append(rec(D, ea, c, "H1", int(s), int(m), d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


def X22021(D, c):
    """Daydream（mt5 22021，H1）：价格跌破前 25 根最低 → 平空、买；涨破前 25 根最高 → 平多、卖；每根 K 线最多开一笔，不查持仓（可叠加）；
    虚拟止盈 50 点；无止损。"""
    o, h, l, cm = D["o"], D["h"], D["l"], D["c"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    HV = pd.Series(B["h"]).rolling(25).max().shift(1).to_numpy(); LV = pd.Series(B["l"]).rolling(25).min().shift(1).to_numpy()
    mb = np.searchsorted(first, np.arange(n), "right") - 1
    cb = cm < LV[mb]; cs = cm > HV[mb]; idx = np.flatnonzero(cb | cs)
    if not len(idx): return []
    _, fi = np.unique(mb[idx], return_index=True); sigm = idx[fi]           # 每根 K 线第一次出信号的那一分钟
    sigm = sigm[(mb[sigm] >= 26) & (sigm + 1 < n)]
    dirs = np.where(cb[sigm], 1, -1); starts = sigm + 1                       # 分钟收盘确认，下一分钟开盘成交
    sb = starts[dirs > 0]; ss = starts[dirs < 0]; out = []
    for s, d in zip(starts, dirs):
        opp = ss if d > 0 else sb; q = np.searchsorted(opp, s, "right")
        cap = opp[q] if q < len(opp) else n
        cap = min(cap, s + MAXHOLD_MIN, n); p = P[mb[s] - 1] if mb[s] >= 1 else np.nan
        if not np.isfinite(p): continue
        e = o[s]; m, px, why = sim(o, h, l, s, cap, int(d), e, 0.0, e + d * 50 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_22021_Daydream", c, "H1", int(s), int(m), int(d), e, px, why))
    return out


def X18294(D, c):
    """cheduecoglioni（mt5 18294，点数用 H1）：一直在场，先卖；每笔止损止盈各 10 点，平仓后立刻反方向开下一笔（不看盈亏）。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    mb = np.searchsorted(first, np.arange(n), "right") - 1
    if len(first) < 20: return []
    s = first[16]; d = -1; out = []
    while s < n - 1:
        p = P[mb[s] - 1]
        if not np.isfinite(p) or p <= 0: s += 1; continue
        e = o[s]; cap = min(s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 10 * p, e + d * 10 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_18294_cheduecoglioni", c, "H1", int(s), int(m), d, e, px, why))
        s = m if why == 0 else m + 1; d = -d
    return out


def X23086(D, c):
    """Executer AC（mt5 23086，H1）：新 K 线开盘读已收盘 AC[j..j−3]；AC 上升平多以外……：持仓时 AC[j]<AC[j−1] 平多、> 平空；
    空仓时按 AC 正负区间的连续升降开仓；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; _, ac = ao_ac(B)
    a1, a2, a3, a4 = ac, lag(ac, 1), lag(ac, 2), lag(ac, 3)
    pos = (a1 > 0) & (a2 > 0); neg = (a1 < 0) & (a2 < 0)
    conds = [pos & (a1 > a2) & (a2 > a3), pos & (a1 < a2) & (a2 < a3) & (a3 < a4),
             neg & (a1 > a2) & (a2 > a3) & (a3 > a4), neg & (a1 < a2) & (a2 < a3),
             (a1 > 0) & (a2 < 0), (a1 < 0) & (a2 > 0)]
    ent = np.select(conds, [1, -1, 1, -1, 1, -1], 0); ent[:45] = 0; ent[~np.isfinite(a4)] = 0
    ex = np.where(a1 < a2, 1, np.where(a1 > a2, -1, 0))
    return run_b(D, B, ent, ex, parP(P, 50, 50), 0, c, "mt5_23086_ExecuterAC", "H1")


@njit(cache=False)
def _frac_sig(h, l, look):
    """从第 j−2 根往前数，最先遇到的两个分形标记（同一根上下都有算两个）；两个都是上分形 → −1，都是下分形 → +1。"""
    n = len(h); up = np.zeros(n, np.bool_); dn = np.zeros(n, np.bool_); out = np.zeros(n, np.int64)
    for i in range(2, n - 2):
        if h[i] > h[i + 1] and h[i] > h[i + 2] and h[i] >= h[i - 1] and h[i] >= h[i - 2]: up[i] = True
        if l[i] < l[i + 1] and l[i] < l[i + 2] and l[i] <= l[i - 1] and l[i] <= l[i - 2]: dn[i] = True
    for j in range(look + 5, n):
        fu = 0; fd = 0; f = 0
        for i in range(j - 2, j - 2 - look, -1):
            if up[i]: fu += 1; f += 1
            if dn[i]: fd += 1; f += 1
            if f >= 2: break
        if fu == 2: out[j] = -1
        elif fd == 2: out[j] = 1
    return out


def X21348(D, c):
    """cloudxs trade 2（mt5 21348，H1）：随机指标(5,3,3) 在 80 上方信号线下穿主线 → 卖、20 下方 → 买；或最近两个分形都是上分形 → 卖、都是下分形 → 买；
    空仓且当天（服务器日）还没开过仓就进；止损 50，浮盈 ≥ 10 点平。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    M, S = stoch(B, 5, 3, 3)
    sto = np.where((S >= 80) & (lag(S, 1) <= lag(M, 1)) & (S >= M), -1, np.where((S <= 20) & (lag(S, 1) >= lag(M, 1)) & (S <= M), 1, 0))
    fr = _frac_sig(B["h"], B["l"], 100)
    sig = np.where((sto == -1) | (fr == -1), -1, np.where((sto == 1) | (fr == 1), 1, 0)); sig[:110] = 0
    bday = (B["t"] + SRV) // DAY; out = []; free_at = 0; lastday = -1
    for k in range(111, nb):
        d = int(sig[k - 1])
        if d == 0 or bday[k] == lastday: continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        s = max(a, free_at)
        if s >= b: continue
        p = P[k - 1]
        if not np.isfinite(p): continue
        e = o[s]; cap = min(s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 50 * p, e + d * 10 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_21348_cloudxsTrade2", c, "H1", int(s), int(m), d, e, px, why))
        free_at = m if why == 0 else m + 1; lastday = bday[k]
    return out


def X20635(D, c):
    """TwoBarsComparison（mt5 20635，H1）：每根新 K 线开盘，开盘价 > 前两根的开盘价 → 开一笔多并平掉所有空，< → 开一笔空并平掉所有多（每根都开，可叠加）；
    止损 40、止盈 140；浮盈 > 10 点止损移到进场 +5；MT5 式逐笔移动 10/步长 10。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    O = B["o"]; sigk = np.where(O > lag(O, 2), 1, np.where(O < lag(O, 2), -1, 0))       # 第 k 根开盘就知道
    sigk[:20] = 0; out = []
    kb = np.flatnonzero(sigk == 1); ks = np.flatnonzero(sigk == -1)
    for k in np.flatnonzero(sigk != 0):
        d = int(sigk[k]); s = first[k]; opp = ks if d > 0 else kb; q = np.searchsorted(opp, k, "right")
        cap = first[opp[q]] if q < len(opp) else n
        cap = min(cap, s + MAXHOLD_MIN, n); p = P[k - 1]
        if not np.isfinite(p): continue
        e = o[s]
        m, px, why = simbe(o, h, l, s, cap, d, e, e - d * 40 * p, e + d * 140 * p, 10 * p, 5 * p, 10 * p, 10 * p)
        out.append(rec(D, "mt5_20635_TwoBarsComparison", c, "H1", int(s), int(m), d, e, px, why))
    return out


FUNCS = [X17502, X75002, X20132, X22021, X23086, X21348, X20635]
