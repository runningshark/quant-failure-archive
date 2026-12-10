# -*- coding: utf-8 -*-
"""跑第五十轮的全部候选，结果写到 results/。用法：py run_all50.py [G1 C1 ...]"""
import json
import os
import sys
import time

import pandas as pd

import specs50 as X

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)
want = [a.upper() for a in sys.argv[1:]] or [s["id"] for s in X.SPECS]
f = lambda v, d=3: "  n/a" if v is None or v != v else ("%+.*f" % (d, v))
fn = os.path.join(OUT, "results_%s.json" % (os.environ.get("PART", "all")))
allres = json.load(open(fn, encoding="utf-8")) if os.path.exists(fn) else {}
t0 = time.time()
for sid in want:
    spec = X.BY_ID[sid]
    r, tr = X.evaluate(spec)
    allres[sid] = X.clean(r)
    tr.to_csv(os.path.join(OUT, "trades_%s.csv.gz" % sid), index=False, float_format="%.8g")
    a, e = r["all"], r["edge"]
    print("%s %-14s %s | %d 笔（每年 %.0f）胜率 %.0f%% | 每笔净 R %s（毛 %s，成本 %.3f，资金费 %.3f）t %.2f，一年 %+.0f R，回撤 %.0f R | "
          "超出随机 %s t %.2f（真实 %s，对照 %s）| 训练 %s(t %.2f) 验证 %s(t %.2f) | 超出随机 训练 %s 验证 %s" % (
              sid, spec["name"], r["verdict"], a["n"], a["n_per_year"], 100 * a["win"], f(a["mean"]), f(a["mean_gross"]), a["cost"], a["fund"], a["t"],
              a["per_year"], a["mdd"], f(e["mean"]), e["t"], f(e["actual"]), f(e["ctrl"]), f(r["train"]["mean"]), r["train"]["t"],
              f(r["test"]["mean"]), r["test"]["t"], f(r["edge_train"]["mean"]), f(r["edge_test"]["mean"])), flush=True)
    print("   压力: " + " ".join("%s %s(%.2f)" % (k, f(v["mean"]), v["t"]) for k, v in r["stress"].items()))
    print("   变体: " + " ".join("%s %s(%.2f)" % (k, f(v["mean"]), v["t"]) for k, v in r["variants"].items()))
    if "edge_same_bias" in r:
        print("   对照只抽同方向的时刻：超出 %s t %.2f" % (f(r["edge_same_bias"]["mean"]), r["edge_same_bias"]["t"]))
    print("   多 %s(%d 笔) 空 %s(%d 笔) | 离场 %s | 对照缺 %d 笔，平均每笔 %.1f 笔对照" % (
        f(r["long"]["mean"]), r["long"]["n"], f(r["short"]["mean"]), r["short"]["n"], {k: round(v, 2) for k, v in a["exits"].items()}, r["ctrl_missing"], r["ctrl_mean_n"]))
    print("   分年（每笔净 R / 超出随机）: " + " ".join("%s %s/%s" % (y, f(v["mean"], 2), f(v["edge"], 2)) for y, v in r["yearly"].items()))
    ph = r["posthoc"]
    print("   登记之外·同一根 K 线里先算止盈：真实毛 R %s，对照 %s，超出 %s(t %.2f)，真实净 R %s%s" % (
        f(ph["opt_actual"]), f(ph["opt_ctrl"]), f(ph["opt_edge"]), ph["opt_t"], f(ph["opt_net"]),
        ("；成交那一根开盘已越过止盈 %.1f%%，碰到止盈 %.1f%%，止盈止损都碰到 %.1f%%" % (100 * ph["fill_open_beyond_target"], 100 * ph["fill_hits_target"], 100 * ph["fill_hits_both"])) if "fill_hits_target" in ph else ""))
    print("   分时段（UTC 进场时间，每 4 小时：笔数 / 超出随机）: " + " ".join("%s点 %d/%s" % (k, v["n"], f(v["edge"], 2)) for k, v in r["by_hour"].items()))
    print("   判定项 %s" % {k: bool(v) for k, v in r["checks"].items()}, flush=True)
json.dump(allres, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("用时 %.0f 秒" % (time.time() - t0))
