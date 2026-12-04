# -*- coding: utf-8 -*-
"""第一百零九轮自检：从原始文件用直白写法另算抽到的交易（净额、带动方、大波动、收益）。"""
import csv, gzip, os, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
def rd(mk, coin): return {int(r["t"]): r for r in csv.DictReader(gzip.open(os.path.join(D, "%s_%sUSDT.csv.gz" % (mk, coin)), "rt"))}
random.seed(109); cache = {}
for k in ["SL1", "PL1", "DV1"]:
    T = list(csv.DictReader(open(os.path.join(HERE, "trades109_%s.csv" % k))))
    for r in random.sample(T, 5):
        c = r["coin"]
        if c not in cache:
            S, P = rd("spot", c), rd("perp", c); ts = sorted(set(S) & set(P)); cache[c] = (S, P, ts)
        S, P, ts = cache[c]; i = int(r["i"]); t = ts[i]
        ns = 2 * float(S[t]["tbq"]) - float(S[t]["qv"]); npp = 2 * float(P[t]["tbq"]) - float(P[t]["qv"]); ret = float(P[t]["c"]) / float(P[t]["o"]) - 1
        prev = [float(P[u]["c"]) / float(P[u]["o"]) - 1 for u in ts[i - 720:i]]; big = abs(ret) >= 1.5 * st.stdev(prev); d = 1 if ret > 0 else -1
        if k == "SL1": cond = big and abs(ns) >= 1.5 * abs(npp) and (ns > 0) == (ret > 0); side = d
        elif k == "PL1": cond = big and abs(npp) >= 1.5 * abs(ns) and (npp > 0) == (ret > 0); side = -d
        else:
            cond = ns * npp < 0 and abs(ns) >= st.median([abs(2 * float(S[u]["tbq"]) - float(S[u]["qv"])) for u in ts[i - 720:i]]) and abs(npp) >= st.median([abs(2 * float(P[u]["tbq"]) - float(P[u]["qv"])) for u in ts[i - 720:i]]); side = 1 if ns > 0 else -1
        net = side * (float(P[ts[i + 24]]["c"]) / float(P[ts[i + 1]]["o"]) - 1) - 0.002
        ok(cond and side == float(r["side"]) and abs(net - float(r["net"])) < 1e-12, "%s %s %s 净收益 %.4f" % (k, c, r["entry"], net))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
