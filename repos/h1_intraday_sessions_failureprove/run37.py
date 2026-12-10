"""第三十七轮 · 日内时段：D1 周末做多、D2 时段动量、D3 开盘区间突破。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import common as G
START, END, SPLIT = pd.Timestamp("2020-01-01"), pd.Timestamp("2026-10-31"), pd.Timestamp("2024-01-01")
COST, HURDLE = 0.001, 3.6
H = pd.Timedelta(hours=1)
def load(sym, end=None):
    d = pd.read_csv(os.path.join(HERE, "data", f"h1_{sym}.csv.gz"), parse_dates=["time"]).set_index("time").sort_index()
    f = pd.read_csv(os.path.join(HERE, "data", f"funding_{sym}.csv"), parse_dates=["time"]).set_index("time").rate.sort_index()
    if end is not None: d, f = d.loc[:end], f.loc[:end]
    return d, f
def px(d, t):
    """整点 t 的价格 = 从 t 开始的那根小时线的开盘价；缺这一根就没有价格。"""
    return float(d.open.get(t, np.nan))
def fund(f, t_in, t_out, side):
    """进场在结算时刻之前、出场在它之后的结算：多头付正的费率。"""
    x = f[(f.index > t_in) & (f.index < t_out)]
    return -side * float(x.sum())
def trades_D1(d, f):
    out = []
    for day in pd.date_range(START, END, freq="D"):
        if day.dayofweek != 5: continue
        a, b = day, day + pd.Timedelta(days=2); pa, pb = px(d, a), px(d, b)
        if np.isnan(pa) or np.isnan(pb): continue
        out.append((day, 1, a, b, pa, pb))
    return out
def trades_D2(d, f, reverse=False):
    out = []
    for day in pd.date_range(START, END, freq="D"):
        p0, p8, a, b = px(d, day), px(d, day + 8 * H), day + 13 * H, day + 21 * H; pa, pb = px(d, a), px(d, b)
        if np.isnan([p0, p8, pa, pb]).any() or p8 == p0: continue
        side = 1 if p8 > p0 else -1
        out.append((day, -side if reverse else side, a, b, pa, pb))
    return out
def trades_D3(d, f):
    out = []
    for day in pd.date_range(START, END, freq="D"):
        bars = d.loc[day: day + 23 * H]
        if len(bars) < 24 or np.isnan(px(d, day + 24 * H)): continue
        hi, lo = bars.high.iloc[:4].max(), bars.low.iloc[:4].min()
        for k in range(4, 23):
            c = bars.close.iloc[k]; side = 1 if c > hi else (-1 if c < lo else 0)
            if side:
                out.append((day, side, bars.index[k] + H, day + 24 * H, float(c), px(d, day + 24 * H))); break
    return out
def table(tr, f, cost):
    rows = [(day, side, a, b, pa, pb, side * (pb / pa - 1), fund(f, a, b, side)) for day, side, a, b, pa, pb in tr]
    T = pd.DataFrame(rows, columns=["day", "side", "t_in", "t_out", "p_in", "p_out", "gross", "funding"])
    T["net"] = T.gross + T.funding - 2 * cost
    return T
def daily(T, col="net"):
    s = pd.Series(0.0, index=pd.date_range(START, END, freq="D")); s.loc[T.day.values] = T[col].values
    return s
def stats(T):
    s = daily(T); tr, te = s[s.index < SPLIT], s[s.index >= SPLIT]
    s2 = daily(T.assign(net2=T.net - 2 * COST), "net2"); s0 = daily(T.assign(net0=T.gross + T.funding), "net0")
    o = dict(n=int(len(T)), mean_trade=float(T.net.mean()), win=float((T.net > 0).mean()), ann=float(s.mean() * 365), t=G.nw_t(s.values), t_train=G.nw_t(tr.values), t_test=G.nw_t(te.values),
             mean_train=float(tr.mean() * 365), mean_test=float(te.mean() * 365), t_cost2=G.nw_t(s2.values), ann_cost2=float(s2.mean() * 365), t_zero=G.nw_t(s0.values), ann_zero=float(s0.mean() * 365),
             gross_trade=float(T.gross.mean()), mdd=G.perf(s)["mdd"], years={int(y): float(v) for y, v in s.groupby(s.index.year).sum().items()})
    o["verdict"] = G.verdict(o["t"], o["t_train"], o["t_test"], o["mean_train"], o["mean_test"], o["t_cost2"], HURDLE)
    return o
CANDS = [("D1", "周末做多", trades_D1), ("D2", "时段动量（亚洲定方向，美国时段顺着做）", trades_D2), ("D3", "开盘区间突破", trades_D3)]
def main():
    out = {}; os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    d, f = load("BTCUSDT"); de, fe = load("ETHUSDT"); allT = []
    for cid, name, fn in CANDS:
        T = table(fn(d, f), f, COST); T.insert(0, "cand", cid); allT.append(T); o = stats(T); o["name"] = name
        o["eth"] = {k: v for k, v in stats(table(fn(de, fe), fe, COST)).items() if k in ("n", "ann", "t", "t_zero", "ann_zero", "t_test")}
        if cid == "D1":
            wk = []
            for day in pd.date_range(START, END, freq="D"):
                if day.dayofweek == 0 and not np.isnan([px(d, day), px(d, day + 5 * pd.Timedelta(days=1))]).any(): wk.append(px(d, day + pd.Timedelta(days=5)) / px(d, day) - 1)
            o["weekdays_gross_mean"] = float(np.mean(wk)); o["weekend_gross_mean"] = float(T.gross.mean()); o["per_day_weekend_vs_weekdays"] = [float(T.gross.mean() / 2), float(np.mean(wk) / 5)]
        if cid == "D2":
            R = table(trades_D2(d, f, reverse=True), f, COST); o["reverse_zero"] = dict(ann=float(daily(R.assign(z=R.gross + R.funding), "z").mean() * 365), t=G.nw_t(daily(R.assign(z=R.gross + R.funding), "z").values))
            o["hit_rate_dir"] = float((T.gross > 0).mean())
        if cid == "D3":
            for nm, sd in (("long_only", 1), ("short_only", -1)):
                S = T[T.side == sd]; o[nm] = dict(n=int(len(S)), mean_trade=float(S.net.mean()), t=G.nw_t(daily(S).values), gross_trade=float(S.gross.mean()))
            o["days_with_trade"] = float(len(T) / len(pd.date_range(START, END, freq="D")))
        out[cid] = o
        print(f"{cid} {name}：{o['verdict']} | {o['n']} 笔，每笔净 {o['mean_trade']:+.3%}（毛 {o['gross_trade']:+.3%}），胜率 {o['win']:.0%} | 年化 {o['ann']:+.1%} t {o['t']:.2f} | 训练 {o['mean_train']:+.1%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.1%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 零成本 {o['ann_zero']:+.1%} t {o['t_zero']:.2f} | 回撤 {o['mdd']:.1%} | ETH {o['eth']}")
        print("   分年度", {y: round(v, 3) for y, v in o["years"].items()}, {k: v for k, v in o.items() if k in ("weekdays_gross_mean", "weekend_gross_mean", "reverse_zero", "long_only", "short_only", "hit_rate_dir", "days_with_trade")})
    pd.concat(allT).to_csv(os.path.join(HERE, "results", "trades37.csv"), index=False)
    json.dump(out, open(os.path.join(HERE, "results", "results37.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
if __name__ == "__main__": main()
