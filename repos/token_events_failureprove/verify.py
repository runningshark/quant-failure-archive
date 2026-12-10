# -*- coding: utf-8 -*-
"""
复现本档案的 5 个失败条目（事件类）。

  py verify.py            全部
  py verify.py D1 M1      只跑指定的条目（用编号 U1、U2、U3、D1、M1，或档案号 41 … 45）

D1、M1 可以直接复现。U1、U2、U3 需要 DefiLlama 的解锁时间表，这份数据不随仓库分发（见 data/README.md）；
没有它的时候，这三条只打印归档时的数字，不重新计算。

每条会打印：全区间 / 前段 / 后段的数字、对市场回归后的超额、压力测试、邻近变体、收益拆分、事件统计、分年度、判定，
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
import study as S          # noqa: E402
import specs               # noqa: E402

LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


def pc(x, d=1):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else "%+.*f%%" % (d, 100 * x)


def nm(x, d=2):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else "%.*f" % (d, x)


def ev_line(name, g):
    return "%s %d 个：下跌的占 %.0f%%，中位数 %s，平均 %s；减去同期 30 币等权篮子后，跑输的占 %.0f%%，中位数 %s，平均 %s" % (
        name, g["n"], 100 * g["down"], pc(g["median"]), pc(g["mean"]), 100 * g["rel_down"], pc(g["rel_median"]), pc(g["rel_mean"]))


def show(res):
    a, tr, te, ex, d = res["stats"]["all"], res["stats"]["train"], res["stats"]["test"], res["extras"], res["describe"]
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s（%.1f 年），成本单边 %.2f%%，前后段分界 %s，门槛 t ≥ %.1f" % (res["start"], res["end"], a["years"], 100 * S.COST, res["split"], specs.HURDLE))
    for lab, p in (("全区间", a), ("前段  ", tr), ("后段  ", te)):
        out("  %s  年化 %7s  波动 %6s  夏普 %5s  t %5s  最大回撤 %7s  | 对 BTC 和 30 币篮子回归后的超额 %7s  超额 t %5s" % (
            lab, pc(p.get("ret")), pc(p.get("vol")).lstrip("+"), nm(p.get("sharpe")), nm(p.get("t")), pc(p.get("mdd")), pc(p.get("alpha")), nm(p.get("t_alpha"))))
    out("  累计：全区间 %s，后段 %s（后段最大回撤 %s）；最差的一周 %s，最差的一天 %s" % (pc(ex["total"]), pc(ex["total_test"]), pc(ex["mdd_test"]), pc(ex["worst_week"]), pc(ex["worst_day"])))
    c = res["coverage"]
    out("  年换手 %.1f 倍；有仓位的日子占 %.0f%%，有仓位时总仓位平均 %.0f%%、同时做空 %.1f 个币；有仓位的周里赚钱的占 %.0f%%，平均赚 ÷ 平均亏 = %s" % (
        ex["turnover"], 100 * c["days_in_market"], 100 * c["avg_gross_active"], c["avg_shorts_active"], 100 * ex["week_win"], nm(ex["payoff"])))
    out("  压力测试（年化 / t）：" + "；".join("%s %s / %s" % (k, pc(v["ret"]), nm(v["t"])) for k, v in res["stress"].items()))
    out("  邻近变体（年化 / t）：" + "；".join("%s %s / %s" % (k, pc(v["ret"]), nm(v["t"])) for k, v in res["variants"].items()))
    p = res["parts"]
    out("  收益拆分（年化，多空两侧单独算，不扣成本）：空头价格 %s，空头资金费 %s，多头价格 %s，多头资金费 %s；成本 %s" % (
        pc(p["short_price"]), pc(p["short_fund"]), pc(p["long_price"]), pc(p["long_fund"]), pc(p["cost"])))
    if res["kind"] == "dilution":
        out("  有仓位的周 %d 个；平均每周空头 %.1f 个币、多头 %.1f 个币" % (d["events"], d["n_short"], d["n_long"]))
    else:
        out("  事件：有价格的 %d 个，按规则实际开仓的 %d 个（%d 个币）；按年 %s" % (d["all"], d["events"], d.get("tokens", 0), "  ".join("%s %d" % kv for kv in d["by_year"].items())))
        out("  不经过回测、直接统计窗口内的涨跌：" + ev_line("全部", d["all_stats"]))
        if "traded_stats" in d:
            out("    " + ev_line("实际开仓的", d["traded_stats"]))
    if "by_size" in d:
        out("  按解锁量占流通量分组（个数 / 下跌的占比 / 相对篮子的平均）：" + "；".join("%s %d / %.0f%% / %s" % (k, v["n"], 100 * v["down"], pc(v["rel_mean"])) for k, v in d["by_size"].items()))
        q = d["placebo"]
        out("  对照：同样的币、同样多的事件，日期换成随机的，%d 次：t 平均 %s，标准差 %s，范围 %s 到 %s；其中 %d 次不低于真实日期的 t" % (
            q["n"], nm(q["mean"]), nm(q["std"]), nm(q["min"]), nm(q["max"]), q["not_worse"]))
    if "day0" in d:
        q = d["day0"]
        out("  公告当天（公告前一天收盘到公告当天收盘）：%d 个，下跌的占 %.0f%%，中位数 %s，平均 %s；之后持有天数的中位数 %.0f 天" % (q["n"], 100 * q["down"], pc(q["median"]), pc(q["mean"]), d["held_days_median"]))
        out("  公告之后涨得最多的：" + "；".join("%s（%s）%s%s" % (x["token"], x["day"], pc(x["raw"], 0), "" if x["traded"] else "，没有开仓") for x in d["squeezes"]))
        q = d["loose"]
        out("  成交额门槛降到 200 万美元：开仓 %d 个事件，年化 %s，t %s，最差的一天 %s，最差的一周 %s" % (q["events"], pc(q["ret"]), nm(q["t"]), pc(q["worst_day"]), pc(q["worst_week"])))
    out("  分年度：" + "  ".join("%s %s" % (y, pc(v["ret"])) for y, v in res["yearly"].items()))
    miss = [k for k, v in res["checks"].items() if not v]
    out("  判定：%s%s。没有满足的标准：%s" % (res["verdict"], "" if res["enough_events"] else "（样本不足：实际开仓的事件少于 %d 个）" % specs.MIN_EVENTS, "；".join(miss) if miss else "无"))


def compare(res, exp):
    tol = 0.002
    a, b = res["stats"]["all"], exp["stats"]["all"]
    items = [("年化", a["ret"], b["ret"]), ("夏普", a["sharpe"], b["sharpe"]), ("t", a["t"], b["t"]), ("最大回撤", a["mdd"], b["mdd"]),
             ("前段 t", res["key"]["t_train"], exp["key"]["t_train"]), ("后段 t", res["key"]["t_test"], exp["key"]["t_test"]), ("事件数", res["describe"]["events"], exp["describe"]["events"])]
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
    efn = os.path.join(S.RES, "expected.json")
    expected = json.load(open(efn, encoding="utf-8")) if os.path.exists(efn) else {}
    out("数据：事件涉及的永续合约 %d 个，日线到 %s；币安公告 %d 条（涉及 %d 个币次）；解锁时间表：%s" % (
        len(specs.EV), specs.DATA_END.date(), specs.ANN.title.nunique(), len(specs.ANN),
        "有，对上合约的项目 %d 个" % len(specs.MAP) if specs.HAVE_UNLOCKS else "没有（不随仓库分发），U1、U2、U3 只显示归档数字"))
    ok, skipped = 0, 0
    results, series = {}, {}
    for spec in want:
        out("=" * 78)
        if not specs.available(spec):
            skipped += 1
            if spec["id"] in expected:
                out("【没有重新计算：需要 DefiLlama 的解锁时间表，见 data/README.md。下面是归档时的数字】")
                show(expected[spec["id"]])
            else:
                out("%d · %s：需要 DefiLlama 的解锁时间表，没有归档数字可显示" % (spec["no"], spec["id"]))
            continue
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
    n = len(want) - skipped
    out("结果：%d / %d 条和归档数字一致%s；重新计算的条目里判定为失败的 %d 条。用时 %.0f 秒" % (
        ok, n, "；另有 %d 条缺数据没有重新计算" % skipped if skipped else "", sum(1 for r in results.values() if r["verdict"] == "失败"), time.time() - T0))
    os.makedirs(S.RES, exist_ok=True)
    if update and not skipped:
        import pandas as pd
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        pd.DataFrame(series).to_csv(os.path.join(S.RES, "daily_returns.csv"), float_format="%.8f")
    name = ("output.txt" if not skipped else "output_without_unlocks.txt") if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(S.RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == n else 1)


if __name__ == "__main__":
    main()
