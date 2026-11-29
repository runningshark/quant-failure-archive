"""第三十九轮 · 自检。"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run39 as R, events39 as E
L = []; say = lambda ok, s: L.append(("通过 " if ok else "没通过 ") + s)
h = E.hourly("BTCUSD_PERP"); px = R.price("BTCUSD_PERP"); bad = n = 0
for col in ("long_liq", "short_liq"):
    full = E.cascades(h[col])
    for cut in pd.date_range("2023-09-01", "2024-09-01", periods=12):
        cut = cut.floor("h"); part = E.cascades(h[col].loc[:cut]); n += 1; bad += not part.equals(full[full <= cut])
say(bad == 0, f"1. 未来函数：把强平数据截到 {n} 个不同时刻重找事件，截止时刻以前的事件都不变")
T = pd.read_csv(os.path.join(HERE, "results", "trades39.csv"), parse_dates=["t"]); T = T[T.symbol == "BTCUSD_PERP"]; c = px.close; mx = 0.0
for r in T.itertuples(): mx = max(mx, abs(r.side * (c[r.t + pd.Timedelta(hours=24)] / c[r.t] - 1) - 0.002 - r.net))
raw = pd.read_csv(os.path.join(HERE, "data", "liq_BTCUSD_PERP.csv.gz")); raw["h"] = pd.to_datetime(raw.time, unit="ms").dt.floor("h"); t0 = T[T.cand == "L1"].t.iloc[5]
amt = float(raw[(raw.h == t0) & (raw.side == "SELL")].accumulated_fill_quantity.sum() * 100); prev = h.long_liq.loc[t0 - pd.Timedelta(hours=720): t0 - pd.Timedelta(hours=1)]
say(mx < 1e-12 and abs(amt - h.long_liq[t0]) < 1e-6 and amt >= np.quantile(prev.to_numpy(), 0.99), f"2. 换一种写法：{len(T)} 笔收益最大差 {mx:.1e}；抽一个事件（{t0}）从原始记录重加，多头强平 {amt / 1e4:.0f} 万美元，≥ 之前 720 小时的 99% 分位 {np.quantile(prev.to_numpy(), 0.99) / 1e4:.0f} 万")
x = pd.Series(1.0 - np.arange(800) * 1e-6, index=pd.date_range("2024-01-01", periods=800, freq="h")); x.iloc[750] = 50; x.iloc[751] = 60; x.iloc[790] = 70
ev = E.cascades(x); say(list(ev) == [x.index[750], x.index[790]], f"3. 手工数字：第 750、751、790 小时放大数，事件应在第 750、790 小时（751 离上一次不到 24 小时），程序给出 {[int((t - x.index[0]) / pd.Timedelta(hours=1)) for t in ev]}")
L.append("自检：" + ("全部通过" if not any(l.startswith("没通过") for l in L) else "有没通过的"))
open(os.path.join(HERE, "results", "selftest39.log"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
