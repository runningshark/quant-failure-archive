# -*- coding: utf-8 -*-
"""复现第 286、288、289、290 条：py verify.py"""
import importlib, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); e = json.load(open(os.path.join(H, "expected.json"))); bad = 0
for rd in (77, 78, 79):
    d = os.path.join(H, "r%d" % rd); sys.path.insert(0, d); os.chdir(d); sys.modules.pop("common", None); m = importlib.import_module("r%d" % rd)
    for k, x in e.items():
        if x["round"] != rd: continue
        o = m.timing(k)[0] if rd == 77 else m.run()[0]; v = o.get("alpha", o.get("mean")); ok = abs(v - x["value"]) < 1e-9; bad += not ok
        print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.4f%%（t %.2f）" % (x["no"], k, 100 * v, o["t"]))
    sys.path.remove(d)
print("全部一致" if not bad else "有不一致的")
