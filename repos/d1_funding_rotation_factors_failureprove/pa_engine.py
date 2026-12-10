# -*- coding: utf-8 -*-
"""
第十轮到第十四轮共用的回测引擎（1 小时 K 线）：读数据、ATR、前高前低、4 小时结构方向、止损止盈怎么成交、随机进场对照、统计。
第十四轮只用到其中读 1 小时数据和统计（Newey-West t、按日加总）的部分。
规则和通过标准见各轮的《事先登记》，这里只是照着实现。
"""
import json
import math
import os

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
H1 = 3600 * 1000                         # 一小时（毫秒）
DAY = 24 * H1
START = pd.Timestamp("2020-04-01")       # 第一个季度
LAST_DAY = pd.Timestamp("2026-10-31")    # 最后一天
SPLIT = pd.Timestamp("2024-01-01")       # 之前是训练段，之后是验证段（按进场时间）
MKT, LMT = 0.0010, 0.0002                # 每边成本：市价单、限价单
HOLD = 48                                # 最长持有几根（含进场那一根）
K_CTRL = 20                              # 每笔真实交易配几笔随机对照
WIN_DAYS = 30                            # 对照从真实进场前后多少天里抽
GAP_BARS = 48                            # 去掉真实进场前后各多少根
END_ENV = os.environ.get("R10_END")      # 自检未来函数时用：只读到这一天（含）为止


class Series(object):
    """一个合约的一段连续数据（中间没有超过 24 小时的断档）。"""
    pass


# ---------------- 数据 ----------------

def wilder_atr(h, l, c, n=14):
    tr = np.empty(len(h))
    tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    atr = np.full(len(h), np.nan)
    if len(h) >= n:
        a = float(tr[:n].mean())
        atr[n - 1] = a
        for i in range(n, len(h)):
            a = (a * (n - 1) + tr[i]) / n
            atr[i] = a
    return atr


def swings(h, l, k):
    """摆动高点：高于左边 k 根、不低于右边 k 根；摆动低点对称。第 j 根要到第 j+k 根收盘才确认。"""
    n = len(h)
    sh, sl = np.zeros(n, bool), np.zeros(n, bool)
    if n < 2 * k + 1:
        return sh, sl
    mx = sliding_window_view(h, k).max(1)            # mx[i] = h[i..i+k-1] 的最大值
    mn = sliding_window_view(l, k).min(1)
    j = np.arange(k, n - k)
    sh[j] = (h[j] > mx[j - k]) & (h[j] >= mx[j + 1])
    sl[j] = (l[j] < mn[j - k]) & (l[j] <= mn[j + 1])
    return sh, sl


def bias_4h(S, k=3):
    """4 小时结构方向：收盘越过最近一个已确认的 4 小时摆动高点 → 看多（+1）；跌破摆动低点 → 看空（−1）。
    返回每根 1 小时 K 线收盘时能用的方向（只用已经收完的 4 小时 K 线）。"""
    blk = S.t // (4 * H1)
    chg = np.r_[True, blk[1:] != blk[:-1]]
    gi = np.cumsum(chg) - 1
    nb = int(gi[-1]) + 1
    H4 = np.full(nb, -np.inf)
    L4 = np.full(nb, np.inf)
    np.maximum.at(H4, gi, S.h)
    np.minimum.at(L4, gi, S.l)
    first = np.flatnonzero(chg)
    last = np.r_[first[1:] - 1, len(S.t) - 1]
    C4 = S.c[last]
    end4 = (blk[last] + 1) * 4 * H1
    sh, sl = swings(H4, L4, k)
    out = np.zeros(nb, np.int8)
    state, lh, ll = 0, None, None
    for b in range(nb):
        up = lh is not None and C4[b] > lh
        dn = ll is not None and C4[b] < ll
        if up and not dn:
            state = 1
        elif dn and not up:
            state = -1
        out[b] = state
        j = b - k
        if j >= 0:
            if sh[j]:
                lh = H4[j]
            if sl[j]:
                ll = L4[j]
    pos = np.searchsorted(end4, S.t + H1, side="right") - 1
    return np.where(pos >= 0, out[np.maximum(pos, 0)], 0).astype(np.int8)


