# -*- coding: utf-8 -*-
"""复现第 257、258 条：先 py prep68.py 下载并整理数据，再 py verify.py。"""
import json, os
import r69 as R
e = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "expected.json"))); bad = 0
for sp in R.SPECS:
    s = R.cl(R.run(sp)); x = e[sp["id"]]; ok = s["n"] == x["n"] and abs(s["mean"] - x["mean"]) < 1e-12; bad += not ok
    print(("一致" if ok else "不一致") + " 第 %d 条 %s：%d 笔，每笔净收益 %+.4f%%（t %.2f）" % (x["no"], sp["id"], s["n"], 100 * s["mean"], s["t"]))
print("全部一致" if not bad else "有不一致的")
