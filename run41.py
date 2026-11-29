"""第四十一轮 · 注意力：维基百科“Bitcoin”词条的浏览量。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import common as G
COST, HURDLE = 0.001, 3.6
START, SPLIT = pd.Timestamp("2015-10-01"), pd.Timestamp("2020-01-01")
def load(end=None):
    P = pd.to_numeric(pd.read_csv(os.path.join(HERE, "data", "coinmetrics_btc.csv"), index_col=0, parse_dates=True, low_memory=False).PriceUSD, errors="coerce").dropna()
    V = pd.read_csv(os.path.join(HERE, "data", "wikipedia_pageviews.csv"), index_col=0, parse_dates=True)
    B = pd.DataFrame({"PriceUSD": P}).join(V, how="inner")
    return B if end is None else B.loc[:end]
def signal(B, cid, article="Bitcoin", fast=7, slow=30, hi=2.0, lo=1.5):
    v = B[article].astype(float)
    if cid == "W1": return v.rolling(fast).mean() > v.rolling(slow).mean()
    ratio = (v.rolling(7).mean() / v.rolling(90).mean()).to_numpy(); out = np.ones(len(v), bool); flat = False
    for i, r in enumerate(ratio):
        if np.isnan(r): out[i] = True; continue
        if not flat and r >= hi: flat = True
        elif flat and r < lo: flat = False
        out[i] = not flat
    return pd.Series(out, index=v.index)
def position(B, cid, **kw):
    return signal(B, cid, **kw).shift(1).fillna(False).astype(float).loc[START:]
def evaluate(B, cid, cost=COST, **kw):
    pos = position(B, cid, **kw); ret = (B.PriceUSD / B.PriceUSD.shift(1) - 1).loc[START:]; net = G.net_returns(pos, ret, cost)
    a, b, t = G.ols_alpha(net, ret); tr = net.index < SPLIT; a1, _, t1 = G.ols_alpha(net[tr], ret[tr]); a2, _, t2 = G.ols_alpha(net[~tr], ret[~tr])
    return dict(alpha=a * 365, t=t, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, in_market=float(pos.mean()), switches=int((pos.diff().abs() > 0).sum()),
                wealth=float((1 + net).prod()), wealth_hold=float((1 + ret).prod())), pos, ret, net
NAMES = {"W1": "关注度回升就持有", "W2": "关注度暴增就离场"}
def main():
    B = load(); out = {}
    for cid, name in NAMES.items():
        o, pos, ret, net = evaluate(B, cid); o["name"] = name; o["t_cost2"] = evaluate(B, cid, cost=2 * COST)[0]["t"]; o["shift_p"], o["shift_n"] = G.shift_test(pos, ret, COST)
        if o["t"] >= HURDLE and o["t_train"] >= 2 and o["t_test"] >= 2 and o["t_cost2"] >= 2 and o["shift_p"] < 0.001: o["verdict"] = "通过"
        elif o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and o["shift_p"] < 0.05: o["verdict"] = "待观察"
        else: o["verdict"] = "失败"
        o["variants"] = {"换成 Cryptocurrency 词条": round(evaluate(B, cid, article="Cryptocurrency")[0]["t"], 2)}
        if cid == "W1": o["variants"]["14 日 / 60 日"] = round(evaluate(B, cid, fast=14, slow=60)[0]["t"], 2)
        else:
            o["variants"]["3 倍离场、2 倍回场"] = round(evaluate(B, cid, hi=3.0, lo=2.0)[0]["t"], 2); ep = []; p = pos.to_numpy(); idx = pos.index; i = 1
            while i < len(p):
                if p[i] == 0 and p[i - 1] == 1:
                    j = i
                    while j < len(p) and p[j] == 0: j += 1
                    ep.append((str(idx[i - 1].date()), str(idx[min(j, len(p) - 1) - 1].date()), float(B.PriceUSD[idx[min(j, len(p) - 1) - 1]] / B.PriceUSD[idx[i - 1]] - 1))); i = j
                else: i += 1
            o["exits"] = ep
        out[cid] = o
        print(f"{cid} {name}：{o['verdict']} | 择时超额 {o['alpha']:+.1%} t {o['t']:.2f} | 训练 {o['alpha_train']:+.1%} t {o['t_train']:.2f} / 验证 {o['alpha_test']:+.1%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 平移检验 p {o['shift_p']:.4f} | 在场 {o['in_market']:.0%}，换仓 {o['switches']} 次 | 1 块钱变成 {o['wealth']:,.1f}（持有 {o['wealth_hold']:,.1f}）| 变体 {o['variants']}")
        if "exits" in o: print("   每次离场（决定离场那天, 回场那天, 期间 BTC 涨跌）：", [(a, b, round(c, 3)) for a, b, c in o["exits"]])
    json.dump(out, open(os.path.join(HERE, "results", "results41.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
if __name__ == "__main__": main()
