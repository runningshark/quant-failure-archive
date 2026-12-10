# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/trades_*.csv.gz，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 60–65 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "h1_levels_divergence_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = ["F1", "F2", "F3", "F4", "F5", "F6"]
TR = {i: pd.read_csv(os.path.join(ROOT, "results", "trades_%s.csv.gz" % i)) for i in IDS}
N_REG, N_CUM, HURDLE = 6, 57, 3.4
M = lambda s: s.replace("-", "−")
r3 = lambda x, d=3: M("%+.*f" % (d, x)) if round(x, d) != 0 else "%.*f" % (d, 0.0)
a3 = lambda x, d=3: "%.*f" % (d, abs(x))
tt = lambda x: M("%.2f" % x)
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"F1": "fibonacci_618", "F2": "round_numbers", "F3": "pivot_points", "F4": "vwap_pullback", "F5": "rsi_divergence", "F6": "macd_divergence"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"F1": "1 小时 · 斐波那契 0.618 回撤挂单", "F2": "1 小时 · 整数关口挂单", "F3": "1 小时 · 枢轴点 S1、R1 挂单",
         "F4": "1 小时 · VWAP 回踩", "F5": "1 小时 · RSI 背离", "F6": "1 小时 · MACD 背离"}
ED = {i: E[i]["edge"] for i in IDS}
assert abs(ED["F1"]["t"]) < 2 and abs(ED["F3"]["t"]) < 2 and ED["F2"]["t"] <= -2
assert ED["F4"]["t"] >= 2 and E["F4"]["edge_train"]["mean"] > 0 >= E["F4"]["edge_test"]["mean"]
assert all(0 < ED[i]["mean"] and ED[i]["t"] < 2 for i in ("F5", "F6"))
CONCL = {"F1": "确认失败（和随手进场一样）", "F2": "确认失败（比随手进场还差）", "F3": "确认失败（和随手进场一样）",
         "F4": "确认失败（2024 年起不比随手进场好）", "F5": "确认失败（好一点但不显著，付不起成本）", "F6": "确认失败（好一点但不显著，付不起成本）"}
COMMON = "每次只开一单；止损距离不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做；止盈 2R；最长持有 48 根 K 线。"
RULE = {
    "F1": "看最近的一段摆动（左右各 3 根的摆动点）：上涨的一段长度至少 3 个 ATR，价格从高点回落、还没有碰到过 0.618 回撤位、也没有创新高时，在 0.618 回撤位挂限价买单；止损在 0.786 回撤位下方 0.1 个 ATR。下跌的一段对称。" + COMMON,
    "F2": "整数关口取两位有效数字的整数（BTC 在 63,000 附近时是 63,000、64,000）。收盘价下方最近的关口离收盘价不超过 2 个 ATR 时，在关口上方 0.1 个 ATR 挂限价买单；上方的关口对称挂卖单；两边都可以时挂离收盘价近的那一边。止损 1 个 ATR，止盈 2 个 ATR。" + COMMON,
    "F3": "用前一个 UTC 日的高低收算经典枢轴点：P =（H + L + C）÷ 3，S1 = 2P − H，R1 = 2P − L。收盘价在 S1 上方时在 S1 挂限价买单，在 R1 下方时在 R1 挂限价卖单，两边都可以时挂离收盘价近的那一边；同一个价位一天只做一次。止损 1 个 ATR，止盈 2 个 ATR。" + COMMON,
    "F4": "VWAP 从每天 0 点（UTC）起累计。当天第 4 根 K 线收盘以后，如果最近 4 根的收盘价都在 VWAP 上方，就在当前的 VWAP 挂限价买单；都在下方就挂卖单；挂单不跨天。止损 1 个 ATR，止盈 2 个 ATR。" + COMMON,
    "F5": "RSI 是 14 根的 RSI。新确认的摆动低点比前一个摆动低点更低、这个低点上的 RSI 却更高（两个低点相隔不超过 60 根），下一根开盘做多，止损在新低点下方 0.1 个 ATR。高点对称做空。" + COMMON,
    "F6": "MACD 线是 12 日 EMA 减 26 日 EMA。新确认的摆动低点比前一个更低、MACD 线却更高，而且前一个低点上的 MACD 线小于 0（两个低点相隔不超过 60 根），下一根开盘做多，止损在新低点下方 0.1 个 ATR。高点对称做空。" + COMMON,
}
SRC = {
    "F1": "斐波那契回撤是技术分析里最常用的画线工具之一。0.382、0.5、0.618 这几个回撤位被当作回调的支撑，0.618 来自黄金分割。常见的教法是回踩 0.618 进场，止损放在 0.786 或摆动低点外面。",
    "F2": "“整数关口有支撑和阻力”是流传很广的说法：大家的挂单、止损和止盈都爱放在整数上，价格到了整数附近容易停下来。",
    "F3": "经典枢轴点（floor trader pivots）最早是期货交易所的场内交易员用的：用前一天的高低收算出当天的支撑位 S1、S2 和阻力位 R1、R2。",
    "F4": "VWAP（成交量加权平均价）是机构执行大单的基准。日内交易里常见的说法是：价格在 VWAP 上方时，回踩 VWAP 是做多的位置。",
    "F5": "RSI 由 J. Welles Wilder 在 1978 年提出。背离是它最常被讲的用法：价格创新低、RSI 却没有创新低，说明下跌的力量在减弱，是反转的信号。",
    "F6": "MACD 由 Gerald Appel 在 1970 年代提出。背离的读法和 RSI 一样：价格创新低、MACD 却没有，是反转的信号。",
}
CLAIMED = {i: "教学里一般只有图例，没有完整的统计；常见的说法是在这里进场，止损放在外面，盈亏比 1:2 或更高。" for i in IDS}
CLAIMED["F5"] = CLAIMED["F6"] = "教学里一般只有图例，没有完整的统计；常见的说法是背离出现后进场，止损放在新低点外面。"
CLAIMDATA = {i: "没有成本假设，也没有说明在什么周期、多少样本上统计。" for i in IDS}


