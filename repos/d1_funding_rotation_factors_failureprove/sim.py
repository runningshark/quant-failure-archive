# -*- coding: utf-8 -*-
"""
第十四轮的模拟：日线的事件类（负资金费做多、升水过高做空、BTC 强势之后换山寨）、1 小时的 BTC 领涨山寨补涨、
周度的低贝塔和偏度组合，以及随手进场、随手选币的对照。规则见《事先登记_第十四轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- 币在不在币池，看进场那天（日线：在它收盘时进场的那一天；1 小时：进场那一根）所在的季度；周度组合看调仓那天。
- 合约中途下架（只有 LUNA 在 2022-05-12 之后没有价格）或数据到头时，真实交易在最后一个有价格的收盘平仓
  （和第十轮到第十三轮“数据到头就在最后一根平仓”一样）；对照只抽拿满所需数据都在的时刻（登记的写法）。
- H4 的篮子：进场那天当季币池里 BTC 以外、当天有价格的币；对照用对照那一天的篮子。
- 只用加减乘除和开方，不用 log、exp、矩阵乘法，换一台电脑算出来的每一位都一样。
"""
import json
import os
import zlib

import numpy as np
import pandas as pd

import pa_engine as G

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FEE = 0.0010          # 每边成本（市价单）
K_CTRL = 20           # 每笔真实交易配几笔对照；周度组合配几个随机组合


def _key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def qkey(ts):
    return ts.to_period("Q").start_time.strftime("%Y-%m-%d")


# ---------------- 日线数据 ----------------

class Daily(object):
    pass


def load_daily(end=None):
    """日收盘价（永续、现货）、日资金费、每天的币池。end：只读到这一天（含）为止（自检未来函数用）。"""
    end = end or G.END_ENV
    P = pd.read_csv(os.path.join(DATA, "daily", "perp_close.csv.gz"), index_col=0, parse_dates=True)
    S = pd.read_csv(os.path.join(DATA, "daily", "spot_close.csv.gz"), index_col=0, parse_dates=True)
    F = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True)
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    U = json.load(open(os.path.join(DATA, "universe.json")))
    idx = pd.date_range("2019-09-01", "2026-10-31", freq="D")
    if end is not None:
        idx = idx[idx <= pd.Timestamp(end)]
    X = Daily()
    X.days = idx
    X.n = len(idx)
    X.syms = list(P.columns)
    X.col = {s: j for j, s in enumerate(X.syms)}
    X.P = P.reindex(idx)[X.syms].values.astype(float)
    X.S = S.reindex(idx)[X.syms].values.astype(float)
    X.F = F.reindex(idx).reindex(columns=X.syms).fillna(0.0).values.astype(float)
    X.mult = np.array([float(meta["mult"][s]) for s in X.syms])
    q = [qkey(d) for d in idx]
    X.member = [frozenset(U.get(k, ())) for k in q]
    X.ms = (idx.values.astype("datetime64[ms]").astype(np.int64))
    ok = np.isfinite(X.P)
    ar = np.where(ok, np.arange(X.n)[:, None], -1)
    X.lastv = np.maximum.accumulate(ar, axis=0)     # 到第 k 天为止最后一个有价格的日子
    return X


def in_u(X, s, i):
    return 0 <= i < X.n and s in X.member[i]


def basis(X):
    with np.errstate(invalid="ignore", divide="ignore"):
        return X.P / (X.S * X.mult[None, :]) - 1.0


def leg(X, j, e, h):
    """第 j 个合约从第 e 天收盘拿到第 e+h 天收盘（中途下架或数据到头就在最后一个有价格的收盘平仓）。
    返回 (价格涨跌, 资金费合计, 实际平仓的日子)；进场那天没有价格、或者进场之后再没有价格，返回 None。"""
    pe = X.P[e, j]
    if not np.isfinite(pe):
        return None
    x = int(X.lastv[min(e + h, X.n - 1), j])
    if x <= e:
        return None
    return X.P[x, j] / pe - 1.0, float(X.F[e + 1:x + 1, j].sum()), x


