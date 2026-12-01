# -*- coding: utf-8 -*-
"""重跑三轮，和仓库里的结果比。先下载仓库里没有的数据（第 104 轮的币安 1 分钟线，第 105 轮的 Ken French 无风险利率，第 106 轮的 1 小时线）。
用法：python verify.py"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = 0
for d, res in [("r104", "results104.json"), ("r105", "results105.json"), ("r106", "results106.json")]:
    w = os.path.join(HERE, d); old = json.load(open(os.path.join(w, res), encoding="utf-8")); shutil.copy(os.path.join(w, res), os.path.join(w, res + ".orig"))
    subprocess.run([PY, "dl%s.py" % d[1:]], cwd=w, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([PY, d + ".py"], cwd=w, check=True, stdout=subprocess.DEVNULL)
    new = json.load(open(os.path.join(w, res), encoding="utf-8")); shutil.move(os.path.join(w, res + ".orig"), os.path.join(w, res))
    for k, o in old.items():
        same = k in new and abs(new[k]["t"] - o["t"]) < 1e-6 and new[k]["verdict"] == o["verdict"]; bad += not same
        print(d, o["no"], k, "t=%.4f" % o["t"], o["verdict"], "一致" if same else "不一致：重跑 t=%s" % new.get(k, {}).get("t"))
print("全部一致" if not bad else "%d 条不一致" % bad)
