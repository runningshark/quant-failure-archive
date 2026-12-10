# -*- coding: utf-8 -*-
"""复现第 259–263、266–268 条：py verify.py（约 1 分钟）。"""
import json, os
import r70 as R
e = json.load(open(os.path.join(R.HERE, "results", "expected.json"))); bad = 0; t = R.session_table()
got = {"HD1": R.run_hd()[0], "HD2": R.run_hd(5)[0], "MT1": R.run_mt()[0], "HM1": R.run_hm("mean")[0], "HM2": R.run_hm("var")[0]}
for sp in R.SE: got[sp["id"]] = R.run_se(sp, t)[0]
for k, x in e.items():
    o = got[k]; v = o.get("mean", o.get("alpha")); ok = o["n"] == x["n"] and abs(v - x["value"]) < 1e-9 and abs(o["t"] - x["t"]) < 1e-6; bad += not ok
    print(("一致" if ok else "不一致") + " 第 %d 条 %s：%s %+.4f%%（t %.2f），%s" % (x["no"], k, "每笔净收益" if "mean" in o else "择时超额（年化）", 100 * v, o["t"], o["verdict"]))
print("全部一致" if not bad else "有不一致的")
