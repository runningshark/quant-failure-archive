# -*- coding: utf-8 -*-
"""第六十八轮 · 用户给的 “Multi-Factor Scalping System v2.3” 照原样回测（Bybit BTCUSDT、ETHUSDT 永续，24 个交易日的逐笔成交和盘口）。
用法：py r68.py [count]。规则和通过标准见《事先登记_第六十八轮.md》。"""
import json, os, sys
import numpy as np, pandas as pd
import day68 as D, engine68 as G
HERE = os.path.dirname(os.path.abspath(__file__))
HURDLE, NC = 3.75, 20
TRAIN = set(D.DAYS[:6])
TAKER, MAKER = 0.00055, 0.0002


def trades_for(sym, d, nobook=False, delay_ms=0, one=False, **ex):
    i, dd, k, sc = D.signals(sym, d, nobook)
    T, P, n0 = D.two_days(sym, d)
    rows = []; busy = -1; rs = np.random.RandomState(abs(hash((sym, d))) % (2 ** 31))
    lo = int(i[0]) if len(i) else 0
    for a, di, ki, si in zip(i, dd, k, sc):
        e = int(a) + 1
        if delay_ms:
            e = int(np.searchsorted(T, T[a] + delay_ms))
        if e >= len(T): continue
        if one and T[e] < busy: continue
        net, gross, hold, res = G.exit_trade(T, P, e, int(di), taker=ex.get("taker", TAKER), maker=ex.get("maker", MAKER), half=ex.get("half", True), be=ex.get("be", False))
        if net != net: continue
        busy = T[e] + hold
        rows.append(dict(sym=sym, day=d, i=int(a), t=int(T[a]), d=int(di), kind=G.SETUP[int(ki)], score=int(si), net=net, gross=gross, hold_s=hold / 1000, res=int(res)))
    df = pd.DataFrame(rows)
    if len(df) and ex.get("controls"):
        c = []
        for a, di in zip(df.i, df.d):
            v = []
            for e in rs.randint(lo, n0 - 1, NC):
                x = G.exit_trade(T, P, int(e) + 1, int(di), taker=TAKER, maker=MAKER)[0]
                if x == x: v.append(x)
            c.append(np.mean(v))
        df["ctrl"] = c; df["edge"] = df.net - df.ctrl
    return df


def run_all(**kw):
    return pd.concat([trades_for(s, d, **kw) for s in D.SYMS for d in D.DAYS], ignore_index=True)


