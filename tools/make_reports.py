# -*- coding: utf-8 -*-
"""
生成 reports/ 下 4 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 114–117 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "oi_moon_calendar_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["OI1", "MOON1", "DOW1", "TOM1"]
ORDER = sorted(IDS, key=lambda i: E[i]["no"])
EVENT, TIMING = ("OI1",), ("MOON1", "DOW1", "TOM1")
N_REG, N_CUM, HURDLE = 4, 112, 3.6
REG = "事先登记_第二十轮.md"
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"OI1": "oi_flush_long", "MOON1": "lunar_new_moon_timing", "DOW1": "monday_effect_timing", "TOM1": "turn_of_month_timing"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"OI1": "日线 · 持仓量骤降后做多 BTC、ETH", "MOON1": "日历 · 新月前后持有 BTC", "DOW1": "日历 · 只在周一持有 BTC", "TOM1": "日历 · 月末到月初持有 BTC"}
CONCL = {"OI1": "确认失败（和随手进场差不多）", "MOON1": "确认失败（新月满月没有差别）", "DOW1": "确认失败（不扣成本还在，付不起成本）",
         "TOM1": "确认失败（2020 年以后没有了）"}

# ---------- 结论用到的方向，先核对 ----------
OI1, MOON1, DOW1, TOM1 = (E[i] for i in IDS)
DW = DG["DOW_gross"]
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert OI1["all"]["n"] == 64 and 0 < OI1["all"]["t"] < 2 and 0 < OI1["edge"]["t"] < 1 and OI1["test"]["t"] < 1 and OI1["edge"]["ctrl"] > 0.005
assert MOON1["all"]["alpha"] < 0 and MOON1["shift"]["p"] > 0.3 and DG["MOON_in_out"]["years_new_higher"] * 2 == DG["MOON_in_out"]["years"]
assert DOW1["other"]["零成本"]["t"] > 2 and DOW1["all"]["t"] < 1 and DOW1["stress"]["成本翻倍"]["alpha"] < 0 and DOW1["variants"]["ETH 的周一"]["alpha"] < 0
assert DW["周一"]["t_train"] > 2 > DW["周一"]["t_test"] > 0 and min(DW, key=lambda k: DW[k]["all"]) == "周四" and DOW1["shift"]["p"] < 0.05
assert TOM1["train"]["alpha"] > 0 > TOM1["test"]["alpha"] and TOM1["stress"]["换成币安 BTCUSDT 永续合约的价格"]["alpha"] < 0
assert all(v["alpha"] > 0 for v in TOM1["variants"].values()) and max(v["t"] for v in TOM1["variants"].values()) < 1.6

SRC = {
    "OI1": "“持仓量骤降（去杠杆、爆仓潮）之后是买点”：一天里合约持仓量大跌、价格也在跌，说明加了杠杆的多头被清洗掉了，之后会反弹。",
    "MOON1": "Yuan、Zheng、Zhu（2006，Journal of Empirical Finance 13(1)）：48 个国家的股市里，新月前后 15 天的收益比满月前后高；加密货币圈里也流传“新月买、满月卖”。",
    "DOW1": "Caporale、Plastun（2019，Finance Research Letters 31）：几个主要加密货币里只有 BTC 有周内效应，周一的收益显著高于其他日子。",
    "TOM1": "Lakonishok、Smidt（1988，Review of Financial Studies 1(4)）：道琼斯 90 年的数据里，月末最后一个交易日加月初前三个交易日的收益明显高于其他日子（月初效应）。",
}
CLAIMED = {"OI1": "一般只有说理和几张图，没有扣成本、和对照比的统计。",
           "MOON1": "论文：全球股市组合每年差 3% 到 5%。加密货币里没有扣成本、分样本的统计。",
           "DOW1": "论文：BTC 周一的收益显著更高，按周一交易的模拟有利润，但多数结果和随机的没有显著差别。",
           "TOM1": "论文：股市里的月初效应。加密货币里没有扣成本、分样本的统计。"}
CLAIMDATA = {"OI1": "没有成本假设。", "MOON1": "48 个国家的股票指数。", "DOW1": "BTC、LTC、XRP、DASH 的日收益。", "TOM1": "道琼斯工业平均指数。"}
RULE = {
    "OI1": "每天的持仓量 = 当天最后一个快照（23:00 UTC 以后）的持仓量（币的个数）；第 t 天的持仓量比第 t−1 天少 8% 或更多，并且第 t 天收盘价低于第 t−1 天 → 第 t 天收盘做多这个币的 USDT 永续合约，拿 7 天。BTC、ETH 各自看各自的，同一个币有持仓时不看新信号。",
    "MOON1": "新月那一天（UTC）的前 7 天到后 7 天（一共 15 天）持有 BTC，其余的日子（满月前后）空仓；新月的时刻按 Meeus《Astronomical Algorithms》第 49 章算。每次进出 0.10%。",
    "DOW1": "每个周一（UTC，周日 24:00 到周一 24:00）持有 BTC，其余的日子空仓。每次进出 0.10%。",
    "TOM1": "每个月的最后一天和下个月的 1、2、3 日（一共 4 天）持有 BTC，其余的日子空仓。每次进出 0.10%。",
}
_CAL = "Coin Metrics 社区数据的 BTC 每日价格，2013-01-01 到 2026-05-23；ETH 的变体用 Coin Metrics 的 ETH 价格（2016 年起），压力测试用币安 BTCUSDT 永续合约的日收盘价（2020-01-02 到 2026-10-31）。"
DATA_LINE = {
    "OI1": "Binance Vision 的 BTCUSDT（2020-09 起）、ETHUSDT（2021-12 起）永续合约 metrics（每 5 分钟一次的持仓量）、日收盘价和资金费，到 2026-10-31。",
    "MOON1": _CAL + "新月、满月的时刻自己算（moon.py）。",
    "DOW1": _CAL,
    "TOM1": _CAL,
}
SPLIT = {"OI1": "2024-01-01", "MOON1": "2020-01-01", "DOW1": "2020-01-01", "TOM1": "2020-01-01"}
CTRL = {"OI1": "随手进场：同一个币、同样做多、同样拿 7 天，进场日从前后 90 天里随机抽 20 次（去掉前后 7 天，只抽拿满 7 天的日子）"}
CYCLE = {"MOON1": "从新月前 7 天到下一个新月前 8 天", "DOW1": "周一到周日", "TOM1": "从每个月的最后一天到下个月的倒数第二天"}
STRESS2 = {"OI1": "晚一天进场", "MOON1": "换成币安 BTCUSDT 永续合约的价格", "DOW1": "换成币安 BTCUSDT 永续合约的价格", "TOM1": "换成币安 BTCUSDT 永续合约的价格"}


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
        o.update(alpha=pc(a["alpha"], 1), t=tt(a["t"]), beta="%.2f" % a["beta"], tr=pc(r["train"]["alpha"], 1), tr_t=tt(r["train"]["t"]),
                 te=pc(r["test"]["alpha"], 1), te_t=tt(r["test"]["t"]), p="%.2f" % r["shift"]["p"], ns=n0(r["shift"]["n"]), inm=pu(r["in_market"]),
                 sw=n0(r["switches"]), r1=n0(1 + r["rule"]["total"]) if r["rule"]["total"] > 20 else "%.2f" % (1 + r["rule"]["total"]),
                 h1=n0(1 + r["hold"]["total"]) if r["hold"]["total"] > 20 else "%.2f" % (1 + r["hold"]["total"]), rs=tt(r["rule"]["sharpe"]),
                 hs=tt(r["hold"]["sharpe"]), rmdd=pc(r["rule"]["mdd"], 0), hmdd=pc(r["hold"]["mdd"], 0), rin=pc(r["ret_in"], 1), rout=pc(r["ret_out"], 1),
                 vin=pa(r["vol_in"], 0), vout=pa(r["vol_out"], 0), lo=r["lo"], zc=pc(r["other"]["零成本"]["alpha"], 1), zc_t=tt(r["other"]["零成本"]["t"]))
        key, fmt = "alpha", (lambda x: pc(x, 1))
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, fmt(v[key]), tt(v["t"])
        o["v%dn" % k] = n0(v["n"]) if i in EVENT else ""
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, fmt(v[key]), tt(v["t"])
    if i == "OI1":
        bs = DG["OI1_by_symbol"]
        o.update(bn=n0(bs["BTCUSDT"]["n"]), bm=pc(bs["BTCUSDT"]["net"]), bc=pc(bs["BTCUSDT"]["ctrl"]), be=pc(bs["BTCUSDT"]["edge"]),
                 en=n0(bs["ETHUSDT"]["n"]), em=pc(bs["ETHUSDT"]["net"]), ee=pc(bs["ETHUSDT"]["edge"]),
                 n25=n0(r["yearly"]["2025"]["n"]), n26=n0(r["yearly"]["2026"]["n"]), y25=pc(r["yearly"]["2025"]["mean"]), y26=pc(r["yearly"]["2026"]["mean"]))
    if i == "MOON1":
        m = DG["MOON_in_out"]
        o.update(new=pc(m["new"], 1), full=pc(m["full"], 1), years=n0(m["years"]), yh=n0(m["years_new_higher"]))
    if i == "DOW1":
        w = DG["DOW_gross"]
        o.update(mtr=pc(w["周一"]["train"], 1), mtr_t=tt(w["周一"]["t_train"]), mte=pc(w["周一"]["test"], 1), mte_t=tt(w["周一"]["t_test"]),
                 thu=pc(w["周四"]["all"], 1), thu_t=tt(w["周四"]["t"]), cost_y=pu(r["switches"] * 0.001 / ((len(r["yearly"]) - 1) + 143 / 365.0)))
    if i == "TOM1":
        m = DG["TOM_gross"]
        o.update(gtr=pc(m["train"], 1), gte=pc(m["test"], 1))
    return o


VAR_E = "{v1lab} {v1n} 笔 {v1}（t {v1t}），{v2lab} {v2n} 笔 {v2}（t {v2t}），{v3lab} {v3n} 笔 {v3}（t {v3t}），{v4lab} {v4n} 笔 {v4}（t {v4t}）"
VAR_P = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o = g(i)
    if i in EVENT:
        L = ["**扣成本后每笔 {mean}（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}、亏 {al}；不扣成本每笔 {gross}，成本 {cost}。".format(**o),
             ("**和随手进场比：** 随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）；训练段超出 {etr}，验证段 {ete}。").format(**o),
             "**训练段每笔 {tr}（t {tr_t}，{n_tr} 笔），验证段 {te}（t {te_t}，{n_te} 笔）。**".format(**o),
             ("**邻近变体：** " + VAR_E + "；压力测试 " + STR + "。").format(**o)]
    else:
        L = ["**择时超额 {alpha}（年化，t {t}）。** 满仓 {inm} 的时间，进出 {sw} 次；一块钱变成 {r1}，一直持有是 {h1}；夏普 {rs} 对 {hs}，最大回撤 {rmdd} 对 {hmdd}。".format(**o),
             "**训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；随机相位检验 p = {p}（{ns} 次）。** 持有的日子 BTC 年化 {rin}（波动 {vin}），空仓的日子 {rout}（波动 {vout}）。".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    X = {
        "OI1": "**分币种看（登记之外）：BTC 和随手进场一样。** BTC {bn} 笔每笔扣成本后 {bm}，不扣成本只比随手进场多 {be}；ETH {en} 笔每笔 {em}，多 {ee}。2025、2026 年（{n25}、{n26} 笔）每笔平均 {y25}、{y26}。",
        "MOON1": "**新月前后和满月前后没有差别。** {years} 年里新月那一半涨得多的正好 {yh} 年；不扣成本的择时超额也只有 {zc}（t {zc_t}）。",
        "DOW1": "**不扣成本还在，但付不起一周两次进出（分段是登记之外的）。** 不扣成本的择时超额 {zc}（t {zc_t}），训练段 {mtr}（t {mtr_t}），验证段 {mte}（t {mte_t}）；13 年多进出 {sw} 次，成本一年约 {cost_y}。一周七天里不扣成本最差的是周四 {thu}（t {thu_t}），是七天里挑出来的，不算线索。",
        "TOM1": "**2020 年以前有一点，之后没有了。** 不扣成本 {zc}（t {zc_t}）：训练段 {gtr}，验证段 {gte}；换成币安的价格（2020 年起）{s2}。",
    }[i].format(**o)
    return L[:1] + [X] + L[1:]


LEFT = {"OI1": "没有。变体“拿 3 天”的 t 是 {v3t}，变体只能用来淘汰，不能拿来救活。", "MOON1": "没有。",
        "DOW1": "没有。周一不扣成本的 {zc}（t {zc_t}）付不起成本，验证段 t 只有 {mte_t}，不算线索。", "TOM1": "没有。"}
ONE = {
    "OI1": "{n} 笔每笔扣成本后 {mean}（t {t}）；随手做多 7 天平均也有 {ctrl}（不扣成本），超出随手进场只有 {edge}（t {edge_t}）。",
    "MOON1": "择时超额 {alpha}（t {t}），随机相位检验 p = {p}；新月前后和满月前后 BTC 涨得差不多。",
    "DOW1": "不扣成本 {zc}（t {zc_t}），扣成本后 {alpha}（t {t}）；一周进出两次，成本一年约 {cost_y}，验证段 {te}。",
    "TOM1": "择时超额 {alpha}（t {t}），训练段 {tr}、验证段 {te}，随机相位检验 p = {p}。",
}
KEYNUM = {
    "OI1": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}（t {edge_t}）",
    "MOON1": "择时超额 **{alpha}**，t {t}；随机相位 p = {p}",
    "DOW1": "择时超额 **{alpha}**，t {t}；不扣成本 {zc}（t {zc_t}）",
    "TOM1": "择时超额 **{alpha}**，t {t}；验证段 {te}",
}
DEFECTS = [
    "日历规则满仓是 1 份 BTC、空仓是现金（不计利息），价格用 Coin Metrics 的每日参考价（24:00 UTC），每次进出 0.10%；OI1 做多永续合约，按日收盘价成交，没有滑点，每边 0.10%，资金费照算。",
    "日历规则按周期一再重复，整条平移只是换一个相位（比如周一换成周三），以前用的平移检验不适用，按登记改用周期内的随机相位检验。",
    "写登记的时候已经知道前几轮的结果（CME 缺口、议息前、每天 21–23 点、五月卖出、按持仓量增速排序都失败，十月效应还在“待观察”）。",
    "累计登记了 %d 个候选，Bonferroni 校正是 3.511，门槛往上取一位小数定在 %.1f。这一轮 4 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据和许可见 [data/README.md](%sdata/README.md)：Binance Vision（CC BY-NC-SA 4.0）、Coin Metrics 社区数据（CC BY-NC 4.0）。这个仓库和这些机构都没有关系。",
    "**和第三轮部分重复（登记之后才发现）。** DOW1、TOM1 和第三轮（合集第 30 条，[d1_indicator_zoo_failureprove](https://github.com/runningshark/d1_indicator_zoo_failureprove)）"
    "登记的日历类规则部分重复：第三轮的 467 条里有“只在星期一持有”和“只在月末 2 天和月初 3 天持有”，在 30 个币、ETH 和 BTC 上都测过。"
    "写这一轮的登记时漏查了第三轮的规则清单，登记里说周内、月初效应“都还没有测过”是错的（月相确实是第一次测）。"
    "这两条在累计的检验数里又算了一次，只会让门槛更严，不改变判定；第三轮的结果也是没有择时能力（见 DOW1、TOM1 两条的说明）。",
]
OWN_DEFECT = {
    "OI1": "metrics 里有 3 个日子最后一个快照的持仓量记成 0（BTCUSDT 2022-03-07、2024-07-10，ETHUSDT 2022-03-07），是数据错误，第一次运行之后才发现。"
           "第一次运行把它们算成 −100%，多出 3 笔（都是赚的），那时是 67 笔每笔 +1.41%（t 1.32），超出随手进场 +0.70%（t 0.65），也是失败；之后改成当作没有数据（`sim.py` 的 `load_oi`）。只有 BTC、ETH 两个合约。",
    "MOON1": "新月是哪一天按 UTC 定，时刻是力学时减 69 秒；论文用的是股票指数（只在交易日有收益），加密货币每天都交易。",
    "DOW1": "周一按 UTC 算（周日 24:00 到周一 24:00）；说法如果指的是美国时间的周一，会差几个小时。"
            "第三轮（合集第 30 条）测过同一条规则（币安现货日线，2018-09 起，Reality Check 里的 467 条之一）：30 个币上择时超额 −14.4%/年（t −1.14），ETH 上 −1.3%/年（t −0.12）。",
    "TOM1": "加密货币每天都交易，月末、月初按日历日算，不是按交易日。"
            "第三轮（合集第 30 条）测过相近的规则（月末 2 天加月初 3 天）：30 个币上择时超额 +3.8%/年（t 0.38，训练段 1.66、验证段 −1.02），ETH 上 +15.5%/年（t 1.66，训练段 2.97、验证段 −1.77），也是验证段转负。",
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
        rows = [("仓位", "—", "满仓 {inm} 的时间，进出 {sw} 次（从 {lo} 起）".format(**o)),
                ("择时超额（对 BTC 回归的截距，年化）", "择时能多赚", "**{alpha}**，t = {t}；对 BTC 的贝塔 {beta}".format(**o)),
                ("随机相位检验", "—", "p = {p}（{ns} 次）".format(**o)),
                ("一块钱变成", "—", "规则 {r1}，一直持有 {h1}；夏普 {rs} 对 {hs}".format(**o)),
                ("样本外", "—", "验证段择时超额 {te}（t = {te_t}）".format(**o))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    r = E[i]
    if i in EVENT:
        rows = ["| 年份 | 笔数 | 每笔净收益 | 超出随手进场（不扣成本） |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, n0(v["n"]), pc(v["mean"]), pc(v["edge"])))
    else:
        rows = ["| 年份 | 规则 | 一直持有 | 满仓的时间 |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, pc(v["rule"], 0), pc(v["hold"], 0), pu(v["in_market"])))
    return "\n".join(rows)


def method(i):
    if i in EVENT:
        return ("- 判定用的统计量：每笔的净收益（方向 × 价格涨跌 − 资金费 − 两边成本），按平仓日加总成每天的组合收益，看 t（Newey-West，滞后 10 天）；"
                "再和%s比，超出的部分（不扣手续费）按进场日加总看 t。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE))
    return ("- 判定用的统计量：把规则每天的净收益对 BTC 当天的涨跌回归，截距（年化）就是择时超额，看它的 t（Newey-West，滞后 10 天）；"
            "随机相位检验：日历规则按周期重复（%s），每个周期里把持有的那几天整段挪到这个周期里随机的位置（持有的天数不变），重复 1,999 次，"
            "p = 随机相位的超额不低于真实超额的比例。通过要求 t ≥ %.1f、p ≤ 0.001。" % (CYCLE[i], HURDLE))


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第二十轮事先登记的研究（持仓量骤降、月相、周一效应、月初效应），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + DATA_LINE[i] + "来源和许可见 [data/README.md](../data/README.md)。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《%s》](../%s)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。" % (REG[:-3], REG),
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%%（市价）%s。另做两项压力测试：成本翻倍；%s。" % (
             "；永续合约的资金费照算" if i in EVENT else "；现货，没有资金费；空仓时的现金不计利息", STRESS2[i]),
         "- 是否样本外：是。训练段到 %s 之前，验证段从 %s 起。" % (SPLIT[i], SPLIT[i]),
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
    return "择时超额 " + o["alpha"], o["t"], "随机相位检验 p", o["p"]


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |", "|---|---|---|---|---|---|---|---|---|"]
    for i in ORDER:
        a, b, c, d = main_num(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (E[i]["no"], i, E[i]["name"], CONCL[i], a, b, c, d, FILE[i]))
    return "\n".join(rows)


METHOD_COMMON = [
    "- 数据来源与区间：Binance Vision 的 BTCUSDT（2020-09 起）、ETHUSDT（2021-12 起）永续合约 metrics（每 5 分钟一次的持仓量）、日收盘价和资金费（到 2026-10-31）；"
    "Coin Metrics 社区数据的 BTC 每日价格（2013-01-01 到 2026-05-23）、ETH 每日价格（2016 年起）；新月、满月按 Meeus 的算法自己算（moon.py）。来源和许可见 [data/README.md](data/README.md)。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 4 个候选的规则和通过标准写进[《%s》](%s)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。" % (REG[:-3], REG),
    "- 成本假设（手续费、滑点、资金费、借贷利息）：日历规则每次进出 0.10%，空仓的现金不计利息；OI1 每边 0.10%，永续合约的资金费照算。",
    "- 是否样本外：是。OI1 训练段到 2023 年底；三条日历规则到 2019 年底。",
    "- **日历规则（MOON1、DOW1、TOM1）**：只做 BTC，满仓或空仓；看**择时超额**（每天的净收益对 BTC 当天涨跌回归的截距）和**周期内的随机相位检验**（每个周期里把持有的那几天整段挪到随机的位置，1,999 次）。",
    "- **事件类（OI1）**：信号出现就做多一笔，每笔 1 份资金。和**随手进场**比：同一个币、同样做多、同样拿 7 天，进场日从前后 90 天里随机抽 20 次，只抽在币池里、拿满 7 天的日子。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.511，往上取一位小数，t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、日历仓位完全不变；不用 numpy、pandas 另写一遍 OI1 和三条日历规则，结果都一致；择时超额的 t 另用矩阵写法算一遍；"
    "安慰剂（把随手进场当成“真实的”、和价格无关的随机仓位、拿一次随机相位当成“真实的”）：t 以 0 为中心、标准差约 1，随机相位检验的 p 大致均匀。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第二十轮：持仓量骤降、月相、周一效应、月初效应（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "## 一句话结论", "",
         "持仓量骤降后做多、新月前后持有、只在周一持有、月末到月初持有：4 个全部失败。"
         "持仓量骤降之后的一周和随手挑的一周差不多；新月前后和满月前后没有差别；周一不扣成本还涨得多（%s，t %s），但一周进出两次付不起成本；月初效应 2020 年以后没有了。" % (D["DOW1"]["zc"], D["DOW1"]["zc_t"]), "",
         "## 原始声称", "",
         "- 作者 / 出处：“持仓量骤降之后是买点”；Yuan、Zheng、Zhu（2006）的月相效应；Caporale、Plastun（2019）的 BTC 周一效应；Lakonishok、Smidt（1988）的月初效应。",
         "- 声称的收益、回撤、样本外区间：论文里是股票或加密货币的日收益差别；持仓量的说法一般只有说理和几张图。",
         "- 声称使用的数据与成本假设：论文用的是股票指数或加密货币的日收益；这里按 BTC、扣成本、分训练段和验证段重新检验。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(ORDER, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**D[i])))
    L += ["", "## 剩下的东西", "",
          "- 没有留下的。周一不扣成本的效应付不起成本，验证段 t 只有 %s。" % D["DOW1"]["mte_t"], "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy",
                                                  "py verify.py          # 4 条全部，约 20 秒；末尾一行是 “4 / 4 条和归档数字一致”",
                                                  "py verify.py DOW1     # 只跑一条",
                                                  "py selftest.py        # 自检，约 30 秒", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py moon.py            # 重新算月相，并和书上的例题、公开的月相时刻核对",
                                                  "py download_metrics.py && py download_cm.py   # 可选：重新下载、合成（metrics 约 4,000 个文件，下载慢）",
                                                  "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in ORDER]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**持仓量骤降、月相、周一效应、月初效应：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。BTC 的日历规则看择时超额和周期内的随机相位检验；事件类（信号出现就做多一笔）和“随手进场”比。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[%s](%s)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
         "- 复现：`py verify.py`（需要 pandas、numpy，约 20 秒）；单条用 `py verify.py DOW1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（持仓量、日历和月相、随手进场、择时超额、随机相位检验）、`moon.py`（新月、满月的时刻）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_metrics.py`、`download_cm.py`、`download_daily.py` 重新下载，`moon.py` 重新算月相", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。持仓量、合约日线、资金费来自它。",
         "- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。BTC、ETH 的每日价格来自它。",
         "- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics。细节见 [data/README.md](data/README.md)。"
         "这个仓库和 Coin Metrics、币安都没有关系，也没有得到它们的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "OI1": "“持仓量骤降之后是买点”。规则：BTC 或 ETH 的持仓量一天跌 8% 以上、价格也跌，收盘做多 7 天。",
    "MOON1": "“新月前后涨得多”（Yuan、Zheng、Zhu 2006 的月相效应）。规则：新月前后 15 天持有 BTC，其余的日子空仓。",
    "DOW1": "“BTC 周一涨得多”（Caporale、Plastun 2019）。规则：只在周一持有 BTC。",
    "TOM1": "月初效应（Lakonishok、Smidt 1988）。规则：月末最后一天到月初第 3 天持有 BTC。",
}


def main_section():
    n, first, last = len(IDS), E[ORDER[0]]["no"], E[ORDER[-1]]["no"]
    L = ["### %d–%d · 第二十轮事先登记的研究：持仓量骤降、月相、周一效应、月初效应（共用一个仓库）" % (first, last), "",
         "持仓量骤降后做多（事件类），新月前后、只在周一、月末到月初持有 BTC（日历规则）。规则和通过标准同样是事先登记的（[%s](%s%s)）。**登记 %d 个，%d 个失败**。" % (REG, BLOB, REG, N_REG, n), "",
         "- 累计 %d 个候选，Bonferroni 校正 3.511，门槛 t ≥ %.1f。币安 BTCUSDT、ETHUSDT 永续合约的持仓量和日线（Binance Vision）；Coin Metrics 社区数据的 BTC、ETH 每日价格（到 2026-05-23）；新月、满月自己算。每边 0.10%%。" % (N_CUM, HURDLE),
         "- 日历规则看**择时超额**和**周期内的随机相位检验**（以前的平移检验对按周期重复的规则不适用）；事件类和**随手进场**比。",
         "- 持仓量骤降之后的一周和随手挑的一周差不多；新月前后和满月前后没有差别；周一不扣成本还涨得多，但一周进出两次付不起成本；月初效应 2020 年以后没有了。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据许可见仓库的 data/README.md。" % (n, REPO, URL, BLOB), ""]
    for i in ORDER:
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
    json.dump(dict(study="第二十轮事先登记：持仓量骤降、月相、周一效应、月初效应", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (CC BY-NC-SA 4.0); Coin Metrics Community Data (CC BY-NC 4.0); lunar phases computed with Meeus, Astronomical Algorithms, ch. 49",
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in ORDER]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in ORDER]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
