# -*- coding: utf-8 -*-
"""
第二轮的自检。用法： py selftest.py
1. 未来函数：把数据截到 2024-06-30 重算，截止日之前每一天的目标仓位必须和用全部数据算出来的完全一样。
2. 随机信号：用和真实信号同样的数据覆盖范围，换成随机数，零成本下 t 值应该平均为 0、标准差约为 1。
3. 独立重算：不经过回测引擎，直接用周收益重算，和引擎的零成本结果对比（P3 的多空组合、N1 的空头一侧）。
"""
import os
import subprocess
import sys

import numpy as np
import pandas as pd

CUT = "2024-06-30"
HERE = os.path.dirname(os.path.abspath(__file__))


def weights(R):
    out = {}
    for sp in R.SPECS:
        if sp["kind"] == "pos":
            out[sp["id"]] = R.xs_min(R.SIG[sp["sig"]])
        else:
            a, b = R.new_weights(sp["lo"], sp["hi"], sp["liq"])
            out[sp["id"]] = pd.concat([a, b], axis=1)
    return out


if len(sys.argv) > 1 and sys.argv[1] == "--dump":          # 子进程：用截短的数据算仓位
    import specs as R
    w = weights(R)
    pd.to_pickle({k: v[v.index <= CUT] for k, v in w.items()}, os.path.join(HERE, "results", "_trunc.pkl"))
    sys.exit(0)

import specs as R      # noqa: E402
import study as S       # noqa: E402

ok = True
# ---- 1. 未来函数 ----
env = dict(os.environ, R2_END=CUT)
subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--dump"], check=True, env=env, cwd=HERE)
tr = pd.read_pickle(os.path.join(HERE, "results", "_trunc.pkl"))
os.remove(os.path.join(HERE, "results", "_trunc.pkl"))
full = weights(R)
for k in full:
    a, b = full[k][full[k].index <= CUT], tr[k]
    b = b.reindex(index=a.index, columns=a.columns).fillna(0.0)
    d = float(np.abs(a.values - b.values).max())
    wk = R.P.weekly[: len(a)]
    print("未来函数 %s：截止日前 %d 个调仓日，仓位最大差异 %.2e %s" % (k, int(wk.sum()), d, "通过" if d < 1e-12 else "不通过"))
    ok &= d < 1e-12

# ---- 2. 随机信号 ----
rng = np.random.default_rng(20261126)
mask = R.ACCT.notna().values
ts = []
for _ in range(200):
    sig = pd.DataFrame(np.where(mask, rng.standard_normal(mask.shape), np.nan), index=R.IDX, columns=R.COLS)
    W = R.xs_min(sig)
    r, _ = S.simulate(W, R.P.ret, F=None, cost=0.0, rebal=R.P.weekly, start=R.START_P)
    ts.append(S.nw_t(r[r.index >= "2021-12-01"].values))
ts = np.array(ts)
print("随机信号 200 次（零成本、不计资金费）：t 值平均 %.2f，标准差 %.2f，超过 2 的占 %.1f%%，低于 −2 的占 %.1f%%" % (
    ts.mean(), ts.std(), 100 * (ts > 2).mean(), 100 * (ts < -2).mean()))
ok &= abs(ts.mean()) < 0.25 and 0.8 < ts.std() < 1.25

# ---- 3. 独立重算 P3（持仓量增速）：周日到周日的收益，增速最低 10 个减最高 10 个 ----
U = S.universe(R.P, 30, True)
sund = [d for d in R.IDX[R.P.weekly] if d >= pd.Timestamp(R.START_P)]
g = (R.OI / R.OI.shift(7) - 1).replace([np.inf, -np.inf], np.nan)
rows = []
for t in sund:
    t1 = t + pd.Timedelta(days=7)
    if t1 > R.IDX[-1]:
        break
    x = g.loc[t][U.loc[t].values].dropna()
    if len(x) < 24:
        continue
    x = x.sort_values(kind="mergesort")
    wkret = (1 + R.P.ret.loc[t + pd.Timedelta(days=1):t1].fillna(0)).prod() - 1
    rows.append((t, 0.5 * wkret[x.index[:10]].mean() - 0.5 * wkret[x.index[-10:]].mean()))
ind = pd.Series(dict(rows))
eng = R.run(R.BY_ID["P3"], cost_mult=0.0, fund=False)[0]
engw = (1 + eng).resample("W-SUN").prod() - 1
engw = engw.reindex(ind.index + pd.Timedelta(days=7))
c = float(np.corrcoef(ind.values, engw.values)[0, 1])
print("独立重算 P3（零成本、不计资金费）：%d 周，周均 %+.3f%%（引擎 %+.3f%%），两者相关系数 %.4f" % (len(ind), 100 * ind.mean(), 100 * engw.mean(), c))
ok &= c > 0.99 and abs(ind.mean() - engw.mean()) < 5e-4
# ---- 4. 独立重算 N1 的空头一侧：每周日选出窗口里的新币，直接用一周后的价格算盈亏 ----
sp = R.BY_ID["N1"]
E = pd.DataFrame(R.new_eligible(sp["lo"], sp["hi"], sp["liq"]), index=R.IDX, columns=R.NEWCOINS)
U20 = S.universe(R.P, 20, True, min_hist=365)
C = R.C2[R.NEWCOINS]
rows = []
for t in [d for d in R.IDX[R.P.weekly] if d >= pd.Timestamp(R.START_N)]:
    t1 = t + pd.Timedelta(days=7)
    if t1 > R.IDX[-1]:
        break
    coins = list(E.columns[E.loc[t].values])
    if len(coins) < 3 or not U20.loc[t].any():
        rows.append((t1, 0.0))
        continue
    seg = C.loc[t:t1, coins].ffill()
    rows.append((t1, -min(0.05, 0.5 / len(coins)) * float((seg.iloc[-1] / seg.iloc[0] - 1).fillna(0.0).sum())))
ind = pd.Series(dict(rows))
eng = R.run(sp, part="short", cost_mult=0.0, fund=False)[0]
engw = ((1 + eng).resample("W-SUN").prod() - 1).reindex(ind.index)
c = float(np.corrcoef(ind.values, engw.values)[0, 1])
print("独立重算 N1 空头一侧的价格盈亏（零成本、不计资金费）：%d 周，合计 %+.1f%%（引擎逐周相加 %+.1f%%），两者相关系数 %.4f" % (
    len(ind), 100 * ind.sum(), 100 * engw.sum(), c))
ok &= c > 0.98
print("自检：" + ("全部通过" if ok else "有没通过的"))
sys.exit(0 if ok else 1)
