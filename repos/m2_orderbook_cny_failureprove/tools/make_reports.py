# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 104–109 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "m2_orderbook_cny_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["B1", "M4", "OB1", "OB2", "FS1", "CNY"]
ORDER = sorted(IDS, key=lambda i: E[i]["no"])
EVENT, TIMING = ("B1", "OB2", "FS1"), ("M4", "OB1", "CNY")
N_REG, N_CUM, HURDLE = 6, 104, 3.5
REG = "事先登记_第十八轮.md"
M = lambda s: s.replace("-", "−")
tt = lambda x: M("%.2f" % x)
pc = lambda x, d=2: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pa = lambda x, d=2: "%.*f%%" % (d, abs(100 * x))
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"B1": "breadth_thrust_long_btc", "M4": "us_m2_lag_timing", "OB1": "orderbook_bid_heavy_timing", "OB2": "orderbook_extreme_imbalance",
        "FS1": "short_before_funding", "CNY": "flat_before_chinese_new_year"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"B1": "日线 · 广度推力后做多 BTC", "M4": "择时 · 美国 M2 增长时持有 BTC（滞后 70 天）", "OB1": "择时 · 订单簿买盘厚时持有 BTC",
         "OB2": "日线 · 订单簿极端失衡跟着做", "FS1": "1 小时 · 资金费高时结算前做空", "CNY": "择时 · 春节前两周空仓（BTC）"}
CONCL = {"B1": "确认失败（不如随手挑一天买）", "M4": "确认失败（错过了 2023 年的上涨）", "OB1": "确认失败（没有预测力，换仓太多）",
         "OB2": "确认失败（扣成本后接近 0）", "FS1": "确认失败（结算前后价格反而在涨）", "CNY": "确认失败（春节前多数年份在涨）"}

# ---------- 结论用到的方向，先核对 ----------
B1, M4, OB1, OB2, FS1, CNY = (E[i] for i in IDS)
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert B1["all"]["t"] < 1 and B1["edge"]["mean"] < 0 and B1["edge"]["ctrl"] > B1["edge"]["actual"] and B1["test"]["mean"] < 0
assert M4["all"]["alpha"] < 0 and M4["shift"]["p"] > 0.3 and M4["switches"] == 5 and M4["yearly"]["2023"]["rule"] < M4["yearly"]["2023"]["hold"] / 3
assert OB1["all"]["alpha"] < 0 and abs(OB1["other"]["零成本"]["t"]) < 1 and OB1["switches"] > 500 and abs(DG["OB1_ic_1"]["t"]) < 1
assert abs(OB2["all"]["t"]) < 1 and abs(OB2["edge"]["t"]) < 1 and OB2["long"]["mean"] > 0 > OB2["short"]["mean"]
assert FS1["all"]["mean"] < 0 and FS1["all"]["t"] < -2.5 and FS1["px_mean"] < 0 < FS1["fund_mean"] and FS1["edge"]["mean"] < 0 and FS1["edge"]["t"] > -2
P = DG["FS1_profile"]
assert P["0"]["t"] > 5 and P["0"]["mean"] < 0.002 and P["-1"]["mean"] > 0 and abs(P["-1"]["t"]) < 2 and DG["FS1_h0_by_time"]["t"] < 2
assert CNY["all"]["alpha"] < 0 and CNY["ret_out"] > 2 * CNY["ret_in"] and sum(1 for _, r in DG["CNY_windows"] if r > 0) == 9 and len(DG["CNY_windows"]) == 14

