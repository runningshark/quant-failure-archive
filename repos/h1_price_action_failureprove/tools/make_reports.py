# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/trades_*.csv.gz，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 54–59 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "h1_price_action_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = ["P1", "P2", "P3", "P4", "P5", "P6"]
TR = {i: pd.read_csv(os.path.join(ROOT, "results", "trades_%s.csv.gz" % i)) for i in IDS}
N_REG, N_CUM, HURDLE = 6, 51, 3.3
M = lambda s: s.replace("-", "−")
r3 = lambda x, d=3: M("%+.*f" % (d, x)) if round(x, d) != 0 else "%.*f" % (d, 0.0)
a3 = lambda x, d=3: "%.*f" % (d, abs(x))
tt = lambda x: M("%.2f" % x)
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"P1": "liquidity_sweep", "P2": "limit_below_swing_low", "P3": "fair_value_gap", "P4": "order_block", "P5": "pin_bar", "P6": "engulfing"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"P1": "1 小时 · 扫前低（前高）后收回", "P2": "1 小时 · 前低下方挂单接针", "P3": "1 小时 · FVG（失衡缺口）回踩",
         "P4": "1 小时 · 订单块回踩", "P5": "1 小时 · 锤子线、射击之星", "P6": "1 小时 · 吞没形态"}
WORSE = {i: E[i]["edge"]["mean"] < 0 and E[i]["edge"]["t"] <= -2.0 for i in IDS}
for i in IDS:
    assert WORSE[i] or abs(E[i]["edge"]["t"]) < 2.0, "超出随机进场的 t 在 −2 和 2 之外但不是负的，文字要改"
CONCL = {i: "确认失败（比随手进场还差）" if WORSE[i] else "确认失败（和随手进场一样）" for i in IDS}
COMMON = "每次只开一单；止损距离不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做；止盈 2R；最长持有 48 根 K 线。"
RULE = {
    "P1": "4 小时结构方向看多时，“到上一根为止已确认、还没被扫过的前低”被一根 K 线刺破、而这根又收在前低之上，下一根开盘做多；止损在这根最低价下方 0.1 个 ATR。做空对称。" + COMMON,
    "P2": "4 小时结构方向看多时，每根 K 线收盘后在“还没被扫过的前低”下方 0.2 个 ATR 挂限价买单（下一根有效）；止损在挂单价下方 1 个 ATR，止盈在上方 2 个 ATR。前低被扫过就不再挂。做空对称（前高上方挂卖单）。" + COMMON,
    "P3": "看多的 FVG：第 t 根的最低价高于第 t−2 根的最高价，缺口至少 0.25 个 ATR，4 小时方向看多。在缺口中点挂限价买单，最多挂 24 根；止损在第 t−2 根最低价下方 0.1 个 ATR。新的 FVG 替换旧挂单，4 小时方向变了就撤单。做空对称。" + COMMON,
    "P4": "4 小时方向看多时，收盘价第一次越过前高（结构突破），取突破前 20 根里最近一根收跌的 K 线当订单块，在它的最高价挂限价买单，最多挂 48 根；止损在订单块最低价下方 0.1 个 ATR。做空对称。" + COMMON,
    "P5": "锤子线：长度至少 1 个 ATR，下影线至少占 60%，实体最多占 30%，最低价是最近 20 根里最低的；下一根开盘做多，止损在锤子线最低价下方 0.1 个 ATR。射击之星对称做空。不看 4 小时方向。" + COMMON,
    "P6": "看多吞没：前一根收跌，这一根收涨、开盘不高于前一根收盘、收盘不低于前一根开盘，实体至少 0.5 个 ATR，两根的最低价是最近 20 根里最低的；下一根开盘做多，止损在两根最低价下方 0.1 个 ATR。看空吞没对称。不看 4 小时方向。" + COMMON,
}
SRC = {
    "P1": "流动性扫荡（liquidity sweep，也叫扫止损）是 SMC、ICT 的核心说法之一：价格刺破前高前低、扫掉那里的止损单之后反转。更早的版本是 Laurence Connors、Linda Raschke《Street Smarts》（1995）里的 Turtle Soup：创 20 日新低、而前一个 20 日低点至少是 4 天前的，价格收回前低时买入。",
    "P2": "没有单一出处。带单截图里常见“挂单刚好接在下影线上”，做法是在明显的前低下方挂限价单，等插针成交。",
    "P3": "FVG（Fair Value Gap，失衡缺口）是 ICT（Michael Huddleston，网名 Inner Circle Trader）推广的概念：三根 K 线里第一根的高点和第三根的低点之间没有重叠的一段，被认为是成交不充分的价格，之后会被回补。",
    "P4": "订单块（order block）同样是 ICT、SMC 的概念：一段强势上涨之前的最后一根下跌 K 线，被认为是机构挂单的位置，价格回到这里会再次被推开。",
    "P5": "锤子线、射击之星是日本 K 线的经典反转形态，Steve Nison《Japanese Candlestick Charting Techniques》（1991）把它们介绍到西方；价格行为交易里也叫 pin bar。",
    "P6": "吞没形态同样出自日本 K 线（Nison，1991），是最常被引用的反转形态之一。",
}
CLAIMED = {
    "P1": "教学里一般只有图例，没有完整的统计。常见的说法是止损放在扫掉的那根 K 线外面，盈亏比 1:2 或更高，顺着高周期的方向做。",
    "P2": "截图里“刚好接住”的单子很多，但截图只会展示接住的那些。",
    "P3": "教学里一般只有图例。常见的说法是在缺口里挂单，止损放在缺口外面，顺着高周期的方向做。",
    "P4": "教学里一般只有图例。常见的说法是在订单块挂单，止损放在订单块外面，顺着高周期的方向做。",
    "P5": "经典读法：出现在一段下跌之后的低点，说明下方有人接，是反转的信号。",
    "P6": "经典读法：出现在一段下跌之后的低点，说明买方接管，是反转的信号。",
}
CLAIMDATA = {i: "没有成本假设，也没有说明在什么周期、多少样本上统计。" for i in IDS}
CLAIMDATA["P1"] = "Turtle Soup 原书用的是期货、股票的日线，给的是规则和例子；SMC 的教学没有成本假设和样本统计。"


