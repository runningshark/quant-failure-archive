# -*- coding: utf-8 -*-
"""
复现本档案的 3 个失败条目（梅耶倍数、两年均线乘数、五月卖出）。

  py verify.py            全部（约 20 秒）
  py verify.py P1 98      只跑指定的条目（用编号 P1、P3、S1，或档案号 96、97、98）

每条会打印择时超额、训练段和验证段、平移检验、压力测试、邻近变体、进出的日期和价格、分年度、判定，
然后和 results/expected.json 里归档时的数字逐项核对。结果同时写到 results/output.txt（全部）或 results/<编号>.txt（单条）。

需要 pandas 和 numpy：  pip install pandas numpy
"""
import json
import math
import os
import sys
import time

T0 = time.time()
import sim as Z            # noqa: E402
import specs               # noqa: E402

RES = os.path.join(Z.HERE, "results")
LINES = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def bad(x):
    return x is None or (isinstance(x, float) and not math.isfinite(x))


def p(x, d=1):
    return "—" if bad(x) else ("%+.*f%%" % (d, 100 * x)).replace("-", "−")


def t_(x):
    return "—" if bad(x) else ("%.2f" % x).replace("-", "−")


def show(res):
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s；训练段到 2019-12-31；每次进出 0.10%%；门槛 t ≥ %.1f" % (res["lo"], res["hi"], specs.HURDLE))
    a = res["all"]
    out("  择时超额 %s（年化，t %s，对 BTC 的贝塔 %.2f）；训练段 %s（t %s），验证段 %s（t %s）；平移检验 p %.4f（%d 种平移）" % (
        p(a["alpha"]), t_(a["t"]), a["beta"], p(res["train"]["alpha"]), t_(res["train"]["t"]), p(res["test"]["alpha"]), t_(res["test"]["t"]),
        res["shift"]["p"], res["shift"]["n"]))
    out("  满仓 %s 的时间，进出 %d 次；规则 1 → %.1f（夏普 %s，最大回撤 %s）；一直持有 1 → %.1f（夏普 %s，最大回撤 %s）" % (
        p(res["in_market"], 0).lstrip("+"), res["switches"], 1 + res["rule"]["total"], t_(res["rule"]["sharpe"]), p(res["rule"]["mdd"], 0),
        1 + res["hold"]["total"], t_(res["hold"]["sharpe"]), p(res["hold"]["mdd"], 0)))
    out("  持有的日子 BTC 年化 %s，空仓的日子 %s" % (p(res["ret_in"]), p(res["ret_out"])))
    out("  压力测试（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"]), t_(v["t"])) for k, v in res["stress"].items())
        + "；零成本 %s / %s" % (p(res["other"]["零成本"]["alpha"]), t_(res["other"]["零成本"]["t"])))
    out("  邻近变体（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"]), t_(v["t"])) for k, v in res["variants"].items()))
    if res["trades"]:
        out("  进出：" + "；".join("%s %s %.0f" % (x["day"], "买" if x["to"] else "卖", x["price"]) for x in res["trades"]))
    out("  分年度（规则 / 一直持有）：" + "  ".join("%s %s / %s" % (y, p(v["rule"], 0), p(v["hold"], 0)) for y, v in res["yearly"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    items = [("择时超额", res["all"]["alpha"], exp["all"]["alpha"]), ("t", res["all"]["t"], exp["all"]["t"]),
             ("训练段", res["train"]["alpha"], exp["train"]["alpha"]), ("验证段", res["test"]["alpha"], exp["test"]["alpha"]),
             ("训练段 t", res["train"]["t"], exp["train"]["t"]), ("验证段 t", res["test"]["t"], exp["test"]["t"]),
             ("平移检验 p", res["shift"]["p"], exp["shift"]["p"])]
    items += [("变体 " + k, res["variants"][k]["alpha"], exp["variants"][k]["alpha"]) for k in exp["variants"]]
    items += [("压力测试 " + k, res["stress"][k]["alpha"], exp["stress"][k]["alpha"]) for k in exp["stress"]]
    wrong = []
    for n, x, y in items:
        if bad(x) or bad(y):
            if bad(x) != bad(y):
                wrong.append(n)
        elif abs(x - y) > 1e-9 * max(1.0, abs(y)):
            wrong.append(n)
    if res["verdict"] != exp["verdict"]:
        wrong.append("判定")
    return wrong


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    update = "--update" in sys.argv
    want = []
    for a in args:
        hit = [s for s in specs.SPECS if a.upper() == s["id"] or a == str(s["no"])]
        if not hit:
            print("不认识的条目：%s。可用的：%s" % (a, "、".join("%s(%d)" % (s["id"], s["no"]) for s in specs.SPECS)))
            sys.exit(2)
        want += hit
    want = want or specs.SPECS
    efn = os.path.join(RES, "expected.json")
    expected = json.load(open(efn, encoding="utf-8")) if os.path.exists(efn) else {}
    B = specs.btc()
    out("数据：Coin Metrics 社区数据（CC BY-NC 4.0）的 BTC 每日参考价格，%s 到 %s" % (B.days[0].date(), B.days[-1].date()))
    ok = 0
    results = {}
    for spec in want:
        res, det = specs.evaluate(spec)
        res = specs.clean(res)
        results[spec["id"]] = res
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = res
            ok += 1 if update else 0
            if update:
                det.to_csv(os.path.join(RES, "detail_%s.csv.gz" % spec["id"]), index=False, float_format="%.10g")
            continue
        w = compare(res, expected[spec["id"]])
        if w:
            out("  核对：和归档数字不一致 → %s" % "、".join(w))
        else:
            out("  核对：和归档数字一致")
            ok += 1
    out("=" * 78)
    out("结果：%d / %d 条和归档数字一致；判定为失败的 %d 条。用时 %.0f 秒" % (ok, len(want), sum(1 for x in results.values() if x["verdict"] == "失败"), time.time() - T0))
    os.makedirs(RES, exist_ok=True)
    if update:
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    name = "output.txt" if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == len(want) else 1)


if __name__ == "__main__":
    main()
