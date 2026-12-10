# -*- coding: utf-8 -*-
"""第一百二十六轮 第 26 批：list_26.json 里能翻成规则的 EA。规则见 rules_26.md，全部 20 个的去留见 triage_26.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# ---------------- 小工具（沿用第 22 批写法） ----------------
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






# ---------------- 本批新增小工具 ----------------
def midx(D, T):
    """时刻 T（UTC 毫秒）对应的分钟下标；该分钟不存在返回 −1。"""
    t = D["t"]; i = np.searchsorted(t, T)
    return int(i) if (i < len(t) and t[i] == T) else -1


def first_at_or_after(D, T):
    return int(np.searchsorted(D["t"], T))


@njit(cache=False)
def st_line(h, l, c, factor, n):
    """Stormbreaker 源码 STValue 的 SuperTrend：Wilder ATR（首根 = TR），返回每根的方向（−1 收盘在线上方 = 多，+1 = 空）。"""
    N = len(c); dirn = np.zeros(N, np.int64)
    patr = 0.0; pu = 0.0; pl = 0.0; pline = 0.0
    for i in range(N):
        pc = c[i] if i == 0 else c[i - 1]
        tr = max(h[i] - l[i], max(abs(h[i] - pc), abs(l[i] - pc)))
        a = tr if i == 0 else (patr * (n - 1) + tr) / n
        mid = (h[i] + l[i]) / 2.0; bu = mid + factor * a; bl = mid - factor * a
        if i == 0:
            up = bu; lo = bl; line = up if c[i] <= up else lo
        else:
            up = bu if (bu < pu or c[i - 1] > pu) else pu
            lo = bl if (bl > pl or c[i - 1] < pl) else pl
            if abs(pline - pu) <= 1e-12 * max(1.0, abs(pu)):
                line = up if c[i] <= up else lo
            else:
                line = lo if c[i] >= lo else up
        patr = a; pu = up; pl = lo; pline = line
        dirn[i] = -1 if c[i] >= line else 1
    return dirn


# ---------------- 各 EA ----------------
def X74137(D, c):
    """003 Weekly Day Reversal：周一（服务器时间）阴线 → 周二 00:00 买，阳线 → 卖；止损 0.5×日线ATR14，止盈 2.5R，22:00 平。"""
    o, h, l, cl, t = D["o"], D["h"], D["l"], D["c"], D["t"]; n = len(o)
    Bd = bars(D, DAY, SRV); A = atr(Bd, 14); dow = srv_dow(Bd["t"]); out = []
    for k in range(1, len(Bd["t"])):
        if dow[k] != 2: continue                       # 第 k 根是周二，前一根（k−1）是周一
        T = Bd["t"][k]
        if Bd["t"][k - 1] != T - DAY or not np.isfinite(A[k - 1]): continue
        s = midx(D, T); mo = midx(D, T - 23 * H)        # 周一 01:00 那根 H1 的开盘（源码边界 bug：漏掉 00:00 那根）
        if s <= 0 or mo < 0: continue
        op, cp = o[mo], cl[s - 1]                      # 周一 23:00 那根 H1 的收盘 = 周二前一分钟收盘
        dd = -1 if cp > op else 1                      # Direction=reverse：阳线做空，否则做多
        e = o[s]; sld = 0.5 * A[k - 1]
        sl, tp = e - dd * sld, e + dd * 2.5 * sld
        ce = first_at_or_after(D, T + 22 * H); cap = min(ce, s + MAXHOLD_MIN, n)
        if cap <= s: continue
        m, px, why = sim(o, h, l, s, cap, dd, e, sl, tp, 0.0, 0, False)
        out.append(rec(D, "mt5_74137_WeeklyDayReversal", c, "D1", s, m, dd, e, px, why))
    return out


def X17352(D, c):
    """up3x1（MT5，EMA 版）：三条 EMA(24/60/120, 右移 6) 排列转换进场，止损 100 止盈 150，K 线开盘移动 40。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    m1, m2, m3 = ema(C, 24), ema(C, 60), ema(C, 120)
    a1, b1, c1 = sh(m1, 6), sh(m2, 6), sh(m3, 6)      # 源码 index 1 = 第 j−6 根的 EMA
    a0, b0, c0 = sh(m1, 5), sh(m2, 5), sh(m3, 5)      # 源码 index 0 = 第 j−5 根的 EMA（新 K 线 j+1 开盘时）
    buy = (a1 < b1) & (b1 < c1) & (b0 < a0) & (a0 < c0)
    sell = (a1 > b1) & (b1 > c1) & (b0 > a0) & (a0 > c0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:130] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 100, 150, 40, 0), 2, c, "mt5_17352_up3x1_EMA", "H1")


