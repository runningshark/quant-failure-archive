# -*- coding: utf-8 -*-
"""
复现本档案：TradingView 社区热门脚本（14 种指标、36 条日线规则）的 Reality Check，两组：
  A（第 120 条）：BTCUSDT 现货
  B（第 121 条）：每季度 10 个币（U 本位永续合约，资金费照算）

  py verify.py            约 20 秒
  py verify.py --update   把这次的结果记为归档数字（results/expected.json），并写出每条规则一行的明细

会打印：最好一条规则的 t、Reality Check 的 p 值、成本、块长和晚一天执行的敏感性、样本外的情况、每一种指标的情况、判定，
然后和 results/expected.json 里归档时的数字核对。结果同时写到 results/output.txt；每条规则一行的明细在 results/rules_A.csv、results/rules_B.csv。

需要 pandas 和 numpy：  pip install pandas numpy
"""
import json
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
T0 = time.time()
import specs  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
NO = {"A": 120, "B": 121}
LINES = []
pc = lambda x: "%+.1f%%" % (100 * x)


def out(s=""):
    print(s)
    LINES.append(s)


def show(r):
    out("=" * 78)
    out("第 %d 条 · %s  %s → %s（%d 天）  规则 %d 条（参与 %d 条）" % (NO[r["key"]], r["name"], r["start"], r["end"], r["days"], r["rules"], r["rules_used"]))
    out("  最好一条：%s〔%s〕，超额 t %.2f" % (r["best"], r["best_family"], r["max_t"]))
    out("  Reality Check：p = %.4f（如果 %d 条全都没有择时能力，最大 t 的 95%% 分位是 %.2f）；门槛 p < %.5f" % (r["rc_p"], r["rules_used"], r["crit95"], specs.P_PASS))
    out("  超额为正的规则占 %.0f%%，t > 2 的占 %.1f%%，t 的中位数 %.2f" % (100 * r["share_pos"], 100 * r["share_t2"], r["median_t"]))
    tb, td = r["train_best"], r["top_decile"]
    out("  训练段（到 2023-12-31）最好的规则：%s（训练段 t %.2f）→ 验证段超额 %s/年，t %.2f" % (tb["name"], tb["t_train"], pc(tb["alpha_test"]), tb["t_test"]))
    out("  训练段前 10%%（%d 条）合在一起 → 验证段超额 %s/年，t %.2f；训练段和验证段 t 的秩相关 %.2f；验证段超额为正的占 %.0f%%" % (
        td["n"], pc(td["alpha_test"]), td["t_test"], r["spearman"], 100 * r["share_pos_test"]))
    out("  成本翻倍：p %.4f（最大 t %.2f）；零成本：p %.4f（最大 t %.2f）；晚一天执行：p %.4f（最大 t %.2f）" % (
        r["cost2"]["rc_p"], r["cost2"]["max_t"], r["cost0"]["rc_p"], r["cost0"]["max_t"], r["delay1"]["rc_p"], r["delay1"]["max_t"]))
    out("  块长 5 天：p %.4f；块长 20 天：p %.4f" % (r["block5"], r["block20"]))
    h, b = r["hold"], r["best_sharpe"]
    out("  一直持有%s：年化 %s，夏普 %.2f，最大回撤 %s" % ("（BTC）" if r["key"] == "A" else "（币池里的 10 个币，等权，不含资金费）", pc(h["ret"]), h["sharpe"], pc(h["mdd"])))
    out("  夏普最高的规则：%s，年化 %s，夏普 %.2f，最大回撤 %s，超额 t %.2f；夏普超过“一直持有”的规则占 %.0f%%" % (
        b["name"], pc(b["ret"]), b["sharpe"], pc(b["mdd"]), b["t_alpha"], 100 * b["share_beating_hold"]))
    out("  每一种指标（指标｜条数｜超额为正｜t 中位数｜最好一条的 t｜类内 p｜训练段 / 验证段 t 中位数｜平均仓位｜每年进出次数（B 组是每个币平均）｜最好一条）")
    for f in r["families"]:
        out("    %s｜%d｜%.0f%%｜%+.2f｜%.2f｜%.3f｜%+.2f / %+.2f｜%.0f%%｜%.0f｜%s" % (
            f["family"], f["n"], 100 * f["share_pos"], f["median_t"], f["best_t"], f["p_family"], f["median_t_train"], f["median_t_test"],
            100 * f["exposure"], f["turnover"], f["best"]))
    out("  t 最高的 5 条：" + "；".join("%s %.2f（训练段 %.2f，验证段 %.2f）" % (x["name"], x["t"], x["t_train"], x["t_test"]) for x in r["top10"][:5]))
    miss = [k for k, v in r["checks"].items() if not v]
    out("  判定：%s。没有满足的标准：%s" % (r["verdict"], "；".join(miss) if miss else "无"))


