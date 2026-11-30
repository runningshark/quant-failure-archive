# -*- coding: utf-8 -*-
"""第七十八轮（第 289 条）：21–23 点（UTC）挂单做多，41 个山寨币永续，每天等权。用法：py r78.py count | py r78.py"""
import json, math, os, sys
import numpy as np, pandas as pd
from common import nw_t
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0001; RT = MAKER + TAKER + SLIP; HURDLE = 3.8; SPLIT = pd.Timestamp("2024-01-01"); START, END = pd.Timestamp("2020-03-02"), pd.Timestamp("2026-10-31")


def syms():
    return sorted(f[:-7] for f in os.listdir(os.path.join(D, "h1")) if f.endswith(".csv.gz"))


def day_trades(sym, h0=21, offset=0.0):
    """每个 UTC 日：h0:00 那根 1 小时线开盘价 × (1 − offset) 挂买单；h0、h0+1 两根里最低价严格低于挂单价才成交；成交了在 h0+1 那根收盘（h0+2 点）市价卖。"""
    x = pd.read_csv(os.path.join(D, "h1", sym + ".csv.gz")); t = pd.to_datetime(x.t, unit="ms"); o, l, c = x.o.values, x.l.values, x.c.values
    i = np.where(t.dt.hour.values == h0)[0]; i = i[i + 1 < len(x)]; i = i[(t.values[i + 1] - t.values[i]) == np.timedelta64(3600, "s")]
    L = o[i] * (1 - offset); fill = np.minimum(l[i], l[i + 1]) < L
    d = pd.DataFrame(dict(t=t.values[i], gross=np.where(fill, c[i + 1] / L - 1, np.nan), fill=fill)); d["t"] = d.t.dt.normalize()
    return d[(d.t >= START) & (d.t <= END)]


def panel(h0=21, offset=0.0):
    rows = [day_trades(s, h0, offset).assign(sym=s) for s in syms()]; p = pd.concat(rows); return p


def port(p, cost=RT):
    f = p[p.fill]; return (f.gross - cost).groupby(f.t).mean()


def stats(x):
    tr, te = x[x.index < SPLIT], x[x.index >= SPLIT]
    return dict(n=int(len(x)), mean=float(x.mean()), t=float(nw_t(x.values)), mean_train=float(tr.mean()), t_train=float(nw_t(tr.values)), mean_test=float(te.mean()), t_test=float(nw_t(te.values)))


def run():
    p = panel(); x = port(p); o = stats(x); g = port(p, 0.0); o["gross"] = float(g.mean()); o["t_gross"] = float(nw_t(g.values)); o2 = stats(port(p, 2 * RT)); o["t_cost2"] = o2["t"]; o["mean_cost2"] = o2["mean"]
    o["fill_rate"] = float(p.fill.mean()); o["coin_days"] = int(p.fill.sum()); o["coins_per_day"] = float(p[p.fill].groupby("t").size().mean())
    ctl = pd.concat([port(panel(h)).rename(h) for h in range(0, 22) if h != 21], axis=1).mean(axis=1, skipna=True); ctlg = pd.concat([port(panel(h), 0.0).rename(h) for h in range(0, 22) if h != 21], axis=1).mean(axis=1)
    dd = (g - ctlg.reindex(g.index)).dropna(); o["ctl_gross"] = float(ctlg.mean()); o["vs_ctl"] = float(dd.mean()); o["vs_ctl_t"] = float(nw_t(dd.values))
    o["by_year"] = {int(y): float(v.mean()) for y, v in x.groupby(x.index.year)}
    o["variants"] = {"挂在开盘价下方 0.10%": stats(port(panel(offset=0.001))), "挂在开盘价下方 0.20%": stats(port(panel(offset=0.002))), "20–22 点": stats(port(panel(20))), "22–24 点": stats(port(panel(22)))}
    c = {"净收益 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "比其他时段多的部分为正且 t ≥ 2": o["vs_ctl"] > 0 and o["vs_ctl_t"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and o["vs_ctl"] > 0) else "失败")
    return o, x


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        p = panel(); print("币 %d 个；%d 个币·天，挂单成交 %.0f%%；每天平均 %.1f 个币成交；%s 到 %s" % (p.sym.nunique(), len(p), 100 * p.fill.mean(), p[p.fill].groupby("t").size().mean(), p.t.min().date(), p.t.max().date())); return
    o, x = run(); o.update(no=289, id="AS1", name="21–23 点（UTC）在开盘价挂买单、23 点市价出，41 个山寨币永续每天等权"); x.to_csv(os.path.join(HERE, "results", "detail78_AS1.csv"))
    print(289, "AS1", o["verdict"], {a: round(b, 5) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_year", "variants", "checks", "name", "id")}); print("变体", {k: (round(v["mean"], 5), round(v["t"], 2)) for k, v in o["variants"].items()})
    json.dump({"AS1": o}, open(os.path.join(HERE, "results", "results78.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
