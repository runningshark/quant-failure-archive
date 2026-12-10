# -*- coding: utf-8 -*-
"""第一百二十五轮 第 22 批：list_22.json 里能翻成规则的 EA。规则见 rules_22.md，全部 25 个的去留见 triage_22.json。"""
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




# ---------------- 本批新增小工具 ----------------
def srv_mod(t):
    """服务器时间的当日分钟数（0..1439）。"""
    return ((np.asarray(t) + SRV) % DAY) // MIN


def last_closed(tbig, T):
    """在时刻 T（某根 K 线开盘）时，大周期 tbig（开盘时间数组）里最近一根已收盘的下标。"""
    return np.searchsorted(tbig, T, "right") - 2


def manage(D, B, s, k0, d, e, sl, tp, hook, cap_abs, hook_at_entry=True):
    """逐根管理一笔单：每根 K 线开盘调用 hook(k, d, e, sl, 价) -> (是否平仓, 新止损)，K 线内部用 1 分钟线查止损止盈。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); first = B["first"]; nb = len(first); k = k0
    cap_abs = min(cap_abs, n)
    if hook_at_entry:
        cl, sl = hook(k, d, e, sl, o[s])
        if cl: return s, o[s], 0
    while True:
        seg = first[k + 1] if k + 1 < nb else n
        end = min(seg, cap_abs)
        if end > s:
            m, px, why = sim(o, h, l, s, end, d, e, sl, tp, 0.0, 0, False)
            if why != 0: return m, px, why
        if end >= cap_abs or k + 1 >= nb:
            mm = min(end, n - 1); return mm, o[mm], 0
        k += 1; s = first[k]
        cl, sl = hook(k, d, e, sl, o[s])
        if cl: return s, o[s], 0


@njit(cache=False)
def pend_engine(o, h, l, pm, pdir, pp, pexp, kind):
    """挂单撮合。pm 下单分钟（升序），pdir ±1，pp 价格，pexp 失效分钟（该分钟起无效），kind 0=止损单 1=限价单。
    任何一张成交 → 其余全部撤销（本批两个 EA 都是这样）。同一分钟多张都碰到 → 取离该分钟开盘价最近的一张。
    返回成交列表 (分钟, 订单下标, 成交价)。"""
    n = len(o); K = len(pm); act = np.empty(256, np.int64); na = 0; i = 0
    fm = np.empty(K, np.int64); fi = np.empty(K, np.int64); fp = np.empty(K); nf = 0
    m = pm[0] if K > 0 else n
    while m < n:
        while i < K and pm[i] <= m:
            if pm[i] == m and na < 256:
                act[na] = i; na += 1
            i += 1
        q = 0
        for r in range(na):
            if pexp[act[r]] > m:
                act[q] = act[r]; q += 1
        na = q
        if na == 0:
            if i >= K: break
            m = pm[i]; continue
        best = -1; bd = 1e300; bpx = 0.0
        for r in range(na):
            x = act[r]; d = pdir[x]; p = pp[x]; hit = False; px = p
            if kind == 0:
                if d > 0 and h[m] >= p: hit = True; px = max(p, o[m])
                elif d < 0 and l[m] <= p: hit = True; px = min(p, o[m])
            else:
                if d > 0 and l[m] <= p: hit = True; px = min(p, o[m])
                elif d < 0 and h[m] >= p: hit = True; px = max(p, o[m])
            if hit and abs(p - o[m]) < bd:
                bd = abs(p - o[m]); best = x; bpx = px
        if best >= 0:
            fm[nf] = m; fi[nf] = best; fp[nf] = bpx; nf += 1; na = 0
        m += 1
    return fm[:nf], fi[:nf], fp[:nf]


def cci_x(x, n):
    m = sma(x, n); md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * md)


def std_ma(x, n, m):
    """MT5 iStdDev：以当根均线值 m 为中心，最近 n 个价格的均方差开方。"""
    s1 = pd.Series(x).rolling(n).mean().to_numpy(); s2 = pd.Series(x * x).rolling(n).mean().to_numpy()
    return np.sqrt(np.maximum(s2 - 2 * m * s1 + m * m, 0))


# ---------------- 各 EA ----------------
def X20194(D, c):
    """Trend RDS（mt5 20194，H1）：服务器 09–11 点每根新 K 线，最近 3 根低点抬高（且不是高点同时降低的收敛形）→ 平空买；高点降低 → 平多卖；每根都可加仓。止损 30 止盈 65。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, Lw = B["h"], B["l"]
    hd = (Hh < sh(Hh)) & (sh(Hh) < sh(Hh, 2)); lu = (Lw > sh(Lw)) & (sh(Lw) > sh(Lw, 2))
    conf = hd & lu
    buy = lu & ~conf; sell = hd & ~conf & ~buy
    hr_next = np.r_[srv_hour(B["t"][1:]), -1]
    win = (hr_next >= 9) & (hr_next < 12)
    ent = np.where(buy & win, 1, np.where(sell & win, -1, 0)); ent[:5] = 0
    ex = np.where(buy & win, -1, np.where(sell & win, 1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 30, 65, 0), 0, c, "mt5_20194_TrendRDS", "H1", overlap=True)


