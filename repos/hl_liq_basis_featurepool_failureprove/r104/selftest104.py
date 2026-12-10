# -*- coding: utf-8 -*-
"""第一百零四轮自检：用另一种写法抽查事件金额、开平仓价和净收益。"""
import gzip, csv, os, random
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
liq = list(csv.DictReader(gzip.open(os.path.join(D, "liquidation_events.csv.gz"), "rt")))
for k, side, sign in [("LB1", "A", 1), ("SB1", "B", -1)]:
    T = pd.read_csv(os.path.join(HERE, "trades104_%s.csv" % k), parse_dates=["entry"]); random.seed(104)
    for i in random.sample(range(len(T)), 5):
        r = T.iloc[i]; e = int(r.entry.value // 10**6); w0 = e - 300_000
        n = sum(float(x["notional_usd"]) for x in liq if x["coin"] == r.coin and x["side"] == side and w0 <= int(x["time"]) < e)
        rows = {int(x["t"]): float(x["o"]) for x in csv.DictReader(gzip.open(os.path.join(D, "k1m", r.sym + ".csv.gz"), "rt")) if e <= int(x["t"]) <= e + 3_600_000}
        pe, px = rows[e], rows[e + 3_600_000]
        ok(abs(n - r.notional) < 0.05 and n >= 250_000 and abs(sign * (px / pe - 1) - 0.002 - r.net) < 1e-12, "%s %s %s 金额 %.0f 净收益 %.5f" % (k, r.coin, r.entry, n, r.net))
    ok((T.groupby("coin").entry.apply(lambda s: s.sort_values().diff().dt.total_seconds().min() if len(s) > 1 else 1e9) >= 3600).all(), "%s 同一个币两次开仓至少隔 60 分钟" % k)
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
