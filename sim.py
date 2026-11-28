# -*- coding: utf-8 -*-
"""
第十七轮的模拟：52 周高点（X1）、残差动量（X2）、残差短期反转（X3）、USDT 增发后做多 BTC（E1）、
现货带动的大涨做多、合约带动的大涨做空（E2），以及随手进场、随手选币的对照。
规则见《事先登记_第十七轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- 币在不在币池，看进场那天（事件类：在它收盘时进场的那一天；周度组合：调仓那天）所在的季度。
- 合约中途下架或数据到头时，真实交易在最后一个有价格的收盘平仓；对照只抽拿满所需数据都在的时刻（和第十四、十五轮相同）。
- X1：365 天的窗口含当天，至少 180 天有收盘价；变体“过去 180 天”至少 90 天有价格；
  “上线以来”从这个合约在数据里第一个有价格的那天算到当天，至少 180 天有价格。
- X2、X3：“市场”是调仓那天币池里有收盘价的币，每天有收益的那些取平均（和第十四轮 H5、第十五轮的贝塔相同）；
  回归和残差只用币和市场当天都有收益的日子；最近 L 天（28、7 等）的残差之和只加这 L 天里有残差的日子，
  至少要有 ⌈0.7·L⌉ 天，不够的那个币那一周没有分数。
- E1：第 t−1 天、第 t−2 天的 USDT 流通量都要有值才看信号。
- E2：现货成交额或永续成交额缺值、或两者之和不是正数的日子没有占比；当天的占比正好等于平均的不出信号。
- 窗口里的和、平均、标准差、回归都用 math.fsum（结果是精确舍入的，和求和顺序、机器都无关）；只用加减乘除和开方。
"""
import json
import math
import os
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FEE = 0.0010                              # 每边成本（市价单）
K_CTRL = 20                               # 每笔真实交易配几笔对照；周度组合配几个随机组合
DAY_MS = 86400000
START = pd.Timestamp("2020-04-01")        # 币池的第一个季度
LAST_DAY = pd.Timestamp("2026-10-31")
SPLIT = pd.Timestamp("2024-01-01")
CM_LAST = pd.Timestamp("2026-05-23")      # Coin Metrics 数据的最后一天
END_ENV = os.environ.get("R10_END")       # 自检未来函数时用：只读到这一天（含）为止
FSUM = math.fsum
NAN = float("nan")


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


def isf(v):
    return v == v and v not in (float("inf"), float("-inf"))


# ---------------- 日线数据（48 个合约） ----------------

class Daily(object):
    pass


def load_daily(end=None):
    """日收盘价（永续）、日资金费、永续和现货的成交额、每天的币池。end：只读到这一天（含）为止。"""
    end = _end(end)
    P = pd.read_csv(os.path.join(DATA, "daily", "perp_close.csv.gz"), index_col=0, parse_dates=True)
    F = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True)
    fl = pd.read_csv(os.path.join(DATA, "daily", "perp_flow.csv.gz"), parse_dates=["date"])
    sf = pd.read_csv(os.path.join(DATA, "daily", "spot_flow.csv.gz"), parse_dates=["date"])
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
    X.F = F.reindex(idx).reindex(columns=X.syms).fillna(0.0).values.astype(float)
    X.QV = fl.pivot(index="date", columns="sym", values="qv").reindex(index=idx, columns=X.syms).values.astype(float)
    X.SQ = sf.pivot(index="date", columns="sym", values="spot_qv").reindex(index=idx, columns=X.syms).values.astype(float)
    X.member = [frozenset(U.get(qkey(d), ())) for d in idx]
    X.ms = (idx.values.astype("datetime64[ms]").astype(np.int64))
    ok = np.isfinite(X.P)
    ar = np.where(ok, np.arange(X.n)[:, None], -1)
    X.lastv = np.maximum.accumulate(ar, axis=0)
    X.first = [int(np.argmax(ok[:, j])) if ok[:, j].any() else X.n for j in range(len(X.syms))]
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