def leg_full(X, j, e, h):
    """对照用：要求第 e 天和第 e+h 天都有价格（拿满）。"""
    x = e + h
    if x >= X.n or not (np.isfinite(X.P[e, j]) and np.isfinite(X.P[x, j])):
        return None
    return X.P[x, j] / X.P[e, j] - 1.0, float(X.F[e + 1:x + 1, j].sum()), x


def trade_daily(X, s, d, e, h, cost_mult=1.0, full=False):
    r = (leg_full if full else leg)(X, X.col[s], e, h)
    if r is None:
        return None
    gross = d * r[0] - d * r[1]
    return gross, gross - 2 * FEE * cost_mult, r[2], r[1]


def basket_on(X, i):
    """第 i 天的山寨篮子：当季币池里 BTC 以外、当天有价格的币。"""
    return [s for s in sorted(X.member[i]) if s != "BTCUSDT" and np.isfinite(X.P[i, X.col[s]])]


def trade_basket(X, d, e, h, alts, cost_mult=1.0, full=False):
    """d = +1：做多篮子、做空 BTC；d = −1：反过来。各 1 份，篮子等额、拿着期间不换。"""
    f = leg_full if full else leg
    b = f(X, X.col["BTCUSDT"], e, h)
    if b is None or not alts:
        return None
    L = [f(X, X.col[s], e, h) for s in alts]
    if full and any(v is None for v in L):
        return None
    L = [v for v in L if v is not None]
    if not L:
        return None
    ra = float(np.mean([v[0] for v in L]))
    fa = float(np.mean([v[1] for v in L]))
    gross = d * (ra - b[0]) - d * (fa - b[1])
    return gross, gross - 4 * FEE * cost_mult, min(e + h, X.n - 1), fa - b[1]


def run_events_daily(X, kind, cost_mult=1.0, late=0, thr=None, hold=None, win=30, **_):
    """H1（kind='fund'）、H2（'basis'）、H4（'rot'）。每笔一行。"""
    rows = []
    n = X.n
    if kind in ("fund", "basis"):
        thr = (-0.0003 if kind == "fund" else 0.0015) if thr is None else thr
        h = 3 if hold is None else hold
        d = 1 if kind == "fund" else -1
        sig = X.F if kind == "fund" else basis(X)
        for s in X.syms:
            j = X.col[s]
            v = sig[:, j]
            with np.errstate(invalid="ignore"):
                if kind == "fund":
                    hit = (v < 0) if thr == 0 else (v <= thr)
                    hit &= np.isfinite(X.P[:, j])
                else:
                    hit = (v >= thr) & (v <= 0.05)
            busy = -1
            for t in np.flatnonzero(hit):
                e = int(t) + late
                if e <= busy or not in_u(X, s, e):
                    continue
                r = trade_daily(X, s, d, e, h, cost_mult)
                if r is None:
                    continue
                rows.append((s, d, int(t), e, r[2], r[0], r[1], r[3], int(r[2] < e + h)))
                busy = r[2]
    else:
        thr = 0.15 if thr is None else thr
        h = 7 if hold is None else hold
        jb = X.col["BTCUSDT"]
        busy = -1
        for t in range(win, n):
            if "BTCUSDT" not in X.member[t]:
                continue
            alts = basket_on(X, t)
            b0, b1 = X.P[t - win, jb], X.P[t, jb]
            ra = [X.P[t, X.col[s]] / X.P[t - win, X.col[s]] - 1.0 for s in alts if np.isfinite(X.P[t - win, X.col[s]])]
            if not ra or not (np.isfinite(b0) and np.isfinite(b1)):
                continue
            spread = float(np.mean(ra)) - (b1 / b0 - 1.0)
            d = 1 if spread <= -thr else (-1 if spread >= thr else 0)
            if d == 0:
                continue
            e = t + late
            if e <= busy or e >= n or "BTCUSDT" not in X.member[e]:
                continue
            r = trade_basket(X, d, e, h, basket_on(X, e), cost_mult)
            if r is None:
                continue
            rows.append(("BASKET", d, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + h)))
            busy = r[2]
    tr = pd.DataFrame(rows, columns=["sym", "d", "sig", "e", "x", "R_gross", "R_net", "fund", "early"])
    tr["t_e"] = X.ms[tr.e.values] if len(tr) else []
    tr["t_x"] = X.ms[tr.x.values] if len(tr) else []
    tr["hold"] = (hold if hold is not None else (7 if kind == "rot" else 3))
    return tr