def X77718(D, c):
    """Stormbreaker ADX：H4 SuperTrend(10,3) 方向 + ADX14≥23 且 DI 同向进场；止损 收盘∓2×ATR10；ADX<18 或 ST 反向平仓。"""
    B = bars(D, 4 * H, SRV); C = B["c"]
    dirn = st_line(B["h"], B["l"], C, 3.0, 10)
    ax, pdi, mdi = adx_ema(B, 14); a10 = atr(B, 10)
    ok = np.isfinite(a10) & np.isfinite(ax)
    lg = ok & (dirn < 0) & (ax >= 23) & (pdi > mdi)
    st_ = ok & (dirn > 0) & (ax >= 23) & (mdi > pdi)
    ent = np.where(lg, 1, np.where(st_, -1, 0)); ent[:60] = 0
    exl = ok & ((ax < 18) | (dirn > 0)); exs = ok & ((ax < 18) | (dirn < 0))
    ex = np.where(exl & ~exs, 1, np.where(exs & ~exl, -1, 0))
    both = np.flatnonzero(exl & exs)                    # ADX<18 时多空都平
    exl_i = np.union1d(np.flatnonzero(ex == 1), both); exs_i = np.union1d(np.flatnonzero(ex == -1), both)
    def st(j, d, e):
        sl = C[j] - d * 2.0 * a10[j]
        if d > 0 and sl >= e: sl = e * (1 - 1e-5)
        if d < 0 and sl <= e: sl = e * (1 + 1e-5)
        return sl, 0.0, 0.0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = exl_i if d > 0 else exs_i; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + MAXHOLD_MIN, n)
        sl, tp, _ = st(j, d, o[s])
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, 0.0, 0, False)
        out.append(rec(D, "mt5_77718_StormbreakerADX", c, "H4", s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def X77967(D, c):
    """ORB Risk Managed：服务器 16:30–16:44 区间，16:45 挂区间外 2 点的买入/卖出止损单（OCO），止损 = 区间+4 点，止盈 2R，18:30 撤单，22:45 平。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    Bd = bars(D, DAY, SRV); A = atr(Bd, 14); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    for k in range(1, len(Bd["t"])):
        ds = Bd["t"][k]
        if not np.isfinite(A[k - 1]): continue
        rs = ds + 16 * H + 30 * MIN; re_ = rs + 15 * MIN; ee = ds + 18 * H + 30 * MIN; ce = ds + 22 * H + 45 * MIN
        i0 = first_at_or_after(D, rs); i1 = first_at_or_after(D, re_)
        if i1 - i0 < 7 or i1 >= n or t[i1] >= ee: continue
        hi, lo = h[i0:i1].max(), l[i0:i1].min(); rg = hi - lo
        if rg <= 0 or rg < 0.05 * A[k - 1] or rg > 0.60 * A[k - 1]: continue
        jh = np.searchsorted(Bh["t"], t[i1], "right") - 2
        if jh < 0 or not np.isfinite(P[jh]): continue
        p = P[jh]; buf = 2.0 * p; sld = rg + 2 * buf; md = 0.5 * p
        bL, sL = hi + buf, lo - buf
        okb = bL - o[i1] > md; oks = o[i1] - sL > md
        if not (okb or oks): continue
        i2 = first_at_or_after(D, ee); i3 = min(first_at_or_after(D, ce), n)
        hb = np.flatnonzero(h[i1:i2] >= bL) if okb else np.array([], int)
        hs = np.flatnonzero(l[i1:i2] <= sL) if oks else np.array([], int)
        mb = i1 + hb[0] if len(hb) else n; ms = i1 + hs[0] if len(hs) else n
        if mb == n and ms == n: continue
        if mb < ms or (mb == ms and abs(bL - o[mb]) <= abs(o[ms] - sL)):
            m0, d, L = mb, 1, bL; e = max(L, o[m0])
        else:
            m0, d, L = ms, -1, sL; e = min(L, o[m0])
        sl, tp = L - d * sld, L + d * 2.0 * sld
        cap = min(i3, m0 + MAXHOLD_MIN, n)
        if cap <= m0: continue
        m, px, why = sim(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_77967_ORB_RiskManaged", c, "H1", m0, m, d, e, px, why))
    return out


def X78343(D, c):
    """Monday Dip：周一日线收盘 < 上一个非周末日收盘 且 IBS ≤ 0.25 → 周二开盘买，止损 10%，周三日线收完（周四开盘）平。只做多。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    Bd = bars(D, DAY, SRV); dow = srv_dow(Bd["t"]); first = Bd["first"]; nb = len(first)
    Hd, Ld, Cd = Bd["h"], Bd["l"], Bd["c"]; out = []; free_at = 0
    for k in range(1, nb - 1):
        if dow[k] != 1: continue
        ref = -1
        for r in range(k - 1, max(k - 16, -1), -1):
            if dow[r] not in (0, 6): ref = r; break
        if ref < 0 or not (Cd[k] < Cd[ref]): continue
        rg = Hd[k] - Ld[k]
        if rg <= 0 or (Cd[k] - Ld[k]) / rg > 0.25: continue
        s = first[k + 1]
        if s < free_at: continue
        k2 = k + 2
        while k2 < nb and dow[k2 - 1] in (1, 2): k2 += 1          # 刚收盘那根是周三及以后（或周末）→ 该根开盘平
        cap = min(first[k2] if k2 < nb else n, s + MAXHOLD_MIN, n)
        e = o[s]
        m, px, why = sim(o, h, l, s, cap, 1, e, e * 0.9, 0.0, 0.0, 0, False)
        out.append(rec(D, "mt5_78343_MondayDip", c, "D1", s, m, 1, e, px, why)); free_at = m if why == 0 else m + 1
    return out


FUNCS = [X74137, X17352, X77718, X77967, X78343]
