# -*- coding: utf-8 -*-
"""
生成 reports/ 下 12 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 84–95 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "orderflow_ml_macro_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["OF1", "OF2", "OF3", "ML1", "ML2", "V1", "V2", "M1", "M2", "M3", "S1", "D1"]
EVENT, PORT, TIMING = ("OF2", "OF3", "V1", "M3", "D1"), ("OF1", "ML1", "ML2"), ("V2", "M1", "M2", "S1")
N_REG, N_CUM, HURDLE = 12, 87, 3.5
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
f3 = lambda x: M("%.3f" % x)
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"OF1": "taker_share_weekly", "OF2": "taker_share_extreme", "OF3": "big_trade_days", "ML1": "ridge_weekly", "ML2": "gbm_weekly",
        "V1": "bvol_spike_long", "V2": "vrp_timing", "M1": "real_yield_timing", "M2": "dollar_timing", "M3": "pre_fomc_drift",
        "S1": "fear_greed_timing", "D1": "btc_dominance_trend"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"OF1": "周度 · 主动买入占比（订单流）", "OF2": "日线 · 主动买入占比的极端日", "OF3": "日线 · 大单日跟随",
         "ML1": "周度 · 岭回归选币（机器学习）", "ML2": "周度 · 梯度提升树选币（机器学习）", "V1": "日线 · BTC 隐含波动率飙升后做多",
         "V2": "择时 · 波动率风险溢价为正时持有 BTC", "M1": "择时 · 实际利率下降时持有 BTC", "M2": "择时 · 美元走弱时持有 BTC",
         "M3": "1 小时 · FOMC 公布前 24 小时做多 BTC", "S1": "择时 · 恐惧贪婪指数", "D1": "日线 · BTC 市占率趋势"}
CONCL = {"OF1": "确认失败（2024 年起变弱）", "OF2": "确认失败（扣成本后是 0）", "OF3": "确认失败（和随手进场差不多）",
         "ML1": "确认失败（排名有用，组合不显著）", "ML2": "确认失败（扣成本后接近 0）", "V1": "确认失败（样本太小，验证段为负）",
         "V2": "确认失败（没有择时超额）", "M1": "确认失败（没有择时超额）", "M2": "确认失败（没有择时超额）",
         "M3": "确认失败（只来自 2020 年）", "S1": "确认失败（卖早了，跑输持有）", "D1": "确认失败（顺着市占率做是亏的）"}

# ---------- 结论用到的方向，先核对 ----------
R = E
OF1, OF2, OF3, ML1, ML2, V1, V2, M1, M2, M3, S1, D1 = (E[i] for i in IDS)
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert 0 < OF1["all"]["annual"] and OF1["all"]["t"] < 2 and OF1["edge"]["t"] < HURDLE and OF1["test"]["t"] < 1 and OF1["train"]["t"] >= 2
assert all(v["annual"] > 0 for v in OF1["variants"].values()) and sum(v["t"] >= 1.5 for v in OF1["variants"].values()) == 1
assert DG["OF1_ic"]["t"] > 3 and DG["OF1_vs_mom"]["overlap"] < 0.55 and DG["OF1_vs_mom"]["t"] < 2
assert abs(OF2["all"]["mean"]) < 0.001 and OF2["edge"]["ctrl"] < 0 < OF2["edge"]["mean"] and OF2["stress"]["成本翻倍"]["mean"] < 0
assert all(v["mean"] > 0 for v in DG["OF2_z3_yearly"].values()) and OF2["variants"]["门槛 3 个标准差"]["t"] < HURDLE
assert OF3["all"]["t"] < 1.5 and OF3["test"]["mean"] < 0 and OF3["long"]["mean"] > 0 > OF3["short"]["mean"] and abs(OF3["edge"]["mean"]) < 0.005
assert ML1["all"]["t"] < 1.5 and ML1["test"]["t"] < 1 and DG["ML1_ic"]["t"] > 5 and DG["ML1_ic"]["t_test"] > 3 and DG["ML2_ic"]["t_test"] > 3
assert DG["ML1_spread"]["median"] > 2 * DG["ML1_spread"]["mean"] > 0 and DG["ML2_spread"]["median"] > 4 * DG["ML2_spread"]["mean"] > 0
assert DG["ic_placebo"]["sd"] < 1.2 and abs(DG["ic_placebo"]["mean"]) < 0.3
assert ML2["train"]["annual"] < 0 and ML2["stress"]["成本翻倍"]["annual"] < 0 and abs(ML2["all"]["annual"]) < 0.05
assert ML1["coef_pos_share"]["r28"] == 1 and ML1["coef_pos_share"]["r84"] == 1 and ML1["coef_pos_share"]["taker7"] == 1
assert all(ML1["coef_pos_share"][k] == 0 for k in ("r7", "vol30", "fund7", "basis", "illiq")) and ML1["coef_pos_share"]["beta60"] < 0.2
FI = DG["feature_ic"]
LOWRISK = sorted(FI, key=lambda k: -FI[k]["t"] if FI[k]["ic"] > 0 else 0)[:4]
assert set(LOWRISK) == {"vol30", "beta60", "illiq", "taker7"} or set(LOWRISK) == {"vol30", "beta60", "illiq", "fund7"}
assert FI["vol30"]["ic"] > 0.1 and FI["beta60"]["ic"] > 0.1 and FI["illiq"]["ic"] > 0.1 and FI["max30"]["ic"] < -0.1 and FI["max30"]["sign"] > 0
assert V1["all"]["n"] < 40 and V1["train"]["mean"] > 0 > V1["test"]["mean"] and V1["all"]["t"] < 1.5
assert abs(V2["all"]["t"]) < 1 and V2["test"]["alpha"] < 0 and V2["shift"]["p"] > 0.2
assert abs(M1["all"]["t"]) < 1 and M1["test"]["alpha"] < 0 and abs(M2["all"]["t"]) < 1 and M2["test"]["alpha"] < 0
assert M1["rule"]["total"] < M1["hold"]["total"] and M2["rule"]["total"] < M2["hold"]["total"]
assert M3["yearly"]["2020"]["mean"] > 0.03 and abs(DG["M3_ex2020"]["mean"]) < 0.002 and M3["test"]["mean"] < 0
assert S1["all"]["alpha"] < 0 and all(v["alpha"] < 0 for v in S1["variants"].values()) and S1["ret_out"] > 3 * S1["ret_in"] > 0
assert any("2020-07-28 到 2021-05-15 空仓（10906 → 46763" in x for x in DG["S1_out"])
assert D1["all"]["mean"] < 0 and D1["long"]["mean"] > 0 > D1["short"]["mean"] and DG["D1_price_agree"] > 0.75

SRC = {
    "OF1": "订单流失衡（order imbalance）：Chordia 和 Subrahmanyam（Journal of Financial Economics，2004）发现股票的买卖失衡能预测之后的收益；加密货币交易里常说“主动买盘强（吃单买的多），后面要涨”。",
    "OF2": "同一类说法的事件版：某一天主动买入的比例突然偏高，说明有人急着进场，跟着做多；突然偏低（主动卖出多）就做空。",
    "OF3": "“大单进场”“主力资金”的说法：平均每笔成交额突然变大，说明大户在交易，跟着他们当天的方向走。",
    "ML1": "用机器学习把多个因子组合起来选股、选币（例如 Gu、Kelly 和 Xiu，“Empirical Asset Pricing via Machine Learning”，Review of Financial Studies，2020）。这里用前几轮用过的 12 个特征，线性模型用岭回归。",
    "ML2": "同上，非线性模型用梯度提升树（Gu、Kelly 和 Xiu 的论文里树模型和神经网络的效果最好）。",
    "V1": "“恐慌指数飙升之后是买点”：股票里常说 VIX 飙升时买入；这里用币安的 BTC 期权隐含波动率指数 BVOL。",
    "V2": "波动率风险溢价（隐含波动率减已实现波动率）能预测股票收益（Bollerslev、Tauchen 和 Zhou，Review of Financial Studies，2009）；加密货币里也有类似的说法。",
    "M1": "“BTC 和实际利率反向”：实际利率下降对不付利息的资产（黄金、BTC）有利，是宏观交易里的常见说法。",
    "M2": "“美元走弱利好 BTC 和风险资产”，也是宏观交易里的常见说法。",
    "M3": "Lucca 和 Moench（Journal of Finance，2015）的“议息前漂移”：美股在 FOMC 公布前 24 小时平均有明显的正收益。有人认为 BTC 也有。",
    "S1": "“别人贪婪时恐惧，别人恐惧时贪婪”；alternative.me 的加密货币恐惧贪婪指数常被用来择时：极度恐惧时买，极度贪婪时卖。",
    "D1": "“BTC 市占率下降就是山寨季”：市占率在下降时做多山寨，在上升时拿 BTC。",
}
CLAIMED = {i: "一般只有说理和几个例子，没有扣成本、跨越不同行情、和对照比的统计。" for i in IDS}
CLAIMED.update({
    "OF1": "股票里有日度的统计（大盘股，失衡用逐笔成交算）；加密货币里一般只有例子。",
    "ML1": "股票里的论文报告了显著的样本外收益（月度数据、几千只股票，成本另算）；加密货币的研究样本短、币多。",
    "ML2": "同上。",
    "V2": "股票里是月度到季度的预测，用的是 VIX 和高频的已实现波动率。",
    "M3": "美股 1994–2011 年的统计（公布前 24 小时平均约 +0.5%）；BTC 的说法一般只有例子。",
})
CLAIMDATA = {i: "没有成本假设。" for i in IDS}
CLAIMDATA.update({"OF1": "股票的逐笔成交；没有成本假设。", "ML1": "股票的月度数据，成本另算。", "ML2": "股票的月度数据，成本另算。",
                  "V2": "股票指数和 VIX，没有成本假设。", "M3": "美股指数（S&P 500），没有成本假设。"})
RULE = {
    "OF1": "每周日收盘调仓。当季币池里当天有收盘价的币，算过去 7 天的主动买入成交额之和 ÷ 成交额之和（7 天里至少 5 天有数据）。做多最高的 3 个、做空最低的 3 个，每个 1/6，拿到下一个周日收盘。",
    "OF2": "某个币某天的主动买入占比（主动买入成交额 ÷ 成交额），和它前 30 天（至少 20 天有数据）的平均值比，偏离 ≥ 2 个标准差 → 当天收盘做多永续合约，拿 3 天；≤ −2 个标准差 → 做空，拿 3 天。同一个币有持仓时不看新信号。",
    "OF3": "平均每笔成交额 = 成交额 ÷ 成交笔数。某个币某天的平均每笔成交额和它前 30 天的平均值比，偏离 ≥ 2 个标准差 → 跟着当天的涨跌（收盘价比前一天高就做多，低就做空），当天收盘进场，拿 3 天。",
    "ML1": "每周日收盘，对当周币池里的每个币算 12 个特征（7、28、84 天涨幅，30 天波动率、偏度、最大单日涨幅，60 天贝塔，7 天资金费，基差，成交额变化，7 天主动买入占比，30 天非流动性），"
           "每个特征在当周的币里排名（−0.5 到 0.5，没有值的记 0）；用之前所有周的样本（至少 52 周）训练岭回归（不要截距，λ = 0.01 × 样本数），预测下一周涨跌的排名；做多分数最高的 3 个、做空最低的 3 个，每个 1/6。每周重新训练。",
    "ML2": "特征、训练窗口、组合和 ML1 相同，模型换成梯度提升树：平方损失、初始值 0、100 棵树、每棵深度 2、学习率 0.05、每片叶子至少 50 个样本；切分是“特征值 ≤ v 去左边”，v 取训练样本里出现过的值，选让平方误差下降最多的切法。",
    "V1": "某天的 BVOL（当天最后一个值）≥ 前 90 个自然日（不含当天，至少 60 个值）的第 90 百分位 → 当天收盘做多 BTCUSDT 永续合约，拿 7 天。有持仓时不看新信号。",
    "V2": "波动率风险溢价 = BVOL − BTC 现货过去 30 个日收益的标准差 × √365 × 100。第 t 天收盘时用第 t−1 天的值：溢价 > 0 就持有 BTC 现货（满仓），否则空仓（现金）。每次进出 0.10%。",
    "M1": "第 t 天收盘时，取日期在第 t−1 天及以前、最近一个美国 10 年期实际收益率（财政部的 TIPS 曲线）；它比再往前第 20 个观测（约 20 个工作日前）低，就持有 BTC 现货，否则空仓。每次进出 0.10%。",
    "M2": "H.10 每周一才公布上一周的数据，所以第 t 天收盘时只用日期在第 t−10 天及以前的名义广义美元指数；最近一个值低于最近 50 个观测的平均（含它自己），就持有 BTC 现货，否则空仓。每次进出 0.10%。",
    "M3": "每次 FOMC 例会（不含临时会议），声明在美东时间下午 2 点公布（夏令时是 UTC 18 点，其余是 UTC 19 点）。在公布前 24 小时那一根 1 小时 K 线开盘时做多 BTCUSDT 现货，在公布前最后一根收盘平仓（拿 24 根）。",
    "S1": "alternative.me 每天 UTC 0 点发布当天的值；第 t 天收盘时用当天的值。开始时空仓；空仓时指数 ≤ 25（它自己的“极度恐惧”）就持有 BTC 现货；持有时 ≥ 76（“极度贪婪”）就空仓；其余时候不变。每次进出 0.10%。",
    "D1": "市占率 = BTC 的流通市值 ÷ Coin Metrics 社区数据里当天所有资产的市值之和。第 t 天收盘时，第 t−1 天的市占率比第 t−31 天低 2 个百分点以上 → 做多山寨篮子（当季币池里 BTC 以外的币，等额）、做空 BTC，各 1 份，拿 7 天；高 2 个百分点以上 → 反过来。",
}
DATA_LINE = {
    "OF1": "币安 U 本位永续合约的日 K 线（收盘价、成交额、主动买入成交额）和日资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
    "OF2": "币安 U 本位永续合约的日 K 线（收盘价、成交额、主动买入成交额）和日资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约。",
    "OF3": "币安 U 本位永续合约的日 K 线（收盘价、成交额、成交笔数）和日资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约。",
    "ML1": "币安 U 本位永续合约和对应现货的日 K 线、日资金费，2020-04-01 到 2026-10-31（组合从 2021-04-04 开始）；每个季度按现货成交额选 10 个币，一共 48 个合约。",
    "ML2": "同 ML1。",
    "V1": "币安的 BTC 期权隐含波动率指数 BVOL（2023-06-20 起）和 BTCUSDT 永续合约的日收盘价、资金费，到 2026-10-31。",
    "V2": "币安的 BVOL（2023-06-20 起）和 BTCUSDT 现货的日收盘价，到 2026-10-31。",
    "M1": "美国财政部的每日实际收益率曲线（10 年期），币安 BTCUSDT 现货的日收盘价，2017-09-01 到 2026-10-31。",
    "M2": "美联储理事会 H.10 的名义广义美元指数，币安 BTCUSDT 现货的日收盘价，2017-09-01 到 2026-10-31。",
    "M3": "美联储理事会网站的 FOMC 会议日期（2017-09 到 2026-10 的 73 次例会），币安 BTCUSDT 现货的 1 小时 K 线。",
    "S1": "alternative.me 的恐惧贪婪指数（2018-02-01 起，仓库里不放，见 [data/README.md](../data/README.md)），币安 BTCUSDT 现货的日收盘价，到 2026-10-31。",
    "D1": "Coin Metrics 社区数据的流通市值（136 个资产，到 2026-05-23），币安 U 本位永续合约的日收盘价和资金费；每个季度按现货成交额选 10 个币。",
}
CTRL = {
    "OF1": "随手选币：每周从同样的币里随机选 3 个做多、3 个做空，等额，20 次",
    "OF2": "随手进场：同一个币、同一个方向、同样拿 3 天，进场日从真实进场前后 30 天里随机抽 20 次（去掉前后 3 天，只抽在币池里、拿满 3 天的日子）",
    "OF3": "随手进场：同一个币、同一个方向、同样拿 3 天，进场日从前后 30 天里随机抽 20 次（去掉前后 3 天）",
    "ML1": "随手选币：每周从同样的币里随机选 3 个做多、3 个做空，等额，20 次（只在模型有分数的那些周）",
    "ML2": "随手选币：同 ML1",
    "V1": "随手进场：同样做多 BTC、拿 7 天，进场日从前后 30 天里随机抽 20 次（去掉前后 3 天）",
    "M3": "随手进场：同样做多 BTC 现货、拿 24 根，进场那一根从前后 30 天里随机抽 20 次（去掉前后 48 小时）",
    "D1": "随手进场：同一种组合（对照那一天的山寨篮子和 BTC）、同一个方向、同样拿 7 天，进场日从前后 90 天里随机抽 20 次（去掉前后 7 天）",
}


def g(i):
    r = E[i]
    a = r["all"]
    o = {}
    if i in EVENT:
        e = r["edge"]
        o.update(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=pa(a["avg_win"]), al=pa(a["avg_loss"]), gross=pc(a["mean_gross"]), cost=pa(a["cost"]),
                 mean=pc(a["mean"]), t=tt(a["t"]), ctrl=pc(e["ctrl"]), actual=pc(e["actual"]), edge=pc(e["mean"]), edge_t=tt(e["t"]),
                 etr=pc(r["edge_train"]["mean"]), ete=pc(r["edge_test"]["mean"]), tr=pc(r["train"]["mean"]), tr_t=tt(r["train"]["t"]),
                 te=pc(r["test"]["mean"]), te_t=tt(r["test"]["t"]), n_tr=n0(r["train"]["n"]), n_te=n0(r["test"]["n"]),
                 zc=pc(r["other"]["零成本"]["mean"]), zc_t=tt(r["other"]["零成本"]["t"]))
        if "long" in r:
            o.update(ln=n0(r["long"]["n"]), sn=n0(r["short"]["n"]), lm=pc(r["long"]["mean"]), sm=pc(r["short"]["mean"]),
                     le=pc(r["edge_long"]["mean"]), se=pc(r["edge_short"]["mean"]))
        key, fmt = "mean", pc
    elif i in PORT:
        e = r["edge"]
        o.update(annual=pc(a["annual"], 1), t=tt(a["t"]), sharpe=tt(a["sharpe"]), mdd=pc(a["mdd"], 0), gross=pc(r["gross"]["annual"], 1), ctrl=pc(r["ctrl"]["annual"], 1),
                 edge=pc(e["annual"], 1), edge_t=tt(e["t"]), gedge=pc(r["edge_gross"]["annual"], 1), gedge_t=tt(r["edge_gross"]["t"]),
                 turn="%.2f" % r["info"]["turnover"], fund=pc(r["info"]["fund_per_year"], 1), weeks=n0(r["weeks"]), lo=r["lo"],
                 tr=pc(r["train"]["annual"], 1), tr_t=tt(r["train"]["t"]), te=pc(r["test"]["annual"], 1), te_t=tt(r["test"]["t"]),
                 etr=pc(r["edge_train"]["annual"], 1), ete=pc(r["edge_test"]["annual"], 1), zc=pc(r["other"]["零成本"]["annual"], 1), zc_t=tt(r["other"]["零成本"]["t"]))
        d = DG[i + "_ic"]
        s = DG[i + "_spread"]
        o.update(ic=f3(d["all"]), ic_t=tt(d["t"]), ic_tr=f3(d["train"]), ic_te=f3(d["test"]), ic_te_t=tt(d["t_test"]), ic_w=n0(d["weeks"]),
                 sp=pc(s["mean"]), sp_t=tt(s["t"]), sp_med=pc(s["median"]), sp_pos=pu(s["pos"]), sp_worst=pc(s["worst"], 0), sp_best=pc(s["best"], 0))
        key, fmt = "annual", (lambda x: pc(x, 1))
    else:
        o.update(alpha=pc(a["alpha"], 1), t=tt(a["t"]), beta="%.2f" % a["beta"], tr=pc(r["train"]["alpha"], 1), tr_t=tt(r["train"]["t"]),
                 te=pc(r["test"]["alpha"], 1), te_t=tt(r["test"]["t"]), p="%.2f" % r["shift"]["p"], ns=n0(r["shift"]["n"]), inm=pu(r["in_market"]),
                 sw=n0(r["switches"]), r1="%.2f" % (1 + r["rule"]["total"]), h1="%.2f" % (1 + r["hold"]["total"]), rs=tt(r["rule"]["sharpe"]),
                 hs=tt(r["hold"]["sharpe"]), rmdd=pc(r["rule"]["mdd"], 0), hmdd=pc(r["hold"]["mdd"], 0), rin=pc(r["ret_in"], 1), rout=pc(r["ret_out"], 1),
                 vin=pa(r["vol_in"], 0), vout=pa(r["vol_out"], 0), lo=r["lo"], zc=pc(r["other"]["零成本"]["alpha"], 1), zc_t=tt(r["other"]["零成本"]["t"]))
        key, fmt = "alpha", (lambda x: pc(x, 1))
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, fmt(v[key]), tt(v["t"])
        o["v%dn" % k] = n0(v["n"]) if i in EVENT else ""
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    if i == "OF1":
        m = DG["OF1_vs_mom"]
        o.update(ov=pu(m["overlap"]), corr="%.2f" % m["corr"], ma=pc(m["alpha"], 1), ma_t=tt(m["t"]))
    if i == "OF2":
        z = OF2["variants"]["门槛 3 个标准差"]
        o.update(z3n=n0(z["n"]), z3=pc(z["mean"]), z3t=tt(z["t"]))
    if i == "ML1":
        o.update(lowrisk="、".join("%s（%s，t %s）" % (FN[k], f3(abs(FI[k]["ic"])), tt(abs(FI[k]["t"]))) for k in ("vol30", "beta60", "illiq", "max30")))
    if i == "M3":
        x = DG["M3_ex2020"]
        early = [M3["yearly"][y] for y in ("2017", "2018", "2019")]
        ne = sum(v["n"] for v in early)
        o.update(y20=pc(M3["yearly"]["2020"]["mean"]), n20=n0(M3["yearly"]["2020"]["n"]), ex=pc(x["mean"]), exn=n0(x["n"]), exw=pu(x["win"]),
                 ne=n0(ne), me=pc(sum(v["n"] * v["mean"] for v in early) / ne))
    if i == "D1":
        o.update(agree=pu(DG["D1_price_agree"]))
    return o


FN = {"vol30": "30 天波动率低", "beta60": "60 天贝塔低", "illiq": "流动性好", "max30": "30 天最大单日涨幅小", "fund7": "资金费低", "taker7": "主动买入占比高"}
VAR_E = "{v1lab} {v1n} 笔 {v1}（t {v1t}），{v2lab} {v2n} 笔 {v2}（t {v2t}），{v3lab} {v3n} 笔 {v3}（t {v3t}），{v4lab} {v4n} 笔 {v4}（t {v4t}）"
VAR_P = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o = g(i)
    if i in EVENT:
        L = ["**扣成本后每笔 {mean}（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}、亏 {al}；不扣成本每笔 {gross}，成本 {cost}。".format(**o),
             "**和随手进场比：** 随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）；训练段超出 {etr}，验证段 {ete}。".format(**o),
             "**训练段每笔 {tr}（t {tr_t}，{n_tr} 笔），验证段 {te}（t {te_t}，{n_te} 笔）。**".format(**o),
             ("**邻近变体：** " + VAR_E + "；压力测试 " + STR + "。").format(**o)]
    elif i in PORT:
        L = ["**扣成本后年化 {annual}（t {t}）。** 夏普 {sharpe}，累计最大回撤 {mdd}（按天相加）；{weeks} 周，平均每次调仓换手 {turn}，资金费每年 {fund}。".format(**o),
             "**和随手选币比：** 20 个随机组合年化 {ctrl}，超出 {edge}（t {edge_t}）；不扣手续费，超出 {gedge}（t {gedge_t}）。".format(**o),
             "**训练段年化 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。**".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    else:
        L = ["**择时超额 {alpha}（年化，t {t}）。** 满仓 {inm} 的时间，进出 {sw} 次；一块钱变成 {r1}，一直持有是 {h1}；夏普 {rs} 对 {hs}，最大回撤 {rmdd} 对 {hmdd}。".format(**o),
             "**训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；平移检验 p = {p}（{ns} 种平移）。** 持有的日子 BTC 年化 {rin}（波动 {vin}），空仓的日子 {rout}（波动 {vout}）。".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    X = {
        "OF1": "**不只是动量，但也不稳。** 分数和下一周涨跌的排名相关 {ic}（t {ic_t}），验证段 {ic_te}（t {ic_te_t}）；每周选中的币和按 7 天涨幅选的只有 {ov} 相同，两个组合每天收益的相关 {corr}，对动量组合回归后剩下 {ma}（t {ma_t}，登记之外）。",
        "OF2": "**“超出随手进场”来自随手进场是亏的。** 同一个币、同一个方向随机进场平均 {ctrl}（做空那边亏得多）；真实交易扣成本后接近 0。门槛提高到 3 个标准差的 {z3n} 笔每笔 {z3}（t {z3t}），7 年每年都为正，是事后线索，不是结论。",
        "OF3": "**做多赚、做空亏，和随手进场差不多。** 做多 {ln} 笔每笔 {lm}（超出随手进场 {le}），做空 {sn} 笔 {sm}（超出 {se}）。",
        "ML1": "**排名有预测力，组合却不显著（登记之外）。** 分数和下一周涨跌的排名相关 {ic}（t {ic_t}，{ic_w} 周），验证段 {ic_te}（t {ic_te_t}）；但多减空 3 个币每周平均 {sp}（t {sp_t}，不扣成本），中位数 {sp_med}，{sp_pos} 的周为正，最差一周 {sp_worst}。"
               "排名相关最强的单个特征都是“低风险”一类：{lowrisk}——低波动、大市值的币多数周排名靠前，但被做空的高波动小币偶尔一周暴涨，把平均收益吃掉。",
        "ML2": "**排名有预测力，组合不赚钱（登记之外）。** 排名相关 {ic}（t {ic_t}），验证段 {ic_te}（t {ic_te_t}）；多减空 3 个币每周平均 {sp}（t {sp_t}），中位数 {sp_med}，最差一周 {sp_worst}。",
        "V1": "**样本太小。** 拿 7 天不重叠，2023-06 到 2026-10 只有 {n} 笔。",
        "V2": "**持有的时间太多，和一直持有差不多。** 溢价为正的日子约占 {inm}；已实现波动率换成 14 天、60 天，择时超额变成 {v1}、{v2}。",
        "M1": "**大约一半时间空仓，错过了大部分涨幅。** 按承担的波动算没有超额，邻近变体有正有负。",
        "M2": "**大约一半时间空仓，错过了大部分涨幅。** 邻近变体有正有负（用 100 个观测的平均 {v2}，和第 20 个观测前比 {v3}）。",
        "M3": "**只来自 2020 年。** 2020 年的 {n20} 次每笔 {y20}；去掉 2020 年剩下 {exn} 次每笔 {ex}，胜率 {exw}（登记之外）。"
              "第七轮（合集第 39 条）已经用 BTC 永续测过同一个说法（2020–2026 年，结论一样）；这一轮登记时没有注意到重复，这次用现货、往前加了 2017–2019 年的 {ne} 次，那几次每笔平均 {me}，也没有漂移。",
        "S1": "**卖在“极度贪婪”会错过大段牛市。** 空仓的日子 BTC 年化涨 {rout}，持有的日子只有 {rin}；最长的一段空仓是 2020-07-28 到 2021-05-15（BTC 从 10,906 涨到 46,763）。4 个变体全部为负。",
        "D1": "**顺着市占率做是亏的。** 市占率下降时做多山寨 {ln} 笔每笔 {lm}，上升时做多 BTC {sn} 笔每笔 {sm}；{agree} 的信号日和“山寨篮子 30 天比 BTC 涨得多（少）”同时出现，和第十四轮 H4（用价格、方向相反）是同一个信息，两个都不行。",
    }[i].format(**o)
    return L[:1] + [X] + L[1:]


LEFT = {
    "OF1": "主动买入占比和下一周涨跌的排名相关显著（{ic}，t {ic_t}），有一点信息；但组合收益 2024 年以后不显著，减去币自己的平均占比以后也变弱。",
    "OF2": "门槛提高到 3 个标准差（{z3n} 笔，每笔 {z3}，t {z3t}）每年都为正。这是看了结果之后挑出来的，要另外登记、用以后的数据检验。",
    "OF3": "没有。",
    "ML1": "排名相关显著，而且训练段、验证段都在（{ic_tr}、{ic_te}）。起作用的主要是低波动、低贝塔、流动性好这一类特征，和第一轮还在“待观察”的低波动多空（30 个币、多空各 10 个）是同一个方向。"
           "要用，得另外登记一个不会被少数几周拖垮的组合（例如全部 10 个币按分数排名加权、按波动率缩放），最好用以后的数据做纸面跟踪。",
    "ML2": "同 ML1：排名相关 {ic}，验证段 {ic_te}；组合的收益不显著。",
    "V1": "没有；样本只有 {n} 笔。",
    "V2": "没有。",
    "M1": "没有。",
    "M2": "没有。",
    "M3": "没有；去掉 2020 年每笔 {ex}。",
    "S1": "没有。",
    "D1": "没有。",
}
ONE = {
    "OF1": "扣成本后年化 {annual}（t {t}），超出随手选币 {edge}（t {edge_t}），都不到门槛；2024 年起年化 {te}（t {te_t}）。",
    "OF2": "扣成本后每笔 {mean}（t {t}），基本是 0；“超出随手进场 {edge}”主要是因为同方向随手进场是亏的（{ctrl}）。",
    "OF3": "扣成本后每笔 {mean}（t {t}），和随手进场差不多（超出 {edge}，t {edge_t}）；2024 年起每笔 {te}。",
    "ML1": "扣成本后年化 {annual}（t {t}），验证段 {te}（t {te_t}）。模型的排名有预测力（排名相关 {ic}，t {ic_t}），但等额多空 3 个币被少数几周的大亏拖住。",
    "ML2": "扣成本后年化 {annual}（t {t}）；训练段为负，成本翻倍后为负。排名相关 {ic}（t {ic_t}），组合却不赚钱。",
    "V1": "{n} 笔每笔 {mean}（t {t}）；训练段 {tr}，验证段 {te}，样本太小。",
    "V2": "择时超额 {alpha}（t {t}），平移检验 p = {p}；持有 {inm} 的时间，和一直持有差不多。",
    "M1": "择时超额 {alpha}（t {t}），平移检验 p = {p}；一块钱变成 {r1}，一直持有是 {h1}。",
    "M2": "择时超额 {alpha}（t {t}），平移检验 p = {p}；一块钱变成 {r1}，一直持有是 {h1}。",
    "M3": "73 次例会每笔 {mean}（t {t}），全部来自 2020 年；去掉 2020 年每笔 {ex}。第七轮（合集第 39 条）测过同一个说法，结论一样。",
    "S1": "择时超额 {alpha}（t {t}），4 个变体全部为负；一块钱变成 {r1}，一直持有是 {h1}。",
    "D1": "扣成本后每笔 {mean}（t {t}）；市占率上升时做多 BTC 每笔 {sm}。",
}
KEYNUM = {
    "OF1": "年化 **{annual}**，t {t}；验证段 {te}（t {te_t}）",
    "OF2": "每笔净 **{mean}**，t {t}；超出随手进场 {edge} 是因为随手进场亏（{ctrl}）",
    "OF3": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}（t {edge_t}）",
    "ML1": "年化 **{annual}**，t {t}；排名相关 {ic}（t {ic_t}），多空 3 个币被几周大亏拖住",
    "ML2": "年化 **{annual}**，t {t}；排名相关 {ic}（t {ic_t}）",
    "V1": "{n} 笔每笔 **{mean}**，t {t}；验证段 {te}",
    "V2": "择时超额 **{alpha}**，t {t}；平移检验 p {p}",
    "M1": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
    "M2": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
    "M3": "每笔净 **{mean}**，t {t}；去掉 2020 年 {ex}；和第 39 条是同一个说法",
    "S1": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
    "D1": "每笔净 **{mean}**，t {t}；做多 BTC 那边 {sm}",
}
DEFECTS = [
    "日线只有收盘价（M3 是 1 小时 K 线），进出场都按收盘价（M3 按开盘价进、收盘价出）成交，没有滑点；成本每边 0.10%，永续合约的资金费照算（择时规则和 M3 用现货，没有资金费）。",
    "事件类每笔记 1 份资金、不复利；周度组合的总仓位是 1；择时规则满仓是 1 份 BTC 现货、空仓是现金（不计利息）。",
    "币池每个季度只有 10 个币，周度组合每边只有 3 个币，噪声很大。",
    "OF3 在登记之前改过一次写法（只数了信号，没有看收益），见登记第 8 节；登记里写的信号个数是还没去掉持仓中的。",
    "写登记的时候已经知道前几轮的结果（横截面动量、资金费、低贝塔、链上指标择时都失败了）；币池和以前各轮相同。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 12 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据和许可见 [data/README.md](%sdata/README.md)：Binance Vision（CC BY-NC-SA 4.0）、Coin Metrics 社区数据（CC BY-NC 4.0）、美国财政部和美联储理事会（公有领域）、alternative.me（数据不随仓库公开）。这个仓库和这些机构都没有关系。",
]
OWN_DEFECT = {
    "OF1": "主动买入成交额是交易所按吃单方向统计的，大单拆成小单、做市商的对冲都混在里面；只用日 K 线，没有逐笔成交。合集第 09 条测过把“订单流”当成突破的过滤条件（加上后没有变好），做法和这里不同。",
    "OF2": "偏离只和这个币自己的前 30 天比；没有区分是现货还是合约带动的。",
    "OF3": "没有逐笔成交，“大单”只能用平均每笔成交额代替，分不清是买还是卖。",
    "ML1": "只有 12 个特征、10 个币、约 290 周；模型和参数只试了一套（这是登记的要求）；目标是下一周涨跌的排名，组合是等额多空 3 个币。",
    "ML2": "同 ML1；梯度提升树的参数（100 棵、深度 2、学习率 0.05）没有调。",
    "V1": "BVOL 只有 2023-06 以后的数据，样本太小；没有用期权的偏度、期限结构。更长的期权历史在 Deribit，它的数据条款只允许个人使用，没有用。",
    "V2": "已实现波动率用日收益算，隐含波动率是 30 天期的，两者的口径不完全一样；区间只有 3 年多。",
    "M1": "只用了 10 年期（变体里有 5 年期）；美国的节假日没有数据，沿用最近一个。",
    "M2": "H.10 每周公布一次，所以只能用 10 天以前的数据；历史数据会修订，今天下载的数字和当时公布的不完全一样。",
    "M3": "只有 73 次例会；BTC 是 24 小时交易，美股的议息前漂移发生在美股的交易时间里。这一条和第七轮的 F1（合集第 39 条）是同一个说法，登记时没有注意到重复；它照样算进累计的 87 个检验（门槛只会更严）。",
    "S1": "恐惧贪婪指数的算法 alternative.me 可能调整过，历史值有没有修订查不到；数据不随仓库公开，复现要自己下载。",
    "D1": "市占率用 Coin Metrics 社区数据里约 110 个资产（含稳定币）算，不是全市场；数据到 2026-05-23。",
}


def link(s, prefix):
    return s.replace("%sdata/", prefix + "data/")


def numbers(i):
    o, r = g(i), E[i]
    if i in EVENT:
        rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔）".format(**o)),
                ("胜率 / 平均盈亏", "—", "胜率 {win}；平均赚 {aw}、平均亏 {al}".format(**o)),
                ("每笔收益", "隐含：信号之后有方向", "不扣成本 {gross}；成本 {cost}；扣成本后 **{mean}**（t = {t}）".format(**o)),
                ("和随手进场比", "—", "随手进场 {ctrl}，真实的 {actual}，超出 {edge}（t = {edge_t}）".format(**o)),
                ("样本外", "—", "验证段每笔 {te}（t = {te_t}），超出随手进场 {ete}".format(**o))]
    elif i in PORT:
        rows = [("组合", "—", "每周日调仓，多空各 3 个币，总仓位 1；{weeks} 周（从 {lo} 起）".format(**o)),
                ("扣成本后的收益", "选出来的币跑赢", "年化 **{annual}**，t = {t}，夏普 {sharpe}".format(**o)),
                ("和随手选币比", "—", "随机组合年化 {ctrl}；超出 {edge}（t = {edge_t}）；不扣手续费的超出 {gedge}（t = {gedge_t}）".format(**o)),
                ("排名相关（登记之外）", "—", "{ic}（t = {ic_t}）；验证段 {ic_te}（t = {ic_te_t}）".format(**o)),
                ("样本外", "—", "2024 年起年化 {te}（t = {te_t}）".format(**o))]
    else:
        rows = [("仓位", "—", "满仓 {inm} 的时间，进出 {sw} 次（从 {lo} 起）".format(**o)),
                ("择时超额（对 BTC 回归的截距，年化）", "择时能多赚", "**{alpha}**，t = {t}；对 BTC 的贝塔 {beta}".format(**o)),
                ("平移检验", "—", "p = {p}（{ns} 种平移）".format(**o)),
                ("一块钱变成", "—", "规则 {r1}，一直持有 {h1}；夏普 {rs} 对 {hs}".format(**o)),
                ("样本外", "—", "验证段择时超额 {te}（t = {te_t}）".format(**o))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    r = E[i]
    if i in EVENT:
        rows = ["| 年份 | 笔数 | 每笔净收益 | 超出随手进场（不扣成本） |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, n0(v["n"]), pc(v["mean"]), pc(v["edge"])))
    elif i in PORT:
        rows = ["年化 = 每天的组合收益的平均 × 365（按天相加，不复利）。", "", "| 年份 | 年化收益 | 超出随手选币 |", "|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s |" % (y, pc(v["annual"], 1), pc(v["edge"], 1)))
    else:
        rows = ["| 年份 | 规则 | 一直持有 | 满仓的时间 |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, pc(v["rule"], 0), pc(v["hold"], 0), pu(v["in_market"])))
    return "\n".join(rows)


def method(i):
    if i in EVENT:
        return ("- 判定用的统计量：每笔的净收益（方向 × 价格涨跌 − 资金费 − 两边成本），按平仓日加总成每天的组合收益，看 t（Newey-West，滞后 10 天）；"
                "再和%s比，超出的部分（不扣手续费）按进场日加总看 t。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE))
    if i in PORT:
        return "- 判定用的统计量：每天的组合收益（扣成本和资金费），看年化和 t（Newey-West，滞后 10 天）；再和%s比，看每天的差。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE)
    return ("- 判定用的统计量（和第九轮相同）：把规则每天的净收益对 BTC 当天的涨跌回归，截距（年化）就是择时超额，看它的 t（Newey-West，滞后 10 天）；"
            "平移检验：把整条仓位序列相对于价格首尾相接地平移（180 天到 N−180 天的每一种），p = 平移后的超额不低于真实超额的比例。通过要求 t ≥ %.1f、p ≤ 0.001。" % HURDLE)


def entry_report(i):
    r = E[i]
    split = "2025-01-01" if i in ("V1", "V2") else "2024-01-01"
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十五轮事先登记的研究（订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + DATA_LINE[i] + " 来源和许可见 [data/README.md](../data/README.md)。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《事先登记_第十五轮.md》](../事先登记_第十五轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%%（市价）%s。另做成本翻倍和晚一步执行两项压力测试。" % (
             "；永续合约的资金费照算" if i not in TIMING and i != "M3" else "；现货，没有资金费；空仓时的现金不计利息" if i in TIMING else "；现货，没有资金费"),
         "- 是否样本外：是。训练段到 %s 之前，验证段从 %s 起。" % (split, split),
         method(i), "",
         "## 实际数字", "", numbers(i), "", "分年度：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十五轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**g(i)), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy"] + (
              ["py download_data.py fng    # S1 要先下载恐惧贪婪指数（仓库里不放）", "py build_data.py fng"] if i == "S1" else []) + ["py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，明细在 [results/detail_%s.csv.gz](../results/detail_%s.csv.gz)，登记之外的诊断在 [results/diagnostics.txt](../results/diagnostics.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [link(d, "../") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def main_num(i):
    o = g(i)
    if i in EVENT:
        return "每笔 " + o["mean"], o["t"], "超出随手进场 " + o["edge"], o["edge_t"]
    if i in PORT:
        return "年化 " + o["annual"], o["t"], "超出随手选币 " + o["edge"], o["edge_t"]
    return "择时超额 " + o["alpha"], o["t"], "平移检验 p", o["p"]


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |", "|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        a, b, c, d = main_num(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (E[i]["no"], i, E[i]["name"], CONCL[i], a, b, c, d, FILE[i]))
    return "\n".join(rows)


METHOD_COMMON = [
    "- 数据来源与区间：币安官方数据站 Binance Vision 的 48 个 U 本位永续合约日 K 线（收盘价、成交额、成交笔数、主动买入成交额）、对应现货的日收盘价、日资金费、BTC 现货的日线和 1 小时 K 线、BTC 期权隐含波动率指数 BVOL；"
    "美国财政部的实际收益率；美联储理事会的 H.10 美元指数和 FOMC 日期；Coin Metrics 社区数据的流通市值；alternative.me 的恐惧贪婪指数（不随仓库公开）。来源和许可见 [data/README.md](data/README.md)。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 12 个候选的规则和通过标准写进[《事先登记_第十五轮.md》](事先登记_第十五轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
    "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价），永续合约的资金费照算；周度组合按换手算成本；择时规则每次进出 0.10%，空仓的现金不计利息。",
    "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起（V1、V2 的数据从 2023-06 才有，分界用 2025-01-01）。",
    "- **事件类（OF2、OF3、V1、M3、D1）**：信号出现就开一笔，每笔 1 份资金。和**随手进场**比：同一个币（D1 是同一种组合）、同一个方向、同样拿多久，进场时刻从真实进场前后 30 天（D1 是 90 天）里随机抽 20 次，"
    "去掉和真实交易重叠的那一段，只抽在币池里、拿满所需数据的时刻。看不扣手续费的超出部分。",
    "- **周度组合（OF1、ML1、ML2）**：每周日收盘调仓，多空各 3 个币，总仓位 1。和**随手选币**比：每周从同样的币里随机选 3 个做多、3 个做空，20 次。",
    "- **择时规则（V2、M1、M2、S1）**：只做 BTC 现货，满仓或空仓；看**择时超额**（每天的净收益对 BTC 当天涨跌回归的截距）和**平移检验**（和第九轮相同）。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.44，取 t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、组合收益、择时仓位完全不变；不用 numpy、pandas 另写一遍事件类、OF1 和择时规则，ML 的特征和排名另算一遍，岭回归另解一遍，梯度提升树用纯 Python 另写一遍，结果都一致；"
    "安慰剂（把随手进场、随机组合当成“真实的”，或用和价格无关的随机仓位）：t 以 0 为中心、标准差约 1。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十五轮：订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "订单流（主动买入占比、极端日、大单日）、机器学习选币（岭回归、梯度提升树）、BTC 隐含波动率（飙升后做多、波动率风险溢价）、宏观（实际利率、美元、FOMC 公布前）、恐惧贪婪指数、BTC 市占率：12 个全部失败。"
         "机器学习的排名有预测力，但等额多空 3 个币被少数几周的大亏拖住；宏观和情绪择时没有择时超额，恐惧贪婪指数卖早了；FOMC 公布前的漂移只来自 2020 年。", "",
         "## 原始声称", "",
         "- 作者 / 出处：订单流失衡（Chordia 和 Subrahmanyam，2004）、机器学习选股（Gu、Kelly 和 Xiu，2020）、波动率风险溢价（Bollerslev、Tauchen 和 Zhou，2009）、议息前漂移（Lucca 和 Moench，2015），以及加密货币交易里关于大单、恐慌指数、实际利率、美元、恐惧贪婪指数、BTC 市占率的常见说法。",
         "- 声称的收益、回撤、样本外区间：论文多是股票的统计；交易说法一般只有例子。",
         "- 声称使用的数据与成本假设：论文用股票数据，成本另算；交易说法没有成本假设。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(IDS, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**D[i])))
    L += ["", "## 剩下的东西", "",
          "- 机器学习（和低风险因子）的排名相关：岭回归 %s（t %s），梯度提升树 %s（t %s），验证段都在。要用，得另外登记一个不会被少数几周拖垮的组合，最好用以后的数据做纸面跟踪。" % (
              D["ML1"]["ic"], D["ML1"]["ic_t"], D["ML2"]["ic"], D["ML2"]["ic_t"]),
          "- 主动买入占比偏离 3 个标准差：%s 笔每笔 %s（t %s），每年都为正；同样是事后挑出来的。" % (D["OF2"]["z3n"], D["OF2"]["z3"], D["OF2"]["z3t"]), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy",
                                                  "py verify.py          # 12 条全部，约 3 分钟；末尾一行是 “11 / 11 条和归档数字一致（S1 没有数据，跳过）”",
                                                  "py download_data.py fng && py build_data.py fng   # 可选：下载恐惧贪婪指数，再跑 py verify.py S1",
                                                  "py verify.py ML1      # 只跑一条",
                                                  "py selftest.py        # 自检，约 10 分钟", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_daily.py && py download_data.py && py download_coinmetrics.py && py build_data.py   # 可选：从头重新下载、合成全部数据", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。事件类（信号出现就开一笔）和“随手进场”比；周度多空组合和“随手选币”比；BTC 的满仓 / 空仓择时看择时超额和平移检验。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十五轮.md](事先登记_第十五轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 3 分钟）；单条用 `py verify.py ML1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- S1（恐惧贪婪指数）的数据不随仓库公开：先 `py download_data.py fng`、`py build_data.py fng`，再 `py verify.py S1`",
         "- 代码：`sim.py`（事件类、周度组合、岭回归和梯度提升树、择时规则、FOMC、随手进场、随手选币、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_data.py`、`download_coinmetrics.py` 重新下载，`build_data.py` 合成", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。",
         "- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/dominance_daily.csv` 由它算出。",
         "- 美国财政部（实际收益率）、美联储理事会（H.10 美元指数、FOMC 日期）：公开数据，注明来源（Board of Governors of the Federal Reserve System）。",
         "- [alternative.me 的恐惧贪婪指数](https://alternative.me/crypto/fear-and-greed-index/)：条款要求注明来源，没有说可以转载，所以仓库里只放下载脚本，不放数据。",
         "- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（D1 同时署名 Coin Metrics，S1 注明 alternative.me）。细节见 [data/README.md](data/README.md)。"
         "这个仓库和币安、Coin Metrics、alternative.me、美国财政部、美联储都没有关系，也没有得到它们的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "OF1": "“主动买盘强，后面要涨”（订单流失衡）。规则：每周按过去 7 天的主动买入成交额占比，做多最高的 3 个币、做空最低的 3 个。",
    "OF2": "“主动买入突然大增，跟着做”。规则：某个币当天的主动买入占比比前 30 天的平均高（低）2 个标准差以上，当天收盘做多（做空），拿 3 天。",
    "OF3": "“大单进场，跟着主力走”。规则：平均每笔成交额比前 30 天的平均高 2 个标准差以上，跟着当天的涨跌方向，拿 3 天。",
    "ML1": "“用机器学习组合多个因子选币”。规则：12 个特征按周排名，滚动训练岭回归预测下一周的排名，做多最高的 3 个、做空最低的 3 个。",
    "ML2": "同上，模型换成梯度提升树（100 棵、深度 2、学习率 0.05，事先固定）。",
    "V1": "“恐慌指数飙升是买点”。规则：BTC 隐含波动率指数 BVOL 高于前 90 天的第 90 百分位，做多 BTC，拿 7 天。",
    "V2": "“波动率风险溢价为正时风险资产更好”。规则：BVOL 高于 BTC 30 天的已实现波动率就持有 BTC，否则空仓。",
    "M1": "“实际利率下降利好 BTC”。规则：美国 10 年期实际收益率比 20 个观测前低就持有 BTC，否则空仓。",
    "M2": "“美元走弱利好 BTC”。规则：名义广义美元指数（只用 10 天以前的数据）低于 50 日均线就持有 BTC，否则空仓。",
    "M3": "“议息前漂移”（Lucca 和 Moench，2015）。规则：FOMC 声明公布前 24 小时做多 BTC 现货，公布那一刻平仓。第七轮（第 39 条）用永续合约测过同一个说法，这一轮登记时没有注意到重复。",
    "S1": "“别人恐惧时贪婪”。规则：恐惧贪婪指数 ≤ 25（极度恐惧）买入 BTC，≥ 76（极度贪婪）卖出。",
    "D1": "“BTC 市占率下降就是山寨季”。规则：市占率 30 天降了 2 个百分点以上，做多山寨篮子、做空 BTC，拿 7 天；升了 2 个百分点以上反过来。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十五轮事先登记的研究：订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率（共用一个仓库）" % (first, last), "",
         "订单流（主动买入占比、主动买入的极端日、大单日）、机器学习选币（岭回归、梯度提升树，模型和参数事先固定，只算一次）、BTC 期权隐含波动率（飙升后做多、波动率风险溢价）、"
         "宏观（实际利率、美元、FOMC 公布前）、恐惧贪婪指数、BTC 市占率。规则和通过标准同样是事先登记的（[事先登记_第十五轮.md](%s事先登记_第十五轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续合约和现货的日线、BTC 现货的 1 小时 K 线、BVOL（Binance Vision）；美国财政部、美联储理事会的公开数据；Coin Metrics 社区数据；"
         "alternative.me 的恐惧贪婪指数（不随仓库公开）。每个季度按成交额选 10 个币，2020-04 到 2026-10（择时规则从 2017-09 或 2018-02 起），训练段到 2023 年底。每边成本 0.10%%，资金费照算。" % (N_CUM, HURDLE),
         "- 事件类和**随手进场**比；周度组合和**随手选币**比；BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**（和第九轮相同）。",
         "- 机器学习的排名有预测力（排名相关约 0.13，验证段也在），但等额多空 3 个币被少数几周的大亏拖住；主动买入占比 2024 年起变弱；宏观和情绪择时没有择时超额；FOMC 公布前的漂移只来自 2020 年；顺着市占率做是亏的。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据许可见仓库的 data/README.md。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s for s in reasons(i)]
        L += ["", "```bash"] + CLONE + (["py download_data.py fng && py build_data.py fng"] if i == "S1" else []) + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第十五轮事先登记：订单流、机器学习、期权隐含波动率、宏观、情绪指数、BTC 市占率", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (CC BY-NC-SA 4.0); Coin Metrics Community Data (CC BY-NC 4.0); U.S. Treasury; Federal Reserve Board; alternative.me (not redistributed)",
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
