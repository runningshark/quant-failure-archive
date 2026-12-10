# -*- coding: utf-8 -*-
"""下载数据（币安 Vision，约 170 个月度文件），重跑第一百一十三轮，和仓库里的结果比。用法：python verify.py"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "r113"); PY = sys.executable; res = os.path.join(W, "results113.json")
old = json.load(open(res, encoding="utf-8")); shutil.copy(res, res + ".orig"); os.makedirs(os.path.join(W, "data"), exist_ok=True)
subprocess.run([PY, "dl113.py"], cwd=W, check=True, stdout=subprocess.DEVNULL); subprocess.run([PY, "r113.py"], cwd=W, check=True, stdout=subprocess.DEVNULL)
new = json.load(open(res, encoding="utf-8")); shutil.move(res + ".orig", res); bad = 0
for k in ("405", "406"):
    same = abs(new[k]["t"] - old[k]["t"]) < 1e-6 and new[k]["n"] == old[k]["n"]; bad += not same
    print(k, "笔数 %d" % old[k]["n"], "t=%.2f" % old[k]["t"], "一致" if same else "不一致：重跑 t=%s" % new[k]["t"])
print("全部一致" if not bad else "%d 条不一致" % bad)
