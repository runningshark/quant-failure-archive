# -*- coding: utf-8 -*-
"""第八十六轮自检：用循环另算平均值和 Newey-West t。用法：py selftest86.py"""
import csv, json, os, math
import r86 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
def nw(x, L=10):
    n = len(x); m = sum(x) / n; e = [v - m for v in x]; s = sum(v * v for v in e) / n
    for l in range(1, L + 1): s += 2 * (1 - l / (L + 1)) * sum(e[i] * e[i - l] for i in range(l, n)) / n
    return m, m / math.sqrt(s / n)
res = json.load(open(os.path.join(R.HERE, "results", "results86.json"), encoding="utf-8"))
for k, s in R.SPEC.items():
    rows = [(r["date"], float(r[s[3]]) / 100) for r in csv.DictReader(open(os.path.join(R.D, s[2])))]; x = [v - s[6] / 252 for d, v in rows if s[4] <= d <= "2026-09-30"]
    m, t = nw(x); ok(abs(m * 252 - res[k]["mean"]) < 1e-12 and abs(t - res[k]["t"]) < 1e-6, "%s 平均 %.4f、t %.3f 和主代码一致" % (k, m * 252, t))
    xt = [v - s[6] / 252 for d, v in rows if s[5] <= d <= "2026-09-30"]; m2, t2 = nw(xt); ok(abs(t2 - res[k]["t_test"]) < 1e-6, "%s 验证段 t %.3f 一致" % (k, t2))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
