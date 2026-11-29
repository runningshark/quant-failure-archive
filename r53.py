# -*- coding: utf-8 -*-
"""第五十三轮 · 美国 CPI、非农公布日（纽约时间 08:30）。用法：py r53.py [count]"""
import json, os, sys
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
import ev as E
HURDLE = 3.7
M30, H = pd.Timedelta(minutes=30), pd.Timedelta(hours=1)
NY = ZoneInfo("America/New_York")


def at_0830(day):
    """纽约时间 day 那天 08:30 对应的 UTC 时刻（不带时区）。"""
    return pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=8, minute=30, tz=NY).tz_convert("UTC").tz_localize(None)


def dates(series):
    d = pd.read_csv(os.path.join(E.HERE, "data", "release_dates.csv"), parse_dates=["release_date"])
    x = sorted(set(d[d.series == series].release_date))
    return [t for t in x if E.START <= t <= E.END]


def control_days(ev_days, weekdays):
    """对照日：同样是那几个星期几的日子，去掉 CPI、非农公布日和它们前后各一天。"""
    bad = set()
    for s in ("CPIAUCSL", "PAYEMS"):
        for t in dates(s):
            bad |= {t - pd.Timedelta(days=1), t, t + pd.Timedelta(days=1)}
    return [t for t in pd.date_range(E.START, E.END, freq="D") if t.dayofweek in weekdays and t not in bad]


SPECS = [dict(no=185, id="M1", name="CPI 公布后顺着头 30 分钟的方向拿到第二天", series="CPIAUCSL", kind="mom"),
         dict(no=186, id="M2", name="非农公布后顺着头 30 分钟的方向拿到第二天", series="PAYEMS", kind="mom"),
         dict(no=187, id="M3", name="CPI 公布前 24 小时做多", series="CPIAUCSL", kind="pre"),
         dict(no=188, id="M4", name="非农公布前 24 小时做多", series="PAYEMS", kind="pre")]
VAR = {"mom": [("拿 4 小时", dict(hold=4)), ("反着做", dict(flip=True)), ("只做 BTC", dict(coin="BTCUSDT")), ("只做 ETH", dict(coin="ETHUSDT"))],
       "pre": [("公布前 8 小时", dict(pre=8)), ("公布前 48 小时", dict(pre=48)), ("只做 BTC", dict(coin="BTCUSDT")), ("只做 ETH", dict(coin="ETHUSDT"))]}


def one(kind, day, cost, hold=23.5, flip=False, pre=24):
    R = at_0830(day)
    if kind == "pre":
        return E.trade(R - pre * H, R, 1, cost=cost)
    def sig(sym):
        p = E.px(sym)
        if R not in p.index:
            return None
        s = int(np.sign(p.c[R] - p.o[R]))
        return -s if flip else s
    return E.trade(R + M30, R + M30 + pd.Timedelta(hours=hold), None, cost=cost, sig=sig)


def run(sp, days, coin=None, **kw):
    old = E.COINS
    if coin:
        E.COINS = (coin,)
    try:
        return E.table(days, lambda d: (one(sp["kind"], d, E.COST, **kw), one(sp["kind"], d, 2 * E.COST, **kw)) if one(sp["kind"], d, E.COST, **kw) is not None else None)
    finally:
        E.COINS = old


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for s in ("CPIAUCSL", "PAYEMS"):
            d = dates(s); wd = sorted({t.dayofweek for t in d})
            print("第五十三轮", s, "公布日", len(d), "个，2024 年以前", sum(t < E.SPLIT for t in d), "；对照日", len(control_days(d, wd)), "个；星期分布", pd.Series([t.dayofweek for t in d]).value_counts().sort_index().to_dict())
        return
    out = {}
    for sp in SPECS:
        d = dates(sp["series"]); wd = sorted({t.dayofweek for t in d})
        ev, ctl = run(sp, d), run(sp, control_days(d, wd))
        o = E.judge(ev, ctl, HURDLE); o.update(no=sp["no"], id=sp["id"], name=sp["name"])
        o["variants"] = {}
        for lab, kw in VAR[sp["kind"]]:
            x = run(sp, d, **kw); o["variants"][lab] = dict(n=int(len(x)), mean=float(x.net.mean()), t=E.tstat(x.net))
        out[sp["id"]] = o
        ev.assign(id=sp["id"]).to_csv(os.path.join(E.HERE, "results", "trades53_%s.csv" % sp["id"]), index=False)
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['n']} 次，每次净 {o['mean']:+.2%}（t {o['t']:.2f}），毛 {o['gross']:+.2%}，胜率 {o['win']:.0%} | 训练 {o['mean_train']:+.2%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.2%} t {o['t_test']:.2f} | 对照日毛 {o['ctl_gross']:+.2%}，多 {o['vs_ctl']:+.2%}（t {o['vs_ctl_t']:.2f}）| 变体 " + "，".join(f"{k} {v['mean']:+.2%}" for k, v in o["variants"].items()))
    json.dump(out, open(os.path.join(E.HERE, "results", "results53.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
