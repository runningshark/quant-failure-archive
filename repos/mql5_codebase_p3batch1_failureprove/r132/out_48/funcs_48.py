# -*- coding: utf-8 -*-
"""第 48 批（第三阶段：粗筛误排除后复查的 EA）：list_48.json 里能翻成规则的 EA。
规则见 rules_48.md，全部 25 个的去留见 triage_48.json。本批没有用到 SmoothAlgorithms；
自定义指标只有 23234 的 BullsBearsEyes（翻在 bbe_ind 里）。"""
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
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[np.asarray(cond)[1:], False]


def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_mod(t): return ((np.asarray(t) + SRV) // MIN) % 1440
def srv_dow(t): return (((np.asarray(t) + SRV) // DAY) + 4) % 7      # 0=周日 … 5=周五


def ptsB(B, tf): return atr(B, 14) / PTS[tf]


def lwma_f(x, n):
    """LWMA（权重 1..n，最新权重 n），卷积实现，前 n−1 根为 NaN。"""
    x = np.asarray(x, float); k = np.arange(n, 0, -1, dtype=float)
    y = np.convolve(x, k)[:len(x)] / (n * (n + 1) / 2.0); y[:n - 1] = np.nan
    return y


def wsum_f(x, n):
    """S[t] = Σ_{i=1..n} i·x[t−n+i]（最新权重 n），不除权重和。"""
    x = np.asarray(x, float); k = np.arange(n, 0, -1, dtype=float)
    y = np.convolve(x, k)[:len(x)].copy(); y[:n - 1] = np.nan
    return y


def ac_ind(B):
    """MT4/MT5 AC：AO = SMA5(中价) − SMA34(中价)，AC = AO − SMA5(AO)。"""
    med = (B["h"] + B["l"]) / 2; ao = sma(med, 5) - sma(med, 34)
    return ao - sma(ao, 5)


def isbar_arr(D, B):
    b = np.zeros(len(D["o"]), bool); b[B["first"]] = True; return b


def bar_of_min(D, B):
    return np.searchsorted(B["first"], np.arange(len(D["o"])), "right") - 1


@njit(cache=False)
def simg(o, h, l, s, cap, d, e, sl, tp, ts, st, act, be, isbar, baronly, tpbar, fsl):
    """通用 1 分钟逐笔出场。
    移动止损（barabashkakvn / KimIV 式）：浮盈 > act 且 止损比 价−(ts+st) 更差 → 止损 = 价−ts（空单对称，空单无止损也移）。
    be>0：浮盈 ≥ be 且止损在开仓价之下 → 移到开仓价（先于移动止损）。
    baronly=True：移动止损只在图表 K 线开盘（isbar）用开盘价判断；tpbar>0：K 线开盘时浮盈 ≥ tpbar 就整单市价平。
    baronly=False：每分钟用该分钟最高（空单最低）价判断，先查止损止盈再移止损。
    fsl：进场那一分钟只认止损。返回 (出场分钟, 出场价, 原因 0 信号/强平 1 止损 2 止盈)。"""
    for m in range(s, cap):
        if baronly and m > s and isbar[m]:
            px = o[m]
            if tpbar > 0 and d * (px - e) >= tpbar:
                return m, px, 0
            if ts > 0 and d * (px - e) > act:
                if d > 0:
                    if sl < px - (ts + st): sl = px - ts
                else:
                    if sl <= 0 or sl > px + (ts + st): sl = px + ts
        first = fsl and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if not baronly:
                fv = h[m]
                if be > 0 and fv - e >= be and sl < e: sl = e
                if ts > 0 and fv - e > act and sl < fv - (ts + st): sl = fv - ts
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if not baronly:
                fv = l[m]
                if be > 0 and e - fv >= be and (sl <= 0 or sl > e): sl = e
                if ts > 0 and e - fv > act and (sl <= 0 or sl > fv + (ts + st)): sl = fv + ts
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_g(D, B, ent, exl, exs, stopf, c, ea, tf, overlap=False, baronly=False, fsl=False, maxhold=MAXHOLD_MIN):
    """同 eng.run_book，出场用 simg。ent[j]=±1：第 j 根收盘信号、j+1 开盘进；exl/exs 布尔：第 j 根收盘平多/平空，j+1 开盘平。
    stopf(j, d, e) → (止损价, 止盈价, ts, st, act, be, tpbar)，0 表示没有。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    isb = isbar_arr(D, B)
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, ts, st, act, be, tpb = stopf(j, d, o[s])
        if not np.all(np.isfinite([sl, tp, ts, st, act, be, tpb])): continue
        m, px, why = simg(o, h, l, s, cap, d, o[s], sl, tp, ts, st, act, be, isb, baronly, tpb, fsl)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def stopsG(P, slp, tpp, ts=0, st=0, act=None, be=0, tpbar=0):
    """点数版 stopf：act 默认 = ts+st（barabashkakvn 写法）。"""
    a = (ts + st) if act is None else act
    def f(j, d, e):
        p = P[j]
        return ((e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0,
                ts * p, st * p, a * p, be * p, tpbar * p)
    return f


# =====================================================================================
# 自定义指标：BullsBearsEyes（mt5 23234 bullsbearseyes.mq5）
# =====================================================================================
@njit(cache=False)
def _bbe_loop(x, start, gamma):
    n = len(x); out = np.full(n, np.nan); L0 = 0.0; L1 = 0.0; L2 = 0.0; L3 = 0.0
    for i in range(start, n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1.0 - gamma) * x[i] + gamma * L0A
        L1 = -gamma * L0 + L0A + gamma * L1A
        L2 = -gamma * L1 + L1A + gamma * L2A
        L3 = -gamma * L2 + L2A + gamma * L3A
        CU = 0.0; CD = 0.0
        if L0 >= L1: CU = L0 - L1
        else: CD = L1 - L0
        if L1 >= L2: CU += L1 - L2
        else: CD += L2 - L1
        if L2 >= L3: CU += L2 - L3
        else: CD += L3 - L2
        r = 0.0
        if CU + CD != 0: r = CU / (CU + CD)
        out[i] = r
    return out


def bbe_ind(B, period=13, gamma=0.6):
    """Bears+Bulls = (Low−EMA13) + (High−EMA13)，四级 Laguerre 滤波后 CU/(CU+CD)（0..1）。
    源码首次计算从倒数第 period+2 根（时间正序下标 period+1）开始、L0..L3 从 0 起；这里同样从下标 period+1 开始。"""
    e = ema(B["c"], int(period)); x = B["h"] + B["l"] - 2 * e
    return _bbe_loop(np.nan_to_num(x), int(period) + 1, gamma)


# =====================================================================================
# 各 EA
# =====================================================================================
def X10281(D, c):
    """Artificial Intelligence（mt4 10281，H1）：AC 感知器，一直在场，按 K 线开盘移止损或反手。"""
    B = bars(D, H); P = ptsB(B, "H1"); ac = ac_ind(B)
    w = np.array([135, 127, 16, 93], float) - 100
    per = w[0] * ac + w[1] * sh(ac, 7) + w[2] * sh(ac, 14) + w[3] * sh(ac, 21)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    isb = isbar_arr(D, B); out = []; ea = "mt4_10281_ArtificialIntelligence"
    pos = 0; e = 0.0; sl = 0.0; s0 = 0
    for k in range(40, nb):
        j = k - 1; f = first[k]; p = P[j]; v = per[j]
        if not (np.isfinite(p) and np.isfinite(v)): continue
        if pos != 0:
            px = o[f]; dist = 85 * p
            if pos > 0 and px > sl + 2 * dist:
                if v < 0:
                    out.append(rec(D, ea, c, "H1", s0, f, 1, e, px, 0)); pos = -1; e = px; sl = e + dist; s0 = f
                else:
                    sl = px - dist
            elif pos < 0 and px < sl - 2 * dist:
                if v > 0:
                    out.append(rec(D, ea, c, "H1", s0, f, -1, e, px, 0)); pos = 1; e = px; sl = e - dist; s0 = f
                else:
                    sl = px + dist
        else:
            pos = 1 if v > 0 else -1; e = o[f]; sl = e - pos * 85 * p; s0 = f
        cap = first[k + 1] if k + 1 < nb else n
        hard = s0 + MAXHOLD_MIN
        cap2 = min(cap, hard, n)
        if cap2 <= f: cap2 = f + 1 if f + 1 <= n else n
        m, px, why = simg(o, h, l, f, cap2, pos, e, sl, 0.0, 0.0, 0.0, 0.0, 0.0, isb, False, 0.0, False)
        if why != 0 or (cap2 == hard and hard < cap) or cap2 >= n:
            out.append(rec(D, ea, c, "H1", s0, m, pos, e, px, why)); pos = 0
    return out


def X8313(D, c):
    """Moving Average Position System（mt4 8313，H1）：收盘穿 LWMA240，收盘回到另一侧平仓；马丁模块关掉。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]; ma = lwma_f(C, 240)
    with np.errstate(invalid="ignore"):
        buy = (C > ma) & (sh(C) < ma); sell = (C < ma) & (sh(C) > ma)
        exl = C < ma; exs = C > ma
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:241] = 0
    return run_g(D, B, ent, exl, exs, stopsG(P, 0, 1000), c, "mt4_8313_MAPositionSystem", "H1")


def X21515(D, c):
    """Crossing Moving Average（mt5 21515，H1）：EMA13(移 1) 穿 EMA34(移 3) + Momentum 过滤，对冲账户每个信号一单。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]
    f = sh(ema(C, 13), 1); s = sh(ema(C, 34), 3); mom = 100 * C / sh(C, 14) - 100
    with np.errstate(invalid="ignore"):
        buy = (f > s) & (sh(f) < sh(s)) & (mom > 0.1) & (mom > sh(mom))
        sell = (f < s) & (sh(f) > sh(s)) & (mom < -0.1) & (mom < sh(mom))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    return run_g(D, B, ent, sell, buy, stopsG(P, 50, 50, 5, 5), c, "mt5_21515_CrossingMA", "H1", overlap=True)


def X7702(D, c):
    """EMA 6.12（mt4 7702，H1）：EMA6/EMA12 交叉开仓、反向交叉平仓（随即反手），移动止损 40。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]; a = ema(C, 6); b = ema(C, 12)
    with np.errstate(invalid="ignore"):
        up = (sh(a) < sh(b)) & (a > b); dn = (sh(a) > sh(b)) & (a < b)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:100] = 0
    return run_g(D, B, ent, dn, up, stopsG(P, 0, 1000, 40, 0, act=40), c, "mt4_7702_EMA_6_12", "H1")