def load(end=None):
    """返回 Series 的列表（每个合约按断档切成几段）。end：只读到这一天（含）为止。"""
    end = end or END_ENV
    U = json.load(open(os.path.join(DATA, "universe.json")))
    F = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True)
    out = []
    for f in sorted(os.listdir(os.path.join(DATA, "h1"))):
        sym = f.split(".")[0]
        d = pd.read_csv(os.path.join(DATA, "h1", f))
        if end is not None:
            d = d[d.t < (pd.Timestamp(end) + pd.Timedelta(days=1)).value // 10 ** 6]
        if len(d) == 0:
            continue
        t = d.t.values.astype(np.int64)
        ts = pd.to_datetime(t, unit="ms")
        qkey = ts.to_period("Q").start_time.strftime("%Y-%m-%d")
        member = {q: (sym in U.get(q, ())) for q in set(qkey)}
        inu = np.array([member[q] for q in qkey], dtype=bool)
        fd = F[sym].reindex(ts.normalize()).fillna(0.0).values / 24.0 if sym in F else np.zeros(len(t))
        br = np.flatnonzero(np.diff(t) > DAY) + 1
        for a, b in zip(np.r_[0, br], np.r_[br, len(t)]):
            S = Series()
            S.sym, S.t = sym, t[a:b]
            S.o, S.h, S.l, S.c, S.qv = (d[x].values[a:b].astype(float) for x in ("o", "h", "l", "c", "qv"))
            S.inu, S.fh = inu[a:b], fd[a:b]
            S.atr = wilder_atr(S.h, S.l, S.c)
            S.bias = bias_4h(S)
            S.n = b - a
            out.append(S)
    for i, S in enumerate(out):
        S.id = i
    return out


# ---------------- 一笔交易怎么走 ----------------

def run_trade(S, e, d, F, Sp, Tp, lmt, hold=HOLD, optimistic=False):
    """从第 e 根进场（成交价 F），止损 Sp、止盈 Tp。返回 (平仓那一根, 平仓价, 方式)。
    每根先看开盘是否越过止损/止盈，再看止损，最后看止盈（optimistic 时止盈在前）；限价单成交那一根不看止盈。"""
    last = min(e + hold - 1, S.n - 1)
    for i in range(e, last + 1):
        if d > 0:
            O, Hh, Ll, stp, tgt, f = S.o[i], S.h[i], S.l[i], Sp, Tp, F
        else:
            O, Hh, Ll, stp, tgt, f = -S.o[i], -S.l[i], -S.h[i], -Sp, -Tp, -F
        first = i == e
        if not first and O <= stp:
            return i, d * O, "stop"
        if not first and O >= tgt:
            return i, d * O, "target"
        t_ok = optimistic or not (first and lmt)
        stop_px = min(f, stp) if first else stp
        if optimistic and t_ok and Hh >= tgt:
            return i, d * tgt, "target"
        if Ll <= stp:
            return i, d * stop_px, "stop"
        if t_ok and Hh >= tgt:
            return i, d * tgt, "target"
    return last, S.c[last], ("time" if last == e + hold - 1 else "end")


def run_vec(S, e, d, F, Sp, Tp, lmt, hold=HOLD, optimistic=False):
    """run_trade 的向量版（一次算很多笔，用于随机对照）。返回 (平仓那一根, 平仓价, 方式代码 0 止损 1 止盈 2 到时 3 数据结束)。"""
    e = np.asarray(e, np.int64)
    m = len(e)
    if m == 0:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0, np.int8)
    J = np.arange(hold)
    idx = e[:, None] + J[None, :]
    valid = idx < S.n
    ic = np.minimum(idx, S.n - 1)
    sg = np.asarray(d, float)[:, None]
    O = sg * S.o[ic]
    Hs = np.where(sg > 0, S.h[ic], -S.l[ic])
    Ls = np.where(sg > 0, S.l[ic], -S.h[ic])
    stp = (np.asarray(d) * np.asarray(Sp))[:, None]
    tgt = (np.asarray(d) * np.asarray(Tp))[:, None]
    fs = np.asarray(d) * np.asarray(F)
    first = (J == 0)[None, :]
    lm = np.asarray(lmt, bool)[:, None]
    so = ~first & (O <= stp)
    to = ~first & (O >= tgt)
    si = Ls <= stp
    ti = (Hs >= tgt) & (optimistic | ~(first & lm))
    hit = (so | to | si | ti) & valid
    anyh = hit.any(1)
    j = np.where(anyh, hit.argmax(1), 0)
    r = np.arange(m)
    so_, to_, si_, ti_, O_ = so[r, j], to[r, j], si[r, j], ti[r, j], O[r, j]
    stp1 = stp[:, 0]
    stop_px = np.where(j == 0, np.minimum(fs, stp1), stp1)
    tgt1 = tgt[:, 0]
    px = np.empty(m)
    code = np.empty(m, np.int8)
    if optimistic:
        order = [(so_, O_, 0), (to_, O_, 1), (ti_, tgt1, 1), (si_, stop_px, 0)]
    else:
        order = [(so_, O_, 0), (to_, O_, 1), (si_, stop_px, 0), (ti_, tgt1, 1)]
    done = np.zeros(m, bool)
    for cond, val, cd in order:
        sel = cond & ~done & anyh
        px[sel], code[sel] = val[sel], cd
        done |= sel
    lastj = valid.sum(1) - 1
    nh = ~anyh
    j = np.where(nh, lastj, j)
    px_nh = sg[:, 0] * S.c[e + lastj]
    px[nh] = px_nh[nh]
    code[nh] = np.where(lastj[nh] == hold - 1, 2, 3)
    return e + j, np.asarray(d) * px, code


