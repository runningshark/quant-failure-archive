# -*- coding: utf-8 -*-
"""
第十八轮的模拟：广度推力（B1）、美国 M2（M4）、订单簿买卖盘（OB1、OB2）、资金费结算前做空（FS1）、春节前空仓（CNY），
以及随手进场的对照、择时超额和平移检验。规则见《事先登记_第十八轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- 币在不在币池，看进场那天（日线：在它收盘时进场的那一天；FS1：结算时刻所在的 UTC 日）所在的季度。
- 合约中途下架或数据到头时，真实交易在最后一个有价格的收盘平仓；对照只抽拿满所需数据都在的时刻（和第十四、十五轮相同）。
- B1：比例没有更新的日子，e 沿用前一天的值；“第 t−10 到 t−1 天里 e 有一天 < 0.40”只看有值的日子。
- OB1：前 30 天的中位数（变体）至少要 20 天有值；最近 3 天的平均至少要 2 天有值；第一天以前没有仓位（空仓）。
- FS1：结算时刻取 calc_time 向下取整到整点；“上一次结算”是同一个合约在数据里的前一次；进出场都要有那根 1 小时 K 线；
  只拿 1 根的变体在结算那一刻（H 前 1 小时那根的收盘）平仓，不收这次的资金费；晚一根进场（压力测试）在 H 开盘进场、
  拿 2 根，也不收这次的资金费。
- M4：月份按 H.6 的月底日期；“之前第 3 个月”就是往前数 3 行（月度数据没有缺月）。
- 窗口里的和、平均、标准差都用 math.fsum（结果是精确舍入的，和求和顺序、机器都无关）；只用加减乘除和开方。
"""
import bisect
import csv
import datetime
import gzip
import json
import math
import os
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FEE = 0.0010                              # 每边成本（市价单）；择时规则每次进出
K_CTRL = 20
H1 = 3600 * 1000
DAY_MS = 24 * H1
START = pd.Timestamp("2020-04-01")
LAST_DAY = pd.Timestamp("2026-10-31")
SPLIT = pd.Timestamp("2024-01-01")
OB_START = pd.Timestamp("2023-01-01")
SPLIT_OB = pd.Timestamp("2025-01-01")
CM_START = pd.Timestamp("2013-01-01")
CM_LAST = pd.Timestamp("2026-05-23")
SPLIT_CM = pd.Timestamp("2020-01-01")
END_ENV = os.environ.get("R10_END")       # 自检未来函数时用：只读到这一天（含）为止
MIN_SNAP = 1000                           # 订单簿快照少于这么多的日子当作没有数据
FSUM = math.fsum
NAN = float("nan")


def _key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def qkey(ts):
    return ts.to_period("Q").start_time.strftime("%Y-%m-%d")


def _end(end):
    e = end or END_ENV
    return None if e is None else pd.Timestamp(e)


def isf(v):
    return v == v and v not in (float("inf"), float("-inf"))


def finite(a):
    return [float(v) for v in a if isf(v)]


def mean_sd(w):
    n = len(w)
    m = FSUM(w) / n
    return m, math.sqrt(FSUM([(a - m) * (a - m) for a in w]) / (n - 1))


def median(w):
    a = sorted(w)
    n = len(a)
    return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2


# ---------------- 统计（和前几轮同一份代码） ----------------

def nw_t(x, lags=10):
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


def net_returns(pos, ret, cost=FEE):
    held = np.concatenate([[0.0], pos[:-1]])
    return held * ret - cost * np.abs(pos - held)


def ols_alpha(y, x, lags=10):
    """y = α + β·x，返回 (α 日均, β, α 的 t 值)，标准误用 Newey-West（滞后 10）。只用加减乘除和开方。（和第十六轮同一份代码）"""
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
    z0, z1 = u, x * u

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
    i00, i01 = sxx2 / det, -sx / det
    v00 = i00 * (i00 * S00 + i01 * S01) + i01 * (i00 * S01 + i01 * S11)
    return a, b, a / math.sqrt(v00) if v00 > 0 else float("nan")


def alpha_fast(net, r):
    n = len(r)
    mr, mn = FSUM(r.tolist()) / n, FSUM(net.tolist()) / n
    dr = r - mr
    b = FSUM((dr * (net - mn)).tolist()) / FSUM((dr * dr).tolist())
    return mn - b * mr


def shift_ks(n, gap=180, seasonal=False):
    ks = range(gap, n - gap + 1)
    if seasonal:
        ks = [k for k in ks if abs(k - round(k / 365.25) * 365.25) > 60 or round(k / 365.25) == 0]
    return list(ks)


