# -*- coding: utf-8 -*-
"""第一百零五轮自检：直接从原始文件另算几天的基差、套利收益和做空事件。"""
import csv, os, random, datetime as dt
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
for coin in ["BTC", "ETH"]:
    S = {r["date"]: float(r["c"]) for r in csv.DictReader(open(os.path.join(D, "spot_%s.csv" % coin)))}
    F = {(r["date"], r["contract"]): float(r["c"]) for r in csv.DictReader(open(os.path.join(D, "fut_%s.csv" % coin)))}
    rf = {r["date"]: float(r["rf"]) for r in csv.DictReader(open(os.path.join(D, "rf_daily.csv")))}
    B = pd.read_csv(os.path.join(HERE, "detail105_BC1-%s.csv" % coin)); random.seed(105)
    held = B[B.contract.notna()]
    for _, r in held.sample(5, random_state=105).iterrows():
        d1 = r.date[:10]; d0 = (dt.date.fromisoformat(d1) - dt.timedelta(days=1)).isoformat(); c = r.contract
        prev = B[B.date.str[:10] == d0]; pc = prev.contract.iloc[0] if len(prev) else None
        x = (S[d1] / S[d0] - 1) - (F[(d1, c)] / F[(d0, c)] - 1) * F[(d0, c)] / S[d0] - rf.get(d1, 0)
        if not isinstance(pc, str) or pc != c: x -= 0.002
        ok(abs(x - r.excess) < 1e-12, "%s BC1 %s 合约 %s 超额 %.6f" % (coin, d1, c, r.excess))
    T = pd.read_csv(os.path.join(HERE, "detail105_BS1-%s.csv" % coin))
    for _, r in T.head(3).iterrows():
        e, x = S[r.entry[:10]], S[r.exit[:10]]
        ok(abs(-(x / e - 1) - 0.002 - r.net) < 1e-12 and (dt.date.fromisoformat(r.exit[:10]) - dt.date.fromisoformat(r.entry[:10])).days == 7, "%s BS1 %s 净收益 %.4f" % (coin, r.entry[:10], r.net))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
