# -*- coding: utf-8 -*-
"""
第十九轮的模拟：美联储净流动性（NL1）、链上手续费创一年新高就做空（FE）、USDT 市占率（UD1）、稳定币供给比率（SSR1），
以及随手进场的对照、择时超额和平移检验。规则见《事先登记_第十九轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- 择时规则的区间：NL1 从 2013-01-01 起；UD1 从 2019-02-20 起、SSR1 从 2019-07-20 起（主规则第一个有平均值的日子），都到 2026-05-23。
  邻近变体和压力测试用同样的日子；平均值还没有的日子空仓。
- FE：第 t−7 到 t−1 天的手续费要 7 天都有值；一年的窗口里至少 329 个值（90 天的变体至少 81 个）；BTC、ETH 的信号各自不重叠。
- 币在不在币池，看进场那天所在的季度（BTC、ETH 每个季度都在）。
- 窗口里的和、平均、标准差都用 math.fsum（结果是精确舍入的，和求和顺序、机器都无关）；只用加减乘除和开方。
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
UD_START = pd.Timestamp("2019-02-20")
SSR_START = pd.Timestamp("2019-07-20")
SPLIT_19 = pd.Timestamp("2023-01-01")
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


# ---------------- CM 的每日数据 ----------------

def _cm_index(end):
    idx = pd.date_range("2013-01-01", CM_LAST, freq="D")
    end = _end(end)
    return idx if end is None else idx[idx <= end]


def cm_fee_usd(coin, end=None):
    """每天的手续费（美元）= FeeTotNtv × PriceUSD，对齐到 2013-01-01 起的每一天。"""
    f = pd.read_csv(os.path.join(DATA, "cm_fees.csv"), index_col=0, parse_dates=True)
    idx = _cm_index(end)
    v = (f["%s_fee_ntv" % coin] * f["%s_price" % coin]).reindex(idx)
    return idx, v.values.astype(float)


def fee_avg_and_high(coin, avg=7, look=365, need=None, end=None):
    """A_t = 第 t−avg 到 t−1 天的平均（要 avg 天都有值）；hi_t = A_t 不低于第 t−look 到 t−1 天的每一个 A（至少 need 个值）。"""
    idx, v = cm_fee_usd(coin, end)
    n = len(v)
    need = need or int(math.ceil(0.9 * look))
    A = np.full(n, np.nan)
    for t in range(avg, n):
        w = v[t - avg:t]
        if all(isf(x) for x in w):
            A[t] = FSUM([float(x) for x in w]) / avg
    hi = np.zeros(n, bool)
    for t in range(n):
        if not isf(A[t]):
            continue
        w = finite(A[max(0, t - look):t])
        if len(w) >= need and A[t] >= max(w):
            hi[t] = True
    return idx, hi


def run_fe(X, avg=7, look=365, hold=30, late=0, cost_mult=1.0, **_):
    rows = []
    need = int(math.ceil(0.9 * look))
    for coin, s in (("btc", "BTCUSDT"), ("eth", "ETHUSDT")):
        idx, hi = fee_avg_and_high(coin, avg, look, need)
        sig = {d: True for d, h in zip(idx, hi) if h}
        busy = -1
        for t in range(X.n):
            d = X.days[t]
            if d < START or d > CM_LAST + pd.Timedelta(days=1) or not sig.get(d, False):
                continue
            e = t + late
            if e >= X.n or e <= busy or not in_u(X, s, e):
                continue
            r = trade_daily(X, s, -1, e, hold, cost_mult)
            if r is None:
                continue
            rows.append((s, -1, t, e, r[2], r[0], r[1], r[3], int(r[2] < e + hold)))
            busy = r[2]
    return _frame(X, rows, hold)


# ---------------- 择时：Coin Metrics 的 BTC 价格 ----------------

class Series(object):
    pass


def load_cm(lo=CM_START, hi=CM_LAST, end=None):
    end = _end(end)
    s = pd.read_csv(os.path.join(DATA, "coinmetrics_btc_price.csv"), index_col=0, parse_dates=True).PriceUSD
    s = s[(s.index >= lo - pd.Timedelta(days=1)) & (s.index <= hi)]
    if end is not None:
        s = s[s.index <= end]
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


def load_fed():
    rows = list(csv.DictReader(open(os.path.join(DATA, "fed_liquidity_weekly.csv"))))
    return [(datetime.date.fromisoformat(r["wednesday"]), float(r["total_assets"]) - float(r["tga"]) - float(r["rrp"]), float(r["total_assets"])) for r in rows]


def pos_nl1(B, back=4, ma=None, assets_only=False, lag=2):
    W = load_fed()
    col = 2 if assets_only else 1
    pos = np.zeros(B.n)
    j = -1
    for t, d in enumerate(B.days):
        day = d.date()
        while j + 1 < len(W) and W[j + 1][0] + datetime.timedelta(days=lag) <= day:
            j += 1
        if ma:
            if j - ma + 1 >= 0:
                pos[t] = 1.0 if W[j][col] > FSUM([W[k][col] for k in range(j - ma + 1, j + 1)]) / ma else 0.0
        elif j - back >= 0:
            pos[t] = 1.0 if W[j][col] > W[j - back][col] else 0.0
    return pos


def _ratio_series(kind, end=None):
    """{日期: 值}：kind='ud'：USDT 市占率；'ud2'：(USDT+USDC) 市占率；'ssr'：BTC 市值 ÷ (USDT+USDC)；'ssr1'：BTC ÷ USDT。从 2019-01-01 起。"""
    end = _end(end)
    out = {}
    if kind in ("ud", "ud2"):
        u = {r["date"]: r for r in csv.DictReader(open(os.path.join(DATA, "usdt_dominance.csv")))}
        c = {r["date"]: r for r in csv.DictReader(open(os.path.join(DATA, "ssr_daily.csv")))}
        for d, r in u.items():
            if d < "2019-01-01" or (end is not None and pd.Timestamp(d) > end):
                continue
            num = float(r["usdt_cap"])
            if kind == "ud2":
                x = c.get(d)
                if x is None or not x["usdc_cap"]:
                    continue
                num = num + float(x["usdc_cap"])
            out[d] = num / float(r["total_cap"])
    else:
        for r in csv.DictReader(open(os.path.join(DATA, "ssr_daily.csv"))):
            d = r["date"]
            if d < "2019-01-01" or (end is not None and pd.Timestamp(d) > end) or not r["usdc_cap"]:
                continue
            den = float(r["usdt_cap"]) + (0.0 if kind == "ssr1" else float(r["usdc_cap"]))
            out[d] = float(r["btc_cap"]) / den
    return out


def pos_below_ma(B, kind, k, lag=1, end=None):
    """第 t 天收盘：第 t−lag 天的值低于第 t−lag−k+1 到 t−lag 天的平均（k 天都要有值）→ 持有。"""
    S = _ratio_series(kind, end)
    pos = np.zeros(B.n)
    for t, d in enumerate(B.days):
        ds = [(d - pd.Timedelta(days=lag + q)).strftime("%Y-%m-%d") for q in range(k)]
        w = [S.get(x) for x in ds]
        if any(v is None for v in w):
            continue
        pos[t] = 1.0 if w[0] < FSUM(w) / k else 0.0
    return pos