def controls_daily(X, tr, kind, seed, debug=None):
    """每笔真实交易配 20 笔随手进场：同一个币（H4 是同一种组合）、同一个方向、同样拿多久；
    进场日从真实进场前后 30 天（H4 是 90 天）里抽，去掉前后 3 天（H4 是 7 天）；只抽在币池里、拿满所需数据都在的日子。"""
    W, gap = (90, 7) if kind == "rot" else (30, 3)
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    for k, (s, d, e, h) in enumerate(zip(tr.sym, tr.d, tr.e, tr.hold)):
        rng = np.random.default_rng(_key("ctrl", seed, s, int(X.ms[e]), int(d), int(h)))
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= X.n:
                continue
            if kind == "rot":
                if "BTCUSDT" not in X.member[u]:
                    continue
                r = trade_basket(X, d, u, h, basket_on(X, u), full=True)
            else:
                if not in_u(X, s, u):
                    continue
                r = trade_daily(X, s, d, u, h, full=True)
            if r is not None:
                pool.append(u)
                val.append(r[0])
        if not pool:
            continue
        pick = np.sort(rng.choice(len(pool), size=min(K_CTRL, len(pool)), replace=False))
        g = [val[i] for i in pick]
        out[k], cnt[k] = float(np.mean(g)), len(g)
        if debug is not None:
            debug.append(dict(k=k, u=[pool[i] for i in pick], g=g))
    return out, cnt


# ---------------- 1 小时：BTC 领涨、山寨补涨 ----------------

def btc_close(series):
    t, c = [], []
    for S in series:
        if S.sym == "BTCUSDT":
            t.append(S.t)
            c.append(S.c)
    t, c = np.concatenate(t), np.concatenate(c)
    o = np.argsort(t, kind="stable")
    return t[o], c[o]


def at(tt, cc, q):
    """时间 q（毫秒）那一根的收盘价；没有这一根就是 NaN。"""
    i = np.searchsorted(tt, q)
    i2 = np.minimum(i, len(tt) - 1)
    return np.where(tt[i2] == q, cc[i2], np.nan)


def leadlag_signals(series, th=0.03, lag=0.03, B=None):
    """每个山寨每一根收盘时的信号：+1 做多（补涨）、−1 做空（补跌）、0 没有。"""
    bt, bc = B if B is not None else btc_close(series)
    out = {}
    for S in series:
        if S.sym == "BTCUSDT":
            continue
        q0 = S.t - G.DAY
        b1, b0 = at(bt, bc, S.t), at(bt, bc, q0)
        a0 = at(S.t, S.c, q0)
        with np.errstate(invalid="ignore"):
            rb = b1 / b0 - 1.0
            ra = S.c / a0 - 1.0
            sig = np.where((rb >= th) & (ra <= rb - lag), 1, np.where((rb <= -th) & (ra >= rb + lag), -1, 0))
        out[S.id] = sig.astype(np.int8)
    return out


def trade_hour(S, d, e, h, cost_mult=1.0, full=False):
    """第 e 根开盘进场，第 e+h−1 根收盘平仓（数据到头就在最后一根平仓；对照要求拿满）。"""
    x = e + h - 1
    if x >= S.n:
        if full:
            return None
        x = S.n - 1
    fund = float(S.fh[e:x + 1].sum())
    gross = d * (S.c[x] / S.o[e] - 1.0) - d * fund
    return gross, gross - 2 * FEE * cost_mult, x, fund


