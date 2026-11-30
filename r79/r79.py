# -*- coding: utf-8 -*-
"""第七十九轮（第 290 条）：一天里 0 点到 19 点开始的每个整点，在开盘价下方 0.20% 挂买单，2 小时后市价卖；43 个永续，每天等权。
用法：py r79.py count | py r79.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import nw_t
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0001; RT = MAKER + TAKER + SLIP; HURDLE = 3.8; SPLIT = pd.Timestamp("2024-01-01"); START, END = pd.Timestamp("2020-03-02"), pd.Timestamp("2026-10-31")
HOURS = tuple(range(0, 20)); MAJORS = ("BTCUSDT", "ETHUSDT"); _C = {}


def syms():
    return sorted(f[:-7] for f in os.listdir(os.path.join(D, "h1")) if f.endswith(".csv.gz"))


def bars(sym):
    if sym not in _C:
        x = pd.read_csv(os.path.join(D, "h1", sym + ".csv.gz")); _C[sym] = (pd.to_datetime(x.t, unit="ms").values, x.o.values.astype(float), x.l.values.astype(float), x.c.values.astype(float))
    return _C[sym]


def trades(sym, offset=0.002, hold=2, hours=HOURS):
    """整点 h 那根开盘时在开盘价 × (1 − offset) 挂买单；之后 hold 根里最低价严格低于挂单价就算成交；成交了在第 hold 根收盘市价卖。
    同时记下同一时段“开盘就市价买、同样时刻卖”的毛收益，作为对照。"""
    t, o, l, c = bars(sym); hh = pd.DatetimeIndex(t).hour.values; out = []
    for h in hours:
        i = np.where(hh == h)[0]; i = i[i + hold - 1 < len(c)]; i = i[(t[i + hold - 1] - t[i]) == np.timedelta64(3600 * (hold - 1), "s")]
        L = o[i] * (1 - offset); lo = np.min(np.stack([l[i + k] for k in range(hold)]), axis=0); fill = lo < L; ex = c[i + hold - 1]
        out.append(pd.DataFrame(dict(t=pd.DatetimeIndex(t[i]).normalize(), h=h, fill=fill, gross=np.where(fill, ex / L - 1, np.nan), mkt=ex / o[i] - 1)))
    d = pd.concat(out); d = d[(d.t >= START) & (d.t <= END)]; return d


def panel(coins=None, **kw):
    return pd.concat([trades(s, **kw).assign(sym=s) for s in (coins or syms())])


def daily(p, cost=RT, col="gross"):
    f = p[p.fill]; return (f[col] - cost).groupby(f.t).mean()


def stats(x):
    tr, te = x[x.index < SPLIT], x[x.index >= SPLIT]
    return dict(n=int(len(x)), mean=float(x.mean()), t=float(nw_t(x.values)), mean_train=float(tr.mean()), t_train=float(nw_t(tr.values)), mean_test=float(te.mean()), t_test=float(nw_t(te.values)))


def run():
    p = panel(); x = daily(p); o = stats(x); g = daily(p, 0.0); o.update(gross=float(g.mean()), t_gross=float(nw_t(g.values)))
    o2 = stats(daily(p, 2 * RT)); o.update(t_cost2=o2["t"], mean_cost2=o2["mean"], fill_rate=float(p.fill.mean()), trades=int(p.fill.sum()), per_day=float(p[p.fill].groupby("t").size().mean()))
    mk = p.mkt.groupby(p.t).mean(); d = (g - mk.reindex(g.index)).dropna(); o.update(ctl_gross=float(mk.mean()), vs_ctl=float(d.mean()), vs_ctl_t=float(nw_t(d.values)))
    # 上面的对照：当天全部（币, 整点）的市价毛收益，不只成交的那些（第一次写成只取成交的，和登记不符，改过）
    o["by_year"] = {int(y): float(v.mean()) for y, v in x.groupby(x.index.year)}
    o["by_hour"] = {int(h): float((g_.gross - RT).mean()) for h, g_ in p[p.fill].groupby("h")}
    o["variants"] = {"挂在下方 0.10%": stats(daily(panel(offset=0.001))), "挂在下方 0.30%": stats(daily(panel(offset=0.003))), "挂在下方 0.50%": stats(daily(panel(offset=0.005))), "只拿 1 小时": stats(daily(panel(hold=1))),
                     "只做 BTC、ETH": stats(daily(panel(coins=list(MAJORS)))), "只做山寨币": stats(daily(panel(coins=[s for s in syms() if s not in MAJORS])))}
    c = {"净收益 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "比市价进场多的部分为正且 t ≥ 2": o["vs_ctl"] > 0 and o["vs_ctl_t"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and o["vs_ctl"] > 0) else "失败")
    return o, x


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        p = panel(); print("币 %d 个，时段 %d 个；%d 个（币, 天, 时段），挂单成交 %.0f%%，每天平均成交 %.1f 笔；%s 到 %s" % (p.sym.nunique(), len(HOURS), len(p), 100 * p.fill.mean(), p[p.fill].groupby("t").size().mean(), p.t.min().date(), p.t.max().date())); return
    o, x = run(); o.update(no=290, id="DL1", name="0 点到 19 点开始的每个整点，在开盘价下方 0.20% 挂买单，2 小时后市价卖（43 个永续，每天等权）"); x.to_csv(os.path.join(HERE, "results", "detail79_DL1.csv"))
    print(290, "DL1", o["verdict"], {a: round(b, 5) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_year", "by_hour", "variants", "checks", "name", "id")})
    print("变体", {k: (round(v["mean"], 5), round(v["t"], 2), round(v["t_test"], 2)) for k, v in o["variants"].items()}); print("分年", {k: round(v, 5) for k, v in o["by_year"].items()})
    json.dump({"DL1": o}, open(os.path.join(HERE, "results", "results79.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
