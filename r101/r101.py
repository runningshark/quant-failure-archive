# -*- coding: utf-8 -*-
"""第一百零一轮（第 373–374 条）：用户那套基础版（均线 + 突破 + ATR 仓位）用在美股的 49 个、12 个行业组合上，1928 年起（美股）。用法：py r101.py count | py r101.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = "1928-01-01", "2026-09-30", pd.Timestamp("1977-01-01")


def load(f):
    x = pd.read_csv(os.path.join(D, f), parse_dates=["date"]).set_index("date").astype(float); x = x.where(x > -99) / 100.0
    rf = pd.read_csv(os.path.join(D, "ff3_daily.csv"), parse_dates=["date"]).set_index("date").RF.astype(float) / 100.0; return x, rf.reindex(x.index)


def s0_all(close, ma=200, n_in=20, n_out=10, k=2.0, risk=0.005):
    C = close.values; n, m = C.shape; sma = close.rolling(ma).mean().values; hh = close.rolling(n_in).max().shift(1).values; ll = close.rolling(n_out).min().shift(1).values; a = close.diff().abs().rolling(14).mean().values; W = np.zeros((n, m))
    for j in range(m):
        w = 0.0; stop = np.nan
        for i in range(n):
            c = C[i, j]
            if not (np.isfinite(c) and np.isfinite(sma[i, j]) and np.isfinite(a[i, j]) and a[i, j] > 0 and np.isfinite(hh[i, j]) and np.isfinite(ll[i, j])): w = 0.0; continue
            if w == 0:
                if c > sma[i, j] and c > hh[i, j]: w = min(1.0, risk * c / (k * a[i, j])); stop = c - k * a[i, j]
            elif c < stop or c < ll[i, j] or c < sma[i, j]: w = 0.0
            W[i, j] = w
    return pd.DataFrame(W, index=close.index, columns=close.columns)


def portfolio(f, risk, cost=FEE, **kw):
    """每个行业各自进出；合计仓位超过 1 按比例缩小，其余拿国债。返回每天组合的超额收益（减国债）和对照（全部行业等权的超额收益）。"""
    r, rf = load(f); idx = (1 + r.fillna(0.0)).cumprod().where(r.notna()); W = s0_all(idx, risk=risk, **kw); W = W.div(W.sum(axis=1).clip(lower=1.0), axis=0)
    held = W.shift(1).fillna(0.0); ex = r.sub(rf, axis=0); net = (held * ex.fillna(0.0)).sum(axis=1) - cost * (W - held).abs().sum(axis=1); bench = ex.mean(axis=1)
    return net, bench, W


def evalp(net, bench, W, variants):
    m = (net.index >= START) & (net.index <= END); n, x = net[m], bench[m]; a, b, t = ols_alpha(n.values, x.values); tr, te = n.index < SPLIT, n.index >= SPLIT
    a1, _, t1 = ols_alpha(n[tr].values, x[tr].values); a2, _, t2 = ols_alpha(n[te].values, x[te].values); eq = (1 + n).cumprod()
    o = dict(n=int(len(n)), start=str(n.index[0].date()), alpha=a * 252, beta=b, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, mean=float(n.mean() * 252), sharpe=float(n.mean() / n.std() * 252 ** .5),
             sharpe_bench=float(x.mean() / x.std() * 252 ** .5), mdd=float((eq / eq.cummax() - 1).min()), avg_exposure=float(W.sum(axis=1)[m].mean()), by_decade={int(y): float(g.mean() * 252) for y, g in n.groupby((n.index.year // 10) * 10)}, variants={})
    for k, (nv, xv) in variants.items():
        mm = (nv.index >= START) & (nv.index <= END); av, _, tv = ols_alpha(nv[mm].values, xv[mm].values); o["variants"][k] = dict(alpha=av * 252, t=tv)
    return o


SPEC = {"I49": (373, "基础版同时用在 49 个美股行业组合上，每个仓位风险 0.5%", "ind49_daily.csv", 0.005)}  # 公开版只保留失败的 373；同一轮另一条不在这里公开


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, s in SPEC.items():
            _, _, W = portfolio(s[2], s[3]); m = (W.index >= START) & (W.index <= END); print(s[0], k, "平均合计仓位 %.0f%%，平均同时持有 %.1f 个，进场 %d 次" % (100 * W.sum(axis=1)[m].mean(), (W[m] > 0).sum(axis=1).mean(), int(((W[m] > 0) & (W.shift(1)[m] == 0)).sum().sum())))
        return
    R = {}
    for k, s in SPEC.items():
        f, rk = s[2], s[3]; net, bench, W = portfolio(f, rk); n2, b2, _ = portfolio(f, rk, cost=2 * FEE)
        var = {"55 日突破、20 日出场": portfolio(f, rk, n_in=55, n_out=20)[:2], "150 日均线": portfolio(f, rk, ma=150)[:2], "止损 3 倍 ATR": portfolio(f, rk, k=3.0)[:2], "仓位风险加倍": portfolio(f, 2 * rk)[:2]}
        o = evalp(net, bench, W, var); mm = (n2.index >= START) & (n2.index <= END); ac, _, tc = ols_alpha(n2[mm].values, b2[mm].values); o["alpha_cost2"], o["t_cost2"] = ac * 252, tc
        ch = {"超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
        o["checks"] = {a: bool(b) for a, b in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
        o["no"], o["id"], o["name"] = s[0], k, s[1]; R[k] = o; pd.DataFrame(dict(net=net, bench=bench)).to_csv(os.path.join(HERE, "results", "detail101_%s.csv" % k))
        print(s[0], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("variants", "checks", "name", "id", "no")}, {a: (round(b["alpha"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results101.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
