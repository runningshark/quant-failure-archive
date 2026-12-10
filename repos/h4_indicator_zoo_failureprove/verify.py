# -*- coding: utf-8 -*-
"""
复现第 122 条：前三批 631 条指标规则用在 BTC 的 4 小时 K 线上（第二十三轮事先登记的 A 组）。
  py verify.py     约 1 分钟；结果写到 results/output.txt，每条规则一行的明细写到 results/rules_A.csv，再和 results/expected.json 核对。
需要 pandas 和 numpy：  pip install pandas numpy
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore")
import specs as X
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
t0 = time.time()
D = X.build()
r = X.clean(X.evaluate(D, "A"))
X.rule_table(D, "A").to_csv(os.path.join(RES, "rules_A.csv"), index=False, float_format="%.6g")
tb = r["train_best"]
L = ["第 122 条 · %s %s | %s 到 %s，%d 根 K 线，%d 条规则" % (r["name"], r["verdict"], r["start"], r["end"], r["days"], r["rules_used"]),
     "  最好的一条：%s（%s），超额 t %.2f | Reality Check p %.4f（95%% 临界值 %.2f）| 超额为正 %.0f%%，t>2 %.0f%%，t 中位数 %.2f" % (r["best"], r["best_family"], r["max_t"], r["rc_p"], r["crit95"], 100 * r["share_pos"], 100 * r["share_t2"], r["median_t"]),
     "  训练段最好的 %s（训练段 t %.2f）→ 验证段超额 %+.1f%%/年，t %.2f | 前 10%%（%d 条）验证段 %+.1f%%/年，t %.2f" % (tb["name"], tb["t_train"], 100 * tb["alpha_test"], tb["t_test"], r["top_decile"]["n"], 100 * r["top_decile"]["alpha_test"], r["top_decile"]["t_test"]),
     "  成本翻倍 p %.4f | 零成本 p %.4f | 块长 30 根 p %.4f，120 根 p %.4f | 晚一根执行 p %.4f" % (r["cost2"]["rc_p"], r["cost0"]["rc_p"], r["block5"], r["block20"], r["delay1"]["rc_p"]),
     "  一直持有：夏普 %.2f，回撤 %.0f%% | 夏普最高的规则：夏普 %.2f，回撤 %.0f%% | 夏普超过持有的规则占 %.0f%%" % (r["hold"]["sharpe"], 100 * r["hold"]["mdd"], r["best_sharpe"]["sharpe"], 100 * r["best_sharpe"]["mdd"], 100 * r["best_sharpe"]["share_beating_hold"]),
     "  判定项 %s" % r["checks"]]
exp = json.load(open(os.path.join(RES, "expected.json"), encoding="utf-8"))
same = r["verdict"] == exp["verdict"] and all(abs(r[k] - exp[k]) < 1e-9 for k in ("rc_p", "max_t", "crit95")) and abs(r["cost2"]["rc_p"] - exp["cost2"]["rc_p"]) < 1e-9 and abs(tb["t_test"] - exp["train_best"]["t_test"]) < 1e-9
L.append("和归档时的数字%s（用时 %.0f 秒）" % ("一致" if same else "不一致", time.time() - t0))
open(os.path.join(RES, "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
sys.exit(0 if same else 1)
