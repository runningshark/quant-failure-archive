# -*- coding: utf-8 -*-
"""
登记之外的诊断（不影响判定）。用法：  py tools/diagnostics.py
1. B 组的两个基准（一直持有 BTC 永续合约、一直持有币池里的 10 个币）在主检验里按价格涨跌算，没有扣资金费；
   规则持有合约时付资金费。这里把基准也扣掉资金费，再做一遍同样的检验。
2. 登记里的五大类（均线的变种、趋势状态、摆动类、成交量类、波动和突破）在两组里 t 的中位数。
3. 超卖买入的规则（入场条件是指标在低位：%R < −80、RSI(2) < 10、MFI < 20 等，17 条）和其余 128 条分开看。
结果写到 results/diagnostics.json 和 results/diagnostics.txt。
"""
import json
import os
import re
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs  # noqa: E402

GROUP = {
    "均线的变种": ["Hull 均线", "DEMA / TEMA", "零滞后均线 ZLEMA", "成交量加权均线 VWMA", "ALMA", "McGinley 动态线", "考夫曼自适应均线 KAMA"],
    "趋势状态": ["抛物线 SAR", "Aroon", "Vortex", "TRIX", "线性回归", "吊灯止损 Chandelier", "平均 K 线 Heikin-Ashi", "鳄鱼线 Alligator", "Elder 脉冲 / 多头力量",
           "UT Bot", "SSL 通道", "比尔·威廉姆斯分形"],
    "摆动类": ["威廉 %R", "Stoch RSI", "终极振荡器 UO", "AO 动量", "Fisher 变换", "Schaff 趋势周期", "Coppock 曲线", "KST", "去趋势振荡器 DPO", "RSI(2)", "Connors RSI",
           "WaveTrend"],
    "成交量类": ["资金流量指数 MFI", "蔡金资金流 CMF", "累积 / 派发线 A/D", "蔡金振荡器", "强力指数", "简易波动指标 EMV", "Klinger 振荡器"],
    "波动和突破": ["波动突破（Larry Williams）", "震荡指数 Choppiness"],
}
REV = re.compile(r"<\s*[−-]?\d+(?:\.\d+)?\s*买|以下金叉买|上穿 25 买")
LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


def main():
    D = specs.build()
    res = {}
    fb, fund, mem = specs.load_b()
    cb = fb["close"]
    Rb = np.nan_to_num((cb / cb.shift(1) - 1).values)
    Fb = fund.values
    jb = list(cb.columns).index("BTCUSDT")
    btc, ew = np.zeros(len(Rb)), np.zeros(len(Rb))
    btc[1:] = (Rb - Fb)[1:, jb]
    ew[1:] = ((mem[:-1] / float(specs.N_POOL)) * (Rb - Fb)[1:]).sum(axis=1)
    IDX = D["IDX"]["B"]
    i0, i1 = IDX.searchsorted(pd.Timestamp(specs.START["B"])), IDX.searchsorted(specs.LAST, side="right")
    fy = dict(BTC=float(365 * (D["bench"]["B"]["BTC"] - btc)[i0:i1].mean()), EW=float(365 * (D["bench"]["B"]["EW"] - ew)[i0:i1].mean()))
    D2 = dict(D, bench=dict(D["bench"], B=dict(BTC=btc, EW=ew)))
    r = specs.evaluate(D2, "B")
    tb = r["train_best"]
    res["B_funding_bench"] = dict(funding_per_year=fy, max_t=r["max_t"], best=r["best"], rc_p=r["rc_p"], crit95=r["crit95"], share_pos=r["share_pos"], share_t2=r["share_t2"],
                                  median_t=r["median_t"], train_best=tb, cost2_p=r["cost2"]["rc_p"], cost0_p=r["cost0"]["rc_p"], delay1_p=r["delay1"]["rc_p"], verdict=r["verdict"])
    out("1. B 组的基准也扣资金费（登记之外）：期间平均每年资金费 BTC %.1f%%，币池等权 %.1f%%" % (100 * fy["BTC"], 100 * fy["EW"]))
    out("   最好一条 %s，t %.2f；Reality Check p = %.4f（95%% 分位 %.2f）；超额为正 %.0f%%，t > 2 的 %.1f%%，t 中位数 %.2f" % (
        r["best"], r["max_t"], r["rc_p"], r["crit95"], 100 * r["share_pos"], 100 * r["share_t2"], r["median_t"]))
    out("   训练段最好的规则 %s（训练段 t %.2f）→ 验证段超额 %+.1f%%/年，t %.2f；成本翻倍 p %.4f，零成本 p %.4f，晚一天 p %.4f；按登记的标准：%s" % (
        tb["name"], tb["t_train"], 100 * tb["alpha_test"], tb["t_test"], r["cost2"]["rc_p"], r["cost0"]["rc_p"], r["delay1"]["rc_p"], r["verdict"]))
    E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
    known = {f for v in GROUP.values() for f in v}
    res["groups"] = {}
    res["group_members"] = GROUP
    out("2. 每一大类指标 t 的中位数（每种指标先取中位数，再在大类里取中位数）")
    for k in ("A", "B"):
        fam = {f["family"]: f for f in E[k]["families"]}
        assert set(fam) == known, set(fam) ^ known
        g = {name: dict(n_ind=len(v), n_rules=int(sum(fam[x]["n"] for x in v)), median_t=float(np.median([fam[x]["median_t"] for x in v])),
                        share_ind_pos=float(np.mean([fam[x]["median_t"] > 0 for x in v]))) for name, v in GROUP.items()}
        res["groups"][k] = g
        out("   %s：" % k + "；".join("%s %d 种 %d 条，中位数 %+.2f，中位数为正的指标占 %.0f%%" % (n, x["n_ind"], x["n_rules"], x["median_t"], 100 * x["share_ind_pos"]) for n, x in g.items()))
    res["oversold"] = {}
    out("3. 超卖买入的规则和其余的规则 t 的中位数")
    for k in ("A", "B"):
        rt = pd.read_csv(os.path.join(ROOT, "results", "rules_%s.csv" % k), encoding="utf-8-sig")
        rv = rt["rule"].str.contains(REV)
        res["oversold"][k] = dict(n=int(rv.sum()), median_t=float(rt.t[rv].median()), share_pos=float((rt.t[rv] > 0).mean()), n_other=int((~rv).sum()),
                                  median_t_other=float(rt.t[~rv].median()), share_pos_other=float((rt.t[~rv] > 0).mean()), rules=list(rt.rule[rv]))
        o = res["oversold"][k]
        out("   %s：超卖买入 %d 条，t 中位数 %+.2f，超额为正的占 %.0f%%；其余 %d 条，t 中位数 %+.2f，超额为正的占 %.0f%%" % (
            k, o["n"], o["median_t"], 100 * o["share_pos"], o["n_other"], o["median_t_other"], 100 * o["share_pos_other"]))
    out("   超卖买入的规则：" + "、".join(res["oversold"]["A"]["rules"]))
    json.dump(specs.clean(res), open(os.path.join(ROOT, "results", "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "results", "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