def X19968(D, c):
    """Invest System 4.5（mt5 19968，H4）：每根 H4 开盘空仓时按上一根 H4 阴阳方向开仓（十字沿用上次方向），止损 240 止盈 40（H4 点）。马丁手数忽略。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    dr = np.sign(B["c"] - B["o"]); dr = pd.Series(np.where(dr == 0, np.nan, dr)).ffill().fillna(0).to_numpy().astype(int)
    ent = dr.copy(); ent[:15] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 240, 40, 0), 0, c, "mt5_19968_InvestSystem45", "H4")


@njit(cache=False)
def burg_sig(op, minp, maxl, npast, no):
    n = len(op); nf = npast - no - 1
    so = np.zeros(n, np.int64); sc = np.zeros(n, np.int64)
    p = np.empty(npast); a = np.zeros(no + 1); df = np.empty(npast); db = np.empty(npast); pf = np.empty(nf + 1)
    for k in range(npast + 1, n):
        if not (np.isfinite(minp[k]) and np.isfinite(maxl[k])): continue
        for t in range(npast): p[t] = np.log(op[k - npast + 1 + t] / op[k - npast + t])
        for t in range(no + 1): a[t] = 0.0
        den = 0.0
        for t in range(npast): den += p[t] * p[t]
        den *= 2.0
        for t in range(npast): df[t] = p[t]; db[t] = p[t]
        r = 0.0
        for kk in range(1, no + 1):
            num = 0.0
            for t in range(kk, npast): num += df[t] * db[t - 1]
            den = (1 - r * r) * den - df[kk - 1] * df[kk - 1] - db[npast - 1] * db[npast - 1]
            r = -2.0 * num / den if den != 0.0 else 0.0
            a[kk] = r; kh = kk // 2
            for t in range(1, kh + 1):
                ki = kk - t; tmp = a[t]; a[t] += r * a[ki]
                if t != ki: a[ki] += r * tmp
            if kk < no:
                for t in range(npast - 1, kk - 1, -1):
                    tmp = df[t]; df[t] += r * db[t - 1]; db[t] = db[t - 1] + r * tmp
        for nn in range(npast - 1, npast + nf):
            s_ = 0.0
            for t in range(1, no + 1):
                if nn - t < npast: s_ -= a[t] * p[nn - t]
                else: s_ -= a[t] * pf[nn - t - npast + 1]
            pf[nn - npast + 1] = s_
        pf[0] = op[k]
        for t in range(1, nf + 1): pf[t] = pf[t - 1] * np.exp(pf[t])
        ymax = pf[0]; ymin = pf[0]; imax = 0; imin = 0; os_ = 0; cs = 0
        for t in range(1, nf):
            if pf[t] > ymax and os_ == 0:
                ymax = pf[t]; imax = t
                if imin == 0 and ymax - ymin >= maxl[k]: cs = 1
                if imin == 0 and ymax - ymin >= minp[k]: os_ = 1
            if pf[t] < ymin and os_ == 0:
                ymin = pf[t]; imin = t
                if imax == 0 and ymax - ymin >= maxl[k]: cs = -1
                if imax == 0 and ymax - ymin >= minp[k]: os_ = -1
        so[k] = os_; sc[k] = cs
    return so, sc


def X19046(D, c, minp=160.0, maxl=130.0):
    """Burg Extrapolator（mt5 19046，H1）：每根开盘用最近 200 根开盘价对数收益拟合 Burg AR(74)，外推 125 根；
    先向上走出 ≥160 点（期间没先创新低）→ 买，先向下 → 卖；只在空仓时开。持多时预测向下 ≥130 点或开空信号 → 平多；空单只靠止损（源码 bug）。止损 180 点。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    Pk = sh(P)                                                    # 第 k 根开盘时最近已收盘那根的 ATR
    so, sc = burg_sig(B["o"].astype(float), minp * Pk, maxl * Pk, 200, int(0.37 * 200))
    cl_long = np.flatnonzero((sc == -1) | (so == -1))
    out = []; k = 202
    while k < nb - 1:
        d = int(so[k])
        if d == 0 or not np.isfinite(Pk[k]): k += 1; continue
        s = first[k]; e = o[s]; sl = e - d * 180 * Pk[k]; cap = min(s + MAXHOLD_MIN, n); k2 = -1
        if d > 0:
            q = np.searchsorted(cl_long, k + 1)
            if q < len(cl_long) and first[cl_long[q]] < cap: k2 = cl_long[q]; cap = first[k2]
        m, px, why = sim(o, h, l, s, cap, d, e, sl, 0.0, 0.0, 0, False)
        out.append(rec(D, "mt5_19046_BurgExtrapolator", c, "H1", s, m, d, e, px, why))
        if why == 0 and k2 >= 0 and m == first[k2]: k = k2 + 1            # 信号平仓那根不再开
        else: k = int(np.searchsorted(first, m, "right"))
    return out


