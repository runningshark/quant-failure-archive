# -*- coding: utf-8 -*-
"""第九十一轮自检。用法：py selftest91.py"""
import json, numpy as np, pandas as pd
import r91 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
v = R.idx.values; ma = np.full(len(v), np.nan)
for i in range(199, len(v)): ma[i] = v[i - 199:i + 1].mean()
tr = pd.Series(np.where(np.isnan(ma), np.nan, (v > ma).astype(float)), index=R.idx.index); f = R.filtered("SANTA"); b = R.base_pos("SANTA")
ok(np.allclose((b * tr).dropna().values, f.dropna().values) and (f.dropna().index == (b * tr).dropna().index).all(), "1 圣诞行情加过滤 = 原仓位 × 用循环算的 200 日均线信号")
N, ex = R.member_net(); c, _ = R.combo("EW"); rng = np.random.RandomState(1); err = 0
for d in rng.choice(c.index, 500, replace=False):
    row = N.loc[d].dropna(); err += abs(row.mean() - c[d]) > 1e-15
ok(err == 0, "2 等权组合：抽 500 天用逐行平均另算一致")
ci, _ = R.combo("IV"); sd = N.rolling(252, min_periods=252).std().shift(1); err = 0
for d in rng.choice(ci.index, 500, replace=False):
    w = (1 / sd.loc[d]).where(N.loc[d].notna()).dropna(); err += abs((w / w.sum() * N.loc[d][w.index]).sum() - ci[d]) > 1e-15
ok(err == 0, "3 按波动率倒数加权：抽 500 天另算一致")
ok(N["PF1"].first_valid_index() >= pd.Timestamp("1994-09-01") and N["OPX"].first_valid_index() >= pd.Timestamp("1973-05-01"), "4 议息、期权到期成员从各自的开始日起计入")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
