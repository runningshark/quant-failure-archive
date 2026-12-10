# -*- coding: utf-8 -*-
"""
复现本档案的 12 个失败条目（订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率）。

  py verify.py            全部（约 3 分钟）
  py verify.py OF1 M3     只跑指定的条目（用编号 OF1 … D1，或档案号 84 … 95）

每条会打印主要的数字、训练段和验证段、和对照（随手进场、随手选币、平移检验）的比较、压力测试、邻近变体、分年度、判定，
然后和 results/expected.json 里归档时的数字逐项核对。结果同时写到 results/output.txt（全部）或 results/<编号>.txt（单条）。

S1（恐惧贪婪指数）要用 alternative.me 的数据，它的条款没有说可以转载，所以仓库里不放。要复现 S1，先运行
  py download_data.py fng     （下载到 data/raw/alternative_me/）
  py build_data.py fng        （合成 data/fng_daily.csv）
没有这个文件时，S1 会跳过并说明。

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
    elif res["group"] == "port":
        e = res["edge"]
        out("  每天的组合收益（总仓位 1，%d 周）：年化 %s，t %s，夏普 %s，累计最大回撤 %s（按天相加）；不扣手续费 %s；平均每次调仓换手 %.2f" % (
            res["weeks"], p(a["annual"], 1), t_(a["t"]), t_(a["sharpe"]), p(a["mdd"], 1), p(res["gross"]["annual"], 1), res["info"]["turnover"]))
        out("  随手选币（20 个随机组合）：年化 %s；超出 %s，t %s；不扣手续费的超出 %s，t %s；训练段 %s，验证段 %s" % (
            p(res["ctrl"]["annual"], 1), p(e["annual"], 1), t_(e["t"]), p(res["edge_gross"]["annual"], 1), t_(res["edge_gross"]["t"]),
            p(res["edge_train"]["annual"], 1), p(res["edge_test"]["annual"], 1)))
        out("  训练段 年化 %s（t %s）；验证段 %s（t %s）" % (p(res["train"]["annual"], 1), t_(res["train"]["t"]), p(res["test"]["annual"], 1), t_(res["test"]["t"])))
        out("  压力测试（年化 / t）：" + "；".join("%s %s / %s" % (k, p(v["annual"], 1), t_(v["t"])) for k, v in res["stress"].items())
            + "；零成本 %s / %s" % (p(res["other"]["零成本"]["annual"], 1), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（年化 / t）：" + "；".join("%s %s / %s" % (k, p(v["annual"], 1), t_(v["t"])) for k, v in res["variants"].items()))
        out("  分年度（年化 / 超出随手选币）：" + "  ".join("%s %s / %s" % (y, p(v["annual"], 0), p(v["edge"], 0)) for y, v in res["yearly"].items()))
    else:
        out("  择时超额 %s（年化，t %s，对 BTC 的贝塔 %.2f）；训练段 %s（t %s），验证段 %s（t %s）；平移检验 p %.4f（%d 种平移）" % (
            p(a["alpha"], 1), t_(a["t"]), a["beta"], p(res["train"]["alpha"], 1), t_(res["train"]["t"]), p(res["test"]["alpha"], 1), t_(res["test"]["t"]),
            res["shift"]["p"], res["shift"]["n"]))
        out("  满仓 %s 的时间，进出 %d 次；规则 1 → %.2f（夏普 %s，最大回撤 %s）；一直持有 1 → %.2f（夏普 %s，最大回撤 %s）" % (
            p(res["in_market"], 0).lstrip("+"), res["switches"], 1 + res["rule"]["total"], t_(res["rule"]["sharpe"]), p(res["rule"]["mdd"], 0),
            1 + res["hold"]["total"], t_(res["hold"]["sharpe"]), p(res["hold"]["mdd"], 0)))
        out("  持有的日子 BTC 年化 %s，空仓的日子 %s" % (p(res["ret_in"], 1), p(res["ret_out"], 1)))
        out("  压力测试（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"], 1), t_(v["t"])) for k, v in res["stress"].items())
            + "；零成本 %s / %s" % (p(res["other"]["零成本"]["alpha"], 1), t_(res["other"]["零成本"]["t"])))
        out("  邻近变体（择时超额 / t）：" + "；".join("%s %s / %s" % (k, p(v["alpha"], 1), t_(v["t"])) for k, v in res["variants"].items()))
        out("  分年度（规则 / 一直持有）：" + "  ".join("%s %s / %s" % (y, p(v["rule"], 0), p(v["hold"], 0)) for y, v in res["yearly"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    g = res["group"]
    key = {"event": "mean", "port": "annual", "timing": "alpha"}[g]
    items = [("主要数字", res["all"][key], exp["all"][key]), ("主要的 t", res["all"]["t"], exp["all"]["t"]),
             ("训练段", res["train"][key], exp["train"][key]), ("验证段", res["test"][key], exp["test"][key]),
             ("训练段 t", res["train"]["t"], exp["train"]["t"]), ("验证段 t", res["test"]["t"], exp["test"]["t"])]
    if g == "timing":
        items += [("平移检验 p", res["shift"]["p"], exp["shift"]["p"])]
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
    B = specs.spot()
    out("数据：Binance Vision（CC BY-NC-SA 4.0）的 %d 个 U 本位永续合约日线（%s 到 %s）、BTC 现货日线和 1 小时 K 线、BVOL；美国财政部的实际收益率；"
        "美联储理事会的美元指数和 FOMC 日期；Coin Metrics 社区数据（CC BY-NC 4.0）的市值；恐惧贪婪指数（alternative.me，%s）" % (
            len(X.syms), X.days[0].date(), X.days[-1].date(), "已下载" if Z.has_fng(B) else "没有下载，S1 跳过"))
    ok, skipped = 0, 0
    results = {}
    for spec in want:
        if spec["id"] == "S1" and not Z.has_fng(B):
            out("=" * 78)
            out("%d · S1  %s：跳过。没有 data/fng_daily.csv（恐惧贪婪指数不随仓库公开）；先运行 py download_data.py fng，再运行 py build_data.py fng" % (spec["no"], spec["name"]))
            skipped += 1
            continue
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
            if spec["id"] == "S1":
                out("  （S1 用的是你刚下载的恐惧贪婪指数；alternative.me 如果改过历史值，结果会和归档时不同）")
        else:
            out("  核对：和归档数字一致")
            ok += 1
    out("=" * 78)
    out("结果：%d / %d 条和归档数字一致%s；判定为失败的 %d 条。用时 %.0f 秒" % (
        ok, len(want) - skipped, ("（S1 没有数据，跳过）" if skipped else ""), sum(1 for x in results.values() if x["verdict"] == "失败"), time.time() - T0))
    os.makedirs(RES, exist_ok=True)
    if update:
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    name = "output.txt" if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == len(want) - skipped else 1)


if __name__ == "__main__":
    main()