def X19095(D, c):
    """Anubis（mt5 19095，图表 H1）：H4 CCI(11,收盘) 超买/超卖 + M15 MACD(20,50,2) 主线穿信号线（多：零下上穿；空：零上下穿）开仓，
    每方向最多 2 笔；止损 100 点、止盈 2.9×H4 标准差(30,EMA)；浮盈 65 点保本；多单遇 M15 大阳线(>2×ATR12) 或 MACD 回落且浮盈>28 点平。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    B4 = bars(D, 4 * H, SRV); B15 = bars(D, 15 * MIN)
    cci4 = cci_x(B4["c"], 11); e30 = ema(B4["c"], 30); sd30 = std_ma(B4["c"], 30, e30)
    mm, ms = macd(B15["c"], 20, 50, 2); at15 = atr(B15, 12)
    i4 = last_closed(B4["t"], B["t"]); i15 = last_closed(B15["t"], B["t"])     # i15 = M15 shift 1
    ok = (i4 >= 0) & (i15 >= 1)
    i4c = np.clip(i4, 0, None); a1 = np.clip(i15, 0, None); a2 = np.clip(i15 - 1, 0, None)
    CCI = np.where(ok, cci4[i4c], np.nan); TK = np.where(ok, 2.9 * sd30[i4c], np.nan)
    m1, m2, s1, s2 = mm[a1], mm[a2], ms[a1], ms[a2]
    sell = ok & (CCI > 80) & (m2 >= s2) & (m1 < s1) & (m1 > 0)
    buy = ok & (CCI < -80) & (m2 <= s2) & (m1 > s1) & (m1 < 0)
    bigup = ok & (B15["c"][a1] - B15["o"][a1] > 2 * at15[a1]); mdn = m1 < m2
    Pk = sh(P)

    def hook_b(k, d, e, sl, px):
        p = Pk[k]
        if np.isfinite(p) and px - 65 * p > e and e > sl: sl = e
        return bool(bigup[k] or (mdn[k] and np.isfinite(p) and px - e > 28 * p)), sl

    def hook_s(k, d, e, sl, px):
        p = Pk[k]
        if np.isfinite(p) and px + 65 * p < e and e < sl: sl = e
        return False, sl

    out = []; ends = {1: [], -1: []}; lastL = 0.0; lastS = 0.0
    for k in range(60, nb - 1):
        s = first[k]; p = Pk[k]
        if not np.isfinite(p): continue
        cmd = 1 if buy[k] else (-1 if sell[k] else 0)
        nbuy = sum(1 for x in ends[1] if x >= s); nsel = sum(1 for x in ends[-1] if x >= s)
        if nsel == 0: lastS = 0.0
        if nbuy == 0: lastL = 0.0
        if cmd == 0 or not np.isfinite(TK[k]): continue
        e = o[s]
        if cmd == 1 and nbuy < 2 and abs(e - lastL) > 20 * p:
            m, px, why = manage(D, B, s, k, 1, e, e - 100 * p, e + TK[k], hook_b, s + MAXHOLD_MIN)
            out.append(rec(D, "mt5_19095_Anubis", c, "H1", s, m, 1, e, px, why)); ends[1].append(m); lastL = e
        if cmd == -1 and nsel < 2 and abs(e - lastS) > 20 * p:
            m, px, why = manage(D, B, s, k, -1, e, e + 100 * p, e - TK[k], hook_s, s + MAXHOLD_MIN)
            out.append(rec(D, "mt5_19095_Anubis", c, "H1", s, m, -1, e, px, why)); ends[-1].append(m); lastL = e   # 源码 bug：卖出后改的是 lastLongPrice
        if len(ends[1]) > 20: ends[1] = [x for x in ends[1] if x >= s]
        if len(ends[-1]) > 20: ends[-1] = [x for x in ends[-1] if x >= s]
    return out


def X47664(D, c):
    """Simple Pending Orders Time（mt5 47664）：服务器 15:00–15:59 每分钟，无挂单且无持仓 → 现价 ±10 点挂买入止损/卖出止损，止损 20 点、无止盈（两张独立）；16:00 全平全撤。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; out = []
    sd0 = (t[0] + SRV) // DAY + 1; sd1 = (t[-1] + SRV) // DAY
    for sd in range(sd0, sd1 + 1):
        T15 = sd * DAY - SRV + 15 * H; a = np.searchsorted(t, T15); b = np.searchsorted(t, T15 + H)
        if b >= n or a >= b: continue
        jh = np.searchsorted(B["t"], t[a], "right") - 2
        if jh < 0 or not np.isfinite(P[jh]): continue
        p = P[jh]; pend = []; pos_end = []
        for m in range(a, b):
            if not pend and all(x < m for x in pos_end):
                pend = [(1, o[m] + 10 * p), (-1, o[m] - 10 * p)]
            keep = []
            for d, L in pend:
                if (d > 0 and h[m] >= L) or (d < 0 and l[m] <= L):
                    e = max(L, o[m]) if d > 0 else min(L, o[m])
                    mx, px, why = sim(o, h, l, m, b, d, e, e - d * 20 * p, 0.0, 0.0, 0, True)
                    out.append(rec(D, "mt5_47664_SimplePendingTime", c, "H1", m, mx, d, e, px, why)); pos_end.append(mx)
                else: keep.append((d, L))
            pend = keep
    return sorted(out, key=lambda r: r["s"])


