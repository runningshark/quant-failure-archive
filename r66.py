# -*- coding: utf-8 -*-
"""第六十六轮 · 跨交易所资金费差：币安 U 本位永续和 Deribit 永续，哪边资金费高就空哪边、多另一边，赚两边的差。用法：py r66.py [count]"""
import json, os, sys
import numpy as np, pandas as pd
import common as G
HERE = os.path.dirname(os.path.abspath(__file__))
HURDLE, SPLIT, FILL = 3.75, pd.Timestamp("2024-01-01"), 0.0005      # 每次成交单边 0.05%；换边要平两条腿、开两条腿


def diff(cur):
    fb = os.path.join(HERE, "results", "funding_daily66_%s.csv" % cur)
    if not os.path.exists(os.path.join(HERE, "data", "deribit_funding_%s.csv" % cur)):      # 公开仓库里没有 Deribit 的原始资金费，用按天加总的派生表
        x = pd.read_csv(fb, index_col=0, parse_dates=True); return x.bin - x.der, x
    b = pd.read_csv(os.path.join(HERE, "data", "funding_daily.csv"), index_col=0, parse_dates=True)[cur + "USDT"]
    d = pd.read_csv(os.path.join(HERE, "data", "deribit_funding_%s.csv" % cur)); d.index = pd.to_datetime(d.time_ms, unit="ms") - pd.Timedelta(hours=1)      # 记到这一小时开始的那一天
    dd = d.interest_1h.resample("D").sum(min_count=20)
    x = pd.concat([b, dd], axis=1, keys=["bin", "der"], sort=True).dropna().loc["2020-04-01":"2026-10-31"]
    return x.bin - x.der, x


def run(cur, n=7, fill=FILL, late=0, band=0.0):
    """side[t]：第 t 天结束时的方向（+1 = 空币安、多 Deribit）。最近 n 天资金费差的平均为正取 +1，为负取 −1（绝对值不超过 band 时保持）。第 t+1 天赚 side[t] × 差；换边付 4 次成交的成本，第一次建仓付 2 次。按两条腿各 1 份名义金额算。"""
    df, _ = diff(cur); m = df.rolling(n).mean(); side = np.zeros(len(df)); s = 0.0
    for i in range(len(df)):
        v = m.iloc[i]
        if v == v and abs(v) > band: s = 1.0 if v > 0 else -1.0
        side[i] = s
    side = pd.Series(side, index=df.index).shift(late).fillna(0.0)
    held = side.shift(1).fillna(0.0)
    return held * df - 2 * fill * (side - held).abs(), side, df


def stats(r):
    m = r.index < SPLIT
    return dict(mean=float(r.mean() * 365), t=float(G.nw_t(r.values)), mean_train=float(r[m].mean() * 365), t_train=float(G.nw_t(r[m].values)), mean_test=float(r[~m].mean() * 365), t_test=float(G.nw_t(r[~m].values)), worst=float(r.min()), n=int(len(r)))


SPECS = [dict(no=249, id="X1", name="BTC：币安和 Deribit 永续的资金费差，哪边高空哪边", cur="BTC"), dict(no=250, id="X2", name="ETH：币安和 Deribit 永续的资金费差，哪边高空哪边", cur="ETH")]


def main():
    out = {}
    for sp in SPECS:
        r, side, df = run(sp["cur"])
        if len(sys.argv) > 1 and sys.argv[1] == "count":
            print(sp["id"], str(df.index[0].date()), "到", str(df.index[-1].date()), len(df), "天；空币安那一边的天数占", round(float((side > 0).mean()), 3), "；换边", int((side.diff().abs() == 2).sum()), "次"); continue
        o = stats(r); o.update(no=sp["no"], id=sp["id"], name=sp["name"], switches=int((side.diff().abs() == 2).sum()), short_binance=float((side > 0).mean()), cost2=stats(run(sp["cur"], fill=2 * FILL)[0]), cost0=stats(run(sp["cur"], fill=0.0)[0]), late=stats(run(sp["cur"], late=1)[0]),
                     always_short_binance=float(df.mean() * 365), abs_diff=float(df.abs().mean() * 365))
        o["variants"] = {lab: (lambda s: dict(mean=s["mean"], t=s["t"]))(stats(run(sp["cur"], **kw)[0])) for lab, kw in (("看 3 天", dict(n=3)), ("看 14 天", dict(n=14)), ("看 30 天", dict(n=30)), ("差不到每天 0.01% 不换", dict(band=0.0001)))}
        c = {"每天平均净收益为正，t ≥ %.2f" % HURDLE: o["mean"] > 0 and o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": o["cost2"]["t"] >= 2, "晚一天照做仍为正": o["late"]["mean"] > 0, "邻近变体全部为正": all(v["mean"] > 0 for v in o["variants"].values())}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and o["late"]["mean"] > 0) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['n']} 天，换边 {o['switches']} 次，空币安的天数 {o['short_binance']:.0%} | 年化（按一条腿的名义金额）{o['mean']:+.2%}（t {o['t']:.2f}），训练 {o['mean_train']:+.2%}（t {o['t_train']:.2f}）/ 验证 {o['mean_test']:+.2%}（t {o['t_test']:.2f}）| 零成本 {o['cost0']['mean']:+.2%}（t {o['cost0']['t']:.2f}），成本翻倍 {o['cost2']['mean']:+.2%}（t {o['cost2']['t']:.2f}），晚一天 {o['late']['mean']:+.2%} | 一直空币安 {o['always_short_binance']:+.2%}，差的绝对值年化 {o['abs_diff']:.2%} | 变体 " + "；".join(f"{k} {v['mean']:+.2%}（{v['t']:.2f}）" for k, v in o["variants"].items()), flush=True)
    if out: json.dump(out, open(os.path.join(HERE, "results", "results66.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
