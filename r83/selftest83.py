# -*- coding: utf-8 -*-
"""第八十三轮自检。用法：py selftest83.py"""
import numpy as np, pandas as pd
import r83 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
P, C = R.panel(); W = R.weights("LV1"); d = sorted(W)[150]; pick, uni = W[d]
cap = C.loc[d - pd.Timedelta(days=1)]; age = P.notna().cumsum().loc[d]; cand = [a for a in cap.index if age[a] >= 90 and not np.isnan(cap[a]) and not np.isnan(P.loc[d, a])]
top = sorted(cand, key=lambda a: -cap[a])[:50]; ok(set(top) == set(uni), "1 抽一周（%s）的币池用循环另算一致（%d 个）" % (d.date(), len(top)))
lr = np.log(P).diff(); vol = {a: lr[a].loc[d - pd.Timedelta(days=29):d].std() for a in top}; mine = sorted([a for a in top if not np.isnan(vol[a])], key=lambda a: vol[a])[:10]
ok(set(mine) == set(pick), "2 同一周按 30 天波动率选的 10 个一致")
x = R.returns(W); dates = sorted(W); d2 = dates[200]; t = d2 + pd.Timedelta(days=3); pk = W[d2][0]; r = P.pct_change().loc[t, pk].fillna(0).mean()
ok(abs(x.ret[t] - r) < 1e-15, "3 抽一天（%s）的组合收益另算一致" % t.date())
full = R.weights("LV2"); CUT = pd.Timestamp("2021-06-30"); P0, C0 = P, C; R._C["p"] = (P0[:CUT], C0[:CUT]); cut = R.weights("LV2"); R._C["p"] = (P0, C0)
ok(all(cut[k][0] == full[k][0] for k in cut if k <= CUT - pd.Timedelta(days=1)), "4 数据截到 2021-06-30：之前每周选中的币都不变")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
