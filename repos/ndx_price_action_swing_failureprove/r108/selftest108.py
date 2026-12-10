# -*- coding: utf-8 -*-
"""第一百零八轮自检：抽查交易的信号日大盘条件（直白重算）和 ATR 止损。"""
import csv, os, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
def rd(s): return [dict(date=r["date"], o=float(r["o"]), h=float(r["h"]), l=float(r["l"]), c=float(r["c"])) for r in csv.DictReader(open(os.path.join(D, s + ".csv"))) if all(float(r[k]) > 0 for k in "ohlc") and r["date"] <= "2026-11-30"]
Q = rd("QQQ"); qi = {b["date"]: i for i, b in enumerate(Q)}; QC = [b["c"] for b in Q]
def v20(i): r = [QC[j] / QC[j - 1] - 1 for j in range(i - 19, i + 1)]; return st.stdev(r)
def regime(i):
    s200 = sum(QC[i - 199:i + 1]) / 200; s50 = sum(QC[i - 49:i + 1]) / 50; s50b = sum(QC[i - 69:i - 19]) / 50
    return QC[i] > s200 and s50 > s50b and v20(i) < st.median([v20(j) for j in range(i - 251, i + 1)])
random.seed(108)
for k in ["PB-SLOW", "BO-SLOW-ATR", "IB-SLOW-ATR"]:
    T = list(csv.DictReader(open(os.path.join(HERE, "trades108_%s.csv" % k))))
    for r in random.sample(T, 4):
        x = rd(r["sym"]); t = int(r["sig"]); ok(regime(qi[x[t]["date"]]), "%s %s %s 信号日大盘条件成立" % (k, r["sym"], x[t]["date"]))
        if k.endswith("ATR"):
            tr = [max(x[j]["h"] - x[j]["l"], abs(x[j]["h"] - x[j - 1]["c"]), abs(x[j]["l"] - x[j - 1]["c"])) for j in range(t - 13, t + 1)]
            ok(abs(float(r["pe"]) - 1.5 * sum(tr) / 14 - float(r["stop"])) < 1e-9, "%s %s ATR 止损 %.4f" % (k, r["sym"], float(r["stop"])))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