def g(i):
    r, tr = E[i], TR[i]
    a, e = r["all"], r["edge"]
    st, va, ph = r["stress"], r["variants"], r["posthoc"]
    o = dict(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=a3(a["avg_win"], 2), al=a3(a["avg_loss"], 2), gross=r3(a["mean_gross"]),
             cost=a3(a["cost"]), fund=("资金费每笔不到 0.001R" if abs(a["fund"]) < 0.0005 else ("资金费每笔付出 %sR" if a["fund"] > 0 else "资金费每笔收到 %sR") % a3(a["fund"])), mean=r3(a["mean"]), loss=a3(a["mean"]), t=tt(a["t"]),
             py=M("{:+,.0f}".format(a["per_year"])), mdd=n0(abs(a["mdd"])),
             tr=r3(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=r3(r["test"]["mean"]), te_t=tt(r["test"]["t"]),
             etr=r3(r["edge_train"]["mean"]), ete=r3(r["edge_test"]["mean"]),
             actual=r3(e["actual"]), ctrl=r3(e["ctrl"]), edge=r3(e["mean"]), edge_abs=a3(e["mean"]), edge_t=tt(e["t"]),
             c2=r3(st["成本翻倍"]["mean"]), late=r3(st["晚一根 K 线"]["mean"]), zc=r3(st["零成本"]["mean"]), zc_t=tt(st["零成本"]["t"]),
             long=r3(r["long"]["mean"]), short=r3(r["short"]["mean"]), nlong=n0(r["long"]["n"]), nshort=n0(r["short"]["n"]),
             opt_actual=r3(ph["opt_actual"]), opt_ctrl=r3(ph["opt_ctrl"]), opt_edge=r3(ph["opt_edge"]), opt_t=tt(ph["opt_t"]), opt_net=r3(ph["opt_net"]),
             opt_net_t=tt(st["同一根 K 线里先算止盈"]["t"]),
             stop_pct="%.2f%%" % (100 * (tr.D / tr.F).median()), stop_atr="%.2f" % tr.s_atr.median(),
             ratio="%.0f" % (a["cost"] / e["mean"]) if e["mean"] > 0 else "",
             bias=r3(va["只做 4 小时方向那一边"]["mean"]) if "只做 4 小时方向那一边" in va else "")
    for k, (lab, v) in enumerate(va.items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, r3(v["mean"]), tt(v["t"])
    if "fill_hits_target" in ph:
        o.update(fob=pu(ph["fill_open_beyond_target"], 1))
    ye = {y: v["edge"] for y, v in r["yearly"].items()}
    o.update(ye_min=r3(min(ye.values())), ye_max=r3(max(ye.values())))
    assert a["mean"] < 0 and r["train"]["mean"] < 0 and r["test"]["mean"] < 0
    assert all(v["mean"] < 0 for v in va.values()) and st["成本翻倍"]["mean"] < 0 and st["晚一根 K 线"]["mean"] < 0
    assert all(v["mean"] < 0 for v in r["yearly"].values())
    return o


def zero_text(o, zc):
    return ("手续费、滑点都记 0（资金费照算）也是亏的：每笔 {zc}R（t = {zc_t}）。" if zc < 0 else "手续费、滑点都记 0（资金费照算），每笔 {zc}R（t = {zc_t}），也不显著。").format(**o)


def reasons(i):
    o, r = g(i), E[i]
    L = ["**扣成本后每笔亏 {loss}R。** {n} 笔（每年约 {npy} 笔），胜率 {win}，扣成本后平均赚 {aw}R、平均亏 {al}R。不扣成本每笔 {gross}R，手续费加滑点每笔 {cost}R，{fund}。组合 t = {t}，每年合计 {py}R，最大回撤 {mdd}R。".format(**o)]
    if i == "F2":
        assert all(v["edge"] < 0 for v in r["yearly"].values())
        L.append("**比随手挂单还差，而且每一年都差。** 同样的方向、同样的止损止盈，在前后 30 天里随手挂单，每笔毛 R 是 {ctrl}；挂在整数关口是 {actual}，差 {edge_abs}R（t = {edge_t}）。"
                 "分年度看，每一年都差（{ye_min}R 到 {ye_max}R）。整数关口更像是价格会穿过去的地方，不是停下来的地方。".format(**o))
    elif i == "F4":
        ye = {y: v["edge"] for y, v in r["yearly"].items()}
        assert min(ye[y] for y in ("2020", "2021", "2022", "2023")) > ye["2024"] > 0 > max(ye["2025"], ye["2026"])
        L.append(("**比随手挂单好的那一点集中在 2023 年以前。** 全部算在一起超出 {edge}R（t = {edge_t}），没到门槛；训练段超出 {etr}R，验证段 {ete}R。"
                  "分年度：2020 到 2023 年 %sR 到 %sR，2024 年 %sR，2025 年、2026 年 %sR、%sR。").format(**o) % (
                  r3(min(ye[y] for y in ("2020", "2021", "2022", "2023"))), r3(max(ye[y] for y in ("2020", "2021", "2022", "2023"))), r3(ye["2024"]), r3(ye["2025"]), r3(ye["2026"])))
    elif i in ("F5", "F6"):
        L.append("**比随手进场好一点，但不显著。** 同样的方向、同样的止损止盈，随手进场每笔毛 R 是 {ctrl}，按背离进场是 {actual}，超出 {edge}R（t = {edge_t}）；训练段 {etr}R，验证段 {ete}R。".format(**o))
    else:
        L.append("**和随手挂单没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手挂单，每笔毛 R 是 {ctrl}；按规则挂单是 {actual}，超出 {edge}R（t = {edge_t}）。".format(**o))
    if i != "F4":
        L.append("**两段都亏。** 训练段（2020-04 到 2023 年底）每笔 {tr}R（t = {tr_t}），验证段（2024 年起）每笔 {te}R（t = {te_t}）。".format(**o))
    else:
        L.append("**两段都亏，后一段亏得更多。** 训练段每笔 {tr}R（t = {tr_t}），验证段每笔 {te}R（t = {te_t}）。".format(**o))
    L.append(("**邻近变体、压力测试全是负的。** {v1lab} {v1}R，{v2lab} {v2}R，{v3lab} {v3}R，{v4lab} {v4}R；成本翻倍 {c2}R，晚一根 K 线 {late}R。".format(**o)) + zero_text(o, r["stress"]["零成本"]["mean"]))
    if i in ("F1", "F3"):
        ph = r["posthoc"]
        assert ph["opt_net"] > 0 and ph["opt_ctrl"] > ph["opt_actual"] > 0
        L.append("**乐观的算法会把随手挂的单也算成赚钱。** 如果限价单成交的那一根 K 线里也算止盈，这一条扣成本后每笔变成 {opt_net}R（t = {opt_net_t}）；"
                 "但随手挂的单在同样的算法下每笔毛 R 是 {opt_ctrl}，比按规则挂单（{opt_actual}）还高。成交的那一根里，有 {fob} 一开盘就已经越过止盈价：价格先经过止盈、再回落到挂单价成交，乐观的算法照样把它算成止盈。".format(**o))
    if i in ("F3", "F4", "F5", "F6"):
        bv = r["variants"]["只做 4 小时方向那一边"]["mean"]
        assert bv < r["all"]["mean"]
        L.append("**顺着 4 小时方向做更差。** 只做 4 小时方向那一边：每笔 {bias}R，比主规则（{mean}R）亏得更多。".format(**o))
    if i in ("F5", "F6"):
        assert r["edge_train"]["mean"] > 0 and r["edge_test"]["mean"] > 0
        L.append("**这一点信息付不起成本。** 每笔成本 {cost}R，是超出随手进场那部分的 {ratio} 倍。".format(**o))
    return L


LEFT = {
    "F1": "没有。",
    "F2": "没有。挂在整数关口比随手挂单差，但每笔只差 {edge_abs}R，比每笔 {cost}R 的成本小得多；反过来用也付不起成本（没有测）。",
    "F3": "没有。",
    "F4": "2023 年以前，回踩 VWAP 比随手挂单每笔好 {etr}R，2024 年起没有了（验证段 {ete}R）。手续费、滑点都记 0 时每笔 {zc}R（t = {zc_t}）。没有可以交易的东西。",
    "F5": "背离有一点信息：训练段、验证段都是正的（{etr}R、{ete}R），但分年度有正有负（{ye_min}R 到 {ye_max}R），t 只有 {edge_t}，只有每笔成本的几分之一。按现在的成本没有可以交易的东西。",
    "F6": "和 RSI 背离一样：训练段、验证段都是正的（{etr}R、{ete}R），分年度有正有负（{ye_min}R 到 {ye_max}R），不显著（t = {edge_t}），付不起成本。",
}
ONE = {
    "F1": "扣成本后每笔亏 {loss}R（t = {t}），和随手挂单一样（超出 {edge}R，t = {edge_t}）。“同一根 K 线里先算止盈”时看起来赚钱，但随手挂的单在那种算法下赚得更多。",
    "F2": "扣成本后每笔亏 {loss}R（t = {t}），比随手挂单还差 {edge_abs}R（t = {edge_t}），每一年都差。",
    "F3": "扣成本后每笔亏 {loss}R（t = {t}），和随手挂单一样（超出 {edge}R，t = {edge_t}）。“同一根 K 线里先算止盈”时每笔赚 {opt_net}R（t = {opt_net_t}），但随手挂的单在那种算法下赚得更多。",
    "F4": "扣成本后每笔亏 {loss}R（t = {t}）。比随手挂单好一点（{edge}R，t = {edge_t}），但集中在 2023 年以前，2024 年起没有了。",
    "F5": "扣成本后每笔亏 {loss}R（t = {t}）。比随手进场好 {edge}R（t = {edge_t}），两段都是正的，但不显著，而且每笔成本是它的 {ratio} 倍。",
    "F6": "扣成本后每笔亏 {loss}R（t = {t}）。比随手进场好 {edge}R（t = {edge_t}），不显著，每笔成本是它的 {ratio} 倍。",
}
KEYNUM = {
    "F1": "每笔净 R **{mean}**，t {t}；和随手挂单比 {edge}R（t {edge_t}）；“K 线里先算止盈”时随手挂单也赚钱",
    "F2": "每笔净 R **{mean}**，t {t}；比随手挂单差 {edge_abs}R（t {edge_t}），每一年都差",
    "F3": "每笔净 R **{mean}**，t {t}；和随手挂单比 {edge}R（t {edge_t}）；“K 线里先算止盈”时 t {opt_net_t}，但随手挂单赚得更多",
    "F4": "每笔净 R **{mean}**，t {t}；比随手挂单好 {edge}R（t {edge_t}），2024 年起没有了",
    "F5": "每笔净 R **{mean}**，t {t}；比随手进场好 {edge}R（t {edge_t}），成本是它的 {ratio} 倍",
    "F6": "每笔净 R **{mean}**，t {t}；比随手进场好 {edge}R（t {edge_t}），成本是它的 {ratio} 倍",
}
DEFECTS = [
    "这些说法的画法不统一（斐波那契从哪个高低点量起、整数关口算多大的整数、VWAP 从哪里开始累计）。这里用的是常见写法里能写成固定规则的版本。",
    "只用了 1 小时 K 线。同一根 K 线里先算止损、限价单成交的那一根不算止盈（保守的算法），乐观的结果另外报告了。",
    "成交按 K 线的最高最低价判断，没有考虑挂单排队、盘口深度和插针时的滑点。",
    "资金费按天折算，不是按实际结算的时刻。",
    "数据、币池和第十轮相同（48 个合约，含后来下架的 LUNA、MATIC、FTM、EOS）；写登记的时候已经知道第十轮的结果。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据来自 Binance Vision，按 CC BY-NC-SA 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和币安没有关系。",
]
OWN_DEFECT = {
    "F1": "只看最近一段摆动，而且只做第一次回踩；从更大级别的高低点画的斐波那契没有测。",
    "F2": "整数关口按两位有效数字取，价格跨过 10 的整数次方时，关口的间距会跳一下（比如从 9.9 到 10.1）。",
    "F3": "只测了经典枢轴点；Camarilla、斐波那契枢轴等其他算法没有测。",
    "F4": "VWAP 每天 0 点（UTC）重新累计，成交量用成交额除以（高 + 低 + 收）÷ 3 估算；加密货币 24 小时交易，从别的时间起算结果会不同。",
    "F5": "背离只比较相邻的两个摆动点，没有测“隐藏背离”。",
    "F6": "MACD 用的是 12、26、9 的默认参数。",
}


def numbers(i):
    o = g(i)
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
         "属于 [量化失败合集](%s)。这一条来自第十一轮事先登记的研究（支撑阻力和背离），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**o), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](../data/README.md)），2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。和第十轮是同一份数据。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第十一轮.md》](../事先登记_第十一轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价单（市价进场、止损、到时平仓）每边 0.10%，限价单（挂单进场、止盈）每边 0.02%；资金费按持仓的小时数折算。另做成本翻倍、晚一根 K 线的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         "- 判定用的统计量：每笔的结果用 R 计（R 是进场价到止损价的距离）。一是扣成本后的组合 t；二是和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈倍数、在前后 30 天里随机进场的对照，看按规则进场比它们好多少。通过要求两者都为正且 t ≥ %.1f。细节见 [FAILURE_REPORT.md](../FAILURE_REPORT.md) 的“复核方法”。" % HURDLE, "",
         "## 实际数字", "", numbers(i), "", "分年度（按进场时间）：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十一轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**o), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，这一条的每笔交易在 [results/trades_%s.csv.gz](../results/trades_%s.csv.gz)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [d.replace("%sdata/README.md", "../data/README.md") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 笔数 | 胜率 | 每笔净 R | t | 和随手进场比（毛 R） | t | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r, o = E[i], g(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (
            r["no"], i, r["name"], CONCL[i], o["n"], o["win"], o["mean"], o["t"], o["edge"], o["edge_t"], FILE[i]))
    return "\n".join(rows)


