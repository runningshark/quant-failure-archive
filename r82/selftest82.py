# -*- coding: utf-8 -*-
"""第八十二轮自检。用法：py selftest82.py"""
import csv, os
import numpy as np, pandas as pd
import r82 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
ev = [(int(r["calc_time"]), float(r["rate"])) for r in csv.DictReader(open(os.path.join(R.D, "funding_events_btc_eth.csv"))) if r["sym"] == "ETHUSDT"]
D_ = 86400000; day = {}
for t, r in ev: k = (t - 1000) // D_ * D_; day[k] = day.get(k, 0.0) + r
k0, k1 = min(day), max(day); ks = list(range(k0, k1 + 1, D_)); v = [day.get(k, 0.0) for k in ks]
f7 = {ks[i]: sum(v[i - 6:i + 1]) * 365 / 7 for i in range(6, len(ks))}
p, px = R.pos_eth(); mis = sum(float(f7[k] <= 0) != p[pd.Timestamp(k, unit="ms")] for k in f7)
ok(mis == 0, "1 NF1 的仓位用原始结算另算：%d 天，不一致 %d 天" % (len(f7), mis))
port, mkt, P, Rr, held = R.alt_panel(); d = port.index[100]; row = [(held.loc[d, s] * Rr.loc[d, s] - R.FEE * abs(P.loc[d, s] - held.loc[d, s])) for s in P.columns if not np.isnan(held.loc[d, s]) and not np.isnan(Rr.loc[d, s])]
ok(abs(np.mean(row) - port[d]) < 1e-15, "2 NF2 抽一天（%s）用循环另算组合收益一致（%d 个币）" % (d.date(), len(row)))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
