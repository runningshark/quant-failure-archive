# -*- coding: utf-8 -*-
"""第六十七轮 · 极端负资金费率（网上的说法）和 EUL 型（先暴涨、再出现极端负费率）。公开的版本只留失败的 4 条（252–255）。用法：py r67.py [count]
规则和通过标准见《事先登记_第六十七轮.md》。"""
import json, os, sys
import numpy as np, pandas as pd
import ev67 as E
HERE = os.path.dirname(os.path.abspath(__file__))
HURDLE, SPLIT, FEE, NC = 3.75, pd.Timestamp("2025-11-01"), 0.001, 20
H = E.HOUR


def sample(kind, th=E.TH, pump=0.30):
    e = EV[EV.fr <= th]
    if kind == "all": return e
    if kind == "first": return e[e.nth == 0]
    return e[(e.nth == 0) & (e.pump24 >= pump)]              # EUL 型


SPECS = [dict(no=252, id="N2", name="极端负费率：结算前 1 分钟开多收资金费，拿 4 小时", kind="all", side=1, enter="before", hold=4 * H, one=True),
         dict(no=253, id="N3", name="极端负费率（每段第一次）：结算后开空，拿 24 小时（出货说）", kind="first", side=-1, enter="after", hold=24 * H, one=False),
         dict(no=254, id="N4", name="EUL 型（之前 24 小时涨 ≥ 30% 后第一次极端负费率）：结算前 1 分钟开多，拿 24 小时（逼空说）", kind="eul", side=1, enter="before", hold=24 * H, one=False),
         dict(no=255, id="N5", name="EUL 型：结算后开空，拿 24 小时（出货说）", kind="eul", side=-1, enter="after", hold=24 * H, one=False)]
VAR = {"N2": [("拿 8 小时", dict(hold=8 * H)), ("拿 24 小时", dict(hold=24 * H)), ("只看 ≤ −1.5%", dict(th=-0.015))],
       "N3": [("拿 8 小时", dict(hold=8 * H)), ("拿 72 小时", dict(hold=72 * H)), ("只看 ≤ −1.5%", dict(th=-0.015))],
       "N4": [("拿 8 小时", dict(hold=8 * H)), ("拿 72 小时", dict(hold=72 * H)), ("涨 ≥ 20%", dict(pump=0.20)), ("涨 ≥ 50%", dict(pump=0.50))],
       "N5": [("拿 8 小时", dict(hold=8 * H)), ("拿 72 小时", dict(hold=72 * H)), ("涨 ≥ 20%", dict(pump=0.20)), ("涨 ≥ 50%", dict(pump=0.50))]}


def run(sp, th=E.TH, pump=0.30, hold=None, fee=FEE, delay=0, controls=False):
    hold = sp["hold"] if hold is None else hold
    e = sample(sp["kind"], th, pump).sort_values(["sym", "t"]); rows = []; busy = {}
    for r in e.itertuples():
        if sp["one"] and r.t < busy.get(r.sym, -1): continue
        x = E.trade(r.sym, r.t + delay, sp["side"], sp["enter"], hold, fee) if delay == 0 else E.trade_at(r.sym, r.t, sp["side"], sp["enter"], hold, fee, delay)
        if x is None or x["bars"] < 0.95 * x["exp_bars"]: continue        # 这段时间 1 分钟线缺太多的不算
        x.update(sym=r.sym, t=r.t, fr=r.fr, pump24=r.pump24); busy[r.sym] = r.t + hold
        if controls: x["ctrl"] = control(sp, r.sym, r.t, hold, fee)
        rows.append(x)
    return pd.DataFrame(rows)


def normal_times(sym):
    """同一个合约、下载到的月份里，资金费 > −0.1%、前后 3 天没有极端负费率的结算时刻。"""
    ft, fr = E.funding(sym); B = E.bars(sym); ex = ft[fr <= E.TH]
    ok = (fr > -0.001) & (ft >= B["t"][0] + E.DAY) & (ft <= B["t"][-1] - 4 * E.DAY)
    if len(ex): ok &= np.min(np.abs(ft[:, None] - ex[None, :]), axis=1) > 3 * E.DAY
    return ft[ok]


