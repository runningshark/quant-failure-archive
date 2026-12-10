# -*- coding: utf-8 -*-
"""
生成 reports/ 下 5 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 99–103 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "resid_mom_usdt_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["X1", "X2", "X3", "E1", "E2"]
EVENT, PORT = ("E1", "E2"), ("X1", "X2", "X3")
N_REG, N_CUM, HURDLE = 5, 98, 3.5
REG = "事先登记_第十七轮.md"
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"X1": "52w_high_weekly", "X2": "residual_momentum_weekly", "X3": "residual_reversal_weekly", "E1": "usdt_mint_long_btc", "E2": "spot_vs_perp_led_pumps"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"X1": "周度 · 52 周高点", "X2": "周度 · 残差动量（去掉大盘）", "X3": "周度 · 残差短期反转（去掉大盘）",
         "E1": "日线 · USDT 增发后做多 BTC", "E2": "日线 · 现货带动还是合约带动的大涨"}
CONCL = {"X1": "确认失败（这一轮最接近，但 t 不到 2）", "X2": "确认失败（扣成本后接近 0）", "X3": "确认失败（方向反了，反过来也付不起成本）",
         "E1": "确认失败（只是赶上了牛市）", "E2": "确认失败（两种大涨之后没有区别）"}

# ---------- 结论用到的方向，先核对 ----------
X1, X2, X3, E1, E2 = (E[i] for i in IDS)
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert X1["all"]["annual"] > 0 and 1.5 < X1["all"]["t"] < 2 and 2 < X1["edge"]["t"] < HURDLE and X1["train"]["t"] < 1 and 2 < X1["test"]["t"] < 2.5
assert all(v["annual"] > 0 for v in X1["variants"].values()) and sum(v["t"] >= 1.5 for v in X1["variants"].values()) == 2
assert all(v["annual"] > 0 for v in X1["stress"].values()) and X1["ctrl"]["annual"] < 0
assert DG["X1_legs"]["short"] > DG["X1_legs"]["long"] > 0 and DG["X1_legs"]["short_t"] < 2 and 0.4 < DG["X1_rankcorr"]["r28"] < 0.5 and 0.45 < DG["X1_rankcorr"]["r90"] < 0.55
assert abs(DG["X1_weeks"]["median"] - DG["X1_weeks"]["mean"]) < 0.002 and DG["X1_weeks"]["share_top10"] < 0
assert DG["X1_leg_funding"]["short"] > DG["X1_leg_funding"]["long"] > 0 and X1["info"]["fund_per_year"] < 0
assert abs(X2["all"]["t"]) < 0.5 and X2["test"]["annual"] < 0 and X2["stress"]["成本翻倍"]["annual"] < 0 and abs(DG["X2_legs"]["long_t"]) < 1 and abs(DG["X2_legs"]["short_t"]) < 1
assert X3["all"]["annual"] < 0 and all(v["annual"] < 0 for v in X3["variants"].values()) and X3["gross"]["annual"] < 0
assert X3["info"]["turnover"] * 52 * 0.001 > -X3["gross"]["annual"] - 0.01
assert E1["all"]["t"] > 2 and E1["edge"]["t"] < 1 and E1["edge"]["ctrl"] > 0.01 and E1["test"]["t"] < 2 and DG["E1_btc7"] > 0.01
assert E1["yearly"]["2020"]["n"] + E1["yearly"]["2021"]["n"] > 0.35 * E1["all"]["n"]
B = DG["E1_bucket"]
assert B["0.01-0.02"]["edge"] < B["0.005-0.01"]["edge"] and B["0.01-0.02"]["edge"] < B["0.02-1"]["edge"]
assert abs(E2["all"]["mean"]) < 0.001 and abs(E2["edge"]["t"]) < 0.5 and E2["long"]["mean"] > 0 > E2["short"]["mean"] and E2["edge_long"]["mean"] > 0 > E2["edge_short"]["mean"]
assert E2["variants"]["拿 1 天"]["mean"] < 0 and E2["variants"]["门槛 8%"]["mean"] < 0 and E2["variants"]["门槛 10%"]["mean"] < 0
assert DG["E2_all_long"]["t"] < 2 and DG["E2_all_long"]["edge_t"] < 1
assert all(abs(DG["placebo60"][k]["sd"] - 1) < 0.15 for k in ("X1", "X2"))

SRC = {
    "X1": "George 和 Hwang（Journal of Finance，2004）：股票的价格离 52 周最高价越近，之后的收益越高，而且用“离高点多近”选股比用过去的涨幅更好；加密货币里也有类似的研究和说法（离前高越近越强）。",
    "X2": "Blitz、Huij 和 Martens（Journal of Empirical Finance，2011）：去掉市场（因子）之后的“残差动量”，收益和普通动量差不多，波动和回撤小得多。",
    "X3": "短期反转（Jegadeesh，1990；Lehmann，1990）去掉市场之后更干净的说法：上一周相对大盘跌得最多的，下一周反弹。",
    "E1": "中文币圈里流传很广的说法：“Tether 一印钱（USDT 增发），BTC 就要涨”；“USDT 在 Tether 金库铸造”的链上警报常被当作买入信号。",
    "E2": "看成交量结构的常见说法：“现货带动的上涨是真买盘，更持久；合约（杠杆）拉起来的盘迟早跌回去”。",
}
CLAIMED = {i: "一般只有说理和几个例子，没有扣成本、跨越不同行情、和对照比的统计。" for i in IDS}
CLAIMED.update({
    "X1": "股票的月度统计（多空组合持有几个月，显著为正）；加密货币的研究样本短、币多。",
    "X2": "股票的月度统计：残差动量的收益和普通动量相近，波动和回撤小得多。",
    "X3": "股票的周度统计，成本另算。",
})
CLAIMDATA = {i: "没有成本假设。" for i in IDS}
CLAIMDATA.update({"X1": "股票的月度数据，成本另算。", "X2": "股票的月度数据，成本另算。", "X3": "股票的周度数据，成本另算。"})
RULE = {
    "X1": "每周日收盘调仓。当季币池里当天有收盘价的币，分数 = 当天的永续收盘价 ÷ 过去 365 天（含当天，至少 180 天有价格）的最高收盘价。做多分数最高的 3 个（离高点最近）、做空最低的 3 个，每个 1/6，拿到下一个周日收盘。",
    "X2": "每周日收盘调仓。对当周币池里的每个币，用过去 90 天（至少 60 天）的日收益对“市场”（当周币池里有价格的币每天收益的平均）做有截距的回归，得到每天的残差；"
          "分数 = 最近 28 天的残差之和 ÷ 90 天残差的标准差。做多分数最高的 3 个、做空最低的 3 个，每个 1/6。",
    "X3": "残差的算法同 X2；分数 = −（最近 7 天的残差之和 ÷ 90 天残差的标准差）。做多分数最高的 3 个（上一周相对大盘跌得最多的）、做空最低的 3 个，每个 1/6。",
    "E1": "第 t 天收盘时，看第 t−1 天的 USDT 流通量（Coin Metrics，当天结束时的数）比第 t−2 天多了多少；多 0.5% 以上 → 当天收盘做多 BTCUSDT 永续合约，拿 7 天。有持仓时不看新信号。",
    "E2": "某个币某天的永续收盘价比前一天涨了 5% 以上，算当天的现货成交额占比 = 现货成交额 ÷（现货成交额 + 永续成交额），和它前 30 天（不含当天，至少 20 天有值）的平均比："
          "高于平均（现货带动）→ 当天收盘做多永续合约，拿 3 天；低于平均（合约带动）→ 做空，拿 3 天。同一个币有持仓时不看新信号。",
}
DATA_LINE = {
    "X1": "币安 U 本位永续合约的日收盘价和日资金费，2020-04-01 到 2026-10-31（合约数据从 2019-09 起，用来算 365 天的最高价）；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
    "X2": "币安 U 本位永续合约的日收盘价和日资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约。",
    "X3": "同 X2。",
    "E1": "Coin Metrics 社区数据的 USDT 流通量（到 2026-05-23，所以信号只到 2026-05-24），币安 BTCUSDT 永续合约的日收盘价和资金费。",
    "E2": "币安 U 本位永续合约的日 K 线（收盘价、成交额）、对应现货的日成交额和日资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币。",
}
CTRL = {
    "X1": "随手选币：每周从同样的币里随机选 3 个做多、3 个做空，等额，20 次",
    "X2": "随手选币：同 X1",
    "X3": "随手选币：同 X1",
    "E1": "随手进场：同样做多 BTC、拿 7 天，进场日从真实进场前后 30 天里随机抽 20 次（去掉前后 3 天，只抽拿满 7 天的日子）",
    "E2": "随手进场：同一个币、同一个方向、同样拿 3 天，进场日从前后 30 天里随机抽 20 次（去掉前后 3 天，只抽在币池里、拿满 3 天的日子）",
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
                 te=pc(r["test"]["mean"]), te_t=tt(r["test"]["t"]), n_tr=n0(r["train"]["n"]), n_te=n0(r["test"]["n"]))
        if "long" in r:
            o.update(ln=n0(r["long"]["n"]), sn=n0(r["short"]["n"]), lm=pc(r["long"]["mean"]), sm=pc(r["short"]["mean"]),
                     le=pc(r["edge_long"]["mean"]), se=pc(r["edge_short"]["mean"]))
        key, fmt = "mean", pc
    else:
        e = r["edge"]
        o.update(annual=pc(a["annual"], 1), t=tt(a["t"]), sharpe=tt(a["sharpe"]), mdd=pc(a["mdd"], 0), gross=pc(r["gross"]["annual"], 1), ctrl=pc(r["ctrl"]["annual"], 1),
                 cgross=pc(r["ctrl_gross"]["annual"], 1), edge=pc(e["annual"], 1), edge_t=tt(e["t"]), gedge=pc(r["edge_gross"]["annual"], 1), gedge_t=tt(r["edge_gross"]["t"]),
                 turn="%.2f" % r["info"]["turnover"], fee=pa(r["info"]["turnover"] * 52 * 0.001, 1), fund=pc(r["info"]["fund_per_year"], 1), weeks=n0(r["weeks"]),
                 wfull=n0(r["weeks_full"]), lo=r["lo"], tr=pc(r["train"]["annual"], 1), tr_t=tt(r["train"]["t"]), te=pc(r["test"]["annual"], 1), te_t=tt(r["test"]["t"]),
                 etr=pc(r["edge_train"]["annual"], 1), ete=pc(r["edge_test"]["annual"], 1))
        L = DG[i + "_legs"]
        o.update(lg=pc(L["long"], 1), lg_t=tt(L["long_t"]), sh=pc(L["short"], 1), sh_t=tt(L["short_t"]))
        key, fmt = "annual", (lambda x: pc(x, 1))
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, fmt(v[key]), tt(v["t"])
        o["v%dn" % k] = n0(v["n"]) if i in EVENT else ""
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    if i == "X1":
        w = DG["X1_weeks"]
        o.update(rc28="%.2f" % DG["X1_rankcorr"]["r28"], rc90="%.2f" % DG["X1_rankcorr"]["r90"], wm=pc(w["mean"]), wmed=pc(w["median"]),
                 fl=pa(DG["X1_leg_funding"]["long"], 1), fs=pa(DG["X1_leg_funding"]["short"], 1), recv=pa(r["info"]["fund_per_year"], 1),
                 y22=pc(r["yearly"]["2022"]["annual"], 1))
    if i == "E1":
        o.update(btc7=pc(DG["E1_btc7"]), b1n=n0(B["0.005-0.01"]["n"]), b1=pc(B["0.005-0.01"]["edge"]), b2n=n0(B["0.01-0.02"]["n"]), b2=pc(B["0.01-0.02"]["edge"]),
                 b3n=n0(B["0.02-1"]["n"]), b3=pc(B["0.02-1"]["edge"]), n2021=n0(r["yearly"]["2020"]["n"] + r["yearly"]["2021"]["n"]))
    if i == "E2":
        A = DG["E2_all_long"]
        Q = DG["E2_quintile"]
        o.update(al_n=n0(A["n"]), alm=pc(A["net"]), al_t=tt(A["t"]), ale=pc(A["edge"]), ale_t=tt(A["edge_t"]),
                 q="、".join(pc(Q[str(k)]["long_ret"]) for k in range(5)))
    return o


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
    else:
        L = ["**扣成本后年化 {annual}（t {t}）。** 夏普 {sharpe}，累计最大回撤 {mdd}（按天相加）；{weeks} 周（有 6 个以上分数的 {wfull} 周），平均每次调仓换手 {turn}，资金费每年 {fund}（负数是收到）。".format(**o),
             "**和随手选币比：** 20 个随机组合年化 {ctrl}（不扣手续费 {cgross}），超出 {edge}（t {edge_t}）；不扣手续费，超出 {gedge}（t {gedge_t}）。".format(**o),
             "**训练段年化 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；超出随手选币 训练段 {etr}，验证段 {ete}。**".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    X = {
        "X1": "**主要来自做空那边，和普通动量有不少重合（登记之外）。** 多头一边（相对当周 10 个币的等权平均，不扣成本）年化 {lg}（t {lg_t}），空头一边 {sh}（t {sh_t}）；"
              "分数和过去 28 天涨幅的排名相关 {rc28}、和 90 天的 {rc90}（合集第 14–16 条的横截面动量都失败了）。每周超出随手选币的平均 {wm}、中位数 {wmed}，不是靠少数几周；"
              "组合每年还收到 {recv} 的资金费（做空的 3 个币资金费平均年化 {fs}，做多的 {fl}）。2022 年 {y22}。",
        "X2": "**多头、空头两边都不显著（登记之外）。** 多头一边（相对当周 10 个币的等权平均，不扣成本）年化 {lg}（t {lg_t}），空头一边 {sh}（t {sh_t}）。",
        "X3": "**方向反了：上一周相对大盘跌得多的，下一周继续偏弱；但反过来做也付不起成本。** 扣成本前年化 {gross}，每次调仓换手 {turn}，一年的手续费大约 {fee}。",
        "E1": "**增发多发生在牛市，只是赶上了 BTC 在涨。** 2020-04 到 2026-05 之间任意一天买 BTC 拿 7 天平均 {btc7}；增发后的 7 天（扣成本前）{actual}，前后 30 天随手进场 {ctrl}。"
              "{n} 笔里 2020、2021 年有 {n2021} 笔。按增发幅度分（登记之外）：0.5%–1% 的 {b1n} 笔超出 {b1}，1%–2% 的 {b2n} 笔超出 {b2}，2% 以上的 {b3n} 笔超出 {b3}，增发越多不是涨得越多。",
        "E2": "**两种大涨之后价格都还在小幅上涨，合约拉的盘没有跌回去。** 现货带动的做多 {ln} 笔每笔 {lm}（超出随手进场 {le}），合约带动的做空 {sn} 笔 {sm}（超出 {se}）。"
              "（登记之外）不分现货、合约一律做多拿 3 天，{al_n} 笔每笔 {alm}（t {al_t}），超出随手进场 {ale}（t {ale_t}）；按“当天现货占比 − 前 30 天平均”分 5 组，做多拿 3 天（扣成本前）分别是 {q}，没有单调的关系。",
    }[i].format(**o)
    return L[:1] + [X] + L[1:]


LEFT = {
    "X1": "离 52 周高点的距离有一点信息（超出随手选币 {edge}，t {edge_t}；验证段 {te}，t {te_t}），但训练段只有 {tr}（t {tr_t}），和普通动量有不少重合。没有留下。",
    "X2": "没有。",
    "X3": "没有。",
    "E1": "没有。和第九轮还在“待观察”的稳定币 30 天流通量增长（O6）指向同一件事：流通量在涨说明在牛市里，单次增发不是短期买点。",
    "E2": "没有。",
}
ONE = {
    "X1": "扣成本后年化 {annual}（t {t}），超出随手选币 {edge}（t {edge_t}），都不到门槛；训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）。",
    "X2": "扣成本后年化 {annual}（t {t}），验证段 {te}；成本翻倍后为负。",
    "X3": "扣成本后年化 {annual}（t {t}），4 个变体全部为负；反过来做也付不起每周 {turn} 的换手。",
    "E1": "{n} 笔每笔 {mean}（t {t}），但随手进场也有 {ctrl}，超出只有 {edge}（t {edge_t}）：增发多在牛市。",
    "E2": "{n} 笔每笔 {mean}（t {t}），超出随手进场 {edge}；现货带动和合约带动的大涨之后，价格都还在小幅上涨。",
}
KEYNUM = {
    "X1": "年化 **{annual}**，t {t}；超出随手选币 {edge}（t {edge_t}），训练段 t {tr_t}",
    "X2": "年化 **{annual}**，t {t}；验证段 {te}",
    "X3": "年化 **{annual}**，t {t}；反过来也付不起成本",
    "E1": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}（t {edge_t}）",
    "E2": "每笔净 **{mean}**，t {t}；现货带动做多 {lm}，合约带动做空 {sm}",
}
DEFECTS = [
    "日线只有收盘价，进出场都按收盘价成交，没有滑点；成本每边 0.10%，永续合约的资金费照算。",
    "事件类每笔记 1 份资金、不复利；周度组合的总仓位是 1。",
    "币池每个季度只有 10 个币，周度组合每边只有 3 个币，噪声很大。",
    "写登记的时候已经知道前几轮的结果（横截面动量、一日反转、低贝塔、订单流、机器学习选币都失败了）；币池和以前各轮相同。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f（登记里写的 3.47 是截断，算出来是 3.475，门槛不受影响）。这一轮 5 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据和许可见 [data/README.md](%sdata/README.md)：Binance Vision（CC BY-NC-SA 4.0）、Coin Metrics 社区数据（CC BY-NC 4.0）。这个仓库和这些机构都没有关系。",
]
OWN_DEFECT = {
    "X1": "“52 周”的窗口在 2020 年还不满一年（合约数据从 2019-09 起，至少 180 天有价格就算）；开头有 14 周有分数的币不到 6 个，那几周空仓。",
    "X2": "股票里残差动量用 3 年的回归、12 个月的残差；这里币的历史短，只用了 90 天（变体 180 天）的回归、28 天的残差。“市场”是币池里 10 个币的等权平均，含这个币自己。",
    "X3": "残差的算法同 X2；每周换手很大，成本是主要问题。",
    "E1": "USDT 流通量是每天结束时的数，增发在一天里的什么时候发生不知道，所以用前一天的；跨链转换偶尔会让合计数短暂跳动。数据到 2026-05-23。",
    "E2": "只用了日成交额；现货和合约的成交额都只是币安一家的。",
}


def link(s, prefix):
    return s.replace("%sdata/", prefix + "data/")


def numbers(i):
    o = g(i)
    if i in EVENT:
        rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔）".format(**o)),
                ("胜率 / 平均盈亏", "—", "胜率 {win}；平均赚 {aw}、平均亏 {al}".format(**o)),
                ("每笔收益", "隐含：信号之后有方向", "不扣成本 {gross}；成本 {cost}；扣成本后 **{mean}**（t = {t}）".format(**o)),
                ("和随手进场比", "—", "随手进场 {ctrl}，真实的 {actual}，超出 {edge}（t = {edge_t}）".format(**o)),
                ("样本外", "—", "验证段每笔 {te}（t = {te_t}），超出随手进场 {ete}".format(**o))]
    else:
        rows = [("组合", "—", "每周日调仓，多空各 3 个币，总仓位 1；{weeks} 周（从 {lo} 起）".format(**o)),
                ("扣成本后的收益", "选出来的币跑赢", "年化 **{annual}**，t = {t}，夏普 {sharpe}".format(**o)),
                ("和随手选币比", "—", "随机组合年化 {ctrl}；超出 {edge}（t = {edge_t}）；不扣手续费的超出 {gedge}（t = {gedge_t}）".format(**o)),
                ("多头、空头两边（登记之外）", "—", "多头一边 {lg}（t = {lg_t}），空头一边 {sh}（t = {sh_t}）".format(**o)),
                ("样本外", "—", "2024 年起年化 {te}（t = {te_t}）".format(**o))]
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
    return "- 判定用的统计量：每天的组合收益（扣成本和资金费），看年化和 t（Newey-West，滞后 10 天）；再和%s比，看每天的差。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE)


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十七轮事先登记的研究（52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + DATA_LINE[i] + " 来源和许可见 [data/README.md](../data/README.md)。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《%s》](../%s)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。" % (REG[:-3], REG),
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价）；永续合约的资金费照算。另做成本翻倍和晚一步执行两项压力测试。",
         "- 是否样本外：是。训练段到 2024-01-01 之前，验证段从 2024-01-01 起。",
         method(i), "",
         "## 实际数字", "", numbers(i), "", "分年度：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《%s》第 6 节，没有满足的标准：" % REG[:-3] + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**g(i)), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，明细在 [results/detail_%s.csv.gz](../results/detail_%s.csv.gz)，登记之外的诊断在 [results/diagnostics.txt](../results/diagnostics.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [link(d, "../") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def main_num(i):
    o = g(i)
    if i in EVENT:
        return "每笔 " + o["mean"], o["t"], "超出随手进场 " + o["edge"], o["edge_t"]
    return "年化 " + o["annual"], o["t"], "超出随手选币 " + o["edge"], o["edge_t"]


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |", "|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        a, b, c, d = main_num(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (E[i]["no"], i, E[i]["name"], CONCL[i], a, b, c, d, FILE[i]))
    return "\n".join(rows)


METHOD_COMMON = [
    "- 数据来源与区间：币安官方数据站 Binance Vision 的 48 个 U 本位永续合约日 K 线（收盘价、成交额）、日资金费、对应现货的日成交额；Coin Metrics 社区数据的 USDT 流通量（到 2026-05-23）。"
    "每个季度按现货成交额选 10 个币，2020-04-01 到 2026-10-31。来源和许可见 [data/README.md](data/README.md)。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 5 个候选的规则和通过标准写进[《%s》](%s)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。" % (REG[:-3], REG),
    "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价），永续合约的资金费照算；周度组合按换手算成本。",
    "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
    "- **周度组合（X1、X2、X3）**：每周日收盘调仓，多空各 3 个币，总仓位 1。和**随手选币**比：每周从同样的币里随机选 3 个做多、3 个做空，20 次。",
    "- **事件类（E1、E2）**：信号出现就开一笔，每笔 1 份资金。和**随手进场**比：同一个币、同一个方向、同样拿多久，进场日从真实进场前后 30 天里随机抽 20 次，"
    "去掉前后 3 天，只抽在币池里、拿满所需数据的日子。看不扣手续费的超出部分。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.475，取 t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、组合收益完全不变；不用 numpy、pandas 另写一遍 E1、E2 和 X1–X3（分数、组合、随机组合），结果都一致；残差另用 numpy.linalg.lstsq 解一遍，一致；"
    "安慰剂（把随手进场、随机组合当成“真实的”）：t 以 0 为中心、标准差约 1。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十七轮：52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "离 52 周高点越近越做多、去掉大盘以后的动量和一周反转、USDT 增发后做多 BTC、现货带动的大涨做多 / 合约带动的做空：5 个全部失败。"
         "52 周高点最接近（超出随手选币 t %s），但训练段不显著，和普通动量有不少重合；USDT 增发多发生在牛市，增发后的涨幅和随手进场差不多；现货带动和合约带动的大涨之后没有区别。" % D["X1"]["edge_t"], "",
         "## 原始声称", "",
         "- 作者 / 出处：52 周高点（George 和 Hwang，2004）、残差动量（Blitz、Huij 和 Martens，2011）、短期反转（Jegadeesh，1990；Lehmann，1990），以及中文币圈里“USDT 增发就拉盘”“现货带动的上涨更持久”的说法。",
         "- 声称的收益、回撤、样本外区间：论文是股票的统计；交易说法一般只有例子。",
         "- 声称使用的数据与成本假设：论文用股票数据，成本另算；交易说法没有成本假设。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(IDS, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**D[i])))
    L += ["", "## 剩下的东西", "",
          "- 没有留下的。52 周高点：" + LEFT["X1"].format(**D["X1"]),
          "- USDT 增发：" + LEFT["E1"].replace("没有。", ""), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy",
                                                  "py verify.py          # 5 条全部，约 30 秒；末尾一行是 “5 / 5 条和归档数字一致”",
                                                  "py verify.py X1       # 只跑一条",
                                                  "py selftest.py        # 自检，约 1 分钟", "py tools/diagnostics.py   # 登记之外的诊断，约 1 分钟",
                                                  "py download_daily.py && py build_data.py && py download_coinmetrics.py   # 可选：从头重新下载、合成全部数据", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。周度多空组合和“随手选币”比；事件类（信号出现就开一笔）和“随手进场”比。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[%s](%s)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
         "- 复现：`py verify.py`（需要 pandas、numpy，约 30 秒）；单条用 `py verify.py X1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（周度组合、52 周高点、残差、USDT 增发、现货占比、随手进场、随手选币）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_coinmetrics.py` 重新下载，`build_data.py` 合成", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。",
         "- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/coinmetrics_stable.csv`（USDT 流通量）来自它。",
         "- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（E1 同时署名 Coin Metrics）。细节见 [data/README.md](data/README.md)。"
         "这个仓库和币安、Coin Metrics 都没有关系，也没有得到它们的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "X1": "“离 52 周高点越近越强”（George 和 Hwang，2004）。规则：每周按收盘价 ÷ 365 天最高价，做多最高的 3 个币、做空最低的 3 个。",
    "X2": "“去掉大盘以后的动量更稳”（Blitz、Huij 和 Martens，2011）。规则：每周按最近 28 天的残差之和 ÷ 残差的标准差（对币池等权平均回归，90 天），做多最高的 3 个、做空最低的 3 个。",
    "X3": "“去掉大盘以后，上一周跌得最多的反弹”。规则：残差同 X2，按最近 7 天的残差之和（取负号）排名，做多上一周相对大盘跌得最多的 3 个、做空涨得最多的 3 个。",
    "E1": "“Tether 一印钱，BTC 就涨”。规则：USDT 的流通量前一天比再前一天多 0.5% 以上，当天收盘做多 BTC 永续合约，拿 7 天。",
    "E2": "“现货带动的上涨更持久，合约拉的盘会跌回去”。规则：一天涨 5% 以上，现货成交额占比高于前 30 天的平均就做多、低于平均就做空，拿 3 天。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十七轮事先登记的研究：52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨（共用一个仓库）" % (first, last), "",
         "离 52 周高点越近越做多、去掉大盘以后的动量和一周反转（每周多空组合），USDT 增发后做多 BTC、一天大涨以后看现货还是合约带动（事件类）。"
         "规则和通过标准同样是事先登记的（[%s](%s%s)）。**登记 %d 个，%d 个失败**。" % (REG, BLOB, REG, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续合约的日线、对应现货的日成交额（Binance Vision）；Coin Metrics 社区数据的 USDT 流通量。每个季度按成交额选 10 个币，2020-04 到 2026-10，训练段到 2023 年底。每边成本 0.10%%，资金费照算。" % (N_CUM, HURDLE),
         "- 周度组合和**随手选币**比；事件类和**随手进场**比。",
         "- 52 周高点最接近（超出随手选币 t %s），但训练段不显著、和普通动量有不少重合；去掉大盘以后的动量、反转都没有；USDT 增发多发生在牛市，增发后的涨幅和随手进场差不多；现货带动和合约带动的大涨之后没有区别。" % g("X1")["edge_t"],
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据许可见仓库的 data/README.md。" % (n, REPO, URL, BLOB), ""]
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
    json.dump(dict(study="第十七轮事先登记：52 周高点、残差动量和残差反转、USDT 增发、现货带动的大涨", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (CC BY-NC-SA 4.0); Coin Metrics Community Data (CC BY-NC 4.0)",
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