def run_leadlag(series, th=0.03, lag=0.03, hold=24, late=0, cost_mult=1.0, B=None, **_):
    sigs = leadlag_signals(series, th, lag, B)
    rows = []
    for S in series:
        if S.sym == "BTCUSDT":
            continue
        sig = sigs[S.id]
        busy = -1
        for t in np.flatnonzero(sig):
            e = int(t) + 1 + late
            if e >= S.n or e <= busy or not S.inu[e]:
                continue
            d = int(sig[t])
            r = trade_hour(S, d, e, hold, cost_mult)
            rows.append((S.sym, S.id, d, int(t), e, r[2], r[0], r[1], r[3], int(r[2] < e + hold - 1), int(S.t[e]), int(S.t[r[2]])))
            busy = r[2]
    tr = pd.DataFrame(rows, columns=["sym", "sid", "d", "sig", "e", "x", "R_gross", "R_net", "fund", "early", "t_e", "t_x"])
    tr["hold"] = hold
    return tr


def controls_hour(series, tr, seed, debug=None):
    """每笔配 20 笔：同一个币、同一个方向、同样拿 24 根，进场那一根从前后 30 天里抽，去掉前后 48 根；只抽在币池里、拿满的。"""
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    W = 30 * G.DAY
    for k, (sid, d, e, h) in enumerate(zip(tr.sid, tr.d, tr.e, tr.hold)):
        S = series[sid]
        rng = np.random.default_rng(_key("ctrlh", seed, S.sym, int(S.t[e]), int(d), int(h)))
        lo = np.searchsorted(S.t, S.t[e] - W, "left")
        hi = np.searchsorted(S.t, S.t[e] + W, "right")
        u = np.arange(lo, hi)
        u = u[(np.abs(u - e) > 48) & (u + h - 1 < S.n)]
        u = u[S.inu[u]]
        if len(u) == 0:
            continue
        pick = u[np.sort(rng.choice(len(u), size=min(K_CTRL, len(u)), replace=False))]
        g = [trade_hour(S, d, int(v), h, full=True)[0] for v in pick]
        out[k], cnt[k] = float(np.mean(g)), len(g)
        if debug is not None:
            debug.append(dict(k=k, u=pick.tolist(), g=g))
    return out, cnt


# ---------------- 周度组合：低贝塔、偏度 ----------------

def daily_returns(X):
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.full_like(X.P, np.nan)
        R[1:] = X.P[1:] / X.P[:-1] - 1.0
    return R


def beta_of(x, m):
    xm = x - x.mean()
    mm = m - m.mean()
    v = float(np.sum(mm * mm))
    return float(np.sum(xm * mm)) / v if v > 0 else float("nan")


def skew_of(x):
    dx = x - x.mean()
    m2 = float(np.mean(dx * dx))
    if m2 <= 0:
        return float("nan")
    return float(np.mean(dx * dx * dx)) / (m2 * np.sqrt(m2))


