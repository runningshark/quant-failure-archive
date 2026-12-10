# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json、results/diagnostics.json 和 results/detail_*.csv.gz，不手抄。
用法：  py tools/make_reports.py        （先跑 py tools/diagnostics.py）
合集总仓库 README 里 72–77 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "h1_position_mgmt_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["E1", "E2", "E3", "E4", "E5", "E6"]
BOTS, PAIR = ("E1", "E2"), ("E4", "E5", "E6")
N_REG, N_CUM, HURDLE = 6, 69, 3.4
M = lambda s: s.replace("-", "−")
r3 = lambda x, d=3: M("%+.*f" % (d, x)) if round(x, d) != 0 else "%.*f" % (d, 0.0)
a3 = lambda x, d=3: "%.*f" % (d, abs(x))
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"E1": "grid_neutral", "E2": "martingale_dca", "E3": "random_entry_trailing_stop", "E4": "breakeven_stop", "E5": "partial_take_profit", "E6": "pyramiding"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"E1": "1 小时 · 网格（合约中性网格）", "E2": "1 小时 · 马丁格尔（摊平加仓）", "E3": "1 小时 · 随机进场加移动止损（Van Tharp）",
         "E4": "1 小时 · 保本止损", "E5": "1 小时 · 分批止盈", "E6": "1 小时 · 浮盈加仓"}
CONCL = {"E1": "确认失败（单边行情里大亏）", "E2": "确认失败（赚的是上涨，不是摊平）", "E3": "确认失败（有一点趋势，付不起成本）",
         "E4": "确认失败（没有改进）", "E5": "确认失败（胜率变高，赚的一样）", "E6": "确认失败（多赚的被成本吃光）"}

# ---------- 结论用到的方向，先核对 ----------
G1, G2, G3 = E["E1"], E["E2"], E["E3"]
Q1, Q2 = DG["E1_quarters"], DG["E2_quarters"]
assert G1["all"]["annual"] < 0 and G1["ctrl"]["annual"] < 0 and G1["edge"]["annual"] < 0 and Q1["inside_median"] > 0 > Q1["outside_median"] and Q1["up50_mean"] < -1
assert G2["all"]["annual"] > 0 and G2["all"]["t"] < 2 and G2["ctrl"]["annual"] > G2["all"]["annual"] and G2["posthoc"]["cycles_tp"] > 0.99 and Q2["corr"] > 0.5
assert G3["all"]["mean"] < 0 < G3["all"]["mean_gross"] and G3["edge"]["t"] >= HURDLE and G3["edge"]["ctrl"] < 0 and DG["E3_flip"]["t"] < HURDLE
assert all(E[i]["all"]["mean"] < 0 for i in PAIR) and E["E6"]["gross_improve"]["t"] > 3 and abs(DG["E6_flip"]["flip"]) < 0.02
assert E["E5"]["rule"]["win"] > E["E5"]["base"]["win"] + 0.1 and E["E4"]["rule"]["win"] < E["E4"]["base"]["win"]
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert all(not all(v["annual" if i in BOTS else "mean"] > 0 for v in E[i]["variants"].values()) for i in IDS)


def stop_pct_e3():
    import pa_engine as GE
    S = GE.load()
    d = pd.read_csv(os.path.join(ROOT, "results", "detail_E3.csv.gz"))
    return float(pd.Series([3 * S[s].atr[e - 1] / S[s].o[e] for s, e in zip(d.sid, d.e)]).median())


STOP3 = stop_pct_e3()

SRC = {
    "E1": "网格是各家交易所自带的机器人（现货网格、合约网格）。常见的说法是：在震荡行情里，价格每来回一次就赚一格，不用判断方向。",
    "E2": "马丁格尔来自赌场里“输了就加倍”的玩法。交易所的马丁格尔机器人是它的变形：越跌越买、每次加大金额，价格回到均价上面一点就全部卖出。常见的宣传是“胜率接近 100%”。",
    "E3": "Van K. Tharp 在《通向财务自由之路》（Trade Your Way to Financial Freedom，1998）里讲过一个实验：抛硬币决定多空，用 3 倍 ATR 的移动止损出场，再加上仓位管理，结果是赚钱的；由此说明出场和仓位比进场重要。",
    "E4": "“赚到 1R 就把止损移到保本”是交易课里很常见的建议，理由是“不让盈利变成亏损”。",
    "E5": "“先平一半、剩下的让利润奔跑”也是常见建议，理由是既能锁定利润，又不错过大行情。",
    "E6": "浮盈加仓出自海龟交易法：赚了才加、止损跟着往上移。常见的说法是“大钱都是靠浮盈加仓赚的”。",
}
CLAIMED = {"E1": "一般只说震荡行情里能赚钱，没有跨越不同行情、扣掉成本的统计。",
           "E2": "宣传的是很高的“胜率”（几乎每一轮都止盈），很少提季度末被套的情况。",
           "E3": "书里说随机进场的这个系统是赚钱的（用的是期货的日线），没有给出可以重复的完整数据。",
           "E4": "一般只有说理和图例，没有完整的统计。", "E5": "一般只有说理和图例，没有完整的统计。", "E6": "一般只有说理和图例，没有完整的统计。"}
