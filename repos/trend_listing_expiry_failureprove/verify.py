# -*- coding: utf-8 -*-
"""重跑每一轮，和仓库里的结果比。用法：python verify.py          （只跑自带数据的第九十八、一百轮）
                                    python verify.py --download  （先下载数据，再把五轮全部重跑）"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
ROUNDS = [("r98", None, "results/results98.json"), ("r100", None, "results/results100.json"),
          ("r101", "dl101.py", "results/results101.json"), ("r102", "dl102.py", "results102.json"), ("r103", "dl103.py", "results103.json")]
dl = "--download" in sys.argv; bad = 0
for d, dls, res in ROUNDS:
    if dls and not dl: print(d, "跳过（要先下载数据，加 --download）"); continue
    w = os.path.join(HERE, d); old = json.load(open(os.path.join(w, res), encoding="utf-8")); shutil.copy(os.path.join(w, res), os.path.join(w, res + ".orig"))
    if dls: subprocess.run([PY, dls], cwd=w, check=True)
    subprocess.run([PY, d + ".py"], cwd=w, check=True, stdout=subprocess.DEVNULL)
    new = json.load(open(os.path.join(w, res), encoding="utf-8")); shutil.move(os.path.join(w, res + ".orig"), os.path.join(w, res))
    for k, o in old.items():
        same = k in new and abs(new[k]["t"] - o["t"]) < 1e-6 and new[k]["verdict"] == o["verdict"]; bad += not same
        print(d, o["no"], k, "t=%.4f" % o["t"], o["verdict"], "一致" if same else "不一致：重跑 t=%s" % (new.get(k, {}).get("t")))
print("全部一致" if not bad else "%d 条不一致" % bad)
