# -*- coding: utf-8 -*-
"""第八十轮自检。用法：py selftest80.py"""
import bisect, csv, os, statistics
import numpy as np, pandas as pd
import r80 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
def rd(s): return [(r["observation_date"], float(r[s])) for r in csv.DictReader(open(os.path.join(R.D, s + ".csv"))) if r[s] not in ("", ".")]
v = rd("VIXCLS"); v3 = dict(rd("VXVCLS")); dv = [d for d, _ in v]; xv = [x for _, x in v]
s1 = {dv[i]: float(xv[i] < statistics.median(xv[i - 251:i + 1])) for i in range(251, len(xv))}
s2 = {dv[i]: float(xv[i] - xv[i - 20] <= 0) for i in range(20, len(xv))}
s3 = {d: float(x / v3[d] < 1) for d, x in v if d in v3}
px = R.btc(); idx = px.index[(px.index >= R.START) & (px.index <= R.END)]
for k, s in (("VX1", s1), ("VX2", s2), ("VX3", s3)):
    ks = sorted(s); p = R.pos(k, px); mis = 0
    for d in idx:
        j = bisect.bisect_left(ks, str(d.date())) - 1; mis += (s[ks[j]] if j >= 0 else np.nan) != p[d]
    ok(mis == 0, "1 %s 用循环另算（只用前一天以前的美股收盘）：%d 天，不一致 %d 天" % (k, len(idx), mis))
full = {k: R.pos(k, px) for k in R.NAMES}; of = R.fred; CUT = pd.Timestamp("2021-06-30"); R.fred = lambda s, _o=of: _o(s)[:CUT]
z = idx[idx <= CUT]; ok(all((R.pos(k, px)[z] == full[k][z]).all() for k in R.NAMES), "2 VIX 截到 2021-06-30：之前 %d 天的仓位不变" % len(z)); R.fred = of
import statsmodels.api as sm
o, df = R.evaluate(R.pos("VX2", px), px, R.START, R.END, R.SPLIT, R.HURDLE); r = px.pct_change()[df.index]; m = sm.OLS(df.net.values, sm.add_constant(r.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
ok(abs(m.tvalues[0] - o["t"]) < 1e-6, "3 VX2 的 t 和 statsmodels 一致（差 %.1e）" % abs(m.tvalues[0] - o["t"]))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
