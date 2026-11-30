# -*- coding: utf-8 -*-
"""第七十九轮自检。用法：py selftest79.py"""
import csv, gzip, os
import numpy as np, pandas as pd
import r79 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
for sym in ("BTCUSDT", "DOGEUSDT"):
    rows = list(csv.DictReader(gzip.open(os.path.join(R.D, "h1", sym + ".csv.gz"), "rt"))); res = {}
    for i in range(len(rows) - 1):
        t = int(float(rows[i]["t"])) // 1000; h = (t % 86400) // 3600
        if h > 19 or int(float(rows[i + 1]["t"])) // 1000 - t != 3600: continue
        d = pd.Timestamp(t - h * 3600, unit="s")
        if not (R.START <= d <= R.END): continue
        o = float(rows[i]["o"]); L = o * 0.998; lo = min(float(rows[i]["l"]), float(rows[i + 1]["l"])); c = float(rows[i + 1]["c"])
        res[(d, h)] = (lo < L, c / L - 1 if lo < L else None, c / o - 1)
    x = R.trades(sym); mis = sum((res[(r.t, r.h)][0] != r.fill) or (r.fill and abs(res[(r.t, r.h)][1] - r.gross) > 1e-12) or abs(res[(r.t, r.h)][2] - r.mkt) > 1e-12 for r in x.itertuples())
    ok(len(res) == len(x) and mis == 0, "1 %s 用循环另算：%d 个（天, 整点），不一致 %d 个" % (sym, len(x), mis))
p = R.panel(); f = p[p.fill]; s = {}; n = {}
for r in f.itertuples(): s[r.t] = s.get(r.t, 0.0) + r.gross - R.RT; n[r.t] = n.get(r.t, 0) + 1
x = R.daily(p); ok(max(abs(s[d] / n[d] - x[d]) for d in x.index) < 1e-15, "2 每天的组合平均用循环另算一致（%d 天）" % len(x))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