def g(i):
    r, tr = E[i], TR[i]
    a, e = r["all"], r["edge"]
    st, va, ph = r["stress"], r["variants"], r["posthoc"]
    vl = list(va.items())
    o = dict(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=a3(a["avg_win"], 2), al=a3(a["avg_loss"], 2), gross=r3(a["mean_gross"]),
             cost=a3(a["cost"]), fund=("资金费每笔付出 %sR" if a["fund"] >= 0 else "资金费每笔收到 %sR") % a3(a["fund"]), mean=r3(a["mean"]), loss=a3(a["mean"]), t=tt(a["t"]),
             py=M("{:+,.0f}".format(a["per_year"])), mdd=n0(abs(a["mdd"])),
             tr=r3(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=r3(r["test"]["mean"]), te_t=tt(r["test"]["t"]),
             etr=r3(r["edge_train"]["mean"]), ete=r3(r["edge_test"]["mean"]),
             actual=r3(e["actual"]), ctrl=r3(e["ctrl"]), edge=r3(e["mean"]), edge_abs=a3(e["mean"]), edge_t=tt(e["t"]),
             c2=r3(st["成本翻倍"]["mean"]), late=r3(st["晚一根 K 线"]["mean"]), zc=r3(st["零成本"]["mean"]), zc_t=tt(st["零成本"]["t"]),
             opt=r3(st["同一根 K 线里先算止盈"]["mean"]), h24=r3(st["最长持有 24 根"]["mean"]),
             long=r3(r["long"]["mean"]), short=r3(r["short"]["mean"]), nlong=n0(r["long"]["n"]), nshort=n0(r["short"]["n"]),
             opt_actual=r3(ph["opt_actual"]), opt_ctrl=r3(ph["opt_ctrl"]), opt_edge=r3(ph["opt_edge"]), opt_t=tt(ph["opt_t"]), opt_net=r3(ph["opt_net"]),
             stop_pct="%.2f%%" % (100 * (tr.D / tr.F).median()), stop_atr="%.2f" % tr.s_atr.median())
    for k, (lab, v) in enumerate(vl, 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, r3(v["mean"]), tt(v["t"])
    if "fill_hits_target" in ph:
        o.update(fob=pu(ph["fill_open_beyond_target"], 1), fht=pu(ph["fill_hits_target"], 1), fhb=pu(ph["fill_hits_both"], 1))
    if "edge_same_bias" in r:
        b = r["edge_same_bias"]
        o.update(sb=r3(b["mean"]), sb_t=tt(b["t"]), sb_ctrl=r3(b["ctrl"]))
    b_ = tr[tr.sym == "BTCUSDT"]
    o.update(btc_stop="%.2f%%" % (100 * (b_.D / b_.F).median()), btc_cost=a3(b_.R_cost.mean()), btc_n=n0(len(b_)))
    # 文字里写死的方向，数字变了要跟着改
    assert a["mean"] < 0 and r["train"]["mean"] < 0 and r["test"]["mean"] < 0
    assert all(v["mean"] < 0 for v in va.values()) and st["成本翻倍"]["mean"] < 0 and st["晚一根 K 线"]["mean"] < 0
    return o


def zero_text(o, zc):
    return ("不扣成本也是亏的：每笔 {zc}R（t = {zc_t}）。" if zc < 0 else "不扣成本每笔 {zc}R（t = {zc_t}），也不显著。").format(**o)


def reasons(i):
    o, r = g(i), E[i]
    L = ["**扣成本后每笔亏 {loss}R。** {n} 笔（每年约 {npy} 笔），胜率 {win}，扣成本后平均赚 {aw}R、平均亏 {al}R。不扣成本每笔 {gross}R，手续费加滑点每笔 {cost}R，{fund}。组合 t = {t}，每年合计 {py}R，最大回撤 {mdd}R。".format(**o)]
    if WORSE[i]:
        L.append("**比随手进场还差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 {ctrl}；按规则进场是 {actual}，差 {edge_abs}R（t = {edge_t}）。".format(**o))
    else:
        L.append("**和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 {ctrl}；按规则进场是 {actual}，超出 {edge}R（t = {edge_t}）。".format(**o))
    L.append("**两段都亏。** 训练段（2020-04 到 2023 年底）每笔 {tr}R（t = {tr_t}），验证段（2024 年起）每笔 {te}R（t = {te_t}）；超出随手进场的部分，训练段 {etr}R，验证段 {ete}R。".format(**o))
    L.append(("**邻近变体、压力测试全是负的。** {v1lab} {v1}R，{v2lab} {v2}R，{v3lab} {v3}R，{v4lab} {v4}R；成本翻倍 {c2}R，晚一根 K 线 {late}R。".format(**o)) + zero_text(o, r["stress"]["零成本"]["mean"]))
    if i == "P1":
        L.append("**止损太紧，成本吃掉一大块。** 止损放在刺破那根 K 线的最低点外面，中位数只有价格的 {stop_pct}（{stop_atr} 个 ATR）；BTC 上只有 {btc_stop}，每笔光成本就是 {btc_cost}R。同样 0.1% 的手续费，止损越紧，在 R 里占得越多。".format(**o))
    if i in ("P2", "P4"):
        ph = r["posthoc"]
        assert ph["opt_net"] > 0 and ph["opt_ctrl"] > ph["opt_actual"] > 0, "登记之外的诊断方向变了，文字要跟着改"
        L.append("**“先成交、再到止盈”的算法会把随手挂的单也算成赚钱（登记之外的诊断）。** 如果同一根 K 线里先算止盈，这一条扣成本后每笔变成 {opt_net}R；"
                 "但随手挂的单在同样的算法下每笔毛 R 是 {opt_ctrl}，比按规则挂单（{opt_actual}）还高。成交的那一根里有 {fob} 的开盘价已经越过止盈：价格先到了止盈、后来才跌到挂单价，这样算出来的“赚钱”在现实里不可能。"
                 "1 小时 K 线分不出 K 线里的先后，所以登记时选了保守的算法。".format(**o))
    if i in ("P1", "P2", "P3", "P4"):
        nb = r["variants"]["不看 4 小时方向"]["mean"]
        assert nb > r["all"]["mean"]
        if i == "P3":
            assert r["edge_same_bias"]["mean"] > r["edge"]["mean"]
            L.append("**4 小时方向拖了后腿。** 对照只从 4 小时方向相同的时刻里抽，超出变成 {sb}R（t = {sb_t}，没到门槛）：顺着 4 小时方向随手进场（每笔毛 R {sb_ctrl}）本身就比不看方向随手进场（{ctrl}）差，"
                     "FVG 只是把这一点差距补了回来。去掉 4 小时方向的变体也比主规则亏得少（{v3}R 对 {mean}R）。".format(**o))
        else:
            L.append("**顺着 4 小时方向做没有帮助。** 去掉 4 小时方向的变体每笔 {v3}R，比主规则（{mean}R）亏得少；对照只从 4 小时方向相同的时刻里抽，按规则进场仍然差 {sb_abs}R（t = {sb_t}）。".format(sb_abs=a3(r["edge_same_bias"]["mean"]), **o))
    if i in ("P5", "P6"):
        bv = r["variants"]["只做 4 小时方向那一边"]["mean"]
        assert bv < r["all"]["mean"]
        L.append("**多空都亏，加上 4 小时方向更差。** 做多 {nlong} 笔，每笔 {long}R；做空 {nshort} 笔，每笔 {short}R。只做 4 小时方向那一边：每笔 {v3}R，比主规则（{mean}R）还差。".format(**o))
    return L


LEFT = {
    "P1": "没有。比随手进场差，但反着做也不太可能赚：差的那一点（每笔 {edge_abs}R）比每笔 {cost}R 的成本小得多。",
    "P2": "没有。",
    "P3": "没有。不扣成本每笔 {zc}R（t = {zc_t}）。",
    "P4": "没有。",
    "P5": "没有。比随手进场差，但反着做也不太可能赚：差的那一点（每笔 {edge_abs}R）比每笔 {cost}R 的成本小。",
    "P6": "没有。不扣成本每笔 {zc}R（t = {zc_t}），不显著。",
}
ONE = {
    "P1": "扣成本后每笔亏 {loss}R（t = {t}），比随手进场还差 {edge_abs}R（t = {edge_t}）。止损太紧，每笔光成本就 {cost}R。",
    "P2": "扣成本后每笔亏 {loss}R（t = {t}），比随手进场还差 {edge_abs}R（t = {edge_t}）。“同一根 K 线里先算止盈”时看起来赚钱，但随手挂的单在那种算法下赚得更多。",
    "P3": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（超出 {edge}R，t = {edge_t}）。",
    "P4": "扣成本后每笔亏 {loss}R（t = {t}），比随手进场还差 {edge_abs}R（t = {edge_t}）。“同一根 K 线里先算止盈”时看起来赚钱，但随手挂的单在那种算法下赚得更多。",
    "P5": "扣成本后每笔亏 {loss}R（t = {t}），比随手进场还差 {edge_abs}R（t = {edge_t}）。",
    "P6": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（超出 {edge}R，t = {edge_t}）。",
}
KEYNUM = {
    "P1": "每笔净 R **{mean}**（其中成本 {cost}R），t {t}；比随手进场差 {edge_abs}R（t {edge_t}）",
    "P2": "每笔净 R **{mean}**，t {t}；比随手进场差 {edge_abs}R（t {edge_t}）；“K 线里先算止盈”时随手挂单也赚钱",
    "P3": "每笔净 R **{mean}**，t {t}；和随手进场比 {edge}R（t {edge_t}）",
    "P4": "每笔净 R **{mean}**，t {t}；比随手进场差 {edge_abs}R（t {edge_t}）；“K 线里先算止盈”时随手挂单也赚钱",
    "P5": "每笔净 R **{mean}**，t {t}；比随手进场差 {edge_abs}R（t {edge_t}）",
    "P6": "每笔净 R **{mean}**，t {t}；和随手进场比 {edge}R（t {edge_t}）",
}
DEFECTS = [
    "SMC 的定义不统一。这里用的是常见教法里能写成固定规则的版本；“看图的人会挑更好看的结构”这一点测不了。",
    "只用了 1 小时 K 线。在 15 分钟、5 分钟上找进场，止损更紧，成本在 R 里占得更多。",
    "同一根 K 线里先算止损；限价单成交的那一根不算止盈（保守的算法）。限价单的结果对这一点很敏感，见第 55、57 条。",
    "成交按 K 线的最高最低价判断，没有考虑挂单排队、盘口深度和插针时的滑点。",
    "资金费按天折算，不是按实际结算的时刻。",
    "币池按现货成交额选（第一轮的数据），每个季度 10 个，一共 48 个合约，含后来下架的 LUNA、MATIC、FTM、EOS。低波动的币（例如 TRX）止损很窄，成本在 R 里特别大。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据来自 Binance Vision，按 CC BY-NC-SA 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和币安没有关系。",
]
OWN_DEFECT = {
    "P1": "前低只看最近一个摆动低点，更早的、还没被扫过的低点不算。",
    "P2": "不看 4 小时方向的变体，两边都可能有前低前高，规则是挂离收盘价近的那一边。",
    "P3": "没有要求中间那根 K 线是“强势位移”，只要求缺口至少 0.25 个 ATR。",
    "P4": "订单块只取结构突破前 20 根里最近一根反向 K 线，没有要求突破时同时留下 FVG。",
    "P5": "形态的阈值（影线至少 60%、实体最多 30%、长度至少 1 个 ATR）是常见写法之一。",
    "P6": "加密货币 24 小时交易，前一根的收盘价和下一根的开盘价几乎总是一样，所以“吞没”实际上只看收盘价有没有越过前一根的开盘价。",
}


def numbers(i):
    o, r = g(i), E[i]
    rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔），2020-04-01 到 2026-10-31，48 个合约".format(**o)),
            ("胜率 / 盈亏比", "—", "胜率 {win}；扣成本后平均赚 {aw}R、平均亏 {al}R".format(**o)),
            ("每笔 R", "—", "不扣成本 {gross}；成本 {cost}；{fund}；扣成本后 **{mean}**".format(**o)),
            ("扣成本后的组合", "—", "t = {t}；每年合计 {py}R；最大回撤 {mdd}R（每笔风险 1 个单位、不复利）".format(**o)),
            ("和随手进场比", "隐含：在这里进场比随便进场好", "按规则进场每笔毛 R {actual}，随手进场 {ctrl}，超出 {edge}（t = {edge_t}）".format(**o)),
            ("样本外", "—", "2024 年起：每笔 {te}R（t = {te_t}）；超出随手进场 {ete}R".format(**o)),
            ("止损距离", "—", "中位数是价格的 {stop_pct}（{stop_atr} 个 ATR）".format(**o))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    rows = ["| 年份 | 笔数 | 每笔净 R | 超出随手进场（毛 R） |", "|---|---|---|---|"]
    for y, v in E[i]["yearly"].items():
        rows.append("| %s | %s | %s | %s |" % (y, n0(v["n"]), r3(v["mean"]), r3(v["edge"])))
    return "\n".join(rows)


def entry_report(i):
    r, o = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十轮事先登记的研究（价格行为：SMC 和 K 线形态），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**o), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](../data/README.md)），2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第十轮.md》](../事先登记_第十轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价单（市价进场、止损、到时平仓）每边 0.10%，限价单（挂单进场、止盈）每边 0.02%；资金费按持仓的小时数折算。另做成本翻倍、晚一根 K 线的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         "- 判定用的统计量：每笔的结果用 R 计（R 是进场价到止损价的距离）。一是扣成本后的组合 t；二是和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈倍数、在前后 30 天里随机进场的对照，看按规则进场比它们好多少。通过要求两者都为正且 t ≥ %.1f。细节见 [FAILURE_REPORT.md](../FAILURE_REPORT.md) 的“复核方法”。" % HURDLE, "",
         "## 实际数字", "", numbers(i), "", "分年度（按进场时间）：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**o), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，这一条的每笔交易在 [results/trades_%s.csv.gz](../results/trades_%s.csv.gz)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [d.replace("%sdata/README.md", "../data/README.md") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview(link=""):
    rows = ["| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r, o = E[i], g(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s%s) |" % (
            r["no"], i, r["name"], CONCL[i], o["n"], o["win"], o["mean"], o["t"], o["edge"], o["edge_t"], link, FILE[i]))
    return "\n".join(rows)


def failure_report():
    D = {i: g(i) for i in IDS}
    worse = [i for i in IDS if WORSE[i]]
    same = [i for i in IDS if not WORSE[i]]
    for i in IDS:
        assert all(v["mean"] < 0 for v in E[i]["yearly"].values()), "有一年是正的，文字要改"
    L = ["# 第十轮：价格行为——SMC 和 K 线形态（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "扫流动性、挂单接针、FVG、订单块、锤子线、吞没：6 个全部失败。扣成本后每一个、每一年都是亏的；和同方向、同止损止盈的随手进场比，没有一个更好，%s 这 %d 个还显著更差。" % ("、".join(worse), len(worse)), "",
         "## 原始声称", "",
         "- 作者 / 出处：SMC、ICT（Michael Huddleston）推广的流动性扫荡、FVG、订单块；Connors、Raschke《Street Smarts》（1995）的 Turtle Soup；Steve Nison（1991）介绍的日本 K 线形态；带单截图里常见的“挂单接针”。",
         "- 声称的收益、回撤、样本外区间：教学里一般只有图例，没有完整的统计。共同的说法是：在这些位置进场，止损放在结构外面，盈亏比 1:2 或更高，顺着高周期的方向做。",
         "- 声称使用的数据与成本假设：都没有成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](data/README.md)），2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的 LUNA、MATIC、FTM、EOS。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 6 个候选的规则和通过标准写进[《事先登记_第十轮.md》](事先登记_第十轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 结构的定义：前高、前低是左右各 3 根的摆动点；4 小时结构方向是收盘越过最近一个 4 小时摆动高点就看多，跌破摆动低点就看空。P1–P4 只做 4 小时方向那一边，P5、P6 不看方向。",
         "- 共同的出场：止损放在各自的结构外面（不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做），止盈 2R，最长持有 48 根 K 线；每次只开一单。每根 K 线先看止损再看止盈；限价单成交的那一根不算止盈，因为 1 小时 K 线看不出最高价在成交之前还是之后。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价单每边 0.10%，限价单每边 0.02%，资金费按持仓的小时数折算。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- **每笔用 R 计**：R 是进场价到止损价的距离，亏到止损是 −1R。组合按每笔风险 1 个单位、不复利来记。",
         "- **随手进场的对照**：每笔真实交易配 20 笔对照，同一个合约、同一个方向，在真实进场前后 30 天里随机挑一根 K 线进场（去掉前后各 48 根），进场方式、止损止盈的 ATR 倍数、最长持有时间都和真实交易一样。"
         "两边的毛 R 之差就是“在这个位置进场比随手进场好多少”。这样比，方向、止损止盈的结构、那段时间的行情都抵消了，剩下的只有进场位置本身。",
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.30，取 t ≥ %.1f。通过要求扣成本后的组合和“超出随手进场的部分”都为正、t 都过门槛，训练段和验证段都成立，邻近变体和压力测试也站得住。" % (N_CUM, HURDLE),
         "- 自检（`selftest.py`）：截短数据后，截止日之前平仓的交易完全不变；两种写法算出的 15 万笔出场完全一致；不用 numpy、pandas 另写一遍 P1、P2、P5，从指标到每笔净 R 完全一致；"
         "抽查 1.2 万笔对照都在规定的范围里；拿和行情无关的随机进场当“规则”，“超出随手进场”的 t 平均约 0、标准差约 1，|t| ≥ 2 的约占 5%。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **成本：止损越紧，成本在 R 里占得越多。** 每笔的成本分别是 %s R（P1 到 P6）。P1 的止损放在刺破那根 K 线的最低点外面，BTC 上中位数只有价格的 %s，每笔光成本就是 %sR。不扣成本也没有一个显著为正：%s。" % (
             "、".join(D[i]["cost"] for i in IDS), D["P1"]["btc_stop"], D["P1"]["btc_cost"],
             "，".join("%s %sR（t = %s）" % (i, D[i]["zc"], D[i]["zc_t"]) for i in IDS)),
         "2. **在这些位置进场，不比随手进场好。** 超出随手进场的部分：%s。" % "，".join("%s %sR（t = %s）" % (i, D[i]["edge"], D[i]["edge_t"]) for i in IDS)
         + "在扫完前低收回（P1）、前低下方接针（P2）、回到订单块（P4）、出现锤子线（P5）的地方做反转，结果比随手进场还差：价格更容易沿原来的方向继续走。",
         "3. **顺着 4 小时方向做没有帮助。** P1–P4 去掉 4 小时方向以后都亏得更少（%s）；P5、P6 加上 4 小时方向以后都亏得更多（%s）。" % (
             "，".join("%s %sR 对 %sR" % (i, D[i]["v3"], D[i]["mean"]) for i in ("P1", "P2", "P3", "P4")),
             "，".join("%s %sR 对 %sR" % (i, D[i]["v3"], D[i]["mean"]) for i in ("P5", "P6"))),
         "4. **挂单策略的回测很容易算错（登记之外的诊断）。** 如果同一根 K 线里允许先算止盈，挂单接针（P2）每笔变成 %sR、订单块（P4）变成 %sR，看起来是赚的。"
         "但随手挂的单在同样的算法下赚得更多（毛 R %s、%s，比按规则挂单的 %s、%s 还高）。成交的那一根里分别有 %s、%s 开盘价已经越过止盈：价格先到了止盈、后来才跌到挂单价，这种“赚”在现实里不可能。"
         "很多挂单策略的回测和截图看起来很好，很可能就是这个原因。" % (
             D["P2"]["opt_net"], D["P4"]["opt_net"], D["P2"]["opt_ctrl"], D["P4"]["opt_ctrl"], D["P2"]["opt_actual"], D["P4"]["opt_actual"], D["P2"]["fob"], D["P4"]["fob"]),
         "5. **每一年都亏，训练段、验证段都亏。** 邻近变体（换摆动点的宽度、挂单位置、回看根数、止盈 3R）和压力测试（成本翻倍、晚一根 K 线）也全部为负。", "",
         "## 剩下的东西", "",
         "没有。%s 比随手进场差，但差的那一点（每笔 %s R）比每笔的成本（%s R）小得多，反着做也不太可能赚。" % (
             "、".join(worse), "、".join(D[i]["edge_abs"] for i in worse), "、".join(D[i]["cost"] for i in worse)), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 6 条全部，约 1 分钟；末尾一行是 “6 / 6 条和归档数字一致”", "py verify.py P1    # 只跑一条",
                                                  "py selftest.py     # 自检，约 2 分钟", "py download_data.py   # 可选：从 Binance Vision 重新下载 K 线（约 10 分钟）", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + d.replace("%sdata/README.md", "data/README.md") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**价格行为（SMC 和 K 线形态）：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：扫流动性、挂单接针、FVG、订单块、锤子线、吞没这些“在哪里开单”的说法，"
         "在同样的方向、同样的止损止盈下，比随手进场好不好，扣成本以后能不能赚钱。" % len(IDS), "", overview(), "",
         "R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十轮.md](事先登记_第十轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py P1`；自检 `py selftest.py`",
         "- 代码：`specs.py`（6 条规则、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、4 小时方向、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`",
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
    "P1": "“价格刺破前低、扫掉止损之后收回，就是反转”（SMC 的流动性扫荡，更早的版本是 Turtle Soup）。规则：4 小时方向看多时，前低被刺破、那根 K 线又收回前低之上，下一根开盘做多，止损在刺破的最低点外面；做空对称。",
    "P2": "“在前低下方挂单，等插针成交”。规则：4 小时方向看多时，在还没被扫过的前低下方 0.2 个 ATR 挂买单，止损 1 个 ATR、止盈 2 个 ATR；做空对称。",
    "P3": "“价格会回来补 FVG（失衡缺口）”（ICT）。规则：4 小时方向看多时，出现看多的 FVG 就在缺口中点挂买单，止损在第一根 K 线的最低点外面；做空对称。",
    "P4": "“价格回到订单块会再次被推开”（ICT、SMC）。规则：4 小时方向看多时，收盘突破前高后，在突破前最后一根收跌的 K 线的最高价挂买单，止损在它的最低点外面；做空对称。",
    "P5": "“低点出现锤子线是反转信号”。规则：最近 20 根的最低处出现锤子线（下影线至少 60%、实体最多 30%）就做多，止损在锤子线最低点外面；射击之星对称做空。",
    "P6": "“低点出现看多吞没是反转信号”。规则：最近 20 根的最低处出现看多吞没（实体至少 0.5 个 ATR）就做多，止损在两根的最低点外面；看空吞没对称。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十轮事先登记的研究：价格行为——SMC 和 K 线形态（共用一个仓库）" % (first, last), "",
         "测“在哪里开单”的几种说法：SMC 的扫流动性、FVG、订单块，挂单接针，锤子线和吞没。规则和通过标准同样是事先登记的（[事先登记_第十轮.md](%s事先登记_第十轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。止盈 2R，最长持有 48 根；市价单每边 0.10%%、限价单每边 0.02%%。" % (N_CUM, HURDLE),
         "- 每笔用 R 计（亏到止损是 −1R）。除了扣成本后的收益，还拿**随手进场**做对照：同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场。两边之差只剩进场位置本身的作用。",
         "- 6 条扣成本后每一年都亏；没有一条比随手进场好，4 条显著更差。顺着 4 小时方向做也没有帮助。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        o = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s for s in reasons(i)]
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    assert all(E[i]["verdict"] == "失败" for i in IDS)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第十轮事先登记：价格行为（SMC 和 K 线形态）", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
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