def X68704(D, c):
    """Price Action Day Trader（mt5 68704，H1）：Pin bar / 吞没 / 内包线 + EMA20/50 趋势，服务器 2–20 点，日亏 3% 停。"""
    B = bars(D, H); P = ptsB(B, "H1"); O, Hh, Ll, C = B["o"], B["h"], B["l"], B["c"]
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); t = D["t"]
    ef = ema(C, 20); es = ema(C, 50); af = 2 / 21.0; as_ = 2 / 51.0
    hr_min = srv_hour(t); outm = np.flatnonzero((hr_min < 2) | (hr_min >= 20))
    day_min = (t + SRV) // DAY
    isb = isbar_arr(D, B); out = []; ea = "mt5_68704_PriceActionDay"
    free_at = 0; cur_day = -1; day_loss = 0.0
    for k in range(60, nb):
        f = first[k]; j = k - 1
        dday = day_min[f]
        if dday != cur_day: cur_day = dday; day_loss = 0.0
        if f < free_at: continue
        hk = hr_min[f]
        if hk < 2 or hk >= 20: continue
        if day_loss >= 3.0: continue
        p = P[j]
        if not np.isfinite(p) or not np.isfinite(es[j]): continue
        Ok = o[f]
        f0 = ef[j] + af * (Ok - ef[j]); s0 = es[j] + as_ * (Ok - es[j])
        trend = 1 if (f0 > s0 and ef[j] > es[j]) else (-1 if (f0 < s0 and ef[j] < es[j]) else 0)
        body = abs(C[j] - O[j]); up = Hh[j] - max(O[j], C[j]); lo = min(O[j], C[j]) - Ll[j]
        sig = 0
        pin = (lo > 10 * p and lo > body * 2 and up < body) or (up > 10 * p and up > body * 2 and lo < body)
        if pin:
            lows = Ll[max(j - 18, 0):j]; highs = Hh[max(j - 18, 0):j]
            if lo > up * 2 and (trend >= 0 or np.any(np.abs(Ll[j] - lows) < 10 * p)): sig = 1
            elif up > lo * 2 and (trend <= 0 or np.any(np.abs(Hh[j] - highs) < 10 * p)): sig = -1
        if sig == 0 and abs(C[j] - O[j]) >= 15 * p:
            o1, c1, o2, c2 = O[j], C[j], O[j - 1], C[j - 1]
            eng_ = (c2 < o2 and c1 > o1 and o1 <= c2 and c1 > o2) or (c2 > o2 and c1 < o1 and o1 >= c2 and c1 < o2)
            if eng_:
                if c1 > o1 and c2 < o2 and trend >= 0: sig = 1
                elif c1 < o1 and c2 > o2 and trend <= 0: sig = -1
        if sig == 0 and Hh[j] < Hh[j - 1] and Ll[j] > Ll[j - 1]:
            if Ok > Hh[j - 1] and trend >= 0: sig = 1
            elif Ok < Ll[j - 1] and trend <= 0: sig = -1
        if sig == 0: continue
        e = Ok; d = sig; slp = 40 * p
        kk = np.searchsorted(outm, f); cap = outm[kk] if kk < len(outm) else n
        cap = min(cap, f + MAXHOLD_MIN, n)
        if cap <= f: continue
        m, px, why = simg(o, h, l, f, cap, d, e, e - d * slp, e + d * 2 * slp, 30 * p, 10 * p, -1e300, 20 * p,
                          isb, False, 0.0, False)
        out.append(rec(D, ea, c, "H1", f, m, d, e, px, why)); free_at = m + 1
        if day_min[m] == cur_day:
            r = d * (px - e) / slp * 1.5
            if r < 0: day_loss -= r
            else: day_loss -= r
    return out


