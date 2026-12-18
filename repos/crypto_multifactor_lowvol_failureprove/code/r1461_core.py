"""第 1461 条：独立重写 DanyangDai2000/crypto-multifactor 的主线（不 import 原作者任何模块）。

规则照原仓库 config/strategy.yaml 与 portfolio/ledger.py 读出（见 事先登记_1461.md）：
- 币池：上月末判定，下月生效。月末已上线且未下架；到月末至少 180 根日 K；
  月末往前 30 天里日 K 至少 29 根；最近 30 根平均成交额 > 0。
  合格数 M < 15 空池；15 <= M < 30 全选；M >= 30 取成交额前 30。
- 打分：parkinson_30d、vol_30d、tail_count_30d（|日收益| > 20% 的天数，30 天）
  每天在全部合约上做 MAD 3 倍截断 + z 值（NaN 记 0），取负号；tail 权重 0.5；
  减去 1.0 × z(30 天累计资金费)（同样 MAD 截断，NaN 记 0）。
- 每 3 个交易日决策；K = min(10, 池内有效个数 // 3)，K < 5 沿用上一期；
  旧持仓在前 ceil(2K) 名内保留，空位按排名补；等权；只做多。
- t 日收盘出信号，t+1 日开盘成交；隔夜由旧仓承担，日内由新仓承担；
  成本 = 双边换手 × 单边费率（默认 0.09%）；资金费按持仓权重 × 当日资金费合计扣。
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

WINSOR_K = 3.0
TAIL_TH = 0.20
MAX_K, MIN_K, DENOM = 10, 5, 3


# ---------------------------------------------------------------- 读数据
def read_raw(raw_dir: Path):
    """返回 (raw K 线 dict[symbol] -> DataFrame(未清洗), 资金费长表)。"""
    kl = {}
    for p in sorted((raw_dir / "klines").glob("*.csv")):
        df = pd.read_csv(p, usecols=["ts", "open", "high", "low", "close", "volume", "quote_volume"])
        df["date"] = pd.to_datetime(df["ts"], unit="ms").dt.floor("D")
        kl[p.stem] = df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    fr = []
    for p in sorted((raw_dir / "funding").glob("*.csv")):
        f = pd.read_csv(p, usecols=["calc_time", "last_funding_rate"])
        f["symbol"] = p.stem
        fr.append(f)
    fund = pd.concat(fr, ignore_index=True)
    return kl, fund


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df[(df["close"] > 0) & (df["volume"] > 0) & (df["high"] >= df["low"])]
    df = df[(df["high"] >= df["close"]) & (df["high"] >= df["open"])
            & (df["low"] <= df["close"]) & (df["low"] <= df["open"])]
    return df


def panels(kl: dict, fund: pd.DataFrame):
    rows = []
    for s, df in kl.items():
        c = clean(df).copy()
        c["symbol"] = s
        rows.append(c)
    long = pd.concat(rows, ignore_index=True).drop_duplicates(["date", "symbol"])
    P = {k: long.pivot(index="date", columns="symbol", values=k).sort_index()
         for k in ("open", "high", "low", "close", "quote_volume")}
    f = fund.copy()
    f["date"] = pd.to_datetime(f["calc_time"], unit="ms").dt.floor("D")
    fd = f.groupby(["symbol", "date"])["last_funding_rate"].sum().reset_index()
    P["funding"] = fd.pivot(index="date", columns="symbol", values="last_funding_rate").sort_index()
    return P


# ---------------------------------------------------------------- 币池
def universe(kl: dict) -> dict:
    """生效月 'YYYY-MM' -> list[symbol]。只用原始 K 线（含零成交占位行），和原作者判定口径一致。"""
    info = {}
    for s, df in kl.items():
        d = df["date"].values.astype("datetime64[ns]")
        qv = df["quote_volume"].fillna(0).to_numpy(float)
        act = d[qv > 0]
        info[s] = (d, qv, d.min(), act.max() if len(act) else d.max())
    first = min(v[2] for v in info.values())
    last = max(v[3] for v in info.values())
    months = pd.period_range(pd.Timestamp(first).to_period("M"), pd.Timestamp(last).to_period("M"), freq="M")
    out = {}
    for per in months:
        me = np.datetime64(per.to_timestamp(how="end"), "ns")
        elig = []
        for s, (d, qv, ds, de) in info.items():
            if me < ds or me > de:
                continue
            pos = int(np.searchsorted(d, me, side="right"))
            if pos < 180:
                continue
            ps = int(np.searchsorted(d, me - np.timedelta64(30, "D"), side="right"))
            if pos - ps < 29:
                continue
            q30 = float(qv[pos - 30:pos].mean())
            if q30 <= 0:
                continue
            elig.append((q30, s))
        m = len(elig)
        eff = str(per + 1)
        if m < 15:
            out[eff] = []
        elif m < 30:
            out[eff] = sorted(s for _, s in elig)
        else:
            elig.sort(key=lambda x: -x[0])  # 同额按原顺序（文件名序），对应 rank(method="first")
            out[eff] = sorted(s for _, s in elig[:30])
    return out


# ---------------------------------------------------------------- 因子
def _wins_row(s: pd.Series) -> pd.Series:
    med = s.median()
    mad = (s - med).abs().median()
    if not np.isfinite(mad) or mad == 0:
        return s
    return s.clip(med - WINSOR_K * 1.4826 * mad, med + WINSOR_K * 1.4826 * mad)


def _z(df: pd.DataFrame, fill0: bool) -> pd.DataFrame:
    w = df.apply(_wins_row, axis=1)
    mu = w.mean(axis=1)
    sd = w.std(axis=1, ddof=0).replace(0.0, np.nan)
    z = w.sub(mu, axis=0).div(sd, axis=0)
    return z.fillna(0.0) if fill0 else z


def scores(P: dict) -> tuple[dict, pd.DataFrame]:
    close, high, low = P["close"], P["high"], P["low"]
    r1 = close.pct_change(fill_method=None)
    vol30 = r1.rolling(30).std(ddof=1)
    lhl = np.log(high / low)
    park = (lhl ** 2).rolling(30).mean().div(4 * np.log(2)).pow(0.5)
    tail = (r1.abs() > TAIL_TH).astype(float).rolling(30).sum()
    alpha = {"park": -_z(park, True), "vol": -_z(vol30, True), "tail": -_z(tail, True)}
    f30 = P["funding"].rolling(30).sum()
    fz = _z(f30, False)
    return alpha, fz


# ---------------------------------------------------------------- 组合
def targets(alpha: dict, fz: pd.DataFrame, uni: dict, dates: pd.DatetimeIndex,
            lam: float = 1.0, freq: int = 3, buffer: float = 2.0, side: str = "long") -> pd.DataFrame:
    syms = sorted({s for v in uni.values() for s in v})
    T = pd.DataFrame(0.0, index=dates, columns=syms)
    prev = pd.Series(0.0, index=syms)
    cur_l: list[str] = []
    cur_s: list[str] = []
    wts = {"park": 1.0, "vol": 1.0, "tail": 0.5}
    for i, t in enumerate(dates):
        if i % freq != 0:
            T.loc[t] = prev
            continue
        pool = sorted(uni.get(str(t.to_period("M")), []))
        if not pool:
            T.loc[t] = prev
            continue
        comp = None
        for k, w in wts.items():
            if t not in alpha[k].index:
                continue
            row = alpha[k].loc[t].reindex(pool).astype(float) * w
            comp = row if comp is None else comp + row
        if comp is None:
            T.loc[t] = prev
            continue
        if lam > 0 and t in fz.index:
            comp = comp - lam * fz.loc[t].reindex(pool).astype(float).fillna(0.0)
        comp = comp.replace([np.inf, -np.inf], np.nan).dropna()
        K = min(MAX_K, len(comp) // DENOM)
        if K < MIN_K:
            T.loc[t] = prev
            continue
        gate = int(math.ceil(K * buffer))
        ranked = list(comp.sort_values(ascending=False).index)
        keep = [s for s in ranked[:gate] if s in set(cur_l)][:K]
        hold_l = keep + [s for s in ranked if s not in set(keep)][:K - len(keep)]
        row = pd.Series(0.0, index=syms)
        if side == "long":
            row[hold_l] = 1.0 / len(hold_l)
        else:  # 多空中性：多前 K、空后 K，各占一半
            rr = ranked[::-1]
            keep_s = [s for s in rr[:gate] if s in set(cur_s)][:K]
            hold_s = keep_s + [s for s in rr if s not in set(keep_s)][:K - len(keep_s)]
            row[hold_l] = 0.5 / len(hold_l)
            row[hold_s] = row[hold_s] - 0.5 / len(hold_s)
            cur_s = hold_s
        T.loc[t] = row
        cur_l = hold_l
        prev = row
    return T


def backtest(T: pd.DataFrame, P: dict, dates: pd.DatetimeIndex, cost_rate: float = 0.0009,
             delay: int = 1) -> pd.DataFrame:
    pos = T.shift(delay).fillna(0.0)
    cols = list(pos.columns)
    op = P["open"].reindex(index=dates, columns=cols)
    cl = P["close"].reindex(index=dates, columns=cols)
    fu = P["funding"].reindex(index=dates, columns=cols).fillna(0.0)
    intra = (cl / op - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    gap = (op / cl.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    prev = pos.shift(1).fillna(0.0)
    gross = (pos * intra).sum(axis=1) + (prev * gap).sum(axis=1)
    turn = pos.diff().fillna(pos).abs().sum(axis=1)
    cost = turn * cost_rate
    fund = -(pos * fu).sum(axis=1)
    net = gross - cost + fund
    return pd.DataFrame({"gross": gross, "cost": cost, "funding": fund, "net": net,
                         "turnover": turn, "nav": (1 + net).cumprod()})


def ew_pool(P: dict, uni: dict, dates: pd.DatetimeIndex) -> pd.Series:
    """同池等权（收盘到收盘，不扣成本）：每天持有当月池子里的全部币。"""
    r = P["close"].pct_change(fill_method=None).reindex(dates)
    out = []
    for t in dates:
        pool = uni.get(str(t.to_period("M")), [])
        v = r.loc[t].reindex(pool).dropna()
        out.append(float(v.mean()) if len(v) else 0.0)
    return pd.Series(out, index=dates)


# ---------------------------------------------------------------- 统计
def nw_alpha(y: pd.Series, x: pd.Series | None, lags: int = 5) -> dict:
    """y = a (+ b x) + e，Newey-West 标准误；返回年化 a（×365）、t、b。x=None 时只检验均值。"""
    d = pd.concat([y, x], axis=1).dropna() if x is not None else y.dropna().to_frame()
    Y = d.iloc[:, 0].to_numpy()
    X = np.column_stack([np.ones(len(d))] + ([d.iloc[:, 1].to_numpy()] if x is not None else []))
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ Y
    e = Y - X @ b
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = Xe[L:].T @ Xe[:-L]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.diag(V))
    return {"alpha_ann": float(b[0] * 365), "t": float(b[0] / se[0]),
            "beta": float(b[1]) if len(b) > 1 else float("nan"), "n": int(len(d))}


def summ(net: pd.Series) -> dict:
    nav = (1 + net).cumprod()
    n = len(net)
    return {
        "start": str(net.index[0].date()), "end": str(net.index[-1].date()), "n_days": n,
        "total_ret": float(nav.iloc[-1] - 1),
        "ann_ret": float(nav.iloc[-1] ** (365 / n) - 1),
        "sharpe": float(net.mean() / net.std(ddof=1) * math.sqrt(365)),
        "max_dd": float((nav / nav.cummax() - 1).min()),
    }
