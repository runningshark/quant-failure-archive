"""第三十七轮 · 自检。"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run37 as R
L = []; say = lambda ok, s: L.append(("通过 " if ok else "没通过 ") + s)
d, f = R.load("BTCUSDT"); T = {c: R.table(fn(d, f), f, R.COST) for c, _, fn in R.CANDS}
# 1. 截短数据：截止日两天以前进场的交易不变
cut = pd.Timestamp("2023-06-30 23:00"); d2, f2 = R.load("BTCUSDT", end=cut); bad = n = 0
for c, _, fn in R.CANDS:
    a = T[c][T[c].t_out <= cut - pd.Timedelta(days=2)].reset_index(drop=True); b = R.table(fn(d2, f2), f2, R.COST); b = b[b.t_out <= cut - pd.Timedelta(days=2)].reset_index(drop=True)
    n += len(a); bad += (len(a) != len(b)) or float(np.abs(a.net.values - b.net.values).max()) > 0
say(bad == 0, f"1. 截短数据（到 2023-06-30）：截止日两天以前平仓的 {n} 笔交易完全不变")
# 2. 换一种写法（整列运算）重算毛收益和资金费
o = d.open; idx = pd.date_range(R.START, R.END, freq="D"); H = pd.Timedelta(hours=1)
def cumf(t_in, t_out): return float(f[(f.index > t_in) & (f.index < t_out)].sum())
sat = idx[idx.dayofweek == 5]; g1 = (o.reindex(sat + pd.Timedelta(days=2)).values / o.reindex(sat).values - 1); m1 = ~np.isnan(g1)
e1 = float(np.abs(g1[m1] - T["D1"].gross.values).max()) if m1.sum() == len(T["D1"]) else 9
p0, p8, pa, pb = (o.reindex(idx + k * H).values for k in (0, 8, 13, 21)); sd = np.sign(p8 - p0); g2 = sd * (pb / pa - 1); m2 = ~np.isnan(g2) & (sd != 0)
e2 = float(np.abs(g2[m2] - T["D2"].gross.values).max()) if m2.sum() == len(T["D2"]) else 9
x = d.loc[R.START: R.END + pd.Timedelta(hours=47)].copy(); x["day"] = x.index.normalize(); x["k"] = x.index.hour; rows = []
for day, b in x.groupby("day"):
    if len(b) < 24 or day > R.END or (day + 24 * H) not in o.index: continue
    b = b.set_index("k"); hi, lo = b.high[:4].max(), b.low[:4].min(); c = b.close[4:23]; up, dn = c[c > hi], c[c < lo]
    ku, kd = (up.index[0] if len(up) else 99), (dn.index[0] if len(dn) else 99)
    if min(ku, kd) == 99: continue
    side = 1 if ku < kd else -1; k = min(ku, kd); rows.append((day, side * (o[day + 24 * H] / c[k] - 1)))
A = pd.DataFrame(rows, columns=["day", "g"]).merge(T["D3"][["day", "gross"]], on="day", how="outer"); e3 = float((A.g - A.gross).abs().max()) if A.notna().all().all() else 9
ef = max(abs(-s * cumf(a, b) - fu) for s, a, b, fu in zip(T["D3"].side[:300], T["D3"].t_in[:300], T["D3"].t_out[:300], T["D3"].funding[:300]))
say(max(e1, e2, e3, ef) < 1e-12, f"2. 换一种写法逐笔核对：D1 {len(T['D1'])} 笔、D2 {len(T['D2'])} 笔、D3 {len(T['D3'])} 笔，毛收益最大差 {max(e1, e2, e3):.1e}；资金费抽 300 笔最大差 {ef:.1e}")
# 3. 手工 K 线
t = pd.date_range("2020-01-04", periods=72, freq="h"); op = np.full(72, 100.0); op[48:] = 110; hd = pd.DataFrame({"open": op, "high": op + 1, "low": op - 1, "close": op}, index=t)
old = (R.START, R.END); R.START, R.END = pd.Timestamp("2020-01-04"), pd.Timestamp("2020-01-05"); tr = R.trades_D1(hd, f.iloc[:0]); R.START, R.END = old
ok = len(tr) == 1 and tr[0][0] == pd.Timestamp("2020-01-04") and abs(tr[0][5] / tr[0][4] - 1.1) < 1e-12
say(ok, f"3. 手工 K 线：周六 100 进、周一 110 出，周末做多一笔，毛收益 {tr[0][5] / tr[0][4] - 1:+.2f}（应为 +0.10）")
L.append("自检：" + ("全部通过" if not any(l.startswith("没通过") for l in L) else "有没通过的"))
open(os.path.join(HERE, "results", "selftest37.log"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
