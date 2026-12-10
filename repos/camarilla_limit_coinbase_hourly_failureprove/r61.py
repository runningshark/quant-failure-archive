# -*- coding: utf-8 -*-
"""第六十一轮 · Coinbase 溢价换成小时数据、晚一小时再照做（检验第 202 条是不是两边报价不同步造成的）。公开的版本只留失败的两条（R1、R3）。用法：py r61.py [count]
溢价 = Coinbase 小时收盘价 ÷ 币安现货小时收盘价 − 1。"""
import json, os, sys
import numpy as np, pandas as pd
import common as G
HERE = os.path.dirname(os.path.abspath(__file__))
COST, HURDLE = 0.001, 3.75
END = pd.Timestamp("2026-10-31 23:00")
SPLIT = pd.Timestamp("2022-01-01")
START = pd.Timestamp("2017-10-01")


def hourly(coin):
    """返回按小时对齐的 (溢价, 币安收盘价)；索引是那一根小时线的收盘时刻。两边任何一边缺的小时是 NaN。"""
    b = pd.read_csv(os.path.join(HERE, "data", "spot1h_%sUSDT.csv" % coin)); b.index = pd.to_datetime(b.open_time, unit="ms") + pd.Timedelta(hours=1)
    c = pd.read_csv(os.path.join(HERE, "data", "coinbase1h_%sUSD.csv" % coin)); c.index = pd.to_datetime(c.time, unit="s") + pd.Timedelta(hours=1)
    b, c = b[~b.index.duplicated()].close.astype(float), c[~c.index.duplicated()].close.astype(float)
    idx = pd.date_range(b.index[0], END + pd.Timedelta(hours=1), freq="h")
    b, c = b.reindex(idx), c.reindex(idx)
    return c / b - 1.0, b


def daily_positions(coin="BTC", delay=1, base=30, late=0):
    """每天 UTC 0 点换仓。信号用 0 点之前 delay 小时那一刻的溢价（delay=1 就是 23 点），和它之前 base 天同一时刻的溢价的平均比，高就持有接下来的一天。
    dec[t]：第 t 天 0 点（第 t 天结束时）决定的仓位；ret[t]：币安现货第 t 天 0 点到 0 点的涨跌。late=1：再晚一整天。"""
    p, b = hourly(coin)
    snap = p[p.index.hour == (24 - delay) % 24]
    snap.index = (snap.index + pd.Timedelta(hours=delay)).normalize() - pd.Timedelta(days=1)       # 归到刚结束的那一天
    px = b[b.index.hour == 0]; px.index = px.index - pd.Timedelta(days=1)                            # 第 t 天结束时的价格
    x = snap - snap.rolling(base, min_periods=base - 3).mean()
    dec = (x > 0).astype(float)[x.notna()]
    days = pd.date_range(dec.index[0], dec.index[-1], freq="D")
    dec = dec.reindex(days).ffill().shift(late).dropna()
    dec = dec[(dec.index >= START) & (dec.index <= END.normalize())]
    ret = px.ffill().pct_change().reindex(dec.index)
    return dec, ret


def stats(dec, ret, cost, ann=365, lags=10):
    net = G.net_returns(dec, ret, cost).iloc[1:]; r = ret.iloc[1:]
    a, b, t = G.ols_alpha(net, r, lags)
    tr = net.index < SPLIT
    atr, _, ttr = G.ols_alpha(net[tr], r[tr], lags); ate, _, tte = G.ols_alpha(net[~tr], r[~tr], lags)
    return dict(alpha=a * ann, beta=b, t=t, alpha_train=atr * ann, t_train=ttr, alpha_test=ate * ann, t_test=tte, in_market=float(dec.mean()), switches_per_year=float(dec.diff().abs().sum() / len(dec) * ann),
                start=str(net.index[0]), end=str(net.index[-1]), n=int(len(net)))


SPECS = [dict(no=236, id="R1", name="BTC：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做）", f="daily", kw=dict(coin="BTC")),
         dict(no=238, id="R3", name="ETH：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做）", f="daily", kw=dict(coin="ETH"))]
VAR = {"daily": [("不晚（0 点的溢价，等于第 202 条的做法）", dict(delay=0)), ("晚 2 小时", dict(delay=2)), ("晚 4 小时", dict(delay=4)), ("晚 12 小时", dict(delay=12)), ("再晚一整天", dict(late=1)), ("和 14 天平均比", dict(base=14)), ("和 60 天平均比", dict(base=60))]}


def run(sp, cost=COST, **kw):
    k = dict(sp["kw"]); k.update(kw)
    if sp["f"] == "daily":
        dec, ret = daily_positions(**k); return dec, ret, stats(dec, ret, cost)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for coin in ("BTC", "ETH"):
            p, b = hourly(coin); q = p[(p.index >= START)]
            print(coin, "小时溢价", len(q), "小时，缺", int(q.isna().sum()), "小时；为正的占", round(float((q > 0).mean() / q.notna().mean()), 3), "；绝对值中位数", round(float(q.abs().median()) * 1e4, 1), "个基点")
        for sp in SPECS:
            dec, ret, _ = (lambda d, r: (d, r, None))(*(daily_positions(**sp["kw"])))
            per = 365 if sp["f"] == "daily" else 8760
            print("第六十一轮", sp["id"], str(dec.index[0]), "到", str(dec.index[-1]), len(dec), "期；持有的占", round(float(dec.mean()), 3), "；一年换仓", round(float(dec.diff().abs().sum() / len(dec) * per), 1), "次；涨跌缺", int(ret.isna().sum()))
            if sp["f"] == "daily":
                d0, _ = daily_positions(delay=0, **sp["kw"]); k = d0.index.intersection(dec.index); print("    和不晚的版本同一天仓位相同的占", round(float((d0[k] == dec[k]).mean()), 3))
        return
    out = {}
    for sp in SPECS:
        dec, ret, o = run(sp); _, _, o2 = run(sp, cost=2 * COST); _, _, o0 = run(sp, cost=0.0)
        p, n = G.shift_test(dec, ret.fillna(0.0), COST)
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], t_cost2=o2["t"], alpha_cost2=o2["alpha"], t_cost0=o0["t"], alpha_cost0=o0["alpha"], shift_p=p, shift_n=n)
        o["variants"] = {}
        for lab, kw in VAR[sp["f"]]:
            _, _, s2 = run(sp, **kw); _, _, s0 = run(sp, cost=0.0, **kw); o["variants"][lab] = dict(alpha=s2["alpha"], t=s2["t"], alpha_cost0=s0["alpha"], t_cost0=s0["t"])
        c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "平移检验 p < 0.001": p < 0.001}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and p < 0.05) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['start']} 到 {o['end']} | 择时超额 {o['alpha']:+.1%}/年（t {o['t']:.2f}），不扣成本 {o['alpha_cost0']:+.1%}（t {o['t_cost0']:.2f}），成本翻倍 t {o['t_cost2']:.2f} | 训练 {o['alpha_train']:+.1%}（t {o['t_train']:.2f}）/ 验证 {o['alpha_test']:+.1%}（t {o['t_test']:.2f}）| 平移 p {p:.4f} | 在场 {o['in_market']:.0%}，一年换仓 {o['switches_per_year']:.0f} 次")
        print("    变体（扣成本 / 不扣成本）：" + "；".join(f"{k} {v['alpha']:+.1%}（t {v['t']:.2f}）/ {v['alpha_cost0']:+.1%}（t {v['t_cost0']:.2f}）" for k, v in o["variants"].items()), flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "results61.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