def cl(d, col="net"):
    if not len(d): return dict(n=0, mean=np.nan, t=np.nan)
    g = (d.sym + d.day).values; x = d[col].values; m = x.mean(); s = pd.Series(x - m).groupby(g).sum().values; k = len(s)
    se = np.sqrt((s ** 2).sum() * k / (k - 1)) / len(x) if k > 1 else np.nan
    return dict(n=int(len(d)), mean=float(m), t=float(m / se) if se > 0 else np.nan, win=float((x > 0).mean()), median=float(np.median(x)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for s in D.SYMS:
            for d in D.DAYS:
                i, dd, k, sc = D.signals(s, d); print(s, d, len(i), "多", int((dd > 0).sum()), "空", int((dd < 0).sum()), {G.SETUP[x]: int((k == x).sum()) for x in (1, 2, 3, 4)}, flush=True)
        return
    df = run_all(controls=True); df.to_csv(os.path.join(HERE, "results", "trades68.csv"), index=False)
    tr = df.day.isin(TRAIN)
    o = dict(no=256, id="S1", name="Multi-Factor Scalping System v2.3：每个信号都照做", all=cl(df), gross=cl(df, "gross"), train=cl(df[tr]), test=cl(df[~tr]), ctrl=cl(df, "ctrl"), edge=cl(df, "edge"),
             edge_train=cl(df[tr], "edge"), edge_test=cl(df[~tr], "edge"),
             by_kind={k: dict(net=cl(g), edge=cl(g, "edge")) for k, g in df.groupby("kind")}, by_side={("多" if k > 0 else "空"): cl(g) for k, g in df.groupby("d")},
             by_sym={k: cl(g) for k, g in df.groupby("sym")}, by_score={k: cl(g) for k, g in df.groupby(pd.cut(df.score, [-1, 5, 9, 15], labels=["弱（0–5）", "中（6–9）", "强（10–15）"]), observed=True)},
             exits={int(k): float(v) for k, v in df.res.value_counts(normalize=True).items()}, hold_median_min=float(df.hold_s.median() / 60))
    o["stress"] = {"成本翻倍": cl(run_all(taker=2 * TAKER, maker=2 * MAKER)), "晚 5 秒进场": cl(run_all(delay_ms=5000))}
    o["variants"] = {"一次只拿一单": cl(run_all(one=True)), "全部在 TP1 走": cl(run_all(half=False)), "TP1 以后止损挪到进场价": cl(run_all(be=True)), "不用盘口": cl(run_all(nobook=True))}
    a = o["all"]
    c = {"每笔净收益为正，t ≥ %.2f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE, "前 6 个月、后 6 个月都为正且 t ≥ 2": o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["train"]["t"] >= 2 and o["test"]["t"] >= 2,
         "比随手进场好，差值 t ≥ 2": o["edge"]["mean"] > 0 and o["edge"]["t"] >= 2, "成本翻倍、晚 5 秒仍为正": all(v["mean"] > 0 for v in o["stress"].values()), "邻近变体全部为正": all(v["mean"] > 0 for v in o["variants"].values())}
    o["checks"] = c
    o["verdict"] = "通过" if all(c.values()) else ("待观察" if (a["mean"] > 0 and a["t"] >= 2 and o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["edge"]["mean"] > 0) else "失败")
    P = lambda v: "%+.3f%%" % (100 * v)
    print(f"256 S1 {o['verdict']} | {a['n']} 笔 | 每笔净 {P(a['mean'])}（t {a['t']:.2f}），中位 {P(a['median'])}，胜率 {a['win']:.0%} | 不扣成本 {P(o['gross']['mean'])}（t {o['gross']['t']:.2f}）| 前半 {P(o['train']['mean'])}（t {o['train']['t']:.2f}）/ 后半 {P(o['test']['mean'])}（t {o['test']['t']:.2f}）| 随手进场 {P(o['ctrl']['mean'])}，差 {P(o['edge']['mean'])}（t {o['edge']['t']:.2f}）| 持有中位 {o['hold_median_min']:.0f} 分钟 | 出场 {o['exits']}")
    for k, v in o["by_kind"].items(): print(f"    {k}: {v['net']['n']} 笔，净 {P(v['net']['mean'])}（t {v['net']['t']:.2f}），比随手 {P(v['edge']['mean'])}（t {v['edge']['t']:.2f}）")
    print("    多空：" + "；".join(f"{k} {v['n']} 笔 {P(v['mean'])}（t {v['t']:.2f}）" for k, v in o["by_side"].items()) + " | 币：" + "；".join(f"{k} {P(v['mean'])}（t {v['t']:.2f}）" for k, v in o["by_sym"].items()))
    print("    按分数：" + "；".join(f"{k} {v['n']} 笔 {P(v['mean'])}（t {v['t']:.2f}）" for k, v in o["by_score"].items()))
    print("    压力：" + "；".join(f"{k} {P(v['mean'])}（t {v['t']:.2f}）" for k, v in o["stress"].items()) + " | 变体：" + "；".join(f"{k} {P(v['mean'])}（t {v['t']:.2f}，{v['n']} 笔）" for k, v in o["variants"].items()))
    print("    判定项", {k: bool(v) for k, v in c.items()})
    json.dump({"S1": o}, open(os.path.join(HERE, "results", "results68.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