SRC = {
    "B1": "Martin Zweig 的“广度推力”（Breadth Thrust）：上涨家数占比的 10 天指数平均在 10 个交易日之内从 40% 以下升到 61.5% 以上，说明普涨开始，之后会有一段上涨。股票里很有名，加密货币里也有人看“有多少币在涨”。",
    "M4": "2024–2025 年流传很广的说法：“BTC 跟着（全球）M2 走，滞后大约 10 周”——流动性扩张，BTC 就涨。这里只能用美国的 M2。",
    "OB1": "“买盘墙”的说法：离中间价 1% 以内挂的买单比卖单多，价格接下来会涨（不少看盘工具都显示买卖盘比例）。",
    "OB2": "同一类说法的事件版：某一天订单簿的买卖失衡偏离平时很多，跟着失衡的方向做。",
    "FS1": "交易里的说法：资金费很高时，做多的人在结算前平仓以免付钱，价格在结算前会跌；结算后再反弹。",
    "CNY": "中文币圈的说法：“春节前砸盘”——大家卖币换钱过年，BTC 在春节前两周会跌。",
}
CLAIMED = {i: "一般只有说理和几个例子，没有扣成本、跨越不同行情、和对照比的统计。" for i in IDS}
CLAIMED.update({"B1": "股票里只有十几次信号的统计（信号之后 6–12 个月平均为正）；加密货币里一般只有例子。",
                "M4": "一般是把 BTC 和往后挪 10 周的 M2 画在一张图上，没有交易规则和成本。"})
