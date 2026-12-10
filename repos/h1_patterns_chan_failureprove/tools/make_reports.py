# -*- coding: utf-8 -*-
"""
生成 reports/ 下 6 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/trades_*.csv.gz，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 66–71 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "h1_patterns_chan_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = ["G1", "G2", "G3", "C1", "C2", "C3"]
CHAN = ("C1", "C2", "C3")
TR = {i: pd.read_csv(os.path.join(ROOT, "results", "trades_%s.csv.gz" % i)) for i in IDS}
N_REG, N_CUM, HURDLE = 6, 63, 3.4
M = lambda s: s.replace("-", "−")
r3 = lambda x, d=3: M("%+.*f" % (d, x)) if round(x, d) != 0 else "%.*f" % (d, 0.0)
a3 = lambda x, d=3: "%.*f" % (d, abs(x))
tt = lambda x: M("%.2f" % x)
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"G1": "double_top_bottom", "G2": "head_and_shoulders", "G3": "triangle_breakout", "C1": "chan_buy1", "C2": "chan_buy2", "C3": "chan_buy3"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"G1": "1 小时 · 双底、双顶", "G2": "1 小时 · 头肩底、头肩顶", "G3": "1 小时 · 收敛三角形突破",
         "C1": "1 小时 · 缠论一买、一卖（笔的背驰）", "C2": "1 小时 · 缠论二买、二卖", "C3": "1 小时 · 缠论三买、三卖"}
ED = {i: E[i]["edge"] for i in IDS}
assert all(abs(ED[i]["t"]) < 2 for i in IDS)
assert 1 <= ED["G2"]["t"] < 2 and ED["G2"]["mean"] > 0
assert all(abs(ED[i]["t"]) < 1 for i in IDS if i != "G2")
CONCL = {i: "确认失败（和随手进场一样）" for i in IDS}
CONCL["G2"] = "确认失败（好一点但不显著，样本少）"
COMMON = "止损距离不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做；止盈 2R；最长持有 48 根 K 线；每次只开一单。"
RULE = {
    "G1": "摆动点取左右各 3 根。新确认的摆动低点和前一个摆动低点相隔 6 到 120 根、最低价相差不超过 0.5 个 ATR；颈线是两个低点之间的最高价，比形态的底至少高 1.5 个 ATR。"
          "之后第一根收盘价高于颈线的 K 线是信号（最多等 60 根，期间跌破形态的底就作废），下一根开盘做多，止损在形态的底下方 0.1 个 ATR。双顶对称。" + COMMON,
    "G2": "摆动点取左右各 3 根。新确认的摆动低点是右肩，前两个摆动低点是头和左肩：头比两肩里低的那个至少再低 0.5 个 ATR，两肩相差不超过 1 个 ATR，左肩到右肩不超过 200 根。"
          "颈线连接左肩到头、头到右肩之间的两个最高点，往后延长；两个最高点里低的那个比头至少高 1.5 个 ATR。之后第一根收盘价高于颈线的 K 线是信号（最多等 60 根，期间跌破右肩就作废），"
          "下一根开盘做多，止损在右肩下方 0.1 个 ATR。头肩顶对称。" + COMMON,
    "G3": "摆动点取左右各 3 根。最近两个摆动高点一个比一个低、最近两个摆动低点一个比一个高，四个点都在最近 120 根以内，起点处的宽度至少 2 个 ATR；"
          "上边线连两个高点，下边线连两个低点，当时两条线之间至少还有 0.5 个 ATR。之后收盘价高于上边线做多，止损在后一个低点下方 0.1 个 ATR；低于下边线做空，止损在后一个高点上方 0.1 个 ATR。"
          "最多等 60 根，两条线相交就作废。" + COMMON,
    "C1": "先画笔：K 线做包含处理，合并后找顶分型、底分型，顶底交替、中间至少隔一根独立 K 线的连成笔。新的下跌笔创了比前一个下跌笔更低的低点，"
          "但它的 MACD 柱面积（这一笔里负的 MACD 柱加起来，MACD 用 12、26、9）比前一个下跌笔小：一买，下一根开盘做多，止损在这一笔的低点下方 0.1 个 ATR。一卖对称。" + COMMON,
    "C2": "笔的画法和第 69 条相同。前一个下跌笔是一买（按第 69 条的条件），之后上涨一笔、再下跌一笔，这一笔的低点没有跌破一买的低点：二买，下一根开盘做多，止损在这一笔的低点下方 0.1 个 ATR。二卖对称。" + COMMON,
    "C3": "笔的画法和第 69 条相同。连续三笔重叠的部分是中枢（上沿 ZG 是三笔高点里最低的，下沿 ZD 是三笔低点里最高的）。之后一笔向上离开中枢，下一笔回抽的低点仍然高于 ZG：三买，"
          "下一根开盘做多，止损在回抽的低点下方 0.1 个 ATR。三卖对称。" + COMMON,
}
SRC = {
    "G1": "双底（W 底）和双顶（M 头）是最经典的反转形态之一，Edwards 和 Magee 的《股市趋势技术分析》（1948）里就有。常见教法是收盘突破颈线进场，止损放在形态外面，目标是形态的高度。",
    "G2": "头肩底、头肩顶同样出自经典技术分析。学术上，Osler 和 Chang（1995，纽约联储）在外汇上检验过头肩形态，Lo、Mamaysky 和 Wang（2000，Journal of Finance）用算法识别过包括头肩在内的十种形态。",
    "G3": "三角形整理之后的突破是经典的“持续形态”。常见教法是收盘突破边线进场，止损放在三角形另一边最后一个高点或低点外面。",
    "C1": "缠论出自网名“缠中说禅”在 2006 到 2008 年写的博客系列《教你炒股票》。第一类买点讲“背驰”：走势创了新低，力度却比前一段弱，力度常用 MACD 柱的面积来比。",
    "C2": "缠论的第二类买点：第一类买点之后，第一次回调不创新低。",
    "C3": "缠论的第三类买点：价格向上离开中枢以后，回抽的低点不再回到中枢里面。",
}
CLAIMED = {i: "教学里一般只有图例，没有完整的统计；常见的说法是突破颈线（边线）进场，止损放在形态外面，目标是形态的高度。" for i in ("G1", "G2", "G3")}
CLAIMED.update({i: "原文和流传的教程都只有图例和说理，没有给出扣成本以后的收益统计。" for i in CHAN})
CLAIMDATA = {i: "没有成本假设，也没有说明在什么周期、多少样本上统计。" for i in IDS}


def g(i):
    r, tr = E[i], TR[i]
    a, e = r["all"], r["edge"]
    st, va, ph = r["stress"], r["variants"], r["posthoc"]
    ye = {y: v["mean"] for y, v in r["yearly"].items()}
    o = dict(n=n0(a["n"]), npy=n0(a["n_per_year"]), win=pu(a["win"]), aw=a3(a["avg_win"], 2), al=a3(a["avg_loss"], 2), gross=r3(a["mean_gross"]),
             cost=a3(a["cost"]), fund=("资金费每笔不到 0.001R" if abs(a["fund"]) < 0.0005 else ("资金费每笔付出 %sR" if a["fund"] > 0 else "资金费每笔收到 %sR") % a3(a["fund"])),
             mean=r3(a["mean"]), loss=a3(a["mean"]), t=tt(a["t"]),
             py=M("{:+,.0f}".format(a["per_year"])), mdd=n0(abs(a["mdd"])),
             tr=r3(r["train"]["mean"]), tr_t=tt(r["train"]["t"]), te=r3(r["test"]["mean"]), te_t=tt(r["test"]["t"]),
             etr=r3(r["edge_train"]["mean"]), ete=r3(r["edge_test"]["mean"]),
             actual=r3(e["actual"]), ctrl=r3(e["ctrl"]), edge=r3(e["mean"]), edge_abs=a3(e["mean"]), edge_t=tt(e["t"]),
             c2=r3(st["成本翻倍"]["mean"]), late=r3(st["晚一根 K 线"]["mean"]), zc=r3(st["零成本"]["mean"]), zc_t=tt(st["零成本"]["t"]),
             opt_net=r3(ph["opt_net"]), opt_edge=r3(ph["opt_edge"]),
             stop_pct="%.2f%%" % (100 * (tr.D / tr.F).median()), stop_atr="%.2f" % tr.s_atr.median(),
             ratio="%.0f" % (a["cost"] / e["mean"]) if e["mean"] > 0 else "",
             nneg=sum(1 for v in ye.values() if v < 0), nyear=len(ye))
    for k, (lab, v) in enumerate(va.items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, r3(v["mean"]), tt(v["t"])
    assert a["mean"] < 0 and r["train"]["mean"] < 0 and r["test"]["mean"] < 0
    assert all(v["mean"] < 0 for v in va.values()) and st["成本翻倍"]["mean"] < 0 and st["晚一根 K 线"]["mean"] < 0
    return o


def zero_text(o, zc):
    return ("手续费、滑点都记 0（资金费照算）也是亏的：每笔 {zc}R（t = {zc_t}）。" if zc < 0 else "手续费、滑点都记 0（资金费照算），每笔 {zc}R（t = {zc_t}），也不显著。").format(**o)


def years_text(i):
    """分年度的盈亏，按实际情况写。"""
    ye = {y: v["mean"] for y, v in E[i]["yearly"].items()}
    pos = [y for y, v in ye.items() if v >= 0]
    if not pos:
        return "**每一年都亏。** 2020 到 2026 年，每年的每笔净 R 在 %sR 到 %sR 之间。" % (r3(min(ye.values())), r3(max(ye.values())))
    s = "**7 年里 %d 年亏。** 赚的是 %s。" % (len(ye) - len(pos), "、".join("%s 年（%sR）" % (y, r3(ye[y])) for y in pos))
    later = [y for y in ye if y > max(pos)]
    if later and all(ye[y] < 0 for y in later):
        s += "%s 年起每年都亏。" % later[0]
    return s


def reasons(i):
    o, r = g(i), E[i]
    L = ["**扣成本后每笔亏 {loss}R。** {n} 笔（每年约 {npy} 笔），胜率 {win}，扣成本后平均赚 {aw}R、平均亏 {al}R。不扣成本每笔 {gross}R，手续费加滑点每笔 {cost}R，{fund}。组合 t = {t}，每年合计 {py}R，最大回撤 {mdd}R。".format(**o)]
    if i == "G2":
        L.append("**比随手进场好一点，但不显著，样本也少。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 {ctrl}；按形态进场是 {actual}，超出 {edge}R（t = {edge_t}）。"
                 "训练段超出 {etr}R，验证段只有 {ete}R。一共只有 {n} 笔。".format(**o))
    elif i == "G1":
        L.append("**和随手进场没有分别，验证段还更差。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 {ctrl}；按形态进场是 {actual}，差 {edge_abs}R（t = {edge_t}）。"
                 "训练段超出 {etr}R，验证段 {ete}R。".format(**o))
    else:
        L.append("**和随手进场没有分别。** 同样的方向、同样的止损止盈，在前后 30 天里随手进场，每笔毛 R 是 {ctrl}；按规则进场是 {actual}，超出 {edge}R（t = {edge_t}）；训练段 {etr}R，验证段 {ete}R。".format(**o))
    L.append("**两段都亏。** 训练段（2020-04 到 2023 年底）每笔 {tr}R（t = {tr_t}），验证段（2024 年起）每笔 {te}R（t = {te_t}）。".format(**o))
    L.append(years_text(i))
    L.append(("**邻近变体、压力测试全是负的。** {v1lab} {v1}R，{v2lab} {v2}R，{v3lab} {v3}R，{v4lab} {v4}R；成本翻倍 {c2}R，晚一根 K 线 {late}R。".format(**o)) + zero_text(o, r["stress"]["零成本"]["mean"]))
    if i in CHAN:
        L.append("**止损紧，成本吃掉一大块。** 止损放在笔的端点外面 0.1 个 ATR，中位数只有价格的 {stop_pct}（{stop_atr} 个 ATR），一进一出的手续费和滑点就是每笔 {cost}R；"
                 "不扣成本时，它和随手进场一样接近 0。".format(**o))
    return L


LEFT = {
    "G1": "没有。",
    "G2": "头肩比随手进场好 {edge}R（t = {edge_t}），但只有 {n} 笔，而且主要在 2024 年以前（训练段 {etr}R，验证段 {ete}R）。手续费、滑点都记 0 时每笔 {zc}R（t = {zc_t}）。没有可以交易的东西。",
    "G3": "两段都比随手进场好一点（训练段 {etr}R，验证段 {ete}R），但 t 只有 {edge_t}，每笔成本（{cost}R）是它的 {ratio} 倍。没有可以交易的东西。",
    "C1": "没有。",
    "C2": "没有。",
    "C3": "没有。",
}
ONE = {
    "G1": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（{edge}R，t = {edge_t}），2024 年起比随手进场还差。",
    "G2": "扣成本后每笔亏 {loss}R（t = {t}）。比随手进场好 {edge}R（t = {edge_t}），不显著，只有 {n} 笔，2024 年起基本没有了。",
    "G3": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（超出 {edge}R，t = {edge_t}），每一年都亏。",
    "C1": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（{edge}R，t = {edge_t}）。止损紧，每笔成本 {cost}R。",
    "C2": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（{edge}R，t = {edge_t}）。止损紧，每笔成本 {cost}R。",
    "C3": "扣成本后每笔亏 {loss}R（t = {t}），和随手进场一样（{edge}R，t = {edge_t}）。止损紧，每笔成本 {cost}R。",
}
KEYNUM = {i: "每笔净 R **{mean}**，t {t}；和随手进场比 {edge}R（t {edge_t}）" for i in IDS}
KEYNUM["G2"] = "每笔净 R **{mean}**，t {t}；比随手进场好 {edge}R（t {edge_t}），只有 {n} 笔"
KEYNUM.update({i: "每笔净 R **{mean}**，t {t}；和随手进场比 {edge}R（t {edge_t}）；每笔成本 {cost}R" for i in CHAN})
DEFECTS = [
    "图形的画法不统一（多近算一样低、颈线怎么画、三角形要几个点）；缠论的笔、中枢、买卖点也有很多流派。这里用的是常见写法里能写成固定规则的版本：中枢只用三笔，没有用线段，也没有区分趋势和盘整。",
    "只用了 1 小时 K 线，没有用多个周期互相确认（缠论说的区间套）。同一根 K 线里先算止损（保守的算法），乐观的结果另外报告了。",
    "成交按 K 线的开盘价和最高最低价判断，没有考虑盘口深度和插针时的滑点。",
    "资金费按天折算，不是按实际结算的时刻。",
    "数据、币池和第十轮、第十一轮相同（48 个合约，含后来下架的 LUNA、MATIC、FTM、EOS）；写登记的时候已经知道前两轮的结果，也数过每个候选的信号个数（没有看收益）。",
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。这一轮 6 个全部失败，没有留下的。" % (N_CUM, HURDLE),
    "数据来自 Binance Vision，按 CC BY-NC-SA 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和币安没有关系。",
]
OWN_DEFECT = {
    "G1": "止损放在形态的底外面，超过 3 个 ATR 的不做，所以留下的多是较小的形态（一半多的信号因此没做）。",
    "G2": "样本少（%s 笔），检验的力度比其他几个弱；颈线用两点连线，没有测“突破颈线以后回踩再进场”。" % n0(E["G2"]["all"]["n"]),
    "G3": "只测了高点降低、低点抬高的收敛三角形；上升三角形、下降三角形和旗形没有测。",
    "C1": "背驰只比较相邻的两个同向笔，没有要求“趋势”（两个中枢），也没有要求 MACD 的 DIF 回到零轴附近。",
    "C2": "二买的止损放在二买这一笔的低点外面；放在一买的低点外面的版本是邻近变体。",
    "C3": "中枢只用离开前的三笔，没有处理中枢的延伸和扩张。",
}


def numbers(i):
    o = g(i)
    rows = [("交易笔数", "—", "{n} 笔（每年约 {npy} 笔），2020-04-01 到 2026-10-31，48 个合约".format(**o)),
            ("胜率 / 盈亏比", "—", "胜率 {win}；扣成本后平均赚 {aw}R、平均亏 {al}R".format(**o)),
            ("每笔 R", "—", "不扣成本 {gross}；成本 {cost}；{fund}；扣成本后 **{mean}**".format(**o)),
            ("扣成本后的组合", "—", "t = {t}；每年合计 {py}R；最大回撤 {mdd}R（每笔风险 1 个单位、不复利）".format(**o)),
            ("和随手进场比", "隐含：按信号进场比随便进场好", "按规则进场每笔毛 R {actual}，随手进场 {ctrl}，超出 {edge}（t = {edge_t}）".format(**o)),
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
         "属于 [量化失败合集](%s)。这一条来自第十二轮事先登记的研究（图形和缠论），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**o), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](../data/README.md)），2020-04-01 到 2026-10-31。每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。和第十轮、第十一轮是同一份数据。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第十二轮.md》](../事先登记_第十二轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价进场、止损、到时平仓每边 0.10%，止盈每边 0.02%；资金费按持仓的小时数折算。另做成本翻倍、晚一根 K 线的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         "- 判定用的统计量：每笔的结果用 R 计（R 是进场价到止损价的距离）。一是扣成本后的组合 t；二是和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈倍数、在前后 30 天里随机进场的对照，看按规则进场比它们好多少。通过要求两者都为正且 t ≥ %.1f。细节见 [FAILURE_REPORT.md](../FAILURE_REPORT.md) 的“复核方法”。" % HURDLE, "",
         "## 实际数字", "", numbers(i), "", "分年度（按进场时间）：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十二轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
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
    lo, hi = min(ED[i]["t"] for i in IDS), max(ED[i]["t"] for i in IDS)
    L = ["# 第十二轮：图形和缠论（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "双底双顶、头肩、收敛三角形，缠论的一买、二买、三买：6 个全部失败，扣成本后每一个都亏。按这些信号进场，和同方向、同止损止盈的随手进场没有可靠的分别"
         "（超出部分的 t 在 %s 到 %s 之间）。缠论的三个买卖点止损都很紧，每笔成本 %s 到 %sR，亏得最多。" % (
             tt(lo), tt(hi), a3(min(E[i]["all"]["cost"] for i in CHAN), 2), a3(max(E[i]["all"]["cost"] for i in CHAN), 2)), "",
         "## 原始声称", "",
         "- 作者 / 出处：双底双顶、头肩、三角形是经典技术分析的形态（Edwards 和 Magee，1948）；缠论出自“缠中说禅”2006 到 2008 年的博客系列《教你炒股票》，三类买卖点是它的核心。",
         "- 声称的收益、回撤、样本外区间：教学里一般只有图例，没有完整的统计。",
         "- 声称使用的数据与成本假设：都没有成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：和第十轮、第十一轮相同。币安官方数据站 Binance Vision 的 U 本位永续 1 小时 K 线（CC BY-NC-SA 4.0，见 [data/README.md](data/README.md)），2020-04-01 到 2026-10-31；每个季度按现货成交额选 10 个币，一共 48 个合约，含后来下架的。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 6 个候选的规则和通过标准写进[《事先登记_第十二轮.md》](事先登记_第十二轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。"
         "写登记之前只数过每个候选的信号个数（[tools/count_signals.py](tools/count_signals.py)，结果在 [results/信号个数_登记前.txt](results/信号个数_登记前.txt)），没有算收益。",
         "- 共同的进出场：信号那根收盘后，下一根开盘市价进场。止损不到 0.5 个 ATR 的放宽到 0.5 个 ATR，超过 3 个 ATR 的不做；止盈 2R；最长持有 48 根 K 线；每次只开一单。每根 K 线先看止损再看止盈。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：市价进场、止损、到时平仓每边 0.10%，止盈每边 0.02%，资金费按持仓的小时数折算。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- **每笔用 R 计**：R 是进场价到止损价的距离，亏到止损是 −1R。组合按每笔风险 1 个单位、不复利来记。",
         "- **随手进场的对照**：每笔真实交易配 20 笔对照，同一个合约、同一个方向，在真实进场前后 30 天里随机挑一根 K 线开盘进场（去掉前后各 48 根），止损止盈的 ATR 倍数、最长持有时间都和真实交易一样。两边的毛 R 之差就是“按这个信号进场比随手进场好多少”。",
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.35，取 t ≥ %.1f。通过要求扣成本后的组合和“超出随手进场的部分”都为正、t 都过门槛，训练段和验证段都成立，邻近变体和压力测试也站得住。" % (N_CUM, HURDLE),
         "- 自检（`selftest.py`）：把数据截短到两个日期，截止日 3 天以前平仓的交易完全不变；两种写法算出的 5.7 万笔出场完全一致；不用 numpy、pandas 另写一遍 6 个候选"
         "（摆动点、三种形态，包含处理、分型、笔、MACD、三类买卖点），从信号到每笔净 R 完全一致；抽查 1.2 万笔对照都在规定的范围里；拿和行情无关的随机进场当“规则”，“超出随手进场”的 t 平均约 0、标准差约 1。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **扣成本后每一个都亏。** 每笔的成本：%s。手续费、滑点都记 0（资金费照算）也没有一个显著为正：%s。" % (
             "，".join("%s %sR" % (i, D[i]["cost"]) for i in IDS), "，".join("%s %sR（t = %s）" % (i, D[i]["zc"], D[i]["zc_t"]) for i in IDS)),
         "2. **按这些信号进场，不比随手进场好。** 超出随手进场的部分：%s。头肩好一点，但只有 %s 笔，2024 年起基本没有了（训练段 %sR，验证段 %sR）；双底双顶在验证段还比随手进场差（%sR）。" % (
             "，".join("%s %sR（t = %s）" % (i, D[i]["edge"], D[i]["edge_t"]) for i in IDS), D["G2"]["n"], D["G2"]["etr"], D["G2"]["ete"], D["G1"]["ete"]),
         "3. **缠论的止损紧，成本吃掉一大块。** 止损放在笔的端点外面，中位数分别是价格的 %s（一买、二买、三买），每笔成本 %s。不扣成本时三者都接近 0（%s）。" % (
             "、".join(D[i]["stop_pct"] for i in CHAN), "、".join(D[i]["cost"] + "R" for i in CHAN), "、".join(D[i]["zc"] + "R" for i in CHAN)),
         "4. **分年度也站不住。** 三角形和缠论的三个，每一年都亏；双底双顶 7 年里 %d 年亏；头肩 %s 年赚，之后每年都亏。" % (
             D["G1"]["nneg"], "、".join(y for y, v in E["G2"]["yearly"].items() if v["mean"] >= 0)),
         "5. **邻近变体和压力测试也全部为负。** 换形态的容差、换颈线和止损的位置、换摆动点的大小、按形态高度止盈，换背驰的量法、放宽笔的画法、止盈 3R，成本翻倍、晚一根 K 线，没有一个是正的。", "",
         "## 剩下的东西", "",
         "- 头肩比随手进场好 %sR（t = %s），但只有 %s 笔，主要在 2024 年以前。" % (D["G2"]["edge"], D["G2"]["edge_t"], D["G2"]["n"]),
         "- 三角形突破两段都比随手进场好一点（%sR、%sR），但 t 只有 %s，每笔成本是它的 %s 倍。按现在的成本，这一轮没有可以交易的东西。" % (D["G3"]["etr"], D["G3"]["ete"], D["G3"]["edge_t"], D["G3"]["ratio"]), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 6 条全部，约 1 分钟；末尾一行是 “6 / 6 条和归档数字一致”", "py verify.py C3    # 只跑一条",
                                                  "py selftest.py     # 自检，约 1 分半", "py tools/count_signals.py   # 写登记之前数过的信号个数", "py download_data.py   # 可选：从 Binance Vision 重新下载 K 线（约 10 分钟）", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + d.replace("%sdata/README.md", "data/README.md") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**图形和缠论：登记的 %d 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：双底双顶、头肩、收敛三角形这些经典图形，和缠论的一买、二买、三买，"
         "在同样的方向、同样的止损止盈下，按信号进场比随手进场好不好，扣成本以后能不能赚钱。方法和数据与第十轮、第十一轮"
         "（[h1_price_action_failureprove](https://github.com/runningshark/h1_price_action_failureprove)、[h1_levels_divergence_failureprove](https://github.com/runningshark/h1_levels_divergence_failureprove)）相同。" % len(IDS), "", overview(), "",
         "R：进场价到止损价的距离，亏到止损是 −1R。和随手进场比：每笔真实交易配 20 笔同一合约、同一方向、同样止损止盈、在前后 30 天里随机进场的对照，两边毛 R 之差。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十二轮.md](事先登记_第十二轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py C3`；自检 `py selftest.py`",
         "- 代码：`signals.py`（三种图形，缠论的包含处理、分型、笔和三类买卖点）、`specs.py`（进场、变体、判定）、`pa_engine.py`（读数据、ATR、摆动点、止损止盈的成交、随手进场的对照、统计）、`tools/make_reports.py`",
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
    "G1": "“双底（W 底）突破颈线做多，双顶（M 头）跌破颈线做空”。规则：两个差不多一样低的摆动低点（相差不超过 0.5 个 ATR），收盘突破两者之间的最高价时做多，止损在底部外面；双顶对称。",
    "G2": "“头肩底突破颈线做多，头肩顶跌破颈线做空”。规则：三个摆动低点，中间的头最低、两肩差不多高，收盘突破两个反弹高点连成的颈线时做多，止损在右肩外面；头肩顶对称。",
    "G3": "“收敛三角形突破跟进”。规则：高点一个比一个低、低点一个比一个高，收盘突破上边线做多、跌破下边线做空，止损在三角形另一边最后一个低点（高点）外面。",
    "C1": "“背驰是第一类买点”。规则：K 线做包含处理后画笔，新的下跌笔创了新低、MACD 柱面积却比前一个下跌笔小，就做多，止损在这一笔的低点外面；一卖对称。",
    "C2": "“一买之后回调不创新低是第二类买点”。规则：前一个下跌笔是一买，之后再下跌的一笔低点高于一买，就做多，止损在这一笔的低点外面；二卖对称。",
    "C3": "“离开中枢后回抽不进中枢是第三类买点”。规则：三笔重叠构成中枢，向上离开以后，回抽的低点仍然高于中枢上沿，就做多，止损在回抽的低点外面；三卖对称。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十二轮事先登记的研究：图形和缠论（共用一个仓库）" % (first, last), "",
         "“看图开单”这一类的最后一轮：双底双顶、头肩、收敛三角形三种经典图形，和缠论的一买、二买、三买。数据和方法与第十轮、第十一轮相同，规则和通过标准同样是事先登记的（[事先登记_第十二轮.md](%s事先登记_第十二轮.md)）。**登记 %d 个，%d 个失败**。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。币安 U 本位永续的 1 小时 K 线，每个季度按成交额选 10 个币（共 48 个合约，含后来下架的），2020-04 到 2026-10，训练段到 2023 年底。信号后下一根开盘市价进场，止盈 2R，最长持有 48 根；市价每边 0.10%%、止盈每边 0.02%%。" % (N_CUM, HURDLE),
         "- 每笔用 R 计，同时和**随手进场**比（同一个合约、同一个方向、同样的止损止盈，在前后 30 天里随机进场）。",
         "- 6 条扣成本后全部亏损，按信号进场都和随手进场没有可靠的分别；头肩好一点，但样本少、2024 年起基本没了。缠论三个买卖点的止损紧，每笔成本 0.15 到 0.20R，亏得最多。",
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
    json.dump(dict(study="第十二轮事先登记：图形和缠论", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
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