def _frame(X, rows, hold):
    tr = pd.DataFrame(rows, columns=["sym", "d", "sig", "e", "x", "R_gross", "R_net", "fund", "early"])
    tr["t_e"] = X.ms[tr.e.values] if len(tr) else []
    tr["t_x"] = X.ms[tr.x.values] if len(tr) else []
    tr["hold"] = hold
    return tr


# ---------------- E1：USDT 增发后做多 BTC ----------------

def load_usdt(X):
    if not hasattr(X, "_usdt"):
        u = pd.read_csv(os.path.join(DATA, "coinmetrics_stable.csv"), index_col=0, parse_dates=True).usdt_SplyCur
        X._usdt = u.reindex(X.days).values.astype(float)
    return X._usdt


def usdt_growth(X, t):
    """第 t 天收盘时能看到的：第 t−1 天的流通量比第 t−2 天多了多少（比例）。"""
    U = load_usdt(X)
    if t < 2:
        return NAN
    a, b = U[t - 1], U[t - 2]
    if not (isf(a) and isf(b)) or b <= 0:
        return NAN
    return a / b - 1.0


def run_e1(X, thr=0.005, hold=7, late=0, cost_mult=1.0, **_):
    rows = []
    busy = -1
    for t in range(2, X.n):
        day = X.days[t]
        if day < START or day > CM_LAST + pd.Timedelta(days=1):
            continue
        g = usdt_growth(X, t)
        if not (isf(g) and g >= thr):
            continue
        e = t + late
        if e >= X.n or e <= busy or "BTCUSDT" not in X.member[e]:
            continue
        r = trade_daily(X, "BTCUSDT", 1, e, hold, cost_mult)
        if r is None:
            continue
        rows.append(("BTCUSDT", 1, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
        busy = r[2]
    return _frame(X, rows, hold)


# ---------------- E2：现货带动的大涨做多、合约带动的大涨做空 ----------------

def spot_share(X):
    if not hasattr(X, "_share"):
        with np.errstate(invalid="ignore", divide="ignore"):
            T = X.SQ + X.QV
            X._share = np.where(np.isfinite(X.SQ) & np.isfinite(X.QV) & (T > 0), X.SQ / T, np.nan)
    return X._share


def e2_signal(X, j, t, thr):
    """第 t 天收盘：涨了 thr 以上时，现货占比高于前 30 天的平均 → +1，低于 → −1；否则 0。"""
    r = X.R[t, j]
    if t < 30 or not (isf(r) and r >= thr):
        return 0
    Sh = spot_share(X)
    v = Sh[t, j]
    if not isf(v):
        return 0
    w = finite(Sh[t - 30:t, j])
    if len(w) < 20:
        return 0
    mu = FSUM(w) / len(w)
    return 1 if v > mu else (-1 if v < mu else 0)


def run_e2(X, thr=0.05, hold=3, late=0, cost_mult=1.0, **_):
    rows = []
    for j, s in enumerate(X.syms):
        busy = -1
        for t in range(30, X.n):
            if X.days[t] < START:
                continue
            d = e2_signal(X, j, t, thr)
            if d == 0:
                continue
            e = t + late
            if e >= X.n or e <= busy or not in_u(X, s, e):
                continue
            r = trade_daily(X, s, d, e, hold, cost_mult)
            if r is None:
                continue
            rows.append((s, d, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
            busy = r[2]
    return _frame(X, rows, hold)


def controls_daily(X, tr, seed, debug=None):
    """每笔配 20 笔随手进场：同一个币、同一个方向、同样拿多久；进场日从前后 30 天里抽，去掉前后 3 天；
    只抽在币池里、拿满所需数据都在的日子；不放回。"""
    W, gap = 30, 3
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    for k, (s, d, e, h) in enumerate(zip(tr.sym, tr.d, tr.e, tr.hold)):
        rng = np.random.default_rng(_key("ctrl", seed, s, int(X.ms[e]), int(d), int(h)))
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= X.n or not in_u(X, s, u):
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


# ---------------- 周度组合（X1、X2、X3） ----------------

def sundays(X):
    return [i for i in range(X.n) if X.days[i].weekday() == 6 and X.days[i] >= START]


def uni_on(X, i):
    return [s for s in sorted(X.member[i]) if np.isfinite(X.P[i, X.col[s]])]


def x1_scores(X, i, look=365, need=180, ath=False):
    """当天收盘价 ÷ 窗口里的最高收盘价。"""
    sc = {}
    for s in uni_on(X, i):
        j = X.col[s]
        a = X.first[j] if ath else max(0, i - look + 1)
        w = finite(X.P[a:i + 1, j])
        if len(w) < (180 if ath else need):
            continue
        sc[s] = float(X.P[i, j]) / max(w)
    return sc


def market_returns(X, i, uni, look):
    """第 i−look+1 天到第 i 天，每天 uni 里有收益的币的平均收益（没有的记 NaN）。"""
    a = i - look + 1
    m = []
    for t in range(a, i + 1):
        w = [float(X.R[t, X.col[s]]) for s in uni if isf(X.R[t, X.col[s]])]
        m.append(FSUM(w) / len(w) if w else NAN)
    return m


def residuals(x, m, need):
    """x、m：同样长的列表（可能有 NaN）。对两者都有值的日子做 x = c + b·m 的最小二乘，返回 [(位置, 残差)]；不够 need 天返回 None。"""
    pts = [(k, xv, mv) for k, (xv, mv) in enumerate(zip(x, m)) if isf(xv) and isf(mv)]
    n = len(pts)
    if n < need:
        return None
    mx = FSUM([p[1] for p in pts]) / n
    mm = FSUM([p[2] for p in pts]) / n
    sxx = FSUM([(p[2] - mm) * (p[2] - mm) for p in pts])
    if not sxx > 0:
        return None
    b = FSUM([(p[1] - mx) * (p[2] - mm) for p in pts]) / sxx
    c = mx - b * mm
    return [(p[0], p[1] - c - b * p[2]) for p in pts]


def resid_scores(X, i, look=90, need=60, L=28, sign=1):
    """sign × 最近 L 天的残差之和 ÷ 窗口里残差的标准差。"""
    uni = uni_on(X, i)
    if i - look + 1 < 1 or not uni:
        return {}
    m = market_returns(X, i, uni, look)
    lo_k = look - L
    need_L = int(math.ceil(0.7 * L))
    sc = {}
    for s in uni:
        j = X.col[s]
        x = [float(v) for v in X.R[i - look + 1:i + 1, j]]
        res = residuals(x, m, need)
        if res is None:
            continue
        e = [v for _, v in res]
        sd = mean_sd(e)[1]
        if not sd > 0:
            continue
        rec = [v for k, v in res if k >= lo_k]
        if len(rec) < need_L:
            continue
        sc[s] = sign * (FSUM(rec) / sd)
    return sc


def x1_table(X, look=365, need=180, ath=False):
    if not hasattr(X, "_tab"):
        X._tab = {}
    k = ("x1", look, need, ath)
    if k not in X._tab:
        X._tab[k] = {i: x1_scores(X, i, look, need, ath) for i in sundays(X)}
    return X._tab[k]


def resid_table(X, look=90, need=60, L=28, sign=1):
    if not hasattr(X, "_tab"):
        X._tab = {}
    k = ("res", look, need, L, sign)
    if k not in X._tab:
        X._tab[k] = {i: resid_scores(X, i, look, need, L, sign) for i in sundays(X)}
    return X._tab[k]


def run_portfolio(X, tab, cost_mult=1.0, late=0, nside=3, rand=None, every=1, lo=START, **_):
    """tab：{周日的行号: {币: 分数}}。做多分数最高的 nside 个、做空最低的 nside 个，每个 1/(2·nside)。
    rand 是一个整数时，每周从同样的币里随机选多空（对照）。返回每天的 net、gross（扣手续费前、含资金费）和换手信息。（和第十五轮同一份代码）"""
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