def scores(X, R, i, kind, look=None, bench="ew", score="skew"):
    """第 i 天（周日）收盘时，当季币池里每个币的分数：贝塔（H5）或偏度、MAX（H6）。"""
    if kind == "beta":
        look = 60 if look is None else look
        need = 40 if look == 60 else int(round(look * 2 / 3))
    else:
        look = 30 if look is None else look
        need = 20 if look == 30 else int(round(look * 2 / 3))
    a = i - look + 1
    if a < 1:
        return {}
    uni = [s for s in sorted(X.member[i]) if np.isfinite(X.P[i, X.col[s]])]
    if not uni:
        return {}
    W = R[a:i + 1][:, [X.col[s] for s in uni]]
    sc = {}
    if kind == "beta":
        if bench == "btc":
            m = R[a:i + 1, X.col["BTCUSDT"]]
        else:
            ok = np.isfinite(W)
            cnt = ok.sum(axis=1)
            tot = np.where(ok, W, 0.0).sum(axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                m = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
        for c, s in enumerate(uni):
            x = W[:, c]
            ok = np.isfinite(x) & np.isfinite(m)
            if ok.sum() < need:
                continue
            b = beta_of(x[ok], m[ok])
            if np.isfinite(b):
                sc[s] = b
    else:
        for c, s in enumerate(uni):
            x = W[:, c]
            x = x[np.isfinite(x)]
            if len(x) < need:
                continue
            v = float(x.max()) if score == "max" else skew_of(x)
            if np.isfinite(v):
                sc[s] = v
    return sc


def weights(lo, hi, sc, kind, bab=True):
    """总仓位 1。H5：按贝塔加权（事前贝塔为 0），两边平均贝塔有一个不到 0.2 就改成多空等额；H6：多空等额。"""
    n = len(lo)
    if kind == "beta" and bab:
        bl = float(np.mean([sc[s] for s in lo]))
        bh = float(np.mean([sc[s] for s in hi]))
        if bl >= 0.2 and bh >= 0.2:
            raw = {s: 1.0 / (n * bl) for s in lo}
            raw.update({s: -1.0 / (n * bh) for s in hi})
            g = sum(abs(v) for v in raw.values())
            return {s: v / g for s, v in raw.items()}
    w = {s: 0.5 / n for s in lo}
    w.update({s: -0.5 / n for s in hi})
    return w


def score_table(X, kind, look=None, bench="ew", score="skew"):
    """每个周日的分数，算一次存在 X 上（随机对照和真实组合共用）。"""
    if not hasattr(X, "_sc"):
        X._sc = {}
    key = (kind, look, bench, score)
    if key not in X._sc:
        R = daily_returns(X)
        X._sc[key] = {i: scores(X, R, i, kind, look, bench, score) for i in range(X.n) if X.days[i].weekday() == 6}
    return X._sc[key]


def run_portfolio(X, kind, cost_mult=1.0, late=0, look=None, nside=3, bench="ew", score="skew", bab=True, every=1, rand=None, **_):
    """每天的组合收益：扣成本和资金费的 net，扣手续费前（含资金费）的 gross，以及平均每次调仓的换手。
    rand 是一个整数时，每周从同样的币里随机选多空（对照）。"""
    R = daily_returns(X)
    tab = score_table(X, kind, look, bench, score)
    sun = sorted(tab)[::every]
    reb = {}
    for i in sun:
        sc = tab[i]
        if len(sc) < 2 * nside:
            tgt = {}
        else:
            if rand is None:
                order = sorted(sc, key=lambda s: (sc[s], s))
                lo, hi = order[:nside], order[-nside:]
            else:
                pool = sorted(sc)
                rng = np.random.default_rng(_key("rand", rand, kind, int(X.ms[i])))
                ch = rng.permutation(len(pool))[:2 * nside]
                lo, hi = [pool[c] for c in ch[:nside]], [pool[c] for c in ch[nside:]]
            tgt = weights(lo, hi, sc, kind, bab)
        if i + late < X.n:
            reb[i + late] = tgt
    v = {}
    n = X.n
    net = np.zeros(n)
    gross = np.zeros(n)
    fund = np.zeros(n)
    turn = []
    for j in range(1, n):
        pnl = 0.0
        fu = 0.0
        for s in sorted(v):
            c = X.col[s]
            r = R[j, c]
            r = 0.0 if not np.isfinite(r) else r
            pnl += v[s] * r
            fu += v[s] * X.F[j, c]
            v[s] = v[s] * (1.0 + r)
        gross[j] = pnl - fu
        net[j] = pnl - fu
        fund[j] = fu
        if j in reb:
            tgt = reb[j]
            tv = sum(abs(tgt.get(s, 0.0) - v.get(s, 0.0)) for s in sorted(set(tgt) | set(v)))
            net[j] -= tv * FEE * cost_mult
            if (tgt or v) and G.START <= X.days[j] <= G.LAST_DAY:
                turn.append(tv)
            v = dict(tgt)
    keep = (X.days >= G.START) & (X.days <= G.LAST_DAY)
    idx = X.days[keep]
    return pd.Series(net[keep], index=idx), pd.Series(gross[keep], index=idx), dict(turnover=float(np.mean(turn)) if turn else 0.0,
                                                                                    fund_per_year=float(fund[keep].mean() * 365), rebalances=len(turn))
