# -*- coding: utf-8 -*-
"""
复现本档案的 5 个失败条目（链上指标择时）。

  py verify.py            全部
  py verify.py O1 O4      只跑指定的条目（用编号 O1 … O5，或档案号 49 … 53）

每条会打印：全区间 / 训练段 / 验证段的择时超额和 t、平移检验、规则和一直持有各自的收益、每次离场和回场、
压力测试、邻近变体、分年度、判定，然后和 results/expected.json 里归档时的数字逐项核对。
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


def bad_num(x):
    return x is None or (isinstance(x, float) and not math.isfinite(x))


def pc(x, d=1):
    return "—" if bad_num(x) else "%+.*f%%" % (d, 100 * x)


def pu(x, d=1):
    return "—" if bad_num(x) else "%.*f%%" % (d, 100 * x)


def nm(x, d=2):
    return "—" if bad_num(x) else "%.*f" % (d, x)


def mult(x):
    return "{:,.0f}".format(1 + x) if 1 + x >= 100 else "%.1f" % (1 + x)


def usd(x):
    return "{:,.0f}".format(x)


def show(res):
    st, k = res["stats"], res["key"]
    a = st["all"]
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("区间 %s → %s（%.1f 年），每次进出成本 %.2f%%，分界 %s，门槛 t ≥ %.1f" % (res["start"], res["end"], a["years"], 100 * G.COST, specs.SPLIT.date(), specs.HURDLE))
    for lab, key in (("全区间", "all"), ("训练段", "train"), ("验证段", "test")):
        p = st[key]
        out("  %s  择时超额 %7s  t %5s | 规则：年化 %7s  夏普 %5s  最大回撤 %7s | 一直持有：年化 %7s  夏普 %5s  最大回撤 %7s" % (
            lab, pc(p["alpha"]), nm(p["t"]), pc(p["ret"]), nm(p["sharpe"]), pc(p["mdd"]), pc(p["hold_ret"]), nm(p["hold_sharpe"]), pc(p["hold_mdd"])))
    out("  平移检验：p = %.4f（%d 种平移）" % (res["shift"]["p"], res["shift"]["n"]))
    out("  累计：规则把 1 变成 %s，一直持有变成 %s；年复利 规则 %s，持有 %s" % (mult(res["total"]), mult(res["hold_total"]), pc(a["cagr"]), pc(a["hold_cagr"])))
    out("  持仓时间 %s，进出 %d 次（训练段 %d 次，验证段 %d 次）；贝塔 %s" % (pu(res["in_market"], 0), res["switches"], k["sw_train"], k["sw_test"], nm(a["beta"])))
    io = res["in_out"]
    out("  持有的日子（占 %s）：BTC 年化平均 %s，波动 %s；空仓的日子（占 %s）：BTC 年化平均 %s，波动 %s" % (
        pu(io["in"]["share"], 0), pc(io["in"]["ret"]), pu(io["in"]["vol"]), pu(io["out"]["share"], 0), pc(io["out"]["ret"]), pu(io["out"]["vol"])))
    tr = res["trips"]
    line = "  离场 %d 次，其中回场价比离场价低的 %d 次" % (tr["n"], tr["good"])
    if tr["list"]:
        line += "：" + "；".join("%s 离场（%s）→ %s（%s）" % (x["out"], usd(x["p_out"]), x["back"] + " 回场" if x["back"] else "到期末还没回场", usd(x["p_back"])) for x in tr["list"])
    out(line)
    out("  压力测试（择时超额 / t）：" + "；".join("%s %s / %s" % (kk, pc(v["alpha"]), nm(v["t"])) for kk, v in res["stress"].items()))
    out("  邻近变体（择时超额 / t）：" + "；".join("%s %s / %s" % (kk, pc(v["alpha"]), nm(v["t"])) for kk, v in res["variants"].items()))
    rc = res["recent"]
    out("  %s 以后：规则累计 %s，一直持有 %s，择时超额 %s（t %s），持仓时间 %s" % (rc["since"], pc(rc["total"], 0), pc(rc["hold_total"], 0), pc(rc["alpha"]), nm(rc["t"]), pu(rc["in_market"], 0)))
    o = res.get("other", {})
    if "orig" in o:
        g = o["orig"]
        out("  登记之外（不参与判定）：原文的顶部线 %.1f → 择时超额 %s，t %s（训练段 %s，验证段 %s），平移检验 p %.4f，规则把 1 变成 %s；离场 %s" % (
            g["top"], pc(g["alpha"]), nm(g["t"]), nm(g["t_train"]), nm(g["t_test"]), g["p"], mult(g["total"]), "、".join("%s（%s）" % (x["out"], usd(x["p_out"])) for x in g["trips"])))
        out("  登记之外：顶部线从 3.0 到 4.2 → " + "；".join("%.1f: %s / %s" % (x["top"], pc(x["alpha"], 0), nm(x["t"])) for x in o["sweep"]))
    if "peaks" in o:
        out("  指标在每轮牛市里的最高值：" + "，".join("%s 年 %.2f" % (y, v) for y, v in o["peaks"].items()) + "；最后一次高于顶部线是 " + o["last_above"])
    if "events" in o:
        e = o["events"]
        out("  登记之外（当成买点看）：均线收复 %d 次（2020 年以后 %d 次），再加上价格确认 %d 次（%d 次）" % (e["n_rec"], e["n_rec_test"], e["n_conf"], e["n_conf_test"]))
        for lab, key in (("均线收复之后", "rec"), ("收复 + 价格确认之后", "conf"), ("对照：只看价格均线金叉", "cross"), ("对照：任意一天买入", "anyday")):
            out("    %s：" % lab + "；".join("%s 天 中位数 %s、上涨占 %s（%d 次）" % (d, pc(v["median"], 0), pu(v["up"], 0), v["n"]) for d, v in e[key].items()))
    out("  分年度（规则 / 一直持有 / 持仓时间）：" + "  ".join("%s %s / %s / %s" % (y, pc(v["ret"], 0), pc(v["hold"], 0), pu(v["in_market"], 0)) for y, v in res["yearly"].items()))
    miss = [kk for kk, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    tol = 0.002
    a, b = res["stats"]["all"], exp["stats"]["all"]
    items = [("择时超额", a["alpha"], b["alpha"]), ("t", a["t"], b["t"]), ("平移检验 p", res["shift"]["p"], exp["shift"]["p"]), ("规则年化", a["ret"], b["ret"]),
             ("夏普", a["sharpe"], b["sharpe"]), ("最大回撤", a["mdd"], b["mdd"]), ("累计", res["total"], exp["total"]),
             ("训练段 t", res["key"]["t_train"], exp["key"]["t_train"]), ("验证段 t", res["key"]["t_test"], exp["key"]["t_test"]),
             ("训练段择时超额", res["key"]["alpha_train"], exp["key"]["alpha_train"]), ("验证段择时超额", res["key"]["alpha_test"], exp["key"]["alpha_test"])]
    bad = []
    for n, x, y in items:
        if bad_num(x) or bad_num(y):
            if bad_num(x) != bad_num(y):
                bad.append(n)
        elif abs(x - y) > tol * max(1.0, abs(y)):
            bad.append(n)
    if res["switches"] != exp["switches"]:
        bad.append("进出次数")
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
    out("数据：Coin Metrics 社区数据（CC BY-NC 4.0），BTC 日数据 %s 到 %s；回测从 2012-01-01 起" % (specs.IDX[0].date(), specs.DATA_END.date()))
    ok = 0
    results, series = {}, {}
    for spec in want:
        res, ret = specs.evaluate(spec)
        res = specs.clean(res)
        results[spec["id"]], series[spec["id"]] = res, ret
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = res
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
