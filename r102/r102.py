# -*- coding: utf-8 -*-
"""第一百零二轮（第 375–376 条）：币安上币。规则见《事先登记_第一百零二轮.md》。用法：python3 r102.py [count]"""
import glob, json, math, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE, SPLIT, LAST = 0.001, 3.85, pd.Timestamp("2025-01-01"), pd.Timestamp("2026-10-31")
DAY = pd.Timedelta(days=1)
_K, _F = {}, {}


def kl(s):
    if s not in _K:
        fs = sorted(glob.glob(os.path.join(D, "um1d", s + "_*.csv")))
        if not fs: _K[s] = None
        else:
            x = pd.concat([pd.read_csv(f) for f in fs]); x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
            x.index = pd.DatetimeIndex(pd.to_datetime(x.t.astype(np.int64), unit="ms")).normalize(); _K[s] = x[~x.index.duplicated()].sort_index()
    return _K[s]


def fund(s):
    if s not in _F:
        fs = sorted(glob.glob(os.path.join(D, "fund", s + "_*.csv")))
        x = pd.concat([pd.read_csv(f) for f in fs]) if fs else pd.DataFrame(columns=["t", "rate"])
        x = x[pd.to_numeric(x.t, errors="coerce").notna()]
        _F[s] = pd.Series(x.rate.astype(float).values, pd.to_datetime(x.t.astype(np.int64), unit="ms")).sort_index()
    return _F[s]


def short_trade(s, d_in, d_out, fee=FEE):
    """d_in 当天收盘开空、d_out 当天收盘平（日线收盘 = 第二天 00:00 UTC）。返回净收益或 None（缺数据）。"""
    k = kl(s)
    if k is None or d_in not in k.index or d_out not in k.index or d_out > LAST: return None
    pin, pout = k.c[d_in], k.c[d_out]
    hold = k.loc[d_in + DAY:d_out]
    if len(hold) < (d_out - d_in).days: return None                      # 中间缺日线
    if (hold.h >= 2 * pin).any(): return dict(net=-1.0 - fee, gross=-1.0, fund=0.0, liq=True)
    t0, t1 = d_in + DAY, d_out + DAY
    f = fund(s); fs = float(f[(f.index > t0) & (f.index < t1)].sum())
    g = -(pout / pin - 1)
    return dict(net=g + fs - 2 * fee, gross=g, fund=fs, liq=False)


def events():
    fr = json.load(open(os.path.join(D, "firsts.json")))
    pf = {s: kl(s).index[0] if kl(s) is not None else None for s in fr["perp_first"]}
    ls, nl = [], []
    for s, d in fr["spot_first"].items():
        if not d or pf.get(s) is None: continue
        d = pd.Timestamp(d)
        if pf[s] <= d - 7 * DAY: ls.append((s, d))
    for s, p in pf.items():
        if p is not None and p >= pd.Timestamp("2020-02-01"): nl.append((s, p))      # Vision 的永续日线从 2020-01 开始，2020-01 第一根的是 2019 年就上线的（数个数时发现，没看收益）
    return ls, nl


def run(kind, hold=7, late=0, fee=FEE):
    ls, nl = events(); rows = []
    for s, d in (ls if kind == "LS1" else nl):
        a = d + ((0 if kind == "LS1" else 1) + late) * DAY; b = a + hold * DAY
        r = short_trade(s, a, b, fee)
        if r: rows.append(dict(sym=s, entry=a, exit=b, **r))
    return pd.DataFrame(rows)


def ct(x, wk):
    """平均值和按周聚类的 t。"""
    x = np.asarray(x, float); n = len(x)
    if n < 3: return float("nan"), float("nan")
    m = x.mean(); u = pd.Series(x - m).groupby(np.asarray(wk)).sum().values; G = len(u)
    se = math.sqrt((u ** 2).sum() * G / (G - 1)) / n
    return float(m), float(m / se) if se > 0 else float("nan")


def evaluate(kind):
    base_hold = 7 if kind == "LS1" else 6
    T = run(kind, hold=base_hold); wk = T.entry.dt.to_period("W")
    m, t = ct(T.net, wk); tr = T.entry < SPLIT
    m1, t1 = ct(T.net[tr], wk[tr]); m2, t2 = ct(T.net[~tr], wk[~tr])
    T2 = run(kind, hold=base_hold, fee=2 * FEE); mc, tc = ct(T2.net, T2.entry.dt.to_period("W"))
    V = {}
    for lab, kw in [("持有 3 天", dict(hold=3)), ("持有 14 天", dict(hold=14)), ("晚一天开仓", dict(hold=base_hold, late=1))]:
        X = run(kind, **kw); V[lab] = dict(n=len(X), mean=ct(X.net, X.entry.dt.to_period("W"))[0], t=ct(X.net, X.entry.dt.to_period("W"))[1])
    o = dict(id=kind, n=len(T), mean=m, t=t, median=float(T.net.median()), win=float((T.net > 0).mean()), liq=int(T.liq.sum()), gross=float(T.gross.mean()), fund=float(T.fund.mean()),
             n_train=int(tr.sum()), mean_train=m1, t_train=t1, n_test=int((~tr).sum()), mean_test=m2, t_test=t2, mean_cost2=mc, t_cost2=tc, variants=V,
             by_year={int(y): [int(len(g)), float(g.net.mean())] for y, g in T.groupby(T.entry.dt.year)}, start=str(T.entry.min().date()), end=str(T.exit.max().date()))
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "训练、验证 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v["mean"] > 0 for v in V.values())}
    o["checks"] = {a: bool(b) for a, b in ch.items()}
    o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (t >= 2 and m1 > 0 and m2 > 0) else "失败")
    return o, T


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        ls, nl = events(); print("375 现货上币事件", len(ls), "；376 新永续", len(nl))
        for k in ("LS1", "NL1"):
            T = run(k, hold=7 if k == "LS1" else 6); print(k, "能算的", len(T), "年份", T.entry.dt.year.value_counts().sort_index().to_dict())
        sys.exit()
    R = {}
    for k, no in (("LS1", 375), ("NL1", 376)):
        o, T = evaluate(k); o["no"] = no; R[k] = o; T.to_csv(os.path.join(HERE, "trades102_%s.csv" % k), index=False)
        print(no, k, o["verdict"], {a: (round(b, 4) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "by_year", "checks")}, flush=True)
        print("   变体", {a: (b["n"], round(b["mean"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, "\n   分年", o["by_year"])
    json.dump(R, open(os.path.join(HERE, "results102.json"), "w"), ensure_ascii=False, indent=1, default=str)
