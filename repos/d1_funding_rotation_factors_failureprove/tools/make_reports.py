# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py tools/diagnostics.py）
合集总仓库 README 里 78–83 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "d1_funding_rotation_factors_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["H1", "H2", "H3", "H4", "H5", "H6"]
EVENT, PORT = ("H1", "H2", "H3", "H4"), ("H5", "H6")
N_REG, N_CUM, HURDLE = 6, 75, 3.5
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"H1": "negative_funding_long", "H2": "high_basis_short", "H3": "btc_lead_alt_catchup", "H4": "btc_alt_rotation",
        "H5": "low_beta_bab", "H6": "skewness_lottery"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"H1": "日线 · 负资金费做多", "H2": "日线 · 升水过高做空", "H3": "1 小时 · BTC 领涨、山寨补涨", "H4": "日线 · BTC 强势之后换山寨",
         "H5": "周度 · 低贝塔（Betting Against Beta）", "H6": "周度 · 偏度（彩票效应）"}
CONCL = {"H1": "确认失败（2024 年起没有了）", "H2": "确认失败（牛市里做空，还是亏）", "H3": "确认失败（落后的不补涨）",
         "H4": "确认失败（没有规律）", "H5": "确认失败（主要是拿着 BTC）", "H6": "确认失败（做空彩票币亏钱）"}

# ---------- 结论用到的方向，先核对 ----------
H1, H2, H3, H4, H5, H6 = (E[i] for i in IDS)
D1, D2, D5, D6 = DG["H1"], DG["H2"], DG["H5"], DG["H6"]
LUNA1 = [r for r in D1["by_symbol"] if r[0] == "LUNAUSDT"][0]
BNB1 = [r for r in D1["by_symbol"] if r[0] == "BNBUSDT"][0]
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert 0 < H1["all"]["mean"] and H1["all"]["t"] < 2 and H1["edge"]["mean"] > 0 and H1["edge_train"]["mean"] > 0.01 and abs(H1["edge_test"]["mean"]) < 0.005
assert H1["test"]["mean"] < 0 < H1["train"]["mean"] and all(v["mean"] > 0 for v in H1["variants"].values())
assert sum(v["t"] >= 1.5 for v in H1["variants"].values()) == 2 and H1["all"]["fund"] < 0 and BNB1 == D1["by_symbol"][0]
assert H1["yearly"]["2022"]["n"] == max(v["n"] for v in H1["yearly"].values()) and H1["yearly"]["2022"]["mean"] < 0 and LUNA1[2] < -0.03
assert H2["all"]["mean"] < 0 and H2["edge"]["ctrl"] < H2["edge"]["actual"] < 0 and H2["all"]["early"] == 1 and D2["rest"]["net"] < H2["all"]["mean"]
assert H2["all"]["fund"] < 0 and H2["yearly"]["2020"]["n"] + H2["yearly"]["2021"]["n"] > 0.9 * H2["all"]["n"] and D2["early"][0][3] > 0.9
assert H3["all"]["mean"] < 0 and H3["edge"]["mean"] < 0 and abs(H3["long"]["mean"]) < 0.001 and H3["short"]["mean"] < 0 and H3["variants"]["2% 和 2 个百分点"]["t"] < -3
assert abs(H4["all"]["mean"]) < 0.002 and H4["long"]["mean"] > 0 > H4["short"]["mean"] and H4["train"]["mean"] < 0 < H4["test"]["mean"]
assert sum(v["mean"] < 0 for v in H4["variants"].values()) == 3
assert 0 < H5["all"]["annual"] and H5["all"]["t"] < 2 and D5["net_long"] > 0.3 and D5["in_long"]["BTCUSDT"] > 0.9 and D5["vs_both"]["t"] < 1
assert abs(H5["variants"]["多空等额"]["annual"]) < 0.02 and H5["edge"]["t"] < HURDLE and H5["edge_gross"]["t"] < 2
assert H6["all"]["annual"] < 0 and H6["edge"]["annual"] < 0 and sorted(y for y, v in H6["yearly"].items() if v["annual"] > 0) == ["2022", "2025"]
assert all(v["annual"] < 0 for v in H6["variants"].values())

