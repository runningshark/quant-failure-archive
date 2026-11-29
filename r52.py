# -*- coding: utf-8 -*-
"""第五十二轮 · 期权月度到期日（每月最后一个周五 08:00 UTC，季度合约交割也在这一刻）前后。用法：py r52.py [count]"""
import json, os, sys
import pandas as pd
import ev as E
HURDLE = 3.7
H = pd.Timedelta(hours=1)


def fridays():
    d = pd.date_range(E.START, E.END, freq="W-FRI")
    last = [x for x in d if (x + pd.Timedelta(days=7)).month != x.month]
    other = [x for x in d if x not in set(last)]
    return [x + 8 * H for x in last], [x + 8 * H for x in other]


SPECS = [dict(no=183, id="E1", name="到期后做多 72 小时（周五 08:00 进，周一 08:00 出）", a=0, b=72, d=1),
         dict(no=184, id="E2", name="到期前 48 小时做空（周三 08:00 进，周五 08:00 出）", a=-48, b=0, d=-1)]
VAR = [("只做季度到期（3、6、9、12 月）", dict(quarterly=True)), ("只持有 24 小时", dict(short=True)), ("只做 BTC", dict(coin="BTCUSDT")), ("只做 ETH", dict(coin="ETHUSDT"))]


def run(sp, times, short=False, coin=None):
    a, b = sp["a"], sp["b"]
    if short:
        a, b = (0, 24) if sp["d"] > 0 else (-24, 0)
    old = E.COINS
    if coin:
        E.COINS = (coin,)
    try:
        return E.table(times, lambda t: (E.trade(t + a * H, t + b * H, sp["d"]), E.trade(t + a * H, t + b * H, sp["d"], cost=2 * E.COST))
                       if E.trade(t + a * H, t + b * H, sp["d"]) is not None else None)
    finally:
        E.COINS = old


def main():
    last, other = fridays()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        print("第五十二轮：到期的周五", len(last), "个（其中季度", sum(t.month % 3 == 0 for t in last), "个），其他周五", len(other), "个；2024 年以前", sum(t < E.SPLIT for t in last)); return
    out = {}
    for sp in SPECS:
        ev, ctl = run(sp, last), run(sp, other)
        o = E.judge(ev, ctl, HURDLE); o.update(no=sp["no"], id=sp["id"], name=sp["name"])
        o["variants"] = {}
        for lab, kw in VAR:
            tt = [t for t in last if t.month % 3 == 0] if kw.get("quarterly") else last
            kk = {k: v for k, v in kw.items() if k != "quarterly"}
            x = run(sp, tt, **kk); o["variants"][lab] = dict(n=int(len(x)), mean=float(x.net.mean()), t=E.tstat(x.net))
        out[sp["id"]] = o
        ev.assign(id=sp["id"]).to_csv(os.path.join(E.HERE, "results", "trades52_%s.csv" % sp["id"]), index=False)
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['n']} 次，每次净 {o['mean']:+.2%}（t {o['t']:.2f}），毛 {o['gross']:+.2%}，胜率 {o['win']:.0%} | 训练 {o['mean_train']:+.2%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.2%} t {o['t_test']:.2f} | 其他周五毛 {o['ctl_gross']:+.2%}，多 {o['vs_ctl']:+.2%}（t {o['vs_ctl_t']:.2f}）| 变体 " + "，".join(f"{k} {v['mean']:+.2%}" for k, v in o["variants"].items()))
    json.dump(out, open(os.path.join(E.HERE, "results", "results52.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
