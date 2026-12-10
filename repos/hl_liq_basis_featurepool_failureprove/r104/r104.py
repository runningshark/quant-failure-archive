# -*- coding: utf-8 -*-
"""第一百零四轮（第 379–380 条）：Hyperliquid 大爆仓之后反着做。规则见 事先登记_第一百零四轮.md。
用法：python r104.py count（只数事件个数）；python r104.py（算结果）"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
sys.path.insert(0, HERE); from dl104 import sym
HURDLE, FEE, SPLIT = 3.86, 0.001, pd.Timestamp("2025-04-24")
SPEC = {"LB1": (379, "A", 1), "SB1": (380, "B", -1)}
_K = {}


def kl(s):
    if s not in _K:
        p = os.path.join(D, "k1m", s + ".csv.gz")
        _K[s] = pd.read_csv(p).set_index("t").o if os.path.exists(p) else None
    return _K[s]


def events(side, th=250_000, gap=60):
    d = pd.read_csv(os.path.join(D, "liquidation_events.csv.gz"), usecols=["time", "coin", "side", "notional_usd"])
    d = d[d.side == side]; d["w"] = (d.time // 300_000) * 300_000
    g = d.groupby(["coin", "w"]).notional_usd.sum().reset_index(); g = g[g.notional_usd >= th].sort_values(["coin", "w"])
    out = []
    for c, x in g.groupby("coin"):
        last = None
        for w, n in zip(x.w, x.notional_usd):
            e = w + 300_000
            if last is not None and e - last < gap * 60_000: continue
            last = e; out.append((c, e, n))
    return pd.DataFrame(out, columns=["coin", "entry_ms", "notional"])


def trades(side, sign, th=250_000, hold=60, delay=0, fee=FEE):
    E = events(side, th); rows = []
    for c, e, n in zip(E.coin, E.entry_ms, E.notional):
        k = kl(sym(c))
        if k is None: continue
        t0 = e + delay * 60_000; t1 = t0 + hold * 60_000
        if t0 not in k.index or t1 not in k.index: continue
        pe, px = float(k[t0]), float(k[t1])
        rows.append(dict(coin=c, sym=sym(c), entry=pd.Timestamp(t0, unit="ms"), notional=n, pe=pe, px=px, net=sign * (px / pe - 1) - 2 * fee))
    return pd.DataFrame(rows), len(E)


def ct(T):
    """平均值和按日聚类的 t。"""
    if len(T) < 2: return float("nan"), float("nan")
    x = T.net.values; m = x.mean(); day = T.entry.dt.floor("D").values
    s = pd.Series(x - m).groupby(day).sum().values; G = len(s)
    v = (s ** 2).sum() / len(x) ** 2 * G / max(G - 1, 1)
    return m, m / math.sqrt(v) if v > 0 else float("nan")


def evaluate(k):
    no, side, sign = SPEC[k]; T, nev = trades(side, sign)
    m, t = ct(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = ct(tr); mte, tte = ct(te)
    _, tc = ct(trades(side, sign, fee=2 * FEE)[0])
    var = {"门槛 100 万美元": ct(trades(side, sign, th=1_000_000)[0]), "持有 15 分钟": ct(trades(side, sign, hold=15)[0]),
           "持有 4 小时": ct(trades(side, sign, hold=240)[0]), "晚 1 分钟开仓": ct(trades(side, sign, delay=1)[0])}
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v[0] > 0 for v in var.values())}
    verdict = "通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败")
    o = dict(no=no, events=nev, n=len(T), coins=int(T.coin.nunique()), days=int(T.entry.dt.floor("D").nunique()), start=str(T.entry.min()), end=str(T.entry.max()),
             mean=m, t=t, win=float((T.net > 0).mean()), median=float(T.net.median()), n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc,
             variants={a: dict(mean=b[0], t=b[1]) for a, b in var.items()}, checks={a: bool(b) for a, b in ch.items()}, verdict=verdict,
             top_days=T.groupby(T.entry.dt.date).net.agg(["size", "sum"]).sort_values("sum", key=abs, ascending=False).head(5).reset_index().astype(str).values.tolist(),
             mean_ex_btc_eth=float(T[~T.coin.isin(["BTC", "ETH"])].net.mean()))
    return o, T


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, (no, side, sign) in SPEC.items():
            E = events(side); T, _ = trades(side, sign)
            print(no, k, "事件 %d（%d 个币），有币安价格能算的 %d（%d 个币，%d 天），训练段 %d、验证段 %d" % (len(E), E.coin.nunique(), len(T), T.coin.nunique(), T.entry.dt.floor("D").nunique(), (T.entry < SPLIT).sum(), (T.entry >= SPLIT).sum()))
            print("   没价格的币：", sorted(set(E.coin) - set(T.coin))[:30])
        return
    R = {}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "trades104_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], {a: (round(b, 4) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "checks", "top_days")}, {a: (round(b["mean"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results104.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
