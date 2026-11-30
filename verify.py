# -*- coding: utf-8 -*-
"""复现第 280–282 条：先 py dl74.py，再 py verify.py。"""
import json, os
import r74 as R
e = json.load(open(os.path.join(R.HERE, "results", "expected.json"))); bad = 0
for k, x in e.items():
    o = R.timing(k)[0] if k != "BF3" else R.run_bf3()[0]; v = o.get("alpha", o.get("mean")); ok = abs(v - x["value"]) < 1e-6; bad += not ok
    print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.4f%%（t %.2f）" % (x["no"], k, 100 * v, o["t"]))
print("全部一致" if not bad else "有不一致的（Bitfinex 的历史数据可能被修订过）")
