# -*- coding: utf-8 -*-
"""第七十七轮（第 286–288 条）：三条经典趋势规则，用 Coin Metrics 2010 年起的 BTC 价格。用法：py r77.py count | py r77.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, net_returns, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE = 0.001, 3.8; START, END = "2012-01-01", "2026-05-23"; SPLIT = pd.Timestamp("2020-01-01")


def price(coin="BTC"):
    if coin == "BTC":
        x = pd.read_csv(os.path.join(D, "coinmetrics_btc.csv")); x.index = pd.to_datetime(x.time); return x.PriceUSD.astype(float).dropna()
    x = pd.read_csv(os.path.join(D, "coinmetrics_eth_price.csv")); x.index = pd.to_datetime(x.date); return x.PriceUSD.astype(float).dropna()


def pos_rule(kind, px, n=None, late=0):
    """仓位 pos[t]：第 t 天收盘决定、吃到第 t+1 天起的涨跌（net_returns 里再错一天），信号只用到第 t 天收盘为止的价格。
    月度规则在每个月最后一天收盘决定，整个下个月不变。"""
    if kind == "TS1":                                                   # 12 个月动量：月末收盘比 12 个月前的月末收盘高就持有
        n = n or 12; me = px.groupby(px.index.to_period("M")).tail(1); sig = (me / me.shift(n) - 1 > 0).astype(float).where(me.shift(n).notna())
    elif kind == "TS2":                                                 # Faber：月末收盘高于最近 10 个月末收盘的平均就持有
        n = n or 10; me = px.groupby(px.index.to_period("M")).tail(1); sig = (me > me.rolling(n).mean()).astype(float).where(me.rolling(n).mean().notna())
    else:                                                               # 200 日均线：每天收盘高于最近 200 天收盘的平均就持有
        n = n or 200; sig = (px > px.rolling(n).mean()).astype(float).where(px.rolling(n).mean().notna())
    p = sig.reindex(px.index).ffill()
    return p.shift(late) if late else p


def timing(kind, coin="BTC", variants=True, start=START, **kw):
    px = price(coin); ret = px.pct_change(); pos = pos_rule(kind, px, **kw); m = (px.index >= start) & (px.index <= END) & pos.notna().values
    p, r = pos[m], ret[m]
    def st(pp, rr, c=FEE):
        net = net_returns(pp, rr, c); a, b, t = ols_alpha(net.values, rr.values); return net, a, b, t
    net, a, beta, t = st(p, r); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], r[tr]); _, a2, _, t2 = st(p[te], r[te]); _, ac, _, tc = st(p, r, 2 * FEE); sp, ns = shift_test(p, r, FEE)
    held = p.shift(1).fillna(0); eq = lambda z: float((1 + z).prod()); ch = p.diff().fillna(0)
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 365, t=t, beta=beta, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, alpha_cost2=ac * 365, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((ch != 0).sum()), share_in=float(p.mean()), eq_rule=eq(net), eq_hold=eq(r), sharpe_rule=float(net.mean() / net.std() * 365 ** .5), sharpe_hold=float(r.mean() / r.std() * 365 ** .5),
             mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()),
             ann_in=float(r[held > 0].mean() * 365), ann_out=float(r[held == 0].mean() * 365), by_year={int(y): [float((1 + g).prod() - 1), float((1 + r[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    if not variants: return o, pd.DataFrame(dict(pos=p, net=net))
    V = {"TS1": {"6 个月": dict(n=6), "9 个月": dict(n=9)}, "TS2": {"8 个月": dict(n=8), "12 个月": dict(n=12)}, "TS3": {"150 日": dict(n=150), "250 日": dict(n=250)}}[kind]
    o["variants"] = {}
    for lab, kk in V.items():
        q = pos_rule(kind, px, **kk); mm = (px.index >= start) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"][lab] = dict(alpha=av * 365, t=tv)
    q = pos_rule(kind, px, late=1); mm = (px.index >= start) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"]["晚一天"] = dict(alpha=av * 365, t=tv)
    oe, _ = timing(kind, "ETH", variants=False, start="2016-09-01"); o["variants"]["ETH（2016-09 起）"] = dict(alpha=oe["alpha"], t=oe["t"])
    c = {"择时超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


NAMES = {"TS1": (286, "12 个月动量：月末收盘比 12 个月前高就持有 BTC 一个月"), "TS2": (287, "Faber 10 个月均线：月末收盘高于最近 10 个月末收盘的平均就持有 BTC 一个月"), "TS3": (288, "200 日均线：每天收盘高于 200 日均线就持有 BTC")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        px = price()
        for k in NAMES:
            p = pos_rule(k, px); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    R = {}
    for k in NAMES:
        o, df = timing(k); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail77_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "sharpe_rule", "sharpe_hold")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results77.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
