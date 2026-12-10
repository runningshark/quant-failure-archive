"""第四十轮 · 链上：交易所流入 / 流出激增、持币地址数。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import common as G
COST, HURDLE = 0.001, 3.6
START, SPLIT = pd.Timestamp("2012-01-01"), pd.Timestamp("2020-01-01")
def load(end=None):
    B = pd.read_csv(os.path.join(HERE, "data", "coinmetrics_btc.csv"), index_col=0, parse_dates=True, low_memory=False)[["PriceUSD", "FlowInExNtv", "FlowOutExNtv", "AdrBalCnt"]].apply(pd.to_numeric, errors="coerce")
    B = B[B.PriceUSD.notna() & B.AdrBalCnt.notna()]
    return B if end is None else B.loc[:end]
def spike(x, mult):
    return x >= mult * x.shift(1).rolling(30, min_periods=30).mean()
def after(flag, days):
    """flag 那天之后的 days 天（含 flag 当天做决定的那一天）为 True。"""
    return flag.astype(float).rolling(days, min_periods=1).max() > 0
def signal(B, cid, mult=2.0, days=7, lag=30):
    """第 t 天“用到当天为止的指标”该不该满仓；实际决定时再整体往后挪一天。"""
    if cid == "N1": return ~after(spike(B.FlowInExNtv, mult), days)
    if cid == "N2": return after(spike(B.FlowOutExNtv, mult), days)
    return B.AdrBalCnt > B.AdrBalCnt.shift(lag)
def position(B, cid, **kw):
    return signal(B, cid, **kw).shift(1).fillna(False).astype(float).loc[START:]       # 第 t 天收盘的决定只用到第 t−1 天的指标
def evaluate(B, cid, cost=COST, **kw):
    pos = position(B, cid, **kw); ret = (B.PriceUSD / B.PriceUSD.shift(1) - 1).loc[START:]; net = G.net_returns(pos, ret, cost)
    a, b, t = G.ols_alpha(net, ret); tr = net.index < SPLIT
    a1, _, t1 = G.ols_alpha(net[tr], ret[tr]); a2, _, t2 = G.ols_alpha(net[~tr], ret[~tr])
    return dict(alpha=a * 365, t=t, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, in_market=float(pos.mean()), switches=int((pos.diff().abs() > 0).sum()),
                wealth=float((1 + net).prod()), wealth_hold=float((1 + ret).prod())), pos, ret, net
NAMES = {"N1": "交易所流入激增就离场", "N2": "交易所流出激增就进场", "N3": "持币地址数增长就持有"}
def main():
    B = load(); out = {}
    for cid, name in NAMES.items():
        o, pos, ret, net = evaluate(B, cid); o["name"] = name
        o["t_cost2"] = evaluate(B, cid, cost=2 * COST)[0]["t"]; o["shift_p"], o["shift_n"] = G.shift_test(pos, ret, COST)
        if o["t"] >= HURDLE and o["t_train"] >= 2 and o["t_test"] >= 2 and o["t_cost2"] >= 2 and o["shift_p"] < 0.001: o["verdict"] = "通过"
        elif o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and o["shift_p"] < 0.05: o["verdict"] = "待观察"
        else: o["verdict"] = "失败"
        if cid in ("N1", "N2"):
            fl = spike(B.FlowInExNtv if cid == "N1" else B.FlowOutExNtv, 2.0).loc[START:]; fwd = (B.PriceUSD.shift(-8) / B.PriceUSD.shift(-1) - 1).loc[START:]
            o["n_spikes"] = int(fl.sum()); o["fwd7_after_spike"] = float(fwd[fl].mean()); o["fwd7_all"] = float(fwd.mean())
            o["variants"] = {f"{m} 倍 / {dd} 天": round(evaluate(B, cid, mult=m, days=dd)[0]["t"], 2) for m, dd in ((1.5, 7), (3.0, 7), (2.0, 3), (2.0, 14))}
        else:
            o["variants"] = {f"{k} 天前": round(evaluate(B, cid, lag=k)[0]["t"], 2) for k in (7, 90)}
        out[cid] = o
        print(f"{cid} {name}：{o['verdict']} | 择时超额 {o['alpha']:+.1%} t {o['t']:.2f} | 训练 {o['alpha_train']:+.1%} t {o['t_train']:.2f} / 验证 {o['alpha_test']:+.1%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 平移检验 p {o['shift_p']:.4f} | 在场 {o['in_market']:.0%}，换仓 {o['switches']} 次 | 1 块钱变成 {o['wealth']:,.0f}（持有 {o['wealth_hold']:,.0f}）| 变体 {o['variants']} | " + (f"激增 {o['n_spikes']} 天，之后 7 天平均 {o['fwd7_after_spike']:+.2%}（平时 {o['fwd7_all']:+.2%}）" if "n_spikes" in o else ""))
    json.dump(out, open(os.path.join(HERE, "results", "results40.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
if __name__ == "__main__": main()