CODE = {0: "stop", 1: "target", 2: "time", 3: "end"}


def book(S, sig_t, e, d, F, E, Sp, Tp, D, lmt, x, px, typ, cost_mult=1.0):
    """记一笔交易：毛 R、净 R（扣成本和资金费）、对照要用的参数。"""
    c_in = (LMT if lmt else MKT) * cost_mult
    c_out = (LMT if typ == "target" else MKT) * cost_mult
    gross = d * (px / F - 1.0)
    fund = d * float(S.fh[e:x + 1].sum())
    net = gross - c_in - c_out - fund
    A = S.atr[e - 1]
    return dict(sym=S.sym, sid=S.id, sig=int(sig_t), e=int(e), x=int(x), d=int(d), F=F, E=E, S=Sp, T=Tp, D=D, lmt=bool(lmt),
                px=px, exit=typ, R_gross=gross * F / D, R_net=net * F / D, R_cost=(c_in + c_out) * F / D, R_fund=fund * F / D,
                t_e=int(S.t[e]), t_x=int(S.t[x]), bias=int(S.bias[e - 1]),
                s_atr=D / A, g_atr=(d * (S.c[e - 1] - E) / A) if lmt else float("nan"))


# ---------------- 随机进场对照 ----------------

def controls(series, tr, K=K_CTRL, seed=0, match_bias=False, Rm=2.0, optimistic=False, debug=None):
    """每笔真实交易配 K 笔对照：同一合约、同一方向、前后 30 天内（去掉前后 48 根）随机一根进场，进场方式和止损倍数相同。
    返回每笔真实交易的对照平均毛 R（没有可抽的记 NaN）和实际抽到的笔数。debug 是一个列表时，把每笔对照的细节放进去（自检用）。"""
    rng = np.random.default_rng(seed)
    mean = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), np.int64)
    if len(tr) == 0:
        return mean, cnt
    for sid, grp in tr.groupby("sid", sort=True):
        S = series[sid]
        E_, D_, P_, d_, l_, own = [], [], [], [], [], []
        for k, row in zip(grp.index, grp.itertuples()):
            e, d = row.e, row.d
            lo = np.searchsorted(S.t, S.t[e] - WIN_DAYS * DAY, "left")
            hi = np.searchsorted(S.t, S.t[e] + WIN_DAYS * DAY, "right")
            u = np.arange(max(lo, 1), hi)
            u = u[(np.abs(u - e) > GAP_BARS)]
            u = u[np.isfinite(S.atr[u - 1]) & (S.atr[u - 1] > 0)]
            if match_bias:
                u = u[S.bias[u - 1] == row.bias]
            A = S.atr[u - 1]
            if row.lmt:
                Eu = S.c[u - 1] - d * row.g_atr * A
                ok = (S.l[u] <= Eu) if d > 0 else (S.h[u] >= Eu)
                u, A, Eu = u[ok], A[ok], Eu[ok]
            if len(u) == 0:
                continue
            pick = np.sort(rng.choice(len(u), size=min(K, len(u)), replace=False))
            u, A = u[pick], A[pick]
            D = row.s_atr * A
            if row.lmt:
                Eu = Eu[pick]
                Fu = np.minimum(S.o[u], Eu) if d > 0 else np.maximum(S.o[u], Eu)
                ref = Eu
            else:
                Fu = S.o[u]
                ref = Fu
            E_.append(u)
            D_.append(D)
            P_.append(np.c_[Fu, ref - d * D, ref + d * Rm * D])
            d_.append(np.full(len(u), d))
            l_.append(np.full(len(u), row.lmt))
            own.append(np.full(len(u), k))
        if not E_:
            continue
        u, D, P, d, lm, own = (np.concatenate(z) for z in (E_, D_, P_, d_, l_, own))
        x, px, code = run_vec(S, u, d, P[:, 0], P[:, 1], P[:, 2], lm, optimistic=optimistic)
        Rg = d * (px - P[:, 0]) / D
        if debug is not None:
            debug.append(dict(sid=sid, own=own, u=u, d=d, F=P[:, 0], S=P[:, 1], T=P[:, 2], D=D, lmt=lm, x=x, px=px, code=code, Rg=Rg))
        s = pd.Series(Rg).groupby(own).agg(["mean", "size"])
        pos = tr.index.get_indexer(s.index)
        mean[pos], cnt[pos] = s["mean"].values, s["size"].values
    return mean, cnt


