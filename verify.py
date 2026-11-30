# -*- coding: utf-8 -*-
"""复现第 308、311–320、322–325、327、330–333、336–338 条：py verify.py [轮次 ...]
美股的几轮会先下载数据（Ken French、AQR、美联储、CBOE、FRED、财政部），这些数据会更新，最后几天不同属于正常，所以按 2% 的相对误差比；
用随仓库附带的 Coin Metrics 数据的几轮（第八十七、八十八轮）逐位比。第八十八轮的 ARIMA 要半小时左右。"""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); e = json.load(open(os.path.join(H, "expected.json"))); bad = 0
NEED = {86: ("dl86.py", "umd_daily.csv"), 89: ("dl89.py", "ff_daily.csv"), 90: ("dl90.py", "DGS10.csv"), 91: ("dl91.py", "ff_daily.csv")}
rounds = [int(x) for x in sys.argv[1:]] or [86, 87, 88, 89, 90, 91]
for rd in rounds:
    d = os.path.join(H, "r%d" % rd)
    if rd in NEED and not os.path.exists(os.path.join(d, "data", NEED[rd][1])): subprocess.run([sys.executable, NEED[rd][0]], cwd=d, check=True)
    subprocess.run([sys.executable, "-W", "ignore", "r%d.py" % rd], cwd=d, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); o = json.load(open(os.path.join(d, "results", "results%d.json" % rd), encoding="utf-8"))
    for k, x in e.items():
        if x["round"] != rd: continue
        v = o[k].get("alpha", o[k].get("mean")); ok = abs(v - x["value"]) <= (1e-9 if rd in (87, 88) else 0.02 * abs(x["value"]) + 1e-4); bad += not ok
        print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.2f%%/年（t %.2f）" % (x["no"], k, 100 * v, o[k]["t"]))
print("全部一致" if not bad else "有不一致的")
