# -*- coding: utf-8 -*-
"""第七十八轮自检。用法：py selftest78.py"""
import csv, gzip, os
import numpy as np, pandas as pd
import r78 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
for sym in ("SOLUSDT", "XRPUSDT", "WIFUSDT"):
    rows = list(csv.DictReader(gzip.open(os.path.join(R.D, "h1", sym + ".csv.gz"), "rt"))); res = {}
    for i in range(len(rows) - 1):
        t = int(float(rows[i]["t"])) // 1000
        if t % 86400 != 21 * 3600 or int(float(rows[i + 1]["t"])) // 1000 - t != 3600: continue
        d = pd.Timestamp(t - 21 * 3600, unit="s")
        if not (R.START <= d <= R.END): continue
        L = float(rows[i]["o"]); lo = min(float(rows[i]["l"]), float(rows[i + 1]["l"]))
        res[d] = (lo < L, float(rows[i + 1]["c"]) / L - 1 if lo < L else None)
    x = R.day_trades(sym); mis = sum((res[r.t][0] != r.fill) or (r.fill and abs(res[r.t][1] - r.gross) > 1e-12) for r in x.itertuples())
    ok(len(res) == len(x) and mis == 0, "1 %s 用循环另算：%d 天，不一致 %d 天" % (sym, len(x), mis))
p = R.panel(); f = p[p.fill]; mine = {}
for r in f.itertuples(): mine.setdefault(r.t, []).append(r.gross - R.RT)
x = R.port(p); ok(max(abs(np.mean(mine[d]) - x[d]) for d in x.index) < 1e-15, "2 组合每天的平均用循环另算一致（%d 天）" % len(x))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
