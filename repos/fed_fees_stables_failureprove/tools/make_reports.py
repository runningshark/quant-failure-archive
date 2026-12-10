# -*- coding: utf-8 -*-
"""
生成 reports/ 下 4 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 110–113 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "fed_fees_stables_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["NL1", "FE", "UD1", "SSR1"]
ORDER = sorted(IDS, key=lambda i: E[i]["no"])
EVENT, TIMING = ("FE",), ("NL1", "UD1", "SSR1")
N_REG, N_CUM, HURDLE = 4, 108, 3.6
REG = "事先登记_第十九轮.md"
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"NL1": "fed_net_liquidity_timing", "FE": "fee_spike_short", "UD1": "usdt_dominance_timing", "SSR1": "stablecoin_supply_ratio_timing"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"NL1": "择时 · 美联储净流动性增加时持有 BTC", "FE": "日线 · 链上手续费创一年新高就做空", "UD1": "择时 · USDT 市占率低于 50 天平均时持有 BTC",
         "SSR1": "择时 · 稳定币供给比率低时持有 BTC"}
CONCL = {"NL1": "确认失败（不显著，换个算法就变负）", "FE": "确认失败（做空亏钱，笔数太少）", "UD1": "确认失败（其实是 BTC 的均线，验证段变弱）",
         "SSR1": "确认失败（低的时候买反而跑输）"}

# ---------- 结论用到的方向，先核对 ----------
NL1, FE, UD1, SSR1 = (E[i] for i in IDS)
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert 0 < NL1["all"]["t"] < 2 and NL1["variants"]["和 1 周前比"]["alpha"] < 0 and NL1["variants"]["只看总资产"]["alpha"] < 0 and NL1["shift"]["p"] > 0.05
assert FE["all"]["mean"] < 0 and FE["edge"]["mean"] > 0 and FE["edge"]["ctrl"] < -0.1 and FE["test"]["n"] == 2 and all(v["mean"] < 0 for v in FE["variants"].values())
assert 1.5 < UD1["all"]["t"] < 2 and UD1["train"]["t"] > UD1["test"]["t"] and UD1["variants"]["200 天平均"]["alpha"] < 0 and 0.01 < UD1["shift"]["p"] < 0.05
assert DG["UD1_vs_btc_ma50"]["agree"] > 0.8 and DG["UD1_vs_btc_ma50"]["alpha"] > UD1["all"]["alpha"]
assert SSR1["all"]["alpha"] < 0 and all(v["alpha"] < 0 for v in SSR1["variants"].values()) and SSR1["ret_out"] > 2 * SSR1["ret_in"]

SRC = {
    "NL1": "2022–2024 年流行的说法：“BTC 跟着美联储净流动性走”——净流动性 = 美联储总资产 − 财政部一般账户（TGA）− 逆回购，在增加就持有 BTC。",
    "FE": "“链上手续费暴涨就是见顶”：网络拥堵、手续费创新高，说明散户在 FOMO，之后要跌。",
    "UD1": "TradingView 上常见的看法：USDT 占加密货币总市值的比例（USDT.D）在上升，说明资金躲进稳定币，别持有 BTC。",
    "SSR1": "链上分析里的“稳定币供给比率”（SSR = BTC 市值 ÷ 稳定币市值）：比率低，说明场边的稳定币相对多（弹药多），之后会买入 BTC。",
}
CLAIMED = {i: "一般只有说理和几张图，没有扣成本、跨越不同行情、和对照比的统计。" for i in IDS}
CLAIMDATA = {i: "没有成本假设。" for i in IDS}
RULE = {
    "NL1": "H.4.1 每周四公布周三的数，第 t 天收盘时取“周三再过 2 天 ≤ 第 t 天”的最近一个周三；净流动性比 4 周前多，第 t+1 天就持有 BTC，否则空仓。每次进出 0.10%。",
    "FE": "每天的手续费（美元）= 手续费（币的个数）× 价格；第 t 天收盘时，第 t−7 到 t−1 天的平均不低于之前一年里每一天的这个平均 → 当天收盘做空这个币的 USDT 永续合约，拿 30 天。BTC、ETH 各自看各自的。",
    "UD1": "USDT 市占率 = USDT 的流通市值 ÷ 全部资产的市值合计；第 t 天收盘时，第 t−1 天的市占率低于第 t−50 到 t−1 天的平均 → 第 t+1 天持有 BTC，否则空仓。每次进出 0.10%。",
    "SSR1": "SSR = BTC 的流通市值 ÷（USDT + USDC 的流通市值）；第 t 天收盘时，第 t−1 天的 SSR 低于第 t−200 到 t−1 天的平均 → 第 t+1 天持有 BTC，否则空仓。每次进出 0.10%。",
}
DATA_LINE = {
    "NL1": "美联储理事会 H.4.1 的总资产、财政部一般账户、逆回购（每周三）；Coin Metrics 社区数据的 BTC 每日价格，2013-01-01 到 2026-05-23。",
    "FE": "Coin Metrics 社区数据的 BTC、ETH 每天的手续费和价格；币安 BTCUSDT、ETHUSDT 永续合约的日收盘价和资金费，信号从 2020-04-01 到 2026-05-24。",
    "UD1": "Coin Metrics 社区数据的 USDT 市值和全部资产的市值合计、BTC 每日价格，2019-02-20 到 2026-05-23。",
    "SSR1": "Coin Metrics 社区数据的 BTC、USDT、USDC 市值和 BTC 每日价格，2019-07-20 到 2026-05-23。",
}
SPLIT = {"NL1": "2020-01-01", "FE": "2024-01-01", "UD1": "2023-01-01", "SSR1": "2023-01-01"}
CTRL = {"FE": "随手进场：同一个币、同样做空、同样拿 30 天，进场日从前后 90 天里随机抽 20 次（去掉前后 7 天，只抽拿满 30 天的日子）"}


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
    if i == "FE":
        o.update(bn=n0(DG["FE_BTCUSDT"]["n"]), bm=pc(DG["FE_BTCUSDT"]["net"]), bc=pc(DG["FE_BTCUSDT"]["ctrl"]),
                 en=n0(DG["FE_ETHUSDT"]["n"]), em=pc(DG["FE_ETHUSDT"]["net"]), ec=pc(DG["FE_ETHUSDT"]["ctrl"]))
    if i in ("NL1", "SSR1"):
        Y = E[i]["yearly"]
        dn = [y for y, v in Y.items() if v["hold"] < 0]
        up = [y for y, v in Y.items() if v["hold"] > 1]
        if i == "NL1":
            assert all(Y[y]["rule"] > Y[y]["hold"] for y in dn) and all(Y[y]["rule"] < Y[y]["hold"] for y in up)
        o.update(down="、".join(dn), up="、".join(up), **{"y%s_%s" % (k, y): (pu(v["in_market"]) if k == "in" else pc(v[k], 0))
                                                        for y, v in Y.items() for k in ("rule", "hold", "in")})
    if i == "SSR1":
        Y = E[i]["yearly"]
        assert Y["2022"]["in_market"] == 1 and Y["2023"]["in_market"] < 0.3 and Y["2024"]["in_market"] < 0.3
        assert Y["2023"]["rule"] < Y["2023"]["hold"] / 2 and Y["2024"]["rule"] < Y["2024"]["hold"] / 2
    if i == "UD1":
        m = DG["UD1_vs_btc_ma50"]
        o.update(agree=pu(m["agree"]), mal=pc(m["alpha"], 1), mat=tt(m["t"]))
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
             "**训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；平移检验 p = {p}（{ns} 种平移）。** 持有的日子 BTC 年化 {rin}（波动 {vin}），空仓的日子 {rout}（波动 {vout}）。".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    X = {
        "NL1": "**不显著，换个算法就变负。** 变体“和 1 周前比”{v1}、“只看总资产”{v4}。分年度看，BTC 下跌的年份（{down}）规则都少亏，BTC 翻倍以上的年份（{up}）规则都少赚很多。",
        "FE": "**分币种看（登记之外）：比在前后的日子里随便哪天做空亏得少，但还是亏。** BTC {bn} 笔每笔 {bm}（随手进场 {bc}），ETH {en} 笔每笔 {em}（随手进场 {ec}）：手续费创新高之后的 30 天，价格平均还在涨，只是比前后的日子涨得少。只有 {n} 笔，验证段 2 笔。",
        "UD1": "**其实是 BTC 的均线（登记之外）。** 和“BTC 高于 50 天均线就持有”在 {agree} 的日子里仓位相同；同样的日子、同样的成本，BTC 50 天均线规则的择时超额是 {mal}（t {mat}）。USDT 的市值变化慢，市占率的涨跌主要来自分母（全部资产的市值），也就是行情本身。",
        "SSR1": "**比率低的时候买，反而跑输。** 2022 年熊市全程满仓（规则 {yrule_2022}）；2023、2024 年的上涨里大部分时间空仓（满仓 {yin_2023}、{yin_2024} 的时间），一直持有 {yhold_2023}、{yhold_2024}，规则只有 {yrule_2023}、{yrule_2024}。",
    }[i].format(**o)
    return L[:1] + [X] + L[1:]


LEFT = {"NL1": "没有。", "FE": "没有；只有 {n} 笔。", "UD1": "没有。它和 BTC 的均线规则几乎是同一个东西（第三轮的 BTC 指标规则还在“待观察”，里面就有均线这一类）。", "SSR1": "没有。"}
ONE = {
    "NL1": "择时超额 {alpha}（t {t}），平移检验 p = {p}；变体“和 1 周前比”{v1}；一块钱变成 {r1}，一直持有是 {h1}。",
    "FE": "{n} 笔每笔扣成本后 {mean}（t {t}），做空亏钱；随手做空更亏（不扣成本平均 {ctrl}），所以超出随手进场 {edge}（t {edge_t}），但笔数太少。",
    "UD1": "择时超额 {alpha}（t {t}），训练段 {tr}、验证段 {te}，平移检验 p = {p}；它和 BTC 50 天均线规则 {agree} 的日子仓位相同。",
    "SSR1": "择时超额 {alpha}（t {t}），4 个变体全部为负；比率低的时候买，反而跑输一直持有。",
}
KEYNUM = {
    "NL1": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
    "FE": "每笔净 **{mean}**，t {t}；{n} 笔",
    "UD1": "择时超额 **{alpha}**，t {t}；验证段 {te}，和 BTC 50 天均线 {agree} 相同",
    "SSR1": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
}
DEFECTS = [
    "择时规则满仓是 1 份 BTC、空仓是现金（不计利息），价格用 Coin Metrics 的每日参考价，每次进出 0.10%；FE 做空永续合约，按日收盘价成交，没有滑点，每边 0.10%，资金费照算。",
    "Coin Metrics 某一天的数按第二天才能拿到算，所以第 t 天收盘只用第 t−1 天及以前的数；H.4.1 每周四公布周三的数，规则从这个周三之后的第 2 天（周五）收盘起才用它。",
    "写登记的时候已经知道前几轮的结果（美国 M2、美元、实际利率择时失败，稳定币供应增长还在“待观察”）。",
    "累计登记了 %d 个候选，Bonferroni 校正是 3.501，门槛往上取一位小数定在 %.1f。这一轮 4 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据和许可见 [data/README.md](%sdata/README.md)：美联储理事会（公有领域）、Coin Metrics 社区数据（CC BY-NC 4.0）、Binance Vision（CC BY-NC-SA 4.0）。这个仓库和这些机构都没有关系。",
]
OWN_DEFECT = {
    "NL1": "逆回购用的是 H.4.1 的合计（含外国官方账户），不是纽约联储的隔夜逆回购工具；流行说法里两种都有人用。只看了 4 周的变化。",
    "FE": "只有 17 笔（BTC 9、ETH 8），验证段 2 笔；手续费用的是 Coin Metrics 的每日合计，不是 gas 价格。",
    "UD1": "全部资产的市值合计里资产个数会变（70 到 119 个；2019-01-01 是 72 个，2026-05-23 是 107 个），新资产加进来时市占率会跳一下；数据到 2026-05-23。",
    "SSR1": "只算了 USDT、USDC 两种稳定币；数据到 2026-05-23。",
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
    else:
        rows = ["| 年份 | 规则 | 一直持有 | 满仓的时间 |", "|---|---|---|---|"]
        for y, v in r["yearly"].items():
            rows.append("| %s | %s | %s | %s |" % (y, pc(v["rule"], 0), pc(v["hold"], 0), pu(v["in_market"])))
    return "\n".join(rows)


def method(i):
    if i in EVENT:
        return ("- 判定用的统计量：每笔的净收益（方向 × 价格涨跌 − 资金费 − 两边成本），按平仓日加总成每天的组合收益，看 t（Newey-West，滞后 10 天）；"
                "再和%s比，超出的部分（不扣手续费）按进场日加总看 t。通过要求两者都为正且 t ≥ %.1f。" % (CTRL[i], HURDLE))
    return ("- 判定用的统计量（和第九、十六、十八轮相同）：把规则每天的净收益对 BTC 当天的涨跌回归，截距（年化）就是择时超额，看它的 t（Newey-West，滞后 10 天）；"
            "平移检验：把整条仓位序列相对于价格首尾相接地平移（180 天到 N−180 天的每一种%s），p = 平移后的超额不低于真实超额的比例。通过要求 t ≥ %.1f、p ≤ 0.001。" % ("", HURDLE))


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十九轮事先登记的研究（美联储净流动性、链上手续费、USDT 市占率、稳定币供给比率），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + DATA_LINE[i] + "来源和许可见 [data/README.md](../data/README.md)。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《%s》](../%s)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。" % (REG[:-3], REG),
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%%（市价）%s。另做成本翻倍和晚一步执行两项压力测试。" % (
             "；永续合约的资金费照算" if i in EVENT else "；现货，没有资金费；空仓时的现金不计利息"),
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
    return "择时超额 " + o["alpha"], o["t"], "平移检验 p", o["p"]


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 主要数字 | t | 和对照比 | t / p | 档案 |", "|---|---|---|---|---|---|---|---|---|"]
    for i in ORDER:
        a, b, c, d = main_num(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (E[i]["no"], i, E[i]["name"], CONCL[i], a, b, c, d, FILE[i]))
    return "\n".join(rows)


METHOD_COMMON = [
    "- 数据来源与区间：美联储理事会 H.4.1（总资产、财政部一般账户、逆回购，每周三）；Coin Metrics 社区数据的 BTC、ETH 手续费和价格、BTC、USDT、USDC 市值、全部资产市值合计、BTC 每日价格（到 2026-05-23）；"
    "Binance Vision 的 BTCUSDT、ETHUSDT 永续合约日线和资金费。来源和许可见 [data/README.md](data/README.md)。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 4 个候选的规则和通过标准写进[《%s》](%s)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。" % (REG[:-3], REG),
    "- 成本假设（手续费、滑点、资金费、借贷利息）：择时规则每次进出 0.10%，空仓的现金不计利息；FE 每边 0.10%，永续合约的资金费照算。",
    "- 是否样本外：是。NL1 训练段到 2019 年底；UD1、SSR1 到 2022 年底；FE 到 2023 年底。",
    "- **择时规则（NL1、UD1、SSR1）**：只做 BTC，满仓或空仓；看**择时超额**（每天的净收益对 BTC 当天涨跌回归的截距）和**平移检验**（和第九、十六、十八轮相同）。",
    "- **事件类（FE）**：信号出现就做空一笔，每笔 1 份资金。和**随手进场**比：同一个币、同样做空、同样拿 30 天，进场日从前后 90 天里随机抽 20 次，只抽在币池里、拿满 30 天的日子。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.501，往上取一位小数，t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、择时仓位完全不变；不用 numpy、pandas 另写一遍 FE 和三条择时规则，结果都一致；择时超额的 t 另用矩阵写法算一遍；"
    "安慰剂（把随手进场当成“真实的”，或用和价格无关的随机仓位）：t 以 0 为中心、标准差约 1，平移检验的 p 大致均匀。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十九轮：美联储净流动性、链上手续费创新高、USDT 市占率、稳定币供给比率（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "## 一句话结论", "",
         "美联储净流动性增加时持有 BTC、链上手续费创一年新高就做空、USDT 市占率低于 50 天平均时持有 BTC、稳定币供给比率低时持有 BTC：4 个全部失败。"
         "净流动性的规则不显著、换个算法就变负；USDT 市占率其实是 BTC 的均线（%s 的日子仓位相同）；稳定币供给比率低的时候买反而跑输；手续费创新高之后做空只有 %s 笔，还是亏的。" % (D["UD1"]["agree"], D["FE"]["n"]), "",
         "## 原始声称", "",
         "- 作者 / 出处：“BTC 跟着美联储净流动性走”；“手续费暴涨就是见顶”；“USDT.D 上升是避险”；“稳定币供给比率低就是弹药多”。",
         "- 声称的收益、回撤、样本外区间：一般只有说理和几张图。",
         "- 声称使用的数据与成本假设：没有成本假设。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(ORDER, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**D[i])))
    L += ["", "## 剩下的东西", "",
          "- 没有留下的。UD1 和 BTC 的均线规则几乎是同一个东西；FE 只有 %s 笔。" % D["FE"]["n"], "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy",
                                                  "py verify.py          # 4 条全部，约 30 秒；末尾一行是 “4 / 4 条和归档数字一致”",
                                                  "py verify.py UD1      # 只跑一条",
                                                  "py selftest.py        # 自检，约 1 分钟", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_more.py && py build_data.py   # 可选：重新下载、合成（UD1 的分母要先放第十五轮的 dominance_daily.csv）",
                                                  "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in ORDER]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**美联储净流动性、链上手续费创新高、USDT 市占率、稳定币供给比率：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。BTC 的满仓 / 空仓择时看择时超额和平移检验；事件类（信号出现就做空一笔）和“随手进场”比。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[%s](%s)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
         "- 复现：`py verify.py`（需要 pandas、numpy，约 30 秒）；单条用 `py verify.py UD1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（净流动性、手续费、稳定币市占率和供给比率、随手进场、择时超额、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_more.py`、`download_cm.py`、`download_daily.py` 重新下载，`build_data.py` 合成", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "- 美联储理事会 H.4.1：公开数据，注明来源（Board of Governors of the Federal Reserve System）。",
         "- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。手续费、市值、BTC 价格来自它。",
         "- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。",
         "- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics（NL1 注明美联储理事会）。细节见 [data/README.md](data/README.md)。"
         "这个仓库和美联储、Coin Metrics、币安都没有关系，也没有得到它们的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "NL1": "“BTC 跟着美联储净流动性走”。规则：净流动性（总资产 − 财政部一般账户 − 逆回购）比 4 周前多就持有 BTC，否则空仓。",
    "FE": "“链上手续费暴涨就是见顶”。规则：BTC 或 ETH 的手续费（7 天平均，美元）创一年新高，做空这个币 30 天。",
    "UD1": "“USDT 市占率上升是避险”。规则：USDT 市占率低于 50 天平均就持有 BTC，否则空仓。",
    "SSR1": "“稳定币供给比率低就是弹药多”。规则：BTC 市值 ÷（USDT + USDC 市值）低于 200 天平均就持有 BTC，否则空仓。",
}


def main_section():
    n, first, last = len(IDS), E[ORDER[0]]["no"], E[ORDER[-1]]["no"]
    L = ["### %d–%d · 第十九轮事先登记的研究：美联储净流动性、链上手续费、USDT 市占率、稳定币供给比率（共用一个仓库）" % (first, last), "",
         "美联储净流动性、USDT 市占率、稳定币供给比率（BTC 择时），链上手续费创一年新高就做空（事件类）。规则和通过标准同样是事先登记的（[%s](%s%s)）。**登记 %d 个，%d 个失败**。" % (REG, BLOB, REG, N_REG, n), "",
         "- 累计 %d 个候选，Bonferroni 校正 3.501，门槛从这一轮起是 t ≥ %.1f。美联储理事会 H.4.1；Coin Metrics 社区数据（手续费、市值、BTC 价格，到 2026-05-23）；币安 BTCUSDT、ETHUSDT 永续合约（Binance Vision）。每次进出 0.10%%。" % (N_CUM, HURDLE),
         "- BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**；事件类和**随手进场**比。",
         "- 净流动性的规则不显著、换个算法就变负；USDT 市占率其实是 BTC 的均线；稳定币供给比率低的时候买反而跑输；手续费创新高之后做空只有 %s 笔，还是亏的。" % g("FE")["n"],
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
    json.dump(dict(study="第十九轮事先登记：美联储净流动性、链上手续费、USDT 市占率、稳定币供给比率", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Federal Reserve Board H.4.1; Coin Metrics Community Data (CC BY-NC 4.0); Binance Vision (CC BY-NC-SA 4.0)",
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