def X17510(D, c):
    """MA2CCI（mt5 17510，H1）：EMA10 上穿 EMA37 且 CCI(39,典型价) 上穿 0 → 买，反之卖；止损 = max(ATR3, 15 点)；均线反向交叉平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; f, s_ = ema(B["c"], 10), ema(B["c"], 37); cc = cci(B, 39); a3 = atr(B, 3)
    xu = (f > s_) & (sh(f) <= sh(s_)); xd = (f < s_) & (sh(f) >= sh(s_))
    buy = xu & (cc > 0) & (sh(cc) <= 0); sell = xd & (cc < 0) & (sh(cc) >= 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    ex = np.where(xd, 1, np.where(xu, -1, 0))
    def st(j, d, e): return e - d * max(a3[j], 15 * P[j]), 0.0, 0.0
    return run_book(D, B, ent, ex, st, 0, c, "mt5_17510_MA2CCI", "H1")


def X17423(D, c):
    """TDSGlobal（mt5 17423，D1）：每小时第 0 分钟检查。日线 MACD(12,23) 主线上升且 WPR(24)<−75 → 上一根日线高点+1 点挂买入止损（离现价不足 16 点则挂现价+16 点），
    止损 = 日线低点−1 点，止盈 999 点；方向反了撤单，日线高点降低时下移挂单；持仓每小时移动止损 10 点（空单无浮盈条件）。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    Bd = bars(D, DAY, SRV); mm = ema(Bd["c"], 12) - ema(Bd["c"], 23)
    hh = pd.Series(Bd["h"]).rolling(24).max().to_numpy(); ll = pd.Series(Bd["l"]).rolling(24).min().to_numpy()
    wpr = -100 * (hh - Bd["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)
    kd = np.searchsorted(Bd["t"], B["t"], "right") - 1
    isb = isb_of(D, B); out = []; pend = None; pos = None
    for k in range(30, nb):
        s = first[k]; q = kd[k]
        # 1) 上一小时到这一小时之间：挂单成交、持仓出场（在 k 开盘之前已经处理到 s）
        # 2) 这一刻的检查
        p = P[k - 1]
        if q >= 30 and np.isfinite(p):
            dr = 1 if mm[q - 1] > mm[q - 2] else (-1 if mm[q - 1] < mm[q - 2] else 0)
            w1 = wpr[q - 1]; H1, L1, H2, L2 = Bd["h"][q - 1], Bd["l"][q - 1], Bd["h"][q - 2], Bd["l"][q - 2]; px = o[s]
            if pend is None and pos is None:
                if dr == 1 and w1 < -75:
                    pr = H1 + p if H1 + p > px + 16 * p else px + 16 * p
                    pend = [1, pr, L1 - p, pr + 999 * p]
                elif dr == -1 and w1 > -25:
                    pr = L1 - p if L1 - p < px - 16 * p else px - 16 * p
                    pend = [-1, pr, H1 + p, pr - 999 * p]
            elif pend is not None:
                if pend[0] == 1 and dr == -1: pend = None
                elif pend[0] == -1 and dr == 1: pend = None
                elif pend[0] == 1 and H1 < H2:
                    pend[1] = H1 + p if H1 > px + 16 * p else px + 16 * p; pend[2] = L1 - p
                elif pend[0] == -1 and L1 > L2:
                    pend[1] = L1 - p if L1 < px - 16 * p else px - 16 * p; pend[2] = H1 + p
            elif pos is not None:
                d, e, sl, tp, s0 = pos
                if d > 0 and px - e > 10 * p and sl < px - 10 * p: sl = px - 10 * p; tp = px + 999 * p
                elif d < 0 and sl > px + 10 * p: sl = px + 10 * p; tp = px - 999 * p
                pos = [d, e, sl, tp, s0]
        # 3) 这一小时内的撮合
        b = first[k + 1] if k + 1 < nb else n; a = s
        if pend is not None:
            d, L = pend[0], pend[1]
            hit = np.flatnonzero(h[a:b] >= L) if d > 0 else np.flatnonzero(l[a:b] <= L)
            if len(hit):
                m0 = a + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
                pos = [d, e, pend[2], pend[3], m0]; pend = None; a = m0
        if pos is not None:
            d, e, sl, tp, s0 = pos
            cap = min(b, s0 + MAXHOLD_MIN)
            m, px2, why = simg(o, h, l, isb, a, cap, d, e, sl, tp, 0, 0.0, 0.0, 0.0, -1, a == s0)
            if why != 0 or cap < b or m >= n - 1:
                out.append(rec(D, "mt5_17423_TDSGlobal", c, "D1", s0, m, d, e, px2, why)); pos = None
    return out


@njit(cache=False)
def nightflat_loop(o, h, l, isb, hrm, barix, first, Hb, Lb, Pp, maxhold):
    n = len(o); R = np.empty((200000, 5)); nr = 0; free = 0
    for m in range(n):
        if m < free or hrm[m] > 1: continue
        j = barix[m]
        if j < 3: continue
        p = Pp[j - 1]
        if not np.isfinite(p): continue
        rh = o[m]; rl = o[m]
        for q in range(first[j], m):
            if h[q] > rh: rh = h[q]
            if l[q] < rl: rl = l[q]
        hi = max(Hb[j - 2], Hb[j - 1], rh); lo = min(Lb[j - 2], Lb[j - 1], rl); df = hi - lo; bid = o[m]
        if not (df > 18 * p and df < 28 * p): continue
        d = 0; sl = 0.0
        if bid > lo and bid <= lo + df / 4.0:
            d = 1; sl = lo - df / 3.0
        elif bid < hi and bid >= hi - df / 4.0:
            d = -1; sl = hi + df / 3.0
        if d == 0: continue
        e = bid; cap = min(m + maxhold, n)
        mx, px, why = simg(o, h, l, isb, m, cap, d, e, sl, e + d * 50 * p, 1, 15 * p, 5 * p, 0.0, -1, False)
        R[nr, 0] = m; R[nr, 1] = mx; R[nr, 2] = d; R[nr, 3] = px; R[nr, 4] = why; nr += 1
        if nr >= 200000: break
        free = mx + 1 if why != 0 else mx
    return R[:nr]


def X20815(D, c):
    """Night Flat Trade（mt5 20815，H1）：服务器 00:00–01:59 逐分钟，最近 3 根 H1（含当前）高低差在 18–28 点之间、价格在区间下 1/4 → 买（止损 = 低点 − 1/3 区间），上 1/4 → 卖；止盈 50 点，移动 15/步长 5。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; isb = isb_of(D, B)
    hrm = srv_hour(D["t"]).astype(np.int64); barix = minute_bar(D, B)
    R = nightflat_loop(o, h, l, isb, hrm, barix, B["first"], B["h"], B["l"], P, MAXHOLD_MIN)
    return [rec(D, "mt5_20815_NightFlatTrade", c, "H1", int(m), int(mx), int(d), o[int(m)], px, int(why)) for m, mx, d, px, why in R]


@njit(cache=False)
def pipso_loop(o, h, l, barix, hi_b, lo_b, work, maxhold):
    """R 列：进场分钟、出场分钟、方向、进场价、出场价、原因。"""
    n = len(o); R = np.empty((400000, 6)); nr = 0; d = 0; e = 0.0; sl = 0.0; s0 = 0
    for m in range(n):
        j = barix[m]; hi = hi_b[j]; lo = lo_b[j]
        if not (np.isfinite(hi) and np.isfinite(lo)): continue
        if d != 0 and m > s0:
            xp = 0.0; why = -1
            if m - s0 >= maxhold:
                xp = o[m]; why = 0
            elif d > 0:
                if l[m] <= sl:
                    xp = sl if o[m] > sl else o[m]; why = 1
                elif h[m] >= hi:
                    xp = max(hi, o[m]); why = 0
            else:
                if h[m] >= sl:
                    xp = sl if o[m] < sl else o[m]; why = 1
                elif l[m] <= lo:
                    xp = min(lo, o[m]); why = 0
            if why >= 0:
                R[nr, 0] = s0; R[nr, 1] = m; R[nr, 2] = d; R[nr, 3] = e; R[nr, 4] = xp; R[nr, 5] = why; nr += 1
                if nr >= 400000: break
                od = d; d = 0
                if why == 1: continue                                   # 止损那一分钟不再开
        if d == 0 and work[m]:
            if h[m] >= hi:
                e = max(hi, o[m]); d = -1; sl = e + 4 * (hi - lo); s0 = m
            elif l[m] <= lo:
                e = min(lo, o[m]); d = 1; sl = e - 4 * (hi - lo); s0 = m
    return R[:nr]


def X18333(D, c):
    """Pipso（mt5 18333，H1）：前 36 根 H1 的最高/最低作通道；价格碰上沿 → 平多、（服务器 00:00–08:59 且空仓时）开空；碰下沿 → 平空、开多；止损 = 4 倍通道宽，无止盈。"""
    o, h, l = D["o"], D["h"], D["l"]; B = bars(D, H)
    hi = sh(pd.Series(B["h"]).rolling(36).max().to_numpy()); lo = sh(pd.Series(B["l"]).rolling(36).min().to_numpy())
    work = srv_hour(D["t"]) < 9
    R = pipso_loop(o, h, l, minute_bar(D, B), hi, lo, work, MAXHOLD_MIN)
    return [rec(D, "mt5_18333_Pipso", c, "H1", int(s0), int(m), int(d), e, xp, int(why)) for s0, m, d, e, xp, why in R]


def _blocks_tp(lowarr, highs, j1, o1, tpb, d):
    """MacdPatternTraderAll 的止盈：从当前根（只有开盘价）往前每 tpb 根一段，空单取段内最低；更早一段更低就继续往前。"""
    def blk(x):
        a = j1 - x - tpb + 1; b = j1 - x                       # 段：shift x .. x+tpb-1 → 下标 j1−x−tpb+1 .. j1−x
        if a < 0: return np.nan
        seg = (lowarr if d < 0 else highs)[a:b + 1].copy()
        if x == 0: seg[-1] = o1                               # 当前根刚开盘：高=低=开盘价
        return seg.min() if d < 0 else seg.max()
    x = 0
    while True:
        t0 = blk(x); t1 = blk(x + tpb)
        if not (np.isfinite(t0) and np.isfinite(t1)): return np.nan
        if (d < 0 and t0 > t1) or (d > 0 and t0 < t1): x += tpb; continue
        return t0


def X17136(D, c):
    """MacdPatternTraderAll（mt5 17136，H1）：6 组 MACD(快,慢,1) 主线，shift 2 那根接近 0（shift 1、3 的绝对值都是它的 5 倍以上）→ shift 3 为正或 shift 1 为负就卖，否则买；
    止损 = 最近 N 根极值 ± 偏移点数，止盈 = 往前逐段找更低低点/更高高点；每根开盘浮盈 > 5 点且（收盘越过 EMA21 或 高/低越过 (SMA98+EMA365)/2）→ 整单平（源码分批平）。"""
    o = D["o"]; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first); Hh, Lw, C = B["h"], B["l"], B["c"]
    e21 = ema(C, 21); mid = (sma(C, 98) + ema(C, 365)) / 2; Pk = sh(P)
    pats = [(24, 13, 22, 40, 32), (17, 7, 2, 50, 2), (32, 2, 8, 2, 12), (4, 9, 10, 45, 32), (6, 2, 8, 45, 42), (4, 8, 26, 20, 42)]
    sig = []
    for f, s_, slb, ots, tpb in pats:
        M = ema(C, f) - ema(C, s_); m1, m2, m3 = M, sh(M), sh(M, 2)
        with np.errstate(divide="ignore", invalid="ignore"):
            rat = (np.abs(m3 / m2) >= 5) & (np.abs(m1 / m2) >= 5)
        se = rat & ((m3 > 0) | (m1 < 0)); bu = rat & ~se & ((m3 < 0) | (m1 > 0))
        sig.append((np.where(se, -1, np.where(bu, 1, 0)), slb, ots, tpb))

    def hook(k, d, e, sl, px):
        p = Pk[k]
        if not np.isfinite(p) or d * (px - e) <= 5 * p: return False, sl
        if d > 0: cl = C[k - 1] > e21[k - 1] or Hh[k - 1] > mid[k - 1]
        else: cl = C[k - 1] < e21[k - 1] or Lw[k - 1] < mid[k - 1]
        return bool(cl), sl

    out = []
    for j in range(400, nb - 1):
        p = P[j]
        if not np.isfinite(p): continue
        k = j + 1; s = first[k]; e = o[s]
        for ent, slb, ots, tpb in sig:
            d = int(ent[j])
            if d == 0: continue
            if d < 0: sl = Hh[j - slb + 1:j + 1].max() + ots * p
            else: sl = Lw[j - slb + 1:j + 1].min() - ots * p
            tp = _blocks_tp(Lw, Hh, k, e, tpb, d)
            if not np.isfinite(tp) or d * (tp - e) <= 0 or d * (e - sl) <= 0: continue   # 止盈/止损在错误一侧 → 下单被拒
            m, px, why = manage(D, B, s, k, d, e, sl, tp, hook, s + MAXHOLD_MIN, hook_at_entry=False)
            out.append(rec(D, "mt5_17136_MacdPatternTraderAll", c, "H1", s, m, d, e, px, why))
    return out


def X20679(D, c):
    """Surefirething（mt5 20679，H1）：每根 H1 开盘按上一根算 L4 = 收 − 0.55×振幅 挂买入限价、H4 = 收 + 0.55×振幅 挂卖出限价，止损止盈各 50 点；
    挂单不过期、一直累积，任何一张成交 → 撤掉全部挂单；服务器 23:50 撤单、23:51 全平；逐笔移动 25/步长 1。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    isb = isb_of(D, B)
    pm, pdr, pp, pex, psl, ptp, ptr = [], [], [], [], [], [], []
    for k in range(20, nb):
        p = P[k - 1]; s = first[k]
        if not np.isfinite(p): continue
        R = B["h"][k - 1] - B["l"][k - 1]; C = B["c"][k - 1]
        T = t[s]; ds = ((T + SRV) // DAY) * DAY - SRV; tx = ds + 23 * H + 50 * MIN
        if T >= tx: tx += DAY
        ex = int(np.searchsorted(t, tx))
        for d, L in ((1, C - 0.55 * R), (-1, C + 0.55 * R)):
            if (d > 0 and not L < o[s]) or (d < 0 and not L > o[s]): continue
            pm.append(s); pdr.append(d); pp.append(L); pex.append(ex); psl.append(L - d * 50 * p); ptp.append(L + d * 50 * p); ptr.append(p)
    if not pm: return []
    pm = np.array(pm, np.int64); pex_a = np.array(pex, np.int64)
    fm, fi, fp = pend_engine(o, h, l, pm, np.array(pdr, np.int64), np.array(pp, float), pex_a, 1)
    out = []
    for m0, i, e in zip(fm, fi, fp):
        d = pdr[i]; p = ptr[i]; cap = min(int(pex_a[i]) + 1, n, int(m0) + MAXHOLD_MIN)
        m, px, why = simg(o, h, l, isb, int(m0), cap, d, e, psl[i], ptp[i], 1, 25 * p, 1 * p, 0.0, -1, True)
        out.append(rec(D, "mt5_20679_Surefirething", c, "H1", int(m0), int(m), d, e, px, why, fin=MAKER, tp_maker=True))
    return out


def X2415(D, c):
    """JK Synchro（mt5 2415，H1）：服务器 03:00–06:59 逐分钟，最近 18 根已收盘 H1 里阴线多于阳线 → 买，阳线多 → 卖（源码变量名反了，照字面）；
    最多 10 笔，两次开仓至少隔 9 分钟（任何一笔平仓后立即解除）；止损 50 止盈 150，逐笔移动 15/步长 5。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; isb = isb_of(D, B)
    bear = (B["o"] > B["c"]).astype(float); bull = (B["o"] < B["c"]).astype(float)
    nbear = pd.Series(bear).rolling(18).sum().to_numpy(); nbull = pd.Series(bull).rolling(18).sum().to_numpy()
    bix = minute_bar(D, B)
    sd0 = (t[0] + SRV) // DAY + 1; sd1 = (t[-1] + SRV) // DAY; out = []; ends = []; last_in = -10**9; reset = True
    for sd in range(sd0, sd1 + 1):
        T3 = sd * DAY - SRV + 3 * H; a = np.searchsorted(t, T3); b = min(np.searchsorted(t, T3 + 4 * H), n - 1)
        for m in range(a, b):
            if any(last_in <= x < m for x in ends): reset = True         # 有单平仓 → m_last_deal_IN = 0
            ends = [x for x in ends if x >= m]
            if len(ends) >= 10: continue
            if m - last_in < 9 and not reset: continue
            j = bix[m] - 1
            if j < 20 or not np.isfinite(P[j]): continue
            d = 1 if nbear[j] > nbull[j] else (-1 if nbear[j] < nbull[j] else 0)
            if d == 0: continue
            p = P[j]; e = o[m]
            mx, px, why = simg(o, h, l, isb, m, min(m + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 150 * p, 1, 15 * p, 5 * p, 0.0, -1, False)
            out.append(rec(D, "mt5_2415_JKSynchro", c, "H1", m, mx, d, e, px, why)); ends.append(mx); last_in = m; reset = False
    return out


@njit(cache=False)
def sim_jaw(o, h, l, lev, s, cap, d, e):
    """RideAlligator：无初始止损，价格在下颚线之上（多）时把止损上移到下颚线（只往有利方向、逐分钟用开盘价判断）。"""
    sl = 0.0
    for m in range(s, cap):
        J = lev[m]
        if m > s and np.isfinite(J) and J > 0:
            if d > 0 and J < o[m] and (sl == 0.0 or J > sl): sl = J
            if d < 0 and J > o[m] and (sl == 0.0 or J < sl): sl = J
        if sl > 0:
            if d > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if d < 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X17116(D, c):
    """RideAlligator（mt5 17116，H1）：鳄鱼线 LWMA(中价) 21/13/8、右移 13/8/5；唇线上穿下颚线且齿线在下颚线下 → 买，反之卖（空仓随时进）；
    无止损止盈，止损跟随下颚线（只往有利方向移）。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); first = B["first"]; nb = len(first); md = price(B, 4)
    jaw = sh(lwma(md, 21), 13); teeth = sh(lwma(md, 13), 8); lips = sh(lwma(md, 8), 5)   # 第 j 根的值 = shift 1（在 j+1 开盘读）
    buy = (lips > jaw) & (teeth < jaw) & (sh(lips) < sh(jaw)); sell = (lips < jaw) & (teeth > jaw) & (sh(lips) > sh(jaw))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    bix = minute_bar(D, B); lev = sh(jaw)[bix]                                   # 第 k 根里每分钟的 JawsNow = 第 k−1 根的 jaw 值
    out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n; d = int(ent[j]); s = max(a, free_at)
        while s < b:
            m, px, why = sim_jaw(o, h, l, lev, s, min(s + MAXHOLD_MIN, n), d, o[s])
            out.append(rec(D, "mt5_17116_RideAlligator", c, "H1", s, m, d, o[s], px, why))
            free_at = m + 1 if why != 0 else m; s = free_at
            if m >= n - 1: break
    return out


def X20149(D, c):
    """Hans123_Trader（mt5 20149，H1）：服务器 06:00–09:59 每根 H1 开盘，在最近 80 根（含当前根开盘价）最高价挂买入止损、最低价挂卖出止损（各自比现价远才挂），
    止损止盈各 50 点，当天 23:59 过期；挂单累积，任何一张成交 → 撤掉全部挂单；逐笔移动 10/步长 5。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    isb = isb_of(D, B); hr = srv_hour(B["t"])
    hh79 = pd.Series(B["h"]).rolling(79).max().to_numpy(); ll79 = pd.Series(B["l"]).rolling(79).min().to_numpy()
    pm, pdr, pp, pex, ptr = [], [], [], [], []
    for k in range(80, nb):
        if not (6 <= hr[k] < 10): continue
        p = P[k - 1]; s = first[k]
        if not np.isfinite(p): continue
        HP = max(hh79[k - 1], o[s]); LP = min(ll79[k - 1], o[s])
        T = t[s]; tx = ((T + SRV) // DAY) * DAY - SRV + 23 * H + 59 * MIN; ex = int(np.searchsorted(t, tx))
        if HP > o[s]: pm.append(s); pdr.append(1); pp.append(HP); pex.append(ex); ptr.append(p)
        if LP < o[s]: pm.append(s); pdr.append(-1); pp.append(LP); pex.append(ex); ptr.append(p)
    if not pm: return []
    fm, fi, fp = pend_engine(o, h, l, np.array(pm, np.int64), np.array(pdr, np.int64), np.array(pp, float), np.array(pex, np.int64), 0)
    out = []
    for m0, i, e in zip(fm, fi, fp):
        d = pdr[i]; p = ptr[i]; L = pp[i]
        m, px, why = simg(o, h, l, isb, int(m0), min(int(m0) + MAXHOLD_MIN, n), d, e, L - d * 50 * p, L + d * 50 * p, 1, 10 * p, 5 * p, 0.0, -1, True)
        out.append(rec(D, "mt5_20149_Hans123Trader", c, "H1", int(m0), int(m), d, e, px, why))
    return out


def X19906(D, c):
    """Diff_TF_MA_EA（mt5 19906，图表 H1）：H4 SMA10（最近两根已收盘 H4）和 H1 SMA40（最近两根已收盘 H1）交叉：H4 均线从下穿到上 → 平空买，反之 → 平多卖；无止损止盈，一直在市。"""
    B = bars(D, H); B4 = bars(D, 4 * H, SRV); m4 = sma(B4["c"], 10); m1 = sma(B["c"], 40)
    i4 = last_closed(B4["t"], B["t"]); ok = i4 >= 1; ia = np.clip(i4, 1, None)
    tf1 = np.where(ok, m4[ia], np.nan); tf2 = np.where(ok, m4[ia - 1], np.nan)
    a1, a2 = sh(m1), sh(m1, 2)                                                  # 第 k 根开盘时的 shift 1、2
    lo = (tf2 < a2) & (tf1 > a1); so = (tf2 > a2) & (tf1 < a1)
    ent = np.where(at_open(lo), 1, np.where(at_open(so), -1, 0)); ent[:50] = 0
    ex = -ent
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_19906_DiffTFMA", "H1")


FUNCS = [X20194, X19968, X19046, X19095, X47664, X17510, X17423, X20815, X18333, X17136, X20679, X2415, X17116, X20149, X19906]
