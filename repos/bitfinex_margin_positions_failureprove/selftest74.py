# -*- coding: utf-8 -*-
"""第七十四轮自检。用法：py selftest74.py"""
import csv, os, statistics
import numpy as np, pandas as pd
import r74 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
L = {int(r["t"]): float(r["pos"]) for r in csv.DictReader(open(os.path.join(R.D, "bfx_pos_long.csv")))}
S = {int(r["t"]): float(r["pos"]) for r in csv.DictReader(open(os.path.join(R.D, "bfx_pos_short.csv")))}
DAY = 86400000; days = sorted(set(L) | set(S)); px = R.price(); idx = px.index[(px.index >= R.START) & (px.index <= R.END)]
# BF1：第 d−1 天收盘 = 第 d 天 00:00 的仓位比 30 天前多（缺的日子沿用最多 3 天）
def last_val(dct, t, lim=3):
    for k in range(lim + 1):
        if t - k * DAY in dct: return dct[t - k * DAY], k
    return None, None
p1 = R.pos_bf("BF1").reindex(px.index); bad1 = 0
for d in idx:
    t = int(d.value // 10**6) + DAY; a, k = last_val(L, t)
    if a is None or (t - k * DAY - 30 * DAY) not in L: continue
    bad1 += float(a / L[t - k * DAY - 30 * DAY] - 1 > 0) != p1[d]
ok(bad1 == 0, "1 BF1 用原始文件逐日另算：%d 天，不一致 %d 天" % (len(idx), bad1))
# BF2
r = {t: L[t] / (L[t] + S[t]) for t in days if t in L and t in S}; ks = sorted(r); pos2 = {}
for i, t in enumerate(ks):
    w = [r[ks[j]] for j in range(i) if ks[j] >= t - 365 * DAY]
    if len(w) >= int(0.9 * 365): pos2[t] = float(r[t] > statistics.median(w))
p2 = R.pos_bf("BF2").reindex(px.index); bad2 = 0; n2 = 0
for d in idx:
    t = int(d.value // 10**6) + DAY
    for k in range(4):
        if t - k * DAY in pos2: bad2 += pos2[t - k * DAY] != p2[d]; n2 += 1; break
ok(bad2 == 0 and n2 > 3000, "2 BF2 用 statistics.median 另算：%d 天，不一致 %d 天" % (n2, bad2))
# BF3
ev = R.bf3_events(); sk = sorted(S); mine = []; last = None
for i, t in enumerate(sk):
    w = [S[sk[j]] for j in range(i) if sk[j] >= t - 365 * DAY]
    if len(w) < int(0.9 * 365) or not S[t] > max(w): continue
    d = pd.Timestamp(t - DAY, unit="ms")
    if d < pd.Timestamp(R.START) or d + pd.Timedelta(days=30) > pd.Timestamp(R.END) or (last is not None and d <= last): continue
    mine.append(d); last = d + pd.Timedelta(days=30)
ok([x for x in mine] == list(ev.t), "3 BF3 的 %d 个事件日期用循环另算一致" % len(ev))
# 截短
full = {k: R.pos_bf(k) for k in ("BF1", "BF2")}; ob = R.bfx; CUT = pd.Timestamp("2022-06-30"); R.bfx = lambda _o=ob: _o()[:CUT]
okk = all((R.pos_bf(k).dropna() == full[k][R.pos_bf(k).dropna().index]).all() for k in ("BF1", "BF2")); R.bfx = ob
ok(okk, "4 仓位数据截到 2022-06-30：之前的仓位都不变")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
