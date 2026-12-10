# -*- coding: utf-8 -*-
"""
第二十轮的模拟：持仓量骤降后做多（OI1）、月相（MOON1）、周一效应（DOW1）、月初效应（TOM1），
以及随手进场的对照、择时超额和周期内的随机相位检验。规则见《事先登记_第二十轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- OI1：信号日 t 要在 X.days 里有当天和前一天的持仓量、当天和前一天的收盘价；进场日 e = t（晚一天的压力测试 e = t + 1），
  要 e + 拿的天数 ≤ 2026-10-31 才做；同一个币上一笔平仓的那天（含）以前的信号不做。
- OI1：最后一个快照的持仓量是 0 的日子当作没有数据（BTCUSDT 2022-03-07、2024-07-10，ETHUSDT 2022-03-07）。这是第一次运行之后才发现的：
  这 3 天的持仓量记成 0，按“比前一天少 8% 以上”算成了 −100%，多出 3 笔假信号。改正前后的结果都写在结果报告里。
- 择时规则：仓位 pos[t] 表示第 t 天收盘以后拿着，也就是第 t+1 天的收益算不算；日历是事先知道的，最后一天的 pos 也按日历定。
- 换价格的压力测试用币安 BTCUSDT 永续合约的日收盘价，第一天的收益要用到前一天的收盘价，所以从 2020-01-02 起到 2026-10-31。
- ETH 的变体用 Coin Metrics 的 ETH 价格，2016-01-01 到 2026-05-23。
- 随机相位检验：周期按登记第 4 节切；首尾不完整的周期不挪；每个周期的挪动量从 0 到周期长度减 1 里均匀地抽，种子固定。
- 币在不在币池，看进场那天所在的季度（BTC、ETH 每个季度都在）。
- 窗口里的和、平均、标准差都用 math.fsum（结果是精确舍入的，和求和顺序、机器都无关）；收益只用加减乘除和开方。
"""
import csv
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
K_CTRL = 20
DAY_MS = 86400 * 1000
START = pd.Timestamp("2020-04-01")
LAST_DAY = pd.Timestamp("2026-10-31")
SPLIT = pd.Timestamp("2024-01-01")
CM_START = pd.Timestamp("2013-01-01")
CM_LAST = pd.Timestamp("2026-05-23")
SPLIT_CM = pd.Timestamp("2020-01-01")
ETH_START = pd.Timestamp("2016-01-01")
PERP_START = pd.Timestamp("2020-01-02")
OI_TH = 0.08
OI_HOLD = 7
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


# ---------------- OI1：持仓量骤降 ----------------

def load_oi(X):
    """{合约: 和 X.days 对齐的持仓量（币的个数）}；最后一个快照不在 23:00 UTC 以后、或者是 0 的日子记 NaN。"""
    out = {s: np.full(X.n, np.nan) for s in ("BTCUSDT", "ETHUSDT")}
    for r in csv.DictReader(open(os.path.join(DATA, "oi_daily.csv"))):
        d = pd.Timestamp(r["date"])
        i = X.i_of.get(d)
        if i is None or r["sym"] not in out:
            continue
        if int(r["last_time"][11:13]) >= 23 and float(r["oi"]) > 0:
            out[r["sym"]][i] = float(r["oi"])
    return out


def oi_signal(X, O, s, t, th):
    j = X.col[s]
    o = O[s]
    if t < 1 or not (isf(o[t]) and isf(o[t - 1]) and isf(X.P[t, j]) and isf(X.P[t - 1, j])):
        return False
    return o[t] / o[t - 1] - 1.0 <= -th and X.P[t, j] < X.P[t - 1, j]