@njit(cache=False)
def _put(res, nr, a, b, c, d, e, f):
    res[nr, 0] = a; res[nr, 1] = b; res[nr, 2] = c; res[nr, 3] = d; res[nr, 4] = e; res[nr, 5] = f
    return nr + 1


@njit(cache=False)
def _lucky_loop(o, h, l, starts, ends, isbar, Pm):
    res = np.zeros((len(starts), 6)); nr = 0
    for q in range(len(starts)):
        s0 = starts[q]; en = ends[q]
        p = Pm[s0]
        if not (p > 0): continue
        bp = o[s0] + 20 * p; sp = o[s0] - 20 * p
        for m in range(s0, en):
            if m > s0 and isbar[m]:
                p2 = Pm[m]
                if p2 > 0:
                    bp = o[m] + 20 * p2; sp = o[m] - 20 * p2
            hb = h[m] >= bp; ls = l[m] <= sp
            if not (hb or ls): continue
            if hb and ls:
                if bp - o[m] <= o[m] - sp: ls = False
                else: hb = False
            pp = Pm[m] if Pm[m] > 0 else p
            if hb:
                d = 1; e = bp if o[m] < bp else o[m]
            else:
                d = -1; e = sp if o[m] > sp else o[m]
            sl = e - d * 15 * pp
            mm = m; px = o[en]; why = 0; done = False
            for z in range(m, en):
                first = z == m
                if d > 0:
                    if l[z] <= sl:
                        mm = z; px = sl if (o[z] > sl or first) else o[z]; why = 1; done = True; break
                    fv = h[z]
                    if fv - e > 25 * pp and sl < fv - 29 * pp: sl = fv - 25 * pp
                else:
                    if h[z] >= sl:
                        mm = z; px = sl if (o[z] < sl or first) else o[z]; why = 1; done = True; break
                    fv = l[z]
                    if e - fv > 25 * pp and sl > fv + 29 * pp: sl = fv + 25 * pp
            if not done:
                mm = en; px = o[en]; why = 0
            res[nr, 0] = m; res[nr, 1] = mm; res[nr, 2] = d; res[nr, 3] = e; res[nr, 4] = px; res[nr, 5] = why
            nr += 1
            break
    return res[:nr]


