# -*- coding: utf-8 -*-
"""第八十二轮（第 297、298 条）：资金费为负（空头拥挤）就持有现货。用法：py r82.py count | py r82.py"""
import json, os, sys
import numpy as np, pandas as pd
from tharness import evaluate
from common import ols_alpha, net_returns
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = "2020-03-01", "2026-10-31", pd.Timestamp("2024-01-01")


def f7_from(events):
    s = pd.Series(events.rate.values, pd.to_datetime(events.calc_time, unit="ms")); day = s.groupby((s.index - pd.Timedelta(seconds=1)).normalize()).sum()
    day = day.asfreq("D").fillna(0.0) if len(day) else day
    return day.rolling(7).sum() * 365 / 7


def eth():
    x = pd.read_csv(os.path.join(D, "spot_ETHUSDT.csv")); x.index = pd.to_datetime(x.open_time, unit="ms"); px = x.close.astype(float)
    f = pd.read_csv(os.path.join(D, "funding_events_btc_eth.csv")); return px, f7_from(f[f.sym == "ETHUSDT"])


def pos_eth(th=0.0, late=0):
    px, f = eth(); p = (f <= th).astype(float).where(f.notna()); return (p.shift(late) if late else p), px


def alts():
    c = pd.read_csv(os.path.join(D, "spot_close_alts.csv.gz"), index_col=0, parse_dates=True); f = pd.read_csv(os.path.join(D, "funding_events_alts.csv.gz"))
    F = {s: f7_from(g) for s, g in f.groupby("sym")}; return c, F


def alt_panel(th=0.0, late=0):
    """每个币：资金费 7 天年化 ≤ th 就持有现货，否则空仓；当天有资金费数据、有价格的币才算。组合 = 这些币的净收益的平均；基准 = 这些币当天涨跌的平均。"""
    c, F = alts(); R = c.pct_change(); P = pd.DataFrame({s: (F[s] <= th).astype(float).where(F[s].notna()).reindex(c.index) for s in F if s in c.columns})
    if late: P = P.shift(late)
    R = R[P.columns]; held = P.shift(1); net = held * R - FEE * (P - held).abs(); ok = held.notna() & R.notna()
    port = net.where(ok).mean(axis=1); mkt = R.where(ok).mean(axis=1); m = (port.index >= START) & (port.index <= END) & ok.any(axis=1).values
    return port[m], mkt[m], P[m], R[m], held[m]


def alt_eval(th=0.0, full=True, cost_mult=1):
    port, mkt, P, R, held = alt_panel(th)
    if cost_mult != 1: port = (held * R - cost_mult * FEE * (P - held).abs()).where(held.notna() & R.notna()).mean(axis=1)
    a, b, t = ols_alpha(port.values, mkt.values); o = dict(alpha=a * 365, t=t)
    if not full: return o
    tr, te = port.index < SPLIT, port.index >= SPLIT; a1, _, t1 = ols_alpha(port[tr].values, mkt[tr].values); a2, _, t2 = ols_alpha(port[te].values, mkt[te].values); oc = alt_eval(th, False, 2)
    # 平移检验：所有币的仓位一起平移 k 天（k 每隔 5 天取一个）
    Pv, Rv = P.values, R.values; n = len(Pv); X = np.column_stack([np.ones(n), mkt.values]); Pi = np.linalg.pinv(X)[0]
    def al(k):
        q = np.roll(Pv, k, axis=0); h = np.vstack([np.full((1, q.shape[1]), np.nan), q[:-1]]); nt = h * Rv - FEE * np.abs(q - h); okk = ~np.isnan(nt); x = np.nanmean(np.where(okk, nt, np.nan), axis=1); x = np.nan_to_num(x); return float(Pi @ x)
    real = al(0); sh = np.array([al(k) for k in range(180, n - 180 + 1, 5)]); sp = float(((sh >= real).sum() + 1) / (len(sh) + 1))
    o.update(n=int(len(port)), alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, alpha_cost2=oc["alpha"], t_cost2=oc["t"], shift_p=sp, share_in=float(np.nanmean(held.values)), coins=int(P.shape[1]),
             by_year={int(y): [float(g.sum()), float(mkt[g.index].sum())] for y, g in port.groupby(port.index.year)})
    o["variants"] = {"年化 ≤ −10%": alt_eval(-0.10, False), "年化 ≤ +5%": alt_eval(0.05, False)}
    c = {"择时超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": sp <= 0.001, "成本翻倍后 t ≥ 2": oc["t"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(port=port, mkt=mkt))


NAMES = {"NF1": (297, "ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓"), "NF2": (298, "41 个山寨币各自资金费 7 天年化 ≤ 0 就持有这个币，等权组合")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        p, px = pos_eth(); p = p.reindex(px.index); p = p[(p.index >= START) & (p.index <= END)].dropna(); print("NF1 %s 起 %d 天，换仓 %d 次，持有 %.1f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        port, mkt, P, R, held = alt_panel(); print("NF2 %d 个币，%d 天，持有的币·天占 %.1f%%，每天平均持有 %.1f 个币" % (P.shape[1], len(port), 100 * np.nanmean(held.values), np.nansum(held.values, axis=1).mean())); return
    R_ = {}; p, px = pos_eth()
    var = {"年化 ≤ −10%": pos_eth(-0.10)[0], "年化 ≤ +5%": pos_eth(0.05)[0], "晚一天": pos_eth(late=1)[0]}
    o, df = evaluate(p, px, START, END, SPLIT, HURDLE, variants=var); o["no"], o["name"], o["id"] = 297, NAMES["NF1"][1], "NF1"; R_["NF1"] = o; df.to_csv(os.path.join(HERE, "results", "detail82_NF1.csv"))
    print(297, "NF1", o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "ann_in", "ann_out")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    o, df = alt_eval(); o["no"], o["name"], o["id"] = 298, NAMES["NF2"][1], "NF2"; R_["NF2"] = o; df.to_csv(os.path.join(HERE, "results", "detail82_NF2.csv"))
    print(298, "NF2", o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "share_in", "coins")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()})
    json.dump(R_, open(os.path.join(HERE, "results", "results82.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