CLAIMDATA = {i: "没有成本假设，也没有说明在什么周期、多少样本上统计。" for i in IDS}
RULE = {
    "E1": "币池里的每个合约，每个季度开始时开一个网格，资金记为 1。中心价是季度第一根的开盘价，往上往下各 10 格，每格 1%（几何间距），每格 0.1 份资金。"
          "从空仓开始，价格每往下走到一个格子买一份、往上走到一个格子卖一份（最多多 10 份或空 10 份）；出了区间就不再挂单、仓位不动，回到区间再继续；季度最后一根收盘全部平仓。格子是限价单。",
    "E2": "币池里的每个合约，每个季度开始时开一个机器人，资金记为 1。每一轮先市价买入首单（资金的 1/63），之后每比上一次成交价跌 2% 补一次，金额依次是首单的 2、4、8、16、32 倍（加满正好用完资金）；"
          "价格涨到持仓均价的 1.015 倍时全部卖出（限价），下一根开盘开始新的一轮。没有止损；季度最后一根收盘全部平仓。只做多，用永续合约，资金费照算。",
    "E3": "随机进场：每根在币池季度里的 K 线以 1/24 的概率开盘进场，方向随机。初始止损 3 个 ATR；之后每根收盘，止损移到“收盘价减 3 个当时的 ATR”（做空对称），只往有利的方向移。没有止盈，最长持有 480 根。",
    "E4": "同一批随机进场（方向随机），两个版本比较。不加：止损 1 个 ATR、止盈 2R、最长 48 根。加上：某根收盘价到了进场价外面 1R 以后，从下一根起止损移到进场价。",
    "E5": "同一批随机进场，两个版本比较。不加：止损 1 个 ATR、全部在 2R 止盈、最长 48 根。加上：一半在 1R 止盈，另一半在 2R 止盈或止损；第一半成交以后，剩下一半的止损移到进场价。",
    "E6": "同一批随机进场，两个版本比较。不加：1 份，止损 2 个 ATR（A），不止盈，持有 96 根。加上：价格到了进场价外面 1A、2A、3A 时各加 1 份（最多 4 份），每加一次，所有仓位的止损移到“这次加仓价 − 2A”。",
}