def shift_test(pos, ret, cost=FEE, gap=180, seasonal=False, full=False):
    """平移检验（和第九、十六轮相同）。seasonal=True：不用离 365.25 天整数倍 60 天以内的平移。"""
    p, r = np.asarray(pos, float), np.asarray(ret, float)
    n = len(p)

    def alpha(q):
        return alpha_fast(net_returns(q, r, cost), r)
    real = alpha(p)
    ks = shift_ks(n, gap, seasonal)
    al = np.array([alpha(np.roll(p, k)) for k in ks])
    pv = (float((al >= real).sum()) + 1.0) / (len(ks) + 1.0)
    return (pv, len(ks), real, al, ks) if full else (pv, len(ks))


# ---------------- 日线数据（48 个合约） ----------------

class Daily(object):
    pass


def load_daily(end=None):
    """日收盘价（永续）、日资金费、每天的币池。end：只读到这一天（含）为止。"""
    end = _end(end)
    P = pd.read_csv(os.path.join(DATA, "daily", "perp_close.csv.gz"), index_col=0, parse_dates=True)
    F = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True)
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
    X.U = U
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


def _frame(X, rows, hold):
    tr = pd.DataFrame(rows, columns=["sym", "d", "sig", "e", "x", "R_gross", "R_net", "fund", "early"])
    tr["t_e"] = X.ms[tr.e.values] if len(tr) else []
    tr["t_x"] = X.ms[tr.x.values] if len(tr) else []
    tr["hold"] = hold
    return tr


def controls_daily(X, tr, seed, W=30, gap=3, debug=None):
    """每笔配 20 笔随手进场：同一个币、同一个方向、同样拿多久；进场日从前后 W 天里抽，去掉前后 gap 天；
    只抽在币池里、拿满所需数据都在的日子；不放回。"""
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


# ---------------- B1：广度推力 ----------------

def breadth(X):
    """每天当季币池里上涨家数 ÷（上涨 + 下跌），和它的 10 天指数平均 e（没有更新的日子沿用前一天）。"""
    if not hasattr(X, "_br"):
        ratio = np.full(X.n, np.nan)
        for t in range(X.n):
            r = [float(X.R[t, X.col[s]]) for s in sorted(X.member[t]) if s in X.col and isf(X.R[t, X.col[s]])]
            a = sum(1 for v in r if v > 0)
            b = sum(1 for v in r if v < 0)
            if a + b > 0:
                ratio[t] = a / (a + b)
        X._br = ratio
    return X._br


def breadth_ema(X, alpha=2.0 / 11.0):
    ratio = breadth(X)
    E = np.full(X.n, np.nan)
    e = None
    for t in range(X.n):
        v = ratio[t]
        if isf(v):
            e = v if e is None else e + alpha * (v - e)
        if e is not None:
            E[t] = e
    return E


def run_b1(X, lo=0.40, hi=0.615, win=10, hold=30, late=0, cost_mult=1.0, **_):
    E = breadth_ema(X)
    rows = []
    busy = -1
    for t in range(win, X.n):
        if X.days[t] < START or not isf(E[t]) or not E[t] > hi:
            continue
        w = finite(E[t - win:t])
        if not w or not min(w) < lo:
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


# ---------------- 订单簿（OB1、OB2） ----------------

def load_book(days, end=None):
    """{合约: {档位: 每天的失衡 I（对齐到 days，没有的是 NaN）}}，档位 1、2、5。"""
    end = _end(end)
    pos = {d.strftime("%Y-%m-%d"): i for i, d in enumerate(days)}
    out = {}
    with open(os.path.join(DATA, "bookdepth_daily.csv")) as f:
        for r in csv.DictReader(f):
            i = pos.get(r["date"])
            if i is None or (end is not None and pd.Timestamp(r["date"]) > end):
                continue
            o = out.setdefault(r["sym"], {lv: np.full(len(days), np.nan) for lv in (1, 2, 5)})
            if int(r["n_snap"]) < MIN_SNAP:
                continue
            for lv in (1, 2, 5):
                b, a = float(r["b%d" % lv]), float(r["a%d" % lv])
                if b + a > 0:
                    o[lv][i] = (b - a) / (b + a)
    return out


def book_daily(X):
    if not hasattr(X, "_book"):
        X._book = load_book(X.days)
    return X._book


def run_ob2(X, thr=2.0, hold=3, late=0, cost_mult=1.0, **_):
    BK = book_daily(X)
    rows = []
    for s in ("BTCUSDT", "ETHUSDT"):
        I = BK[s][1]
        busy = -1
        for t in range(30, X.n):
            if X.days[t] < OB_START or not isf(I[t]):
                continue
            w = finite(I[t - 30:t])
            if len(w) < 20:
                continue
            mu, sd = mean_sd(w)
            if not sd > 0:
                continue
            z = (I[t] - mu) / sd
            d = 1 if z >= thr else (-1 if z <= -thr else 0)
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


