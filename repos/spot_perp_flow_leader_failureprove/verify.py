# -*- coding: utf-8 -*-
"""下载数据（币安 Vision），重跑第一百零九轮，和仓库里的结果比。用法：python verify.py"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "r109"); PY = sys.executable; res = os.path.join(W, "results109.json")
old = json.load(open(res, encoding="utf-8")); shutil.copy(res, res + ".orig")
subprocess.run([PY, "dl109.py"], cwd=W, check=True, stdout=subprocess.DEVNULL); subprocess.run([PY, "r109.py"], cwd=W, check=True, stdout=subprocess.DEVNULL)
new = json.load(open(res, encoding="utf-8")); shutil.move(res + ".orig", res); bad = 0
for k, o in old.items():
    if k.startswith("_"): continue
    same = abs(new[k]["t"] - o["t"]) < 1e-6 and new[k]["verdict"] == o["verdict"]; bad += not same
    print(o["no"], k, "t=%.4f" % o["t"], o["verdict"], "一致" if same else "不一致：重跑 t=%s" % new[k]["t"])
print("全部一致" if not bad else "%d 条不一致" % bad)