def control(sp, sym, T, hold, fee):
    """在 T 前后 30 天里的“正常”结算时刻，随机挑 NC 个，用同样的方向、进场方式、持有时间。返回它们净收益的平均（没有就 NaN）。"""
    c = normal_times(sym); c = c[np.abs(c - T) <= 30 * E.DAY]
    if not len(c): return np.nan
    rs = np.random.RandomState((hash(sym) % 100000 + int(T // E.MIN)) % (2 ** 31)); c = rs.choice(c, min(NC, len(c)), replace=False)
    v = [E.trade(sym, int(u), sp["side"], sp["enter"], hold, fee) for u in c]
    v = [x["net"] for x in v if x is not None and x["bars"] >= 0.95 * x["exp_bars"]]
    return float(np.mean(v)) if v else np.nan


def cl_t(x, g):
    x = np.asarray(x, float); m = x.mean(); G = pd.Series(x - m).groupby(np.asarray(g)).sum().values; k = len(G)
    se = np.sqrt((G ** 2).sum() * k / (k - 1)) / len(x) if k > 1 else np.nan
    return float(m), float(m / se) if se > 0 else np.nan


def stat(d, col="net"):
    if not len(d): return dict(n=0, mean=np.nan, t=np.nan)
    g = d.sym + "_" + pd.to_datetime(d.t, unit="ms").dt.strftime("%G-%V")      # 按合约·周聚类
    m, t = cl_t(d[col].values, g.values)
    return dict(n=int(len(d)), mean=m, t=t, median=float(d[col].median()), win=float((d[col] > 0).mean()))


def main():
    global EV
    EV = pd.read_pickle(os.path.join(HERE, "results", "events67.pkl"))
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for sp in SPECS:
            d = run(sp); tr = pd.to_datetime(d.t, unit="ms") < SPLIT
            nc = run(sp, controls=True).ctrl.notna().sum() if sp["id"] in ("N4", "N5") else -1
            print(sp["no"], sp["id"], "笔数", len(d), "币", d.sym.nunique(), "训练段", int(tr.sum()), "验证段", int((~tr).sum()), "有对照的", int(nc) if nc >= 0 else "-")
        return
    out = {}
    for sp in SPECS:
        d = run(sp, controls=True); d.to_csv(os.path.join(HERE, "results", "trades67_%s.csv" % sp["id"]), index=False)
        tr = pd.to_datetime(d.t, unit="ms") < SPLIT; c = d[d.ctrl.notna()].copy(); c["edge"] = c.net - c.ctrl
        o = dict(no=sp["no"], id=sp["id"], name=sp["name"], all=stat(d), train=stat(d[tr]), test=stat(d[~tr]), gross=stat(d, "gross"), fund_mean=float(d.fund.mean()), ctrl=stat(c, "ctrl"), edge=stat(c, "edge"),
                 edge_train=stat(c[pd.to_datetime(c.t, unit="ms") < SPLIT], "edge"), edge_test=stat(c[pd.to_datetime(c.t, unit="ms") >= SPLIT], "edge"),
                 cost2=stat(run(sp, fee=2 * FEE)), late=stat(run(sp, delay=E.MIN)), worst=float(d.net.min()), worst_adverse=float(d.adverse.max()), p90_adverse=float(d.adverse.quantile(0.9)),
                 yearly={int(y): dict(n=int(len(g)), mean=float(g.net.mean())) for y, g in d.groupby(pd.to_datetime(d.t, unit="ms").dt.year)})
        o["variants"] = {lab: stat(run(sp, **kw)) for lab, kw in VAR[sp["id"]]}
        a = o["all"]
        c_ = {"每笔净收益为正，t ≥ %.2f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["train"]["t"] >= 2 and o["test"]["t"] >= 2,
              "比正常结算时刻好，差值 t ≥ 2": o["edge"]["mean"] > 0 and o["edge"]["t"] >= 2, "成本翻倍、晚 1 分钟仍为正": o["cost2"]["mean"] > 0 and o["late"]["mean"] > 0,
              "邻近变体全部为正": all(v["mean"] > 0 for v in o["variants"].values())}
        o["checks"] = c_
        o["verdict"] = "通过" if all(c_.values()) else ("待观察" if (a["mean"] > 0 and a["t"] >= 2 and o["train"]["mean"] > 0 and o["test"]["mean"] > 0 and o["edge"]["mean"] > 0) else "失败")
        out[sp["id"]] = o
        P = lambda v: "%+.2f%%" % (100 * v)
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {a['n']} 笔 | 每笔净 {P(a['mean'])}（t {a['t']:.2f}），中位 {P(a['median'])}，胜率 {a['win']:.0%} | 价格部分 {P(o['gross']['mean'])}，资金费 {P(o['fund_mean'])}（正 = 收到） | 训练 {P(o['train']['mean'])}（t {o['train']['t']:.2f}，{o['train']['n']} 笔）/ 验证 {P(o['test']['mean'])}（t {o['test']['t']:.2f}，{o['test']['n']} 笔）"
              f" | 正常结算时刻 {P(o['ctrl']['mean'])}，差 {P(o['edge']['mean'])}（t {o['edge']['t']:.2f}，{o['edge']['n']} 笔有对照） | 成本翻倍 {P(o['cost2']['mean'])}，晚 1 分钟 {P(o['late']['mean'])} | 最差一笔 {P(o['worst'])}，持有中最大逆向 {P(o['worst_adverse'])}（90% 分位 {P(o['p90_adverse'])}）")
        print("    变体：" + "；".join(f"{k} {P(v['mean'])}（t {v['t']:.2f}，{v['n']} 笔）" for k, v in o["variants"].items()) + " | 分年：" + "；".join(f"{y} {v['n']} 笔 {P(v['mean'])}" for y, v in o["yearly"].items()), flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "results67.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
