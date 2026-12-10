"""第二十四轮 · PORTAL 11-27 这次行情当样板：同样的 10 个信号出现在哪、之后怎么走（不计入检验）。
数据：币安公开行情接口（用户电脑上取的，只读），截到 2026-11-28 04:00 那根 1 小时 K 线。"""
import json, os
import numpy as np, pandas as pd
import signals24 as S
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "data", "portal")
def load(name):
    d = pd.read_csv(os.path.join(P, name)); d.index = pd.to_datetime(d.open_time, unit="ms")
    return d[["open", "high", "low", "close", "volume"]].astype(float)
h1, m15 = load("portal_perp_1h_api.csv"), load("portal_perp_15m_api.csv")
fr = pd.read_csv(os.path.join(P, "portal_funding_api.csv")); fund = pd.Series(fr.last_funding_rate.astype(float).to_numpy(), index=pd.to_datetime(fr.calc_time, unit="ms"))
c = h1.close; trig = c.index[(c >= 2 * c.shift(24)).to_numpy()]
t0 = trig[0]
w = h1.loc[t0 - pd.Timedelta(days=30):]
q = m15.loc[w.index[0]: w.index[-1] + pd.Timedelta(minutes=45)]
k = ((q.index - w.index[0]) // pd.Timedelta(hours=1)).to_numpy()
U, D = S.up_down_volume(q.open.to_numpy(), q.close.to_numpy(), q.volume.to_numpy(), k, len(w))
i0 = w.index.get_loc(t0)
sig = S.all_signals(w, U, D, i0)
C, Hh = w.close.to_numpy(), w.high.to_numpy()
last = len(w) - 1
out = {"t0": str(t0), "close_t0": float(C[i0]), "close_24h_ago": float(c[t0 - pd.Timedelta(hours=24)]), "last_bar": str(w.index[last]), "last_close": float(C[last]),
       "top": {"time": str(w.high.idxmax()), "high": float(w.high.max())}, "signals": []}
for s in S.SIGNALS:
    hit = np.flatnonzero(sig[s][i0: i0 + 73])
    allhits = [str(w.index[i0 + j]) for j in hit][:6]
    if not len(hit):
        out["signals"].append({"signal": s, "first": None}); continue
    b = i0 + int(hit[0]); pe = C[b]
    res = {"signal": s, "first": str(w.index[b]), "entry": float(pe), "hours_after_t0": int(hit[0]), "all_hits": allhits,
           "max_high_after": float(Hh[b + 1:].max()) if b < last else None}
    res["worst_pct"] = (res["max_high_after"] / pe - 1) if res["max_high_after"] else None
    res["liquidated_1x"] = bool(res["max_high_after"] and res["max_high_after"] >= 2 * pe)
    for hold in (24, 72):
        e = b + hold
        if e <= last:
            res[f"ret_{hold}h"] = float(-1 if Hh[b + 1: e + 1].max() >= 2 * pe else (pe - C[e]) / pe - 0.002)
        else:
            res[f"ret_{hold}h"] = None
    res["ret_to_now"] = float(-1 if res["liquidated_1x"] else (pe - C[last]) / pe - 0.002)
    out["signals"].append(res)
json.dump(out, open(os.path.join(HERE, "results", "portal_case24.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("触发", t0, C[i0], "24 小时前", c[t0 - pd.Timedelta(hours=24)], "最高", out["top"], "最新", w.index[last], C[last])
for r in out["signals"]:
    if r["first"] is None: print(r["signal"], "72 小时里没出信号"); continue
    print(f"{r['signal']}: {r['first']}（触发后 {r['hours_after_t0']} 小时）开空 {r['entry']:.5f} | 之后最高 {r['max_high_after']:.5f}（{r['worst_pct']:+.0%}）{'，1 倍空单会爆仓' if r['liquidated_1x'] else ''} | 持有 24 小时 {r['ret_24h'] if r['ret_24h'] is None else format(r['ret_24h'], '+.1%')} | 到现在 {r['ret_to_now']:+.1%} | 前几次：{r['all_hits']}")
