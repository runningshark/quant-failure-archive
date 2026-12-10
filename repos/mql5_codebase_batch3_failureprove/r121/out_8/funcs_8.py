# -*- coding: utf-8 -*-
"""第一百二十一轮 第 8 批：list_8.json 里能翻成规则的 EA。规则见 rules_8.md，全部 25 个的去留见 triage_8.json。"""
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


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def srv_hour(t): return ((t + SRV) // H) % 24
def srv_wday(t): return ((t + SRV) // DAY + 4) % 7          # 0=周日 … 5=周五（MT4 DayOfWeek）


def nxt_t(B, ms):
    """第 j 根之后那根（j+1）的开盘时间 = 决策时刻。"""
    return B["t"] + ms


def last_closed(t_big, T, ms):
    """在时刻 T（毫秒）已经收盘的最近一根大周期 K 线下标（开盘时间 ≤ T−ms）。"""
    return np.searchsorted(t_big, T - ms, side="right") - 1


def take(x, k):
    """x[k]，k<0 的位置给 nan。"""
    return np.where(k >= 0, x[np.clip(k, 0, None)], np.nan)


def ao(B):
    m = price(B, 4); return sma(m, 5) - sma(m, 34)


@njit(cache=False)
def sim_lv(o, h, l, s, cap, d, e, sl, tp, lv):
    """同 sim mode 0，另加分钟级动态止损线 lv[m]（多单：价格 < lv 平；空单：价格 > lv 平；nan 不起作用），按止损单成交。"""
    for m in range(s, cap):
        st = sl
        if lv[m] == lv[m]:
            if d > 0 and (st <= 0 or lv[m] > st): st = lv[m]
            if d < 0 and (st <= 0 or lv[m] < st): st = lv[m]
        if d > 0:
            if st > 0 and l[m] <= st: return m, (st if o[m] > st else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if st > 0 and h[m] >= st: return m, (st if o[m] < st else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def sim_cx(o, h, l, c, s, cap, d, e, sl, tp, fl, thr):
    """固定止损止盈，另加：fl[m]=1 的分钟里浮盈（按分钟收盘）> thr 就按收盘价平（原因 0）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if fl[m] and c[m] - e > thr: return m, c[m], 0
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if fl[m] and e - c[m] > thr: return m, c[m], 0
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def sim_ox(o, h, l, s, cap, d, e, sl, tp, be, fl, thr):
    """K 线开盘检查平仓：fl[m]=1（m 是某根 K 线第一分钟）且 开盘价浮盈 > thr → 按开盘价平（原因 0）；
    其余同 sim mode 3（浮盈超过 be 把止损移到保本）。"""
    for m in range(s, cap):
        if m > s and fl[m] and d * (o[m] - e) > thr: return m, o[m], 0
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if be > 0 and h[m] - e > be and sl < e: sl = e
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if be > 0 and e - l[m] > be and (sl <= 0 or sl > e): sl = e
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def bar_flags(D, B, cond, whole=True):
    """cond[k]=True → 第 k+1 根 K 线的分钟标 1（whole=False 时只标第一分钟）。"""
    n = len(D["o"]); first = B["first"]; nb = len(first); fl = np.zeros(n, np.bool_)
    act = np.r_[False, np.asarray(cond, bool)[:-1]]
    if whole:
        bar_of_min = np.repeat(np.arange(nb), np.diff(np.r_[first, n])); fl = act[bar_of_min]
    else:
        fl[first[act]] = True
    return fl


def book(D, B, ent, stops, mode, c, ea, tf, exL=None, exS=None, exitk=None, overlap=False, lvL=None, lvS=None):
    """同 eng.run_book，区别：多空平仓信号分开给（exL/exS 布尔数组，第 k 根收盘出信号、k+1 开盘平）；
    exitk(j,d,e) 可按单子给出平仓信号 K 线（−1 表示没有）；lvL/lvS 分钟级动态止损线（用 sim_lv，只配 mode 0）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    nbz = np.zeros(nb, bool)
    exl = np.flatnonzero(nbz if exL is None else exL); exs = np.flatnonzero(nbz if exS is None else exS)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); e = o[s]; arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        if exitk is not None:
            kk = exitk(j, d, e)
            if kk >= 0: cap = min(cap, first[kk + 1] if kk + 1 < nb else n)
        cap = min(cap, s + MAXHOLD_MIN, n)
        sl, tp, trl = stops(j, d, e)
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        lv = lvL if d > 0 else lvS
        if lv is not None: m, px, why = sim_lv(o, h, l, s, cap, d, e, sl, tp, lv)
        else: m, px, why = sim(o, h, l, s, cap, d, e, sl, tp, trl, mode, False)
        out.append(rec(D, ea, c, tf, s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


# ---------------- 各 EA ----------------
def X8537(D, c):
    """RabbitM2（M1→M5）：H1 EMA40/80 定方向；WPR(50) 穿出 −20/−80 + CCI(14) 过滤；SL/TP 5 点；100 根唐奇安通道止损；趋势翻转平仓。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; Bh = bars(D, H)
    ef, es = ema(Bh["c"], 40), ema(Bh["c"], 80)
    kh = last_closed(Bh["t"], nxt_t(B, 5 * MIN), H); up = take(ef - es, kh)
    trend = np.where(up > 0, 1, np.where(up < 0, -1, 0))
    w = wpr(B, 50); w = np.where(w == 0, -1, w); wl = sh(w); cc = cci(B, 14)
    sell = (w < -20) & (wl > -20) & (wl < 0) & (trend == -1) & (cc > 101)
    buy = (w > -80) & (wl < -80) & (trend == 1) & (cc < 99)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:120] = 0
    # 唐奇安：第 k 根里用 k−100..k−1 的最高/最低（MT4 shift 1..100）
    hh, ll = sh(rmax(B["h"], 100)), sh(rmin(B["l"], 100))
    n = len(D["o"]); bar_of_min = np.repeat(np.arange(len(B["first"])), np.diff(np.r_[B["first"], n]))
    lvS, lvL = hh[bar_of_min], ll[bar_of_min]
    return book(D, B, ent, stopsP(P, 5, 5, 0), 0, c, "mt4_8537_RabbitM2", "M5",
                exL=(trend == -1), exS=(trend == 1), lvL=lvL, lvS=lvS)


@njit(cache=False)
def laguerre(c, g):
    n = len(c); out = np.full(n, np.nan); L0 = 0.0; L1 = 0.0; L2 = 0.0; L3 = 0.0; r = 0.0
    for i in range(n):
        a0, a1, a2, a3 = L0, L1, L2, L3
        L0 = (1.0 - g) * c[i] + g * a0
        L1 = -g * L0 + a0 + g * a1
        L2 = -g * L1 + a1 + g * a2
        L3 = -g * L2 + a2 + g * a3
        cu = 0.0; cd = 0.0
        if L0 >= L1: cu = L0 - L1
        else: cd = L1 - L0
        if L1 >= L2: cu += L1 - L2
        else: cd += L2 - L1
        if L2 >= L3: cu += L2 - L3
        else: cd += L3 - L2
        if cu + cd != 0: r = cu / (cu + cd)
        if i >= 100: out[i] = r
    return out


def X7605(D, c):
    """Starter_v6mod（H1）：Laguerre RSI(0.7) 连续两根 =0 + EMA120/EMA40(中价) 上行 + CCI14<−5 + EMA34 角度 >0.2 → 买；对称卖。
    Laguerre>0.9 平多、<0.1 平空；SL 35 TP 10；周五 18 点后不开、20 点全平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4)
    lg = laguerre(B["c"], 0.7); m1, m2, m34 = ema(md, 120), ema(md, 40), ema(md, 34)
    cc = cci(B, 14); ang = (m34 - sh(m34, 6)) / P / 6.0
    buy = (lg <= 0) & (sh(lg) <= 0) & (m1 > sh(m1)) & (m2 > sh(m2)) & (cc < -5) & (ang > 0.2)
    sell = (lg >= 1) & (sh(lg) >= 1) & (m1 < sh(m1)) & (m2 < sh(m2)) & (cc > 5) & (ang < -0.2)
    T = nxt_t(B, H); wd, hr = srv_wday(T), srv_hour(T)
    no_tr = (wd == 5) & (hr >= 18); allx = (wd == 5) & (hr >= 20)
    ent = np.where(buy & ~no_tr, 1, np.where(sell & ~no_tr, -1, 0)); ent[:150] = 0
    return book(D, B, ent, stopsP(P, 35, 10, 0), 0, c, "mt4_7605_Starter_v6mod", "H1",
                exL=(lg > 0.9) | allx, exS=(lg < 0.1) | allx)


def macd_pattern_sigs(cur_a, Pp, v03):
    """MacdPatternTrader v02 / v03 的状态机，逐根（第 j 根收盘后、j+1 开盘时）跑；返回 [(j, d)]。"""
    sigs = []; N = len(cur_a)
    if not v03:
        maxur_f = minur_f = oksell = okbuy = 0
        for j in range(3, N):
            cur, last, last3, p = cur_a[j], cur_a[j - 1], cur_a[j - 2], Pp[j]
            if not (np.isfinite(cur) and np.isfinite(last3) and np.isfinite(p)): continue
            maxur, minur = 45 * p, -45 * p
            if cur > 0: maxur_f = 1; oksell = 0
            if cur > last and last < last3 and maxur_f == 1 and cur > minur and cur < 0 and oksell == 0: oksell = 1
            if oksell == 1 and cur < last and last > last3 and cur < 0:
                sigs.append((j, -1)); oksell = 0; maxur_f = 0
            if cur < 0: minur_f = 1; okbuy = 0
            if cur < maxur and cur < last and last > last3 and minur_f == 1 and cur > 0: okbuy = 1
            if okbuy == 1 and cur > last and last < last3 and cur > 0:
                sigs.append((j, 1)); okbuy = 0; minur_f = 0
        return sigs
    S = stops = stops1 = oksell = 0; max1 = max2 = 0.0
    bS = sstops = sstops1 = okbuy = 0; min1 = min2 = 0.0
    for j in range(3, N):
        cur, last, last3, p = cur_a[j], cur_a[j - 1], cur_a[j - 2], Pp[j]
        if not (np.isfinite(cur) and np.isfinite(last3) and np.isfinite(p)): continue
        maxur, maxur1, minur, minur1 = 45 * p, 30 * p, -45 * p, -30 * p
        did_s = did_b = False
        for _ in range(2):                      # 同一根 K 线里的多个 tick（状态机两遍后不再变化）
            if cur > maxur1: S = 1
            if S == 1 and cur < last and last > last3 and last > max1 and stops == 0: max1 = last
            if max1 > 0 and cur < maxur: stops = 1
            if cur < maxur1: stops = 0; max1 = 0.0; S = 0
            if stops == 1 and cur > maxur and cur < last and last > last3 and last > max1 and last > max2 and stops1 == 0: max2 = last
            if max2 > 0 and cur < maxur: stops1 = 1
            if cur < maxur1: stops1 = 0; max2 = 0.0
            if stops1 == 1 and cur < maxur and last < maxur and last3 < maxur and cur < last and last > last3 and last < max2 and oksell == 0:
                oksell = 1
            if cur < maxur1: oksell = 0
            if oksell == 1:
                max1 = max2 = 0.0; oksell = 0
                if not did_s: sigs.append((j, -1)); did_s = True
            if cur < minur: bS = 1
            if bS == 1 and cur > last and last < last3 and last < min1 and sstops == 0: min1 = last
            if min1 < 0 and cur > minur: sstops = 1; bS = 0
            if cur > minur1: sstops = 0; min1 = 0.0; bS = 0
            if sstops == 1 and cur < maxur and cur > last and last < last3 and last < min1 and last < min2 and sstops1 == 0: min2 = last
            if min2 < 0 and cur > minur: sstops1 = 1; sstops = 0
            if cur > minur1: sstops1 = 0; min2 = 0.0
            if sstops1 == 1 and cur > minur and last > minur and last3 > minur and cur > last and last < last3 and last > min2 and okbuy == 0:
                okbuy = 1; sstops1 = 0
            if cur > maxur1: okbuy = 0
            if okbuy == 1:
                okbuy = 0; sstops1 = 0; min1 = min2 = 0.0
                if not did_b: sigs.append((j, 1)); did_b = True
    return sigs


def macd_pattern(D, c, v03, ea, _k=1.0):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    m5_13 = ema(C, 5) - ema(C, 13)                  # iMACD(5,13,1) 主线
    sigs = macd_pattern_sigs(m5_13, P * _k, v03)            # _k 只给合成数据排错用，正式为 1
    e21 = ema(C, 21); hh6, ll6 = rmax(Hh, 6), rmin(L, 6); ll19, hh19 = rmin(L, 19), rmax(Hh, 19)
    ll20, hh20 = rmin(L, 20), rmax(Hh, 20)
    flL = bar_flags(D, B, C > e21); flS = bar_flags(D, B, C < e21)
    o, h, l, cm = D["o"], D["h"], D["l"], D["c"]; first = B["first"]; nb = len(first); n = len(o); out = []
    thr_pts = 0.5 if v03 else 5.0                    # OrderProfit()>5 美元：v03 1 手=0.5 点，v02 0.1 手=5 点
    for j, d in sigs:
        if j + 1 >= nb or j < 60: continue
        s = first[j + 1]; e = o[s]; p = P[j]
        if d < 0:
            sl = hh6[j] + 10 * p
            tpv = min(ll19[j], e); k = j + 1 - 20                     # x=0 块：本根开盘 + 前 19 根
            while k - 19 >= 0 and tpv > ll20[k]: tpv = ll20[k]; k -= 20
        else:
            sl = ll6[j] - 10 * p
            tpv = max(hh19[j], e); k = j + 1 - 20
            while k - 19 >= 0 and tpv < hh20[k]: tpv = hh20[k]; k -= 20
        if not (np.isfinite(sl) and np.isfinite(tpv)) or d * (e - sl) <= 0 or d * (tpv - e) <= 0: continue   # MT4 拒单
        cap = min(s + MAXHOLD_MIN, n)
        m, px, why = sim_cx(o, h, l, cm, s, cap, d, e, sl, tpv, flL if d > 0 else flS, thr_pts * p)
        out.append(rec(D, ea, c, "H1", s, m, d, e, px, why))
    return out


def X8212(D, c):
    """MacdPatternTraderv03（H1）：MACD(5,13) 头肩顶/底状态机，止损 6 根极值 ±10 点、止盈逐段 20 根极值，第一次分批平仓当整单平。"""
    return macd_pattern(D, c, True, "mt4_8212_MacdPatternTraderv03")


def X8194(D, c):
    """MacdPatternTraderv02（H1）：MACD(5,13) 穿零后回撤再转向的延续形态，止损止盈同 v03。"""
    return macd_pattern(D, c, False, "mt4_8194_MacdPatternTraderv02")


def X7643(D, c):
    """Anubis（M15 + H4）：H4 CCI(11) 超买超卖 + M15 MACD(20,50,2) 交叉；每边最多 2 单、相隔 >20 点；
    SL 100 点、TP 2.9×H4 标准差(30)、65 点保本；MACD 拐头且浮盈 >28 点在 M15 开盘平。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; B4 = bars(D, 4 * H, SRV)
    T = nxt_t(B, 15 * MIN); k4 = last_closed(B4["t"], T, 4 * H)
    cc4 = take(cci(B4, 11), k4); sd4 = take(pd.Series(B4["c"]).rolling(30).std(ddof=0).to_numpy(), k4)
    m = ema(B["c"], 20) - ema(B["c"], 50); sg = sma(m, 2)
    short = (cc4 > 80) & (sh(m) >= sh(sg)) & (m < sg) & (m > 0)
    long_ = (cc4 < -80) & (sh(m) <= sh(sg)) & (m > sg) & (m < 0)
    flL = bar_flags(D, B, m < sh(m), whole=False); flS = bar_flags(D, B, m > sh(m), whole=False)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []
    for d, sig, fl in ((1, long_, flL), (-1, short, flS)):
        opn = []; lastp = 0.0
        for j in np.flatnonzero(sig):
            if j < 220 or j + 1 >= nb: continue
            s = first[j + 1]; p = P[j]
            if not (np.isfinite(p) and np.isfinite(sd4[j])): continue
            opn = [x for x in opn if x[0] > s or (x[0] == s and x[1] == 0)]   # 开盘信号平仓在开仓判断之后
            if len(opn) == 0: lastp = 0.0
            if len(opn) >= 2: continue
            e = o[s]
            if abs(e - lastp) <= 20 * p: continue
            sl, tp = e - d * 100 * p, e + d * 2.9 * sd4[j]
            mm, px, why = sim_ox(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 65 * p, fl, 28 * p)
            out.append(rec(D, "mt4_7643_Anubis", c, "M15", s, mm, d, e, px, why))
            opn.append((mm, why)); lastp = e
    return out


def X7667(D, c):
    """DojiTrader（H1）：最近十字星（|开−收|<0.5 点）在 2–3 根前，收盘突破其高点 → 买（服务器 8–17 点）；对称卖。
    SL 50 TP 15；收盘跌回十字星低点（买）/ 涨回高点（卖）下一根开盘平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    dj = np.abs(O - C) < 0.5 * P
    idx = np.where(dj, np.arange(len(C)), -1); last_dj = np.maximum.accumulate(idx)   # 第 j 根及以前最近的十字星
    dh, dl = take(Hh, last_dj), take(L, last_dj)
    win = (last_dj >= 0) & (np.arange(len(C)) - last_dj >= 1) & (np.arange(len(C)) - last_dj <= 2)
    hr = srv_hour(nxt_t(B, H)); okh = (hr >= 8) & (hr < 17)
    ent = np.where(win & okh & (C > dh), 1, np.where(win & okh & (C < dl), -1, 0)); ent[:30] = 0

    def exitk(j, d, e):
        lvl = dl[j] if d > 0 else dh[j]
        x = np.flatnonzero((C[j + 1:] < lvl) if d > 0 else (C[j + 1:] > lvl))
        return j + 1 + x[0] if len(x) else -1
    return book(D, B, ent, stopsP(P, 50, 15, 0), 0, c, "mt4_7667_DojiTrader", "H1", exitk=exitk)


def X8239(D, c):
    """Momo_trades（H1）：MACD(12,26) 主线在 4–9 根前单调穿零 + 收盘离 EMA22 >10 点 → 顺势开；SL 100；服务器 23 点（周五 21 点）全平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    mm, _ = macd(C, 12, 26, 9); M = [sh(mm, i) if i else mm for i in range(9)]   # M[i] = MacdMain[i] = 第 j−i 根
    buy = ((M[3] > M[4]) & (M[4] > M[5]) & (M[5] == 0) & (M[5] > M[6]) & (M[6] > M[7])) | \
          ((M[3] > M[4]) & (M[4] > M[5]) & (M[5] >= 0) & (M[6] <= 0) & (M[6] > M[7]) & (M[7] > M[8]))
    sell = ((M[3] < M[4]) & (M[4] < M[5]) & (M[5] == 0) & (M[5] < M[6]) & (M[6] < M[7])) | \
           ((M[3] < M[4]) & (M[4] < M[5]) & (M[5] <= 0) & (M[6] >= 0) & (M[6] < M[7]) & (M[7] < M[8]))
    e22 = ema(C, 22); buy &= (C - e22 > 10 * P); sell &= (e22 - C > 10 * P)
    T = nxt_t(B, H); end = np.where(srv_wday(T) == 5, 21, 23); eod = srv_hour(T) == end
    ent = np.where(buy & ~eod, 1, np.where(sell & ~eod, -1, 0)); ent[:60] = 0
    return book(D, B, ent, stopsP(P, 100, 0, 0), 0, c, "mt4_8239_Momo_trades", "H1", exL=eod, exS=eod)


def X17284(D, c):
    """RSI EA（H1）：RSI(14) 上穿 30 买、下穿 70 卖；反向穿越平仓；多空两本账各一单，无止损止盈。"""
    B = bars(D, H); r = rsi(B["c"], 14); rl = sh(r)
    up30 = (r > 30) & (rl < 30); dn70 = (r < 70) & (rl > 70)
    entL = np.where(up30, 1, 0); entL[:30] = 0; entS = np.where(dn70, -1, 0); entS[:30] = 0
    st = lambda j, d, e: (0.0, 0.0, 0.0)
    return book(D, B, entL, st, 0, c, "mt5_17284_RSI_EA", "H1", exL=dn70) + \
           book(D, B, entS, st, 0, c, "mt5_17284_RSI_EA", "H1", exS=up30)


def X7648(D, c):
    """Alexav SpeedUp M1（M1→M5）：上一根实体 >10 点（0.001）顺势开，每根最多一单、可多单叠加；SL 23 TP 26 移动 23。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; body = B["c"] - B["o"]
    ent = np.where(body > 10 * P, 1, np.where(-body > 10 * P, -1, 0)); ent[:20] = 0
    return book(D, B, ent, stopsP(P, 23, 26, 23), 1, c, "mt4_7648_Alexav_SpeedUp_M1", "M5", overlap=True)


def X13901(D, c, _k=3.0):
    """volatile action（H1 + H4 鳄鱼）：H4 鳄鱼多头排列且上一根 H4 开收都在齿线上，H1 真实波幅 >3×ATR23、阳线、24 根新高、收在高位 → 买；
    止损 0.6×该根波幅、止盈 1.0×该根波幅；对称卖。"""
    B = bars(D, H); O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]; B4 = bars(D, 4 * H, SRV)
    md4 = price(B4, 4); jaw, teeth, lips = sh(smma(md4, 13), 8), sh(smma(md4, 8), 5), sh(smma(md4, 5), 3)
    k4 = last_closed(B4["t"], nxt_t(B, H), 4 * H)
    J, Tt, Li, C4, O4 = take(jaw, k4), take(teeth, k4), take(lips, k4), take(B4["c"], k4), take(B4["o"], k4)
    gup = (Li > Tt) & (Li > J) & (Tt > J) & (C4 > Tt) & (O4 > Tt)
    gdn = (Li < Tt) & (Li < J) & (Tt < J) & (C4 < Tt) & (O4 < Tt)
    trr = tr(B); a23 = atr(B, 23); HL, HC, LC = Hh - L, np.abs(Hh - C), np.abs(L - C)
    vup = (trr > _k * a23) & (C > O) & (rmax(Hh, 24) == Hh) & (0.3 * HL >= HC)
    vdn = (trr > _k * a23) & (C < O) & (rmin(L, 20) == L) & (0.3 * HL > LC)
    ent = np.where(gup & vup, 1, np.where(gdn & vdn, -1, 0)); ent[:30] = 0

    def st(j, d, e): return e - d * 0.6 * trr[j], e + d * 1.0 * trr[j], 0.0
    return book(D, B, ent, st, 0, c, "mt4_13901_volatile_action", "H1")


@njit(cache=False)
def level_count(c, g, win):
    """第 j 根：把 c[j−win+1..j] 按 g[j] 取整，数和 round(c[j]/g[j]) 同一格的个数。"""
    n = len(c); out = np.zeros(n)
    for j in range(win - 1, n):
        if not (g[j] > 0): continue
        k0 = np.round(c[j] / g[j]); cnt = 0
        for i in range(j - win + 1, j + 1):
            if np.round(c[i] / g[j]) == k0: cnt += 1
        out[j] = cnt
    return out


def X22304(D, c):
    """Support and Resistance Trader（H1）：最近 499 根收盘按 10 点一格统计，现价所在格子出现 >15 次算支撑/阻力；
    现价在该价位上方 5 点内且 SMA25>SMA30 → 买，下方且 SMA25<SMA30 → 卖；SL 30 TP 100。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    g = np.nan_to_num(10 * P); cnt = level_count(C, g, 499)
    lvl = np.round(C / np.where(g > 0, g, np.nan)) * g
    s25, s30 = sma(C, 25), sma(C, 30)
    buy = (cnt > 15) & (C > lvl) & (s25 > s30); sell = (cnt > 15) & (C < lvl) & (s25 < s30)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:500] = 0
    return book(D, B, ent, stopsP(P, 30, 100, 0), 0, c, "mt5_22304_SR_Trader", "H1")


def X7645(D, c):
    """Abovebelowma（M15）：EMA(1)=典型价 (H+L+C)/3；开盘和收盘都在典型价下方（开盘低 1 点以上）且典型价比上一根高 → 买；对称卖。一单，反向信号平仓并反手。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; tp_ = price(B, 5); O, C = B["o"], B["c"]
    buy = (O < tp_ - P) & (C < tp_) & (sh(tp_) < tp_)
    sell = (O > tp_ + P) & (C > tp_) & (sh(tp_) > tp_)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return book(D, B, ent, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7645_Abovebelowma", "M15", exL=sell, exS=buy)


def X8174(D, c):
    """FullDump（H1）：碰 BB(20,3) 下轨且前 6 根 RSI14 有 <30 → 等收盘回到 BB(20,2) 下轨之上买，止损 = 碰轨以来最低 −10 点；
    最高碰 BB(20,2) 上轨或浮盈达 1 倍止损距离（原为保本+平一半）平；对称卖。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, L, C = B["h"], B["l"], B["c"]
    _, u2, d2 = bands(C, 20, 2.0); _, u3, d3 = bands(C, 20, 3.0); r = rsi(C, 14)
    r_lo = rmin(r, 6) < 30; r_hi = rmax(r, 6) > 70
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []
    for d in (1, -1):
        ok = 0; flag = 0; Bar = -1; busy_m = -1; busy_why = 1
        for j in range(60, nb - 1):
            touch = (L[j] <= d3[j]) if d > 0 else (Hh[j] >= u3[j])
            if touch:
                ok = 0; Bar = j
                if (r_lo[j] if d > 0 else r_hi[j]): flag = 1
            s = first[j + 1]
            has = busy_m > s or (busy_m == s and busy_why == 0)
            back = (C[j] > d2[j]) if d > 0 else (C[j] < u2[j])
            if ok == 0 and flag == 1 and back and not has:
                ok = 1; flag = 0; p = P[j]
                sl = (L[Bar:j + 1].min() - 10 * p) if d > 0 else (Hh[Bar:j + 1].max() + 10 * p)
                e = o[s]
                if not np.isfinite(sl) or d * (e - sl) <= 0: continue
                st2 = e + (e - sl)
                hit = ((Hh[j:] > u2[j:]) | (Hh[j:] > st2)) if d > 0 else ((L[j:] < d2[j:]) | (L[j:] < st2))
                x = np.flatnonzero(hit); cap = n
                if len(x):
                    k = j + x[0]; cap = first[k + 1] if k + 1 < nb else n
                cap = min(cap, s + MAXHOLD_MIN, n)
                m, px, why = sim(o, h, l, s, cap, d, e, sl, 0.0, 0.0, 0, False)
                out.append(rec(D, "mt4_8174_FullDump", c, "H1", s, m, d, e, px, why)); busy_m, busy_why = m, why
    return out


def X7649(D, c):
    """AOCCI（H1，源码只会买）：AO>0、CCI(55)≥0、价格在前一服务器日枢轴之上，且上一根这三条至少一条不成立 → 买；SL 40 TP 50。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; Bd = bars(D, DAY, SRV)
    a = ao(B); cc = cci(B, 55)
    kd = np.searchsorted(Bd["t"], nxt_t(B, H), side="right") - 2        # 决策时刻所在服务器日的前一天
    piv = (take(Bd["h"], kd) + take(Bd["l"], kd) + take(Bd["c"], kd)) / 3
    buy = (a > 0) & (cc >= 0) & (C > piv) & ((sh(a) < 0) | (sh(cc) <= 0) | (sh(C) < piv))
    ent = np.where(buy, 1, 0); ent[:60] = 0
    return book(D, B, ent, stopsP(P, 40, 50, 0), 0, c, "mt4_7649_AOCCI", "H1")


def X7647(D, c):
    """Alexav D1 Profit（D1，周二到周五开盘判断）：收盘上穿/站上 EMA6(最高价) + RSI10>60（+ 状态、MACD 信号线条件）→ 买；对称卖。
    源码一次开 4 单（TP 1/1.5/2/2.5×ATR28），这里当整单：SL 1.6×ATR28、TP 1×ATR28；不查持仓，可叠加。"""
    B = bars(D, DAY, SRV); O, C = B["o"], B["c"]
    eH, eL = sh(ema(B["h"], 6)), sh(ema(B["l"], 6))              # shift 2 → 第 j−1 根
    r = rsi(C, 10); mm, _ = macd(C, 5, 24, 14); sg = sma(mm, 14); sg1, sg2 = sg, sh(sg)
    A28 = atr(B, 28); wd = srv_wday(nxt_t(B, DAY))
    LTB = LTS = ""; BB = BS = False; ent = np.zeros(len(C), int)
    for j in range(40, len(C) - 1):
        if wd[j] not in (2, 3, 4, 5): continue
        if not np.isfinite(eH[j] + r[j] + sg2[j] + A28[j]): continue
        if O[j] < eH[j]: LTB = " "
        if r[j] >= 80: BB = True
        mb = (sg2[j] < 0) or (sg1[j] != 0 and (sg1[j] - sg2[j]) / sg1[j] > 0.5)
        Ab = C[j] > eH[j] and O[j] < eH[j] and r[j] > 60
        Bb = C[j] > eH[j] and O[j] > eH[j] and r[j] > 60 and not BB and LTB != "BUY" and mb
        if Ab or Bb: BS = False; LTB = "BUY"; ent[j] = 1
        if O[j] > eL[j]: LTS = " "
        if r[j] <= 25: BS = True
        ms = (sg2[j] > 0) or (sg1[j] != 0 and (sg1[j] - sg2[j]) / sg1[j] > 0.15)
        As = C[j] < eL[j] and O[j] > eL[j] and r[j] < 39
        Bs = C[j] < eL[j] and O[j] < eL[j] and r[j] < 39 and not BS and LTS != "SELL" and ms
        if As or Bs:
            BB = False; LTS = "SELL"
            ent[j] = -1 if ent[j] == 0 else 2          # 同一天多空都触发（极少）：标 2，下面拆开
    out = []
    def st(j, d, e): return e - d * 1.6 * A28[j], e + d * 1.0 * A28[j], 0.0
    eL_ = np.where(ent == 2, 1, np.where(ent == 1, 1, 0)); eS_ = np.where((ent == 2) | (ent == -1), -1, 0)
    out += book(D, B, eL_, st, 0, c, "mt4_7647_Alexav_D1_Profit", "D1", overlap=True)
    out += book(D, B, eS_, st, 0, c, "mt4_7647_Alexav_D1_Profit", "D1", overlap=True)
    return out


FUNCS = [X8537, X7605, X8212, X7643, X7667, X8239, X17284, X7648, X8194, X13901, X22304, X7645, X8174, X7649, X7647]