# ---------------- 统计 ----------------

def nw_t(x, lags=10):
    """均值的 t 值，标准误用 Newey-West 修正自相关（和前几轮同一份代码）。"""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 30 or x.std() == 0:
        return float("nan")
    m = x.mean()
    e = x - m
    s = (e @ e) / n
    for k in range(1, lags + 1):
        s += 2.0 * (1.0 - k / (lags + 1.0)) * (e[k:] @ e[:-k]) / n
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def daily(values, times_ms, lo=START, hi=LAST_DAY):
    """按日期加总（UTC），没有交易的日子记 0。"""
    idx = pd.date_range(lo, hi, freq="D")
    if len(values) == 0:
        return pd.Series(0.0, index=idx)
    s = pd.Series(np.asarray(values, float), index=pd.to_datetime(np.asarray(times_ms), unit="ms").normalize())
    return s.groupby(level=0).sum().reindex(idx, fill_value=0.0)


def series_stats(x):
    """每天一个数（R）的序列：年均、t、夏普、最大回撤（R）。"""
    x = pd.Series(x, dtype=float)
    cum = x.cumsum()
    sd = x.std()
    return dict(days=int(len(x)), per_year=float(x.mean() * 365), t=nw_t(x.values), sharpe=float(x.mean() / sd * math.sqrt(365)) if sd > 0 else float("nan"),
                mdd=float((cum - cum.cummax()).min()), total=float(x.sum()))
