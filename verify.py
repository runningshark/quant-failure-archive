# -*- coding: utf-8 -*-
"""下载数据（币安 Vision，6 个币 1 分钟线约 480 个月度文件），重跑第一百一十七轮，和仓库里的结果比。用法：python verify.py"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "r117"); PY = sys.executable; res = os.path.join(W, "results117.json")
old = json.load(open(res, encoding="utf-8")); shutil.copy(res, res + ".orig"); os.makedirs(os.path.join(W, "data"), exist_ok=True)
subprocess.run([PY, "dl117.py"], cwd=W, check=True, stdout=subprocess.DEVNULL); subprocess.run([PY, "r117.py"], cwd=W, check=True, stdout=subprocess.DEVNULL)
new = json.load(open(res, encoding="utf-8")); shutil.move(res + ".orig", res); bad = 0
for no, k in (("407", "A"), ("408", "B"), ("409", "C")):
    o, n = old["main"][k], new["main"][k]; same = o["n"] == n["n"] and abs(o["t"] - n["t"]) < 1e-6; bad += not same
    print(no, k, "笔数 %d" % o["n"], "t=%.2f" % o["t"], o["verdict"], "一致" if same else "不一致：重跑 t=%s" % n["t"])
print("全部一致" if not bad else "%d 条不一致" % bad)
