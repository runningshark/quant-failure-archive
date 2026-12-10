# -*- coding: utf-8 -*-
"""复现第 256 条：先 py prep68.py 下载并整理数据，再 py verify.py。"""
import json, os
import r68 as R
HERE = os.path.dirname(os.path.abspath(__file__)); e = json.load(open(os.path.join(HERE, "results", "expected.json")))
d = R.run_all(); s = R.cl(d); ok = s["n"] == e["n"] and abs(s["mean"] - e["mean"]) < 1e-12 and abs(s["t"] - e["t"]) < 1e-9
print(("一致" if ok else "不一致") + " 第 256 条：%d 笔，每笔净收益 %+.4f%%（t %.2f）" % (s["n"], 100 * s["mean"], s["t"]))
