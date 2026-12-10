# -*- coding: utf-8 -*-
"""第一百零七轮（第 387–390 条）：纳指100 / QQQ 价格行为波段交易。规则见 事先登记_第一百零七轮.md。
用法：python r107.py count（只数笔数）；python r107.py（算结果）"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE, SPLIT = 3.87, 0.0005, pd.Timestamp("2016-01-01")
START, END = pd.Timestamp("2005-01-03"), pd.Timestamp("2026-11-30")
SPEC = {"PB-NDX": (387, "PB", "ndx"), "BO-NDX": (388, "BO", "ndx"), "IB-NDX": (389, "IB", "ndx"), "PB-IDX": (390, "PB", "idx")}
_C = {}


def load(sym):
    if sym not in _C:
        x = pd.read_csv(os.path.join(D, sym + ".csv"), parse_dates=["date"])
        x = x[(x.date <= END) & (x.o > 0) & (x.h > 0) & (x.l > 0) & (x.c > 0)].reset_index(drop=True); _C[sym] = x
    return _C[sym]


def members():
    return [s for s in json.load(open(os.path.join(D, "ndx_members.json"))) if os.path.exists(os.path.join(D, s + ".csv"))]


def signals(x, kind):
    """返回 [(信号日位置, 买入方式, 触发价, 止损价)]；买入方式 'stop' = 当天最高 ≥ 触发价才买，'open' = 开盘买。"""
    o, h, l, c = x.o.values, x.h.values, x.l.values, x.c.values; n = len(c); cs = pd.Series(c)
    sma200, sma50 = cs.rolling(200).mean().values, cs.rolling(50).mean().values; ema20 = cs.ewm(span=20, adjust=False).mean().values
    out = []
    if kind == "PB":
        hh10 = pd.Series(h).shift(1).rolling(10).max().values
        for t in range(250, n):
            if not (c[t] > sma200[t] and sma50[t] > sma50[t - 20] and l[t] <= ema20[t] < c[t] and c[t] > o[t]): continue
            if not (h[t] > l[t] and (c[t] - l[t]) / (h[t] - l[t]) >= 2 / 3 and c[t - 1] < c[t - 4] and h[t] < hh10[t]): continue
            out.append((t, "stop", h[t], l[t]))
    elif kind == "IB":
        for t in range(250, n):
            if c[t] > sma50[t] > sma200[t] and h[t] < h[t - 1] and l[t] > l[t - 1]:
                out.append((t, "stop", h[t - 1], l[t - 1]))
    elif kind == "BO":
        hh55 = pd.Series(h).shift(1).rolling(55).max().values; b = 250
        while b < n:
            if c[b] > hh55[b]:
                L = hh55[b]; found = None
                for t in range(b + 2, min(b + 11, n)):
                    if c[t] < L * 0.97: break
                    if l[t] <= L * 1.01 and c[t] > L and c[t] > o[t]: found = t; break
                if found is not None: out.append((found, "open", np.nan, l[found])); b = found
            b += 1
    return out


def simulate(x, sigs, target_r=2.0, hold=10, delay=0, fee=FEE):
    o, h, l, c = x.o.values, x.h.values, x.l.values, x.c.values; n = len(c); rows = []; busy = -1
    for t, how, trig, stop in sigs:
        e0 = t + 1 + delay
        if e0 >= n or e0 <= busy: continue
        if how == "stop":
            if h[e0] < trig: continue
            pe = max(o[e0], trig)
        else:
            pe = o[e0]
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
        rows.append(dict(sig=t, e0=e0, x0=k, entry=x.date.iloc[e0], exit=x.date.iloc[k], pe=pe, px=px, stop=stop, why=why,
                         net=px / pe - 1 - 2 * fee, r_mult=(px - pe) / R)); busy = k
    return rows


def bench_ret(bench, d0, d1):
    key = ("bm", bench)
    if key not in _C: b = load(bench); _C[key] = (dict(zip(b.date, b.o)), dict(zip(b.date, b.c)))
    O, C = _C[key]; return C.get(d1, np.nan) / O.get(d0, np.nan) - 1


def trades(kind, uni, target_r=2.0, hold=10, delay=0, fee=FEE, subset=False):
    syms = (["QQQ"] if subset else ["QQQ", "SPY"]) if uni == "idx" else members(); rows = []
    for s in syms:
        x = load(s)
        if subset and uni == "ndx" and x.date.iloc[0] > pd.Timestamp("2004-12-31"): continue
        for r in simulate(x, signals(x, kind), target_r, hold, delay, fee):
            if not (START <= r["entry"] <= END): continue
            bm = s if uni == "idx" else "QQQ"; r["bench"] = bench_ret(bm, r["entry"], r["exit"]); r["sym"] = s; rows.append(r)
    T = pd.DataFrame(rows)
    if len(T): T["excess"] = T.net - T.bench; T = T.dropna(subset=["excess"])
    return T


def wk_t(T, col="excess"):
    if len(T) < 2: return float("nan"), float("nan")
    x = T[col].values; m = x.mean(); g = pd.Series(x - m).groupby(pd.PeriodIndex(T.entry, freq="W").values).sum().values; G = len(g)
    v = (g ** 2).sum() / len(x) ** 2 * G / max(G - 1, 1); return m, m / math.sqrt(v) if v > 0 else float("nan")


def evaluate(k):
    no, kind, uni = SPEC[k]; T = trades(kind, uni); m, t = wk_t(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = wk_t(tr); mte, tte = wk_t(te)
    _, tc = wk_t(trades(kind, uni, fee=2 * FEE)); mn, tn = wk_t(T, "net")
    var = {"目标 3R": wk_t(trades(kind, uni, target_r=3.0)), "最长 20 天": wk_t(trades(kind, uni, hold=20)), "晚一天": wk_t(trades(kind, uni, delay=1)),
           ("只要 QQQ" if uni == "idx" else "只要 2005 年以前上市的票"): wk_t(trades(kind, uni, subset=True))}
    ch = {"超额 t ≥ %.2f" % HURDLE: t >= HURDLE, "两段超额 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均超额都为正": all(v[0] > 0 for v in var.values())}
    o = dict(no=no, n=len(T), syms=int(T.sym.nunique()), start=str(T.entry.min().date()), end=str(T.entry.max().date()), mean_excess=m, t=t,
             mean_net=mn, t_net=tn, win=float((T.net > 0).mean()), avg_r=float(T.r_mult.mean()), exits=T.why.value_counts().to_dict(),
             n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc,
             by_year={str(y): [int(len(g)), float(g.excess.mean())] for y, g in T.groupby(T.entry.dt.year)},
             variants={a: dict(mean=b[0], t=b[1]) for a, b in var.items()}, checks={a: bool(b) for a, b in ch.items()},
             verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败"))
    return o, T


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, (no, kind, uni) in SPEC.items():
            T = trades(kind, uni); print(no, k, "%d 笔（%d 只），%s 到 %s，前段 %d、后段 %d" % (len(T), T.sym.nunique(), T.entry.min().date(), T.entry.max().date(), (T.entry < SPLIT).sum(), (T.entry >= SPLIT).sum()), flush=True)
        return
    R = {}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "trades107_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], {a: (round(b, 5) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "checks", "by_year")}, {a: (round(b["mean"], 5), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results107.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
