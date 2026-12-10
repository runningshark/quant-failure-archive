# -*- coding: utf-8 -*-
"""第一百零八轮（第 391–396 条）：大盘缓慢上涨时才做纳指100 波段。规则见 事先登记_第一百零八轮.md。
信号定义直接用第一百零七轮的 r107.py（同目录一份副本）。用法：python r108.py count；python r108.py"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r107 as B
B.D = os.path.join(HERE, "data")
HURDLE, FEE, SPLIT = 3.88, B.FEE, B.SPLIT
SPEC = {"PB-SLOW": (391, "PB", False), "BO-SLOW": (392, "BO", False), "IB-SLOW": (393, "IB", False),
        "PB-SLOW-ATR": (394, "PB", True), "BO-SLOW-ATR": (395, "BO", True), "IB-SLOW-ATR": (396, "IB", True)}
_R = {}


def regime():
    if "r" not in _R:
        q = B.load("QQQ"); c = q.c; s200 = c.rolling(200).mean(); s50 = c.rolling(50).mean(); v20 = c.pct_change().rolling(20).std()
        ok = (c > s200) & (s50 > s50.shift(20)) & (v20 < v20.rolling(252).median())
        _R["r"] = dict(zip(q.date, ok.values)); _R["q"] = q
    return _R["r"]


def simulate(x, sigs, atr_stop, target_r=2.0, hold=10, delay=0, fee=FEE):
    o, h, l, c = x.o.values, x.h.values, x.l.values, x.c.values; n = len(c); rows = []; busy = -1
    tr = pd.concat([x.h - x.l, (x.h - x.c.shift(1)).abs(), (x.l - x.c.shift(1)).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean().values
    for t, how, trig, stop in sigs:
        e0 = t + 1 + delay
        if e0 >= n or e0 <= busy: continue
        if how == "stop":
            if h[e0] < trig: continue
            pe = max(o[e0], trig)
        else:
            pe = o[e0]
        if atr_stop: stop = pe - 1.5 * atr[t]
        R = pe - stop
        if not (R > 0): continue
        tgt = pe + target_r * R; last = e0 + hold - 1
        if last >= n: continue
        if l[e0] <= stop: px, k, why = stop, e0, "止损"
        else:
            px = None
            for k in range(e0 + 1, last + 1):
                if o[k] <= stop: px, why = o[k], "止损"; break
                if l[k] <= stop: px, why = stop, "止损"; break
                if o[k] >= tgt: px, why = o[k], "止盈"; break
                if h[k] >= tgt: px, why = tgt, "止盈"; break
            if px is None: k, px, why = last, c[last], "到期"
        rows.append(dict(sig=t, e0=e0, x0=k, entry=x.date.iloc[e0], exit=x.date.iloc[k], pe=pe, px=px, stop=stop, why=why, net=px / pe - 1 - 2 * fee, r_mult=(px - pe) / R)); busy = k
    return rows


def trades(kind, atr_stop, target_r=2.0, hold=10, delay=0, fee=FEE, subset=False):
    reg = regime(); rows = []
    for s in B.members():
        x = B.load(s)
        if subset and x.date.iloc[0] > pd.Timestamp("2004-12-31"): continue
        sigs = [g for g in B.signals(x, kind) if reg.get(x.date.iloc[g[0]], False)]
        for r in simulate(x, sigs, atr_stop, target_r, hold, delay, fee):
            if not (B.START <= r["entry"] <= B.END): continue
            r["bench"] = B.bench_ret("QQQ", r["entry"], r["exit"]); r["sym"] = s; rows.append(r)
    T = pd.DataFrame(rows); T["excess"] = T.net - T.bench; return T.dropna(subset=["excess"])


def evaluate(k):
    no, kind, a = SPEC[k]; T = trades(kind, a); m, t = B.wk_t(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = B.wk_t(tr); mte, tte = B.wk_t(te)
    _, tc = B.wk_t(trades(kind, a, fee=2 * FEE)); mn, tn = B.wk_t(T, "net")
    var = {"目标 3R": B.wk_t(trades(kind, a, target_r=3.0)), "最长 20 天": B.wk_t(trades(kind, a, hold=20)), "晚一天": B.wk_t(trades(kind, a, delay=1)), "只要 2005 年以前上市的票": B.wk_t(trades(kind, a, subset=True))}
    ch = {"超额 t ≥ %.2f" % HURDLE: t >= HURDLE, "两段超额 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均超额都为正": all(v[0] > 0 for v in var.values())}
    return dict(no=no, n=len(T), syms=int(T.sym.nunique()), start=str(T.entry.min().date()), end=str(T.entry.max().date()), mean_excess=m, t=t, mean_net=mn, t_net=tn,
                win=float((T.net > 0).mean()), exits=T.why.value_counts().to_dict(), n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc,
                by_year={str(y): [int(len(g)), float(g.excess.mean())] for y, g in T.groupby(T.entry.dt.year)},
                variants={x: dict(mean=y[0], t=y[1]) for x, y in var.items()}, checks={x: bool(y) for x, y in ch.items()},
                verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败")), T


def regime_stats():
    reg = regime(); q = _R["q"]; q = q[(q.date >= B.START) & (q.date <= B.END)].reset_index(drop=True)
    on = np.array([reg[d] for d in q.date]); r = (q.c.shift(-1) / q.c - 1).values[:-1]; on1 = on[:-1]
    return dict(share_days=float(on.mean()), qqq_ann_when_on=float(np.nanmean(r[on1]) * 252), qqq_ann_when_off=float(np.nanmean(r[~on1]) * 252), qqq_ann_all=float(np.nanmean(r) * 252))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        print(regime_stats())
        for k, (no, kind, a) in SPEC.items():
            T = trades(kind, a); print(no, k, "%d 笔（%d 只），前段 %d、后段 %d" % (len(T), T.sym.nunique(), (T.entry < SPLIT).sum(), (T.entry >= SPLIT).sum()), flush=True)
        return
    R = {"_regime": regime_stats()}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "trades108_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], "n", o["n"], "净 %.3f%%(t %.2f)" % (o["mean_net"] * 100, o["t_net"]), "超额 %.3f%%(t %.2f)" % (o["mean_excess"] * 100, o["t"]), "胜率 %.0f%%" % (o["win"] * 100),
              "前/后 t %.2f/%.2f" % (o["t_train"], o["t_test"]), "成本×2 t %.2f" % o["t_cost2"], {x: (round(y["mean"] * 100, 3), round(y["t"], 2)) for x, y in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results108.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
