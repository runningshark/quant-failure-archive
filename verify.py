# -*- coding: utf-8 -*-
"""复现第 270–279 条（不含 269）。先 py r71/dl71.py、py r73/dl73.py 下载不能转发的数据，再 py verify.py。"""
import importlib, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); e = json.load(open(os.path.join(H, "expected.json"))); bad = 0
for rd in (71, 72, 73):
    d = os.path.join(H, "r%d" % rd); sys.path.insert(0, d); os.chdir(d); sys.modules.pop("common", None); m = importlib.import_module("r%d" % rd)
    for k, x in e.items():
        if x["round"] != rd: continue
        if rd == 71: o = {"NQ2": m.run_nq2, "MK1": lambda: m.run_mk("BTCUSDT"), "MK2": lambda: m.run_mk("ETHUSDT")}[k]()[0]
        elif rd == 72: o = m.timing(k)[0]
        else: a, c = k.split("_"); o = m.timing(a, c)[0]
        v = o.get("alpha", o.get("mean")); ok = abs(v - x["value"]) < 1e-6 and abs(o["t"] - x["t"]) < 1e-3; bad += not ok
        print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.4f%%（t %.2f）" % (x["no"], k, 100 * v, o["t"]))
    sys.path.remove(d)
print("全部一致" if not bad else "有不一致的（第七十三轮用的 Upbit 数据可能已经补全过）")