# ---------------- 择时：BTC 现货（Binance，OB1）和 Coin Metrics 的 BTC 价格（M4、CNY） ----------------

class Series(object):
    pass


def load_spot(lo=OB_START, hi=LAST_DAY, end=None):
    end = _end(end)
    s = pd.read_csv(os.path.join(DATA, "btc_spot_daily.csv"), index_col=0, parse_dates=True).close
    s = s[(s.index >= lo - pd.Timedelta(days=1)) & (s.index <= hi)]
    if end is not None:
        s = s[s.index <= end]
    return _series(s, lo)


def load_cm(lo=CM_START, hi=CM_LAST, end=None):
    end = _end(end)
    s = pd.read_csv(os.path.join(DATA, "coinmetrics_btc_price.csv"), index_col=0, parse_dates=True).PriceUSD
    s = s[(s.index >= lo - pd.Timedelta(days=1)) & (s.index <= hi)]
    if end is not None:
        s = s[s.index <= end]
    return _series(s, lo)


def _series(s, lo):
    assert ((s.index[1:] - s.index[:-1]) == pd.Timedelta(days=1)).all(), "日期不连续"
    B = Series()
    P = s.values.astype(float)
    ret = np.full(len(P), np.nan)
    ret[1:] = P[1:] / P[:-1] - 1.0
    k = s.index >= lo
    B.days = s.index[k]
    B.P = P[k]
    B.ret = ret[k]
    B.n = len(B.P)
    return B


def pos_ob1(B, level=1, rel=False, avg=1, lag=0, end=None):
    """第 t 天收盘的仓位（第 t+1 天持有与否）。lag=1：用第 t−1 天的订单簿（压力测试）。"""
    I = load_book(B.days, end)["BTCUSDT"][level]
    pos = np.zeros(B.n)
    cur = 0.0
    for t in range(B.n):
        u = t - lag
        sig = None
        if u >= 0:
            if avg > 1:
                w = finite(I[max(0, u - avg + 1):u + 1])
                if len(w) >= 2:
                    sig = FSUM(w) / len(w) > 0
            elif isf(I[u]):
                if rel:
                    w = finite(I[max(0, u - 30):u])
                    if len(w) >= 20:
                        sig = I[u] > median(w)
                else:
                    sig = I[u] > 0
        if sig is not None:
            cur = 1.0 if sig else 0.0
        pos[t] = cur
    return pos


def load_m2():
    m = pd.read_csv(os.path.join(DATA, "m2_monthly.csv"), parse_dates=["month_end"])
    return [d.date() for d in m.month_end], [float(v) for v in m.m2]


def pos_m4(B, lag=70, back=3):
    ends, vals = load_m2()
    pos = np.zeros(B.n)
    j = -1
    for t, d in enumerate(B.days):
        day = d.date()
        while j + 1 < len(ends) and ends[j + 1] + datetime.timedelta(days=lag) <= day:
            j += 1
        if j - back >= 0:
            pos[t] = 1.0 if vals[j] > vals[j - back] else 0.0
    return pos


def load_cny():
    return [datetime.date.fromisoformat(l.strip()) for l in open(os.path.join(DATA, "cny_dates.csv")).read().split()[1:]]


def pos_cny(B, before=14, last=-1, late=0):
    """平时持有；春节前 before 天到春节后第 last 天（last=−1 就是到前 1 天）空仓。第 t 天收盘的仓位看第 t+1 天在不在空仓的区间里。"""
    C = load_cny()
    out = np.ones(B.n)
    for t, d in enumerate(B.days):
        x = (d + pd.Timedelta(days=1 - late)).date()
        for c in C:
            if c - datetime.timedelta(days=before) <= x <= c + datetime.timedelta(days=last):
                out[t] = 0.0
                break
    return out


# ---------------- FS1：1 小时 K 线和资金费结算 ----------------

class Hourly(object):
    pass