def g(i):
    r = E[i]
    a = r["all"]
    o = {}
    if i in BOTS:
        o.update(annual=pc(a["annual"]), t=tt(a["t"]), sharpe=tt(a["sharpe"]), mdd=pc(a["mdd"], 0), ctrl=pc(r["ctrl"]["annual"]), edge=pc(r["edge"]["annual"]), edge_t=tt(r["edge"]["t"]),
                 tr=pc(r["train"]["annual"]), tr_t=tt(r["train"]["t"]), te=pc(r["test"]["annual"]), te_t=tt(r["test"]["t"]),
                 etr=pc(r["edge_train"]["annual"]), ete=pc(r["edge_test"]["annual"]), zc=pc(r["other"]["零成本"]["annual"]), nf=pc(r["other"]["不算资金费"]["annual"]),
                 nq=n0(r["posthoc"]["quarters"]), qpos=pu(r["posthoc"]["q_pos"]), qmed=pc(r["posthoc"]["q_median"]), qworst=pc(r["posthoc"]["q_worst"], 0))
    elif i == "E3":
        e = r["edge"]
        o.update(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=a3(a["avg_win"], 2), al=a3(a["avg_loss"], 2), gross=r3(a["mean_gross"]), cost=a3(a["cost"]),
                 mean=r3(a["mean"]), loss=a3(a["mean"]), t=tt(a["t"]), py=M("{:+,.0f}".format(a["per_year"])), mdd=n0(abs(a["mdd"])),
                 tr=r3(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=r3(r["test"]["mean"]), te_t=tt(r["test"]["t"]),
                 actual=r3(e["actual"]), ctrl=r3(e["ctrl"]), edge=r3(e["mean"]), edge_t=tt(e["t"]), etr=r3(r["edge_train"]["mean"]), ete=r3(r["edge_test"]["mean"]),
                 zc=r3(r["other"]["零成本"]["mean"]), zc_t=tt(r["other"]["零成本"]["t"]), hold=n0(r["hold"]["median"]), stop=pu(STOP3, 2),
                 flip=r3(DG["E3_flip"]["flip"]), fedge=r3(DG["E3_flip"]["edge"]), ft=tt(DG["E3_flip"]["t"]), lg=r3(r["long"]["mean"]), sh=r3(r["short"]["mean"]))
    else:
        o.update(n=n0(a["n"]), imp=r3(a["mean"]), t=tt(a["t"]), gimp=r3(r["gross_improve"]["mean"]), gt=tt(r["gross_improve"]["t"]),
                 rule=r3(r["rule"]["mean"]), base=r3(r["base"]["mean"]), rwin=pu(r["rule"]["win"]), bwin=pu(r["base"]["win"]),
                 tr=r3(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=r3(r["test"]["mean"]), te_t=tt(r["test"]["t"]),
                 zc=r3(r["other"]["零成本"]["mean"]), zc_t=tt(r["other"]["零成本"]["t"]), lg=r3(r["long"]["mean"]), sh=r3(r["short"]["mean"]))
    key = "annual" if i in BOTS else "mean"
    fmt = pc if i in BOTS else r3
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    return o


VAR = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o, r = g(i), E[i]
    if i == "E1":
        ph = r["posthoc"]
        return ["**扣成本后大亏。** 每天的组合收益年化 {annual}（t {t}），夏普 {sharpe}；每个季度重新放 1 份资金、不复利，6 年半里累计的最大回撤是 {mdd}（亏掉将近 5 份资金）。成本不是主要原因：零成本也是年化 {zc}。".format(**o),
                ("**震荡时赚，单边时亏得更多。** %s 个网格（币 × 季度）里，季度末价格还在 ±10%% 以内的只有 %s，它们的中位数是 %s；走出区间的 %s 中位数是 %s。"
                 "涨超过 50%% 的 %d 个季度平均 %s：中性网格一路卖、一路做空，价格不回头。网格的盈亏和币的季度涨跌的相关是 %s。价格有 %s 的时间在区间外，每个季度成交约 %s 次。") % (
                    o["nq"], pu(Q1["inside"]), pc(Q1["inside_median"]), pu(1 - Q1["inside"]), pc(Q1["outside_median"]), Q1["up50_n"], pc(Q1["up50_mean"], 0), tt(Q1["corr"]), pu(ph["outside"]), n0(ph["fills_per_q"])),
                ("**打乱 K 线顺序也亏，真实的更差。** 同一批 K 线打乱顺序以后年化 {ctrl}：亏损主要来自每个季度的总涨跌，不是来自 K 线的先后。真实的比打乱的还差 {edge}（日度 t {edge_t}；按季度加总的 t %s，登记之外）。" % tt(DG["E1_edge_quarterly"]["t"])).format(**o),
                "**两段都亏。** 训练段（到 2023 年底）年化 {tr}（t {tr_t}），验证段（2024 年起）{te}（t {te_t}）。".format(**o),
                ("**邻近变体、压力测试全是负的。** " + VAR + "；" + STR + "。").format(**o),
                ("**这里没有算爆仓。** %d 个网格一个季度亏掉超过本金（最多 %s，%s %s 涨了 %s）。如果亏到本金就爆仓，平均每个季度 %s，仍然是大亏。") % (
                    Q1["over_capital"], pc(Q1["worst"][0][2], 0), Q1["worst"][0][0].replace("USDT", ""), Q1["worst"][0][1], pu(Q1["worst"][0][3]), pc(Q1["per_q_capped"]))]
    if i == "E2":
        ph = r["posthoc"]
        return ["**扣成本后年化 {annual}，不显著（t {t}）。** 夏普 {sharpe}，累计最大回撤 {mdd}。".format(**o),
                (("**赚的是上涨的行情，不是摊平。** 同一批 K 线打乱顺序以后年化 {ctrl}，比真实的还高；超出打乱 {edge}（t {edge_t}）。机器人一直拿着多单，盈亏和币的季度涨跌的相关是 %s："
                  "涨超过 50%% 的季度平均 %s，跌超过 30%% 的平均 %s。") % (tt(Q2["corr"]), pc(Q2["up50_mean"], 0), pc(Q2["dn30_mean"], 0))).format(**o),
                "**“胜率 99%%”是每一轮的胜率。** %s 轮里 %s 止盈；但 %s 的机器人到季度末还有没止盈的仓位，%s 的机器人最后一轮是亏着平掉的。%s 的机器人在季度里至少有一次把补仓单用完。" % (
                    n0(ph["cycles"]), pu(ph["cycles_tp"], 1), pu(ph["ended_open"]), pu(ph["ended_open_loss"]), pu(ph["max_so"])),
                "**2024 年起基本不赚。** 训练段年化 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。".format(**o),
                ("**邻近变体、压力测试都没有过门槛。** " + VAR + "；" + STR + "。不算资金费是年化 {nf}。").format(**o)]
    if i == "E3":
        return ["**扣成本后每笔亏 {loss}R（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}R、平均亏 {al}R，持有中位数 {hold} 根。不扣成本每笔 {gross}R，成本每笔 {cost}R（3 个 ATR 的止损中位数是价格的 {stop}）。".format(**o),
                "**真实的 K 线比打乱的多一点趋势，但不够付成本。** 同一批进场，真实的毛 R {actual}，打乱顺序以后 {ctrl}，超出 {edge}R（t {edge_t}，刚过 3.4 的门槛；训练段 {etr}R，验证段 {ete}R）。".format(**o),
                "**一部分来自打乱本身。** 打乱以后毛 R 是负的，说明打乱会让顺势的出场吃亏。只翻转每根 K 线的方向、不动位置（保留波动的聚集，登记之外）时，对照是 {flip}R，真实的超出 {fedge}R（t {ft}）。".format(**o),
                "**两段都亏。** 训练段每笔 {tr}R（t {tr_t}），验证段 {te}R（t {te_t}）。不扣成本每笔 {zc}R（t {zc_t}），也不显著。".format(**o),
                ("**邻近变体、压力测试全是负的。** " + VAR + "；" + STR + "。做多每笔 {lg}R，做空 {sh}R。").format(**o)]
    if i == "E4":
        return ["**没有改进。** {n} 笔随机进场，加上保本止损每笔 {rule}R，不加 {base}R，改进 {imp}R（t {t}）。不扣成本的改进 {gimp}R（t {gt}）。".format(**o),
                "**胜率反而低了。** 保本出场扣了成本也是小亏，胜率从 {bwin} 变成 {rwin}；少亏的和少赚的差不多抵消。".format(**o),
                ("**越早移越差。** " + VAR + "。").format(**o),
                "**两段都没有改进。** 训练段 {tr}R（t {tr_t}），验证段 {te}R（t {te_t}）。".format(**o),
                ("**压力测试也是负的。** " + STR + "。").format(**o)]
    if i == "E5":
        return ["**没有改进。** {n} 笔随机进场，分批止盈每笔 {rule}R，全部在 2R 止盈 {base}R，改进 {imp}R（t {t}）。".format(**o),
                "**胜率从 {bwin} 提高到 {rwin}，每笔赚的一样。** 先平的一半更容易到，但剩下一半少赚了；分批只是改变了盈亏的分布。".format(**o),
                ("**变体也都在 0 附近。** " + VAR + "。").format(**o),
                "**两段一正一负。** 训练段 {tr}R（t {tr_t}），验证段 {te}R（t {te_t}）。不扣成本的改进 {zc}R（t {zc_t}）。".format(**o),
                ("**压力测试：** " + STR + "。").format(**o)]
    return ["**扣成本后没有改进。** {n} 笔随机进场，浮盈加仓每笔 {rule}R，不加 {base}R，改进 {imp}R（t {t}）。".format(**o),
            (("**不扣成本时多赚，被成本吃光。** 不扣成本的改进是 {gimp}R（t {gt}）：加仓确实抓到了一点趋势（只翻转每根 K 线的方向时，这个数是 %sR，登记之外）。"
              "但每多加一份就多付一进一出的成本，扣完正好没了；成本翻倍时改进是 {s1}R。") % r3(DG["E6_flip"]["flip"])).format(**o),
            "**胜率从 {bwin} 降到 {rwin}。** 加仓以后止损跟着上移，大部分单最后打在止损上，靠少数大赚的单撑着。".format(**o),
            "**做多赚、做空亏。** 做多的改进 {lg}R，做空 {sh}R：主要是上涨行情里加多单赚钱。训练段 {tr}R（t {tr_t}），验证段 {te}R（t {te_t}）。".format(**o),
            ("**邻近变体、压力测试：** " + VAR + "；" + STR + "。").format(**o)]


LEFT = {
    "E1": "没有。价格留在区间里的季度确实赚钱，但事先不知道哪个季度会留在区间里。",
    "E2": "没有。收益来自一直拿着多单时的上涨，和直接拿着差不多，摊平本身没有带来额外的东西。",
    "E3": "1 小时 K 线有一点顺势延续：移动止损和浮盈加仓在不扣成本时都比对照好一点。按现在的成本，没有可以交易的东西。",
    "E4": "没有。",
    "E5": "没有。分批止盈让胜率好看，不让钱变多。",
    "E6": "不扣成本时有一点（见第 2 条），付不起成本。",
}
ONE = {
    "E1": "扣成本后年化 {annual}（t {t}）。季度末价格还在区间里的只有 %s；单边涨超过 50%% 的季度平均 %s。打乱 K 线顺序也亏（{ctrl}）。",
    "E2": "扣成本后年化 {annual}（t {t}），不显著；打乱 K 线顺序以后反而更高（{ctrl}）：赚的是上涨的行情。每一轮 %s 止盈，但 %s 的机器人季度末是亏着平仓的。",
    "E3": "扣成本后每笔亏 {loss}R（t {t}）。比打乱的 K 线多 {edge}R（t {edge_t}），说明真实的走势有一点顺势延续，但付不起每笔 {cost}R 的成本。",
    "E4": "加上保本止损，每笔改进 {imp}R（t {t}）；胜率从 {bwin} 降到 {rwin}。",
    "E5": "分批止盈每笔改进 {imp}R（t {t}）；胜率从 {bwin} 提高到 {rwin}，赚的一样。",
    "E6": "扣成本后每笔改进 {imp}R（t {t}）；不扣成本时多 {gimp}R（t {gt}），多出来的全被加仓的成本吃掉。",
}
ONEX = {"E1": lambda: (pu(Q1["inside"]), pc(Q1["up50_mean"], 0)), "E2": lambda: (pu(E["E2"]["posthoc"]["cycles_tp"], 1), pu(E["E2"]["posthoc"]["ended_open_loss"]))}
KEYNUM = {
    "E1": "年化 **{annual}**，t {t}；打乱顺序也亏（{ctrl}）；涨超过 50%% 的季度平均 %s",
    "E2": "年化 **{annual}**，t {t}；打乱以后 {ctrl}（更高）；每轮止盈 %s，但 %s 的机器人季度末亏着平仓",
    "E3": "每笔净 R **{mean}**，t {t}；比打乱多 {edge}R（t {edge_t}），付不起每笔 {cost}R 的成本",
    "E4": "改进 **{imp}**R，t {t}；胜率 {bwin} → {rwin}",
    "E5": "改进 **{imp}**R，t {t}；胜率 {bwin} → {rwin}，赚的一样",
    "E6": "改进 **{imp}**R，t {t}；不扣成本多 {gimp}R（t {gt}），被成本吃光",
}
KEYX = {"E1": lambda: (pc(Q1["up50_mean"], 0),), "E2": lambda: (pu(E["E2"]["posthoc"]["cycles_tp"], 1), pu(E["E2"]["posthoc"]["ended_open_loss"]))}


def fill(tpl, i):
    if i in ONEX and tpl is ONE[i]:
        tpl = tpl % ONEX[i]()
    elif i in KEYX and tpl is KEYNUM[i]:
        tpl = tpl % KEYX[i]()
    return tpl.format(**g(i))


DEFECTS = [
    "只有 1 小时 K 线，一根里面的走法是假设的（收盘不低于开盘按“开 → 低 → 高 → 收”，否则按“开 → 高 → 低 → 收”）。格子比一根 K 线的波动小时，真实的一根里可能来回成交好几次，这里算不到，网格的绝对收益会偏低；打乱顺序的对照用的是同样的 K 线、同样的假设。",
    "挂单碰到就算成交，没有考虑排队（压力测试里有一项要越过 0.05% 才算）；没有算爆仓和保证金。",
    "打乱 K 线顺序的对照会打散波动的聚集，本身对顺势的做法略不利、对逆势的做法略有利（第 74 条在打乱后的毛 R 是负的）；第 74、77 条另外用“只翻转方向、不动位置”的对照核对过（登记之外，见 [results/diagnostics.txt](%sresults/diagnostics.txt)）。",
    "安慰剂显示，第 72、73 条“超出打乱”的日度 t 偏保守（标准差只有 0.2–0.3），所以另外报告了按季度加总的 t。",
    "马丁格尔通常是现货机器人；这里用永续合约的价格和成本，资金费照算（不算资金费的结果也报告了）。网格、马丁格尔的参数各家不一样，这里用常见默认值附近的一组，邻近变体各换一个。",
    "B 组用随机进场，回答的是“这个做法本身有没有用”；用在别的进场方法上，结果可能不同。成本和资金费按进场价折算。",
    "数据、币池和第十轮到第十二轮相同（48 个合约，含后来下架的 LUNA、MATIC、FTM、EOS）；写登记的时候已经知道前几轮的结果。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据来自 Binance Vision，按 CC BY-NC-SA 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和币安没有关系。",
]
OWN_DEFECT = {
    "E1": "只测了中性网格（从空仓开始、上下对称）；只做多的现货网格、带止损的网格（邻近变体里有“出了区间就平仓重开”）没有单独测。",
    "E2": "只做多；做空的马丁格尔、按 ATR 设补仓间距的版本没有测。",
    "E3": "Tharp 原来用的是期货的日线和 10 天的 ATR；这里是 1 小时、14 根的 ATR，仓位按每笔风险 1 个单位、不复利。",
    "E4": "保本只看收盘是否到了 1R；用最高价触发的版本没有测。",
    "E5": "只测了两段（或三段）固定位置的止盈，没有测按移动止损平第二部分。",
    "E6": "加仓按固定的 ATR 间距、同样的数量；按资金比例加、金字塔式递减的加法没有测。",
}


def link(s, prefix):
    return s.replace("%sresults/", prefix + "results/").replace("%sdata/", prefix + "data/")


def numbers(i):
    o, r = g(i), E[i]
    if i in BOTS:
        rows = [("机器人个数", "—", "%s 个（每个季度币池里的 10 个币各开一个），2020-04 到 2026-10" % o["nq"]),
                ("扣成本后的收益", "隐含：稳定赚钱", "每天的组合收益年化 **{annual}**，t = {t}，夏普 {sharpe}".format(**o)),
                ("每个机器人（一个季度）", "—", "赚钱的 {qpos}；中位数 {qmed}；最差 {qworst}".format(**o)),
                ("和打乱 K 线顺序比", "隐含：震荡（来回走）是钱的来源", "打乱以后年化 {ctrl}；真实的超出 {edge}（t = {edge_t}）".format(**o)),
                ("样本外", "—", "2024 年起年化 {te}（t = {te_t}）".format(**o))]
    elif i == "E3":
        rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔），随机进场、随机方向".format(**o)),
                ("胜率 / 盈亏比", "—", "胜率 {win}；平均赚 {aw}R、平均亏 {al}R".format(**o)),
                ("每笔 R", "随机进场加 3 ATR 移动止损是赚钱的", "不扣成本 {gross}；成本 {cost}；扣成本后 **{mean}**（t = {t}）".format(**o)),
                ("和打乱 K 线顺序比", "—", "真实的毛 R {actual}，打乱以后 {ctrl}，超出 {edge}（t = {edge_t}）".format(**o)),
                ("样本外", "—", "2024 年起每笔 {te}R（t = {te_t}）".format(**o))]
    else:
        rows = [("随机进场的笔数", "—", "{n} 笔（每根在币池季度里的 K 线以 1/24 的概率进场，方向随机）".format(**o)),
                ("加上这个做法", "隐含：比不加好", "每笔净 R {rule}，胜率 {rwin}".format(**o)),
                ("不加", "—", "每笔净 R {base}，胜率 {bwin}".format(**o)),
                ("改进（加上 − 不加）", "—", "扣成本 **{imp}**R（t = {t}）；不扣成本 {gimp}R（t = {gt}）".format(**o)),
                ("样本外", "—", "2024 年起改进 {te}R（t = {te_t}）".format(**o))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    r = E[i]
    if i in BOTS:
        rows = ["年化 = 每天的组合收益的平均 × 365。每个季度重新放 1 份资金、不复利，所以亏损可以超过 100%。", "",
                "| 年份 | 年化收益 | 超出打乱 |", "|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s |" % (y, pc(v["annual"]), pc(r["yearly_edge"][y]["annual"])))
    elif i == "E3":
        rows = ["| 年份 | 笔数 | 每笔净 R | 超出打乱（毛 R） |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, n0(v["n"]), r3(v["mean"]), r3(v["edge"])))
    else:
        rows = ["| 年份 | 笔数 | 改进（每笔净 R） |", "|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s |" % (y, n0(v["n"]), r3(v["mean"])))
    return "\n".join(rows)


def method(i):
    if i in BOTS:
        return ("- 判定用的统计量：每天的组合收益（当天开着的机器人的日收益的平均），看年化和 t；再和同一批 K 线打乱顺序（每个季度一块，块里的 K 线随机重排，"
                "每个季度的总涨跌和每根 K 线的形状不变）以后的结果比，打乱 10 次取平均。通过要求两者都为正且 t ≥ %.1f。" % HURDLE)
    if i == "E3":
        return ("- 判定用的统计量：每笔的结果用 R 计（R 是初始止损的距离）。一是扣成本后的组合 t；二是同一批进场在打乱 K 线顺序以后的毛 R，看真实的比它好多少（打乱 10 次取平均）。"
                "通过要求两者都为正且 t ≥ %.1f。" % HURDLE)
    return "- 判定用的统计量：同一笔随机进场，“加上这个做法”的净 R 减去“不加”的净 R，按进场日加总，看平均值和 t。通过要求改进为正且 t ≥ %.1f，训练段、验证段都成立，邻近变体和压力测试也站得住。" % HURDLE


def entry_report(i):
    r, o = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十三轮事先登记的研究（仓位和执行），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", fill(ONE[i], i), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](../data/README.md)），2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。和第十轮到第十二轮是同一份数据。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《事先登记_第十三轮.md》](../事先登记_第十三轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价成交每边 0.10%，限价成交（格子、补仓单、止盈）每边 0.02%；资金费按小时折算。另做成本翻倍和一项“执行更差”的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         method(i), "",
         "## 实际数字", "", numbers(i), "", "分年度：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十三轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i], "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，明细在 [results/detail_%s.csv.gz](../results/detail_%s.csv.gz)，登记之外的诊断在 [results/diagnostics.txt](../results/diagnostics.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [link(d, "../") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 做法 | 组 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r, o = E[i], g(i)
        if i in BOTS:
            main, t, cmp_, ct = "年化 " + o["annual"], o["t"], "超出打乱 " + o["edge"], o["edge_t"]
        elif i == "E3":
            main, t, cmp_, ct = "每笔 " + o["mean"] + "R", o["t"], "超出打乱 " + o["edge"] + "R", o["edge_t"]
        else:
            main, t, cmp_, ct = "改进 " + o["imp"] + "R", o["t"], "不扣成本 " + o["gimp"] + "R", o["gt"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (r["no"], i, r["name"], r["group"], CONCL[i], main, t, cmp_, ct, FILE[i]))
    return "\n".join(rows)


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十三轮：仓位和执行（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "网格、马丁格尔、随机进场加移动止损、保本止损、分批止盈、浮盈加仓：6 个全部失败。网格在单边行情里大亏；马丁格尔赚的是上涨的行情，打乱 K 线顺序以后赚得更多；"
         "移动止损和浮盈加仓抓到了一点顺势延续，但付不起成本；保本止损、分批止盈只改变胜率，不改变每笔赚多少。", "",
         "## 原始声称", "",
         "- 作者 / 出处：网格和马丁格尔是交易所自带的机器人；随机进场加移动止损出自 Van K. Tharp《通向财务自由之路》（1998）；保本止损、分批止盈、浮盈加仓（海龟交易法）是交易课里的常见建议。",
         "- 声称的收益、回撤、样本外区间：一般只有说理、图例或挑选过的时段，没有扣成本、跨越不同行情的统计。",
         "- 声称使用的数据与成本假设：都没有成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：和第十轮到第十二轮相同。币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](data/README.md)），2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 6 个候选的规则和通过标准写进[《事先登记_第十三轮.md》](事先登记_第十三轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价成交每边 0.10%，限价成交（格子、补仓单、止盈）每边 0.02%，资金费按小时折算。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- **A 组（网格、马丁格尔、随机进场加移动止损）**：看扣成本后赚不赚钱，并和**同一批 K 线打乱顺序**的结果比。每个合约、每个季度一块，块里的 K 线随机重排，每根带着自己的形状（开盘 ÷ 上一根收盘、最高、最低、收盘 ÷ 开盘），"
         "每个季度的总涨跌不变。网格和摊平靠来回震荡赚钱，移动止损靠趋势延续赚钱；真实的结果和打乱的一样，就说明它没有利用到任何东西。打乱 10 次取平均。",
         "- **B 组（保本止损、分批止盈、浮盈加仓）**：同一批随机进场，比“加上这个做法”和“不加”的净 R 之差。前几轮已经看到进场位置没有作用，随机进场正好只看这个做法本身。",
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.38，取 t ≥ %.1f。" % (N_CUM, HURDLE),
         "- 自检（`selftest.py`）：截短数据后截止日 3 天以前的结果完全不变；打乱的价格可以按同一个排列一根一根重连出来、块末收盘价和真实的一样；不用 numpy、pandas 另写一遍 6 个候选，网格和马丁格尔每天的组合收益、E3–E6 每一笔的净 R 完全一致；"
         "安慰剂（拿一次打乱当“真实的”）：E3 的 t 平均约 0、标准差约 1，E1、E2 的日度 t 偏保守。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **网格在单边行情里大亏。** 年化 %s（t %s）。季度末价格还在 ±10%% 以内的只有 %s，这些季度中位数 %s；走出区间的季度中位数 %s，涨超过 50%% 的季度平均 %s。打乱顺序也亏（年化 %s），亏损主要来自每个季度的总涨跌。" % (
             D["E1"]["annual"], D["E1"]["t"], pu(Q1["inside"]), pc(Q1["inside_median"]), pc(Q1["outside_median"]), pc(Q1["up50_mean"], 0), D["E1"]["ctrl"]),
         "2. **马丁格尔赚的是上涨，不是摊平。** 年化 %s（t %s），打乱顺序以后 %s，反而更高。每一轮 %s 止盈，但 %s 的机器人到季度末还有没卖出的仓位，%s 是亏着平掉的；和币的季度涨跌的相关 %s，跌超过 30%% 的季度平均 %s。2024 年起年化 %s。" % (
             D["E2"]["annual"], D["E2"]["t"], D["E2"]["ctrl"], pu(E["E2"]["posthoc"]["cycles_tp"], 1), pu(E["E2"]["posthoc"]["ended_open"]), pu(E["E2"]["posthoc"]["ended_open_loss"]), tt(Q2["corr"]), pc(Q2["dn30_mean"], 0), D["E2"]["te"]),
         "3. **移动止损抓到一点顺势延续，付不起成本。** 每笔净 R %s（t %s）；比打乱的多 %sR（t %s），但打乱本身让顺势的出场吃亏；只翻转方向的对照下多 %sR（t %s，登记之外）。成本每笔 %sR。" % (
             D["E3"]["mean"], D["E3"]["t"], D["E3"]["edge"], D["E3"]["edge_t"], D["E3"]["fedge"], D["E3"]["ft"], D["E3"]["cost"]),
         "4. **保本止损、分批止盈只改变胜率。** 保本止损改进 %sR（t %s），胜率 %s → %s；分批止盈改进 %sR（t %s），胜率 %s → %s。" % (
             D["E4"]["imp"], D["E4"]["t"], D["E4"]["bwin"], D["E4"]["rwin"], D["E5"]["imp"], D["E5"]["t"], D["E5"]["bwin"], D["E5"]["rwin"]),
         "5. **浮盈加仓多赚的被成本吃光。** 不扣成本改进 %sR（t %s），扣成本后 %sR（t %s）；成本翻倍时 %sR。" % (D["E6"]["gimp"], D["E6"]["gt"], D["E6"]["imp"], D["E6"]["t"], D["E6"]["s1"]),
         "6. **邻近变体和压力测试都站不住。** 每一条的变体、压力测试见各自的档案；没有一条的变体全部为正。", "",
         "## 剩下的东西", "",
         "- 1 小时 K 线有一点顺势延续：移动止损比打乱的多 %sR（t %s），只翻转方向的对照下多 %sR（t %s）；浮盈加仓不扣成本多 %sR（t %s）。都付不起现在的成本。" % (
             D["E3"]["edge"], D["E3"]["edge_t"], D["E3"]["fedge"], D["E3"]["ft"], D["E6"]["gimp"], D["E6"]["gt"]),
         "- 网格和马丁格尔在真实顺序上比打乱的差，方向也一致：它们是逆势加仓（不过打乱本身对逆势的做法略有利，见已知缺陷）。", "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py          # 6 条全部，约 1 分钟；末尾一行是 “6 / 6 条和归档数字一致”", "py verify.py E1       # 只跑一条",
                                                  "py selftest.py        # 自检，约 4 分钟", "py tools/diagnostics.py   # 登记之外的诊断", "py download_data.py   # 可选：从 Binance Vision 重新下载 K 线（约 10 分钟）", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**仓位和执行：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。前几轮测的是“在哪里开单”，这一轮测“开了单以后怎么管”：网格、马丁格尔、随机进场加移动止损（Van Tharp），"
         "以及保本止损、分批止盈、浮盈加仓。数据和第十轮到第十二轮相同。" % len(IDS), "", overview(), "",
         "A 组和“同一批 K 线打乱顺序”的结果比；B 组用同一批随机进场，比“加上这个做法”和“不加”的差别。R：初始止损的距离。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十三轮.md](事先登记_第十三轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py E1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（打乱 K 线顺序、网格、马丁格尔、随机进场和各种出场）、`specs.py`（变体、压力测试、判定）、`pa_engine.py`（读数据、ATR、统计）、`tools/make_reports.py`",
         "- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。"
         "所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。"
         "这个仓库和币安没有关系，也没有得到币安的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "E1": "“网格在震荡里来回赚钱，不用判断方向”。规则：每个季度开始时，以开盘价为中心开一个中性网格，上下各 10 格、每格 1%，跌一格买一份、涨一格卖一份，出了区间不再挂单，季度末全部平仓。",
    "E2": "“马丁格尔胜率接近 100%”。规则：每个季度开一个只做多的机器人，每跌 2% 补一次仓、金额翻倍（最多 5 次），涨到均价上面 1.5% 全部卖出再开始新的一轮，没有止损，季度末全部平仓。",
    "E3": "“随机进场加 3 倍 ATR 的移动止损也能赚钱”（Van Tharp）。规则：随机时刻、随机方向进场，止损 3 个 ATR，每根收盘按“收盘价减 3 个 ATR”往有利方向移，没有止盈。",
    "E4": "“赚到 1R 就把止损移到保本”。规则：同一批随机进场，比较“止损 1 个 ATR、止盈 2R”和“收盘到了 1R 以后止损移到进场价”。",
    "E5": "“先平一半、剩下的让利润奔跑”。规则：同一批随机进场，比较“全部在 2R 止盈”和“一半在 1R、一半在 2R，第一半成交后止损移到进场价”。",
    "E6": "“大钱靠浮盈加仓”。规则：同一批随机进场，比较“1 份、止损 2 个 ATR、持有 96 根”和“每赚 1 个 ATR 加 1 份（最多 4 份），止损跟着移到最近一次加仓价减 2 个 ATR”。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十三轮事先登记的研究：仓位和执行（共用一个仓库）" % (first, last), "",
         "前几轮测的是“在哪里开单”，这一轮测“开了单以后怎么管”：网格、马丁格尔、随机进场加移动止损（Van Tharp），以及保本止损、分批止盈、浮盈加仓。数据和第十轮到第十二轮相同，规则和通过标准同样是事先登记的（[事先登记_第十三轮.md](%s事先登记_第十三轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。市价每边 0.10%%、限价每边 0.02%%，资金费照算。" % (N_CUM, HURDLE),
         "- A 组（网格、马丁格尔、移动止损）和**同一批 K 线打乱顺序**的结果比：每个季度的总涨跌、每根 K 线的形状不变，只去掉先后关系。B 组（保本止损、分批止盈、浮盈加仓）用同一批随机进场，比加和不加的差别。",
         "- 网格在单边行情里大亏；马丁格尔赚的是上涨，打乱顺序以后赚得更多；移动止损和浮盈加仓抓到一点顺势延续，但付不起成本；保本止损、分批止盈只改变胜率。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s for s in reasons(i)]
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第十三轮事先登记：仓位和执行", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (data.binance.vision), CC BY-NC-SA 4.0",
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], group=E[i]["group"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), fill(KEYNUM[i], i), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
