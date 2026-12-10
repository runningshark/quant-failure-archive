# -*- coding: utf-8 -*-
"""
第六十轮：Camarilla 枢轴点改成挂限价单进场（只做 BTC、ETH）。顺着合集第 215、216 条的事后线索：那两条不扣成本时比随手进场好约 0.1R，但市价进场每笔成本 0.14R。
规则和通过标准来自《事先登记_第六十到六十一轮.md》。统计和判定的写法和第十到十二轮、第五十轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
from signals59 import _prev_day

HURDLE = 3.75                                   # 累计 234 个主检验，Bonferroni 校正 3.70，取 3.75
ALL = G.load()                                  # 随手进场的对照按合约编号取数据，所以全部读进来
SERIES = [S for S in ALL if S.sym in ("BTCUSDT", "ETHUSDT")]

KIND = {"fade": dict(mode="fade", mult=1.1), "retest": dict(mode="retest", mult=1.1, nb=6)}
SPECS = [
    dict(rd=60, no=234, id="Q1", name="Camarilla H3 / L3 挂限价单反着做（BTC、ETH）", kind="fade"),
    dict(rd=60, no=235, id="Q2", name="Camarilla H4 / L4 突破后在 H4 / L4 挂限价单等回踩（BTC、ETH）", kind="retest"),
]
SEED = {s["id"]: 6000 + i for i, s in enumerate(SPECS)}
BY_ID = {s["id"]: s for s in SPECS}


def run_market(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, **o):
    """fade：每个 UTC 日一开始在 H3 挂卖单、在 L3 挂买单，当天有效；碰到就成交（开盘就越过的按开盘价成交）；当天开盘已经在线外面的那一边不挂；同一根两边都碰到的都不做。
    止损在 H4 上方 / L4 下方 0.1 个 ATR（ATR 取前一天最后一根的），按挂单价算距离：不到 0.5 个 ATR 放宽到 0.5 个，超过 3 个不做。止盈 Rm 倍。每天每边最多一笔。
    retest：当天第一根收盘高过 H4（低过 L4）以后，在 H4（L4）挂买单（卖单），之后 nb 根以内碰到就成交；止损在 H3 下方（L3 上方）0.1 个 ATR（ATR 取突破那一根的）。每天最多一个突破。
    两种都是：一次一单；成交那一根不算止盈；最长持有 hold 根。late=1：挂单晚一根才生效。"""
    cfg = dict(KIND[kind]); cfg.update(o)
    m, out = cfg["mult"], []
    for S in SERIES:
        ph, pl, pc, day = _prev_day(S)
        busy = -1
        if cfg["mode"] == "fade":
            cur, did, start = None, None, 0
            for u in range(1, S.n):
                if day[u] != cur:
                    cur, start, did = day[u], u, {1: False, -1: False}
                    A0 = S.atr[u - 1]
                    ok = ph[u] == ph[u] and A0 > 0
                    if ok:
                        R = ph[u] - pl[u]
                        lv = {-1: (pc[u] + R * m / 4, pc[u] + R * m / 2 + 0.1 * A0), 1: (pc[u] - R * m / 4, pc[u] - R * m / 2 - 0.1 * A0)}
                        e0 = S.o[u + late] if u + late < S.n and day[u + late] == cur else None      # 挂单生效那一根的开盘价
                        if e0 is None:
                            ok = False
                        else:
                            did[-1], did[1] = e0 >= lv[-1][0], e0 <= lv[1][0]
                if not ok or u < start + late or u <= busy or not S.inu[u]:
                    continue
                hit = {-1: (not did[-1]) and S.h[u] >= lv[-1][0], 1: (not did[1]) and S.l[u] <= lv[1][0]}
                if hit[-1] and hit[1]:
                    did[-1] = did[1] = True
                    continue
                for d in (-1, 1):
                    if not hit[d]:
                        continue
                    did[d] = True
                    Ep, Sp = lv[d]
                    D = d * (Ep - Sp)
                    if D < 0.5 * A0:
                        D = 0.5 * A0; Sp = Ep - d * D
                    if D > 3.0 * A0:
                        continue
                    F = min(S.o[u], Ep) if d > 0 else max(S.o[u], Ep)
                    Tp = Ep + d * Rm * D
                    x, px, typ = G.run_trade(S, u, d, F, Sp, Tp, True, hold, optimistic)
                    out.append(G.book(S, u - 1, u, d, F, Ep, Sp, Tp, D, True, x, px, typ, cost_mult))
                    busy = x
        else:
            cur, done = None, False
            for t in range(S.n):
                if day[t] != cur:
                    cur, done = day[t], False
                A = S.atr[t]
                if done or not (ph[t] == ph[t] and A > 0):
                    continue
                R = ph[t] - pl[t]
                h3, l3, h4, l4 = pc[t] + R * m / 4, pc[t] - R * m / 4, pc[t] + R * m / 2, pc[t] - R * m / 2
                d = 1 if S.c[t] > h4 else (-1 if S.c[t] < l4 else 0)
                if d == 0:
                    continue
                done = True
                if t <= busy:
                    continue
                Ep, Sp = (h4, h3 - 0.1 * A) if d > 0 else (l4, l3 + 0.1 * A)
                D = d * (Ep - Sp)
                if D < 0.5 * A:
                    D = 0.5 * A; Sp = Ep - d * D
                if D > 3.0 * A:
                    continue
                for u in range(t + 1 + late, min(t + late + cfg["nb"], S.n - 1) + 1):
                    if not ((S.l[u] <= Ep) if d > 0 else (S.h[u] >= Ep)):
                        continue
                    if not S.inu[u]:
                        break
                    F = min(S.o[u], Ep) if d > 0 else max(S.o[u], Ep)
                    Tp = Ep + d * Rm * D
                    x, px, typ = G.run_trade(S, u, d, F, Sp, Tp, True, hold, optimistic)
                    out.append(G.book(S, t, u, d, F, Ep, Sp, Tp, D, True, x, px, typ, cost_mult))
                    busy = x
                    break
    return out


def ctrl_for(spec, tr, optimistic=False):
    return G.controls(ALL, tr, seed=SEED[spec["id"]], optimistic=optimistic)


def run(spec, **kw):
    tr = pd.DataFrame(run_market(spec["kind"], **kw))
    if len(tr):
        tr = tr.sort_values(["t_e", "sym"]).reset_index(drop=True)
    return tr


VAR = {
    "fade": [("系数 1.0", dict(mult=1.0)), ("系数 1.2", dict(mult=1.2)), ("止盈 1R", dict(Rm=1.0)), ("止盈 3R", dict(Rm=3.0))],
    "retest": [("挂单有效 3 根", dict(nb=3)), ("挂单有效 12 根", dict(nb=12)), ("系数 1.0", dict(mult=1.0)), ("止盈 3R", dict(Rm=3.0))],
}


def variants(spec):
    return VAR[spec["kind"]]


def count_fills():
    """只数成交的笔数，不算任何收益。"""
    out = {}
    for sp in SPECS:
        tr = pd.DataFrame(run_market(sp["kind"]))
        out[sp["id"]] = dict(n=int(len(tr)), long=int((tr.d > 0).sum()), short=int((tr.d < 0).sum()), train=int((pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT).sum()), s_atr_median=float(tr.s_atr.median()))
    return out


# ---------------- 统计和判定（和第十轮相同） ----------------

def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = G.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = G.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float(tr.R_cost.mean()), fund=float(tr.R_fund.mean()),
             exits={k: float(v) for k, v in tr.exit.value_counts(normalize=True).items()})
    return s


def split(tr):
    m = pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT
    return tr[m.values], tr[~m.values]


def edge_stats(tr, ctrl, lo=G.START, hi=G.LAST_DAY):
    ok = np.isfinite(ctrl)
    ed = tr.R_gross.values[ok] - ctrl[ok]
    x = G.daily(ed, tr.t_e.values[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(ed.mean()) if len(ed) else float("nan"), t=G.nw_t(x.values),
                actual=float(tr.R_gross.values[ok].mean()) if len(ed) else float("nan"), ctrl=float(np.mean(ctrl[ok])) if len(ed) else float("nan"))


def evaluate(spec, quick=False):
    sid = spec["id"]
    tr = run(spec)
    ctrl, cnt = ctrl_for(spec, tr)
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    trn, te = split(tr)
    mtr = np.asarray(pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT)
    res = dict(rd=spec["rd"], no=spec["no"], id=sid, name=spec["name"], kind=spec["kind"])
    res["all"] = net_stats(tr)
    res["train"] = net_stats(trn, G.START, G.SPLIT + pd.Timedelta(days=2))
    res["test"] = net_stats(te, G.SPLIT, G.LAST_DAY)
    res["edge"] = edge_stats(tr, ctrl)
    res["edge_train"] = edge_stats(tr[mtr], ctrl[mtr], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = edge_stats(tr[~mtr], ctrl[~mtr], G.SPLIT, G.LAST_DAY)
    res["ctrl_missing"] = int((~np.isfinite(ctrl)).sum())
    res["ctrl_mean_n"] = float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0
    if quick:
        return res, tr
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一根 K 线", dict(late=1)), ("零成本", dict(cost_mult=0.0)),
                      ("同一根 K 线里先算止盈", dict(optimistic=True)), ("最长持有 24 根", dict(hold=24))):
        s2 = net_stats(run(spec, **kw))
        stress[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"])
    var = {}
    for label, kw in variants(spec):
        s2 = net_stats(run(spec, **kw))
        var[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"], win=s2["win"])
    res.update(stress=stress, variants=var)
    # 登记里列出的另外报告：同一根 K 线里先算止盈时，随机对照也这样算
    tro = run(spec, optimistic=True)
    co, _ = ctrl_for(spec, tro, optimistic=True)
    eo = edge_stats(tro, co)
    ph = dict(opt_actual=eo["actual"], opt_ctrl=eo["ctrl"], opt_edge=eo["mean"], opt_t=eo["t"], opt_net=float(tro.R_net.mean()))
    res["posthoc"] = ph
    res["long"] = net_stats(tr[tr.d > 0])
    res["short"] = net_stats(tr[tr.d < 0])
    ty = pd.to_datetime(tr.t_e, unit="ms")
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), total=float(g.R_net.sum()), gross=float(g.R_gross.mean()),
                                  edge=float((g.R_gross - g.ctrl).mean()))
                     for y, g in tr.groupby(ty.dt.year.values)}
    bysym = tr.groupby("sym").agg(n=("R_net", "size"), mean=("R_net", "mean"), gross=("R_gross", "mean"))
    res["by_symbol"] = {k: dict(n=int(v.n), mean=float(v["mean"]), gross=float(v.gross)) for k, v in bysym.sort_values("n", ascending=False).iterrows()}
    hr = ty.dt.hour.values
    res["by_hour"] = {int(hh): dict(n=int(len(g)), gross=float(g.R_gross.mean()), edge=float((g.R_gross - g.ctrl).mean()))
                      for hh, g in tr.groupby(hr // 4 * 4)}
    res["R_dist"] = {q: float(tr.R_net.quantile(q)) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)}
    a, trn_, te_ = res["all"], res["train"], res["test"]
    ed, et, ev = res["edge"], res["edge_train"], res["edge_test"]
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(stress[k]["mean"] > 0 for k in ("成本翻倍", "晚一根 K 线"))
    c = {"扣成本后为正，组合 t ≥ %.2f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE,
         "超出随机进场的部分为正，t ≥ %.2f" % HURDLE: ed["mean"] > 0 and ed["t"] >= HURDLE,
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出随机进场的部分两段都为正": bool(trn_["mean"] > 0 and te_["mean"] > 0 and trn_["t"] >= 2.0 and te_["t"] >= 2.0 and et["mean"] > 0 and ev["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": all_pos and two_thirds,
         "两项压力测试后扣成本仍为正": st_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["mean"] > 0 and a["t"] >= 2.0 and ed["mean"] > 0 and ed["t"] >= 2.0 and trn_["mean"] > 0 and te_["mean"] > 0 and all_pos and st_ok:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict)
    return res, tr


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o
