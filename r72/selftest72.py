# -*- coding: utf-8 -*-
"""第七十二轮自检。用法：py selftest72.py"""
import csv, os, statistics
import numpy as np, pandas as pd
import r72 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
rows = list(csv.DictReader(open(os.path.join(R.D, "cot_cme_btc.csv")))); px = R.price()
def late(d):
    t = pd.Timestamp(d)
    for a, b, c in R.LATE:
        if pd.Timestamp(a) <= t <= pd.Timestamp(b): return pd.Timestamp(c)
    return t + pd.Timedelta(days=5)
for k, col in (("CT1", "am"), ("CT2", "lev"), ("CT3", "nr")):
    v = []
    for r in rows:
        oi = float(r["open_interest_all"]); L, S = {"am": ("asset_mgr_positions_long", "asset_mgr_positions_short"), "lev": ("lev_money_positions_long", "lev_money_positions_short"), "nr": ("nonrept_positions_long_all", "nonrept_positions_short_all")}[col]
        v.append((float(r[L]) - float(r[S])) / oi)
    sig = {}
    for i in range(26, len(v)):
        med = statistics.median(v[i - 26:i]); s = v[i] > med if k == "CT1" else v[i] < med; sig[late(rows[i]["date"])] = float(s)
    cur = None; mine = {}
    for d in px.index:
        hits = [a for a in sig if a == d]
        if hits: cur = sig[hits[0]]
        mine[d] = cur
    p = R.daily_pos(k, px); z = [d for d in px.index if R.START <= str(d.date()) <= R.END]
    ok(all(mine[d] == p[d] for d in z), "1 %s 用 statistics.median 另算每周信号、逐日对齐：%d 天一致" % (k, len(z)))
p4 = R.daily_pos("CT4", px); w = R.weekly_signal("CT4"); man = [(float(rows[i]["asset_mgr_positions_long"]) - float(rows[i]["asset_mgr_positions_short"])) - (float(rows[i - 4]["asset_mgr_positions_long"]) - float(rows[i - 4]["asset_mgr_positions_short"])) > 0 for i in range(4, len(rows))]
ok(list(w.sig.values[4:] == 1.0) == man, "2 CT4 的 %d 个周信号用循环另算一致" % len(man))
# 3. 公布之前不用：每一天的仓位都来自 avail ≤ 当天的报告
f = R.cot(); okk = True
for k in ("CT1", "CT2", "CT3", "CT4"):
    w = R.weekly_signal(k).dropna(); p = R.daily_pos(k, px)
    for d in px.index[(px.index >= R.START)][::37]:
        a = w[w.avail <= d]
        if len(a): okk &= p[d] == a.sort_values("avail").sig.iloc[-1]
ok(okk, "3 抽查每 37 天：当天的仓位都来自那天以前已经公布的最新一份报告")
# 4. 截短数据
CUT = pd.Timestamp("2022-06-30"); full = {k: R.daily_pos(k, px) for k in R.NAMES}; o = R.cot; R.cot = lambda sym="btc", _o=o: _o(sym)[lambda x: x.index <= CUT]
z = px.index[(px.index >= R.START) & (px.index <= CUT)]
ok(all((R.daily_pos(k, px)[z] == full[k][z]).all() for k in R.NAMES), "4 持仓数据截到 2022-06-30：之前 %d 天四条的仓位都不变" % len(z)); R.cot = o
# 5. 统计量和 statsmodels
import json, statsmodels.api as sm
o2, df = R.timing("CT2"); r = px.pct_change()[df.index]; m = sm.OLS(df.net.values, sm.add_constant(r.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
ok(abs(m.tvalues[0] - o2["t"]) < 1e-6, "5 CT2 择时超额的 t 和 statsmodels 一致（差 %.1e）" % abs(m.tvalues[0] - o2["t"]))
# 6. 安慰剂（不扣成本）
rng = np.random.RandomState(72); x = r; ts = []
for q in range(300):
    pp = np.zeros(len(x)); cuts = np.sort(rng.choice(np.arange(1, len(x)), 64, replace=False)); s = float(rng.randint(2)); last = 0
    for cc in list(cuts) + [len(x)]: pp[last:cc] = s; s = 1 - s; last = cc
    pp = pd.Series(pp, x.index); net = pp.shift(1).fillna(0) * x; ts.append(R.ols_alpha(net.values, x.values)[2])
ts = np.array(ts); ok(abs(ts.mean()) < 0.3 and (ts >= R.HURDLE).mean() < 0.01, "6 和价格无关的随机仓位（换 64 次，不扣成本）：t 平均 %+.2f、标准差 %.2f" % (ts.mean(), ts.std()))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
