# -*- coding: utf-8 -*-
"""复现第 252–255 条。先运行 py dl67.py m1 下载事件前后的 1 分钟线（约 670 MB）。用法：py verify.py"""
import json, os
import pandas as pd
import ev67 as E, r67 as R
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8")); bad = 0
R.EV = E.events()
for sp in R.SPECS:
    d = R.run(sp); s = R.stat(d); e = EXP[sp["id"]]; ok = s["n"] == e["n"] and abs(s["mean"] - e["mean"]) < 1e-9 and abs(s["t"] - e["t"]) < 1e-6; bad += not ok
    print("%s 第 %d 条 %s：%d 笔，每笔净收益 %+.4f%%（t %.2f）" % ("一致" if ok else "不一致", e["no"], sp["id"], s["n"], 100 * s["mean"], s["t"]), flush=True)
print("全部一致" if bad == 0 else "有 %d 条不一致" % bad)
