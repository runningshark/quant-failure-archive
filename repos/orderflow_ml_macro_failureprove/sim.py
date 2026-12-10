# -*- coding: utf-8 -*-
"""
第十五轮的模拟：订单流（OF1–OF3）、机器学习选币（ML1 岭回归、ML2 梯度提升树）、隐含波动率（V1、V2）、
宏观（M1 实际利率、M2 美元、M3 FOMC 公布前）、恐惧贪婪指数（S1）、BTC 市占率（D1），以及随手进场、随手选币、平移检验。
规则见《事先登记_第十五轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- 币在不在币池，看进场那天（日线：在它收盘时进场的那一天；周度组合：调仓那天）所在的季度。
- 合约中途下架或数据到头时，真实交易在最后一个有价格的收盘平仓；对照只抽拿满所需数据都在的时刻（和第十四轮相同）。
- 窗口里的和、平均、标准差用 math.fsum（结果是精确舍入的，和求和顺序、机器都无关）；只用加减乘除和开方。
"""
import datetime
import json
import math
import os
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FEE = 0.0010                              # 每边成本（市价单）；择时规则每次进出
K_CTRL = 20                               # 每笔真实交易配几笔对照；周度组合配几个随机组合
H1 = 3600 * 1000
DAY = 24 * H1
START = pd.Timestamp("2020-04-01")        # 币池的第一个季度
LAST_DAY = pd.Timestamp("2026-10-31")
SPLIT = pd.Timestamp("2024-01-01")
SPLIT_V = pd.Timestamp("2025-01-01")      # V1、V2 的分界
BVOL_START = pd.Timestamp("2023-06-20")
CM_LAST = pd.Timestamp("2026-05-23")      # Coin Metrics 数据的最后一天
END_ENV = os.environ.get("R10_END")       # 自检未来函数时用：只读到这一天（含）为止
FSUM = math.fsum


def _key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def qkey(ts):
    return ts.to_period("Q").start_time.strftime("%Y-%m-%d")


def _end(end):
    e = end or END_ENV
    return None if e is None else pd.Timestamp(e)


# ---------------- 统计（和前几轮同一份代码） ----------------

def nw_t(x, lags=10):
    """均值的 t 值，标准误用 Newey-West 修正自相关。"""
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
    x = pd.Series(x, dtype=float)
    cum = x.cumsum()
    sd = x.std()
    return dict(days=int(len(x)), per_year=float(x.mean() * 365), t=nw_t(x.values), sharpe=float(x.mean() / sd * math.sqrt(365)) if sd > 0 else float("nan"),
                mdd=float((cum - cum.cummax()).min()), total=float(x.sum()))


def mean_sd(w):
    """平均值和标准差（除以 n−1）；w 是有限值的列表。"""
    n = len(w)
    m = FSUM(w) / n
    v = FSUM([(a - m) * (a - m) for a in w]) / (n - 1)
    return m, math.sqrt(v)


def finite(a):
    return [float(v) for v in a if v == v and v not in (float("inf"), float("-inf"))]


def pct_linear(w, q):
    """第 q 百分位（q 是整数，线性插值，和 numpy 默认的相同）。"""
    a = sorted(w)
    n = len(a)
    pos = (n - 1) * q / 100
    i = int(pos)
    f = pos - i
    return a[i] if i + 1 >= n else a[i] + (a[i + 1] - a[i]) * f


def median(w):
    a = sorted(w)
    n = len(a)
    return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2


# ---------------- 日线数据（48 个合约） ----------------

class Daily(object):
    pass


