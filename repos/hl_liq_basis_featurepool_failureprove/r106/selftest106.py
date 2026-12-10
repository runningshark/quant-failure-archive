# -*- coding: utf-8 -*-
"""第一百零六轮自检：用直白循环另算抽到的交易结果和几个特征值。"""
import os, random
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
random.seed(106)
for k, sign in [("ML-L", 1), ("ML-S", -1)]:
    T = pd.read_csv(os.path.join(HERE, "trades106_%s.csv" % k), parse_dates=["entry"])
    for _, r in T.sample(6, random_state=106).iterrows():
        x = pd.read_csv(os.path.join(D, r.coin + "USDT.csv.gz")); i = int(r.i)
        H, L, C, O = x.h.values, x.l.values, x.c.values, x.o.values
        trs = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 19, i + 1)]; A = sum(trs) / 20
        e = O[i + 1]; tp = e + sign * 2 * A; sl = e - sign * A; px = None
        for kk in range(i + 1, i + 25):
            if (sign > 0 and L[kk] <= sl) or (sign < 0 and H[kk] >= sl): px = sl if kk == i + 1 else (min(O[kk], sl) if sign > 0 else max(O[kk], sl)); break
            if (sign > 0 and H[kk] >= tp) or (sign < 0 and L[kk] <= tp): px = tp if kk == i + 1 else (max(O[kk], tp) if sign > 0 else min(O[kk], tp)); break
        if px is None: px = C[i + 24]
        net = sign * (px / e - 1) - 0.002
        ok(abs(net - r.net) < 1e-9, "%s %s %s 净收益 %.5f" % (k, r.coin, r.entry, r.net))
import r106
p = r106.panel()["BTC"]; x = p["x"]; f = p["f"]
for i in random.sample(range(100, len(x)), 3):
    c = x.c.values; ok(abs(f.ma50_dev.iloc[i] - (c[i] / c[i - 49:i + 1].mean() - 1)) < 1e-12, "BTC 第 %d 根 ma50_dev" % i)
    ok(abs(f.taker_buy_ratio_10.iloc[i] - x.tbv.values[i - 9:i + 1].sum() / x.v.values[i - 9:i + 1].sum()) < 1e-12, "BTC 第 %d 根 taker_buy_ratio_10" % i)
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
