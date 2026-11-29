# -*- coding: utf-8 -*-
"""跑第五十七、五十八轮的 6 个候选，结果写到 results/。用法：py run_all57.py [W1 V2 ...]"""
import json, os, sys, time
import specs57 as X
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); os.makedirs(OUT, exist_ok=True)
want = [a.upper() for a in sys.argv[1:]] or [s["id"] for s in X.SPECS]
pc = lambda v, d=1: "  n/a" if v is None or v != v else ("%+.*f%%" % (d, 100 * v))
tt = lambda v: " n/a" if v is None or v != v else "%.2f" % v
fn = os.path.join(OUT, "results57.json")
allres = json.load(open(fn, encoding="utf-8")) if os.path.exists(fn) else {}
t0 = time.time()
for sid in want:
    spec = X.BY_ID[sid]; r, det = X.evaluate(spec); allres[sid] = X.clean(r)
    det.to_csv(os.path.join(OUT, "detail_%s.csv.gz" % sid), index=False, float_format="%.10g")
    a = r["all"]
    print("%d %s %s %s | %s 到 %s | 择时超额 %s（t %s，贝塔 %.2f）| 训练 %s(t %s) 验证 %s(t %s) | 平移检验 p %.4f（%d 种）| 满仓 %.0f%%，进出 %d 次 | 规则 1→%.2f 夏普 %.2f 回撤 %s | 一直持有 1→%.2f 夏普 %.2f 回撤 %s | 持有时年化 %s，空仓时 %s" % (
        spec["no"], sid, spec["name"], r["verdict"], r["lo"], r["hi"], pc(a["alpha"]), tt(a["t"]), a["beta"], pc(r["train"]["alpha"]), tt(r["train"]["t"]), pc(r["test"]["alpha"]), tt(r["test"]["t"]), r["shift"]["p"], r["shift"]["n"],
        100 * r["in_market"], r["switches"], 1 + r["rule"]["total"], r["rule"]["sharpe"], pc(r["rule"]["mdd"], 0), 1 + r["hold"]["total"], r["hold"]["sharpe"], pc(r["hold"]["mdd"], 0), pc(r["ret_in"]), pc(r["ret_out"])), flush=True)
    print("   压力: " + " ".join("%s %s(%s)" % (k, pc(v["alpha"]), tt(v["t"])) for k, v in r["stress"].items()) + " | 零成本 %s(%s)" % (pc(r["other"]["零成本"]["alpha"]), tt(r["other"]["零成本"]["t"])))
    print("   变体（超额/t/满仓/进出）: " + " ".join("%s %s(%s, %.0f%%, %d)" % (k, pc(v["alpha"]), tt(v["t"]), 100 * v["in_market"], v["switches"]) for k, v in r["variants"].items()))
    print("   训练段 规则 1→%.2f（回撤 %s）/ 持有 1→%.2f（%s）；验证段 规则 1→%.2f（%s）/ 持有 1→%.2f（%s）" % (1 + r["rule_train"]["total"], pc(r["rule_train"]["mdd"], 0), 1 + r["hold_train"]["total"], pc(r["hold_train"]["mdd"], 0), 1 + r["rule_test"]["total"], pc(r["rule_test"]["mdd"], 0), 1 + r["hold_test"]["total"], pc(r["hold_test"]["mdd"], 0)))
    if len(r["trades"]) <= 12:
        print("   进出: " + " ".join("%s %s %.0f" % (x["day"], "买" if x["to"] else "卖", x["price"]) for x in r["trades"]))
    print("   分年（规则 / 持有 / 满仓）: " + " ".join("%s %s/%s/%.0f%%" % (y, pc(v["rule"], 0), pc(v["hold"], 0), 100 * v["in_market"]) for y, v in r["yearly"].items()))
    print("   判定项 %s" % {k: bool(v) for k, v in r["checks"].items()}, flush=True)
json.dump(allres, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("用时 %.0f 秒" % (time.time() - t0))
