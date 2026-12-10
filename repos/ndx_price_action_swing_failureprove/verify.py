# -*- coding: utf-8 -*-
"""重跑第一百零七、一百零八轮并和仓库里的结果比。先用 dl107.py 从 Yahoo Finance 下载日线（数据不随仓库转发；成分名单用仓库里的 ndx_members.json）。
Yahoo 的复权价会随新的分红拆股小幅变化，所以这里按"判定一致、t 相差 < 0.05"核对。用法：python verify.py"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = 0
subprocess.run([PY, "dl107.py"], cwd=os.path.join(HERE, "r107"), check=True, stdout=subprocess.DEVNULL)
d108 = os.path.join(HERE, "r108", "data")
if not os.path.exists(d108): shutil.copytree(os.path.join(HERE, "r107", "data"), d108)
for rn in ["r107", "r108"]:
  W = os.path.join(HERE, rn); res = os.path.join(W, "results%s.json" % rn[1:]); old = json.load(open(res, encoding="utf-8")); shutil.copy(res, res + ".orig")
  subprocess.run([PY, rn + ".py"], cwd=W, check=True, stdout=subprocess.DEVNULL)
  new = json.load(open(res, encoding="utf-8")); shutil.move(res + ".orig", res)
  for k, o in old.items():
    if k.startswith("_"): continue
    same = k in new and abs(new[k]["t"] - o["t"]) < 0.05 and new[k]["verdict"] == o["verdict"]; bad += not same
    print(o["no"], k, "t=%.4f" % o["t"], "重跑 t=%.4f" % new.get(k, {}).get("t", float("nan")), o["verdict"], "一致" if same else "不一致")
print("全部一致" if not bad else "%d 条不一致" % bad)
