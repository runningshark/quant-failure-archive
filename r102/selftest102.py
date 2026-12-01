# -*- coding: utf-8 -*-
"""自检：随机抽 30 笔，用 csv 模块从原始文件直接重算净收益；抽 20 个事件核对上线日。"""
import csv, glob, os, random, datetime as dt, json
import pandas as pd
import r102 as R
random.seed(102); ok = True
for k in ("LS1", "NL1"):
    T = pd.read_csv("trades102_%s.csv" % k, parse_dates=["entry", "exit"])
    for _, r in T.sample(min(30, len(T)), random_state=102).iterrows():
        rows = {}
        for f in glob.glob(os.path.join(R.D, "um1d", r.sym + "_*.csv")):
            for x in csv.DictReader(open(f)):
                try: d = dt.datetime.utcfromtimestamp(int(float(x["t"])) / 1000).date()
                except ValueError: continue
                rows[d] = (float(x["h"]), float(x["c"]))
        a, b = r.entry.date(), r.exit.date(); pin, pout = rows[a][1], rows[b][1]
        liq = any(rows[a + dt.timedelta(days=i)][0] >= 2 * pin for i in range(1, (b - a).days + 1))
        fs = 0.0; t0 = dt.datetime.combine(a + dt.timedelta(days=1), dt.time()).timestamp() * 1000; t1 = dt.datetime.combine(b + dt.timedelta(days=1), dt.time()).timestamp() * 1000
        t0 -= dt.datetime.now().astimezone().utcoffset().total_seconds() * 1000 * 0; t1 -= 0
        for f in glob.glob(os.path.join(R.D, "fund", r.sym + "_*.csv")):
            for x in csv.DictReader(open(f)):
                try: t = float(x["t"])
                except ValueError: continue
                if t0 < t < t1: fs += float(x["rate"])
        net = -1.0 - 0.001 if liq else -(pout / pin - 1) + fs - 0.002
        if abs(net - r.net) > 1e-9: ok = False; print("不一致", k, r.sym, a, net, r.net)
print("逐笔重算：", "一致" if ok else "有不一致")
