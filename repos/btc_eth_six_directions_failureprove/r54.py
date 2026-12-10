# -*- coding: utf-8 -*-
"""第五十四轮 · 纳斯达克、黄金领先 BTC（日线择时：满仓或空仓）。用法：py r54.py [count]"""
import json, os, sys
import numpy as np, pandas as pd
import common as G
HERE = os.path.dirname(os.path.abspath(__file__))
COST, HURDLE = 0.001, 3.7
END = pd.Timestamp("2026-10-31")


def daily(name):
    d = pd.read_csv(os.path.join(HERE, "data", name + ".csv")); d.index = pd.to_datetime(d.open_time, unit="ms")
    return d[~d.index.duplicated()].sort_index().close.astype(float)


def nasdaq():
    d = pd.read_csv(os.path.join(HERE, "data", "NASDAQCOM.csv")); d.columns = ["date", "v"]
    s = pd.to_numeric(d.v, errors="coerce"); s.index = pd.to_datetime(d.date)
    return s.dropna().sort_index()


def known_before(sig, days):
    """sig 按“交易日”排（美股按收盘那天）。BTC 的 UTC 日 t 只能用日期 ≤ t−1 的值：先按日历日补齐（周末、假日沿用上一个交易日），再往后挪一天。"""
    full = sig.reindex(pd.date_range(sig.index[0], days[-1], freq="D")).ffill()
    return full.shift(1).reindex(days)


def positions(kind, coin="BTCUSDT", ma=50, lag=90):
    px = daily("spot_" + coin).loc[:END]
    ret = px.pct_change().dropna()
    days = ret.index
    if kind == "N1":
        n = nasdaq(); s = (n.pct_change() > 0).astype(float)[1:]
        pos, start = known_before(s, days), pd.Timestamp("2017-09-01")
    elif kind == "N2":
        n = nasdaq(); s = (n > n.rolling(ma).mean()).astype(float)
        pos, start = known_before(s, days), pd.Timestamp("2017-09-01")
    else:
        g = daily("spot_PAXGUSDT")
        m = g.shift(lag) / g.shift(2 * lag) - 1.0                # 到 lag 天以前为止的 lag 天涨幅
        s = (m > 0).astype(float)[m.notna()]
        pos, start = known_before(s, days), s.index[0] + pd.Timedelta(days=1)
    pos = pos[(pos.index >= start)].dropna()
    # pos[t] 是“第 t 天持不持有”，common.net_returns 要的是“第 t 天收盘时决定的仓位”（第 t+1 天吃到），所以往前挪一天
    dec = pos.shift(-1).dropna()
    return dec, ret.reindex(dec.index)


SPECS = [dict(no=189, id="N1", name="纳指上一个交易日收涨，就持有 BTC 一天", kind="N1", split="2022-01-01"),
         dict(no=190, id="N2", name="纳指在 50 日均线上方就持有 BTC", kind="N2", split="2022-01-01"),
         dict(no=191, id="G1", name="黄金 90 天前的 90 天涨幅为正就持有 BTC（黄金领先 3 个月）", kind="G1", split="2024-01-01")]
VAR = {"N1": [("换成 ETH", dict(coin="ETHUSDT"))], "N2": [("100 日均线", dict(ma=100)), ("200 日均线", dict(ma=200)), ("换成 ETH", dict(coin="ETHUSDT"))],
       "G1": [("领先 60 天", dict(lag=60)), ("领先 120 天", dict(lag=120)), ("换成 ETH", dict(coin="ETHUSDT"))]}


def stats(dec, ret, cost, split):
    net = G.net_returns(dec, ret, cost).iloc[1:]; r = ret.iloc[1:]
    a, b, t = G.ols_alpha(net, r)
    tr = net.index < split
    atr, _, ttr = G.ols_alpha(net[tr], r[tr]); ate, _, tte = G.ols_alpha(net[~tr], r[~tr])
    return dict(alpha=a * 365, beta=b, t=t, alpha_train=atr * 365, t_train=ttr, alpha_test=ate * 365, t_test=tte, in_market=float(dec.mean()), switches_per_year=float(dec.diff().abs().sum() / len(dec) * 365),
                rule=G.perf(net), hold=G.perf(r), start=str(net.index[0].date()), end=str(net.index[-1].date()), n=int(len(net)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for sp in SPECS:
            dec, ret = positions(sp["kind"])
            print("第五十四轮", sp["id"], str(dec.index[0].date()), "到", str(dec.index[-1].date()), len(dec), "天；持有的天数占", round(float(dec.mean()), 3), "；一年换仓", round(float(dec.diff().abs().sum() / len(dec) * 365), 1), "次")
        return
    out = {}
    for sp in SPECS:
        split = pd.Timestamp(sp["split"])
        dec, ret = positions(sp["kind"])
        o = stats(dec, ret, COST, split)
        o2 = stats(dec, ret, 2 * COST, split); o0 = stats(dec, ret, 0.0, split)
        p, n = G.shift_test(dec, ret.fillna(0.0), COST)
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], t_cost2=o2["t"], alpha_cost2=o2["alpha"], t_cost0=o0["t"], alpha_cost0=o0["alpha"], shift_p=p, shift_n=n)
        o["variants"] = {}
        for lab, kw in VAR[sp["kind"]]:
            d2, r2 = positions(sp["kind"], **kw); s2 = stats(d2, r2, COST, split); o["variants"][lab] = dict(alpha=s2["alpha"], t=s2["t"])
        c = {"择时超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "平移检验 p < 0.001": p < 0.001}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and p < 0.05) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['start']} 到 {o['end']} | 择时超额 {o['alpha']:+.1%}/年（t {o['t']:.2f}），不扣成本 {o['alpha_cost0']:+.1%}（t {o['t_cost0']:.2f}）| 训练 t {o['t_train']:.2f} / 验证 t {o['t_test']:.2f} | 平移 p {p:.3f} | 在场 {o['in_market']:.0%}，一年换仓 {o['switches_per_year']:.0f} 次 | 规则夏普 {o['rule']['sharpe']:.2f} 回撤 {o['rule']['mdd']:.0%}，持有夏普 {o['hold']['sharpe']:.2f} 回撤 {o['hold']['mdd']:.0%} | 变体 " + "，".join(f"{k} {v['alpha']:+.1%}（t {v['t']:.2f}）" for k, v in o["variants"].items()))
    json.dump(out, open(os.path.join(HERE, "results", "results54.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