def load_daily(end=None):
    """日收盘价（永续、现货）、日资金费、成交额、成交笔数、主动买入成交额、每天的币池。end：只读到这一天（含）为止。"""
    end = _end(end)
    P = pd.read_csv(os.path.join(DATA, "daily", "perp_close.csv.gz"), index_col=0, parse_dates=True)
    S = pd.read_csv(os.path.join(DATA, "daily", "spot_close.csv.gz"), index_col=0, parse_dates=True)
    F = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True)
    fl = pd.read_csv(os.path.join(DATA, "daily", "perp_flow.csv.gz"), parse_dates=["date"])
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    U = json.load(open(os.path.join(DATA, "universe.json")))
    idx = pd.date_range("2019-09-01", "2026-10-31", freq="D")
    if end is not None:
        idx = idx[idx <= end]
    X = Daily()
    X.days = idx
    X.n = len(idx)
    X.syms = list(P.columns)
    X.col = {s: j for j, s in enumerate(X.syms)}
    X.P = P.reindex(idx)[X.syms].values.astype(float)
    X.S = S.reindex(idx)[X.syms].values.astype(float)
    X.F = F.reindex(idx).reindex(columns=X.syms).fillna(0.0).values.astype(float)
    for name, c in (("QV", "qv"), ("NT", "n_trades"), ("TQ", "taker_qv")):
        M = fl.pivot(index="date", columns="sym", values=c).reindex(index=idx, columns=X.syms)
        setattr(X, name, M.values.astype(float))
    X.mult = np.array([float(meta["mult"][s]) for s in X.syms])
    X.member = [frozenset(U.get(qkey(d), ())) for d in idx]
    X.ms = (idx.values.astype("datetime64[ms]").astype(np.int64))
    ok = np.isfinite(X.P)
    ar = np.where(ok, np.arange(X.n)[:, None], -1)
    X.lastv = np.maximum.accumulate(ar, axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        X.R = np.full_like(X.P, np.nan)
        X.R[1:] = X.P[1:] / X.P[:-1] - 1.0
    X.i_of = {d: i for i, d in enumerate(idx)}
    return X


def in_u(X, s, i):
    return 0 <= i < X.n and s in X.member[i]


def leg(X, j, e, h):
    pe = X.P[e, j]
    if not np.isfinite(pe):
        return None
    x = int(X.lastv[min(e + h, X.n - 1), j])
    if x <= e:
        return None
    return X.P[x, j] / pe - 1.0, float(X.F[e + 1:x + 1, j].sum()), x


def leg_full(X, j, e, h):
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
    return [s for s in sorted(X.member[i]) if s != "BTCUSDT" and np.isfinite(X.P[i, X.col[s]])]


def trade_basket(X, d, e, h, alts, cost_mult=1.0, full=False):
    """d = +1：做多山寨篮子、做空 BTC；d = −1：反过来。各 1 份，篮子等额、拿着期间不换（和第十四轮 H4 相同）。"""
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


# ---------------- 订单流的信号（OF2、OF3） ----------------

def zscore_matrix(V, look=30, need=20):
    """每个币每天的值和它前 look 天（不含当天，至少 need 个有值）的平均相比偏离几个标准差。"""
    n, m = V.shape
    Z = np.full((n, m), np.nan)
    for j in range(m):
        col = V[:, j]
        for t in range(look, n):
            v = col[t]
            if not np.isfinite(v):
                continue
            w = finite(col[t - look:t])
            if len(w) < need:
                continue
            mu, sd = mean_sd(w)
            if sd > 0:
                Z[t, j] = (v - mu) / sd
    return Z


def flow_signals(X, kind, thr):
    """kind='share'（OF2）：主动买入占比的偏离；'size'（OF3）：平均每笔成交额的偏离，方向跟当天的涨跌。返回 {(t, j): 方向}。"""
    if not hasattr(X, "_z"):
        X._z = {}
    if kind not in X._z:
        with np.errstate(invalid="ignore", divide="ignore"):
            V = X.TQ / X.QV if kind == "share" else X.QV / X.NT
        X._z[kind] = zscore_matrix(V)
    Z = X._z[kind]
    out = []
    for j in range(len(X.syms)):
        for t in range(X.n):
            z = Z[t, j]
            if not np.isfinite(z):
                continue
            if kind == "share":
                d = 1 if z >= thr else (-1 if z <= -thr else 0)
            else:
                if z < thr or t == 0 or not (np.isfinite(X.P[t, j]) and np.isfinite(X.P[t - 1, j])):
                    continue
                r = X.P[t, j] / X.P[t - 1, j] - 1.0
                d = 1 if r > 0 else (-1 if r < 0 else 0)
            if d != 0:
                out.append((j, t, d))
    return out


def run_flow_events(X, kind, thr=2.0, hold=3, late=0, cost_mult=1.0, **_):
    sig = flow_signals(X, kind, thr)
    rows = []
    busy = {}
    for j, t, d in sorted(sig):
        s = X.syms[j]
        e = t + late
        if e >= X.n or X.days[t] < START or e <= busy.get(j, -1) or not in_u(X, s, e):
            continue
        r = trade_daily(X, s, d, e, hold, cost_mult)
        if r is None:
            continue
        rows.append((s, d, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
        busy[j] = r[2]
    return _frame(X, rows, hold)


def _frame(X, rows, hold):
    tr = pd.DataFrame(rows, columns=["sym", "d", "sig", "e", "x", "R_gross", "R_net", "fund", "early"])
    tr["t_e"] = X.ms[tr.e.values] if len(tr) else []
    tr["t_x"] = X.ms[tr.x.values] if len(tr) else []
    tr["hold"] = hold
    return tr


# ---------------- V1：BVOL 飙升后做多 BTC ----------------

def load_bvol(X):
    if not hasattr(X, "_bvol"):
        b = pd.read_csv(os.path.join(DATA, "bvol_daily.csv"), index_col=0, parse_dates=True).bvol
        X._bvol = b.reindex(X.days).values.astype(float)
    return X._bvol


def run_v1(X, pct=90, hold=7, late=0, cost_mult=1.0, **_):
    B = load_bvol(X)
    i0 = X.i_of.get(BVOL_START, X.n)
    rows = []
    busy = -1
    for t in range(i0, X.n):
        v = B[t]
        if not np.isfinite(v):
            continue
        w = finite(B[max(0, t - 90):t])
        if len(w) < 60 or v < pct_linear(w, pct):
            continue
        e = t + late
        if e >= X.n or e <= busy:
            continue
        r = trade_daily(X, "BTCUSDT", 1, e, hold, cost_mult)
        if r is None:
            continue
        rows.append(("BTCUSDT", 1, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
        busy = r[2]
    return _frame(X, rows, hold)


# ---------------- D1：BTC 市占率趋势 ----------------

def load_dom(X):
    if not hasattr(X, "_dom"):
        d = pd.read_csv(os.path.join(DATA, "dominance_daily.csv"), index_col=0, parse_dates=True).btc_share
        X._dom = d.reindex(X.days).values.astype(float)
    return X._dom


def run_d1(X, thr=0.02, win=30, hold=7, late=0, cost_mult=1.0, **_):
    D = load_dom(X)
    rows = []
    busy = -1
    for t in range(X.n):
        day = X.days[t]
        if day < START or day > CM_LAST + pd.Timedelta(days=1):
            continue
        a, b = t - 1, t - 1 - win
        if b < 0 or not (np.isfinite(D[a]) and np.isfinite(D[b])):
            continue
        ch = D[a] - D[b]
        d = 1 if ch <= -thr else (-1 if ch >= thr else 0)
        if d == 0:
            continue
        e = t + late
        if e >= X.n or e <= busy or "BTCUSDT" not in X.member[e]:
            continue
        r = trade_basket(X, d, e, hold, basket_on(X, e), cost_mult)
        if r is None:
            continue
        rows.append(("BASKET", d, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
        busy = r[2]
    return _frame(X, rows, hold)


def controls_daily(X, tr, kind, seed, debug=None):
    """每笔配 20 笔随手进场：同一个币（D1 是同一种组合）、同一个方向、同样拿多久；进场日从前后 30 天（D1 是 90 天）里抽，
    去掉前后 3 天（D1 是 7 天）；只抽在币池里、拿满所需数据都在的日子；不放回。"""
    W, gap = (90, 7) if kind == "d1" else (30, 3)
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    for k, (s, d, e, h) in enumerate(zip(tr.sym, tr.d, tr.e, tr.hold)):
        rng = np.random.default_rng(_key("ctrl", seed, s, int(X.ms[e]), int(d), int(h)))
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= X.n:
                continue
            if kind == "d1":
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


# ---------------- 周度组合（OF1、ML1、ML2） ----------------

def sundays(X):
    return [i for i in range(X.n) if X.days[i].weekday() == 6 and X.days[i] >= START]


def uni_on(X, i):
    return [s for s in sorted(X.member[i]) if np.isfinite(X.P[i, X.col[s]])]


def share_window(X, j, i, look, need):
    tq, qv = [], []
    for t in range(max(0, i - look + 1), i + 1):
        a, b = X.TQ[t, j], X.QV[t, j]
        if np.isfinite(a) and np.isfinite(b) and b > 0:
            tq.append(float(a))
            qv.append(float(b))
    if len(qv) < need:
        return float("nan")
    return FSUM(tq) / FSUM(qv)


def taker_scores(X, i, look=7, demean=False):
    need = {1: 1, 7: 5, 30: 20}[look]
    sc = {}
    for s in uni_on(X, i):
        j = X.col[s]
        v = share_window(X, j, i, look, need)
        if demean and np.isfinite(v):
            v = v - share_window(X, j, i, 90, 60)
        if np.isfinite(v):
            sc[s] = v
    return sc


def run_portfolio(X, tab, cost_mult=1.0, late=0, nside=3, rand=None, every=1, lo=START, **_):
    """tab：{周日的行号: {币: 分数}}。做多分数最高的 nside 个、做空最低的 nside 个，每个 1/(2·nside)。
    rand 是一个整数时，每周从同样的币里随机选多空（对照）。返回每天的 net、gross（扣手续费前、含资金费）和换手信息。"""
    sun = sorted(tab)[::every]
    reb = {}
    for i in sun:
        sc = tab[i]
        if len(sc) < 2 * nside:
            tgt = {}
        else:
            if rand is None:
                order = sorted(sc, key=lambda s: (sc[s], s))
                short, long_ = order[:nside], order[-nside:]
            else:
                pool = sorted(sc)
                rng = np.random.default_rng(_key("rand", rand, int(X.ms[i])))
                ch = rng.permutation(len(pool))[:2 * nside]
                long_, short = [pool[c] for c in ch[:nside]], [pool[c] for c in ch[nside:]]
            tgt = {s: 0.5 / nside for s in long_}
            tgt.update({s: -0.5 / nside for s in short})
        if i + late < X.n:
            reb[i + late] = tgt
    v = {}
    n = X.n
    net, gross, fund = np.zeros(n), np.zeros(n), np.zeros(n)
    turn = []
    for j in range(1, n):
        pnl = 0.0
        fu = 0.0
        for s in sorted(v):
            c = X.col[s]
            r = X.R[j, c]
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
            if (tgt or v) and lo <= X.days[j] <= LAST_DAY:
                turn.append(tv)
            v = dict(tgt)
    keep = (X.days >= lo) & (X.days <= LAST_DAY)
    idx = X.days[keep]
    return (pd.Series(net[keep], index=idx), pd.Series(gross[keep], index=idx),
            dict(turnover=float(np.mean(turn)) if turn else 0.0, fund_per_year=float(fund[keep].mean() * 365), rebalances=len(turn)))


def taker_table(X, look=7, demean=False):
    if not hasattr(X, "_tk"):
        X._tk = {}
    k = (look, demean)
    if k not in X._tk:
        X._tk[k] = {i: taker_scores(X, i, look, demean) for i in sundays(X)}
    return X._tk[k]


# ---------------- 机器学习的特征 ----------------

FEATS = ["r7", "r28", "r84", "vol30", "skew30", "max30", "beta60", "fund7", "basis", "vchg", "taker7", "illiq"]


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


def betas(X, i, uni, look=60, need=40):
    """和第十四轮 H5 相同：对当周币池等权平均的日收益算贝塔。"""
    a = i - look + 1
    if a < 1 or not uni:
        return {}
    W = X.R[a:i + 1][:, [X.col[s] for s in uni]]
    ok = np.isfinite(W)
    cnt = ok.sum(axis=1)
    tot = np.where(ok, W, 0.0).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
    out = {}
    for c, s in enumerate(uni):
        x = W[:, c]
        k = np.isfinite(x) & np.isfinite(m)
        if k.sum() < need:
            continue
        b = beta_of(x[k], m[k])
        if np.isfinite(b):
            out[s] = b
    return out


def raw_features(X, i):
    """第 i 天（周日）收盘时，当周每个币的 12 个原始特征（没有的是 NaN）。"""
    uni = uni_on(X, i)
    bt = betas(X, i, uni)
    out = {}
    for s in uni:
        j = X.col[s]
        p = X.P[:, j]
        f = {}
        for k, name in ((7, "r7"), (28, "r28"), (84, "r84")):
            f[name] = p[i] / p[i - k] - 1.0 if i - k >= 0 and np.isfinite(p[i - k]) else float("nan")
        w = finite(X.R[i - 29:i + 1, j])
        if len(w) >= 20:
            f["vol30"] = mean_sd(w)[1]
            f["skew30"] = skew_of(np.array(w))
            f["max30"] = max(w)
        else:
            f["vol30"] = f["skew30"] = f["max30"] = float("nan")
        f["beta60"] = bt.get(s, float("nan"))
        f["fund7"] = FSUM([float(v) for v in X.F[i - 6:i + 1, j]])
        with np.errstate(invalid="ignore", divide="ignore"):
            b = X.P[i, j] / (X.S[i, j] * X.mult[j]) - 1.0
        f["basis"] = float(b) if np.isfinite(b) and abs(b) <= 0.05 else float("nan")
        q7, q28 = finite(X.QV[i - 6:i + 1, j]), finite(X.QV[i - 27:i + 1, j])
        f["vchg"] = (FSUM(q7) / len(q7)) / (FSUM(q28) / len(q28)) if len(q7) >= 5 and len(q28) >= 20 else float("nan")
        f["taker7"] = share_window(X, j, i, 7, 5)
        il = []
        for t in range(i - 29, i + 1):
            r, q = X.R[t, j], X.QV[t, j]
            if np.isfinite(r) and np.isfinite(q) and q > 0:
                il.append(abs(float(r)) / float(q))
        f["illiq"] = FSUM(il) / len(il) if len(il) >= 20 else float("nan")
        out[s] = f
    return out


def rank_scaled(vals):
    """{币: 值} → {币: (平均名次 − 1) ÷ (有值的币数 − 1) − 0.5}；没有值的不在结果里。"""
    v = {s: x for s, x in vals.items() if x == x}
    m = len(v)
    if m == 0:
        return {}
    if m == 1:
        return {s: 0.0 for s in v}
    out = {}
    xs = list(v.values())
    for s, x in v.items():
        below = sum(1 for y in xs if y < x)
        same = sum(1 for y in xs if y == x)
        rank2 = 2 * below + same + 1          # 2 × 平均名次
        out[s] = (rank2 - 2) / (2 * (m - 1)) - 0.5
    return out


def ml_dataset(X):
    """每个周日：币（按名字排）、排名后的特征矩阵、排名后的下一周涨跌（没有的是 NaN）。"""
    if hasattr(X, "_ml"):
        return X._ml
    weeks = []
    for i in sundays(X):
        raw = raw_features(X, i)
        coins = sorted(raw)
        if not coins:
            continue
        M = np.zeros((len(coins), len(FEATS)))
        for c, name in enumerate(FEATS):
            rk = rank_scaled({s: raw[s][name] for s in coins})
            for r, s in enumerate(coins):
                M[r, c] = rk.get(s, 0.0)
        y = np.full(len(coins), np.nan)
        if i + 7 < X.n:
            fwd = {}
            for s in coins:
                j = X.col[s]
                if np.isfinite(X.P[i + 7, j]):
                    fwd[s] = X.P[i + 7, j] / X.P[i, j] - 1.0
            rk = rank_scaled(fwd) if len(fwd) >= 2 else {}
            for r, s in enumerate(coins):
                if s in rk:
                    y[r] = rk[s]
        weeks.append(dict(i=i, coins=coins, X=M, y=y, raw=raw))
    X._ml = weeks
    return weeks


# ---------------- 岭回归 ----------------

def solve(A, b):
    """高斯消元（部分选主元），A 是 list of list，b 是 list。"""
    n = len(b)
    M = [list(A[r]) + [b[r]] for r in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: (abs(M[r][c]), -r))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(c + 1, n):
            f = M[r][c] / piv
            if f != 0.0:
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = M[r][n]
        for k in range(r + 1, n):
            s -= M[r][k] * x[k]
        x[r] = s / M[r][r]
    return x


def week_moments(w):
    """一周的 XᵀX 和 Xᵀy（只用有 y 的样本，按币名顺序累加）。"""
    p = len(FEATS)
    A = [[0.0] * p for _ in range(p)]
    b = [0.0] * p
    n = 0
    for r in range(len(w["coins"])):
        y = w["y"][r]
        if not np.isfinite(y):
            continue
        x = [float(v) for v in w["X"][r]]
        for a in range(p):
            xa = x[a]
            b[a] += xa * float(y)
            Aa = A[a]
            for c in range(p):
                Aa[c] += xa * x[c]
        n += 1
    return A, b, n


def ridge_table(X, lam=0.01, window=None, refit=1, min_weeks=52, keep_coef=None):
    """每个周日的分数：用之前所有周（window 周）的样本训练岭回归，λ = lam × 样本数。"""
    weeks = ml_dataset(X)
    mom = [week_moments(w) for w in weeks]
    p = len(FEATS)
    tab = {}
    beta = None
    k_pred = 0
    for k, w in enumerate(weeks):
        prev = [q for q in range(k) if mom[q][2] > 0]
        if window is not None:
            prev = prev[-window:] if len(prev) >= min_weeks else prev
        if len([q for q in range(k) if mom[q][2] > 0]) < min_weeks:
            continue
        if beta is None or k_pred % refit == 0:
            A = [[0.0] * p for _ in range(p)]
            b = [0.0] * p
            N = 0
            for q in prev:
                Aq, bq, nq = mom[q]
                for a in range(p):
                    b[a] += bq[a]
                    for c in range(p):
                        A[a][c] += Aq[a][c]
                N += nq
            L = lam * N
            for a in range(p):
                A[a][a] += L
            beta = solve(A, b)
            if keep_coef is not None:
                keep_coef[w["i"]] = list(beta)
        k_pred += 1
        sc = {}
        for r, s in enumerate(w["coins"]):
            x = w["X"][r]
            acc = 0.0
            for a in range(p):
                acc += float(x[a]) * beta[a]
            sc[s] = acc
        tab[w["i"]] = sc
    return tab


# ---------------- 梯度提升树 ----------------

class GBM(object):
    """平方损失、初始值 0、固定棵数和深度、学习率、每片叶子最少样本数；切分是“特征值 ≤ v 去左边”。"""

    def __init__(self, n_trees=100, depth=2, lr=0.05, min_leaf=50):
        self.n_trees, self.depth, self.lr, self.min_leaf = n_trees, depth, lr, min_leaf

    def fit(self, Xtr, y, grid):
        """grid[f]：第 f 个特征所有可能取值（排好序）；Xb：每个样本落在哪一格。"""
        self.grid = grid
        Xb = np.empty(Xtr.shape, dtype=np.int64)
        for f in range(Xtr.shape[1]):
            Xb[:, f] = np.searchsorted(grid[f], Xtr[:, f])
            assert (grid[f][Xb[:, f]] == Xtr[:, f]).all()
        self.Xb = Xb
        n = len(y)
        F = np.zeros(n)
        self.trees = []
        for _ in range(self.n_trees):
            r = y - F
            leaves = []
            tree = self._node(np.arange(n), r, self.depth, leaves)
            for idx, val in leaves:
                F[idx] += val
            self.trees.append(tree)
        del self.Xb
        return self

    def _best(self, idx, r):
        n = len(idx)
        if n < 2 * self.min_leaf:
            return None
        best = None
        rr = r[idx]
        S = None
        for f in range(self.Xb.shape[1]):
            b = self.Xb[idx, f]
            nb = len(self.grid[f])
            cnt = np.bincount(b, minlength=nb)
            sm = np.bincount(b, weights=rr, minlength=nb)
            cc = np.cumsum(cnt)
            cs = np.cumsum(sm)
            tot = cs[-1]
            if S is None:
                S = tot
            nL = cc[:-1]
            nR = n - nL
            ok = (cnt[:-1] > 0) & (nL >= self.min_leaf) & (nR >= self.min_leaf)
            if not ok.any():
                continue
            sL = cs[:-1]
            sR = tot - sL
            with np.errstate(invalid="ignore", divide="ignore"):
                g = sL * sL / nL + sR * sR / nR - tot * tot / n
            g = np.where(ok, g, -np.inf)
            k = int(np.argmax(g))
            if g[k] > 0 and (best is None or g[k] > best[0]):
                best = (float(g[k]), f, k)
        return best

    def _node(self, idx, r, depth, leaves):
        sp = self._best(idx, r) if depth > 0 else None
        if sp is None:
            val = self.lr * (FSUM(r[idx].tolist()) / len(idx))
            leaves.append((idx, val))
            return ("leaf", val)
        _, f, k = sp
        left = idx[self.Xb[idx, f] <= k]
        right = idx[self.Xb[idx, f] > k]
        return ("split", f, float(self.grid[f][k]), self._node(left, r, depth - 1, leaves), self._node(right, r, depth - 1, leaves))

    @staticmethod
    def _apply(t, x):
        while t[0] == "split":
            t = t[3] if x[t[1]] <= t[2] else t[4]
        return t[1]

    def predict(self, Xte):
        out = []
        for x in Xte:
            acc = 0.0
            for t in self.trees:
                acc += self._apply(t, x)
            out.append(acc)
        return out


def feature_grid(weeks):
    """每个特征所有出现过的值（排名之后只有有限几种），排好序。只是取值的列表，不含任何结果。"""
    p = len(FEATS)
    return [np.unique(np.concatenate([w["X"][:, f] for w in weeks])) for f in range(p)]


def gbm_table(X, n_trees=100, depth=2, lr=0.05, min_leaf=50, window=None, min_weeks=52, keep_split=None):
    weeks = ml_dataset(X)
    grid = feature_grid(weeks)
    tab = {}
    labeled = []
    for k, w in enumerate(weeks):
        if len(labeled) >= min_weeks:
            use = labeled[-window:] if window is not None else labeled
            Xs, ys = [], []
            for q in use:
                wq = weeks[q]
                m = np.isfinite(wq["y"])
                Xs.append(wq["X"][m])
                ys.append(wq["y"][m])
            Xtr, ytr = np.concatenate(Xs), np.concatenate(ys)
            model = GBM(n_trees, depth, lr, min_leaf).fit(Xtr, ytr, grid)
            if keep_split is not None:
                keep_split[w["i"]] = count_splits(model)
            pr = model.predict(w["X"])
            tab[w["i"]] = {s: pr[r] for r, s in enumerate(w["coins"])}
        if np.isfinite(w["y"]).any():
            labeled.append(k)
    return tab


def count_splits(model):
    c = [0] * len(FEATS)

    def walk(t):
        if t[0] == "split":
            c[t[1]] += 1
            walk(t[3])
            walk(t[4])
    for t in model.trees:
        walk(t)
    return c


# ---------------- 择时规则（BTC 现货，满仓 / 空仓） ----------------

class Spot(object):
    pass


def load_spot(end=None):
    end = _end(end)
    s = pd.read_csv(os.path.join(DATA, "btc_spot_daily.csv"), index_col=0, parse_dates=True).close
    if end is not None:
        s = s[s.index <= end]
    assert ((s.index[1:] - s.index[:-1]) == pd.Timedelta(days=1)).all()
    B = Spot()
    B.close = s
    B.ret = s / s.shift(1) - 1.0
    B.days = s.index
    m = pd.read_csv(os.path.join(DATA, "macro_daily.csv"), index_col=0, parse_dates=True)
    B.real10 = m.real10y.dropna()
    B.real5 = m.real5y.dropna()
    B.usd = m.broad_usd.dropna()
    fp = os.path.join(DATA, "fng_daily.csv")          # 恐惧贪婪指数不随仓库公开，要先用 download_data.py 下载
    B.fng = pd.read_csv(fp, index_col=0, parse_dates=True).fng.astype(float) if os.path.exists(fp) else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    b = pd.read_csv(os.path.join(DATA, "bvol_daily.csv"), index_col=0, parse_dates=True).bvol
    B.bvol = b
    if end is not None:
        B.real10, B.usd, B.real5, B.fng, B.bvol = (x[x.index <= end] for x in (B.real10, B.usd, B.real5, B.fng, B.bvol))
    return B


def asof_values(series, days, lag):
    """每一天 t：日期在 t−lag 天及以前的最后一个观测是第几个（series 的位置），没有就是 −1。"""
    pos = np.searchsorted(series.index.values, (days - pd.Timedelta(days=lag)).values, side="right") - 1
    return pos


def pos_m1(B, days, lag=1, back=20, which="10", ma=None):
    s = B.real10 if which == "10" else B.real5
    v = s.values.astype(float)
    k = asof_values(s, days, lag)
    out = np.zeros(len(days))
    for t, q in enumerate(k):
        if ma is None:
            if q - back < 0:
                continue
            out[t] = 1.0 if v[q] < v[q - back] else 0.0
        else:
            if q - ma + 1 < 0:
                continue
            out[t] = 1.0 if v[q] < FSUM(v[q - ma + 1:q + 1].tolist()) / ma else 0.0
    return out


def pos_m2(B, days, lag=10, ma=50, back=None):
    v = B.usd.values.astype(float)
    k = asof_values(B.usd, days, lag)
    out = np.zeros(len(days))
    for t, q in enumerate(k):
        if back is not None:
            if q - back < 0:
                continue
            out[t] = 1.0 if v[q] < v[q - back] else 0.0
        else:
            if q - ma + 1 < 0:
                continue
            out[t] = 1.0 if v[q] < FSUM(v[q - ma + 1:q + 1].tolist()) / ma else 0.0
    return out


def has_fng(B):
    return len(B.fng) > 0


def pos_s1(B, days, lag=0, lo=25, hi=76, avg=1):
    """恐惧贪婪：开始空仓；空仓时 ≤ lo 满仓；满仓时 ≥ hi 空仓。lag=0：第 t 天收盘用当天 0 点发布的值。"""
    f = B.fng
    if len(f) == 0:
        raise FileNotFoundError("没有 data/fng_daily.csv：恐惧贪婪指数不随仓库公开，先运行 py download_data.py fng，再运行 py build_data.py fng")
    vals = f.values.astype(float)
    k = asof_values(f, days, lag)
    out = np.zeros(len(days))
    st = 0.0
    for t, q in enumerate(k):
        if q - avg + 1 >= 0 and f.index[q] == days[t] - pd.Timedelta(days=lag):
            v = FSUM(vals[q - avg + 1:q + 1].tolist()) / avg
            if st == 0.0 and v <= lo:
                st = 1.0
            elif st == 1.0 and v >= hi:
                st = 0.0
        out[t] = st
    return out


def vrp_series(B, rv=30):
    """每天的波动率风险溢价 = BVOL（没有值的日子沿用最后一个值）− 已实现波动率（过去 rv 个日收益，除以 n−1，× √365 × 100）。"""
    days = B.days
    out = pd.Series(np.nan, index=days)
    if len(B.bvol) == 0 or B.bvol.index[0] > days[-1]:
        return out
    bv = B.bvol.reindex(pd.date_range(B.bvol.index[0], days[-1])).ffill()
    r = B.ret.values.astype(float)
    root = math.sqrt(365.0)
    for t, d in enumerate(days):
        if d < B.bvol.index[0] or t - rv + 1 < 1:
            continue
        w = r[t - rv + 1:t + 1]
        if not np.isfinite(w).all():
            continue
        out.iloc[t] = float(bv.loc[d]) - mean_sd(w.tolist())[1] * root * 100.0
    return out


def pos_v2(B, days, lag=1, rv=30, thr=0.0, med=False):
    v = vrp_series(B, rv)
    vals = v.values.astype(float)
    k = asof_values(v, days, lag)
    out = np.zeros(len(days))
    for t, q in enumerate(k):
        if q < 0 or not np.isfinite(vals[q]):
            continue
        if med:
            dq = v.index[q]
            w = finite(v[(v.index >= dq - pd.Timedelta(days=90)) & (v.index < dq)].values)
            if len(w) < 60:
                continue
            out[t] = 1.0 if vals[q] > median(w) else 0.0
        else:
            out[t] = 1.0 if vals[q] > thr else 0.0
    return out


def net_returns(pos, ret, cost=FEE):
    """pos[t]：第 t 天收盘时决定的仓位；第 t 天的涨跌由前一天决定的仓位吃到；第 t 天收盘换仓时付成本（和第九轮相同）。"""
    held = np.concatenate([[0.0], pos[:-1]])
    return held * ret - cost * np.abs(pos - held)


def ols_alpha(y, x, lags=10):
    """y = α + β·x，返回 (α 日均, β, α 的 t 值)，标准误用 Newey-West（滞后 10）。只用加减乘除和开方。"""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    k = np.isfinite(y) & np.isfinite(x)
    y, x = y[k], x[k]
    n = len(y)
    if n < 30:
        return float("nan"), float("nan"), float("nan")
    mx, my = FSUM(x.tolist()) / n, FSUM(y.tolist()) / n
    dx = x - mx
    sxx = FSUM((dx * dx).tolist())
    b = FSUM((dx * (y - my)).tolist()) / sxx
    a = my - b * mx
    u = y - a - b * x
    z0, z1 = u, x * u                       # Xu 的两列
    def cross(p, q, k):
        return FSUM((p[k:] * q[:n - k]).tolist())
    S00, S01, S11 = cross(z0, z0, 0), cross(z0, z1, 0), cross(z1, z1, 0)
    for L in range(1, lags + 1):
        wgt = 1.0 - L / (lags + 1.0)
        S00 += wgt * 2.0 * cross(z0, z0, L)
        S11 += wgt * 2.0 * cross(z1, z1, L)
        S01 += wgt * (cross(z0, z1, L) + cross(z1, z0, L))
    sx = FSUM(x.tolist())
    sxx2 = FSUM((x * x).tolist())
    det = n * sxx2 - sx * sx
    i00, i01, i11 = sxx2 / det, -sx / det, n / det   # (XᵀX)⁻¹
    v00 = i00 * (i00 * S00 + i01 * S01) + i01 * (i00 * S01 + i01 * S11)
    return a, b, a / math.sqrt(v00) if v00 > 0 else float("nan")


def alpha_fast(net, r):
    n = len(r)
    mr, mn = FSUM(r.tolist()) / n, FSUM(net.tolist()) / n
    dr = r - mr
    b = FSUM((dr * (net - mn)).tolist()) / FSUM((dr * dr).tolist())
    return mn - b * mr


def shift_test(pos, ret, cost=FEE, gap=180, full=False):
    """平移检验（和第九轮相同）：把仓位序列相对于价格首尾相接地平移 gap 到 N−gap 天之间的每一种天数，每次算一次择时超额。"""
    p, r = np.asarray(pos, float), np.asarray(ret, float)
    n = len(p)

    def alpha(q):
        return alpha_fast(net_returns(q, r, cost), r)
    real = alpha(p)
    ks = range(gap, n - gap + 1)
    al = np.array([alpha(np.roll(p, k)) for k in ks])
    pv = (float((al >= real).sum()) + 1.0) / (len(ks) + 1.0)
    return (pv, len(ks), real, al) if full else (pv, len(ks))


# ---------------- M3：FOMC 公布前（BTC 现货 1 小时） ----------------

class Hourly(object):
    pass


def load_hourly(end=None):
    end = _end(end)
    h = pd.read_csv(os.path.join(DATA, "btc_spot_1h.csv.gz"))
    if end is not None:
        h = h[h.t < int((end + pd.Timedelta(days=1)).value // 10 ** 6)]
    H = Hourly()
    H.t = h.t.values.astype(np.int64)
    H.o = h.o.values.astype(float)
    H.c = h.c.values.astype(float)
    H.pos = {int(t): k for k, t in enumerate(H.t)}
    fo = pd.read_csv(os.path.join(DATA, "fomc_dates.csv")).decision_date
    H.fomc = [datetime.date.fromisoformat(d) for d in fo]
    return H


def us_dst(d):
    """美国夏令时：3 月第二个星期日到 11 月第一个星期日（不含）。"""
    m = datetime.date(d.year, 3, 1)
    start = m + datetime.timedelta(days=(6 - m.weekday()) % 7 + 7)
    nv = datetime.date(d.year, 11, 1)
    end = nv + datetime.timedelta(days=(6 - nv.weekday()) % 7)
    return start <= d < end


def statement_ms(d):
    hh = 18 if us_dst(d) else 19
    return int(datetime.datetime(d.year, d.month, d.day, hh, tzinfo=datetime.timezone.utc).timestamp()) * 1000


def m3_window(d, before=24, after=0, to_close=False):
    """返回 (进场那一根的开盘时间, 平仓那一根的开盘时间)。默认：公布前 24 小时那一根开盘进场，公布前最后一根收盘平仓。"""
    T = statement_ms(d)
    te = T - before * H1
    if to_close:
        tx = int(datetime.datetime(d.year, d.month, d.day, 23, tzinfo=datetime.timezone.utc).timestamp()) * 1000
    else:
        tx = T - H1 + after * H1
    return te, tx


def hour_trade(H, te, tx, cost_mult=1.0):
    a, b = H.pos.get(int(te)), H.pos.get(int(tx))
    if a is None or b is None or b < a:
        return None
    g = H.c[b] / H.o[a] - 1.0
    return g, g - 2 * FEE * cost_mult


def run_m3(H, before=24, after=0, to_close=False, late=0, cost_mult=1.0, **_):
    rows = []
    lo, hi = datetime.date(2017, 9, 1), datetime.date(2026, 10, 31)
    for d in H.fomc:
        if not (lo <= d <= hi):
            continue
        te, tx = m3_window(d, before, after, to_close)
        te, tx = te + late * H1, tx + late * H1
        r = hour_trade(H, te, tx, cost_mult)
        if r is None:
            continue
        rows.append(("BTCUSDT", 1, d.isoformat(), te, tx, r[0], r[1], int((tx - te) // H1) + 1))
    return pd.DataFrame(rows, columns=["sym", "d", "fomc", "t_e", "t_x", "R_gross", "R_net", "hold"])


def controls_m3(H, tr, seed, debug=None):
    """每笔配 20 笔：同样拿多少根，进场那一根从前后 30 天里抽，去掉前后 48 小时；只抽进场、平仓那两根都在的。"""
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    for k, (te, h) in enumerate(zip(tr.t_e, tr.hold)):
        rng = np.random.default_rng(_key("ctrlm3", seed, int(te), int(h)))
        lo = np.searchsorted(H.t, te - 30 * DAY, "left")
        hi = np.searchsorted(H.t, te + 30 * DAY, "right")
        pool = []
        for u in range(lo, hi):
            tu = int(H.t[u])
            if abs(tu - te) <= 48 * H1:
                continue
            if H.pos.get(tu + (int(h) - 1) * H1) is None:
                continue
            pool.append(u)
        if not pool:
            continue
        pick = [pool[i] for i in np.sort(rng.choice(len(pool), size=min(K_CTRL, len(pool)), replace=False))]
        g = [hour_trade(H, int(H.t[u]), int(H.t[u]) + (int(h) - 1) * H1)[0] for u in pick]
        out[k], cnt[k] = float(np.mean(g)), len(g)
        if debug is not None:
            debug.append(dict(k=k, u=[int(H.t[u]) for u in pick], g=g))
    return out, cnt