def X7672(D, c):
    """e-News-Lucky$（mt4 7672，H1 图表）：服务器 10:30 在价格 ±20 点挂双向突破单（OCO），每根新 H1 重新挂价，22:30 撤单平仓。"""
    B = bars(D, H); P = ptsB(B, "H1"); kb = bar_of_min(D, B)
    Pm = np.where(kb >= 1, P[np.clip(kb - 1, 0, None)], np.nan); Pm = np.nan_to_num(Pm, nan=-1.0)
    mod = srv_mod(D["t"]); st_ = np.flatnonzero(mod == 630); en_all = np.flatnonzero(mod == 1350)
    k = np.searchsorted(en_all, st_); ok = k < len(en_all)
    st_ = st_[ok]; en_ = en_all[k[ok]]; ok2 = (en_ - st_) <= 800
    st_ = st_[ok2]; en_ = en_[ok2]
    res = _lucky_loop(D["o"], D["h"], D["l"], st_.astype(np.int64), en_.astype(np.int64), isbar_arr(D, B), Pm)
    return [rec(D, "mt4_7672_eNewsLucky", c, "H1", int(r[0]), int(r[1]), int(r[2]), r[3], r[4], int(r[5]))
            for r in res]


@njit(cache=False)
def _bo15_loop(o, h, l, trm, hrm, Pm, start):
    n = len(o); res = np.zeros((n // 15 + 10, 6)); nr = 0
    state = 0; lvl = 0.0; d = 0; e = 0.0; sl = 0.0; s0 = 0; p0 = 0.0
    m = start
    while m < n:
        p = Pm[m]
        if state == 2:
            if m - s0 >= 30 * 1440:
                nr = _put(res, nr, s0, m, d, e, o[m], 0); state = 0; m += 1; continue
            if (d > 0 and trm[m] == -1) or (d < 0 and trm[m] == 1):
                nr = _put(res, nr, s0, m, d, e, o[m], 0); state = 0; m += 1; continue
            if d > 0:
                if l[m] <= sl:
                    nr = _put(res, nr, s0, m, d, e, sl if (o[m] > sl or m == s0) else o[m], 1); state = 0; m += 1; continue
                if h[m] - e > 45 * p0 and sl < h[m] - 45 * p0: sl = h[m] - 45 * p0
            else:
                if h[m] >= sl:
                    nr = _put(res, nr, s0, m, d, e, sl if (o[m] < sl or m == s0) else o[m], 1); state = 0; m += 1; continue
                if e - l[m] > 45 * p0 and sl > l[m] + 45 * p0: sl = l[m] + 45 * p0
            m += 1; continue
        if state == 1 or state == -1:
            dd = state
            if (dd > 0 and trm[m] == -1) or (dd < 0 and trm[m] == 1) or hrm[m] >= 16:
                state = 0; m += 1; continue
            if (dd > 0 and h[m] >= lvl) or (dd < 0 and l[m] <= lvl):
                d = dd
                if dd > 0: e = lvl if o[m] < lvl else o[m]
                else: e = lvl if o[m] > lvl else o[m]
                p0 = Pm[m]; sl = e - d * 60 * p0; s0 = m; state = 2
                # 成交那一分钟只认止损
                if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):
                    nr = _put(res, nr, s0, m, d, e, sl, 1); state = 0
                m += 1; continue
            m += 1; continue
        # 空仓无挂单
        if hrm[m] >= 7 and hrm[m] < 16 and p > 0:
            if trm[m] == 1:
                state = 1; lvl = o[m] + 35 * p
            elif trm[m] == -1:
                state = -1; lvl = o[m] - 35 * p
        m += 1
    return res[:nr]


def X7660(D, c):
    """BreakOut15（mt4 7660，M15）：EMA10/EMA80 定方向，服务器 7–16 点在当前价 ±35 点设虚拟突破价，触及开仓。"""
    B = bars(D, 15 * MIN); P = ptsB(B, "M15"); C = B["c"]
    tr = np.sign(ema(C, 10) - ema(C, 80)); tr[:100] = 0
    kb = bar_of_min(D, B); prev = np.clip(kb - 1, 0, None)
    trm = np.where(kb >= 1, tr[prev], 0).astype(np.int64)
    Pm = np.nan_to_num(np.where(kb >= 1, P[prev], np.nan), nan=-1.0)
    hrm = srv_hour(D["t"]).astype(np.int64)
    start = int(B["first"][min(101, len(B["first"]) - 1)])
    res = _bo15_loop(D["o"], D["h"], D["l"], trm, hrm, Pm, start)
    return [rec(D, "mt4_7660_BreakOut15", c, "M15", int(r[0]), int(r[1]), int(r[2]), r[3], r[4], int(r[5]))
            for r in res]


def _rsi_parts(x, n):
    dl = np.r_[0, np.diff(x)]; u = smma(np.maximum(dl, 0), n); v = smma(np.maximum(-dl, 0), n)
    return u, v


def X20705(D, c):
    """RSI Bollinger Bands EA（mt5 20705，M15，Trigger 1）：M15/H1/H4 三周期 RSI + 布林带宽 + ATR + 随机指标过滤。"""
    B = bars(D, 15 * MIN); P = ptsB(B, "M15"); C = B["c"]
    Bh = bars(D, H); B4 = bars(D, 4 * H)
    r15 = rsi(C, 10); st_main, _ = stoch(B, 12, 5, 5)
    _, u15, d15 = bands(C, 20, 2); bw15 = u15 - d15
    T = B["t"] + 15 * MIN
    rh = rsi(Bh["c"], 10); ih = np.searchsorted(Bh["t"], T, "right") - 2
    RH1 = np.where(ih >= 0, rh[np.clip(ih, 0, None)], np.nan)
    i4 = np.searchsorted(B4["t"], T, "right") - 1; q = i4 - 1; qq = np.clip(q, 0, None)
    u4, v4 = _rsi_parts(B4["c"], 10)
    dl = C - B4["c"][qq]
    uu = u4[qq] * 0.9 + np.maximum(dl, 0) / 10; vv = v4[qq] * 0.9 + np.maximum(-dl, 0) / 10
    with np.errstate(invalid="ignore", divide="ignore"):
        RH4 = np.where(q >= 0, 100 - 100 / (1 + uu / np.where(vv == 0, np.nan, vv)), np.nan)
    _, ub4, db4 = bands(B4["c"], 20, 2); bw4 = (ub4 - db4)[qq]; at4 = atr(B4, 60)[qq]
    bw4 = np.where(q >= 0, bw4, np.nan); at4 = np.where(q >= 0, at4, np.nan)
    dM = r15 - sh(r15)
    with np.errstate(invalid="ignore"):
        filt = (bw4 > 84 * P) & (at4 < 90 * P) & (bw15 < 64 * P)
        buy = filt & (RH1 < 34) & (r15 < 24) & (RH4 < 48) & (RH4 > 35) & (r15 > 20) & (RH1 > 24) & (dM > -3.5) & (st_main < 26)
        sell = filt & (RH1 > 54) & (r15 > 66) & (RH4 > 56) & (RH4 < 85) & (r15 < 92) & (RH1 < 80) & (dM < 3.5) & (st_main > 64)
    tn = B["t"] + 15 * MIN; hr = srv_hour(tn); dw = srv_dow(tn)
    okt = (hr <= 14) & ~((dw == 5) & (hr >= 4))
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[~okt] = 0; ent[:200] = 0
    z = np.zeros(len(ent), bool)
    def stopf(j, d, e):
        p = P[j]
        if d > 0: return e - 70 * p, e + 150 * p, 0., 0., 0., 0., 0.
        return e + 35 * p, e - 70 * p, 0., 0., 0., 0., 0.
    return run_g(D, B, ent, z, z, stopf, c, "mt5_20705_RSI_BB_EA", "M15")


def X186(D, c):
    """ProMart（mt5 186，H1）：MACD(5,20) 拐点 + MACD(10,15) 方向开仓；上一笔亏损则下一根 K 线直接反向开仓。"""
    B = bars(D, H); P = ptsB(B, "H1"); med = (B["h"] + B["l"]) / 2
    m1 = ema(med, 5) - ema(med, 20); m2 = ema(med, 10) - ema(med, 15)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    isb = isbar_arr(D, B); out = []; ea = "mt5_186_ProMart"; free_at = 0; last = None
    for k in range(40, nb):
        f = first[k]
        if f < free_at: continue
        j = k - 1; p = P[j]
        if not np.isfinite(p): continue
        t0, t1, t2 = m1[j - 2], m1[j - 1], m1[j]; k0, k1 = m2[j - 1], m2[j]
        sig = 0
        if t0 > t1 and t1 < t2 and k1 > k0: sig = 1
        if t0 < t1 and t1 > t2 and k1 < k0: sig = -1
        if last is not None:
            ld, lwin = last
            if not lwin: sig = -ld
        if sig == 0: continue
        e = o[f]; cap = min(f + MAXHOLD_MIN, n)
        m, px, why = simg(o, h, l, f, cap, sig, e, e - sig * 50 * p, e + sig * 150 * p, 0., 0., 0., 0., isb, False, 0., False)
        out.append(rec(D, ea, c, "H1", f, m, sig, e, px, why))
        last = (sig, sig * (px - e) > 0); free_at = m + 1
    return out


@njit(cache=False)
def _maplus_loop(o, h, l, isbar, kb, bsig, ssig, Hb, Lb, Pb, start):
    n = len(o); res = np.zeros((n // 30 + 10, 6)); nr = 0
    pend = 0; hs = 0.0; ls = 0.0; pos = 0; e = 0.0; sl = 0.0; tp = 0.0; s0 = 0; p0 = 0.0
    for m in range(start, n):
        k = kb[m]; nbar = isbar[m]
        # 持仓：开盘或有待突破信号时移止损（barabashkakvn 5/5），然后服务器端止损止盈
        if pos != 0:
            if m - s0 >= 30 * 1440:
                nr = _put(res, nr, s0, m, pos, e, o[m], 0); pos = 0
            else:
                if nbar:
                    px = o[m]
                    if pos > 0 and px - e > 10 * p0 and sl < px - 10 * p0: sl = px - 5 * p0
                    if pos < 0 and e - px > 10 * p0 and (sl <= 0 or sl > px + 10 * p0): sl = px + 5 * p0
                hit = False
                if pos > 0:
                    if l[m] <= sl:
                        nr = _put(res, nr, s0, m, pos, e, sl if (o[m] > sl or m == s0) else o[m], 1); pos = 0; hit = True
                    elif m != s0 and h[m] >= tp:
                        nr = _put(res, nr, s0, m, pos, e, tp if o[m] < tp else o[m], 2); pos = 0; hit = True
                    elif pend != 0 and not nbar:
                        fv = h[m]
                        if fv - e > 10 * p0 and sl < fv - 10 * p0: sl = fv - 5 * p0
                else:
                    if h[m] >= sl:
                        nr = _put(res, nr, s0, m, pos, e, sl if (o[m] < sl or m == s0) else o[m], 1); pos = 0; hit = True
                    elif m != s0 and l[m] <= tp:
                        nr = _put(res, nr, s0, m, pos, e, tp if o[m] > tp else o[m], 2); pos = 0; hit = True
                    elif pend != 0 and not nbar:
                        fv = l[m]
                        if e - fv > 10 * p0 and sl > fv + 10 * p0: sl = fv + 5 * p0
        # 新 K 线、没有待突破信号：找信号K线
        if nbar and pend == 0 and k >= 1:
            if bsig[k]:
                pend = 1; hs = Hb[k - 1]; ls = Lb[k - 1]
            elif ssig[k]:
                pend = -1; hs = Hb[k - 1]; ls = Lb[k - 1]
        if pend != 0:
            up = h[m] > hs; dn = l[m] < ls
            if up and dn:
                if hs - o[m] <= o[m] - ls: dn = False
                else: up = False
            trig = 0
            if pend > 0:
                if up: trig = 1
                elif dn: pend = 0
            else:
                if dn: trig = -1
                elif up: pend = 0
            if trig != 0:
                pend = 0
                px = hs if trig > 0 else ls
                if trig > 0 and o[m] > hs: px = o[m]
                if trig < 0 and o[m] < ls: px = o[m]
                if pos == -trig:
                    nr = _put(res, nr, s0, m, pos, e, px, 0); pos = 0
                if pos == 0 and Pb[k - 1] > 0:
                    pos = trig; e = px; p0 = Pb[k - 1]; sl = e - pos * 50 * p0; tp = e + pos * 50 * p0; s0 = m
                    if (pos > 0 and l[m] <= sl) or (pos < 0 and h[m] >= sl):
                        nr = _put(res, nr, s0, m, pos, e, sl, 1); pos = 0
    return res[:nr]


def X23040(D, c):
    """Simple EA MA plus MACD（mt5 23040，H1）：MACD 穿零 + LWMA100 位置定信号 K 线，之后价格突破信号 K 线高/低点进场。"""
    B = bars(D, H); P = ptsB(B, "H1"); O, Hb, Lb, C = B["o"], B["h"], B["l"], B["c"]
    w = (Hb + Lb + 2 * C) / 4; ma = lwma_f(w, 100); mc = ema(w, 12) - ema(w, 26)
    S99 = wsum_f(w, 99); ma0 = (sh(S99) + 100 * O) / 5050.0          # 第 k 根开盘时的 LWMA（当前 K 线加权价 = 开盘价）
    with np.errstate(invalid="ignore"):
        bs = (sh(ma) < sh(Hb)) & (ma0 < O) & (sh(mc, 2) < 0) & (sh(mc) > 0)
        ss = (sh(ma) > sh(Hb)) & (ma0 > O) & (sh(mc, 2) > 0) & (sh(mc) < 0)
    bs[:110] = False; ss[:110] = False
    kb = bar_of_min(D, B); Pb = np.nan_to_num(P, nan=-1.0)
    res = _maplus_loop(D["o"], D["h"], D["l"], isbar_arr(D, B), kb.astype(np.int64), bs, ss, Hb, Lb, Pb,
                       int(B["first"][min(110, len(B["first"]) - 1)]))
    return [rec(D, "mt5_23040_SimpleMA_MACD", c, "H1", int(r[0]), int(r[1]), int(r[2]), r[3], r[4], int(r[5]))
            for r in res]


def X19945(D, c):
    """EMA Cross Contest Hedged（mt5 19945，H1）：EMA4/EMA24 交叉，空仓才开；4 张同向加码挂单不测；移动止损只在新 K 线开盘。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]; a = ema(C, 4); b = ema(C, 24)
    with np.errstate(invalid="ignore"):
        up = (sh(a) < sh(b)) & (a > b); dn = (sh(a) > sh(b)) & (a < b)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:50] = 0
    z = np.zeros(len(ent), bool)
    return run_g(D, B, ent, z, z, stopsG(P, 140, 120, 30, 1), c, "mt5_19945_EMACrossContest", "H1", baronly=True)


def X23250(D, c):
    """Puria method（mt5 23250，H1）：SMMA69/74(高) + EMA19(开) + 开盘价 MACD(17,38) 连续 8 根单调。"""
    B = bars(D, H); P = ptsB(B, "H1"); O = B["o"]
    m0 = smma(B["h"], 69); m1 = smma(B["h"], 74); m2 = ema(O, 19); mc = ema(O, 17) - ema(O, 38)
    a0, a1, a2 = sh(m0), sh(m1), sh(m2)                    # 第 k 根开盘时看的是 k−1（已收盘）
    with np.errstate(invalid="ignore"):
        upm = np.ones(len(O), bool); dnm = np.ones(len(O), bool)
        for i in range(8):
            newer = sh(mc, i) if i else mc; older = sh(mc, i + 1)
            upm &= ~(older > newer); dnm &= ~(older < newer)
        buy = (a1 - a0 > 0) & (a2 - a0 > 0) & (sh(mc) > 0) & upm
        sell = (a0 - a1 > 0) & (a0 - a2 > 0) & (sh(mc) < 0) & dnm
    both = buy & sell; buy &= ~both; sell &= ~both
    ent = at_open(np.where(buy, 1, np.where(sell, -1, 0))).astype(int); ent[:120] = 0
    z = np.zeros(len(ent), bool)
    return run_g(D, B, ent, z, z, stopsG(P, 150, 0, 45, 5, tpbar=100), c, "mt5_23250_PuriaMethod", "H1", baronly=True)


def X23234(D, c):
    """BullsBearsEyes EA（mt5 23234，H1）：指标值 = 0 买、= 1 卖，反向信号先平再开；移动止损只在新 K 线开盘。"""
    B = bars(D, H); P = ptsB(B, "H1"); v = bbe_ind(B, 13, 0.6)
    buy = v == 0.0; sell = v == 1.0
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    return run_g(D, B, ent, sell, buy, stopsG(P, 150, 150, 25, 5), c, "mt5_23234_BullsBearsEyes", "H1", baronly=True)


def X22653(D, c):
    """Smoothing Average（mt5 22653，H1）：SMA60(典型价，右移 3) ± 60 点通道，价格出通道就平仓反手，一直在场。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]
    lv = sh(sma((B["h"] + B["l"] + C) / 3, 60), 3); dl = 60 * P
    with np.errstate(invalid="ignore"):
        ent = np.where(C > lv - dl, 1, np.where(C <= lv - dl, -1, 0))
        exl = C < lv - dl; exs = C > lv + dl
    ent[:70] = 0
    return run_g(D, B, ent, exl, exs, stopsG(P, 0, 0), c, "mt5_22653_SmoothingAverage", "H1")


def X68951(D, c):
    """Liquidity Sweep H4-M15（mt5 68951，M15）：H4 摆动高低点（左右各 21 根），M15 刺破后收回就反向开仓，止损止盈各 10 点。"""
    B = bars(D, 15 * MIN); P = ptsB(B, "M15"); B4 = bars(D, 4 * H)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    isb = isbar_arr(D, B)
    h4s = dict(zip(B4["t"].tolist(), range(len(B4["t"]))))
    SH = [0.0] * 100; SL_ = [0.0] * 100; cH = 0; cL = 0
    H4h, H4l, H4o = B4["h"], B4["l"], B4["o"]; R = 21; out = []; ea = "mt5_68951_LiquiditySweep"
    Bh, Bl, Bc = B["h"], B["l"], B["c"]

    def amod(arr, v):
        for i in range(99):
            if arr[i] == v:
                for jj in range(i, 99): arr[jj] = arr[jj + 1]

    for k in range(1, nb):
        j = k - 1; f = first[k]; ents = []
        for i in range(99):
            if round(SH[i], 2) == 0.0: break
            if Bc[j] < SH[i] and Bh[j] > SH[i]:
                ents.append(-1); amod(SH, SH[i]); cH -= 1
            if Bc[j] > SH[i] and SH[i] != 0.0:
                amod(SH, SH[i]); cH -= 1
        for i in range(99):
            if round(SL_[i], 2) == 0.0: break
            if Bl[j] < SL_[i] and Bc[j] > SL_[i]:
                ents.append(1); amod(SL_, SL_[i]); cL -= 1
            if Bc[j] < SL_[i] and SL_[i] != 0.0:
                amod(SL_, SL_[i]); cL -= 1
        p = P[j]
        if ents and np.isfinite(p):
            for d in ents:
                e = o[f]; cap = min(f + MAXHOLD_MIN, n)
                m, px, why = simg(o, h, l, f, cap, d, e, e - d * 10 * p, e + d * 10 * p, 0., 0., 0., 0., isb, False, 0., False)
                out.append(rec(D, ea, c, "M15", f, m, d, e, px, why))
        k4 = h4s.get(int(B["t"][k]))
        if k4 is not None and k4 - 2 * R >= 0:
            cc = k4 - R
            hi = np.r_[H4h[k4 - 2 * R:k4], H4o[k4]]; lo = np.r_[H4l[k4 - 2 * R:k4], H4o[k4]]
            isH = H4h[cc] >= hi.max(); isL = H4l[cc] <= lo.min()
            if isH and 0 <= cH < 100: SH[cH] = float(H4h[cc]); cH += 1
            if isL and 0 <= cL < 100: SL_[cL] = float(H4l[cc]); cL += 1
    return out


def X22900(D, c):
    """Lego EA（mt5 22900，H1，默认只开 MA 模块）：SMA14 与 SMA67（右移 1）的位置开仓，反向位置平仓，平仓后下一根才再开。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]
    a = sh(sma(C, 14), 1); b = sh(sma(C, 67), 1)
    with np.errstate(invalid="ignore"):
        st_ = np.where(a > b, 1, np.where(a < b, -1, 0))
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    isb = isbar_arr(D, B); out = []; ea = "mt5_22900_LegoEA"; last_exit = -1
    k = 80
    while k < nb:
        f = first[k]
        if f <= last_exit: k += 1; continue
        d = int(st_[k - 1]); p = P[k - 1]
        if d == 0 or not np.isfinite(p): k += 1; continue
        e = o[f]
        opp = np.flatnonzero(st_[k:] == -d)                  # st_[k'−1] == −d → 第 k' 根开盘平
        kc = k + 1 + opp[0] if len(opp) else nb
        cap = first[kc] if kc < nb else n
        cap = min(cap, f + MAXHOLD_MIN, n)
        m, px, why = simg(o, h, l, f, cap, d, e, e - d * 200 * p, e + d * 200 * p, 0., 0., 0., 0., isb, False, 0., False)
        out.append(rec(D, ea, c, "H1", f, m, d, e, px, why)); last_exit = m
        k = int(np.searchsorted(first, m, "right"))
    return out


def X19608(D, c):
    """SAR trading v2.0（mt5 19608，H1）：空仓即开，SAR<MA 或 收盘(2)<MA 买，否则卖；止损止盈 50，移动止损 15/5。"""
    B = bars(D, H); P = ptsB(B, "H1"); C = B["c"]
    sar = psar(B["h"], B["l"], 0.02, 0.2); ma = sh(sma(C, 18), 2); c2 = sh(C, 2)
    with np.errstate(invalid="ignore"):
        buy = (sar < ma) | (c2 < ma); sell = ~buy & ((sar > ma) | (c2 > ma))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    z = np.zeros(len(ent), bool)
    return run_g(D, B, ent, z, z, stopsG(P, 50, 50, 15, 5), c, "mt5_19608_SARtrading", "H1")


def X23632(D, c):
    """MA Trend 2（mt5 23632，H1）：新 K 线开盘价在 LWMA12(加权价，右移 3) 上方买、下方卖；按单仓。"""
    B = bars(D, H); P = ptsB(B, "H1"); O = B["o"]
    w = (B["h"] + B["l"] + 2 * B["c"]) / 4; ma1 = sh(sh(lwma_f(w, 12), 3), 1)
    with np.errstate(invalid="ignore"):
        buy = O > ma1; sell = ~buy & (O < ma1)
    ent = at_open(np.where(buy, 1, np.where(sell, -1, 0))).astype(int); ent[:30] = 0
    z = np.zeros(len(ent), bool)
    return run_g(D, B, ent, z, z, stopsG(P, 50, 140, 15, 5), c, "mt5_23632_MATrend2", "H1", baronly=True)


FUNCS = [X10281, X8313, X21515, X7702, X68704, X7672, X7660, X20705, X186, X23040, X19945, X23250, X23234,
         X22653, X68951, X22900, X19608, X23632]
