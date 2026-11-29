"""第四十一轮 · 自检。"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run41 as R
L = []; say = lambda ok, s: L.append(("通过 " if ok else "没通过 ") + s)
B = R.load(); bad = 0
for cut in ("2018-06-30", "2021-03-31", "2025-06-30"):
    for cid in R.NAMES: bad += not R.position(R.load(end=cut), cid).equals(R.position(B, cid).loc[:cut])
say(bad == 0, "1. 未来函数：数据截到 2018-06-30、2021-03-31、2025-06-30 重算，截止日以前每一天的仓位都不变")
v = B.Bitcoin.to_numpy(float); n = len(v); P = B.PriceUSD.to_numpy(); mx = 0.0
for cid in R.NAMES:
    sig = np.zeros(n, bool); flat = False
    for t in range(n):
        if cid == "W1": sig[t] = t >= 29 and v[t - 6: t + 1].mean() > v[t - 29: t + 1].mean()
        else:
            if t < 89: sig[t] = True; continue
            r = v[t - 6: t + 1].mean() / v[t - 89: t + 1].mean()
            if not flat and r >= 2: flat = True
            elif flat and r < 1.5: flat = False
            sig[t] = not flat
    pos = np.concatenate([[0.0], sig[:-1].astype(float)]); i0 = B.index.get_loc(R.START); pos = pos[i0:]; ret = (P[1:] / P[:-1] - 1)[i0 - 1:]
    held = np.concatenate([[0.0], pos[:-1]]); net = held * ret - R.COST * np.abs(pos - held); mx = max(mx, float(np.abs(net - R.evaluate(B, cid)[3].to_numpy()).max()))
say(mx < 1e-12, f"2. 换一种写法（逐日循环）重算两条规则每天的净收益：最大差 {mx:.1e}")
T = pd.DataFrame({"PriceUSD": 1.0, "Bitcoin": [100.0] * 100 + [1000.0] * 7 + [100.0] * 60}, index=pd.date_range("2020-01-01", periods=167)); s = R.signal(T, "W2")
first_out = int(np.flatnonzero(~s.to_numpy())[0]); say(first_out == 100, f"3. 手工数字：第 100 天起浏览量变成 10 倍，第 100 天的 7 日均值 228.6 已经是 90 日均值 110 的 2 倍以上，应在第 100 天离场，程序在第 {first_out} 天离场")
L.append("自检：" + ("全部通过" if not any(l.startswith("没通过") for l in L) else "有没通过的"))
open(os.path.join(HERE, "results", "selftest41.log"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