def run_oi1(X, th=OI_TH, hold=OI_HOLD, late=0, cost_mult=1.0, **_):
    O = load_oi(X)
    last = X.i_of.get(LAST_DAY, X.n - 1)
    rows = []
    for s in ("BTCUSDT", "ETHUSDT"):
        busy = -1
        for t in range(1, X.n):
            if not oi_signal(X, O, s, t, th):
                continue
            e = t + late
            if e + hold > last or e <= busy or not in_u(X, s, e):
                continue
            r = trade_daily(X, s, 1, e, hold, cost_mult)
            if r is None:
                continue
            rows.append((s, 1, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
            busy = r[2]
    return _frame(X, rows, hold)


# ---------------- 择时：价格序列 ----------------

class Series(object):
    pass


def _make(s, lo):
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


def load_cm(coin="btc", lo=None, hi=CM_LAST, end=None):
    """Coin Metrics 的每日价格：coin='btc'（2013-01-01 起）或 'eth'（2016-01-01 起）。"""
    end = _end(end)
    lo = lo or (CM_START if coin == "btc" else ETH_START)
    s = pd.read_csv(os.path.join(DATA, "coinmetrics_%s_price.csv" % coin), index_col=0, parse_dates=True).PriceUSD
    s = s[(s.index >= lo - pd.Timedelta(days=1)) & (s.index <= hi)]
    if end is not None:
        s = s[s.index <= end]
    return _make(s, lo)


def load_perp(sym="BTCUSDT", lo=PERP_START, hi=LAST_DAY, end=None):
    """币安永续合约的日收盘价（换价格的压力测试）。"""
    end = _end(end)
    s = pd.read_csv(os.path.join(DATA, "daily", "perp_close.csv.gz"), index_col=0, parse_dates=True)[sym]
    s = s[(s.index >= lo - pd.Timedelta(days=1)) & (s.index <= hi)]
    if end is not None:
        s = s[s.index <= end]
    assert s.notna().all()
    return _make(s, lo)


# ---------------- 日历 ----------------

def moon_days():
    """(新月的 UTC 日期列表, 满月的 UTC 日期列表)，来自 data/moon_phases.csv（moon.py 算的）。"""
    nm, fm = [], []
    for r in csv.DictReader(open(os.path.join(DATA, "moon_phases.csv"))):
        d = datetime.date.fromisoformat(r["utc"][:10])
        (nm if r["phase"] == "new" else fm).append(d)
    return nm, fm


def _month_first(d):
    return d.replace(day=1)


def _tom_offset_days(first, a, b):
    """以 first（某个月的 1 日）为准：偏移 −1 是上个月的最后一天、+1 是 1 日；没有 0。"""
    out = []
    for q in range(a, b + 1):
        if q < 0:
            out.append(first + datetime.timedelta(days=q))
        elif q > 0:
            out.append(first + datetime.timedelta(days=q - 1))
    return out


def held_set(kind, lo, hi, **kw):
    """登记的规则持有哪些天（datetime.date 的集合），覆盖 lo − 40 天到 hi + 40 天。"""
    lo, hi = lo - datetime.timedelta(days=40), hi + datetime.timedelta(days=40)
    out = set()
    if kind == "moon":
        nm, fm = moon_days()
        centers = nm if kw.get("center", "new") == "new" else fm
        a, b = kw.get("a", -7), kw.get("b", 7)
        for c in centers:
            for q in range(a, b + 1):
                out.add(c + datetime.timedelta(days=q))
        if kw.get("invert"):
            d, allx = lo, set()
            while d <= hi:
                allx.add(d)
                d += datetime.timedelta(days=1)
            out = allx - out
    elif kind == "dow":
        wd = set(kw.get("wd", (0,)))
        d = lo
        while d <= hi:
            if d.weekday() in wd:
                out.add(d)
            d += datetime.timedelta(days=1)
    elif kind == "tom":
        a, b = kw.get("a", -1), kw.get("b", 3)
        m = _month_first(lo)
        while m <= hi:
            out.update(_tom_offset_days(m, a, b))
            m = (m + datetime.timedelta(days=32)).replace(day=1)
    else:
        raise ValueError(kind)
    return {d for d in out if lo <= d <= hi}


def pos_calendar(B, held):
    """pos[t] = 第 t+1 天在不在持有的日子里（日历事先知道，最后一天也按日历定）。"""
    pos = np.zeros(B.n)
    for t, d in enumerate(B.days):
        if (d.date() + datetime.timedelta(days=1)) in held:
            pos[t] = 1.0
    return pos


def cycles(kind, days_ext):
    """把 days_ext（datetime.date 的列表，连续）切成周期：[(起点下标, 长度, 是否完整)]。"""
    if kind == "dow":
        key = [d - datetime.timedelta(days=d.weekday()) for d in days_ext]
        full_len = lambda k: 7
    elif kind == "tom":
        def k_of(d):
            nxt = d + datetime.timedelta(days=1)
            if nxt.day == 1:
                return d
            return d.replace(day=1) - datetime.timedelta(days=1)
        key = [k_of(d) for d in days_ext]

        def full_len(k):
            nxt_first = k + datetime.timedelta(days=1)
            nn = (nxt_first + datetime.timedelta(days=32)).replace(day=1)
            return (nn - nxt_first).days
    elif kind == "moon":
        nm, _ = moon_days()
        starts = [c - datetime.timedelta(days=7) for c in nm]
        import bisect
        key = []
        for d in days_ext:
            i = bisect.bisect_right(starts, d) - 1
            key.append(starts[i])
        nxt = {starts[i]: (starts[i + 1] - starts[i]).days for i in range(len(starts) - 1)}
        full_len = lambda k: nxt[k]
    else:
        raise ValueError(kind)
    out = []
    i = 0
    n = len(days_ext)
    while i < n:
        j = i
        while j + 1 < n and key[j + 1] == key[i]:
            j += 1
        L = j - i + 1
        out.append((i, L, L == full_len(key[i]) and days_ext[i] == key[i]))
        i = j + 1
    return out


def phase_test(B, kind, held, seed, n_perm=1999, cost=FEE, full=False):
    """周期内的随机相位检验（登记第 4 节）。返回 (p, 次数)。"""
    days_ext = [d.date() for d in B.days] + [B.days[-1].date() + datetime.timedelta(days=1)]
    h = np.array([1.0 if d in held else 0.0 for d in days_ext])
    cyc = cycles(kind, days_ext)
    ret = B.ret

    def alpha_of(hh):
        pos = hh[1:]
        return alpha_fast(net_returns(pos, ret, cost), ret)
    real = alpha_of(h)
    rng = np.random.default_rng(_key("phase", seed, kind))
    al = np.empty(n_perm)
    for b in range(n_perm):
        hh = h.copy()
        for (i, L, ok) in cyc:
            if ok:
                o = int(rng.integers(0, L))
                if o:
                    hh[i:i + L] = np.roll(h[i:i + L], o)
        al[b] = alpha_of(hh)
    pv = (float((al >= real).sum()) + 1.0) / (n_perm + 1.0)
    return (pv, n_perm, real, al) if full else (pv, n_perm)
