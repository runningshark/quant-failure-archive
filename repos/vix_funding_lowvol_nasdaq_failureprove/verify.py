# -*- coding: utf-8 -*-
"""复现第 291、293–295、297–303 条：py verify.py（第八十、八十四轮会先从 FRED 下载数据；第八十三轮要跑几分钟）"""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); e = json.load(open(os.path.join(H, "expected.json"))); bad = 0
NEED = {80: ("dl80.py", "VIXCLS.csv"), 84: ("dl84.py", "NASDAQCOM.csv")}
for rd in (80, 81, 82, 83, 84):
    d = os.path.join(H, "r%d" % rd)
    if rd in NEED and not os.path.exists(os.path.join(d, "data", NEED[rd][1])): subprocess.run([sys.executable, NEED[rd][0]], cwd=d, check=True)
    subprocess.run([sys.executable, "r%d.py" % rd], cwd=d, check=True, stdout=subprocess.DEVNULL); o = json.load(open(os.path.join(d, "results", "results%d.json" % rd), encoding="utf-8"))
    for k, x in e.items():
        if x["round"] != rd: continue
        ok = abs(o[k]["alpha"] - x["alpha"]) < (1e-9 if rd not in NEED else 0.01); bad += not ok
        print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.2f%%/年（t %.2f）" % (x["no"], k, 100 * o[k]["alpha"], o[k]["t"]))
print("全部一致" if not bad else "有不一致的（第八十、八十四轮的 FRED 数据会更新，结尾几天不同属于正常）")
