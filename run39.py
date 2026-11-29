"""第三十九轮 · 爆仓瀑布之后反着做（币本位永续的强平快照）。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import common as G, events39 as E
COST, HURDLE, SPLIT = 0.001, 3.6, pd.Timestamp("2024-03-01")
def price(sym):
    d = pd.read_csv(os.path.join(HERE, "data", f"h1_{sym}.csv.gz")); d.index = pd.to_datetime(d.open_time, unit="ms"); d = d[~d.index.duplicated()].sort_index()
    return d[["open", "high", "low", "close"]].astype(float)
def cluster_t(x, t):
    x = np.asarray(x, float); wk = pd.DatetimeIndex(t).to_period("W-SUN").astype(str); g = pd.Series(x).groupby(np.asarray(wk)); S = g.sum().to_numpy(); n = g.size().to_numpy(); k = len(n); m = x.mean()
    if k < 3: return 0.0
    se = np.sqrt(((S - n * m) ** 2).sum() * k / (k - 1)) / len(x)
    return float(m / se) if se > 0 else 0.0
def trades(px, ev, side, hold=24, cost=COST):
    rows = []
    for t in ev:
        a, b = t, t + pd.Timedelta(hours=hold)
        if a not in px.index or b not in px.index: continue
        pe, pxo = px.close[a], px.close[b]; seg = px.loc[a + pd.Timedelta(hours=1): b]
        adverse = (seg.low.min() / pe - 1) if side == 1 else -(seg.high.max() / pe - 1)
        rows.append(dict(t=t, side=side, entry=pe, exit=pxo, gross=side * (pxo / pe - 1), net=side * (pxo / pe - 1) - 2 * cost, adverse=float(adverse)))
    return pd.DataFrame(rows)
def random_entry(px, side, t0, t1, hold=24):
    idx = px.index[(px.index >= t0) & (px.index <= t1)]; out = []
    for off in range(hold):
        ts = idx[off::hold]; ok = [t for t in ts if t + pd.Timedelta(hours=hold) in px.index]
        out += [side * (px.close[t + pd.Timedelta(hours=hold)] / px.close[t] - 1) - 2 * COST for t in ok]
    return float(np.mean(out))
def stats(T, base):
    tr = (T.t < SPLIT).to_numpy(); x = T.net.to_numpy()
    o = dict(n=int(len(T)), mean=float(x.mean()), median=float(np.median(x)), win=float((x > 0).mean()), t=cluster_t(x, T.t), t_train=cluster_t(x[tr], T.t[tr]), t_test=cluster_t(x[~tr], T.t[~tr]), mean_train=float(x[tr].mean()), mean_test=float(x[~tr].mean()),
             t_cost2=cluster_t(x - 2 * COST, T.t), gross=float(T.gross.mean()), worst=float(x.min()), adverse_median=float(T.adverse.median()), base=base, vs_base=float(x.mean() - base), vs_base_t=cluster_t(x - base, T.t))
    o["verdict"] = G.verdict(o["t"], o["t_train"], o["t_test"], o["mean_train"], o["mean_test"], o["t_cost2"], HURDLE, extra_pass=o["vs_base_t"] >= 2)
    return o
def main():
    out = {}; allT = []
    for sym in ("BTCUSD_PERP", "ETHUSD_PERP"):
        h = E.hourly(sym); px = price(sym); out[sym] = {}
        for cid, col, side in (("L1", "long_liq", 1), ("L2", "short_liq", -1)):
            ev = E.cascades(h[col]); T = trades(px, ev, side); T.insert(0, "cand", cid); T.insert(0, "symbol", sym); allT.append(T)
            o = stats(T, random_entry(px, side, h.index[E.LOOK], h.index[-1]))
            o["hold4"] = float(trades(px, ev, side, 4).net.mean()); o["hold72"] = float(trades(px, ev, side, 72).net.mean()); o["follow_zero_cost"] = float(-T.gross.mean())
            for q in (0.995, 0.98):
                old = E.PCT; E.PCT = q; T2 = trades(px, E.cascades(h[col]), side); E.PCT = old; o[f"pct_{q}"] = dict(n=int(len(T2)), mean=float(T2.net.mean()), t=cluster_t(T2.net, T2.t))
            out[sym][cid] = o
            print(f"{sym} {cid}：{o['verdict']} | {o['n']} 次，每次净 {o['mean']:+.2%}（中位 {o['median']:+.2%}，毛 {o['gross']:+.2%}），胜率 {o['win']:.0%}，t {o['t']:.2f} | 训练 {o['mean_train']:+.2%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.2%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 随手进场 {o['base']:+.2%}，差 {o['vs_base']:+.2%} t {o['vs_base_t']:.2f} | 4 小时 {o['hold4']:+.2%} 72 小时 {o['hold72']:+.2%} | 最差 {o['worst']:+.1%}，途中最不利中位 {o['adverse_median']:+.1%} | 99.5% {o['pct_0.995']} 98% {o['pct_0.98']}")
    pd.concat(allT).to_csv(os.path.join(HERE, "results", "trades39.csv"), index=False)
    json.dump(out, open(os.path.join(HERE, "results", "results39.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
if __name__ == "__main__": main()
