# -*- coding: utf-8 -*-
"""第八十一轮自检。用法：py selftest81.py"""
import csv, os, statistics
import numpy as np, pandas as pd
import r81 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
ev = [(int(r["calc_time"]), float(r["rate"])) for r in csv.DictReader(open(os.path.join(R.D, "funding_events_btc_eth.csv"))) if r["sym"] == "BTCUSDT"]
D_ = 86400000; day = {}
for t, r in ev: k = (t - 1000) // D_ * D_; day[k] = day.get(k, 0.0) + r
ks = sorted(day); f7 = {ks[i]: sum(day[ks[j]] for j in range(i - 6, i + 1)) * 365 / 7 for i in range(6, len(ks))}
f = R.funding7(); mis = sum(abs(f7[k] - f[pd.Timestamp(k, unit="ms")]) > 1e-12 for k in f7)
ok(mis == 0, "1 资金费 7 天年化用原始结算另算：%d 天，不一致 %d 天" % (len(f7), mis))
p2 = R.pos_fd("FD2"); ok(all(float(f7[k] > 0) == p2[pd.Timestamp(k, unit="ms")] for k in f7), "2 FD2 的仓位一致")
kk = sorted(f7); st = 1.0; mis = 0; p1 = R.pos_fd("FD1")
for i, k in enumerate(kk):
    if i < 365: continue
    w = [f7[kk[j]] for j in range(i - 365, i)]; a = float(np.quantile(w, 0.8)); m = statistics.median(w); v = f7[k]
    if st == 1.0 and v >= a: st = 0.0
    elif st == 0.0 and v <= m: st = 1.0
    mis += st != p1[pd.Timestamp(k, unit="ms")]
ok(mis == 0, "3 FD1 的进出用循环另算：不一致 %d 天" % mis)
b, e, w = R.eb_weights(); r = (e / b); mis = 0
for i in range(49, len(r)): mis += float(r.iloc[i] > r.iloc[i - 49:i + 1].mean()) != w.iloc[i]
ok(mis == 0, "4 EB1 的权重用循环另算：不一致 %d 天" % mis)
o, df = R.eb_run(); rb, re_ = b.pct_change()[df.index], e.pct_change()[df.index]; h = df.w_eth.shift(1).fillna(df.w_eth.iloc[0]); n2 = h * re_ + (1 - h) * rb - R.FEE * 2 * (df.w_eth - h).abs()
ok(np.abs(n2 - df.net).max() < 1e-15, "5 EB1 的净收益另算一致")
import statsmodels.api as sm
m = sm.OLS(df.net.values, sm.add_constant(np.column_stack([rb.values, re_.values]))).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False)); ok(abs(m.tvalues[0] - o["t"]) < 1e-6, "6 EB1 的 t 和 statsmodels 一致")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