SRC = {
    "H1": "加密货币的永续合约每 8 小时结算一次资金费：多头比空头多时多头付钱，反过来空头付钱。常见的说法是：资金费很负说明空头太拥挤，接下来容易被“挤空”，是做多的机会。",
    "H2": "永续合约比现货贵（升水、基差为正）说明多头愿意多付钱，常被当作市场过热的信号。常见的说法是：升水过高之后容易回调，可以做空（同时还能收资金费）。",
    "H3": "“BTC 先涨，山寨跟着补涨”（领跌时山寨跟着补跌）是很常见的市场说法：资金先进 BTC，再轮到山寨。",
    "H4": "“山寨季”的说法：BTC 一段时间涨得比山寨多（市占率上升）之后，资金会轮动到山寨；山寨涨得多了以后又会轮回 BTC。",
    "H5": "Frazzini 和 Pedersen 的“Betting Against Beta”（Journal of Financial Economics，2014）：低贝塔的资产风险调整后的收益更好；做多低贝塔、做空高贝塔，并按贝塔调整仓位让组合的贝塔为 0（BAB 因子）。也有研究说加密货币里有同样的现象。",
    "H6": "偏度和“彩票效应”：投资者喜欢像彩票一样可能暴涨的资产，把它们买贵了（Barberis 和 Huang，2008；Bali、Cakici 和 Whitelaw 的 MAX 效应，2011）。所以过去偏度高、单日涨幅大的资产以后表现差。也有研究说加密货币里有同样的现象。",
}
CLAIMED = {
    "H1": "一般只给几个挤空的例子，没有扣成本、跨越不同行情、和随手进场比的统计。",
    "H2": "一般只给几个回调的例子，没有扣成本、跨越不同行情的统计。",
    "H3": "一般只有说理和几个例子，没有统计。",
    "H4": "一般只有说理和几次“山寨季”的例子，没有扣成本的统计。",
    "H5": "在股票（以及其他资产）里 BAB 因子有正的风险调整收益；加密货币的研究样本短、币多、成本另算。",
    "H6": "在股票里，过去偏度高、最大单日涨幅（MAX）大的股票，下一个月表现差；加密货币的研究样本短、币多、成本另算。",
}
CLAIMDATA = {
    "H1": "没有成本假设。", "H2": "没有成本假设。", "H3": "没有成本假设。", "H4": "没有成本假设。",
    "H5": "论文用的是股票的月度数据、几千只股票，成本另算。", "H6": "论文用的是股票的月度数据、几千只股票，成本另算。",
}
RULE = {
    "H1": "某个币某天的资金费（当天各次结算加总）≤ −0.03%（平均每次结算 −0.01% 以下），当天收盘做多永续合约，拿 3 天（第 3 天收盘平仓）。同一个币有持仓时不看新信号。",
    "H2": "基差 = 永续合约收盘价 ÷ 现货收盘价 − 1（同一天的 UTC 收盘）。某天基差 ≥ +0.15%，当天收盘做空永续合约，拿 3 天。基差的绝对值超过 5% 的当成数据异常，不发信号。",
    "H3": "1 小时 K 线。币池里 BTC 以外的币，某根收盘时：BTC 过去 24 小时涨了至少 3%，这个币同期比 BTC 少涨至少 3 个百分点 → 下一根开盘做多，拿 24 根；"
          "BTC 跌了至少 3%，这个币比 BTC 多涨（少跌）至少 3 个百分点 → 做空（补跌）。",
    "H4": "日线。山寨篮子 = 当季币池里 BTC 以外的币（等额）。某天收盘时，篮子过去 30 天的平均涨幅减去 BTC 的涨幅 ≤ −15%（BTC 多涨了 15 个百分点以上）→ 做多篮子、做空 BTC，各 1 份，拿 7 天；"
          "≥ +15% → 反过来。篮子在进场时定下，拿着期间不换。",
    "H5": "每周日收盘调仓。当季币池的 10 个币里，用过去 60 天的日收益算每个币对“市场”（这 10 个币每天收益的平均）的贝塔。做多贝塔最低的 3 个、做空最高的 3 个，"
          "多头每个币的仓位是 1 ÷（3 × 多头的平均贝塔），空头是 1 ÷（3 × 空头的平均贝塔），再一起缩放到总仓位 1（组合的事前贝塔为 0）。",
    "H6": "每周日收盘调仓。当季币池的 10 个币里，用过去 30 天的日收益算偏度。做多偏度最低的 3 个、做空最高的 3 个，每个 1/6。",
}
CTRL = {
    "H1": "随手进场：同一个币、同样做多、同样拿 3 天，进场日从真实进场前后 30 天里随机抽 20 次（去掉前后 3 天，只抽在币池里、拿满 3 天的日子）",
    "H2": "随手进场：同一个币、同样做空、同样拿 3 天，进场日从前后 30 天里随机抽 20 次（去掉前后 3 天）",
    "H3": "随手进场：同一个币、同一个方向、同样拿 24 根，进场那一根从前后 30 天里随机抽 20 次（去掉前后 48 根）",
    "H4": "随手进场：同一种组合（对照那一天的山寨篮子和 BTC）、同一个方向、同样拿 7 天，进场日从前后 90 天里随机抽 20 次（去掉前后 7 天）",
    "H5": "随手选币：每周从同样的币里随机选 3 个做多、3 个做空，同样按贝塔加权，20 次",
    "H6": "随手选币：每周从同样的币里随机选 3 个做多、3 个做空，等额，20 次",
}