CLAIMDATA = {i: "没有成本假设。" for i in IDS}
CLAIMDATA.update({"B1": "股票的涨跌家数（纽约证交所），没有成本假设。", "M4": "多数用全球 M2（各国央行的数据加汇率），没有成本假设。"})
RULE = {
    "B1": "每天，当季币池里当天和前一天都有永续收盘价的币，上涨家数 ÷（上涨 + 下跌）；取 10 天指数平均 e（e_t = e_{t−1} + 2/11 ·（比例 − e_{t−1})）。"
          "第 t 天 e > 0.615，而且第 t−10 到 t−1 天里 e 有一天 < 0.40 → 当天收盘做多 BTCUSDT 永续合约，拿 30 天。有持仓时不看新信号。",
    "M4": "第 t 天收盘时，取“月底再过 70 天 ≤ 第 t 天”的最近一个月的 M2（H.6，季节调整）；它比之前第 3 个月的高，第 t+1 天就持有 BTC，否则空仓。每次进出 0.10%。",
    "OB1": "BTCUSDT 永续的订单簿，第 t 天所有快照里离中间价 1% 以内的买单金额之和 B 和卖单金额之和 A，失衡 I = (B − A) ÷ (B + A)；I > 0 → 第 t+1 天持有 BTC 现货，否则空仓；没有数据（或快照不到 1,000 个）的日子仓位不变。每次进出 0.10%。",
    "OB2": "BTCUSDT、ETHUSDT 永续各自的 I（同 OB1），和前 30 天（至少 20 天有值）的平均比，偏离 ≥ 2 个标准差 → 当天收盘做多，拿 3 天；≤ −2 个标准差 → 做空，拿 3 天。同一个合约有持仓时不看新信号。",
    "FS1": "每个合约每次资金费结算（整点 H），上一次结算的费率 ≥ 0.05% → 在 H 前 1 小时那根 K 线开盘时做空，拿到 H 开始的那根收盘（2 根，跨过结算）；收益 = −价格涨跌 + 这次的费率（做空的一方在费率为正时收钱）− 两边成本。",
    "CNY": "平时一直持有 BTC；每年春节（正月初一）前 14 天空仓：春节前第 15 天收盘卖出，前 1 天收盘买回。每次进出 0.10%。",
}
DATA_LINE = {
    "B1": "币安 U 本位永续合约的日收盘价和资金费，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币。",
    "M4": "美联储理事会 H.6 的 M2（季节调整，月度）；Coin Metrics 社区数据的 BTC 每日价格，2013-01-01 到 2026-05-23。",
    "OB1": "币安 BTCUSDT 永续合约的订单簿深度快照（bookDepth，大约每 30 秒一次），BTCUSDT 现货的日收盘价，2023-01-01 到 2026-10-31。",
    "OB2": "币安 BTCUSDT、ETHUSDT 永续合约的订单簿深度快照、日收盘价、资金费，2023-01-01 到 2026-10-31。",
    "FS1": "币安 U 本位永续合约的 1 小时 K 线和每次资金费结算的费率，2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币。",
    "CNY": "2013–2026 年的春节日期；Coin Metrics 社区数据的 BTC 每日价格，2013-01-01 到 2026-05-23。",
}
SPLIT = {"B1": "2024-01-01", "M4": "2020-01-01", "OB1": "2025-01-01", "OB2": "2025-01-01", "FS1": "2024-01-01", "CNY": "2020-01-01"}
CTRL = {
    "B1": "随手进场：同样做多 BTC、拿 30 天，进场日从前后 90 天里随机抽 20 次（去掉前后 7 天，只抽拿满 30 天的日子）",
    "OB2": "随手进场：同一个合约、同一个方向、同样拿 3 天，进场日从前后 30 天里随机抽 20 次（去掉前后 3 天）",
    "FS1": "随手进场：同一个合约、同样做空、同样拿 2 根，进场那一根从前后 30 天里随机抽 20 次（去掉前后 48 小时），只比价格的涨跌",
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
    if i == "FS1":
        o.update(px=pa(r["px_mean"], 3), fund=pa(r["fund_mean"], 3), p0a=pa(P["0"]["mean"], 3), pm3=pc(P["-3"]["mean"], 3), pm3t=tt(P["-3"]["t"]), pm1=pc(P["-1"]["mean"], 3), pm1t=tt(P["-1"]["t"]),
                 p0=pc(P["0"]["mean"], 3), p0t=tt(P["0"]["t"]), p1=pc(P["1"]["mean"], 3), p2=pc(P["2"]["mean"], 3), pall=pc(DG["FS1_same_days_hour_mean"], 3),
                 p0T=pc(DG["FS1_h0_by_time"]["mean"], 3), p0Tt=tt(DG["FS1_h0_by_time"]["t"]), nT=n0(DG["FS1_h0_by_time"]["n_times"]))
    if i == "CNY":
        w = DG["CNY_windows"]
        up = sum(1 for _, x in w if x > 0)
        vals = sorted(x for _, x in w)
        o.update(up=str(up), down=str(len(w) - up), wmean=pc(sum(x for _, x in w) / len(w), 1), wmed=pc((vals[6] + vals[7]) / 2, 1),
                 wl="、".join("%s 年 %s" % (d[:4], pc(x, 1)) for d, x in w))
    if i == "OB1":
        o.update(ic1="%.3f" % DG["OB1_ic_1"]["ic"], ic1t=tt(DG["OB1_ic_1"]["t"]), ic2="%.3f" % DG["OB1_ic_2"]["ic"], ic5="%.3f" % DG["OB1_ic_5"]["ic"],
                 ic5t=tt(DG["OB1_ic_5"]["t"]), fee=pa(r["switches"] * 0.001 / (1400 / 365.0), 0))
    if i == "M4":
        o.update(trades="；".join("%s %s（%s 美元）" % (x["day"], "买" if x["to"] == 1 else "卖", n0(x["price"])) for x in r["trades"][1:]),
                 r23=pc(r["yearly"]["2023"]["rule"], 0), h23=pc(r["yearly"]["2023"]["hold"], 0), r24=pc(r["yearly"]["2024"]["rule"], 0), h24=pc(r["yearly"]["2024"]["hold"], 0))
    if i == "B1":
        o.update(med=pc(DG["B1_median"]))
    return o


VAR_E = "{v1lab} {v1n} 笔 {v1}（t {v1t}），{v2lab} {v2n} 笔 {v2}（t {v2t}），{v3lab} {v3n} 笔 {v3}（t {v3t}），{v4lab} {v4n} 笔 {v4}（t {v4t}）"
VAR_P = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o = g(i)
    if i in EVENT:
        L = ["**扣成本后每笔 {mean}（t {t}）。** {n} 笔（每年约 {npy} 笔），胜率 {win}，平均赚 {aw}、亏 {al}；不扣成本每笔 {gross}，成本 {cost}。".format(**o),
             ("**和随手进场比：** 随手进场平均 {ctrl}，真实的 {actual}，超出 {edge}（t {edge_t}）；训练段超出 {etr}，验证段 {ete}。" + ("（只比价格的涨跌）" if i == "FS1" else "")).format(**o),
             "**训练段每笔 {tr}（t {tr_t}，{n_tr} 笔），验证段 {te}（t {te_t}，{n_te} 笔）。**".format(**o),
             ("**邻近变体：** " + VAR_E + "；压力测试 " + STR + "。").format(**o)]
    else:
        L = ["**择时超额 {alpha}（年化，t {t}）。** 满仓 {inm} 的时间，进出 {sw} 次；一块钱变成 {r1}，一直持有是 {h1}；夏普 {rs} 对 {hs}，最大回撤 {rmdd} 对 {hmdd}。".format(**o),
             "**训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；平移检验 p = {p}（{ns} 种平移）。** 持有的日子 BTC 年化 {rin}（波动 {vin}），空仓的日子 {rout}（波动 {vout}）。".format(**o),
             ("**邻近变体：** " + VAR_P + "；压力测试 " + STR + "。").format(**o)]
    X = {
        "B1": "**信号之后 30 天平均是涨的，但随手挑一天买涨得更多。** 每笔中位数 {med}；广度的比例只能是 0、0.1、…、1（币池只有 10 个币），指数平均在 40% 和 61.5% 之间来回很常见，6 年半有 {n} 次“推力”，不像股票里那样罕见。",
        "M4": "**规则只空过两段仓，正好错过 2023 年的上涨（登记之外）。** 进出：{trades}。2023 年规则 {r23}、一直持有 {h23}；2024 年 {r24}、{h24}。M2 的 3 个月增长 2012 年以后只有 2022-05 到 2023-11（2023-07 除外）是负的。",
        "OB1": "**失衡对第二天的涨跌没有预测力，换仓又太多（登记之外）。** 当天 1% 以内的失衡和第二天 BTC 涨跌的排名相关 {ic1}（t {ic1t}），2% 以内 {ic2}，5% 以内 {ic5}（t {ic5t}）；不扣成本的择时超额 {zc}（t {zc_t}），进出 {sw} 次，一年的成本大约 {fee}。",
        "OB2": "**做多、做空都只比随手进场好一点点。** 做多 {ln} 笔每笔 {lm}（超出随手进场 {le}），做空 {sn} 笔 {sm}（超出 {se}）。",
        "FS1": "**结算前没有抛压，结算开始的那 1 小时反而在涨（登记之外）。** 上一次费率 ≥ 0.05% 的结算，前后每一根 1 小时 K 线的平均涨跌：结算前 3 小时那根 {pm3}（t {pm3t}），前 1 小时 {pm1}（t {pm1t}），"
               "结算开始的那 1 小时 {p0}（t {p0t}；但同一时刻常有好几个币一起结算，按结算时刻先平均（{nT} 个时刻）只剩 {p0T}、t {p0Tt}），之后 {p1}、{p2}；同样的币、同样的日子里所有小时平均 {pall}。做空 2 小时每笔价格上亏 {px}，收到的资金费平均只有 {fund}。",
        "CNY": "**春节前多数年份在涨（登记之外）。** 14 年里春节前 14 天 BTC 涨了 {up} 年、跌了 {down} 年，平均 {wmean}，中位数 {wmed}：{wl}。",
    }[i].format(**o)
    return L[:1] + [X] + L[1:]


LEFT = {
    "B1": "没有。",
    "M4": "没有。这一条只用了美国的 M2，流行说法里多数是全球 M2，没有测到。",
    "OB1": "没有。",
    "OB2": "没有。",
    "FS1": "没有。结算开始的那 1 小时平均涨 {p0a}，按币逐笔算 t {p0t}，但按结算时刻先平均只剩 t {p0Tt}，而且比市价单的来回成本（0.20%）小。",
    "CNY": "没有。",
}
ONE = {
    "B1": "{n} 笔每笔 {mean}（t {t}），随手挑一天买、同样拿 30 天平均 {ctrl}，比信号还高；验证段每笔 {te}。",
    "M4": "择时超额 {alpha}（t {t}），平移检验 p = {p}；规则 2022-08 到 2024-03 大部分时间空仓，错过了 2023 年的上涨；一块钱变成 {r1}，一直持有是 {h1}。",
    "OB1": "择时超额 {alpha}（t {t}），不扣成本也只有 {zc}；失衡对第二天的涨跌没有预测力，3 年 10 个月进出 {sw} 次。",
    "OB2": "{n} 笔每笔 {mean}（t {t}），超出随手进场 {edge}（t {edge_t}）；成本翻倍后为负。",
    "FS1": "{n} 笔每笔 {mean}（t {t}），显著为负：做空 2 小时价格上每笔亏 {px}，资金费只收回 {fund}；结算开始的那 1 小时平均反而涨 {p0a}。",
    "CNY": "择时超额 {alpha}（t {t}），4 个变体里 3 个为负；14 年里春节前 14 天 BTC 涨了 {up} 年，空仓的日子 BTC 年化 {rout}。",
}
KEYNUM = {
    "B1": "每笔净 **{mean}**，t {t}；随手进场 {ctrl}",
    "M4": "择时超额 **{alpha}**，t {t}；1 → {r1}（持有 {h1}）",
    "OB1": "择时超额 **{alpha}**，t {t}；不扣成本 {zc}",
    "OB2": "每笔净 **{mean}**，t {t}；超出随手进场 {edge}",
    "FS1": "每笔净 **{mean}**，t {t}；结算后 1 小时反而涨 {p0a}",
    "CNY": "择时超额 **{alpha}**，t {t}；春节前 14 天 14 年里涨了 {up} 年",
}
DEFECTS = [
    "日线只有收盘价，进出场都按收盘价成交（FS1 按 1 小时 K 线的开盘价进、收盘价出），没有滑点；成本每边 0.10%，永续合约的资金费照算（择时规则用现货，没有资金费）。",
    "事件类每笔记 1 份资金、不复利；择时规则满仓是 1 份 BTC 现货、空仓是现金（不计利息）。",
    "写登记的时候已经知道前几轮的结果（宏观择时、日历规则、订单流都失败了，第十六轮有两个周期规则通过）；币池和以前各轮相同。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据和许可见 [data/README.md](%sdata/README.md)：Binance Vision（CC BY-NC-SA 4.0）、美联储理事会（公有领域）、Coin Metrics 社区数据（CC BY-NC 4.0）。这个仓库和这些机构都没有关系。",
]
OWN_DEFECT = {
    "B1": "币池只有 10 个币，涨跌家数的比例很粗；没有用更多的币（用后来才进币池的币会有前视偏差）。",
    "M4": "只用了美国的 M2（全球 M2 要各国央行的数据和汇率，没有找到条款清楚、能随研究公开的来源）；H.6 的历史数据会修订，今天下载的数字和当时公布的不完全一样。",
    "OB1": "订单簿只有 2023 年以后的数据，只看了 BTCUSDT 永续一家交易所；挂单可以随时撤，“买盘墙”有一部分是假的挂单，这里分不出来。",
    "OB2": "同 OB1；只有 BTC、ETH 两个合约，2023–2026 年。",
    "FS1": "只用了 1 小时 K 线，结算前后几分钟的走势看不到；资金费的结算间隔有 8、4、2、1 小时，门槛按每次的费率算；验证段（2024 年起）只有 427 次。",
    "CNY": "只有 14 个春节；BTC 价格用的是 Coin Metrics 的参考价（UTC 0 点），不是某一家交易所的成交价。",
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
    return ("- 判定用的统计量（和第九、十六轮相同）：把规则每天的净收益对 BTC 当天的涨跌回归，截距（年化）就是择时超额，看它的 t（Newey-West，滞后 10 天）；"
            "平移检验：把整条仓位序列相对于价格首尾相接地平移（180 天到 N−180 天的每一种%s），p = 平移后的超额不低于真实超额的比例。通过要求 t ≥ %.1f、p ≤ 0.001。" % (
                "，不用离 365.25 天整数倍 60 天以内的" if i == "CNY" else "", HURDLE))


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十八轮事先登记的研究（广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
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
    "- 数据来源与区间：币安官方数据站 Binance Vision 的 48 个 U 本位永续合约日线、资金费、1 小时 K 线和每次资金费结算的费率，BTCUSDT 现货日线，BTCUSDT、ETHUSDT 永续合约的订单簿深度快照（2023 年起）；"
    "美联储理事会 H.6 的 M2；Coin Metrics 社区数据的 BTC 每日价格（2013–2026-05）。来源和许可见 [data/README.md](data/README.md)。",
    "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。写模拟代码和算收益之前，把 6 个候选的规则和通过标准写进[《%s》](%s)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。" % (REG[:-3], REG),
    "- 成本假设（手续费、滑点、资金费、借贷利息）：每边 0.10%（市价），永续合约的资金费照算；择时规则每次进出 0.10%，空仓的现金不计利息。",
    "- 是否样本外：是。B1、FS1 训练段到 2023 年底；OB1、OB2 到 2024 年底（订单簿 2023 年才有）；M4、CNY 到 2019 年底（2013 年起的价格）。",
    "- **事件类（B1、OB2、FS1）**：信号出现就开一笔，每笔 1 份资金。和**随手进场**比：同一个币、同一个方向、同样拿多久，进场时刻随机抽 20 次（B1 从前后 90 天、FS1 从前后 30 天的 1 小时 K 线里抽），只抽在币池里、拿满所需数据的时刻。",
    "- **择时规则（M4、OB1、CNY）**：只做 BTC 现货，满仓或空仓；看**择时超额**（每天的净收益对 BTC 当天涨跌回归的截距）和**平移检验**（和第九、十六轮相同）。",
    "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.491，取 t ≥ %.1f。" % (N_CUM, HURDLE),
    "- 自检（`selftest.py`）：截短数据后截止日以前的交易、对照、择时仓位完全不变；不用 numpy、pandas 另写一遍 B1、OB2、FS1 和三条择时规则，结果都一致；择时超额的 t 另用矩阵写法算一遍；"
    "安慰剂（把随手进场当成“真实的”，或用和价格无关的随机仓位）：t 以 0 为中心、标准差约 1，平移检验的 p 大致均匀。",
]


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十八轮：广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "## 一句话结论", "",
         "广度推力后做多 BTC、美国 M2 增长时持有 BTC、订单簿买盘厚时持有 BTC、订单簿极端失衡跟着做、资金费高时结算前做空、春节前两周空仓：6 个全部失败。"
         "订单簿的买卖失衡对第二天的涨跌没有预测力；资金费高时结算前没有抛压，结算开始的那 1 小时反而在涨；春节前 14 天 BTC 14 年里涨了 %s 年。" % D["CNY"]["up"], "",
         "## 原始声称", "",
         "- 作者 / 出处：Zweig 的广度推力；“BTC 跟着 M2 走，滞后 10 周”；“买盘墙”；“资金费结算前的抛压”；中文币圈的“春节前砸盘”。",
         "- 声称的收益、回撤、样本外区间：一般只有例子和图。",
         "- 声称使用的数据与成本假设：没有成本假设。", "",
         "## 复核方法", ""] + METHOD_COMMON + ["",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(ORDER, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**D[i])))
    L += ["", "## 剩下的东西", "",
          "- 没有留下的。资金费高时，结算开始的那 1 小时平均涨 %s（按币逐笔算 t %s，按结算时刻先平均只剩 t %s），比市价单的来回成本小，不算线索。" % (D["FS1"]["p0a"], D["FS1"]["p0t"], D["FS1"]["p0Tt"]),
          "- M4 只用了美国的 M2；流行说法里多数是全球 M2，没有测到。", "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy",
                                                  "py verify.py          # 6 条全部，约 4 分钟；末尾一行是 “6 / 6 条和归档数字一致”",
                                                  "py verify.py CNY      # 只跑一条",
                                                  "py selftest.py        # 自检，约 10 分钟", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_daily.py && py download_h1.py && py download_bookdepth.py && py download_more.py && py download_cm.py && py build_data.py   # 可选：从头重新下载、合成全部数据",
                                                  "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in ORDER]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[ORDER[0]]["no"], E[ORDER[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。事件类（信号出现就开一笔）和“随手进场”比；BTC 的满仓 / 空仓择时看择时超额和平移检验。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[%s](%s)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
         "- 复现：`py verify.py`（需要 pandas、numpy，约 4 分钟）；单条用 `py verify.py CNY`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（广度、订单簿、M2、春节、资金费结算、随手进场、择时超额、平移检验）、`specs.py`（变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/`（说明在 [data/README.md](data/README.md)）；`download_daily.py`、`download_h1.py`、`download_bookdepth.py`、`download_more.py`、`download_cm.py` 重新下载，`build_data.py` 合成", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "- 币安官方数据站 [Binance Vision](https://data.binance.vision)：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 "
         "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。",
         "- 美联储理事会 H.6（M2）：公开数据，注明来源（Board of Governors of the Federal Reserve System）。",
         "- [Coin Metrics 社区数据](https://github.com/coinmetrics/data)：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。`data/coinmetrics_btc_price.csv` 来自它。",
         "- `data/` 里的数据各按自己的许可；这个仓库里由它们算出来的结果和报告按 CC BY-NC-SA 4.0 提供，署名 Binance Vision（M4、CNY 同时署名 Coin Metrics，M4 注明美联储理事会）。细节见 [data/README.md](data/README.md)。"
         "这个仓库和币安、Coin Metrics、美联储都没有关系，也没有得到它们的赞助或认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "B1": "“广度推力之后有一段上涨”（Zweig）。规则：币池 10 个币的上涨家数比例，10 天指数平均在 10 天之内从 40% 以下升到 61.5% 以上，做多 BTC 30 天。",
    "M4": "“BTC 跟着 M2 走，滞后 10 周”。规则：美国 M2（滞后 70 天）比 3 个月前高就持有 BTC，否则空仓。",
    "OB1": "“买盘墙在下面，价格要涨”。规则：BTCUSDT 永续订单簿 1% 以内的买单金额多于卖单，第二天持有 BTC，否则空仓。",
    "OB2": "“订单簿极端失衡跟着做”。规则：BTC、ETH 的买卖失衡偏离前 30 天 ±2 个标准差，跟着失衡的方向做 3 天。",
    "FS1": "“资金费高时，结算前多头平仓、价格下跌”。规则：上一次费率 ≥ 0.05%，结算前 1 小时做空、结算后 1 小时平仓。",
    "CNY": "“春节前砸盘”。规则：每年春节前 14 天空仓，其余时间持有 BTC。",
}


