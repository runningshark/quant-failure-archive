# -*- coding: utf-8 -*-
"""第一百零九轮（第 397–399 条）：现货带动还是合约带动。规则见 事先登记_第一百零九轮.md。
用法：python r109.py count（只数个数）；python r109.py（算结果）。NORM = True 时净额先除以各自之前 720 根绝对值的平均（见登记后改动）。"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
COINS = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LINK", "LTC", "SOL", "AVAX"]
HURDLE, FEE, SPLIT, HOLD, W = 3.88, 0.001, pd.Timestamp("2024-01-01"), 24, 720
NORM = os.path.exists(os.path.join(HERE, "NORM"))
_C = {}


def load(coin):
    if coin in _C: return _C[coin]
    s = pd.read_csv(os.path.join(D, "spot_%sUSDT.csv.gz" % coin)).set_index("t"); p = pd.read_csv(os.path.join(D, "perp_%sUSDT.csv.gz" % coin)).set_index("t")
    x = p.join(s[["qv", "tbq"]].rename(columns={"qv": "sqv", "tbq": "stbq"}), how="inner").sort_index()
    x["ts"] = pd.to_datetime(x.index, unit="ms"); x = x.reset_index(drop=True)
    x["ns"] = 2 * x.stbq - x.sqv; x["np_"] = 2 * x.tbq - x.qv; x["ret"] = x.c / x.o - 1
    x["sd"] = x.ret.rolling(W).std().shift(1)
    for k in ("ns", "np_"):
        a = x[k].abs(); x[k + "_med"] = a.rolling(W).median().shift(1); x[k + "_q75"] = a.rolling(W).quantile(0.75).shift(1); x[k + "_mean"] = a.rolling(W).mean().shift(1)
    _C[coin] = x; return x


def signals(coin, kind, ratio=1.5, div_q="med"):
    """返回 [(信号根位置, 方向)]。"""
    x = load(coin); ns, npp = x.ns.values, x.np_.values
    if NORM: a, b = ns / x.ns_mean.values, npp / x.np__mean.values
    else: a, b = ns, npp
    ok = np.arange(len(x)) >= W + 1; big = (np.abs(x.ret.values) >= 1.5 * x.sd.values) & ok; d = np.sign(x.ret.values)
    if kind == "SL1": m = big & (np.abs(a) >= ratio * np.abs(b)) & (np.sign(ns) == d) & (d != 0); side = d
    elif kind == "PL1": m = big & (np.abs(b) >= ratio * np.abs(a)) & (np.sign(npp) == d) & (d != 0); side = -d
    elif kind == "DV1":
        m = ok & (np.sign(ns) * np.sign(npp) < 0) & (np.abs(ns) >= x["ns_" + div_q].values) & (np.abs(npp) >= x["np__" + div_q].values); side = np.sign(ns)
    elif kind == "ALL_WITH": m = big & (d != 0); side = d
    elif kind == "ALL_FADE": m = big & (d != 0); side = -d
    return [(int(i), float(side[i])) for i in np.where(m)[0]]


def trades(kind, hold=HOLD, delay=0, fee=FEE, **kw):
    rows = []
    for coin in COINS:
        x = load(coin); o, c, ts = x.o.values, x.c.values, x.ts; n = len(x); busy = -1
        for i, sd in signals(coin, kind, **kw):
            e = i + 1 + delay; k = e + hold - 1
            if e <= busy or k >= n: continue
            if (ts.iloc[k] - ts.iloc[e]) != pd.Timedelta(hours=hold - 1): continue      # 中间缺 K 线的不要
            rows.append(dict(coin=coin, i=i, entry=ts.iloc[e], side=sd, pe=o[e], px=c[k], net=sd * (c[k] / o[e] - 1) - 2 * fee)); busy = k
    return pd.DataFrame(rows)


def wk_t(T):
    if len(T) < 2: return float("nan"), float("nan")
    x = T.net.values; m = x.mean(); g = pd.Series(x - m).groupby(pd.PeriodIndex(T.entry, freq="W").values).sum().values; G = len(g)
    v = (g ** 2).sum() / len(x) ** 2 * G / max(G - 1, 1); return m, m / math.sqrt(v) if v > 0 else float("nan")


SPEC = {"SL1": 397, "PL1": 398, "DV1": 399}


def evaluate(k):
    T = trades(k); m, t = wk_t(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = wk_t(tr); mte, tte = wk_t(te); _, tc = wk_t(trades(k, fee=2 * FEE))
    v4 = ("背离门槛 75% 分位", dict(div_q="q75")) if k == "DV1" else ("带动倍数 2 倍", dict(ratio=2.0))
    var = {"持有 6 根": wk_t(trades(k, hold=6)), "持有 72 根": wk_t(trades(k, hold=72)), "晚一根进场": wk_t(trades(k, delay=1)), v4[0]: wk_t(trades(k, **v4[1]))}
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "两段 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v[0] > 0 for v in var.values())}
    return dict(no=SPEC[k], norm=NORM, n=len(T), coins=int(T.coin.nunique()), start=str(T.entry.min()), end=str(T.entry.max()), mean=m, t=t, win=float((T.net > 0).mean()), long_share=float((T.side > 0).mean()),
                n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc,
                by_year={str(y): [int(len(g)), float(g.net.mean())] for y, g in T.groupby(T.entry.dt.year)},
                variants={a: dict(mean=b[0], t=b[1]) for a, b in var.items()}, checks={a: bool(b) for a, b in ch.items()},
                verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败")), T


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in SPEC:
            raw = sum(len(signals(c, k)) for c in COINS); T = trades(k)
            print(SPEC[k], k, "NORM" if NORM else "RAW", "信号 %d 个，不重叠的交易 %d 笔（训练段 %d、验证段 %d）" % (raw, len(T), (T.entry < SPLIT).sum() if len(T) else 0, (T.entry >= SPLIT).sum() if len(T) else 0), flush=True)
        return
    R = {}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "trades109_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], "n", o["n"], "每笔 %.3f%%（t %.2f）" % (o["mean"] * 100, o["t"]), "胜率 %.0f%%" % (o["win"] * 100), "前/后 t %.2f/%.2f" % (o["t_train"], o["t_test"]), "成本×2 t %.2f" % o["t_cost2"],
              {a: (round(b["mean"] * 100, 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    R["_control"] = {}
    for k in ("ALL_WITH", "ALL_FADE"):
        T = trades(k); m, t = wk_t(T); R["_control"][k] = dict(n=len(T), mean=m, t=t); print("对照", k, len(T), "%.3f%%（t %.2f）" % (m * 100, t))
    json.dump(R, open(os.path.join(HERE, "results109.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
