# -*- coding: utf-8 -*-
"""第六十九轮 · “CVD + 订单簿失衡一致才进场”。用法：py r69.py。规则和通过标准见《事先登记_第六十九轮.md》。"""
import json, os
import numpy as np, pandas as pd
import sig69 as S
HERE = os.path.dirname(os.path.abspath(__file__)); HURDLE, NC, FEE = 3.75, 20, 0.00055
TRAIN = set(S.DAYS[:6])
SPECS = [dict(no=257, id="O1", name="CVD 方向和订单簿失衡一致就顺着做，拿 15 分钟", f=S.sig_agree, kw={}),
         dict(no=258, id="O2", name="CVD 背离、订单簿失衡同方向就反着做，拿 15 分钟", f=S.sig_div, kw={})]
VAR = {"O1": [("CVD 门槛 5%", dict(dth=0.05)), ("CVD 门槛 20%", dict(dth=0.20)), ("失衡门槛 10%", dict(oth=0.10)), ("失衡门槛 40%", dict(oth=0.40)), ("CVD 看 5 分钟", dict(w=5)), ("CVD 看 60 分钟", dict(w=60))],
       "O2": [("失衡门槛 10%", dict(oth=0.10)), ("回看 120 分钟", dict(look=120)), ("回看 30 分钟", dict(look=30))]}
COMP = {"O1": [("只用 CVD", dict(use_obi=False)), ("只用订单簿失衡", dict(use_cvd=False))], "O2": [("只用背离，不看订单簿", dict(use_obi=False))]}


def run(sp, hold=15, fee=FEE, delay_ms=0, controls=False, **kw):
    k2 = dict(sp["kw"]); k2.update(kw); out = []
    for s in S.SYMS:
        for d in S.DAYS:
            M = S.minutes(s, d); sg = sp["f"](M, **k2); df = S.trades(s, d, sg, hold, fee, delay_ms)
            if len(df) and controls:
                rs = np.random.RandomState(abs(hash((s, d, sp["id"]))) % (2 ** 31)); T, P = S.two_days(s, d); c = []
                for dd in df.d:
                    v = []
                    for k in rs.randint(59, 1440, NC):
                        te = M["t0"] + (int(k) + 1) * S.MIN; e = np.searchsorted(T, te); x = np.searchsorted(T, te + hold * S.MIN)
                        if x < len(T): v.append(dd * (P[x] / P[e] - 1) - 2 * fee)
                    c.append(np.mean(v))
                df["ctrl"] = c; df["edge"] = df.net - df.ctrl
            out.append(df)
    return pd.concat(out, ignore_index=True)


def cl(d, col="net"):
    if not len(d): return dict(n=0, mean=float("nan"), t=float("nan"))
    g = (d.sym + d.day).values; x = d[col].values; m = x.mean(); s = pd.Series(x - m).groupby(g).sum().values; k = len(s)
    se = np.sqrt((s ** 2).sum() * k / (k - 1)) / len(x) if k > 1 else np.nan
    return dict(n=int(len(d)), mean=float(m), t=float(m / se) if se > 0 else float("nan"), win=float((x > 0).mean()))


def main():
    out = {}; P = lambda v: "%+.4f%%" % (100 * v)
    for sp in SPECS:
        df = run(sp, controls=True); df.to_csv(os.path.join(HERE, "results", "trades69_%s.csv" % sp["id"]), index=False); tr = df.day.isin(TRAIN)
        o = dict(no=sp["no"], id=sp["id"], name=sp["name"], all=cl(df), gross=cl(df, "gross"), train=cl(df[tr]), test=cl(df[~tr]), ctrl=cl(df, "ctrl"), edge=cl(df, "edge"),
                 by_sym={k: cl(g) for k, g in df.groupby("sym")}, by_side={("多" if k > 0 else "空"): cl(g) for k, g in df.groupby("d")},
                 stress={"成本翻倍": cl(run(sp, fee=2 * FEE)), "晚 5 秒进场": cl(run(sp, delay_ms=5000))},
                 variants={lab: cl(run(sp, **kw)) for lab, kw in VAR[sp["id"]]},
                 holds={"%d 分钟" % h: dict(net=cl(run(sp, hold=h)), gross=cl(run(sp, hold=h), "gross")) for h in (1, 5, 60, 240)},
                 components={lab: dict(net=cl(x), gross=cl(x, "gross"), edge=cl(x, "edge")) for lab, kw in COMP[sp["id"]] for x in [run(sp, controls=True, **kw)]})
        a = o["all"]
        c = {"每笔净收益为正，t ≥ %.2f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE, "前 6 个月、后 6 个月都为正且 t ≥ 2": o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["train"]["t"] >= 2 and o["test"]["t"] >= 2,
             "比随机时刻进场好，差值 t ≥ 2": o["edge"]["mean"] > 0 and o["edge"]["t"] >= 2, "成本翻倍、晚 5 秒仍为正": all(v["mean"] > 0 for v in o["stress"].values()), "邻近变体全部为正": all(v["mean"] > 0 for v in o["variants"].values())}
        o["checks"] = c; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (a["mean"] > 0 and a["t"] >= 2 and o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["edge"]["mean"] > 0) else "失败"); out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {a['n']} 笔 | 每笔净 {P(a['mean'])}（t {a['t']:.2f}），胜率 {a['win']:.0%} | 不扣成本 {P(o['gross']['mean'])}（t {o['gross']['t']:.2f}）| 前半 {P(o['train']['mean'])}（t {o['train']['t']:.2f}）/ 后半 {P(o['test']['mean'])}（t {o['test']['t']:.2f}）| 随机时刻 {P(o['ctrl']['mean'])}，差 {P(o['edge']['mean'])}（t {o['edge']['t']:.2f}）")
        print("    多空 / 币：" + "；".join(f"{k} {v['n']} 笔 {P(v['mean'])}" for k, v in list(o["by_side"].items()) + list(o["by_sym"].items())) + " | 压力：" + "；".join(f"{k} {P(v['mean'])}" for k, v in o["stress"].items()))
        print("    变体：" + "；".join(f"{k} {P(v['mean'])}（{v['n']} 笔）" for k, v in o["variants"].items()))
        print("    持有时间（净 / 不扣成本）：" + "；".join(f"{k} {P(v['net']['mean'])} / {P(v['gross']['mean'])}（t {v['gross']['t']:.2f}）" for k, v in o["holds"].items()))
        print("    拆开：" + "；".join(f"{k} {v['net']['n']} 笔，净 {P(v['net']['mean'])}，不扣成本 {P(v['gross']['mean'])}（t {v['gross']['t']:.2f}），比随机 {P(v['edge']['mean'])}（t {v['edge']['t']:.2f}）" for k, v in o["components"].items()), flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "results69.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
