"""第二十六轮 · PORTAL 11-27 这次行情当样板：第二批脚本的信号出现在哪、之后怎么走（不计入检验）。
数据：币安公开行情接口（用户电脑上取的，只读），截到 2026-11-28 04:30（UTC）。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY24 = os.environ.get("STUDY24", HERE)   # 公开仓库里第二十四轮的代码和数据就在同一个目录
sys.path.insert(0, STUDY24)
import signals26 as S
P = os.path.join(STUDY24, "data", "portal")
def load(name):
    d = pd.read_csv(os.path.join(P, name)); d.index = pd.to_datetime(d.open_time, unit="ms")
    return d[["open", "high", "low", "close", "volume"]].astype(float)
h1 = load("portal_perp_1h_api.csv")
c = h1.close; t0 = c.index[(c >= 2 * c.shift(24)).to_numpy()][0]
w = h1.loc[t0 - pd.Timedelta(days=30):]
i0 = w.index.get_loc(t0)
sig = S.all_signals(w, i0, window=len(w) - 1 - i0)
C, Hh = w.close.to_numpy(), w.high.to_numpy(); last = len(w) - 1
out = {"t0": str(t0), "top": {"time": str(w.high.idxmax()), "high": float(w.high.max())}, "last_close": float(C[last]), "signals": []}
for s in S.SIGNALS:
    hit = np.flatnonzero(sig[s][i0: last + 1])
    if not len(hit):
        out["signals"].append({"signal": s, "first": None}); continue
    b = i0 + int(hit[0]); pe = C[b]
    mh = float(Hh[b + 1:].max()) if b < last else None
    r = {"signal": s, "first": str(w.index[b]), "entry": float(pe), "hours_after_t0": int(hit[0]), "all_hits": [str(w.index[i0 + j]) for j in hit][:8],
         "max_high_after": mh, "worst_pct": (mh / pe - 1) if mh else None, "liquidated_1x": bool(mh and mh >= 2 * pe)}
    r["ret_to_now"] = float(-1 if r["liquidated_1x"] else (pe - C[last]) / pe - 0.002)
    out["signals"].append(r)
json.dump(out, open(os.path.join(HERE, "results", "portal_case26.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in out["signals"]:
    if r["first"] is None: print(r["signal"], "没出信号"); continue
    t = pd.Timestamp(r["first"]) + pd.Timedelta(hours=1)
    print(f"{r['signal']}: {t:%m-%d %H:%M} 开空 {r['entry']:.5f}（触发后 {r['hours_after_t0']} 小时）| 之后最高 {r['max_high_after'] if r['max_high_after'] is None else format(r['max_high_after'], '.5f')}（{r['worst_pct'] if r['worst_pct'] is None else format(r['worst_pct'], '+.0%')}）{'，1 倍空单会爆仓' if r['liquidated_1x'] else ''} | 到 04:30 {r['ret_to_now']:+.1%} | 出现的时刻（收盘）：{[str((pd.Timestamp(x) + pd.Timedelta(hours=1)).strftime('%m-%d %H:%M')) for x in r['all_hits']]}")
