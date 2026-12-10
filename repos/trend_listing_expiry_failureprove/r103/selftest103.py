# -*- coding: utf-8 -*-
"""自检：逐笔用 csv 模块从原始 1 小时线重算；结算时刻用另一种算法（夏令时按欧盟规则：3 月最后一个周日到 10 月最后一个周日）核对。"""
import csv, datetime as dt
import pandas as pd
rows = {int(r["t"]): (float(r["o"]), float(r["c"])) for r in csv.DictReader(open("data/BTCUSDT_1h.csv"))}
def bst(d):
    def lastsun(m):
        x = dt.date(d.year, m, 31)
        while x.weekday() != 6: x -= dt.timedelta(days=1)
        return x
    return lastsun(3) <= d < lastsun(10)
ok = True
for k in ("CM1", "BQ1"):
    T = pd.read_csv("trades103_%s.csv" % k, parse_dates=["t"])
    for _, r in T.iterrows():
        d = dt.date.fromisoformat(r.day)
        h = (14 if bst(d) else 15) if k == "CM1" else 7
        t0 = int(dt.datetime(d.year, d.month, d.day, h, tzinfo=dt.timezone.utc).timestamp() * 1000)
        o, c = rows[t0]; net = -(c / o - 1) - 0.002
        if abs(net - r.net) > 1e-12: ok = False; print("不一致", k, r.day, net, r.net)
print("逐笔重算、时刻核对：", "一致" if ok else "有不一致")
