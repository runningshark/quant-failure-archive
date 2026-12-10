"""第四十二轮 · 规模因子（多小市值、空大市值），每周调仓。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import common as G
COST, HURDLE = 0.001, 3.6
START, END, SPLIT = pd.Timestamp("2020-07-06"), pd.Timestamp("2026-05-18"), pd.Timestamp("2024-01-01")
def load(end=None):
    P = pd.read_csv(os.path.join(HERE, "data", "perp_close.csv.gz"), index_col=0, parse_dates=True); M = pd.read_csv(os.path.join(HERE, "data", "mcap.csv.gz"), index_col=0, parse_dates=True)
    return (P, M) if end is None else (P.loc[:end], M.loc[:end])
def weights(P, M, day, groups=3, vw=False, drop=()):
    """周一 00:00 的目标权重：用到前一天（周日）的收盘价和市值。"""
    prev = day - pd.Timedelta(days=1)
    if prev not in P.index or prev not in M.index: return pd.Series(dtype=float)
    ok = [c for c in P.columns if c not in drop and not np.isnan(P.at[prev, c]) and P[c].first_valid_index() + pd.Timedelta(days=30) <= day and c in M.columns and not np.isnan(M.at[prev, c])]
    m = M.loc[prev, ok].sort_values(); n = len(m) // groups
    if n < 2: return pd.Series(dtype=float)
    small, big = m.index[:n], m.index[-n:]
    w = pd.Series(0.0, index=ok)
    if vw: w[small] = m[small] / m[small].sum(); w[big] = -m[big] / m[big].sum()
    else: w[small] = 1.0 / n; w[big] = -1.0 / n
    return w
def run(P, M, cost=COST, **kw):
    days = pd.date_range(START, END, freq="W-MON"); rows = []; w_old = pd.Series(dtype=float)
    for day in days:
        nxt = day + pd.Timedelta(days=7); a, b = day - pd.Timedelta(days=1), nxt - pd.Timedelta(days=1)
        if b not in P.index: break
        w = weights(P, M, day, **kw)
        w = w[[c for c in w.index if not np.isnan(P.at[b, c])]]                     # 到下周一还有价格的才做（登记里写明的条件）
        if (w > 0).sum(): w[w > 0] /= w[w > 0].sum()
        if (w < 0).sum(): w[w < 0] /= -w[w < 0].sum()
        r = P.loc[b, w.index] / P.loc[a, w.index] - 1
        allc = w.index.union(w_old.index); turn = float((w.reindex(allc, fill_value=0) - w_old.reindex(allc, fill_value=0)).abs().sum())
        rows.append(dict(day=day, n=int(len(w)), long=float((w[w > 0] * r[w > 0]).sum()), short=float((w[w < 0] * r[w < 0]).sum()), turn=turn, ew=float(r.mean())))
        w_old = w * (1 + r) if len(w) else w                                         # 一周以后权重随价格漂移
    T = pd.DataFrame(rows).set_index("day"); T["gross"] = T.long + T.short; T["net"] = T.gross - cost * T.turn
    return T
def stats(T):
    x = T.net; tr = x.index < SPLIT
    o = dict(weeks=int(len(x)), ann=float(x.mean() * 52), t=G.nw_t(x.values, 4), t_train=G.nw_t(x[tr].values, 4), t_test=G.nw_t(x[~tr].values, 4), mean_train=float(x[tr].mean() * 52), mean_test=float(x[~tr].mean() * 52),
             ann_zero=float(T.gross.mean() * 52), t_zero=G.nw_t(T.gross.values, 4), long_ann=float(T.long.mean() * 52), short_ann=float(T.short.mean() * 52), turn=float(T.turn.mean()), mdd=G.perf(x, 52)["mdd"], n_assets=float(T.n.median()),
             years={int(y): float(v) for y, v in x.groupby(x.index.year).sum().items()})
    return o
def main():
    P, M = load(); T = run(P, M); o = stats(T); o["t_cost2"] = G.nw_t(run(P, M, cost=2 * COST).net.values, 4)
    o["verdict"] = G.verdict(o["t"], o["t_train"], o["t_test"], o["mean_train"], o["mean_test"], o["t_cost2"], HURDLE)
    v = {"分五组": stats(run(P, M, groups=5)), "按市值加权": stats(run(P, M, vw=True)), "去掉 BTC、ETH": stats(run(P, M, drop=("BTCUSDT", "ETHUSDT")))}
    o["variants"] = {k: dict(ann=x["ann"], t=x["t"]) for k, x in v.items()}
    ex = T.long - T.ew; o["long_only_excess_ann"] = float(ex.mean() * 52); o["long_only_excess_t"] = G.nw_t(ex.values, 4)
    T.to_csv(os.path.join(HERE, "results", "weekly42.csv")); json.dump({"Z1": o}, open(os.path.join(HERE, "results", "results42.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print(f"Z1 规模因子：{o['verdict']} | {o['weeks']} 周，年化 {o['ann']:+.1%} t {o['t']:.2f} | 训练 {o['mean_train']:+.1%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.1%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 零成本 {o['ann_zero']:+.1%} t {o['t_zero']:.2f} | 多头腿 {o['long_ann']:+.1%} 空头腿 {o['short_ann']:+.1%} | 每周换手 {o['turn']:.2f} | 回撤 {o['mdd']:.1%} | 小市值只做多对等权的超额 {o['long_only_excess_ann']:+.1%} t {o['long_only_excess_t']:.2f}")
    print("   分年度", {y: round(x, 3) for y, x in o["years"].items()}, "变体", {k: (round(x["ann"], 3), round(x["t"], 2)) for k, x in o["variants"].items()})
if __name__ == "__main__": main()
