# -*- coding: utf-8 -*-
"""
复现本档案的 4 个失败条目（持仓量骤降后做多、月相、周一效应、月初效应）。

  py verify.py              全部（约 20 秒）
  py verify.py OI1 DOW1     只跑指定的条目（用编号 OI1 … TOM1，或档案号 114 … 117）

每条会打印主要的数字、训练段和验证段、和对照（随手进场、随机相位检验）的比较、压力测试、邻近变体、分年度、判定，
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


def p(x, d=2):
    return "—" if bad(x) else ("%+.*f%%" % (d, 100 * x)).replace("-", "−")


def t_(x):
    return "—" if bad(x) else ("%.2f" % x).replace("-", "−")


def show(res):
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s；训练段到 %s；门槛 t ≥ %.1f" % (res["lo"], res["hi"], (Z.pd.Timestamp(res["split"]) - Z.pd.Timedelta(days=1)).date(), specs.HURDLE))
    a = res["all"]
    if res["group"] == "event":
        e = res["edge"]
        out("  %d 笔（每年约 %.0f 笔），胜率 %s，平均赚 %s、亏 %s；每笔不扣成本 %s，成本 %s，扣成本后 %s；按平仓日加总的 t %s" % (
            a["n"], a["n_per_year"], p(a["win"], 0), p(a["avg_win"]), p(a["avg_loss"]), p(a["mean_gross"]), p(a["cost"]), p(a["mean"]), t_(a["t"])))
        out("  随手进场（每笔 20 次）：同样的币和方向，平均 %s；真实的 %s；超出 %s，t %s；训练段 %s，验证段 %s" % (
            p(e["ctrl"]), p(e["actual"]), p(e["mean"]), t_(e["t"]), p(res["edge_train"]["mean"]), p(res["edge_test"]["mean"])))
        out("  训练段每笔 %s（t %s）；验证段 %s（t %s）" % (p(res["train"]["mean"]), t_(res["train"]["t"]), p(res["test"]["mean"]), t_(res["test"]["t"])))
        out("  压力测试（每笔 / t）：" + "；".join("%s %s / %s" % (k, p(v["mean"]), t_(v["t"])) for k, v in res["stress"].items())
            + "；零成本 %s / %s" % (p(res["other"]["零成本"]["mean"]), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（笔数，每笔 / t）：" + "；".join("%s %d 笔 %s / %s" % (k, v["n"], p(v["mean"]), t_(v["t"])) for k, v in res["variants"].items()))
        if "long" in res:
            out("  做多 %d 笔 %s，做空 %d 笔 %s" % (res["long"]["n"], p(res["long"]["mean"]), res["short"]["n"], p(res["short"]["mean"])))
        out("  分年度（笔数，每笔 / 超出随手进场）：" + "  ".join("%s %d %s / %s" % (y, v["n"], p(v["mean"]), p(v["edge"])) for y, v in res["yearly"].items()))
    else:
        out("  择时超额 %s（年化，t %s，对 BTC 的贝塔 %.2f）；训练段 %s（t %s），验证段 %s（t %s）；随机相位检验 p %.4f（%d 次）" % (
            p(a["alpha"], 1), t_(a["t"]), a["beta"], p(res["train"]["alpha"], 1), t_(res["train"]["t"]), p(res["test"]["alpha"], 1), t_(res["test"]["t"]),
            res["shift"]["p"], res["shift"]["n"]))
        out("  满仓 %s 的时间，进出 %d 次；规则 1 → %.2f（夏普 %s，最大回撤 %s）；一直持有 1 → %.2f（夏普 %s，最大回撤 %s）" % (
            p(res["in_market"], 0).lstrip("+"), res["switches"], 1 + res["rule"]["total"], t_(res["rule"]["sharpe"]), p(res["rule"]["mdd"], 0),
            1 + res["hold"]["total"], t_(res["hold"]["sharpe"]), p(res["hold"]["mdd"], 0)))
        out("  持有的日子 BTC 年化 %s，空仓的日子 %s" % (p(res["ret_in"], 1), p(res["ret_out"], 1)))
        out("  压力测试（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"], 1), t_(v["t"])) for k, v in res["stress"].items())
            + "；零成本 %s / %s" % (p(res["other"]["零成本"]["alpha"], 1), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"], 1), t_(v["t"])) for k, v in res["variants"].items()))
        if "by_weekday" in res:
            out("  一周里每一天单独持有（择时超额 / t / 不扣成本）：" + "；".join("%s %s / %s / %s" % (k, p(v["alpha"], 1), t_(v["t"]), p(v["gross"], 1))
                                                               for k, v in res["by_weekday"].items()))
        out("  分年度（规则 / 一直持有）：" + "  ".join("%s %s / %s" % (y, p(v["rule"], 0), p(v["hold"], 0)) for y, v in res["yearly"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    g = res["group"]
    key = {"event": "mean", "timing": "alpha"}[g]
    items = [("主要数字", res["all"][key], exp["all"][key]), ("主要的 t", res["all"]["t"], exp["all"]["t"]),
             ("训练段", res["train"][key], exp["train"][key]), ("验证段", res["test"][key], exp["test"][key]),
             ("训练段 t", res["train"]["t"], exp["train"]["t"]), ("验证段 t", res["test"]["t"], exp["test"]["t"])]
    if g == "timing":
        items += [("随机相位检验 p", res["shift"]["p"], exp["shift"]["p"])]
    else:
        items += [("超出对照", res["edge"][key], exp["edge"][key]), ("超出对照的 t", res["edge"]["t"], exp["edge"]["t"]),
                  ("超出对照 训练段", res["edge_train"][key], exp["edge_train"][key]), ("超出对照 验证段", res["edge_test"][key], exp["edge_test"][key])]
    if g == "event":
        items += [("笔数", res["all"]["n"], exp["all"]["n"])]
    items += [("变体 " + k, res["variants"][k][key], exp["variants"][k][key]) for k in exp["variants"]]
    items += [("压力测试 " + k, res["stress"][k][key], exp["stress"][k][key]) for k in exp["stress"]]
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
    X = specs.daily()
    out("数据：Binance Vision（CC BY-NC-SA 4.0）的 BTCUSDT、ETHUSDT 永续合约持仓量（metrics）、日线和资金费（%d 个合约的文件）；"
        "Coin Metrics 社区数据（CC BY-NC 4.0）的 BTC、ETH 每日价格（到 %s）；新月、满月按 Meeus 的算法自己算（moon.py）" % (len(X.syms), Z.CM_LAST.date()))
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
    out("结果：%d / %d 条和归档数字一致；判定为失败的 %d 条。用时 %.0f 秒" % (
        ok, len(want), sum(1 for x in results.values() if x["verdict"] == "失败"), time.time() - T0))
    os.makedirs(RES, exist_ok=True)
    if update:
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    name = "output.txt" if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == len(want) else 1)


if __name__ == "__main__":
    main()
