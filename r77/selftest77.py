# -*- coding: utf-8 -*-
"""第七十七轮自检。用法：py selftest77.py"""
import csv, os
import numpy as np, pandas as pd
import r77 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
rows = [(r["time"], float(r["PriceUSD"])) for r in csv.DictReader(open(os.path.join(R.D, "coinmetrics_btc.csv"))) if r["PriceUSD"]]
px = R.price(); days = [d for d, _ in rows]; v = [p for _, p in rows]
# 月末
me = {}; 
for d, p in rows: me[d[:7]] = (d, p)
ks = sorted(me); sig1 = {}; sig2 = {}
for i, k in enumerate(ks):
    if i >= 12: sig1[me[k][0]] = float(me[k][1] / me[ks[i - 12]][1] - 1 > 0)
    if i >= 9: sig2[me[k][0]] = float(me[k][1] > sum(me[ks[j]][1] for j in range(i - 9, i + 1)) / 10)
for name, sig in (("TS1", sig1), ("TS2", sig2)):
    cur = None; mine = {}
    for d in days:
        if d in sig: cur = sig[d]
        mine[d] = cur
    p = R.pos_rule(name, px); z = [d for d in p.index if R.START <= str(d.date()) <= R.END]
    ok(all(mine[str(d.date())] == p[d] for d in z), "1 %s 月末信号用循环另算：%d 天一致" % (name, len(z)))
s3 = {}
for i in range(199, len(v)): s3[days[i]] = float(v[i] > sum(v[i - 199:i + 1]) / 200)
p = R.pos_rule("TS3", px); z = [d for d in p.index if R.START <= str(d.date()) <= R.END]
ok(all(s3[str(d.date())] == p[d] for d in z), "2 TS3 用循环另算：%d 天一致" % len(z))
full = {k: R.pos_rule(k, px) for k in R.NAMES}; cut = px[:"2019-06-30"]
ok(all((R.pos_rule(k, cut).dropna() == full[k][R.pos_rule(k, cut).dropna().index]).all() for k in R.NAMES), "3 价格截到 2019-06-30：之前的仓位都不变")
import statsmodels.api as sm
o, df = R.timing("TS2"); r = px.pct_change()[df.index]; m = sm.OLS(df.net.values, sm.add_constant(r.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
ok(abs(m.tvalues[0] - o["t"]) < 1e-6, "4 TS2 的 t 和 statsmodels 一致（差 %.1e）" % abs(m.tvalues[0] - o["t"]))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
