# -*- coding: utf-8 -*-
"""
复现本档案的 4 个失败条目（每周卖出平值跨式）。

  py verify.py            全部
  py verify.py V1 V3      只跑指定的条目（用编号 V1 … V4，或档案号 31 … 34）

仓库里带的是每周选出的行权价和成交均价（data/selected.csv.gz），直接可以跑。
想从逐笔成交重新算起，先运行  py download_data.py base、py download_data.py trades（多跑几次直到剩 0）、py download_data.py build。
需要 pandas 和 numpy：  pip install pandas numpy
"""
import json
import math
import os
import sys
import time

T0 = time.time()
import specs               # noqa: E402

LINES = []
pc = lambda x: "—" if x is None or not math.isfinite(x) else "%+.1f%%" % (100 * x)
nm = lambda x: "—" if x is None or not math.isfinite(x) else "%.2f" % x


def out(s=""):
    print(s)
    LINES.append(s)


def show(res):
    a, tr, te, k, d = res["stats"]["all"], res["stats"]["train"], res["stats"]["test"], res["risk"], res["desc"]
    out("=" * 78)
    out("%d · %s  %s" % (res["no"], res["id"], res["name"]))
    out("到期日 %s → %s，共 %d 周，其中有成交的 %d 周；门槛 t ≥ %.1f" % (res["start"], res["end"], k["weeks"], k["weeks_traded"], specs.HURDLE))
    for lab, p in (("全区间", a), ("训练段", tr), ("验证段", te)):
        out("  %s  年化 %7s  波动 %6s  夏普 %5s  t %5s  最大回撤 %7s  | 对标的涨跌回归后的超额 %7s  t %5s" % (
            lab, pc(p["ret"]), pc(p["vol"]).lstrip("+"), nm(p["sharpe"]), nm(p["t"]), pc(p["mdd"]), pc(p["alpha"]), nm(p["t_alpha"])))
    out("  平均每周：收权利金 %.2f%%，赔付 %.2f%%；进场隐含波动率 %.0f%%，之后一周实现的波动率 %.0f%%；行权价离现价 %.2f%%；每周用到的成交笔数中位数 %.0f" % (
        100 * d["prem"], 100 * d["payoff"], 100 * d["iv"], 100 * d["realized"], 100 * d["off_atm"], d["n_trades"]))
    if res["hedge"]:
        out("  对冲：对冲盈亏每年 %s，对冲成本每年 %s" % (pc(d["hedge_pnl"]), pc(-d["hedge_cost"])))
    out("  风险：最差的一周 %s，最好的一周 %s，偏度 %.2f，赚钱的周占 %.0f%%；全部 %d 周合计 %s，其中最差 5 周合计 %s" % (
        pc(k["worst_week"]), pc(k["best_week"]), k["skew"], 100 * k["win"], k["weeks"], pc(k["sum_all"]), pc(k["sum_worst5"])))
    out("  最差 5 周：" + "、".join("%s %s" % (x, pc(v)) for x, v in k["worst5"]))
    out("  压力测试（年化 / t）：" + "；".join("%s %s / %s" % (x, pc(v["ret"]), nm(v["t"])) for x, v in res["stress"].items()))
    out("  邻近变体（年化 / t）：" + "；".join("%s %s / %s" % (x, pc(v["ret"]), nm(v["t"])) for x, v in res["variants"].items()))
    out("  分年度：" + "  ".join("%s %s" % (y, pc(v)) for y, v in res["yearly"].items()))
    miss = [x for x, v in res["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (res["verdict"], "；".join(miss) if miss else "无"))


def compare(res, exp):
    a, b = res["stats"]["all"], exp["stats"]["all"]
    items = [("年化", a["ret"], b["ret"]), ("夏普", a["sharpe"], b["sharpe"]), ("t", a["t"], b["t"]), ("最大回撤", a["mdd"], b["mdd"]),
             ("训练段 t", res["stats"]["train"]["t"], exp["stats"]["train"]["t"]), ("验证段 t", res["stats"]["test"]["t"], exp["stats"]["test"]["t"])]
    bad = [n for n, x, y in items if abs(x - y) > 0.002 * max(1.0, abs(y))]
    return bad + (["判定"] if res["verdict"] != exp["verdict"] else [])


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
    efn = os.path.join(specs.RES, "expected.json")
    expected = json.load(open(efn, encoding="utf-8")) if os.path.exists(efn) else {}
    out("数据：%s" % ("Deribit 逐笔成交（从头算起）" if specs.HAVE_RAW else "仓库自带的每周选价表 data/selected.csv.gz（没有逐笔成交）"))
    ok, series = 0, {}
    for spec in want:
        res, r = specs.evaluate(spec)
        series[spec["id"]] = r
        show(res)
        if update or spec["id"] not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一条")
            expected[spec["id"]] = specs.clean(res)
            ok += 1 if update else 0
            continue
        bad = compare(res, expected[spec["id"]])
        out("  核对：和归档数字不一致 → %s" % "、".join(bad) if bad else "  核对：和归档数字一致")
        ok += 0 if bad else 1
    out("=" * 78)
    out("结果：%d / %d 条和归档数字一致。用时 %.0f 秒" % (ok, len(want), time.time() - T0))
    os.makedirs(specs.RES, exist_ok=True)
    if update:
        import pandas as pd
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        pd.DataFrame(series).to_csv(os.path.join(specs.RES, "weekly_returns.csv"), float_format="%.6f")
    name = "output.txt" if len(want) == len(specs.SPECS) else "_".join(s["id"] for s in want) + ".txt"
    with open(os.path.join(specs.RES, name), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == len(want) else 1)


if __name__ == "__main__":
    main()
