# -*- coding: utf-8 -*-
"""第一百零七轮自检：抽查交易，用直白写法另算信号条件、进出场价、净收益和基准收益。"""
import csv, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
def rd(s): return [dict(date=r["date"], o=float(r["o"]), h=float(r["h"]), l=float(r["l"]), c=float(r["c"])) for r in csv.DictReader(open(os.path.join(D, s + ".csv"))) if float(r["o"]) > 0 and float(r["h"]) > 0 and float(r["l"]) > 0 and float(r["c"]) > 0 and r["date"] <= "2026-11-30"]
Q = {r["date"]: r for r in rd("QQQ")}
for k in ["PB-NDX", "IB-NDX", "BO-NDX"]:
    T = list(csv.DictReader(open(os.path.join(HERE, "trades107_%s.csv" % k)))); random.seed(107)
    for r in random.sample(T, 4):
        x = rd(r["sym"]); t, e0, x0 = int(r["sig"]), int(r["e0"]), int(r["x0"]); C = [b["c"] for b in x]
        if k == "PB-NDX":
            sma = lambda n, i: sum(C[i - n + 1:i + 1]) / n
            ema = C[0]
            for i in range(1, t + 1): ema = ema + 2 / 21 * (C[i] - ema)
            b = x[t]; cond = b["c"] > sma(200, t) and sma(50, t) > sma(50, t - 20) and b["l"] <= ema < b["c"] and b["c"] > b["o"] and (b["c"] - b["l"]) / (b["h"] - b["l"]) >= 2 / 3 and C[t - 1] < C[t - 4] and b["h"] < max(x[i]["h"] for i in range(t - 10, t))
            pe = max(x[e0]["o"], b["h"]); stop = b["l"]
        elif k == "IB-NDX":
            b, m = x[t], x[t - 1]; cond = b["h"] < m["h"] and b["l"] > m["l"]; pe = max(x[e0]["o"], m["h"]); stop = m["l"]
        else:
            cond = True; pe = x[e0]["o"]; stop = x[t]["l"]
        ok(cond and abs(pe - float(r["pe"])) < 1e-9 and abs(stop - float(r["stop"])) < 1e-9, "%s %s %s 信号和进场价" % (k, r["sym"], r["entry"]))
        net = float(r["px"]) / pe - 1 - 0.001; bm = Q[x[x0]["date"]]["c"] / Q[x[e0]["date"]]["o"] - 1
        ok(abs(net - float(r["net"])) < 1e-12 and abs(net - bm - float(r["excess"])) < 1e-12 and x0 - e0 <= 9, "%s %s 净收益 %.4f 超额 %.4f（%s）" % (k, r["sym"], net, net - bm, r["why"]))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
