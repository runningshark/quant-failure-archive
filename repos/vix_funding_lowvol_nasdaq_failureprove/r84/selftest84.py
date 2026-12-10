# -*- coding: utf-8 -*-
"""第八十四轮自检。用法：py selftest84.py"""
import csv, os
import numpy as np, pandas as pd
import r84 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
rows = [(r["observation_date"], float(r["NASDAQCOM"])) for r in csv.DictReader(open(os.path.join(R.D, "NASDAQCOM.csv"))) if r["NASDAQCOM"] not in ("", ".")]
px, rf = R.data(); d = [a for a, _ in rows]; v = [b for _, b in rows]
# TM1：第 i 天收盘决定第 i+1 天是否持有；第 i+1 天是月末最后 1 天或月初头 3 天
mon = [x[:7] for x in d]; tm1 = {}
for i in range(len(d) - 1):
    j = i + 1; first = j; last = j
    while first > 0 and mon[first - 1] == mon[j]: first -= 1
    while last < len(d) - 1 and mon[last + 1] == mon[j]: last += 1
    tm1[d[i]] = float((last - j) < 1 or (j - first) < 3)
p = R.pos("TM1", px); z = [x for x in p.index if R.START <= x <= R.END][:-1]
ok(all(tm1[str(x.date())] == p[x] for x in z), "1 TM1 用循环另算：%d 天一致" % len(z))
s3 = {d[i]: float(v[i] > sum(v[i - 199:i + 1]) / 200) for i in range(199, len(v))}; p3 = R.pos("TM3", px); z = [x for x in p3.index if R.START <= x <= R.END]
ok(all(s3[str(x.date())] == p3[x] for x in z), "2 TM3 用循环另算：%d 天一致" % len(z))
me = {}
for a, b in rows: me[a[:7]] = (a, b)
ks = sorted(me); s2 = {me[ks[i]][0]: float(me[ks[i]][1] > sum(me[ks[j]][1] for j in range(i - 9, i + 1)) / 10) for i in range(9, len(ks))}
cur = None; m2 = {}
for a, _ in rows:
    if a in s2: cur = s2[a]
    m2[a] = cur
p2 = R.pos("TM2", px); ok(all(m2[str(x.date())] == p2[x] for x in z), "3 TM2 用循环另算一致")
full = R.pos("TM3", px); cut = R.pos("TM3", px[:"1998-12-31"]); ok((cut.dropna() == full[cut.dropna().index]).all(), "4 价格截到 1998 年底，之前的仓位不变")
import statsmodels.api as sm
o, df = R.evaluate(R.pos("TM3", px), px, rf); ex = (px.pct_change() - rf)[df.index]; m = sm.OLS(df.net.values, sm.add_constant(ex.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
ok(abs(m.tvalues[0] - o["t"]) < 1e-6, "5 TM3 的 t 和 statsmodels 一致")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
