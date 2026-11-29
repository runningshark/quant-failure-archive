# -*- coding: utf-8 -*-
"""第五十六轮 · Coinbase 溢价（日线择时：满仓或空仓）。公开的版本只留失败的那一条（CB1）。用法：py r56.py [count]
溢价 = Coinbase 的 BTC-USD 日收盘价 ÷ 币安现货 BTCUSDT 日收盘价 − 1（两边的日线都在 UTC 0 点收盘）。"""
import json, os, sys
import numpy as np, pandas as pd
import common as G
HERE = os.path.dirname(os.path.abspath(__file__))
COST, HURDLE = 0.001, 3.75
END = pd.Timestamp("2026-10-31")
SPLIT = pd.Timestamp("2022-01-01")


def binance(coin):
    d = pd.read_csv(os.path.join(HERE, "data", "spot_%sUSDT.csv" % coin)); d.index = pd.to_datetime(d.open_time, unit="ms")
    return d[~d.index.duplicated()].sort_index().close.astype(float)


def coinbase(coin):
    d = pd.read_csv(os.path.join(HERE, "data", "coinbase_%sUSD.csv" % coin)); d.index = pd.to_datetime(d.time, unit="s")
    return d[~d.index.duplicated()].sort_index().close.astype(float)


def premium(coin):
    b, c = binance(coin).loc[:END], coinbase(coin).loc[:END]
    return (c / b - 1.0).dropna(), b


def positions(kind, coin="BTC", n=7, late=0):
    """dec[t]：第 t 天收盘时决定的仓位（第 t+1 天吃到）。late=1：晚一天才照做。"""
    p, b = premium(coin)
    ret = b.pct_change()
    x = p.rolling(n).mean(); dec = (x > 0).astype(float)[x.notna()]      # 最近 n 天溢价的平均 > 0
    days = pd.date_range(dec.index[0], dec.index[-1], freq="D")
    dec = dec.reindex(days).ffill().shift(late).dropna()      # 缺的日子沿用上一个值
    dec = dec[dec.index >= pd.Timestamp("2017-10-01")]
    return dec, ret.reindex(dec.index)


SPECS = [dict(no=201, id="CB1", name="Coinbase 溢价 7 天平均为正就持有 BTC", kind="level", kw=dict())]
VAR = {"CB1": [("只看当天", dict(n=1)), ("14 天平均", dict(n=14)), ("30 天平均", dict(n=30)), ("晚一天", dict(late=1))]}


def stats(dec, ret, cost, split=SPLIT):
    net = G.net_returns(dec, ret, cost).iloc[1:]; r = ret.iloc[1:]
    a, b, t = G.ols_alpha(net, r)
    tr = net.index < split
    atr, _, ttr = G.ols_alpha(net[tr], r[tr]); ate, _, tte = G.ols_alpha(net[~tr], r[~tr])
    return dict(alpha=a * 365, beta=b, t=t, alpha_train=atr * 365, t_train=ttr, alpha_test=ate * 365, t_test=tte, in_market=float(dec.mean()), switches_per_year=float(dec.diff().abs().sum() / len(dec) * 365),
                rule=G.perf(net), hold=G.perf(r), start=str(net.index[0].date()), end=str(net.index[-1].date()), n=int(len(net)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for coin in ("BTC",):
            p, b = premium(coin); full = pd.date_range(p.index[0], p.index[-1], freq="D")
            print(coin, "溢价", str(p.index[0].date()), "到", str(p.index[-1].date()), len(p), "天，缺", len(full) - len(p), "天；为正的天数占", round(float((p > 0).mean()), 3), "；绝对值中位数", round(float(p.abs().median()) * 1e4, 1), "个基点，超过 0.5% 的", int((p.abs() > 0.005).sum()), "天")
        for sp in SPECS:
            dec, ret = positions(sp["kind"], **sp["kw"])
            print("第五十六轮", sp["id"], str(dec.index[0].date()), "到", str(dec.index[-1].date()), len(dec), "天；持有的天数占", round(float(dec.mean()), 3), "；一年换仓", round(float(dec.diff().abs().sum() / len(dec) * 365), 1), "次")
        return
    out = {}
    for sp in SPECS:
        dec, ret = positions(sp["kind"], **sp["kw"])
        o = stats(dec, ret, COST); o2 = stats(dec, ret, 2 * COST); o0 = stats(dec, ret, 0.0)
        p, n = G.shift_test(dec, ret.fillna(0.0), COST)
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], t_cost2=o2["t"], alpha_cost2=o2["alpha"], t_cost0=o0["t"], alpha_cost0=o0["alpha"], shift_p=p, shift_n=n)
        o["variants"] = {}
        for lab, kw in VAR[sp["id"]]:
            k2 = dict(sp["kw"]); k2.update(kw); d2, r2 = positions(sp["kind"], **k2); s2 = stats(d2, r2, COST); o["variants"][lab] = dict(alpha=s2["alpha"], t=s2["t"])
        c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "平移检验 p < 0.001": p < 0.001}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and p < 0.05) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['start']} 到 {o['end']} | 择时超额 {o['alpha']:+.1%}/年（t {o['t']:.2f}），不扣成本 {o['alpha_cost0']:+.1%}（t {o['t_cost0']:.2f}），成本翻倍 t {o['t_cost2']:.2f} | 训练 {o['alpha_train']:+.1%}（t {o['t_train']:.2f}）/ 验证 {o['alpha_test']:+.1%}（t {o['t_test']:.2f}）| 平移 p {p:.3f} | 在场 {o['in_market']:.0%}，一年换仓 {o['switches_per_year']:.0f} 次 | 规则夏普 {o['rule']['sharpe']:.2f} 回撤 {o['rule']['mdd']:.0%}，持有夏普 {o['hold']['sharpe']:.2f} 回撤 {o['hold']['mdd']:.0%} | 变体 " + "，".join(f"{k} {v['alpha']:+.1%}（t {v['t']:.2f}）" for k, v in o["variants"].items()))
    json.dump(out, open(os.path.join(HERE, "results", "results56.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
