# -*- coding: utf-8 -*-
"""第八十七轮（第 311–313 条）：加密货币的再平衡溢价（Quantpedia #0701，Hanicova 和 Vojtko 2021）。用法：py r87.py count | py r87.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import nw_t
import statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data", "cm")
HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = pd.Timestamp("2018-01-01"), pd.Timestamp("2026-05-22"), pd.Timestamp("2022-01-01")
PAPER = "bat btc btg dgb eth fun lrc_eth ltc mana neo omg snt xlm xmr xrp xvg zec zrx".split()   # 论文 27 个币里 2018-01-01 有价格的 18 个
EXCL = set("usdt usdt_avaxc usdt_eth usdt_omni usdt_trx usdc usdc_avaxc usdc_eth usdc_trx dai sai busd tusd tusd_eth tusd_trx pax gusd husd usdk lusd_eth frax_eth usdd_eth usde_eth susde_eth sdai_eth usdm_eth pyusd_eth crvusd_eth fdusd_eth eurc_eth buidl_eth paxg xaut wbtc renbtc hbtc weth bnb_eth leo_eth avaxp avaxx flow_native pol_eth wnxm hedg".split())
_C = {}


def panel():
    if "p" not in _C:
        P, C = {}, {}
        for f in sorted(os.listdir(D)):
            a = f[:-4]
            if a in EXCL: continue
            x = pd.read_csv(os.path.join(D, f), parse_dates=["time"]).set_index("time")
            if "CapMrktCurUSD" not in x or x.PriceUSD.notna().sum() < 120: continue
            P[a], C[a] = x.PriceUSD, x.CapMrktCurUSD
        P, C = pd.DataFrame(P).sort_index(), pd.DataFrame(C).sort_index(); _C["p"] = (P[(P.index >= START - pd.Timedelta(days=120)) & (P.index <= END)], C[(C.index >= START - pd.Timedelta(days=120)) & (C.index <= END)])
    return _C["p"]


def universes(kind, top=50, reset="M"):
    """每个重置日（第一天、以后每个月 / 季度第一天）的币池：RB1 是论文的 18 个币；RB2、RB3 是前一天市值前 top 名、价格历史 ≥ 90 天的币。"""
    P, C = panel(); days = P.index[(P.index >= START) & (P.index <= END)]; per = days.to_period(reset); first = days[np.r_[True, per[1:] != per[:-1]]]; age = P.notna().cumsum(); U = {}
    for d in first:
        if kind == "RB1": U[d] = [a for a in PAPER if pd.notna(P.at[d, a])]
        else:
            y = d - pd.Timedelta(days=1); cap = C.loc[y]; ok = (age.loc[d] >= 90) & cap.notna() & P.loc[d].notna(); U[d] = list(cap[ok].sort_values(ascending=False).index[:top])
    if kind == "RB1": U = {first[0]: U[first[0]]}          # 论文：币池固定，只在开始时建一次
    return U


def simulate(kind, x=0.7, top=50, reset="M", every=1, cost=FEE):
    """多头：币池等权，每 every 天调回等权；空头：同一币池在重置日等权买入以后不再调仓（权重随价格漂移），规模是多头的 x 倍，两腿比例每天调回。
    同一个币的多头和空头合并成一个净头寸；每天收盘按目标头寸交易，成本 = cost × 换手金额。返回每天的净收益和对照（币池等权买入持有、每天调回等权）的收益。"""
    P, _ = panel(); R = P.pct_change(fill_method=None); days = P.index[(P.index >= START) & (P.index <= END)]; U = universes(kind, top, reset)
    pos = pd.Series(0.0, index=P.columns); E = 1.0; bh = None; uni = []; out = []; mk = []; k = 0
    for i, d in enumerate(days):
        r = R.loc[d].reindex(P.columns)
        if i > 0:
            rr = r.fillna(0.0); dead = r.isna() & (pos != 0); pnl = float((pos * rr).sum()); pos = pos * (1 + rr); E_new = E + pnl
            mk.append(float(rr[uni].mean()) if uni else 0.0); bh = bh * (1 + rr[bh.index]) if bh is not None else None
        else: E_new = E
        if d in U: uni = U[d]; bh = pd.Series(1.0 / len(uni), index=uni); k = 0
        alive = [a for a in uni if pd.notna(P.at[d, a])]; uni = alive; bh = bh[[a for a in bh.index if a in alive]]
        if k % every == 0 or d in U: L = pd.Series(1.0 / len(alive), index=alive)
        else: L = (pos_long * (1 + r.fillna(0.0)[pos_long.index])); L = L / L.sum()
        pos_long = L.copy(); S = bh / bh.sum(); tgt = (L.reindex(P.columns, fill_value=0) - x * S.reindex(P.columns, fill_value=0)) * E_new
        c = cost * float((tgt - pos).abs().sum()); E_new -= c
        if i > 0: out.append((d, (E_new - E) / E))
        pos = tgt * (E_new / (E_new + c)) if E_new + c != 0 else tgt; E = E_new; k += 1
    net = pd.Series(dict(out)); return net, pd.Series(mk, index=net.index)


def alpha(net, mkt, lags=10):
    m = sm.OLS(net.values, sm.add_constant(mkt.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=lags, use_correction=False)); return float(m.params[0]) * 365, float(m.params[1]), float(m.tvalues[0])


NAMES = {"RB1": (311, "论文原样：18 个币等权每天调仓做多，同样的币买入持有不调仓做空 70%"), "RB2": (312, "市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池"),
         "RB3": (313, "同 312，但多头每周调一次（少付成本）")}
ARGS = {"RB1": dict(x=0.7), "RB2": dict(x=1.0), "RB3": dict(x=1.0, every=7)}
VARS = {"RB1": {"做空 50%": dict(x=0.5), "做空 90%": dict(x=0.9)}, "RB2": {"前 30": dict(x=1.0, top=30), "每季度换币池": dict(x=1.0, reset="Q")}, "RB3": {"前 30": dict(x=1.0, every=7, top=30), "每季度换币池": dict(x=1.0, every=7, reset="Q")}}


def run(k):
    net, mkt = simulate(k, **ARGS[k]); a, b, t = alpha(net, mkt); tr, te = net.index < SPLIT, net.index >= SPLIT
    a1, _, t1 = alpha(net[tr], mkt[tr]); a2, _, t2 = alpha(net[te], mkt[te]); n2, m2 = simulate(k, cost=2 * FEE, **ARGS[k]); ac, _, tc = alpha(n2, m2); g, mg = simulate(k, cost=0.0, **ARGS[k]); ag, _, tg = alpha(g, mg)
    eq = (1 + net).cumprod(); o = dict(n=int(len(net)), alpha=a, beta=b, t=t, gross_alpha=ag, t_gross=tg, alpha_train=a1, t_train=t1, alpha_test=a2, t_test=t2, alpha_cost2=ac, t_cost2=tc,
                                      mean=float(net.mean() * 365), mkt_mean=float(mkt.mean() * 365), eq_rule=float(eq.iloc[-1]), mdd=float((eq / eq.cummax() - 1).min()), cost_drag=float((g - net).mean() * 365),
                                      by_year={int(y): float((1 + s).prod() - 1) for y, s in net.groupby(net.index.year)}, variants={})
    for lab, kw in VARS[k].items(): nv, mv = simulate(k, **kw); av, _, tv = alpha(nv, mv); o["variants"][lab] = dict(alpha=av, t=tv)
    c = {"超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {a_: bool(b_) for a_, b_ in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(net=net, mkt=mkt))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in NAMES:
            U = universes(k, **{a: b for a, b in ARGS[k].items() if a in ("top", "reset")}); d0 = sorted(U); print(k, "重置 %d 次；首次 %d 个币，最后一次 %d 个币；首次：%s" % (len(U), len(U[d0[0]]), len(U[d0[-1]]), " ".join(U[d0[0]][:20])))
        return
    R = {}
    for k in NAMES:
        o, df = run(k); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail87_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_year", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results87.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
