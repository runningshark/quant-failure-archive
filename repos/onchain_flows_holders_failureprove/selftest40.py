"""第四十轮 · 自检。"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run40 as R
L = []; say = lambda ok, s: L.append(("通过 " if ok else "没通过 ") + s)
B = R.load(); bad = 0
for cut in ("2016-06-30", "2021-03-31", "2024-12-31"):
    Bc = R.load(end=cut)
    for cid in R.NAMES: bad += not R.position(Bc, cid).equals(R.position(B, cid).loc[:cut])
say(bad == 0, "1. 未来函数：数据截到 2016-06-30、2021-03-31、2024-12-31 重算，截止日以前每一天的仓位都不变")
mx = 0.0; P = B.PriceUSD.to_numpy(); n = len(B)
for cid in R.NAMES:
    sig = np.zeros(n, bool)
    for t in range(n):
        if cid == "N3": sig[t] = t >= 30 and B.AdrBalCnt.iloc[t] > B.AdrBalCnt.iloc[t - 30]
        else:
            x = (B.FlowInExNtv if cid == "N1" else B.FlowOutExNtv).to_numpy(); hit = False
            for s in range(max(0, t - 6), t + 1):
                if s >= 30 and not np.isnan(x[s - 30: s]).any() and x[s] >= 2 * x[s - 30: s].mean(): hit = True
            sig[t] = (not hit) if cid == "N1" else hit
    pos = np.concatenate([[0.0], sig[:-1].astype(float)]); i0 = B.index.get_loc(R.START); pos = pos[i0:]; ret = (P[1:] / P[:-1] - 1)[i0 - 1:]
    held = np.concatenate([[0.0], pos[:-1]]); net = held * ret - R.COST * np.abs(pos - held)
    mx = max(mx, float(np.abs(net - R.evaluate(B, cid)[3].to_numpy()).max()))
say(mx < 1e-12, f"2. 换一种写法（逐日循环）重算三条规则每天的净收益：最大差 {mx:.1e}")
x = pd.Series([1.0] * 30 + [1, 3, 1, 1, 1, 1, 1, 1, 1, 1]); sp = R.spike(x, 2.0); af = R.after(sp, 7)
say(list(np.flatnonzero(sp)) == [31] and list(np.flatnonzero(af)) == list(range(31, 38)), f"3. 手工数字：第 31 天是平时的 3 倍，激增只在第 31 天，之后算 7 天（第 31–37 天），程序给出 {list(np.flatnonzero(af))}")
L.append("自检：" + ("全部通过" if not any(l.startswith("没通过") for l in L) else "有没通过的"))
open(os.path.join(HERE, "results", "selftest40.log"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
