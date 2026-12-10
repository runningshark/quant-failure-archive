# -*- coding: utf-8 -*-
"""
复现本档案的 18 个失败条目（第四十三到四十六轮：TradingView 上流行、之前没测过的 14 个方向）。

  py verify.py            全部（约 4 分钟）
  py verify.py H1 M2      只跑指定的条目（用编号 I1 … N1，或档案号 145 … 162）

每条会打印：交易笔数、胜率、每笔的毛 R / 成本 / 净 R、扣成本后组合的 t、和随机进场的比较、训练段和验证段、
压力测试、邻近变体、登记之外的诊断、分年度、判定，然后和 results/expected.json 里归档时的数字逐项核对。
结果同时写到 results/output.txt（全部）或 results/<编号>.txt（单条）。

需要 pandas 和 numpy：  pip install pandas numpy
"""
import json
import math
import os
import sys
import time

T0 = time.time()
import pa_engine as G      # noqa: E402
import specs               # noqa: E402

RES = os.path.join(G.HERE, "results")
LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


def bad(x):
    return x is None or (isinstance(x, float) and not math.isfinite(x))


def r(x, d=3):
    return "—" if bad(x) else ("%+.*f" % (d, x)).replace("-", "−")


def t_(x):
    return "—" if bad(x) else ("%.2f" % x).replace("-", "−")


def pu(x, d=0):
    return "—" if bad(x) else "%.*f%%" % (d, 100 * x)


def show(res):
    a, e = res["all"], res["edge"]
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s；市价单每边 %.2f%%，限价单每边 %.2f%%；训练段到 %s；门槛 t ≥ %.1f" % (
        G.START.date(), G.LAST_DAY.date(), 100 * G.MKT, 100 * G.LMT, (G.SPLIT - G.pd.Timedelta(days=1)).date(), specs.HURDLE))
    out("  %d 笔（每年约 %.0f 笔），胜率 %s，平均赚 %sR、平均亏 %sR；离场：%s" % (
        a["n"], a["n_per_year"], pu(a["win"]), r(a["avg_win"], 2), r(a["avg_loss"], 2), "，".join("%s %s" % ({"stop": "止损", "target": "止盈", "time": "到时", "end": "数据结束"}[k], pu(v)) for k, v in a["exits"].items())))
    out("  每笔：毛 R %s，成本 %sR，资金费 %sR，净 R %s" % (r(a["mean_gross"]), r(a["cost"]), r(a["fund"]), r(a["mean"])))
    out("  扣成本后的组合（每笔风险 1 个单位）：t %s，每年合计 %sR，夏普 %s，最大回撤 %sR" % (t_(a["t"]), r(a["per_year"], 0), t_(a["sharpe"]), r(a["mdd"], 0)))
    for lab, key, ek in (("训练段", "train", "edge_train"), ("验证段", "test", "edge_test")):
        p = res[key]
        out("  %s：%d 笔，每笔净 R %s（t %s）；超出随机进场 %s" % (lab, p["n"], r(p["mean"]), t_(p["t"]), r(res[ek]["mean"])))
    out("  随机进场对照：按规则进场每笔毛 R %s，随机进场 %s，超出 %s（t %s）；%d 笔交易配了对照，平均每笔 %.1f 笔" % (
        r(e["actual"]), r(e["ctrl"]), r(e["mean"]), t_(e["t"]), e["n"], res["ctrl_mean_n"]))
    if "edge_same_bias" in res:
        b = res["edge_same_bias"]
        out("  对照只从 4 小时方向相同的时刻里抽：随机进场 %s，超出 %s（t %s）" % (r(b["ctrl"]), r(b["mean"]), t_(b["t"])))
    out("  压力测试和其他算法（每笔净 R / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["stress"].items()))
    out("  邻近变体（每笔净 R / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["variants"].items()))
    ph = res["posthoc"]
    line = "  登记之外 · 同一根 K 线里先算止盈、随机对照也这样算：按规则进场每笔毛 R %s，随机进场 %s，超出 %s（t %s），按规则扣成本后每笔 %s" % (
        r(ph["opt_actual"]), r(ph["opt_ctrl"]), r(ph["opt_edge"]), t_(ph["opt_t"]), r(ph["opt_net"]))
    if "fill_hits_target" in ph:
        line += "；成交那一根里，开盘价已经越过止盈的 %s，最高（最低）价碰到止盈的 %s，止盈止损都碰到的 %s" % (
            pu(ph["fill_open_beyond_target"], 1), pu(ph["fill_hits_target"], 1), pu(ph["fill_hits_both"], 1))
    out(line)
    out("  做多 %d 笔，每笔净 R %s；做空 %d 笔，%s" % (res["long"]["n"], r(res["long"]["mean"]), res["short"]["n"], r(res["short"]["mean"])))
    out("  分年度（笔数 / 每笔净 R / 超出随机进场）：" + "  ".join("%s %d / %s / %s" % (y, v["n"], r(v["mean"], 2), r(v["edge"], 2)) for y, v in res["yearly"].items()))
    out("  分时段（UTC 进场时间，每 4 小时：笔数 / 超出随机进场）：" + "  ".join("%s 点 %d / %s" % (k, v["n"], r(v["edge"], 2)) for k, v in res["by_hour"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    items = [("笔数", res["all"]["n"], exp["all"]["n"]), ("每笔净 R", res["all"]["mean"], exp["all"]["mean"]), ("组合 t", res["all"]["t"], exp["all"]["t"]),
             ("超出随机进场", res["edge"]["mean"], exp["edge"]["mean"]), ("超出随机进场的 t", res["edge"]["t"], exp["edge"]["t"]),
             ("训练段每笔净 R", res["train"]["mean"], exp["train"]["mean"]), ("验证段每笔净 R", res["test"]["mean"], exp["test"]["mean"]),
             ("训练段 t", res["train"]["t"], exp["train"]["t"]), ("验证段 t", res["test"]["t"], exp["test"]["t"])]
    items += [("变体 " + k, res["variants"][k]["mean"], exp["variants"][k]["mean"]) for k in exp["variants"]]
    items += [("压力测试 " + k, res["stress"][k]["mean"], exp["stress"][k]["mean"]) for k in exp["stress"]]
    wrong = []
    for n, x, y in items:
        if bad(x) or bad(y):
            if bad(x) != bad(y):
                wrong.append(n)
        elif abs(x - y) > 1e-6 * max(1.0, abs(y)):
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
    nbar = sum(S.n for S in specs.SERIES)
    out("数据：Binance Vision（CC BY-NC-SA 4.0）的币安 U 本位永续 1 小时 K 线，%d 个合约、%d 段、%d 根" % (len({S.sym for S in specs.SERIES}), len(specs.SERIES), nbar))
    ok = 0
    results = {}
    for spec in want:
        res, tr = specs.evaluate(spec)
        res = specs.clean(res)
        results[spec["id"]] = res
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = res
            ok += 1 if update else 0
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
