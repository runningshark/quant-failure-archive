# -*- coding: utf-8 -*-
"""
生成 reports/ 下 3 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 46–48 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "volume_liquidity_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = [s["id"] for s in specs.SPECS]
M = lambda s: s.replace("-", "−")
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x))
pu = lambda x, d=1: M("%.*f%%" % (d, 100 * x))
pa = lambda x, d=1: "%.*f%%" % (d, 100 * abs(x))
nm = lambda x, d=2: M("%.*f" % (d, x if round(x, d) != 0 else 0.0))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"L1": "illiquidity_premium", "L2": "volume_shock", "L3": "volume_confirmed_momentum"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"L1": "周线 · 非流动性溢价（多流动性差的，空流动性好的）", "L2": "周线 · 成交量冲击（多放量的，空缩量的）", "L3": "周线 · 量价配合（只在放量的币里做动量）"}
CONCL = {"L1": "确认失败（方向相反）", "L2": "确认失败（没有信号）", "L3": "指标无效（加了成交量条件反而更差）"}
POOL = "币池是每周日收盘时有永续合约、现货历史不少于 90 天、成交额最高的 30 个币；多空都用永续合约，每周日调仓，持有一周。"
RULE = {
    "L1": "非流动性 = 过去 30 天“当天涨跌幅的绝对值 ÷ 当天成交额”的平均值。做多币池里非流动性最高的 10 个，做空最低的 10 个，等权，多空各占资金的 50%。" + POOL,
    "L2": "放量倍数 = 最近 7 天的成交额 ÷ 再往前 8 周的周均成交额。做多币池里放量倍数最高的 10 个，做空最低的 10 个，等权，多空各 50%。" + POOL,
    "L3": "先把币池按放量倍数（最近 7 天的成交额 ÷ 再往前 8 周的周均成交额）分成两半，只看不低于中位数的那一半。在这一半里做多过去 7 天涨幅最高的 5 个，做空涨幅最低的 5 个，等权，多空各 50%。" + POOL,
}
SRC = {"L1": "Amihud《Illiquidity and stock returns: cross-section and time-series effects》（Journal of Financial Markets，2002）。",
       "L2": "Gervais、Kaniel、Mingelgrin《The High-Volume Return Premium》（Journal of Finance，2001）；加密市场里的说法是“放量的币要涨”。",
       "L3": "技术分析里流传最广的一条：“量价配合，放量上涨才是真涨，放量下跌才是真跌”。没有单一出处。"}
CLAIMED = {"L1": "越不流动的股票之后的收益越高，作为持有它的补偿。", "L2": "成交量异常放大的股票，之后一个月跑赢成交量异常萎缩的。", "L3": "有成交量确认的涨跌更可靠，会延续。"}
CLAIMDATA = {"L1": "原文用 1964–1997 年纽约证券交易所的股票。", "L2": "原文用 1963–1996 年纽约证券交易所的股票。", "L3": "—"}


def g(i):
    r = E[i]
    a, tr, te, ex, st, va, yr, p, o_ = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["extras"], r["stress"], r["variants"], r["yearly"], r["parts"], r["other"]
    vl = list(va.values())
    o = dict(ret=pc(a["ret"]), t=nm(a["t"]), t_abs=nm(abs(a["t"])), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]), ta=nm(a["t_alpha"]),
             zc=pc(st["零成本"]["ret"]), t_zc=nm(st["零成本"]["t"]), c2=pc(st["成本翻倍"]["ret"]), dl=pc(st["晚一天执行"]["ret"]), turn="%.0f" % ex["turnover"], cost=pa(p["cost"]),
             sp_a=pa(p["short_price"]), lp=pc(p["long_price"]), vars_="、".join(pc(v["ret"]) for v in vl), vmax=nm(max(v["t"] for v in vl)),
             neg_years="、".join(y for y, v in yr.items() if v["ret"] < 0), n_neg=sum(1 for v in yr.values() if v["ret"] < 0), n_years=len(yr), start=r["start"], end=r["end"])
    for y, v in yr.items():
        o["y" + y] = pc(v["ret"])
    for k, v in zip(("v1", "v2", "v3", "v4"), vl):
        o[k], o[k + "t"] = pc(v["ret"]), nm(v["t"])
    ov = list(o_.values())
    if i == "L1":
        assert p["short_price"] < 0, "L1 的收益拆分方向变了，文字要跟着改"
        o.update(o1=pc(ov[0]["ret"]), o1t=nm(ov[0]["t"]))
    if i == "L3":
        low, plain, plain_z, low_z = ov
        o.update(low=pc(low["ret"]), low_t=nm(low["t"]), plain=pc(plain["ret"]), plain_t=nm(plain["t"]), plain_z=pc(plain_z["ret"]), plain_zt=nm(plain_z["t"]), low_zt=nm(low_z["t"]))
    return o


REASONS = {
    "L1": ["**方向是反的。** 全区间年化 {ret}（t = {t}），验证段 {te}（t = {t_te}），对 BTC 回归后的超额 t = {ta}，最大回撤 {mdd}。",
           "**亏在做空的那一边。** 被做空的是币池里流动性最好的 10 个币，也就是 BTC、ETH 这一类大币；它们每年在价格上让空头亏 {sp_a}，做多的那 10 个流动性差的币每年只赚 {lp}。这个组合实际上是“空大币、多小币”，和合集第 24 条（多 BTC 空山寨）正好反着。",
           "**变体全部为负。** 池子 50 个、每边 6 个、按波动率倒数加权、窗口 60 天，依次是 {vars_}。换成最简单的成交额水平（做多成交额最低的 10 个）也是 {o1}（t = {o1t}）。",
           "**越近越差。** 2024 年 {y2024}、2025 年 {y2025}、2026 年 {y2026}；{n_years} 年里 {n_neg} 年为负。"],
    "L2": ["**没有信号。** 全区间年化 {ret}（t = {t}），不扣成本也只有 {zc}（t = {t_zc}）；训练段 t = {t_tr}，验证段 t = {t_te}。",
           "**变体有正有负。** 池子 50 个 {v1}、每边 6 个 {v2}、按波动率倒数加权 {v3}、改看 14 天 {v4}。",
           "**换手高。** 放量倍数每周都在变，年换手 {turn} 倍，成本每年 {cost}；成本翻倍后只剩 {c2}。",
           "**分年不稳定。** {neg_years} 年为负，其中 2022 年 {y2022}、2026 年 {y2026}。"],
    "L3": ["**加了成交量条件，比不加更差。** 只在放量的币里做 7 天动量：年化 {ret}（t = {t}）。不看成交量、直接做涨幅最高和最低各 5 个：{plain}（t = {plain_t}）。在缩量的那一半里做同样的事：{low}（t = {low_t}）。“放量上涨才是真涨”在这里不成立，放量的那一半里动量反而更弱。",
           "**训练段是负的。** 训练段 t = {t_tr}，验证段 t = {t_te}；2022 年 {y2022}、2023 年 {y2023}，最大回撤 {mdd}。",
           "**经不起成本和延迟。** 年换手 {turn} 倍，成本每年 {cost}；成本翻倍 {c2}，晚一天执行 {dl}。",
           "**变体。** 池子 50 个、每边 3 个、按波动率倒数加权、都改看 14 天，依次是 {vars_}，t 最高 {vmax}。"],
}
ONE = {"L1": "方向反了：年化 {ret}，t {t}；流动性好的大币跑赢流动性差的。", "L2": "年化 {ret}，t {t}；零成本也只有 t {t_zc}。", "L3": "年化 {ret}，t {t}；不加成交量条件反而是 {plain}（t {plain_t}）。"}
LEFT = {
    "L1": "在成交额最高的这批币里，流动性越好的币表现越好，持有冷门币没有得到补偿，和原文在股票上的方向相反。反过来做（多流动性好的、空流动性差的）是事后的方向，t 的绝对值也只有 {t_abs}，不能当成结论。",
    "L2": "没有。",
    "L3": "不加成交量条件的 7 天动量，不扣成本 t = {plain_zt}，扣成本后 {plain_t}，和合集第 14 条的结果一致：一周动量是有的，但不够显著，也经不起成本。成交量条件没有帮上忙。动量在缩量的那一半里更强一些（t = {low_t}），这是事后看到的，需要新数据确认。",
}
KEYNUM = {"L1": "年化 **{ret}**，t {t}（方向相反）；验证段 t {t_te}；4 个变体全负",
          "L2": "年化 {ret}，t **{t}**；零成本 t {t_zc}；变体有正有负",
          "L3": "年化 {ret}，t **{t}**；不加成交量条件是 {plain}（t {plain_t}），缩量的那一半是 {low}（t {low_t}）"}
DEFECTS = [
    "币池只有成交额最高的 30 个币（变体里 50 个），流动性的差别比全市场小得多。原文在几千只股票里做；小币上的结果这里没有测。",
    "成交额只用了币安现货一家的。盈亏用现货收盘价计算；`verify.py` 里有换成永续合约价格的重算，结论不变。",
    "没有模拟强平、保证金占用、极端行情下无法成交的情况。",
    "同一项研究累计登记了 39 个候选，t 的门槛因此定在 3.3。",
    "`data/` 是第一轮下载时生成的文件，和合集第 14–24 条用的是同一份；完整的重新下载（`download_data.py`）没有从头到尾重跑过一遍。",
]


def numbers(i):
    r, d = E[i], g(i)
    a, te, ex = r["stats"]["all"], r["stats"]["test"], r["extras"]
    rows = [("全区间收益", "显著为正", "累计 %s，年化 %s（%s 到 %s）" % (pc(ex["total"]), pc(a["ret"]), r["start"], r["end"])),
            ("样本外收益", "—", "2024-01-01 以后：累计 %s，年化 %s，t = %s" % (pc(ex["total_test"]), pc(te["ret"]), nm(te["t"]))),
            ("最大回撤", "—", "%s（样本外 %s）" % (pu(a["mdd"]), pu(ex["mdd_test"]))),
            ("夏普", "—", "%s（t = %s）" % (nm(a["sharpe"]), nm(a["t"]))),
            ("交易次数", "—", "调仓 %d 次，年换手 %.0f 倍" % (ex["rebalances"], ex["turnover"])),
            ("胜率 / 盈亏比", "—", "按周：赚钱的周占 %s，平均赚 ÷ 平均亏 = %s" % (pu(ex["week_win"], 0), nm(ex["payoff"]))),
            ("对 BTC 回归后的超额", "—", "年化 %s，t = %s" % (pc(a["alpha"]), nm(a["t_alpha"])))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第八轮事先登记的研究（成交量和流动性），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安现货全部 USDT 交易对的日线和成交额（**包含已下架的币**）和永续合约的资金费率。回测区间 %s 到 %s。" % (r["start"], r["end"]),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八轮.md》](../事先登记_第八轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。另做成本翻倍、晚一天执行、下架惩罚的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起；通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。" % specs.HURDLE, "",
         "## 实际数字", "", numbers(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第八轮.md》第 4 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]), nm(r["key"]["t_test"]), pu(a["mdd"]), FILE[i]))
    return "\n".join(rows)


def failure_report():
    d1, d2, d3 = g("L1"), g("L2"), g("L3")
    L = ["# 第八轮：成交量和流动性（3 个候选，全部失败）", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "", "非流动性溢价、成交量冲击、量价配合：3 个全部失败。成交量在这批币上不构成信号，流动性的方向和教科书相反。", "",
         "## 原始声称", "",
         "- 作者 / 出处：Amihud（2002）的非流动性溢价；Gervais、Kaniel、Mingelgrin（2001）的放量溢价；技术分析里的“量价配合”。",
         "- 声称的收益、回撤、样本外区间：分别见三份档案。",
         "- 声称使用的数据与成本假设：前两篇用的是几十年的美国股票。", "",
         "## 复核方法", "",
         "- 数据来源与区间：币安现货全部 USDT 交易对的日线和成交额（**包含已下架的币**）和永续合约资金费率，2020-07-01 到 %s，和合集第 14–24 条是同一份数据。" % specs.DATA_END.date(),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 3 个候选的规则和通过标准写进[《事先登记_第八轮.md》](事先登记_第八轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- 门槛：累计 39 个主检验，Bonferroni 校正后是 3.22，取 t ≥ %.1f。" % specs.HURDLE,
         "- 自检（`selftest.py`）：截短数据后每个调仓日的仓位完全不变；挑 3 个调仓日，用逐个币、逐天的循环重算三个信号并重新选币，9 组多空名单完全一致；把信号换成随机数，t 在 0 附近（随机换仓要付成本，平均略负）。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **流动性的方向是反的。** 做多流动性差的、做空流动性好的：年化 {ret}（t = {t}），验证段 t = {t_te}。这批币里跑赢的是流动性最好的大币。".format(**d1),
         "2. **放量本身不带信息。** 做多放量的、做空缩量的：年化 {ret}（t = {t}），零成本 t = {t_zc}，变体有正有负。".format(**d2),
         "3. **成交量条件没有让动量变好。** 只在放量的币里做动量是 {ret}（t = {t}）；不加条件是 {plain}（t = {plain_t}），缩量的那一半是 {low}（t = {low_t}）。".format(**d3), "",
         "## 剩下的东西", "", "- " + LEFT["L1"].format(**d1), "- " + LEFT["L3"].format(**d3), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 3 条全部；末尾一行是 “3 / 3 条和归档数字一致”", "py verify.py L1    # 只跑一条", "py selftest.py     # 自检，约 20 秒", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**成交量和流动性的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。" % len(IDS), "", overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第八轮.md](事先登记_第八轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py L1`",
         "- 代码：`specs.py`（三个信号、仓位、判定）、`study.py`（读数据、回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`",
         "- 数据：`data/`，币安现货日线和成交额（含已下架的币）和永续合约资金费率的快照，截至 %s；`download_data.py` 可以重新下载" % specs.DATA_END.date(), "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"L1": "教科书里的“非流动性溢价”：同样的成交额把价格推得越远，这个币越不流动。每周做多最不流动的 10 个币，做空最流动的 10 个。",
         "L2": "“放量的币要涨”：每周做多成交额相对自己过去 8 周放大最多的 10 个币，做空萎缩最多的 10 个。",
         "L3": "“量价配合”：只在放量的那一半币里做一周动量，做多涨得最多的 5 个，做空跌得最多的 5 个。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第八轮事先登记的研究：成交量和流动性（共用一个仓库）" % (first, last), "",
         "前面几轮里成交量只当过筛选条件，这一轮把它当信号来测。规则和通过标准同样是事先登记的（[事先登记_第八轮.md](%s事先登记_第八轮.md)）。**%d 个全部失败。**" % (BLOB, n), "",
         "- 累计 39 个候选，门槛是 t ≥ %.1f。数据和币池同第 14–18 条：成交额最高的 30 个币，多空都用永续合约，每周调仓，成本单边 0.10%%，计入资金费。" % specs.HURDLE,
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        d = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1].split("（")[0]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s.format(**d) for s in REASONS[i]]
        if not LEFT[i].startswith("没有"):
            L.append("- 剩下的线索：" + LEFT[i].format(**d))
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第八轮事先登记：成交量和流动性", threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=39,
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i].split("（")[0], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
