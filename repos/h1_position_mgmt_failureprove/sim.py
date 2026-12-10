# -*- coding: utf-8 -*-
"""
第十三轮的模拟：打乱 K 线顺序、网格、马丁格尔、随机进场，以及移动止损、保本止损、分批止盈、浮盈加仓的出场。
规则见《事先登记_第十三轮.md》，这里只是照着实现。
"""
import zlib

import numpy as np
import pandas as pd

import pa_engine as G

P_ENTRY = 1.0 / 24.0          # 随机进场：每根 K 线进场的概率
MKT, LMT = G.MKT, G.LMT


def _key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def quarter_id(t):
    ts = pd.to_datetime(t, unit="ms")
    return (ts.year.values * 4 + (ts.month.values - 1) // 3).astype(np.int64)


# ---------------- 打乱 K 线顺序 ----------------

class Shuf(object):
    pass


def shuffled(S, k):
    """第 k 次打乱：每个日历季度一块，块里的 K 线随机重排，带着自己的四个比例重新连成价格。"""
    o, h, l, c = S.o, S.h, S.l, S.c
    n = S.n
    gap = np.ones(n)
    gap[1:] = o[1:] / c[:-1]
    hr, lr, cr = h / o, l / o, c / o
    q = quarter_id(S.t)
    cut = np.r_[0, np.flatnonzero(np.diff(q)) + 1, n]
    O, H, L, C = np.empty(n), np.empty(n), np.empty(n), np.empty(n)
    gl, hl, ll, cl = gap.tolist(), hr.tolist(), lr.tolist(), cr.tolist()
    for a, b in zip(cut[:-1], cut[1:]):
        rng = np.random.default_rng(_key("shuf", k, S.sym, int(S.t[0]), int(S.t[a])))
        p = (a + rng.permutation(b - a)).tolist()
        prev = float(c[a - 1]) if a > 0 else float(o[0])
        # 一根一根相乘（只用加减乘除），不同机器上算出来逐位相同
        for i, j in enumerate(p, a):
            Oi = prev * gl[j]
            O[i], H[i], L[i] = Oi, Oi * hl[j], Oi * ll[j]
            prev = Oi * cl[j]
            C[i] = prev
    X = Shuf()
    X.sym, X.t, X.inu, X.fh, X.n, X.id = S.sym, S.t, S.inu, S.fh, S.n, S.id
    X.o, X.h, X.l, X.c = O, H, L, C
    X.atr = G.wilder_atr(H, L, C)
    return X


def path(o, h, l, c):
    """一根 K 线里的走法：收盘不低于开盘按 开→低→高→收，否则按 开→高→低→收。"""
    return (o, l, h, c) if c >= o else (o, h, l, c)


# ---------------- 机器人共用：按季度开、每天记权益 ----------------

def bot_blocks(S):
    """币池里的每个季度（这一段数据里连续的那些根）。"""
    q = quarter_id(S.t)
    out = []
    i = 0
    n = S.n
    while i < n:
        if not S.inu[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and q[j + 1] == q[i] and S.inu[j + 1]:
            j += 1
        out.append((i, j + 1))
        i = j + 1
    return out


def daily_of(S, a, eq):
    """一个机器人每根收盘的权益 → 每天的盈亏（从 1 开始）。返回 [(日期毫秒, 盈亏)]。"""
    day = S.t[a:a + len(eq)] // G.DAY
    last = np.r_[np.flatnonzero(np.diff(day)), len(eq) - 1]
    e = np.asarray(eq)[last]
    pnl = np.diff(np.r_[1.0, e])
    return list(zip((day[last] * G.DAY).tolist(), pnl.tolist()))


# ---------------- E1 · 网格 ----------------

def grid_block(S, a, b, step=0.01, N=10, through=0.0, reset=False, cost_mult=1.0, fund=True, stats=None):
    o, h, l, c, fh = S.o, S.h, S.l, S.c, S.fh
    fl, fm = LMT * cost_mult, MKT * cost_mult
    cash, pos = 1.0, 0.0
    eq = []
    P0 = o[a]
    u = (1.0 / N) / P0
    g = 0
    lv = lambda k: P0 * (1.0 + step) ** k
    fills = 0
    outside = 0
    restart_at = -1
    for i in range(a, b):
        if reset and i == restart_at:
            # 出了区间：这一根开盘全部平仓，在新的价格重开
            cash += pos * o[i] - abs(pos) * o[i] * fm
            pos = 0.0
            P0 = o[i]
            u = (1.0 / N) / P0
            g = 0
        pts = path(o[i], h[i], l[i], c[i])
        for s in range(3):
            x0, x1 = pts[s], pts[s + 1]
            if x1 < x0:
                while g > -N:
                    L = lv(g - 1)
                    if x1 <= L * (1.0 - through):
                        cash -= u * L * (1.0 + fl)
                        pos += u
                        g -= 1
                        fills += 1
                    else:
                        break
            elif x1 > x0:
                while g < N:
                    L = lv(g + 1)
                    if x1 >= L * (1.0 + through):
                        cash += u * L * (1.0 - fl)
                        pos -= u
                        g += 1
                        fills += 1
                    else:
                        break
        if fund:
            cash -= pos * c[i] * fh[i]
        if c[i] > lv(N) or c[i] < lv(-N):
            outside += 1
            if reset and i + 1 < b:
                restart_at = i + 1
        if i == b - 1:
            cash += pos * c[i] - abs(pos) * c[i] * fm
            pos = 0.0
        eq.append(cash + pos * c[i])
    if stats is not None:
        stats.append(dict(sym=S.sym, a=int(S.t[a]), bars=b - a, fills=fills, outside=outside, pnl=eq[-1] - 1.0))
    return eq


# ---------------- E2 · 马丁格尔 ----------------

def dca_block(S, a, b, drop=0.02, mult=2.0, nso=5, tp=0.015, stop=None, late=False, cost_mult=1.0, fund=True, stats=None):
    o, h, l, c, fh = S.o, S.h, S.l, S.c, S.fh
    fl, fm = LMT * cost_mult, MKT * cost_mult
    b0 = 1.0 / sum(mult ** k for k in range(nso + 1))
    cash = 1.0
    qty = spent = 0.0
    k_used = 0
    last = tp_px = stop_px = None
    active = False
    start_next = True
    pend = False
    eq = []
    cyc = []
    for i in range(a, b):
        if start_next:
            P = o[i]
            qty = b0 / P
            spent = b0
            cash -= b0 * (1.0 + fm)
            last = P
            k_used = 0
            tp_px = P * (1.0 + tp)
            stop_px = None
            active, start_next, pend = True, False, False
        elif pend and active:
            # 压力测试：上一根收盘跌破补仓价，这一根开盘市价补
            P = o[i]
            amt = b0 * mult ** (k_used + 1)
            qty += amt / P
            spent += amt
            cash -= amt * (1.0 + fm)
            k_used += 1
            last = P
            tp_px = spent / qty * (1.0 + tp)
            stop_px = last * (1.0 - stop) if (stop is not None and k_used == nso) else None
            pend = False
        if active:
            pts = path(o[i], h[i], l[i], c[i])
            done = False
            for s in range(3):
                x0, x1 = pts[s], pts[s + 1]
                if x1 < x0:
                    while not late and k_used < nso and x1 <= last * (1.0 - drop):
                        P = last * (1.0 - drop)
                        amt = b0 * mult ** (k_used + 1)
                        qty += amt / P
                        spent += amt
                        cash -= amt * (1.0 + fl)
                        k_used += 1
                        last = P
                        tp_px = spent / qty * (1.0 + tp)
                        if stop is not None and k_used == nso:
                            stop_px = last * (1.0 - stop)
                    if stop_px is not None and x1 <= stop_px:
                        P = min(stop_px, x0)
                        cash += qty * P * (1.0 - fm)
                        cyc.append((k_used, P / (spent / qty) - 1.0, "stop"))
                        qty = spent = 0.0
                        active, done = False, True
                elif x1 > x0 and x1 >= tp_px:
                    P = max(tp_px, x0)
                    cash += qty * P * (1.0 - fl)
                    cyc.append((k_used, P / (spent / qty) - 1.0, "tp"))
                    qty = spent = 0.0
                    active, done = False, True
                if done:
                    break
            if done and i + 1 < b:
                start_next = True
            if active and late and k_used < nso and c[i] <= last * (1.0 - drop):
                pend = True
        if fund and qty:
            cash -= qty * c[i] * fh[i]
        if i == b - 1 and qty:
            cash += qty * c[i] * (1.0 - fm)
            cyc.append((k_used, c[i] / (spent / qty) - 1.0, "end"))
            qty = spent = 0.0
        eq.append(cash + qty * c[i])
    if stats is not None:
        stats.append(dict(sym=S.sym, a=int(S.t[a]), bars=b - a, cycles=cyc, pnl=eq[-1] - 1.0))
    return eq


def run_bots(series, fn, stats=None, **kw):
    """所有币池季度的机器人 → 每天的组合收益（当天开着的机器人的平均）。"""
    acc = {}
    for S in series:
        for a, b in bot_blocks(S):
            eq = fn(S, a, b, stats=stats, **kw)
            for d, p in daily_of(S, a, eq):
                s = acc.setdefault(d, [0.0, 0])
                s[0] += p
                s[1] += 1
    idx = pd.date_range(G.START, G.LAST_DAY, freq="D")
    ser = pd.Series({pd.Timestamp(d, unit="ms"): v[0] / v[1] for d, v in acc.items()}, dtype=float)
    return ser.reindex(idx, fill_value=0.0)


# ---------------- 随机进场 ----------------

def entries(S, seed):
    """每根在币池季度里的 K 线以 1/24 的概率进场，方向随机。用 (合约, 这一段的起点) 做种子，截短数据不影响前面的抽样。"""
    rng = np.random.default_rng(_key("entry", seed, S.sym, int(S.t[0])))
    u = rng.random((S.n, 2))
    e = np.flatnonzero((u[:, 0] < P_ENTRY) & S.inu)
    e = e[(e >= 1)]
    e = e[np.isfinite(S.atr[e - 1]) & (S.atr[e - 1] > 0)]
    d = np.where(u[e, 1] < 0.5, 1, -1)
    return e, d


# ---------------- 出场：每一笔单独算 ----------------
# 都返回 (各部分的列表 [(份额, 出场的那一根, 出场价, 类型)], 每根的持仓份额之和用来算资金费的区间)

def _fav(d, a, b):
    return max(a, b) if d > 0 else min(a, b)


def ex_trail(S, e, d, A, m=3.0, hold=480, chand=False, lag=False):
    o, h, l, c, atr = S.o, S.h, S.l, S.c, S.atr
    E = o[e]
    stop = E - d * m * A
    ext = E
    pend = None
    last = min(e + hold - 1, S.n - 1)
    for i in range(e, last + 1):
        if i > e and d * (o[i] - stop) <= 0:
            return [(1.0, i, o[i], "stop")]
        if (d > 0 and l[i] <= stop) or (d < 0 and h[i] >= stop):
            return [(1.0, i, stop, "stop")]
        ext = _fav(d, ext, h[i] if d > 0 else l[i])
        ref = ext if chand else c[i]
        cand = ref - d * m * atr[i]
        if lag:
            if pend is not None:
                stop = _fav(d, stop, pend)
            pend = cand
        else:
            stop = _fav(d, stop, cand)
    return [(1.0, last, c[last], "time" if last == e + hold - 1 else "end")]


def ex_be(S, e, d, A, trig=1.0, Rm=2.0, hold=48, off=0.0, lag=False):
    o, h, l, c = S.o, S.h, S.l, S.c
    E = o[e]
    stop, T = E - d * A, E + d * Rm * A
    moved = False
    when = None
    last = min(e + hold - 1, S.n - 1)
    for i in range(e, last + 1):
        if when is not None and i >= when:
            stop = E * (1.0 + d * off)
            when = None
        if i > e and d * (o[i] - stop) <= 0:
            return [(1.0, i, o[i], "stop")]
        if i > e and d * (o[i] - T) >= 0:
            return [(1.0, i, o[i], "target")]
        if (d > 0 and l[i] <= stop) or (d < 0 and h[i] >= stop):
            return [(1.0, i, stop, "stop")]
        if (d > 0 and h[i] >= T) or (d < 0 and l[i] <= T):
            return [(1.0, i, T, "target")]
        if not moved and d * (c[i] - E) >= trig * A:
            moved = True
            when = i + (2 if lag else 1)
    return [(1.0, last, c[last], "time" if last == e + hold - 1 else "end")]


def ex_partial(S, e, d, A, f1=0.5, r1=1.0, r2=2.0, hold=48, be=True, late=False):
    o, h, l, c = S.o, S.h, S.l, S.c
    E = o[e]
    stop, T1, T2 = E - d * A, E + d * r1 * A, E + d * r2 * A
    rem = 1.0
    first = f1 <= 0
    when = None
    pend = False
    parts = []
    last = min(e + hold - 1, S.n - 1)
    for i in range(e, last + 1):
        if when is not None and i >= when:
            stop = E
            when = None
        if pend:
            parts.append((f1, i, o[i], "part"))
            rem -= f1
            first, pend = True, False
            if be:
                when = i + 1
        if i > e and d * (o[i] - stop) <= 0:
            parts.append((rem, i, o[i], "stop"))
            return parts
        if i > e and not first and not late and d * (o[i] - T1) >= 0:
            parts.append((f1, i, o[i], "target1"))
            rem -= f1
            first = True
            if be:
                when = i + 1
        if i > e and d * (o[i] - T2) >= 0:
            parts.append((rem, i, o[i], "target"))
            return parts
        if (d > 0 and l[i] <= stop) or (d < 0 and h[i] >= stop):
            parts.append((rem, i, stop, "stop"))
            return parts
        if not first and not late and ((d > 0 and h[i] >= T1) or (d < 0 and l[i] <= T1)):
            parts.append((f1, i, T1, "target1"))
            rem -= f1
            first = True
            if be:
                when = i + 1
        if (d > 0 and h[i] >= T2) or (d < 0 and l[i] <= T2):
            parts.append((rem, i, T2, "target"))
            return parts
        if not first and late and d * (c[i] - T1) >= 0 and i < last:
            pend = True
    parts.append((rem, last, c[last], "time" if last == e + hold - 1 else "end"))
    return parts


def ex_pyr(S, e, d, A, step=1.0, nmax=4, sm=2.0, hold=96, move=True, late=False):
    """返回 (加仓列表 [(那一根, 价格)], 出场的那一根, 出场价, 类型)。"""
    o, h, l, c = S.o, S.h, S.l, S.c
    E = o[e]
    units = [(e, E)]
    stop = E - d * sm * A
    nxt = stop
    k = 1
    lvl = lambda j: E + d * j * step * A
    pend = False
    last = min(e + hold - 1, S.n - 1)
    for i in range(e, last + 1):
        stop = nxt
        if pend:
            units.append((i, o[i]))
            k += 1
            if move:
                nxt = _fav(d, nxt, o[i] - d * sm * A)
            pend = False
        if i > e and d * (o[i] - stop) <= 0:
            return units, i, o[i], "stop"
        if (d > 0 and l[i] <= stop) or (d < 0 and h[i] >= stop):
            return units, i, stop, "stop"
        if not late:
            while k < nmax and ((d > 0 and h[i] >= lvl(k)) or (d < 0 and l[i] <= lvl(k))):
                P = _fav(d, lvl(k), o[i]) if i > e else lvl(k)
                units.append((i, P))
                k += 1
                if move:
                    nxt = _fav(d, nxt, P - d * sm * A)
        elif k < nmax and d * (c[i] - lvl(k)) >= 0 and i < last:
            pend = True
    return units, last, c[last], "time" if last == e + hold - 1 else "end"


def book_parts(S, e, d, D, parts, cost_mult=1.0):
    """一笔（可以分几部分出场）的毛 R、净 R。成本和资金费按进场价折算。"""
    E = S.o[e]
    fm, fl = MKT * cost_mult, LMT * cost_mult
    gross = sum(f * d * (px - E) for f, x, px, typ in parts) / D
    fee = fm * E + sum(f * (fl if typ in ("target", "target1") else fm) * E for f, x, px, typ in parts)
    rem = np.zeros(max(x for f, x, px, typ in parts) - e + 1)
    for f, x, px, typ in parts:
        rem[: x - e + 1] += f
    fund = d * float(np.dot(rem, S.fh[e:e + len(rem)])) * E
    x_last = max(x for f, x, px, typ in parts)
    return gross, gross - (fee + fund) / D, x_last


def book_pyr(S, e, d, D, units, x, X, cost_mult=1.0):
    E = S.o[e]
    fm = MKT * cost_mult
    gross = sum(d * (X - P) for i, P in units) / D
    fee = sum(fm * E * 2 for i, P in units)
    fund = sum(d * float(S.fh[i:x + 1].sum()) * E for i, P in units)
    return gross, gross - (fee + fund) / D
