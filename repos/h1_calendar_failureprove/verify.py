# -*- coding: utf-8 -*-
"""
复现本档案的 3 个失败条目（日历和时段类）。

  py verify.py            全部
  py verify.py G1 T1      只跑指定的条目（用编号 G1、F1、T1，或档案号 38 … 40）

每条会打印：全区间 / 训练段 / 验证段的数字、对 BTC 回归后的超额、每笔交易的统计、压力测试、邻近变体、对照、分年度、判定，
然后和 results/expected.json 里归档时的数字逐项核对。
结果同时写到 results/output.txt（全部）或 results/<编号>.txt（单条）。

需要 pandas 和 numpy：  pip install pandas numpy
"""
import json
import math
import os
import sys
import time

T0 = time.time()
import engine as G         # noqa: E402
import specs               # noqa: E402

RES = os.path.join(G.HERE, "results")
LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


def pc(x, d=1):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else "%+.*f%%" % (d, 100 * x)


def nm(x, d=2):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else "%.*f" % (d, x)


def show(res):
    a, tr, te, q, d = res["stats"]["all"], res["stats"]["train"], res["stats"]["test"], res["trades"], res["describe"]
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s（%.1f 年），每次开仓、平仓各付 %.2f%%，分界 %s，门槛 t ≥ %.1f" % (res["start"], res["end"], a["years"], 100 * G.COST, specs.SPLIT.date(), specs.HURDLE))
    for lab, p in (("全区间", a), ("训练段", tr), ("验证段", te)):
        out("  %s  年化 %7s  波动 %6s  夏普 %5s  t %5s  最大回撤 %7s  | 对 BTC 回归后的超额 %7s  超额 t %5s" % (
            lab, pc(p.get("ret")), pc(p.get("vol")).lstrip("+"), nm(p.get("sharpe")), nm(p.get("t")), pc(p.get("mdd")), pc(p.get("alpha")), nm(p.get("t_alpha"))))
    out("  累计：全区间 %s，验证段 %s（验证段最大回撤 %s）；有仓位的日子占 %.0f%%" % (pc(res["total"]), pc(res["test_total"]), pc(res["test_mdd"]), 100 * res["days_in_market"]))
    out("  交易 %d 笔：赚钱的占 %.0f%%，平均每笔 %s，中位数 %s，平均赚 %s，平均亏 %s，最差一笔 %s，最好一笔 %s" % (
        q["n"], 100 * q["win"], pc(q["mean"], 2), pc(q["median"], 2), pc(q["avg_win"], 2), pc(q["avg_loss"], 2), pc(q["worst"]), pc(q["best"])))
    out("  压力测试和另外报告的成本档（年化 / t）：" + "；".join("%s %s / %s" % (k, pc(v["ret"]), nm(v["t"])) for k, v in res["stress"].items()))
    out("  邻近变体（年化 / t / 笔数）：" + "；".join("%s %s / %s / %d" % (k, pc(v["ret"]), nm(v["t"]), v["n"]) for k, v in res["variants"].items()))
    z = d["zero_cost"]
    out("  零成本：年化 %s，t %s（训练段 t %s，验证段 t %s），平均每笔 %s" % (pc(z["ret"]), nm(z["t"]), nm(z["t_train"]), nm(z["t_test"]), pc(z["per_trade"], 3)))
    if res["id"] == "G1":
        out("  缺口：%d 个周末，缺口绝对值的中位数 %s，不小于 1%% 的占 %.0f%%（向上 %d 个，向下 %d 个）" % (d["weekends"], pc(d["gap_median"], 2).lstrip("+"), 100 * d["share_ge_th"], d["up"], d["down"]))
        out("  回补：一周内回补的占 %.0f%%（24 小时内 %.0f%%），回补用时的中位数 %.0f 小时；回补的平均赚 %s，没回补的 %d 笔平均亏 %s" % (
            100 * d["fill_rate"], 100 * d["fill_24h"], d["fill_hours_median"], pc(d["mean_filled"]), d["n_unfilled"], pc(d["mean_unfilled"])))
        out("  按方向：向上的缺口（做空）平均 %s、赚钱的占 %.0f%%；向下的缺口（做多）平均 %s、赚钱的占 %.0f%%" % (pc(d["up_mean"]), 100 * d["up_win"], pc(d["down_mean"]), 100 * d["down_win"]))
        out("  最差的几笔（周日、缺口、净收益）：" + "；".join("%s %s %s" % (w["day"], pc(w["gap"]), pc(w["net"])) for w in d["worst"]))
        out("  对照：把周五换成别的日子（笔数 / 回补比例 / 年化 / t）：" + "；".join("%s %d / %.0f%% / %s / %s" % (k, v["n"], 100 * v["fill_rate"], pc(v["ret"]), nm(v["t"])) for k, v in d["other_days"].items()))
    elif res["id"] == "F1":
        out("  不扣成本：%d 次里上涨的占 %.0f%%，平均 %s，中位数 %s" % (d["raw"]["n"], 100 * d["raw"]["up"], pc(d["raw"]["mean"], 2), pc(d["raw"]["median"], 2)))
        out("  对照：不是议息的同一时段（次数 / 平均每次 / 赚钱的占比 / t）：" + "；".join("%s %d / %s / %.0f%% / %s" % (k, v["n"], pc(v["mean"], 2), 100 * v["win"], nm(v["t"])) for k, v in d["other_weeks"].items()))
    else:
        out("  对照：零成本下各个两小时时段（年化 / t），21-23 按 t 排第 %d（共 %d 个）：" % (d["rank_of_21_23"], d["n_windows"]))
        ks = list(d["two_hour"])
        for i in range(0, len(ks), 6):
            out("    " + "  ".join("%s %s / %s" % (k, pc(d["two_hour"][k]["ret"]), nm(d["two_hour"][k]["t"])) for k in ks[i:i + 6]))
        out("  挂单费率（单边 0.02%%）：年化 %s，t %s；ETH 零成本：年化 %s，t %s" % (pc(d["maker"]["ret"]), nm(d["maker"]["t"]), pc(d["eth_zero"]["ret"]), nm(d["eth_zero"]["t"])))
    out("  分年度：" + "  ".join("%s %s" % (y, pc(v["ret"])) for y, v in res["yearly"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    tol = 0.002
    a, b = res["stats"]["all"], exp["stats"]["all"]
    items = [("年化", a["ret"], b["ret"]), ("夏普", a["sharpe"], b["sharpe"]), ("t", a["t"], b["t"]), ("最大回撤", a["mdd"], b["mdd"]),
             ("训练段 t", res["key"]["t_train"], exp["key"]["t_train"]), ("验证段 t", res["key"]["t_test"], exp["key"]["t_test"]), ("笔数", res["trades"]["n"], exp["trades"]["n"])]
    bad = [n for n, x, y in items if abs(x - y) > tol * max(1.0, abs(y))]
    if res["verdict"] != exp["verdict"]:
        bad.append("判定")
    return bad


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
    mk = specs.MK["BTC"]
    out("数据：币安 BTCUSDT 永续 1 小时线 %s 到 %s，%d 根（ETHUSDT %d 根）；例行议息声明 %d 次" % (
        mk.t[0], mk.t[-2], len(mk.t) - 1, len(specs.MK["ETH"].t) - 1, sum(1 for d in specs.FOMC if "2020-01-01" <= d <= str(specs.DATA_END.date()))))
    ok = 0
    results, series = {}, {}
    for spec in want:
        res, ret = specs.evaluate(spec)
        results[spec["id"]], series[spec["id"]] = res, ret
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = specs.clean(res)
            ok += 1 if update else 0
            continue
        bad = compare(res, expected[spec["id"]])
        if bad:
            out("  核对：和归档数字不一致 → %s" % "、".join(bad))
        else:
            out("  核对：和归档数字一致")
            ok += 1
    out("=" * 78)
    out("结果：%d / %d 条和归档数字一致；判定为失败的 %d 条。用时 %.0f 秒" % (ok, len(want), sum(1 for r in results.values() if r["verdict"] == "失败"), time.time() - T0))
    os.makedirs(RES, exist_ok=True)
    if update:
        import pandas as pd
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        pd.DataFrame(series).to_csv(os.path.join(RES, "daily_returns.csv"), float_format="%.8f")
    name = "output.txt" if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == len(want) else 1)


if __name__ == "__main__":
    main()