def g(i):
    r = E[i]
    a, e = r["all"], r["edge"]
    o = {}
    if i in EVENT:
        o.update(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=pa(a["avg_win"]), al=pa(a["avg_loss"]), gross=pc(a["mean_gross"]), cost=pa(a["cost"]),
                 frecv=pa(a["fund"]), mean=pc(a["mean"]), loss=pa(a["mean"]), t=tt(a["t"]), ctrl=pc(e["ctrl"]), actual=pc(e["actual"]), edge=pc(e["mean"]), edge_t=tt(e["t"]),
                 etr=pc(r["edge_train"]["mean"]), etr_t=tt(r["edge_train"]["t"]), ete=pc(r["edge_test"]["mean"]), ete_t=tt(r["edge_test"]["t"]),
                 tr=pc(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=pc(r["test"]["mean"]), te_t=tt(r["test"]["t"]), n_tr=n0(r["train"]["n"]), n_te=n0(r["test"]["n"]),
                 zc=pc(r["other"]["零成本"]["mean"]), zc_t=tt(r["other"]["零成本"]["t"]), ln=n0(r["long"]["n"]), sn=n0(r["short"]["n"]),
                 lm=pc(r["long"]["mean"]) if r["long"]["n"] else "—", sm=pc(r["short"]["mean"]) if r["short"]["n"] else "—", early=a["early"])
        key, fmt = "mean", pc
    else:
        o.update(annual=pc(a["annual"], 1), t=tt(a["t"]), sharpe=tt(a["sharpe"]), mdd=pc(a["mdd"], 0), gross=pc(r["gross"]["annual"], 1), ctrl=pc(r["ctrl"]["annual"], 1),
                 edge=pc(e["annual"], 1), edge_t=tt(e["t"]), gedge=pc(r["edge_gross"]["annual"], 1), gedge_t=tt(r["edge_gross"]["t"]),
                 ccost=pa(r["ctrl_gross"]["annual"] - r["ctrl"]["annual"], 1), turn="%.2f" % r["info"]["turnover"], fund=pc(r["info"]["fund_per_year"], 1),
                 tr=pc(r["train"]["annual"], 1), tr_t=tt(r["train"]["t"]), te=pc(r["test"]["annual"], 1), te_t=tt(r["test"]["t"]),
                 etr=pc(r["edge_train"]["annual"], 1), ete=pc(r["edge_test"]["annual"], 1), zc=pc(r["other"]["零成本"]["annual"], 1), zc_t=tt(r["other"]["零成本"]["t"]))
        key, fmt = "annual", (lambda x: pc(x, 1))
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, fmt(v[key]), tt(v["t"])
        o["v%dn" % k] = n0(v["n"]) if i in EVENT else ""
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    if i == "H1":
        y = r["yearly"]["2022"]
        o.update(n22=n0(y["n"]), m22=pc(y["mean"]), nluna=LUNA1[1], mluna=pc(LUNA1[2]), no22=pc(D1["no2022"]["net"]), no22_t=tt(D1["no2022"]["t"]),
                 no22e=pc(D1["no2022"]["edge"]), no22e_t=tt(D1["no2022"]["edge_t"]), nbnb=BNB1[1], pbnb=pu(BNB1[1] / a["n"]), mbnb=pc(BNB1[2]),
                 m25=pc(r["yearly"]["2025"]["mean"]))
    if i == "H2":
        o.update(nbull=n0(r["yearly"]["2020"]["n"] + r["yearly"]["2021"]["n"]), luna_d=D2["early"][0][1], luna_x=D2["early"][0][2], luna_r=pc(D2["early"][0][3], 1),
                 rest=pc(D2["rest"]["net"]), rest_t=tt(D2["rest"]["t"]))
    if i == "H5":
        o.update(netlong=pu(D5["net_long"]), btc_in=pu(D5["in_long"]["BTCUSDT"]), alpha=pc(D5["vs_both"]["alpha"], 1), alpha_t=tt(D5["vs_both"]["t"]),
                 alpha_m=pc(D5["vs_mkt"]["alpha"], 1), alpha_mt=tt(D5["vs_mkt"]["t"]), dn=pc(r["variants"]["多空等额"]["annual"], 1), dn_t=tt(r["variants"]["多空等额"]["t"]))
    return o


VAR_E = "{v1lab} {v1n} 笔 {v1}（t {v1t}），{v2lab} {v2n} 笔 {v2}（t {v2t}），{v3lab} {v3n} 笔 {v3}（t {v3t}），{v4lab} {v4n} 笔 {v4}（t {v4t}）"
VAR_P = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o = g(i)
    if i == "H1":
        return ["**扣成本后每笔 {mean}，不显著（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}、亏 {al}。不扣成本每笔 {gross}（其中平均收到 {frecv} 的资金费），成本 {cost}。".format(**o),
                "**比随手进场好，但只在 2024 年以前。** 同一个币、同样做多 3 天，随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）。训练段超出 {etr}（t {etr_t}），验证段只有 {ete}（t {ete_t}）。".format(**o),
                "**验证段不赚钱。** 训练段每笔 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。2022 年笔数最多（{n22} 笔，熊市里资金费常常是负的），每笔 {m22}，其中 LUNA 的 {nluna} 笔平均 {mluna}；2025 年每笔 {m25}。拿掉 2022 年，每笔 {no22}（t {no22_t}，登记之外）。".format(**o),
                ("**邻近变体都为正，但只有两个 t 过 1.5。** " + VAR_E + "；压力测试 " + STR + "。").format(**o),
                "**集中在少数几个币。** BNB 一个币就有 {nbnb} 笔（{pbnb}），每笔 {mbnb}。".format(**o)]
    if i == "H2":
        return ["**扣成本后每笔亏 {loss}（t {t}）。** {n} 笔，胜率 {win}，平均赚 {aw}、亏 {al}；不扣成本每笔 {gross}（其中平均收到 {frecv} 的资金费），收到的资金费抵不过价格继续涨。".format(**o),
                "**亏得比随手做空少，差别不显著。** {nbull} 笔在 2020–2021 年（基差 ≥ +0.15% 几乎只在那时的牛市里出现），这时随手做空 3 天平均 {ctrl}，升水信号做空 {actual}，超出 {edge}（t {edge_t}）。".format(**o),
                "**唯一的一大笔是 LUNA。** {luna_d} 收盘做空，合约 {luna_x} 之后停止交易，在最后一个收盘价平仓，{luna_r}；拿掉这一笔，每笔 {rest}（t {rest_t}，登记之外）。".format(**o),
                "**两段都亏。** 训练段每笔 {tr}（t {tr_t}），验证段 {te}（t {te_t}，只有 {n_te} 笔）。".format(**o),
                ("**邻近变体、压力测试全是负的。** " + VAR_E + "；" + STR + "。").format(**o)]
    if i == "H3":
        return ["**扣成本后每笔亏 {loss}（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}、亏 {al}；不扣成本每笔 {gross}，成本 {cost}。".format(**o),
                "**比随手进场还差，落后的不补涨。** 同一个币、同一个方向、同样拿 24 根，随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）。做多（补涨）{ln} 笔扣成本后每笔 {lm}，做空（补跌）{sn} 笔 {sm}。".format(**o),
                ("**门槛放宽以后显著地亏。** " + VAR_E + "。").format(**o),
                ("**两段都亏，压力测试也是负的。** 训练段每笔 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；" + STR + "。").format(**o)]
    if i == "H4":
        return ["**每笔接近 0。** {n} 笔（每年约 {npy} 笔），扣成本后每笔 {mean}（t {t}）；两条腿的成本每笔 {cost}，不扣成本 {gross}。".format(**o),
                "**和随手进场比，差别不显著。** 同一种组合、同一个方向、同样拿 7 天，随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）。".format(**o),
                "**两个方向一正一负，两段也一正一负。** 做多篮子（BTC 多涨了 15 个百分点以后）{ln} 笔每笔 {lm}，反过来 {sn} 笔 {sm}；训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。".format(**o),
                ("**邻近变体大多为负。** " + VAR_E + "；压力测试 " + STR + "。").format(**o)]
    if i == "H5":
        return ["**扣成本后年化 {annual}，不显著（t {t}）。** 夏普 {sharpe}，累计最大回撤 {mdd}（按天相加）；平均每次调仓换手 {turn}。训练段年化 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。".format(**o),
                "**主要是拿着 BTC。** 按贝塔加权以后，组合平均净多头 {netlong}（多头仓位减空头仓位），BTC 在 {btc_in} 的周里在多头那边。把每天的收益对市场（当季 10 个币的平均）和 BTC 回归，截距只剩年化 {alpha}（t {alpha_t}，登记之外）；同样的选币改成多空等额，年化 {dn}（t {dn_t}）。".format(**o),
                "**和随手选币比，不过门槛。** 20 个随机组合（同样按贝塔加权）年化 {ctrl}，超出 {edge}（t {edge_t}）。随机组合每周全换，手续费每年约 {ccost}；不扣手续费，超出 {gedge}（t {gedge_t}）。".format(**o),
                ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    return ["**扣成本后年化 {annual}（t {t}）。** 夏普 {sharpe}，累计最大回撤 {mdd}（按天相加，不复利）；平均每次调仓换手 {turn}。".format(**o),
            "**做空“彩票”币亏钱。** 偏度最高的币（暴涨过的）之后没有变差。和随手选币比，超出 {edge}（t {edge_t}）；只有 2022、2025 年为正。".format(**o),
            "**两段都亏。** 训练段年化 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。".format(**o),
            ("**邻近变体、压力测试全是负的。** " + VAR_P + "；" + STR + "。").format(**o)]


LEFT = {
    "H1": "负资金费做多在 2024 年以前比随手进场好（训练段每笔超出 {etr}），之后基本没有了。按登记的标准是失败；以后如果再出现，需要重新登记、从头检验。",
    "H2": "没有。升水高的时候做空，只是比牛市里随手做空亏得少一点。",
    "H3": "反过来的方向（落后的继续落后）在门槛放宽时显著，但这是登记之外的方向，而且扣成本以后也不一定赚钱。",
    "H4": "没有。",
    "H5": "没有独立于“拿着 BTC”的东西。",
    "H6": "没有。",
}
ONE = {
    "H1": "扣成本后每笔 {mean}（t {t}），不显著。超出随手进场 {edge}（t {edge_t}），但几乎全在 2024 年以前：验证段每笔 {te}，超出随手进场只有 {ete}。",
    "H2": "扣成本后每笔亏 {loss}（t {t}）。升水高的时候多在牛市，这时随手做空亏得更多（{ctrl}）；超出 {edge}（t {edge_t}），不显著。",
    "H3": "扣成本后每笔亏 {loss}（t {t}），比随手进场还差 {edge}（t {edge_t}）：落后于 BTC 的山寨没有补涨。",
    "H4": "扣成本后每笔 {mean}（t {t}）。两个方向一正一负，训练段、验证段也一正一负，没有规律。",
    "H5": "扣成本后年化 {annual}（t {t}），不显著；按贝塔加权以后组合平均净多头 {netlong}，主要是拿着 BTC。对市场和 BTC 回归后，截距只剩 {alpha}（t {alpha_t}）。",
    "H6": "扣成本后年化 {annual}（t {t}）。做空偏度最高（暴涨过）的币亏钱，加密货币里没有“彩票效应”。",
}
KEYNUM = {
    "H1": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}（t {edge_t}），验证段只有 {ete}",
    "H2": "每笔净 **{mean}**，t {t}；随手做空更亏（{ctrl}）；拿掉 LUNA 那一笔是 {rest}",
    "H3": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}（t {edge_t}），落后的没有补涨",
    "H4": "每笔净 **{mean}**，t {t}；做多篮子 {lm}，反过来 {sm}",
    "H5": "年化 **{annual}**，t {t}；平均净多头 {netlong}，对市场和 BTC 回归后截距 {alpha}（t {alpha_t}）",
    "H6": "年化 **{annual}**，t {t}；超出随手选币 {edge}（t {edge_t}）",
}
DEFECTS = [
    "日线只有收盘价（H3 是 1 小时 K 线），进出场都按收盘价（H3 按开盘价进、收盘价出）成交，没有滑点；成本每边 0.10%。资金费按天加总（H3 按小时平摊）。",
    "事件类每笔记 1 份资金、不复利，不同的币可以同时持有；每天的组合收益是当天平仓的各笔相加，不是一笔资金的收益率。",
    "币池每个季度只有 10 个币，H5、H6 每边只有 3 个币，噪声很大；股票里的研究用的是几千只股票。",
    "合约中途停止交易时（只有 LUNA 在 2022-05-12 之后），真实交易在最后一个有价格的收盘平仓，真实的结算价可能不同；对照只抽能拿满的时刻。",
    "安慰剂显示，H1、H2“超出随手进场”的 t 偏保守（标准差 0.79、0.62）：同一个币的对照从重叠的窗口里抽，离得远的进场日收益负相关，Newey-West（滞后 10 天）没有算进去。",
    "登记第 7 节说基差超过 ±5% 的有 LUNA、SOL、XRP、BCH 各一天，其实币池里只有 3 天（BCH 那天是 −3.6%）；规则（超过 5% 不发信号）不受影响。",
    "登记第 1 节说日线来自 Binance Vision；其实分析时读的是第一轮从币安公开接口下载的快照。仓库里的日线和资金费是从 Binance Vision 重新合成的，和快照比只有 2020 年以前 BTC、ETH、BCH 的合约价格（数据站没有）和 2026-10-31 的资金费（少一次结算）不一样，6 条的判定和报告里的数字都不变（见 [data/README.md](%sdata/README.md)）。",
    "写登记的时候已经知道前几轮的结果（第一轮的资金费多空、多 BTC 空山寨都失败了）；数据、币池和第十轮到第十三轮相同。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据来自 Binance Vision，按 CC BY-NC-SA 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和币安没有关系。",
]
OWN_DEFECT = {
    "H1": "只看当天资金费的总和，没有用持仓量、资金费的变化；只做多。",
    "H2": "基差用的是日收盘价（现货和永续同一时刻），不是标记价格、指数价格或季度合约；只做空。",
    "H3": "只看 BTC 和单个山寨 24 小时的涨跌差，没有用成交量，也没有用 ETH 当领涨。",
    "H4": "用币池里 10 个币的价格涨幅代替 BTC 市占率；篮子等额，拿着期间不换。",
    "H5": "贝塔是对币池 10 个币的平均算的，不是对整个市场；按贝塔加权以后组合事后是净多头。只测了 10 个币里选 3 个。",
    "H6": "偏度用 30 天的日收益；没有用日内数据，也没有在更多的币里测。",
}


