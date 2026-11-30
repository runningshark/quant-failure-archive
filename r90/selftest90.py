# -*- coding: utf-8 -*-
"""第九十轮自检。用法：py selftest90.py"""
import json, os, numpy as np, pandas as pd
import r90 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
P = R.vx_panel(); F = R.vx_front(); days = list(P.index); rng = np.random.RandomState(0); err = 0
for d in rng.choice(F.dropna().index, 300, replace=False):
    i = days.index(d); cand = [e for e in sorted(P.columns) if e > d and sum(1 for x in days[i + 1:] if x <= e) >= 5 and pd.notna(P.at[d, e]) and pd.notna(P.at[days[i + 1], e])]
    err += cand[0] != F.at[d, "contract"]
ok(err == 0, "1 抽 300 天用循环另选前月合约，一致")
ret, rf = R.bond(); y = R.fred("DGS10") / 100; d = ret.index[5000]; j = list(y.index).index(d); y0, y1 = y.iloc[j - 1], y.iloc[j]
D_ = sum(5 / (1 + y0 / 2) ** k for k in range(1, 21)) * 0 + sum((k / 2) * (y0 / 2 * 100) / (1 + y0 / 2) ** k for k in range(1, 21)) / 100 + 10 * 1 / (1 + y0 / 2) ** 20   # 麦考利久期（平价债券，票息 = 收益率）
ok(abs(D_ / (1 + y0 / 2) - (1 / y0) * (1 - 1 / (1 + y0 / 2) ** 20)) < 1e-9, "2 修正久期公式和按现金流另算一致（%.3f）" % (D_ / (1 + y0 / 2)))
idx = ret[(ret.index >= "1980-01-01") & (ret.index <= "2026-10-22")].index; A = [a for a in R.auctions10() if idx[0] <= a <= idx[-1]]; il = list(idx); want = set()
for a in A:
    i = next(k for k, x in enumerate(il) if x >= a); want.update(il[i:i + 5])
p = R.ta_pos("TA1", idx); ok(want == set(p[p == 1].index), "3 TA1 的持有日用循环另算一致")
o, df = R.vx_eval("VF1", with_variants=False); res = json.load(open("results/results90.json", encoding="utf-8")); ok(abs(o["alpha"] - res["VF1"]["alpha"]) < 1e-12, "4 VF1 重跑结果相同")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
