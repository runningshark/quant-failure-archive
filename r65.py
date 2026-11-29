# -*- coding: utf-8 -*-
"""第六十五轮 · 期权的期限结构：只在“近月比平时更便宜”（一周隐含波动率 ÷ 30 天的 DVOL 低于它之前 26 周的中位数）的那些周卖一周的宽跨。用法：py r65.py [count]
一周期权的成交来自 Deribit（和第四、五十一轮同一份数据），DVOL 是 Deribit 的 30 天波动率指数（2021-03-24 起）。"""
import json, os, sys
import numpy as np, pandas as pd
import common as G, r51
HERE = os.path.dirname(os.path.abspath(__file__))
HURDLE, SPLIT = 3.75, pd.Timestamp("2024-01-01")


def dvol(cur):
    d = pd.read_csv(os.path.join(HERE, "data", "dvol_%s.csv" % cur)); d.index = pd.to_datetime(d.time_ms, unit="ms") + pd.Timedelta(hours=12)      # 这一根 12 小时线收完的时刻
    return d.close.astype(float)


def table(cur, off=0.05, near=0.03, **kw):
    """每个到期日一行：宽跨（卖 +off 的看涨和 −off 的看跌）的收益、标的涨跌、进场那个周五上午的一周隐含波动率（行权价离现价 near 以内的成交的中位数）、周五 0 点的 DVOL。"""
    fb = os.path.join(HERE, "results", "weeks65_%s.csv" % cur)
    if not os.path.exists(os.path.join(r51.DATA, "trades_%s.csv.gz" % cur)) and off == 0.05 and near == 0.03 and not kw:      # 公开仓库里没有逐笔成交，用每周的派生表
        return pd.read_csv(fb, index_col=0, parse_dates=["expiry", "friday"])
    c, p = r51.weeks(cur, "call", off=off, **kw), r51.weeks(cur, "put", off=off, **kw)
    w = pd.DataFrame(dict(r=c.r + p.r, friday=c.friday, move=c.move)).dropna()
    T, _ = r51.data(cur); lo, hi = r51.WINDOWS["am"]
    T = T[(T.hour >= lo) & (T.hour < hi) & ((T.strike / T.index_price - 1).abs() <= near)]
    iv = T.groupby("friday").iv.median()
    dv = dvol(cur)
    w["iv1w"] = iv.reindex(w.friday.values).values
    w["dvol"] = [dv[:f].iloc[-1] if len(dv[:f]) else np.nan for f in w.friday]       # 不晚于周五 0 点收完的最后一根
    return w.dropna()


def run(cur, gate="contango", look=26, **kw):
    """ratio = 一周隐含波动率 ÷ DVOL。contango：这一周的 ratio 低于它之前 look 周的中位数（近月比平时更便宜）才卖；back：不低于才卖；all：每周都卖。前 look 周没有中位数，不做。"""
    w = table(cur, **kw); ratio = w.iv1w / w.dvol; med = ratio.shift(1).rolling(look).median()
    w = w[med.notna()]; ratio, med = ratio[w.index], med[w.index]
    on = (ratio < med) if gate == "contango" else ((ratio >= med) if gate == "back" else pd.Series(True, index=w.index))
    return w.r.where(on, 0.0), w.move, on, w


def stats(r, und):
    a, b, t = G.ols_alpha(r, und.abs(), 4); m = r.index < SPLIT       # 卖宽跨的收益主要和涨跌的幅度有关，所以对 |涨跌| 回归
    mt, m1, m2 = G.nw_t(r.values, 4), G.nw_t(r[m].values, 4), G.nw_t(r[~m].values, 4)
    return dict(mean=float(r.mean() * 52), t=float(mt), mean_train=float(r[m].mean() * 52), t_train=float(m1), mean_test=float(r[~m].mean() * 52), t_test=float(m2), worst=float(r.min()), n=int(len(r)))


SPECS = [dict(no=247, id="T1", name="BTC：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨", cur="BTC"), dict(no=248, id="T2", name="ETH：一周隐含波动率相对 DVOL 比平时低的周才卖一周的 5% 宽跨", cur="ETH")]


def main():
    out = {}
    for sp in SPECS:
        r, und, on, w = run(sp["cur"])
        if len(sys.argv) > 1 and sys.argv[1] == "count":
            print(sp["id"], str(w.index[0].date()), "到", str(w.index[-1].date()), len(w), "周；近月便宜的周", int(on.sum()), "；训练段", int((w.index < SPLIT).sum()), "周"); continue
        o = stats(r, und); ra, _, _, _ = run(sp["cur"], gate="all"); rb, _, _, _ = run(sp["cur"], gate="back")
        d = w.r[on].mean() - w.r[~on].mean(); se = np.sqrt(w.r[on].var() / on.sum() + w.r[~on].var() / (~on).sum())
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], weeks_on=int(on.sum()), always=stats(ra, und), back_only=stats(rb, und), per_week_on=float(w.r[on].mean()), per_week_off=float(w.r[~on].mean()), diff=float(d), diff_t=float(d / se),
                 stress=stats(run(sp["cur"], sell_mult=0.95)[0], und))
        o["variants"] = {lab: (lambda s: dict(mean=s["mean"], t=s["t"]))(stats(run(sp["cur"], **kw)[0], und)) for lab, kw in (("和之前 13 周比", dict(look=13)), ("和之前 52 周比", dict(look=52)), ("行权价离现价 3%", dict(off=0.03)), ("行权价离现价 8%", dict(off=0.08)), ("下午进场", dict(window="pm")))}
        c = {"每周平均收益为正，t ≥ %.2f" % HURDLE: o["mean"] > 0 and o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "卖价打 95 折后 t ≥ 2": o["stress"]["t"] >= 2, "做的周比不做的周好，差值 t ≥ 2": o["diff"] > 0 and o["diff_t"] >= 2}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and o["diff"] > 0) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['n']} 周里做 {o['weeks_on']} 周 | 年化 {o['mean']:+.1%}（t {o['t']:.2f}），训练 {o['mean_train']:+.1%}（t {o['t_train']:.2f}）/ 验证 {o['mean_test']:+.1%}（t {o['t_test']:.2f}），最差一周 {o['worst']:+.1%} | 每周都卖 {o['always']['mean']:+.1%}（t {o['always']['t']:.2f}）；只在近月贵的周卖 {o['back_only']['mean']:+.1%}（t {o['back_only']['t']:.2f}）| 做的周每周 {o['per_week_on']:+.2%}，不做的周 {o['per_week_off']:+.2%}，差 {o['diff']:+.2%}（t {o['diff_t']:.2f}）| 卖价打 95 折 t {o['stress']['t']:.2f} | 变体 " + "；".join(f"{k} {v['mean']:+.1%}（{v['t']:.2f}）" for k, v in o["variants"].items()), flush=True)
    if out: json.dump(out, open(os.path.join(HERE, "results", "results65.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