def failure_report():
    D = {i: g(i) for i in IDS}
    L = ["# 第十一轮：支撑阻力和背离（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "斐波那契 0.618、整数关口、枢轴点、VWAP 回踩、RSI 背离、MACD 背离：6 个全部失败。扣成本后每一个、每一年都亏。和同方向、同止损止盈的随手进场比，"
         "整数关口还更差；斐波那契和枢轴点没有分别；VWAP 回踩在 2023 年以前好一点，2024 年起没有了；两种背离好一点但不显著，付不起成本。", "",
         "## 原始声称", "",
         "- 作者 / 出处：斐波那契回撤、整数关口、经典枢轴点、VWAP 是最常见的支撑阻力画法；RSI（Wilder，1978）和 MACD（Appel，1970 年代）的背离是这两个指标最常被讲的用法。",
         "- 声称的收益、回撤、样本外区间：教学里一般只有图例，没有完整的统计。",
         "- 声称使用的数据与成本假设：都没有成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：和第十轮相同。币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](data/README.md)），2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 6 个候选的规则和通过标准写进[《事先登记_第十一轮.md》](事先登记_第十一轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 共同的出场：止损不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做；止盈 2R；最长持有 48 根 K 线；每次只开一单。每根 K 线先看止损再看止盈；限价单成交的那一根不算止盈，因为 1 小时 K 线看不出最高价在成交之前还是之后。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价单每边 0.10%，限价单每边 0.02%，资金费按持仓的小时数折算。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- **每笔用 R 计**：R 是进场价到止损价的距离，亏到止损是 −1R。组合按每笔风险 1 个单位、不复利来记。",
         "- **随手进场的对照**：每笔真实交易配 20 笔对照，同一个合约、同一个方向，在真实进场前后 30 天里随机挑一根 K 线进场（去掉前后各 48 根），进场方式、止损止盈的 ATR 倍数、最长持有时间都和真实交易一样（限价单挂在前一根收盘价外面同样多个 ATR 的地方）。两边的毛 R 之差就是“在这个位置进场比随手进场好多少”。",
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.33，取 t ≥ %.1f。通过要求扣成本后的组合和“超出随手进场的部分”都为正、t 都过门槛，训练段和验证段都成立，邻近变体和压力测试也站得住。" % (N_CUM, HURDLE),
         "- 自检（`selftest.py`）：把数据截短到两个日期，截止日 3 天以前平仓的交易完全不变；两种写法算出的 27 万笔出场完全一致；不用 numpy、pandas 另写一遍整数关口、枢轴点、VWAP、RSI 背离，从指标到每笔净 R 完全一致；"
         "抽查 1.2 万笔对照都在规定的范围里；拿和行情无关的随机进场当“规则”，“超出随手进场”的 t 平均约 0、标准差约 1。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **扣成本后每一个、每一年都亏。** 每笔的成本：%s。手续费、滑点都记 0（资金费照算）也没有一个显著为正：%s。" % (
             "，".join("%s %sR" % (i, D[i]["cost"]) for i in IDS), "，".join("%s %sR（t = %s）" % (i, D[i]["zc"], D[i]["zc_t"]) for i in IDS)),
         "2. **在这些位置进场，不比随手进场好多少。** 超出随手进场的部分：%s。整数关口每一年都比随手挂单差；VWAP 的那一点集中在 2023 年以前（训练段 %sR，验证段 %sR）；两种背离两段都是正的，但都不显著，而且只有每笔成本的几分之一。" % (
             "，".join("%s %sR（t = %s）" % (i, D[i]["edge"], D[i]["edge_t"]) for i in IDS), D["F4"]["etr"], D["F4"]["ete"]),
         "3. **顺着 4 小时方向做都更差。** 只做 4 小时方向那一边的变体，每笔净 R 和主规则比：%s。" % "，".join("%s %sR 对 %sR" % (i, D[i]["bias"], D[i]["mean"]) for i in ("F3", "F4", "F5", "F6")),
         "4. **挂单回测的陷阱又出现了。** 如果限价单成交的那一根 K 线里也算止盈，斐波那契扣成本后每笔变成 %sR，枢轴点变成 %sR（t = %s），看起来很赚。但随手挂的单在同样的算法下赚得更多（毛 R %s、%s，比按规则挂单的 %s、%s 还高）；"
         "成交的那一根里，分别有 %s、%s 一开盘就已经越过止盈价。用 1 小时 K 线回测挂单、又在成交的那一根里算止盈，都会有这个问题。" % (
             D["F1"]["opt_net"], D["F3"]["opt_net"], D["F3"]["opt_net_t"], D["F1"]["opt_ctrl"], D["F3"]["opt_ctrl"], D["F1"]["opt_actual"], D["F3"]["opt_actual"], D["F1"]["fob"], D["F3"]["fob"]),
         "5. **邻近变体和压力测试也全部为负。** 换回撤位、换止损位置、换整数的大小、换枢轴的档位、换 VWAP 的根数、换背离的间隔，成本翻倍、晚一根 K 线，没有一个是正的。", "",
         "## 剩下的东西", "",
         "- 两种背离有一点信息：RSI 背离训练段、验证段都比随手进场好 %sR、%sR，MACD 背离 %sR、%sR。但 t 只有 %s、%s，而且每笔成本是它的 %s 倍、%s 倍，按现在的成本没有可以交易的东西。" % (
             D["F5"]["etr"], D["F5"]["ete"], D["F6"]["etr"], D["F6"]["ete"], D["F5"]["edge_t"], D["F6"]["edge_t"], D["F5"]["ratio"], D["F6"]["ratio"]),
         "- VWAP 回踩在 2023 年以前比随手挂单好一点（训练段 %sR），2024 年起没有了（验证段 %sR）。" % (D["F4"]["etr"], D["F4"]["ete"]), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 6 条全部，约 2 分钟；末尾一行是 “6 / 6 条和归档数字一致”", "py verify.py F1    # 只跑一条",
                                                  "py selftest.py     # 自检，约 2 分钟", "py download_data.py   # 可选：从 Binance Vision 重新下载 K 线（约 10 分钟）", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + d.replace("%sdata/README.md", "data/README.md") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**支撑阻力和背离：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：斐波那契 0.618、整数关口、枢轴点、VWAP、RSI 背离、MACD 背离这些“在哪里开单”的说法，"
         "在同样的方向、同样的止损止盈下，比随手进场好不好，扣成本以后能不能赚钱。方法和数据与第十轮（[h1_price_action_failureprove](https://github.com/runningshark/h1_price_action_failureprove)）相同。" % len(IDS), "", overview(), "",
         "R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十一轮.md](事先登记_第十一轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 2 分钟）；单条用 `py verify.py F1`；自检 `py selftest.py`",
         "- 代码：`specs.py`（6 条规则、指标、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`",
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
    "F1": "“回调到 0.618 是买点”。规则：最近一段上涨至少 3 个 ATR、价格第一次回落到 0.618 回撤位时挂买单，止损在 0.786 外面；下跌对称。",
    "F2": "“整数关口有支撑和阻力”。规则：在离收盘价 2 个 ATR 以内的两位有效数字整数（BTC 63,000、64,000 这种）前面 0.1 个 ATR 挂单，止损 1 个 ATR、止盈 2 个 ATR。",
    "F3": "“枢轴点 S1 是支撑、R1 是阻力”。规则：用前一天的高低收算经典枢轴点，在 S1 挂买单、在 R1 挂卖单（挂离价格近的那一边），每个价位一天做一次，止损 1 个 ATR、止盈 2 个 ATR。",
    "F4": "“价格在 VWAP 上方时回踩 VWAP 做多”。规则：当天最近 4 根都收在 VWAP 上方，就在 VWAP 挂买单；都在下方就挂卖单；止损 1 个 ATR、止盈 2 个 ATR。",
    "F5": "“价格创新低、RSI 不创新低是反转信号”。规则：相邻两个摆动低点，后一个更低、RSI 更高，就做多，止损在新低外面；高点对称。",
    "F6": "“MACD 背离是反转信号”。规则：相邻两个摆动低点，后一个更低、MACD 线更高（且前一个在 0 下方），就做多，止损在新低外面；高点对称。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十一轮事先登记的研究：支撑阻力和背离（共用一个仓库）" % (first, last), "",
         "接着第十轮，测另一类“在哪里开单”的说法：斐波那契 0.618、整数关口、枢轴点、VWAP 回踩、RSI 背离、MACD 背离。数据和方法与第十轮相同，规则和通过标准同样是事先登记的（[事先登记_第十一轮.md](%s事先登记_第十一轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。止盈 2R，最长持有 48 根；市价单每边 0.10%%、限价单每边 0.02%%。" % (N_CUM, HURDLE),
         "- 每笔用 R 计，同时和**随手进场**比（同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场）。",
         "- 6 条扣成本后每一年都亏。整数关口每一年都比随手挂单差；斐波那契、枢轴点和随手挂单一样；VWAP 回踩在 2023 年以前好一点，2024 年起没有了；两种背离好一点但不显著，付不起成本。顺着 4 小时方向做都更差。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据来自 Binance Vision（CC BY-NC-SA 4.0）。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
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
    json.dump(dict(study="第十一轮事先登记：支撑阻力和背离", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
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