def main_section():
    n, first, last = len(IDS), E[ORDER[0]]["no"], E[ORDER[-1]]["no"]
    L = ["### %d–%d · 第十八轮事先登记的研究：广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前（共用一个仓库）" % (first, last), "",
         "广度推力后做多 BTC、订单簿极端失衡跟着做、资金费高时结算前做空（事件类），美国 M2、订单簿买盘厚、春节前空仓（BTC 择时）。"
         "规则和通过标准同样是事先登记的（[%s](%s%s)）。**登记 %d 个，%d 个失败**。" % (REG, BLOB, REG, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安的合约日线、1 小时 K 线、资金费、BTC 现货日线、BTCUSDT 和 ETHUSDT 的订单簿深度（Binance Vision）；美联储理事会 H.6 的 M2；Coin Metrics 社区数据的 BTC 价格。每边成本 0.10%%，资金费照算。" % (N_CUM, HURDLE),
         "- 事件类和**随手进场**比；BTC 的满仓 / 空仓择时看**择时超额**和**平移检验**（和第九、十六轮相同）。",
         "- 订单簿的买卖失衡对第二天的涨跌没有预测力；资金费高时结算前没有抛压，结算开始的那 1 小时反而在涨；美国 M2 的规则错过了 2023 年的上涨；春节前 14 天 BTC 14 年里涨了 %s 年。" % g("CNY")["up"],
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
    json.dump(dict(study="第十八轮事先登记：广度推力、美国 M2、订单簿买卖盘、资金费结算前、春节前", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Binance Vision (CC BY-NC-SA 4.0); Federal Reserve Board H.6; Coin Metrics Community Data (CC BY-NC 4.0)",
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
