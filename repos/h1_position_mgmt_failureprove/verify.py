# -*- coding: utf-8 -*-
"""
复现本档案的 6 个失败条目（仓位和执行）。

  py verify.py            全部（约 1 分钟）
  py verify.py E1 E4      只跑指定的条目（用编号 E1 … E6，或档案号 72 … 77）

每条会打印主要的数字、训练段和验证段、和打乱 K 线顺序的比较（A 组）或加不加这个做法的比较（B 组）、压力测试、邻近变体、分年度、判定，
然后和 results/expected.json 里归档时的数字逐项核对。结果同时写到 results/output.txt（全部）或 results/<编号>.txt（单条）。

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


def p(x, d=1):
    return "—" if bad(x) else ("%+.*f%%" % (d, 100 * x)).replace("-", "−")


def t_(x):
    return "—" if bad(x) else ("%.2f" % x).replace("-", "−")


def show(res):
    out("=" * 78)
    out("%d · %s  %s（%s 组）" % (res["no"], res["id"], res["name"], res["group"]))
    out("区间 %s → %s；市价每边 %.2f%%，限价每边 %.2f%%；训练段到 %s；门槛 t ≥ %.1f" % (
        G.START.date(), G.LAST_DAY.date(), 100 * G.MKT, 100 * G.LMT, (G.SPLIT - G.pd.Timedelta(days=1)).date(), specs.HURDLE))
    a = res["all"]
    if res["kind"] in ("grid", "dca"):
        e = res["edge"]
        out("  每天的组合收益：年化 %s，t %s，夏普 %s，累计最大回撤 %s（资金 = 1）" % (p(a["annual"]), t_(a["t"]), t_(a["sharpe"]), p(a["mdd"])))
        out("  打乱 K 线顺序（%d 次）：年化 %s；超出打乱 年化 %s，t %s" % (len(res["shuffles"]), p(res["ctrl"]["annual"]), p(e["annual"]), t_(e["t"])))
        out("  训练段 年化 %s（t %s）；验证段 %s（t %s）；超出打乱 训练段 %s，验证段 %s" % (
            p(res["train"]["annual"]), t_(res["train"]["t"]), p(res["test"]["annual"]), t_(res["test"]["t"]), p(res["edge_train"]["annual"]), p(res["edge_test"]["annual"])))
        out("  压力测试（年化 / t）：" + "；".join("%s %s / %s" % (k, p(v["annual"]), t_(v["t"])) for k, v in res["stress"].items()))
        out("  其他（年化 / t）：" + "；".join("%s %s / %s" % (k, p(v["annual"]), t_(v["t"])) for k, v in res["other"].items()))
        out("  邻近变体（年化 / t）：" + "；".join("%s %s / %s" % (k, p(v["annual"]), t_(v["t"])) for k, v in res["variants"].items()))
        out("  分年度（年化 / 超出打乱）：" + "  ".join("%s %s / %s" % (y, p(v["annual"], 0), p(res["yearly_edge"][y]["annual"], 0)) for y, v in res["yearly"].items()))
        ph = res["posthoc"]
        line = "  %d 个机器人（币 × 季度）：赚钱的 %s，中位数 %s，最差 %s，最好 %s" % (ph["quarters"], p(ph["q_pos"], 0), p(ph["q_median"]), p(ph["q_worst"], 0), p(ph["q_best"], 0))
        if res["kind"] == "grid":
            line += "；每个季度成交 %.0f 次，%s 的时间价格在区间外" % (ph["fills_per_q"], p(ph["outside"], 0))
        else:
            line += "；%d 轮，止盈的 %s；%s 的机器人到季度末还被套着（其中亏着的 %s）" % (ph["cycles"], p(ph["cycles_tp"]), p(ph["ended_open"], 0), p(ph["ended_open_loss"], 0))
        out(line)
    elif res["group"] == "A":
        e = res["edge"]
        out("  %d 笔，胜率 %s，平均赚 %sR、亏 %sR；每笔毛 R %s，成本 %sR，净 R %s；组合 t %s，每年 %sR，最大回撤 %sR" % (
            a["n"], p(a["win"], 0), r(a["avg_win"], 2), r(a["avg_loss"], 2), r(a["mean_gross"]), r(a["cost"]), r(a["mean"]), t_(a["t"]), r(a["per_year"], 0), r(a["mdd"], 0)))
        out("  打乱 K 线顺序（%d 次）：同一批进场的毛 R %s；超出打乱 %s，t %s；训练段 %s，验证段 %s" % (
            len(res["shuffles"]), r(e["ctrl"]), r(e["mean"]), t_(e["t"]), r(res["edge_train"]["mean"]), r(res["edge_test"]["mean"])))
        out("  训练段每笔净 R %s（t %s）；验证段 %s（t %s）；持有中位数 %.0f 根" % (r(res["train"]["mean"]), t_(res["train"]["t"]), r(res["test"]["mean"]), t_(res["test"]["t"]), res["hold"]["median"]))
        out("  压力测试（每笔净 R / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["stress"].items()) + "；零成本 %s / %s" % (r(res["other"]["零成本"]["mean"]), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（每笔净 R / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["variants"].items()))
        out("  做多 %s，做空 %s；分年度（每笔净 R / 超出打乱）：%s" % (r(res["long"]["mean"]), r(res["short"]["mean"]), "  ".join("%s %s / %s" % (y, r(v["mean"], 2), r(v["edge"], 2)) for y, v in res["yearly"].items())))
    else:
        out("  %d 笔随机进场；改进（加上 − 不加，每笔净 R）%s，t %s；不扣成本的改进 %s（t %s）" % (a["n"], r(a["mean"]), t_(a["t"]), r(res["gross_improve"]["mean"]), t_(res["gross_improve"]["t"])))
        out("  加上这个做法：每笔净 R %s，胜率 %s；不加：%s，胜率 %s" % (r(res["rule"]["mean"]), p(res["rule"]["win"], 0), r(res["base"]["mean"]), p(res["base"]["win"], 0)))
        out("  训练段改进 %s（t %s）；验证段 %s（t %s）" % (r(res["train"]["mean"]), t_(res["train"]["t"]), r(res["test"]["mean"]), t_(res["test"]["t"])))
        out("  压力测试（改进 / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["stress"].items()) + "；零成本 %s / %s" % (r(res["other"]["零成本"]["mean"]), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（改进 / t）：" + "；".join("%s %s / %s" % (k, r(v["mean"]), t_(v["t"])) for k, v in res["variants"].items()))
        out("  做多 %s，做空 %s；分年度的改进：%s" % (r(res["long"]["mean"]), r(res["short"]["mean"]), "  ".join("%s %s" % (y, r(v["mean"])) for y, v in res["yearly"].items())))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    key = "annual" if res["kind"] in ("grid", "dca") else "mean"
    items = [("主要数字", res["all"][key], exp["all"][key]), ("主要的 t", res["all"]["t"], exp["all"]["t"]),
             ("训练段", res["train"][key], exp["train"][key]), ("验证段", res["test"][key], exp["test"][key]),
             ("训练段 t", res["train"]["t"], exp["train"]["t"]), ("验证段 t", res["test"]["t"], exp["test"]["t"])]
    if res["group"] == "A":
        items += [("超出打乱", res["edge"][key], exp["edge"][key]), ("超出打乱的 t", res["edge"]["t"], exp["edge"]["t"])]
    items += [("变体 " + k, res["variants"][k][key], exp["variants"][k][key]) for k in exp["variants"]]
    items += [("压力测试 " + k, res["stress"][k][key], exp["stress"][k][key]) for k in exp["stress"]]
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
        res, det = specs.evaluate(spec)
        res = specs.clean(res)
        results[spec["id"]] = res
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = res
            ok += 1 if update else 0
            if update:
                det.to_csv(os.path.join(RES, "detail_%s.csv.gz" % spec["id"]), index=False, float_format="%.8g")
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
