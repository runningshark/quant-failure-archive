"""第四十二轮 · 自检。"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run42 as R
L = []; say = lambda ok, s: L.append(("通过 " if ok else "没通过 ") + s)
P, M = R.load(); T = R.run(P, M)
Pc, Mc = R.load(end="2023-06-30"); Tc = R.run(Pc, Mc); k = len(Tc) - 1
say(float(np.abs(Tc.net.values[:k] - T.net.values[:k]).max()) == 0, f"1. 截短数据（到 2023-06-30）：之前 {k} 周的净收益完全不变")
# 2. 另一种写法：逐周手算毛收益（不带漂移和成本）
mx = 0.0
for day in T.index[::9]:
    a, b = day - pd.Timedelta(days=1), day + pd.Timedelta(days=6); cand = []
    for c in P.columns:
        if np.isnan(P.at[a, c]) or np.isnan(P.at[b, c]) or np.isnan(M.at[a, c]) if a in M.index else True: continue
        if P[c].first_valid_index() + pd.Timedelta(days=30) > day: continue
        cand.append((M.at[a, c], c))
    full = sorted((M.at[a, c], c) for c in P.columns if not np.isnan(P.at[a, c]) and a in M.index and not np.isnan(M.at[a, c]) and P[c].first_valid_index() + pd.Timedelta(days=30) <= day)
    n = len(full) // 3; small = [c for _, c in full[:n] if not np.isnan(P.at[b, c])]; big = [c for _, c in full[-n:] if not np.isnan(P.at[b, c])]
    g = np.mean([P.at[b, c] / P.at[a, c] - 1 for c in small]) - np.mean([P.at[b, c] / P.at[a, c] - 1 for c in big]); mx = max(mx, abs(g - T.gross[day]))
say(mx < 1e-12, f"2. 换一种写法逐周重算多空毛收益（抽 {len(T.index[::9])} 周）：最大差 {mx:.1e}")
idx = pd.date_range("2020-05-01", "2020-07-20"); Ph = pd.DataFrame({c: 1.0 for c in "ABCDEF"}, index=idx); Ph.loc["2020-07-12", ["A", "B"]] = 1.1; Mh = pd.DataFrame({c: float(i + 1) for i, c in enumerate("ABCDEF")}, index=idx)
old = (R.START, R.END); R.START, R.END = pd.Timestamp("2020-07-06"), pd.Timestamp("2020-07-06"); Th = R.run(Ph, Mh); R.START, R.END = old
say(abs(Th.gross.iloc[0] - 0.1) < 1e-12 and abs(Th.net.iloc[0] - (0.1 - 0.001 * 2)) < 1e-12, f"3. 手工数字：6 个币，最小的两个一周涨 10%，多空毛收益 {Th.gross.iloc[0]:+.3f}（应为 +0.100），净收益 {Th.net.iloc[0]:+.3f}（应为 +0.098）")
L.append("自检：" + ("全部通过" if not any(l.startswith("没通过") for l in L) else "有没通过的"))
open(os.path.join(HERE, "results", "selftest42.log"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