def compare(r, e):
    bad = []
    if abs(r["max_t"] - e["max_t"]) > 0.005:
        bad.append("最大 t")
    if abs(r["rc_p"] - e["rc_p"]) > 0.01:
        bad.append("p 值")
    if r["best"] != e["best"]:
        bad.append("最好的规则")
    if r["train_best"]["name"] != e["train_best"]["name"] or abs(r["train_best"]["t_test"] - e["train_best"]["t_test"]) > 0.005:
        bad.append("训练段最好的规则")
    if abs(r["cost2"]["rc_p"] - e["cost2"]["rc_p"]) > 0.01:
        bad.append("成本翻倍的 p")
    if r.get("verdict") != e.get("verdict"):
        bad.append("判定")
    return bad


def main():
    update = "--update" in sys.argv
    efn = os.path.join(RES, "expected.json")
    expected = json.load(open(efn, encoding="utf-8")) if os.path.exists(efn) else {}
    D = specs.build()
    out("数据：A 组 BTCUSDT 现货日线 %s 到 %s；B 组 %d 个 U 本位永续合约的日线和资金费 %s 到 %s，每季度第一天选 10 个（Binance Vision）" % (
        D["IDX"]["A"][0].date(), D["IDX"]["A"][-1].date(), specs.load_b()[0]["close"].shape[1], D["IDX"]["B"][0].date(), D["IDX"]["B"][-1].date()))
    out("规则：%d 条，%d 种指标；单边成本 %.2f%%；累计 %d 个事先登记的检验，门槛 p < %.5f" % (
        len(D["names"]), len(set(D["fams"])), 100 * specs.COST, specs.N_CUM, specs.P_PASS))
    res, ok = {}, 0
    for k in ("A", "B"):
        res[k] = specs.evaluate(D, k)
        show(res[k])
        if update or k not in expected:
            out("  核对：没有归档数字可比（这次的结果已记为归档数字）" if update else "  核对：results/expected.json 里没有这一组")
            expected[k] = specs.clean(res[k])
            ok += 1 if update else 0
            continue
        bad = compare(res[k], expected[k])
        out("  核对：和归档数字不一致 → %s" % "、".join(bad) if bad else "  核对：和归档数字一致")
        ok += 0 if bad else 1
    rf = specs.evaluate(specs.bench_with_funding(D), "B")
    out("=" * 78)
    out("B 组的两个基准也扣资金费（登记的另外报告项，不用来判定）：最好一条 %s，t %.2f，p = %.4f，按登记的标准 %s" % (rf["best"], rf["max_t"], rf["rc_p"], rf["verdict"]))
    if update:
        expected["B_funding_bench"] = specs.clean({k: rf[k] for k in ("best", "max_t", "rc_p", "crit95", "verdict")})
    out("结果：%d / 2 组和归档数字一致；判定：A（第 120 条）%s，B（第 121 条）%s。用时 %.0f 秒" % (ok, res["A"]["verdict"], res["B"]["verdict"], time.time() - T0))
    os.makedirs(RES, exist_ok=True)
    if update:
        for k in ("A", "B"):
            expected[k]["no"] = NO[k]
        json.dump(expected, open(efn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for k in ("A", "B"):
            specs.rule_table(D, k).to_csv(os.path.join(RES, "rules_%s.csv" % k), index=False, float_format="%.4f", encoding="utf-8-sig")
    with open(os.path.join(RES, "output.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    sys.exit(0 if ok == 2 else 1)


if __name__ == "__main__":
    main()