def load_hourly(end=None):
    """48 个合约的 1 小时 K 线（开盘时间、开盘价、收盘价）和每次资金费结算（整点、费率）。end：只读到这一天（含）为止。"""
    end = _end(end)
    lim = None if end is None else int((end + pd.Timedelta(days=1)).value // 10 ** 6)
    H = Hourly()
    H.o, H.c, H.t = {}, {}, {}
    for fn in sorted(os.listdir(os.path.join(DATA, "h1"))):
        s = fn.split(".")[0]
        t, o, c = [], [], []
        with gzip.open(os.path.join(DATA, "h1", fn), "rt") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                ts = int(r[0])
                if lim is not None and ts + H1 > lim:
                    continue
                t.append(ts)
                o.append(float(r[1]))
                c.append(float(r[4]))
        H.t[s] = t
        H.o[s] = dict(zip(t, o))
        H.c[s] = dict(zip(t, c))
    H.fund = {}
    with gzip.open(os.path.join(DATA, "funding_events.csv.gz"), "rt") as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            ts = int(r[1]) // H1 * H1
            if lim is not None and ts >= lim:
                continue
            H.fund.setdefault(r[0], []).append((ts, float(r[3])))
    for s in H.fund:
        H.fund[s].sort()
    U = json.load(open(os.path.join(DATA, "universe.json")))
    H.U = {k: frozenset(v) for k, v in U.items()}
    return H


def h_in_u(H, s, ts):
    d = pd.Timestamp(ts, unit="ms")
    return s in H.U.get(qkey(d), ())


def h_day(ts):
    return pd.Timestamp(ts // DAY_MS * DAY_MS, unit="ms")


def h_trade(H, s, d, te, nb, fund=0.0, cost_mult=1.0):
    """te：进场那根的开盘时间；nb：拿几根。返回 (毛收益（含资金费）, 净收益, 价格的涨跌部分, 平仓时刻)。"""
    tx = te + (nb - 1) * H1
    if te not in H.o[s] or tx not in H.c[s]:
        return None
    px = H.c[s][tx] / H.o[s][te] - 1.0
    gross = d * px - d * fund
    return gross, gross - 2 * FEE * cost_mult, d * px, tx + H1


def run_fs1(H, thr=0.0005, pre=1, post=1, late=0, cost_mult=1.0, **_):
    """上一次费率 ≥ thr → 在结算 H 前 pre 根 K 线开盘做空，拿到 H 之后第 post 根收盘（pre ≥ 1、post ≥ 1 才跨过结算、收这次的资金费）。"""
    rows = []
    lo_ms, hi_ms = int(START.value // 10 ** 6), int((LAST_DAY + pd.Timedelta(days=1)).value // 10 ** 6)
    for s in sorted(H.fund):
        if s not in H.o:
            continue
        ev = H.fund[s]
        busy = -1
        for k in range(1, len(ev)):
            T, r = ev[k]
            if ev[k - 1][1] < thr or not (lo_ms <= T < hi_ms) or not h_in_u(H, s, T):
                continue
            te = T - pre * H1 + late * H1
            nb = pre + post
            across = (te < T) and (te + nb * H1 > T)
            if te <= busy:
                continue
            q = h_trade(H, s, -1, te, nb, fund=r if across else 0.0, cost_mult=cost_mult)
            if q is None:
                continue
            if q[3] > hi_ms:
                continue
            rows.append((s, -1, T, te, q[3], q[0], q[1], q[2], nb, r if across else 0.0))
            busy = q[3] - H1
    tr = pd.DataFrame(rows, columns=["sym", "d", "T", "t_e", "t_x", "R_gross", "R_net", "R_px", "nb", "fund"])
    return tr


def controls_fs1(H, tr, seed, debug=None):
    """每笔配 20 笔随手进场：同一个币、同样做空、同样拿几根，进场那一根从前后 30 天里抽，去掉前后 48 小时；只比价格的涨跌。"""
    out = np.full(len(tr), np.nan)
    cnt = np.zeros(len(tr), int)
    for k, (s, te, nb) in enumerate(zip(tr.sym, tr.t_e, tr.nb)):
        te, nb = int(te), int(nb)
        ts = H.t[s]
        a, b = bisect.bisect_left(ts, te - 30 * DAY_MS), bisect.bisect_right(ts, te + 30 * DAY_MS)
        pool, val = [], []
        for u in ts[a:b]:
            if abs(u - te) <= 48 * H1 or not h_in_u(H, s, u):
                continue
            q = h_trade(H, s, -1, u, nb)
            if q is not None:
                pool.append(u)
                val.append(q[2])
        if not pool:
            continue
        rng = np.random.default_rng(_key("ctrlfs", seed, s, te, nb))
        pick = np.sort(rng.choice(len(pool), size=min(K_CTRL, len(pool)), replace=False))
        g = [val[i] for i in pick]
        out[k], cnt[k] = float(np.mean(g)), len(g)
        if debug is not None:
            debug.append(dict(k=k, u=[pool[i] for i in pick], g=g))
    return out, cnt