def link(s, prefix):
    return s.replace("%sdata/", prefix + "data/")


def numbers(i):
    o, r = g(i), E[i]
    if i in EVENT:
        rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔），2020-04 到 2026-10".format(**o)),
                ("胜率 / 平均盈亏", "—", "胜率 {win}；平均赚 {aw}、平均亏 {al}".format(**o)),
                ("每笔收益", "隐含：信号之后有方向", "不扣成本 {gross}；成本 {cost}；扣成本后 **{mean}**（t = {t}）".format(**o)),
                ("和随手进场比", "—", "随手进场 {ctrl}，真实的 {actual}，超出 {edge}（t = {edge_t}）".format(**o)),
                ("样本外", "—", "2024 年起每笔 {te}（t = {te_t}），超出随手进场 {ete}".format(**o))]
    else:
        rows = [("组合", "—", "每周日调仓，多空各 3 个币，总仓位 1；%s 周" % n0(DG[i]["weeks"])),
                ("扣成本后的收益", "风险调整后的收益为正" if i == "H5" else "做多低偏度、做空高偏度赚钱", "年化 **{annual}**，t = {t}，夏普 {sharpe}".format(**o)),
                ("和随手选币比", "—", "随机组合年化 {ctrl}；超出 {edge}（t = {edge_t}）；不扣手续费的超出 {gedge}（t = {gedge_t}）".format(**o)),
                ("样本外", "—", "2024 年起年化 {te}（t = {te_t}）".format(**o))]
        if i == "H5":
            rows.insert(2, ("对市场和 BTC 回归的截距", "—", "年化 {alpha}（t = {alpha_t}）；平均净多头 {netlong}".format(**o)))
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    r = E[i]
    if i in EVENT:
        rows = ["| 年份 | 笔数 | 每笔净收益 | 超出随手进场（不扣成本） |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, n0(v["n"]), pc(v["mean"]), pc(v["edge"])))
    else:
        rows = ["年化 = 每天的组合收益的平均 × 365（按天相加，不复利）。", "", "| 年份 | 年化收益 | 超出随手选币 |", "|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s |" % (y, pc(v["annual"], 1), pc(v["edge"], 1)))
    return "\n".join(rows)


def method(i):
    if i in EVENT:
        return ("- 判定用的统计量：每笔的净收益（方向 × 价格涨跌 − 资金费 − 两边成本），按平仓日加总成每天的组合收益，看 t（Newey-West，滞后 10 天）；"
                "再和%s比，超出的部分（不扣手续费）按进场日加总看 t。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE))
    return ("- 判定用的统计量：每天的组合收益（扣成本和资金费），看年化和 t（Newey-West，滞后 10 天）；再和%s比，看每天的差。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE))


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十四轮事先登记的研究（资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安现货和 U 本位永续合约的日收盘价、日资金费%s（来自币安官方数据站 Binance Vision，CC BY-NC-SA 4.0，见 [data/README.md](../data/README.md)），"
         "2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。" % ("，以及 1 小时 K 线" if i == "H3" else ""),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《事先登记_第十四轮.md》](../事先登记_第十四轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价）；资金费照算（做多在资金费为正时付钱）。另做成本翻倍和晚一步执行两项压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         method(i), "",
         "## 实际数字", "", numbers(i), "", "分年度：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十四轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**g(i)), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，明细在 [results/detail_%s.csv.gz](../results/detail_%s.csv.gz)，登记之外的诊断在 [results/diagnostics.txt](../results/diagnostics.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [link(d, "../") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |", "|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r, o = E[i], g(i)
        if i in EVENT:
            main, t, cmp_, ct = "每笔 " + o["mean"], o["t"], "超出随手进场 " + o["edge"], o["edge_t"]
        else:
            main, t, cmp_, ct = "年化 " + o["annual"], o["t"], "超出随手选币 " + o["edge"], o["edge_t"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (r["no"], i, r["name"], CONCL[i], main, t, cmp_, ct, FILE[i]))
    return "\n".join(rows)


METHOD_COMMON = [
    "- 数据来源与区间：币安现货和 U 本位永续合约的日收盘价、日资金费（第一轮的数据，仓库里的文件从币安官方数据站 Binance Vision 重新合成），以及第十轮到第十三轮的 1 小时 K 线（H3 用），"
    "CC BY-NC-SA 4.0，见 [data/README.md](data/README.md)；2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 6 个候选的规则和通过标准写进[《事先登记_第十四轮.md》](事先登记_第十四轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
    "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价），资金费照算；周度组合按换手算成本。",
    "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
    "- **事件类（H1–H4）**：信号出现就开一笔，每笔 1 份资金。和**随手进场**比：同一个币（H4 是同一种组合）、同一个方向、同样拿多久，进场时刻从真实进场前后 30 天（H4 是 90 天）里随机抽 20 次，"
    "去掉和真实交易重叠的那一段，只抽在币池里、拿满所需数据的时刻。看不扣手续费的超出部分。",
    "- **周度组合（H5、H6）**：每周日收盘调仓，多空各 3 个币，总仓位 1。和**随手选币**比：每周从同样的币里随机选 3 个做多、3 个做空（H5 同样按贝塔加权），20 次。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.40，取 t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、组合收益完全不变；不用 numpy、pandas 另写一遍 6 个候选，每一笔（连同 20 笔对照的平均）和每天的组合收益都一致；"
    "每一笔都满足登记的信号条件、对照都在登记的范围里；安慰剂（拿一笔随手进场或一个随机组合当“真实的”）：t 的平均在 0 附近，H1、H2 偏保守。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十四轮：资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "负资金费做多、升水过高做空、BTC 领涨山寨补涨、BTC 强势之后换山寨、低贝塔、偏度：6 个全部失败。负资金费做多在 2024 年以前比随手进场好，之后没有了；"
         "升水高的时候做空只是比牛市里随手做空亏得少；落后于 BTC 的山寨不补涨；轮动没有规律；低贝塔的收益主要来自拿着 BTC；做空“彩票”币亏钱。", "",
         "## 原始声称", "",
         "- 作者 / 出处：资金费、基差、BTC 和山寨的轮动是加密货币交易里的常见说法；低贝塔来自 Frazzini 和 Pedersen 的“Betting Against Beta”（2014）；偏度和 MAX 效应来自 Barberis 和 Huang（2008）、Bali、Cakici 和 Whitelaw（2011）。",
         "- 声称的收益、回撤、样本外区间：交易说法一般只有例子；两个因子在股票里有长期的统计，加密货币里的研究样本短、成本另算。",
         "- 声称使用的数据与成本假设：交易说法都没有成本假设；论文用股票的月度数据。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **负资金费做多：2024 年起没有了。** 每笔 %s（t %s）；超出随手进场 %s（t %s），其中训练段 %s，验证段只有 %s；验证段扣成本后 %s。" % (
             D["H1"]["mean"], D["H1"]["t"], D["H1"]["edge"], D["H1"]["edge_t"], D["H1"]["etr"], D["H1"]["ete"], D["H1"]["te"]),
         "2. **升水过高做空：牛市里做空，还是亏。** 每笔 %s（t %s）；%s 笔在 2020–2021 年，这时随手做空平均 %s，超出 %s（t %s）。拿掉 LUNA 下架前的一笔（%s），每笔 %s。" % (
             D["H2"]["mean"], D["H2"]["t"], D["H2"]["nbull"], D["H2"]["ctrl"], D["H2"]["edge"], D["H2"]["edge_t"], D["H2"]["luna_r"], D["H2"]["rest"]),
         "3. **BTC 领涨、山寨补涨：落后的不补涨。** 每笔 %s（t %s），超出随手进场 %s（t %s）；门槛放宽到 2%% 和 2 个百分点时每笔 %s（t %s）。" % (
             D["H3"]["mean"], D["H3"]["t"], D["H3"]["edge"], D["H3"]["edge_t"], D["H3"]["v2"], D["H3"]["v2t"]),
         "4. **BTC 强势之后换山寨：没有规律。** 每笔 %s（t %s）；做多篮子 %s、反过来 %s；训练段 %s，验证段 %s。" % (
             D["H4"]["mean"], D["H4"]["t"], D["H4"]["lm"], D["H4"]["sm"], D["H4"]["tr"], D["H4"]["te"]),
         "5. **低贝塔：主要是拿着 BTC。** 年化 %s（t %s）；平均净多头 %s，BTC 在 %s 的周里在多头；对市场和 BTC 回归后截距 %s（t %s）；多空等额 %s。" % (
             D["H5"]["annual"], D["H5"]["t"], D["H5"]["netlong"], D["H5"]["btc_in"], D["H5"]["alpha"], D["H5"]["alpha_t"], D["H5"]["dn"]),
         "6. **偏度：做空“彩票”币亏钱。** 年化 %s（t %s），超出随手选币 %s（t %s）；用 MAX 代替偏度 %s。" % (
             D["H6"]["annual"], D["H6"]["t"], D["H6"]["edge"], D["H6"]["edge_t"], D["H6"]["v1"]), "",
         "## 剩下的东西", "",
         "- 负资金费做多在 2024 年以前比随手进场好（训练段每笔超出 %s），之后基本没有了。" % D["H1"]["etr"],
         "- 落后于 BTC 的山寨继续落后（H3 放宽门槛时显著为负），这是登记之外的反方向。", "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py          # 6 条全部，不到 1 分钟；末尾一行是 “6 / 6 条和归档数字一致”", "py verify.py H1       # 只跑一条",
                                                  "py selftest.py        # 自检，约 1 分钟", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_daily.py  # 可选：从 Binance Vision 重新下载日线和资金费（约 40 分钟）", "py download_data.py   # 可选：重新下载 1 小时 K 线（约 10 分钟）", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。前四个是事件（信号出现就开一笔），和“随手进场”比；后两个是每周调仓的多空组合，和“随手选币”比。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十四轮.md](事先登记_第十四轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，不到 1 分钟）；单条用 `py verify.py H1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（日线的事件、1 小时的领涨补涨、周度组合、随手进场和随手选币）、`specs.py`（变体、压力测试、判定）、`pa_engine.py`（读 1 小时数据、统计）、`tools/make_reports.py`",
         "- 数据：`data/daily/`（48 个合约和对应现货的日收盘价）、`data/funding_daily.csv`（日资金费）、`data/h1/`（1 小时 K 线）；`download_daily.py`、`download_data.py` 可以从 Binance Vision 重新下载", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "数据来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。"
         "所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节（包括资金费里有一次结算的来源）见 [data/README.md](data/README.md)。"
         "这个仓库和币安没有关系，也没有得到币安的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "H1": "“资金费很负说明空头太拥挤，会被挤空”。规则：某个币当天的资金费合计 ≤ −0.03%，当天收盘做多永续合约，拿 3 天。",
    "H2": "“永续合约升水过高说明市场过热”。规则：永续收盘价比现货高 0.15% 以上（不到 5%），当天收盘做空，拿 3 天。",
    "H3": "“BTC 先涨，山寨跟着补涨”。规则（1 小时）：BTC 24 小时涨了 3% 以上、某个山寨落后 3 个百分点以上，下一根做多这个山寨，拿 24 根；领跌时反过来做空。",
    "H4": "“BTC 涨得多了以后，资金轮动到山寨”。规则：山寨篮子 30 天的平均涨幅比 BTC 少 15 个百分点以上，做多篮子、做空 BTC，拿 7 天；多 15 个百分点以上时反过来。",
    "H5": "“低贝塔的资产风险调整后更好”（Frazzini 和 Pedersen，2014）。规则：每周按 60 天的贝塔，做多最低的 3 个币、做空最高的 3 个，按贝塔加权让组合的事前贝塔为 0。",
    "H6": "“像彩票的资产被买贵了”（偏度、MAX 效应）。规则：每周按 30 天日收益的偏度，做多最低的 3 个币、做空最高的 3 个，等额。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十四轮事先登记的研究：资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度（共用一个仓库）" % (first, last), "",
         "清单上还没测的三个方向：资金费和基差的极端值（负资金费做多、升水过高做空），BTC 和山寨的轮动（领涨补涨、相对强势之后换山寨），以及两个没测过的横截面因子（低贝塔、偏度）。"
         "规则和通过标准同样是事先登记的（[事先登记_第十四轮.md](%s事先登记_第十四轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安现货和 U 本位永续的日线、日资金费，H3 用 1 小时 K 线；每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。每边成本 0.10%%，资金费照算。" % (N_CUM, HURDLE),
         "- 前四个是事件，和**随手进场**比（同一个币、同一个方向、同样拿多久，进场时刻在前后 30 天里随机抽）；后两个是周度多空组合，和**随手选币**比。",
         "- 负资金费做多在 2024 年以前比随手进场好，之后没有了；升水高时做空只是比随手做空亏得少；落后于 BTC 的山寨不补涨；轮动没有规律；低贝塔的收益主要来自拿着 BTC；做空“彩票”币亏钱。",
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
    json.dump(dict(study="第十四轮事先登记：资金费和基差的极端值、BTC 和山寨的轮动、低贝塔和偏度", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (data.binance.vision), CC BY-NC-SA 4.0",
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
